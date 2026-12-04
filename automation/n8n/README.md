# n8n report automation (free, self-hosted)

n8n Community Edition runs on the same AWS EC2 as the Fund Horizon API, as a
second Docker container. It costs Rs 0 extra: the software is free forever
and the EC2 is already running. It never touches the API container.

## How it starts

- Push to `main` touching `automation/n8n/**`, `deploy/n8n-deploy.sh` or
  `.github/workflows/deploy-n8n.yml` runs Deploy n8n (AWS). GitHub Actions
  writes `/home/ubuntu/n8n.env` from repo secrets, then tells the EC2 over
  AWS SSM to run `deploy/n8n-deploy.sh`, which pulls `n8nio/n8n:latest`,
  restarts the `n8n` container, and imports the monthly report workflow.
  No SSH, no manual import.
- `deploy/redeploy.sh` also starts n8n, best effort, after a successful
  API deploy, so n8n comes back on the next API deploy too.
- One-time: the workflow file lives here as `deploy-n8n.yml` because the
  GitHub App cannot write under `.github/workflows/`. Move it there once
  with the GitHub web UI (Add file > Upload files). After that, pushes
  deploy n8n on their own.
- n8n listens only on `127.0.0.1:5678` on the EC2. It is not on the internet.
  Open it with an SSH tunnel: `ssh -L 5678:127.0.0.1:5678 ubuntu@<EC2>`,
  then `http://localhost:5678`. Basic auth protects it.
- Workflows and data live in `/home/ubuntu/n8n-data` on the EC2, so a
  container restart keeps them.

## One-time setup (owner, once)

1. Add these repo secrets once (GitHub > Settings > Secrets and variables >
   Actions): `N8N_BASIC_AUTH_USER`, `N8N_BASIC_AUTH_PASSWORD`,
   `FH_OWNER_EMAIL`, `FH_RUN_LOG_SHEET_ID`. No secret values go in
   the repo. Without them, create `/home/ubuntu/n8n.env` once on the EC2
   with the same names instead. `FH_OWNER_EMAIL` and
   `FH_RUN_LOG_SHEET_ID` are legacy: the workflow no longer reads them
   (alerts and the run log go through the website API), so they can be
   left unset on a fresh setup. `FH_API_TOKEN` is not a secret you set:
   the deploy script mints a long-lived admin session token on the EC2
   itself and stores it in `/home/ubuntu/n8n.env` only, valid 365 days.
2. No Google credentials are needed in n8n. Owner alerts go through the
   website mailer (`POST /api/backoffice/client-report/owner-alert`) and
   the run log lives in the website database
   (`POST /api/backoffice/client-report/log-run`, listed by
   `GET /api/backoffice/client-report/n8n-runs`). The API calls use the
   token from `n8n.env` directly, so no header-auth credential is needed,
   and no Google Drive credential is needed either: statement files come
   from the website, not from Drive.
3. Check the workflow `Monthly client report` is active. The deploy
   script imports it and tries to activate it; if it did not activate,
   activate it once in n8n. There is no per-client setup: the workflow
   calls `GET /api/backoffice/client-report/resolve-customer?name=...`,
   which matches the statement holder name exactly to one CRM customer
   (404 if none, 409 if more than one, never guesses).

## What the workflow does

`workflows/monthly-client-report.json`, schedule `30 1 3 * *` (01:30 UTC on
the 3rd of the month, 07:00 IST, after month-end NAVs):

1. Lists statement files uploaded on the website (Operations > Client
   report 2.0) that no report has been saved or emailed for yet, via
   `GET /api/backoffice/client-report/pending-statements`. Uploads on the
   website are stored in the audit trail, so the monthly run picks up
   exactly the files staff uploaded and never re-sends a file.
2. Downloads each file from the website and posts it to
   `POST /api/backoffice/client-report/v2/parse`. A file that fails to
   parse, or whose client name has no exact CRM match, is skipped with
   an owner alert, and the run continues with the next file.
3. Resolves the client name from the parsed report to a CRM customer id.
   If no exact match is found, that file is skipped, the owner is
   alerted, and the run continues with the next file.
4. Posts the parsed report to `POST /api/backoffice/client-report/pdf`.
   The report engine runs its gates here (invested from signed row sums,
   market value from units times full-precision NAV, XIRR recomputed
   ACT/365).
5. If every gate passes, posts to
   `POST /api/backoffice/client-report/push`, which stores the PDF on the
   CRM record and emails it to the client.
6. If any gate fails, or the NAV date is missing, or a scheme is unknown:
   no PDF, no client email. The website API emails only the owner, and
   the run is logged in the website database.
7. Every run is logged in the website database.

## Limits to know

- Gmail on a free Google account: about 100 recipients a day. Monthly
  reports for 168 clients fit if they go out over two days; the workflow
  processes one file at a time and logs each run, so a second run picks up
  the rest.
- n8n Cloud is not free (14-day trial only). This setup uses the free
  self-hosted Community Edition.
