# n8n report automation (free, self-hosted)

n8n Community Edition runs on the same AWS EC2 as the Fund Horizon API, as a
second Docker container. It costs Rs 0 extra: the software is free forever
and the EC2 is already running. It never touches the API container.

## How it starts

- Push to `main` touching `automation/n8n/**`, `deploy/n8n-deploy.sh` or
  `.github/workflows/deploy-n8n.yml` runs Deploy n8n (AWS). GitHub Actions
  tells the EC2 over AWS SSM to run `deploy/n8n-deploy.sh`, which pulls
  `n8nio/n8n:latest` and restarts the `n8n` container. No SSH, no manual step.
- One-time: the workflow file lives here as `deploy-n8n.yml` because the
  GitHub App cannot write under `.github/workflows/`. Move it there once
  with the GitHub web UI (Add file > Upload files). After that, pushes
  deploy n8n on their own.
- n8n listens only on `127.0.0.1:5678` on the EC2. It is not on the internet.
  Open it with an SSH tunnel: `ssh -L 5678:127.0.0.1:5678 ubuntu@<EC2>`,
  then `http://localhost:5678`. Basic auth protects it.
- Workflows and data live in `/home/ubuntu/n8n-data` on the EC2, so a
  container restart keeps them.
- `deploy/compose.internal.yml` is intentionally untouched: the live EC2
  does not run compose, it uses `n8n-deploy.sh`, and editing that file
  through the API would risk its secret env values.

## One-time setup (owner, once)

1. On the EC2, create `/home/ubuntu/n8n.env` with these values (never in the
   repo):
   - `N8N_BASIC_AUTH_USER` and `N8N_BASIC_AUTH_PASSWORD`: your n8n login.
   - `FH_API_URL`: `https://api.fundhorizon.website`
   - `FH_API_TOKEN`: a staff Bearer token (the API accepts a session token
     in an `Authorization: Bearer` header).
   - `FH_OWNER_EMAIL`: where gate-failure alerts go.
   - `FH_DRIVE_FOLDER_ID`: Google Drive folder with the monthly statements.
   - `FH_RUN_LOG_SHEET_ID`: Google Sheet used as the run log (tab `Runs`).
2. In n8n, import `workflows/monthly-client-report.json` (Workflows >
   Import from file). It imports inactive.
3. In n8n, create the credentials it names: `Fund Horizon staff Bearer
   token` (Header Auth, header `Authorization`, value `Bearer <token>`),
   `Fund Horizon Google Drive`, `Fund Horizon Gmail`, `Fund Horizon Google
   Sheets`.
4. In the `Build report` node, fill `CUSTOMER_BY_FILE` with each statement
   file name and its CRM customer id. That is the only per-client setup.
5. Activate the workflow.

## What the workflow does

`workflows/monthly-client-report.json`, schedule `30 1 3 * *` (01:30 UTC on
the 3rd of the month, 07:00 IST, after month-end NAVs):

1. Lists new statement files in the Drive folder (FundsIndia
   transaction-wise PDFs, PMS PDFs: Buoyant, Carnelian, Sundaram, Stallion).
2. Downloads each file and posts it to
   `POST /api/backoffice/client-report/v2/parse`.
3. Posts the parsed report to `POST /api/backoffice/client-report/pdf`.
   The report engine runs its gates here (invested from signed row sums,
   market value from units times full-precision NAV, XIRR recomputed
   ACT/365).
4. If every gate passes, posts to
   `POST /api/backoffice/client-report/push`, which stores the PDF on the
   CRM record and emails it to the client.
5. If any gate fails, or the NAV date is missing, or a scheme is unknown:
   no PDF, no client email. Gmail alerts only the owner, and the run is
   logged in the Sheet.
6. Every run is logged in the Sheet, and the same file is never pushed
   twice in one run because the Drive list only returns new files.

## Limits to know

- Gmail on a free Google account: about 100 recipients a day. Monthly
  reports for 168 clients fit if they go out over two days; the workflow
  processes one file at a time and logs each run, so a second run picks up
  the rest.
- n8n Cloud is not free (14-day trial only). This setup uses the free
  self-hosted Community Edition.
