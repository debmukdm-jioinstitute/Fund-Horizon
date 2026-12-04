#!/usr/bin/env bash
# n8n (Community Edition, free) on the same EC2 as the Fund Horizon API.
# Plain `docker run`, same pattern as deploy/redeploy.sh: no compose, no build
# on the server. Started by .github/workflows/deploy-n8n.yml over AWS SSM.
# Needs /home/ubuntu/n8n.env on the server (written by Deploy n8n from GitHub
# secrets, or created once by the owner, never in the repo):
# N8N_BASIC_AUTH_USER, N8N_BASIC_AUTH_PASSWORD, FH_API_URL,
# FH_API_TOKEN (staff Bearer token), FH_OWNER_EMAIL, FH_DRIVE_FOLDER_ID,
# FH_RUN_LOG_SHEET_ID. See automation/n8n/README.md.
# n8n listens only on 127.0.0.1:5678. It is not published to the internet.
set -euo pipefail
H=/home/ubuntu
exec 8>$H/.n8n-deploy.lock; flock 8
D="sudo docker"
[ -f $H/n8n.env ] || { echo "Missing $H/n8n.env. Create it first (see automation/n8n/README.md), then re-run." >&2; exit 1; }
# Service token for n8n: if FH_API_TOKEN is empty in n8n.env, mint a long-lived
# admin session in the API database on this server and store the token in
# n8n.env (never in the repo, never in GitHub). The token lives only here
# and in n8n's environment, valid 365 days. If a token is already set, keep it.
if ! grep -q '^FH_API_TOKEN=..*' $H/n8n.env 2>/dev/null; then
  python3 - "$H" <<'PYEOF' 2>/dev/null || echo "Could not mint FH_API_TOKEN on this server; set a staff Bearer token in n8n.env." >&2
import hashlib, secrets, sqlite3, sys
from datetime import datetime, timedelta, timezone
h = sys.argv[1]
db = sqlite3.connect(f"{h}/fhdata/plans.db", timeout=30)
row = db.execute("SELECT id FROM customers WHERE role='admin' ORDER BY created_at LIMIT 1").fetchone()
if not row:
    raise SystemExit("no admin customer in plans.db")
tok = secrets.token_urlsafe(32)
sha = hashlib.sha256(tok.encode()).hexdigest()
now = datetime.now(timezone.utc)
db.execute("INSERT INTO sessions (token_sha256, customer_id, created_at, expires_at) VALUES (?,?,?,?)",
           (sha, row[0], now.isoformat(), (now + timedelta(days=365)).isoformat()))
db.commit()
lines = [l for l in open(f"{h}/n8n.env").read().splitlines() if not l.startswith("FH_API_TOKEN=")]
lines.append(f"FH_API_TOKEN={tok}")
open(f"{h}/n8n.env", "w").write("\n".join(lines) + "\n")
print("Minted n8n service token for the admin account, valid 365 days.")
PYEOF
  chmod 600 $H/n8n.env 2>/dev/null || true
fi
$D network create fhnet >/dev/null 2>&1 || true
mkdir -p $H/n8n-data
$D image prune -f >/dev/null 2>&1 || true
$D pull -q n8nio/n8n:latest
$D rm -f n8n >/dev/null 2>&1 || true
$D run -d --name n8n --restart unless-stopped --network fhnet \
  -p 127.0.0.1:5678:5678 \
  -v $H/n8n-data:/home/node/.n8n \
  --env-file $H/n8n.env \
  -e N8N_PORT=5678 -e N8N_HOST=localhost -e N8N_PROTOCOL=http \
  -e GENERIC_TIMEZONE=Asia/Kolkata \
  -e N8N_BASIC_AUTH_ACTIVE=true \
  -e EXECUTIONS_DATA_PRUNE=true -e EXECUTIONS_DATA_MAX_AGE=168 \
  n8nio/n8n:latest >/dev/null
for _ in $(seq 1 24); do
  sleep 5
  curl -sf http://127.0.0.1:5678/healthz >/dev/null 2>&1 && break
done
curl -sf http://127.0.0.1:5678/healthz >/dev/null 2>&1 || { echo "n8n did not become healthy; check: sudo docker logs n8n" >&2; exit 1; }
echo "n8n up on 127.0.0.1:5678"
# Best effort: import the monthly report workflow so no manual import is needed.
if curl -fsSL https://raw.githubusercontent.com/debmukdm-jioinstitute/Fund-Horizon/main/automation/n8n/workflows/monthly-client-report.json -o $H/n8n-workflow.json; then
  $D cp $H/n8n-workflow.json n8n:/tmp/workflow.json >/dev/null 2>&1 || true
  $D exec -u node n8n n8n import:workflow --input /tmp/workflow.json >/dev/null 2>&1 || echo "Workflow import skipped; import it once in n8n." >&2
  $D exec -u node n8n n8n update:workflow --id c2180832-97f5-49e1-945d-359bd92f0fa3 --active=true >/dev/null 2>&1 || echo "Workflow not auto-activated; activate it once in n8n." >&2
  echo "Workflows in n8n now:"
  $D exec -u node n8n n8n list:workflow 2>&1 || echo "Could not list n8n workflows." >&2
fi
exit 0
