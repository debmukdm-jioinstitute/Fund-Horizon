# FUND HORIZON: COMPLETE HANDOVER (single reconciled file)

Date: 26-11-2026. Repo: `debmukdm-jioinstitute/Fund-Horizon` (branch `main`). Live site: https://fundhorizon.website. API: https://api.fundhorizon.website.

## 0. THE BUSINESS IN ONE PAGE

**Who.** Fund Horizon is an AMFI-registered mutual fund distributor (ARN 345439). It sells **Regular plans only** (never Direct). Brand: navy `#0B2545` and teal `#13A89E`, tagline "Your Future Our Focus", font Google Sans only. Descriptor: "PMS and mutual fund research, screening and operations."

**What the software is.** One system with two faces:
1. **Customer side** (public site). A visitor answers about five minutes of questions and gets a plan: risk profile (capacity vs comfort, lower score wins), asset allocation per goal, a shortlist of at most 8 Regular-plan funds, stress test on past NAVs, tax ideas (old vs new regime FY 2026-27), goal planning with Monte Carlo chance of success, safety-net gaps (emergency fund, term and health cover), and a branded PDF. Customers can also upload a CAS statement, compare funds, ask questions about funds, take the Academy courses, and chat with the team.
2. **Staff side** (Back Office, login required). The firm's working platform for **PMS and mutual fund research** (screener, quartile rankings, FH Score, FH Recommended list, FH Next Wave, fund detail, performance reports, category returns, investment proposals, PMS tracker), **client management** (CRM: contacts, leads, households, opportunities, service desk, customer chat), **operations** (official AMC/RTA/PMS forms filled on the original PDFs, paperwork, client reports, monthly valuation, calculators, emails), **HRMS**, **risk profiling studio**, and **market boards** (macro, derivatives, flows, briefings, equities, finance desk, trade).

**Core product (never regress).** PMS and mutual funds: screener, quartiles, FH Recommended, monthly valuation, portfolio screening. Everything else is secondary. After any change touching these, check `https://api.fundhorizon.website/health/core` and the live page.

**Business model (inference from code, confirm with the owner).** Regular-plan distribution (earns trail commission from AMCs), PMS distribution, and advisory-style client servicing via CRM, monthly reports and valuation. The code does not contain revenue or commission figures.

**How it earns trust.** Every number comes from deterministic Python. AI only explains or picks among approved funds, and every number it writes is checked. Missing data shows "not available" with the reason, never a guess. All output is illustrative: "Past performance is not indicative of future returns." Compliance words ("best", "guaranteed", "advice", "advisory") are blocked in AI text.

**Who uses what.**
| User | Gets |
|---|---|
| Customer | Plan wizard, saved plans, CAS analysis, fund pages, Academy, chat with team |
| Staff roles: admin, analyst, rm (own clients only), operations, read_only, compliance (all CRM, read-only) | Back Office per role |
| QR visitors | Crossword and lead form |
| Claude users (MCP) | Fund Horizon data inside the Claude app, per-user permissions |

**Running cost shape.** Cloudflare free plan (web Worker, DNS, Tunnel), one AWS EC2 server in Mumbai (API, SQLite, cobalt, tunnel agent), GitHub Actions (data bots, deploys), OpenAI API (optional AI picks), GoDaddy (domain only), GHCR (images).

## 0.1 OWNER ACTION LIST (do these first)
1. **Access transfer:** GitHub (admin), Cloudflare, AWS (EC2 `fund-horizon-api`, SSM, IAM user `fh-github-deploy`), GoDaddy, OpenAI, email sender, GHCR. Secrets: GitHub Actions secrets, `/home/ubuntu/fh.env`, Cloudflare. Variable names: Part J of Book 2.
2. **Security decision:** live container runs with `FH_GUEST_LOGIN=1` (set in `deploy/redeploy.sh`). That gives anyone a passwordless read-only staff session. Decide to keep or turn off.
3. **Plan links** open by random UUID with no login; treat them as private links.
4. **Compliance sign-off:** wording in `backend/app/config/disclosures.py` is marked `TODO(owner-compliance-review)`. Items tagged `[PROVISIONAL]` in Book 1 are unconfirmed business rules.
5. **Deploys:** push to `main` deploys web (`deploy-web.yml`) and API (`deploy-api.yml`: build in Actions, push to GHCR, EC2 pulls, health-gated blue/green swap, auto rollback). Never skip the health check. Do not push core changes without the owner's yes.
6. **Daily care:** Back Office "Data health" page; GitHub Actions tab for failed bots (daily-refresh, tri-refresh, holdings-refresh, manager-profiles, amc-managers-refresh, capture-ratio-refresh, factsheets-browser, heavy-jobs). A failed bot means stale data, not an outage.
7. **Binding rules** (`CLAUDE.md`): Google Sans only; official publisher forms only (never lookalikes); tables default to 100 rows; dates DD-MM-YYYY; times in IST; full-word labels; works on phone, tablet, desktop; never let a partial data month replace a complete one.
8. **Regenerate Book 2** after code changes: `python3 scripts/gen_handover_reference.py`.

## 0.2 RECONCILIATION NOTES (Book 1 vs code, checked 26-11-2026)
Checked against code and found consistent: PBKDF2-HMAC-SHA256 with 600,000 iterations (`backend/app/api/auth.py`); guest login flag `FH_GUEST_LOGIN` and its live value 1 (`deploy/redeploy.sh`); staff roles admin/analyst/rm/operations/read_only/compliance (`backoffice/repository.py`); rate limiting flag `FH_RATE_LIMIT` default true (`main.py`); AI model set by `FH_OPENAI_MODEL` (code default `gpt-6-luna`, `ai/control.py`); AI provider fallback chain in `config/ai.yaml`; every page route in the site is covered by name in this file; every GitHub workflow is covered.
Nuances to know:
- The image sets `FH_AI_ENABLED=false` (`deploy/api.Dockerfile`, README). That flag gates the optional explain layer. The plan "AI picks" setting is separate (`ai/control.py`, `picks.enabled`, editable in Back Office). Confirm in the live AI config which is on before telling anyone "AI is off".
- Book 1 says SQLite file `plans.db / fund_horizon.db`; live path is `FH_DB_PATH=/dbdata/plans.db`, host folder `/home/ubuntu/fhdata`.
- A PostgreSQL adapter exists in `backend/app/db/postgres.py` but is not used live.
- Not re-tested live in this reconciliation: scoring weights and thresholds, collector schedules, and numbers quoted in Book 1 sections 5-7. Where Book 1 and code disagree, the code wins; Book 2 is the authority for names, paths and options.

## HOW THIS FILE IS ORGANISED
| Part | Content |
|---|---|
| Section 0 to 0.2 | Business brief, owner action list, reconciliation notes |
| Book 0 | Admin runbook: add/remove users, roles and page access, FH Recommended updates, every Settings tab, AI control centre, data health, CRM dropdown values, risks found |
| Book 1 | Narrative FAQ: every module in plain English, calculations, roles, deploy, troubleshooting, known limits, glossary |
| Book 2 | Code-generated reference: every endpoint, function, table, config key, page, dropdown, component, workflow, script, environment variable, test |

---

# BOOK 0: ADMIN RUNBOOK (how to operate the system)

Source: read from code on 26-11-2026 (`frontend/app/backoffice/settings/**`, `frontend/components/backoffice/StaffDrawer.tsx`, `staffGroups.ts`, `AiControlCentre.tsx`, `backend/app/api/backoffice.py`, `api/auth.py`, `api/crm_core.py`, `ai/control.py`, `backoffice/fh_history.py`). Not click-tested on the live site.

## 1. Roles and page access

**Six staff roles** (`STAFF_ROLES`): Administrator (`admin`), Analyst, Relationship Manager (`rm`), Operations, Compliance, Read-only (`read_only`).
- UI hints: Admin = all pages; Analyst = research and terminal; RM = client portfolios; Operations = data management; Compliance = audit and oversight; Read-only = Academy / viewing.
- **Admin** is never restricted. Admin-only actions: staff list/create/edit/delete, AI control centre, FH Score config change, snapshot correction and snapshot run, manual source refresh (admin or operations).
- **RM** sees only their own team's CRM data. **Admin and Compliance** see all CRM data (`UNSCOPED_ROLES`). **Compliance is read-only** (403 on writes, e.g. service desk).
- **Page access** is a per-person list of the 13 Back Office pages. Groups:
  - Research & markets: Overview, PMS tracker, Mutual funds, Equities, Finance Desk, Trade
  - Client management: CRM, Risk profiling
  - Operations & system: Operations, HRMS, Data health, Settings
  - Learning: Academy
- A page grant includes its sub-pages (granting Mutual funds gives Screener, Performance, Tools, Category Returns, Proposal, Research and fund detail). Chats open if CRM is granted.
- Non-admins must have at least one page (the API refuses an empty list for them). A stored empty list means unrestricted.
- Settings page tabs by access: Lead generation, FH Recommended and Watchlists show for anyone with Settings; Staff & permissions and AI control centre show for admins only; Data health shows if the person has the Data health page.
- Note: a code comment in `staffGroups.ts` says "15 pages"; the real count is 13 (matches the backend list).

## 2. Add a staff user (Settings > Staff & permissions > + Add staff)

Admin only. Three-step wizard:
1. **Details**
   - Full name (required).
   - Email / username (required; saved lower-case; this is the login).
   - Mobile (optional): 10 digits starting 6 to 9; a +91 prefix is stripped. Invalid or blank gets a random placeholder number on the server.
   - Password (optional): blank = system generates a temporary password.
2. **Role and pages**
   - Role dropdown: Administrator, Analyst, Relationship Manager, Operations, Compliance, Read-only (default Analyst).
   - Page checklist grouped as above, with "Find a page" search and a select-all box per group. At least one page is required unless the role is Administrator.
3. **Review and create.**

After creation:
- A temporary password is shown ONCE with a copy button. Share it securely. The person must change it at first login (`must_change_password`).
- If the email already exists (for example a customer account), the account is PROMOTED to staff: name, role and pages are updated and its password is REPLACED by the new or temporary one. Check before using an existing email.
- The action is written to the audit log (`staff_created` or `staff_promoted`).

**Manage menu (per row):**
| Item | Effect |
|---|---|
| View details | User ID (email), mobile, status, grouped page access; password cannot be viewed |
| Edit access | Change role and pages (3-step drawer) |
| Activate / Deactivate | Deactivate signs the person out of all sessions; reversible |
| Reset password | New temporary password shown once; signs them out; forces change at login |
| Delete record | Permanent; removes the whole record; prefer Deactivate to keep history |

Guards: you cannot deactivate, demote or delete your own account. List filters: search by name or email, Role, Status (All / Active / Inactive).

**First admin ever** (no UI yet): on the server run
`python -m app.cli.bootstrap_admin --email <email> --name "<name>" --role admin`
It prompts for the password (or use `--password` / env `FH_ADMIN_BOOTSTRAP_PASSWORD`). No default password exists. It can also promote an existing person.

**Handover of admin rights (do this before leaving):** create the successor as Administrator, log in as them to confirm, then ask THEM to deactivate your account (you cannot do it yourself). Keep a second admin for emergencies.

**Customers (public users):** they sign up at `/signup` and log in at `/login` (Customer box on the landing page). They land in `/account/plans`. Staff do not create customers here; leads arrive via QR or website and are converted in the CRM.

**Guest login:** `FH_GUEST_LOGIN=1` is set in `deploy/redeploy.sh`: a passwordless read-only staff session. Decide whether to keep it.

## 3. FH Recommended list: add, remove, review

**Where:** (a) Settings > FH Recommended tab; (b) the star button on any fund page ("Mark recommended" / "FH Recommended").

**Settings tab:** toggle Mutual funds or PMS (counts shown, for example "30 MF, 9 PMS"). Form: Scheme code or PMS ID (examples 108466, 174), Name (optional), "+ Add Recommended". Table lists every pick with Remove.

**Rules for mutual funds:**
- A short reason (at least 3 characters) is required for every add and remove. The browser asks for it; cancelling leaves the list unchanged.
- Suggested reasons. Added: Strong category-relative risk-adjusted metrics; Consistent top-half category returns; Stable fund management and process; Client demand / mandate fit. Removed: Sustained underperformance vs benchmark and category; Manager change; Mandate or category change; Merger or closure; Risk metrics deteriorated; Data no longer supports the thesis. Re-added: Thesis restored after review; Metrics recovered vs category.
- Unknown scheme code gives 404. Adding a fund already listed, or removing one not listed, gives a clear error.
- Optional notes and an effective date (YYYY-MM-DD) are supported by the API.
- Every change writes an append-only history event plus an immutable snapshot (score, ratios, rank at that moment). Funds listed before history existed get a "migration" baseline first.
- PMS picks need no reason and do not write history.
- **Review without changing the list:** record "Reviewed" or "Updated" (with reason) from the fund's Recommendation history panel (`POST /api/backoffice/mutual-funds/{code}/fh-review`).
- **Admin only:** correct a snapshot (new version; old stays); run the snapshot job; change FH Score config (`PUT .../fh-score/config`; weights must total 100).
- Auto-add by score is OFF (`recommend.auto_enabled=false`). The gate if switched on: score 80 or more and coverage 80% or more, Regular plan.

**Where the list lives:** the seed list (30 mutual funds, 9 PMS) is in code in both `backend/app/backoffice/fh_recommended.py` and `frontend/lib/recommended.ts` (keep them identical when editing the seed). Staff additions and removals are saved in `backend/app/data/recommended_overrides.json` inside the API container and merged over the seed. WARNING: only `/dbdata` (host `/home/ubuntu/fhdata`) is a persistent volume (`deploy/redeploy.sh`), and a file-write failure is silently ignored. So list changes made in the UI are probably LOST at the next API deploy. The history events in the database do survive. Until fixed, after any UI change also edit the seed in both files above and push to `main`.

## 4. Settings tabs, one by one

### 4.1 Lead generation
- Two cards, each with a QR image, "Copy link" and a download button:
  - **Client intake** (`/lead`): collects Full name, Mobile number, Email address, Investment interest. Lead source recorded as `qr_code`.
  - **Cross-word** (`/crossword`): a 2-minute financial word game, random puzzle from 20, screenshot token on completion, score saved to CRM. Source `crossword`.
- "View CRM" opens the leads tab. Tip on screen: place QR codes on reception desks, brochures or slides.
- Other lead sources the CRM accepts: sip_calculator, website, blog, referral, plan_link, other.

### 4.2 Staff & permissions: see section 2.

### 4.3 FH Recommended: see section 3.

### 4.4 Watchlists
- Form: Watchlist Group (free text, example "Core Equity"), Item Type dropdown (Mutual Fund Scheme / Micro Issuer or Stock / PMS Strategy), Identifier (scheme code or symbol), "+ Add".
- Table lists items with Remove. Watchlists belong to the logged-in staff member and can filter the equities table.

### 4.5 AI control centre (admin only)
Changes apply to the next request on every server; settings are stored in table `fh_ai_config` (versioned, with who and when).
- **Chains** (order of models tried): "explain" and "ask_ai". Each row has Up, Down and Remove; the "+ add fallback" dropdown lists unused models. Default ask_ai chain is groq-large then deepseek.
- **Models and health:** per model an Enabled checkbox, a model-name box, a reasoning-effort dropdown (default, minimal, low, medium, high) and a **Test** button. Health labels: Off, No API key, Cooling down (n s), Failing, Healthy, Not used yet.
- **Behaviour** numbers (allowed range, default): timeout_seconds 3 to 180 (15); max_retries 0 to 5 (2); temperature 0 to 2 (0.1); max_tokens 50 to 32,000 (800); failure_threshold 1 to 20 (3); cooldown_seconds 5 to 3,600 (60).
- **Fund picks (OpenAI):** Enabled checkbox, model (default from `FH_OPENAI_MODEL`, code default `gpt-6-luna`), effort (default low). Picks can only choose from the FH Recommended list and every number is checked.
- **System prompt:** editable text (saved when you click away). It carries the compliance rules.
- **Add an OpenAI-compatible model:** name (lower-case letters, digits, dash, underscore; 2 to 32 chars), model id, API URL (https only; http allowed only for localhost), API-key environment-variable NAME (upper-case). The key value itself goes on the server in `/home/ubuntu/fh.env`, never in this screen.
- **Reset** returns everything to the shipped defaults (asks to confirm).
- Guardrails you cannot change here (config): banned words (best, guaranteed, advice, advisory, recommend you buy), number consistency check, disclosures appended, PII stripped.
- Image default `FH_AI_ENABLED=false` gates the optional explain layer; picks are controlled by the setting above. Confirm both on the live system.

### 4.6 Data health
- Shows each data source with status, last run and a **Refresh** button (admin or operations; every manual refresh is audit-logged). Sources: SRC_AMFI, SRC_MFAPI, SRC_AMFI_TER, SRC_APMI, SRC_ADVISORKHOJ, SRC_FACTSHEETS, SRC_FH_SCORE, SRC_SCREENING, SRC_NSE_FNO, SRC_FRED, SRC_ECB, SRC_CBOE, SRC_TREASURY, SRC_IN_YIELDS, SRC_RSS. A background loop runs each on its own interval (intraday NSE every few minutes; daily feeds hourly; AMFI every six hours; failures retry soon).
- **Refresh Diagnostics** button re-reads status.
- **Manual CSV import (two-stage, safe):** Import Dataset dropdown (PMS Strategy Performance / Macro Sovereign Yield Series / Derivatives EOD Bhavcopy) > Download CSV Template > choose file (.csv or .txt) > "Preview & Validate Ingest" (row-level checks, formulas sanitised) > "Commit N Rows Atomically" (all or nothing; disabled when zero valid rows).
- Core safety floors: `/health/core` counts must stay above the floors in `deploy-api.yml`.

### 4.7 Claude (MCP) connection (`/backoffice/settings/mcp`)
- Three options: Claude Desktop (button "Download Fund Horizon for Claude"), Claude on phone and web (copy the Fund Horizon address, no token to paste; needs a Claude Pro, Max, Team or Enterprise plan), Claude Code (copy a one-line connect command; creates a 90-day token).
- "My connections" table: Name, Account, Created, Expires, Last used, **Remove** (revokes the token).
- A "What Claude can and cannot do" panel lists capabilities. Each person's access follows their own login permissions. Writes need explicit confirmation.

## 5. CRM quick reference (what you can pick in dropdowns)
- **Product lines:** mutual_fund, life_insurance, general_insurance, corporate_fd, pms.
- **Opportunity stages** (each ends in won; lost reachable from any open stage):
  - mutual_fund: illustration, discussion, invested, sip_active, won
  - life_insurance: need_analysis, proposal, issued, active, won
  - general_insurance: quote, proposal, issued, renewal_due, won
  - corporate_fd: proposed, booked, matured, won
  - pms: prospect, disclosure_given, agreement_signed, funded, reporting, won
  - Default win probability = position of the stage in its line; won 100, lost 0. Won and lost are final.
- **Lead statuses:** new, contacted, qualified, converted, lost. **Convert** a lead into a client from the lead page.
- **Activity kinds:** call, meeting, note, followup, email, review, whatsapp.
- **Household member roles:** primary, spouse, child, dependent, other.
- **Case (service issue) categories:** onboarding, kyc, mandate, transaction, folio, charges, disclosure, platform, data_privacy, other. **Case statuses:** open, in_progress, resolved, escalated_amc, escalated_scores, closed.
- **Service desk:** categories operational, recommendation, other ("other" needs text); statuses incoming, in_progress, completed; reports due before the 7th, target the 5th.
- **Phone rules:** 10 digits starting 6 to 9; NRIs use +country code (7 to 15 digits). Emails are validated and have an opt-out and unsubscribe link.
- Renewals and maturities pages plus a "generate tasks" action create follow-up tasks.

## 6. Things to check or fix (found while reading code)
1. `POST /api/backoffice/recommended` needs only a staff login (any role), not admin. The docs and UI imply admin. Consider `require_role("admin")`.
2. On Settings > FH Recommended the add and remove calls swallow errors silently (`catch { /* ignore */ }`). A rejected add (for example no reason, wrong code) shows nothing.
3. `frontend/lib/recommended.ts` caches the list in the browser and merges server data over it. A fund removed on the server could reappear from a stale browser cache. Verify on the live site.
4. `frontend/lib/recommended.ts` and the Lead tab hold fallback URLs pointing to the old Railway host; the live API is `api.fundhorizon.website`. Check the `NEXT_PUBLIC_API_URL` build setting.
5. Promoting an existing email to staff replaces that person's password.
6. `FH_GUEST_LOGIN=1` is live (passwordless read-only staff session).
7. HIGH: UI changes to FH Recommended are stored in `backend/app/data/recommended_overrides.json`, which is inside the container image, not on the `/dbdata` volume. Each deploy replaces the container, so those changes are probably wiped while the history table still says they happened. Test on the live site (add a pick, redeploy, check). Fix: store overrides in the database or under `/dbdata`.

---

# BOOK 1: NARRATIVE GUIDE

```text
FUND HORIZON - COMPLETE HANDOVER GUIDE (FAQ FORMAT)
====================================================
Audience: anyone on the team (and Savam, who will answer questions from this text).
How to use: search this file for a word (for example "quartile", "Next Wave", "valuation", "deploy"). Every section starts
with the question a user would ask, then the answer in simple English.

Live website : https://fundhorizon.website
API          : https://api.fundhorizon.website
Code         : GitHub repo debmukdm-jioinstitute/Fund-Horizon, branch main (local folder: projects/Fund Horizon/Fund-Horizon)
Business     : Fund Horizon is an AMFI-registered mutual fund distributor (ARN 345439). It sells REGULAR plans only.
All output is illustrative. It is not a recommendation, guarantee or investment advice.

HOW THIS GUIDE WAS WRITTEN (be honest about its limits)
- Written from the repo's own code, config files and docs. Numbers such as weights, thresholds and cut-offs are copied from
  the code as it stands on the day of writing (25-11-2026). If code changes later, the code wins.
- Where something is "provisional" (not confirmed by the business owner) the guide says so. Provisional rules are marked [PROVISIONAL].
- Live-site behaviour was not re-tested while writing. Anything marked [CHECK] should be confirmed on the live site.

CONTENTS
 1. The big picture (what exists, how it fits)
 2. How to log in and who can do what
 3. Home page (landing page)
 4. Where all the data comes from (sources, how often, how it is processed)
 5. How returns and risk numbers are calculated (the maths behind every column)
 6. Mutual funds in the Back Office (every nested page)
     6.1 Fund Screener
     6.2 FH Checklist Score and FH Star Rating
     6.3 Quartile rankings
     6.4 FH Score (the 0-100 score, filter by filter)
     6.5 FH Recommended list and its history
     6.6 FH Next Wave
     6.7 Fund detail page
     6.8 Fund Performance reports
     6.9 Fund Tools (SIP, STP, SWP, rolling, rankings and more)
     6.10 Category Returns
     6.11 Investment Proposal
     6.12 MF Research
     6.13 Portfolio screening (upload a client statement)
     6.14 Fund managers and holdings data
 7. PMS tracker (every tab and the PMS score)
 8. Equities, Finance Desk, Trade
 9. CRM, customer chat, Service desk
10. Operations (forms, paperwork, client report, monthly valuation, calculators, emails)
11. HRMS
12. Risk profiling studio
13. Market boards (Macro, Derivatives, Flows, Briefings, Markets, Research)
14. Data health page
15. Customer-side website (plan wizard and the plan engine, tax, CAS, funds, Academy, lead pages)
16. The AI layer
17. Claude (MCP) connection
18. Settings and staff management
19. Backend and infrastructure (how the machine is built, deploy, security, backups)
20. Rules the team must follow
21. Troubleshooting FAQ ("X looks wrong, what do I check?")
22. Known limits, provisional items and open decisions
23. Glossary


====================================================================================================
1. THE BIG PICTURE
====================================================================================================

Q: What is Fund Horizon in one paragraph?
A: A website with two sides. The CUSTOMER side lets a person answer about five minutes of questions and get a financial plan
   (risk profile, asset mix, fund shortlist, goal planning, tax ideas, PDF report). The STAFF side, called the Back Office,
   is a research and operations platform for PMS (portfolio management services) and mutual funds, plus CRM, paperwork,
   reporting, HR and market data.

Q: What is "the core product"?
A: PMS and mutual funds: the fund screener, quartiles, FH Recommended list, monthly valuation and portfolio screening.
   Everything else is secondary and must never disturb these. This is written in the project rules (CLAUDE.md).

Q: What are the main building blocks?
A: (1) Web app: Next.js 14 site, runs as a Cloudflare Worker (frontend/ folder).
   (2) API: Python FastAPI program in a Docker container on an AWS EC2 server in Mumbai (backend/ folder).
   (3) Database: one SQLite file (plans.db / fund_horizon.db) on that server; a daily backup keeps 7 days.
   (4) Data files: CSVs and JSON in the repo's data/ folder, refreshed by GitHub robots and baked into the API image.
   (5) Collectors: a loop inside the API that fetches live market feeds every few minutes/hours.
   (6) AI layer: OpenAI is used only to pick among approved funds and to write short wording. It never calculates.
   (7) Cobalt container: a small media-download engine used only by the staff "Download Content" tool.

Q: Where is code for each part?
A: frontend/app = pages; frontend/components = reusable UI; frontend/lib = API calls and helpers.
   backend/app/api = HTTP endpoints; backend/app/engine = plan maths; backend/app/backoffice = research, data, scoring;
   backend/app/report = PDFs and charts; backend/app/ai = AI picks and checks; backend/app/config = editable rules (YAML/JSON);
   data/ = datasets; docs/ = documents; deploy/ = server scripts; .github/workflows = robots and deploy.

Q: Which languages and libraries?
A: Web: TypeScript, React, Next.js 14, Tailwind. API: Python 3.11+, FastAPI, Pydantic, SQLAlchemy, pandas/numpy, ReportLab (PDFs),
   matplotlib (charts), pypdf/pypdfium2 (statement reading). Database: SQLite (PostgreSQL adapter exists but is not used live).

Q: What is the single most important design rule?
A: Every number comes from deterministic Python code. If a value cannot be computed it is shown as "not available" with a
   reason; it is never guessed, never shown as zero and never silently filled in.


====================================================================================================
2. LOGIN, ROLES AND ACCESS
====================================================================================================

Q: How do customers log in?
A: Open https://fundhorizon.website. The landing page has a Customer box (log in or create account). After login they land in
   /account/plans.

Q: How do staff log in?
A: Click the Admin box on the landing page (goes to /login). Staff land in /backoffice.

Q: How are staff accounts created?
A: An admin adds them in Back Office > Settings > Staff & permissions. First-ever admin: run the command-line tool
   backend/app/cli/bootstrap_admin.py (it asks for the password securely; no default or committed password exists).

Q: Which roles exist and what can each do?
A: admin (everything), analyst, rm (relationship manager: sees only own clients), operations, read_only, compliance
   (sees all CRM, read-only). CRM rows are scoped by role. Compliance accounts cannot change anything.

Q: How is login protected?
A: Passwords are stored as PBKDF2-HMAC-SHA256 with 600,000 rounds. The session cookie (fh_session) is HttpOnly and Secure; the
   database keeps only a SHA-256 hash of the token. There are rate limits on sign-in and plan creation, CSRF checks on writes,
   a CORS allow-list, strict security headers and a Content-Security-Policy.

Q: What is the guest login?
A: A passwordless READ-ONLY staff session switched on by the setting FH_GUEST_LOGIN (currently "1" in the live container).
   WARNING: it exposes staff data to anyone with the link. Switch it off for real use.

Q: Are plan links private?
A: A plan is reachable by its random UUID link with no login. Treat plan links like private links.


====================================================================================================
3. THE HOME PAGE (LANDING PAGE)
====================================================================================================

Q: What is on the home page and what does it do?
A: The home page (/) is an access portal. It shows two boxes: Customer (log in or create an account) and Admin (goes to the staff
   login). Users who are already signed in are sent straight to their area (customers to /account, staff to /backoffice).
   There is no market data or research on the home page itself; research lives behind the staff login.
   Code: frontend/app/page.tsx renders the AuthPortal component (frontend/components/auth/AuthPortal.tsx).

Q: Where do the public tools live if the home page is only a portal?
A: Public pages reachable by link: /plan/new (plan wizard), /tax, /cas, /funds/compare, /funds/ask, /funds/[code], /learn,
   /knowledge, /crossword, /lead, /risk-profile?ref=... See section 15.

Q: Which settings change the home-page behaviour?
A: FH_INTERNAL_ONLY. When true, public sign-up is disabled and "/" redirects to /login or /backoffice. In the live container it
   is false, so public sign-up is allowed.
[CHECK] The home page wording and exact buttons should be confirmed on the live site; the component file has the details.


====================================================================================================
4. DATA SOURCES: WHERE EVERYTHING COMES FROM AND HOW IT IS PROCESSED
====================================================================================================

Q: What is the budget rule for data?
A: Zero extra spend. Only free or official public sources are used. If a source needs a licence, blocks bots or has no free feed,
   the system shows an honest status (ready, needs_key, manual_only, unavailable, blocked, schema_error) and offers a validated
   CSV/Excel import template instead of making numbers up.

Q: Which sources feed the mutual fund data?
A: - AMFI NAVAll.txt (https://portal.amfiindia.com/spages/NAVAll.txt): scheme master and latest NAV, 8 columns including plan and option.
   - mfapi.in (https://api.mfapi.in/mf/<code>): full NAV history per scheme (free, AMFI-derived). Latest value is compared with AMFI;
     a gap above 0.05% is flagged.
   - AMFI expense ratios (TER), collected daily.
   - Advisorkhoj: quartile ranks and up/down capture ratios (Regular plan; equity categories).
   - AMFI/SEBI reference snapshot (data/India_MF_Static_Reference_Consolidated.csv.gz) and AMC portfolio disclosures (data/mf_holdings/)
     for managers, holdings, sectors.
   - AMC websites (factsheet links via headless browser; manager profile pages).
   - Fund manager seed list (data/mf_managers_seed.csv) and manual edits by staff.
   - AUM per scheme (fetched by the dataset builder).

Q: Which sources feed PMS data?
A: APMI (Association of Portfolio Managers in India) monthly performance disclosures, the PMS universe refreshed every 12 hours; PMS
   factsheets from provider sites for the nine recommended strategies; manual CSV/XLSX import for strategies, holdings and flows.

Q: Which sources feed the market boards?
A: NSE (index levels, India VIX, option chains, FII/DII flows), ECB (euro reference rates), Cboe (US VIX), US Treasury yields, FRED
   (US yields, broad dollar index DTWEXBGS; needs a free FRED_API_KEY), FBIL/RBI and scraped India G-Sec yields, news RSS feeds.

Q: What does each source look like in the system? (Provider list)
A: backend/app/backoffice/providers/: advisorkhoj, amfi, amfi_ter, apmi, cboe, ecb, factsheets, fred, india_yields, manual, mfapi, nse,
   rss, treasury. Each one is a small adapter file.

Q: What are the "capability states" shown next to a source?
A: ready = works automatically. needs_key = needs a free API key (FRED). manual_only = official feed exists but cannot be scraped
   reliably, so staff import a file. unavailable = no legal free feed (for example licensed ICE DXY). blocked / schema_error =
   the site blocked us or its layout changed.

Q: Which data is NOT automatic?
A: NSE option chains are often blocked for scripts (HTTP 404/blocked without browser cookies); validated end-of-day CSV import
   is the fallback. APMI strategy disclosures can be imported by CSV. Licensed DXY is unavailable (a labelled broad dollar proxy is
   used and never called DXY). Index TRI series (NSE niftyindices) are NOT being ingested: NSE put the endpoint behind a login wall
   on 28-10-2026, so index-based alpha/beta/tracking error stay empty and benchmark lines use a passive index fund as proxy.

Q: What are the three ways data enters the system?
A: Way 1 - GitHub robots (scheduled workflows) fetch and commit files to the repo's data/ folder.
   Way 2 - the collector loop inside the API fetches live feeds and writes to SQLite.
   Way 3 - live look-ups when a user asks (for example the AI-picks backtest fetches NAVs from mfapi.in, cached for the day,
   with the monthly files in the image as a fallback if mfapi.in is down).

Q: What are the GitHub robots and when do they run?
A: daily-refresh.yml: weekdays 00:00 IST (18:30 UTC). Rebuilds returns for every scheme from AMFI + mfapi.in. It refuses to overwrite
      if the new file has under 90% of the old row count. Writes all_schemes_metrics.csv, category_summary.csv, nav_monthly/*.csv.
   factsheets-browser.yml: daily 08:00 IST. Headless Chromium collects factsheet download links -> data/factsheet_links/browser.json.
   manager-profiles.yml: Sundays 08:30 IST. Refreshes data/mf_manager_profiles.json.
   Also present: amc-managers-refresh.yml, holdings-refresh.yml, tri-refresh.yml (manual only, because of the NSE login wall),
   capture-ratio-refresh.yml (Advisorkhoj up/down capture -> capture_ratio.json), heavy-jobs.yml (left over, NOT part of the live system).
   deploy-web.yml and deploy-api.yml are the deploy pipelines (section 19).
   All can be started by hand: GitHub > Actions > choose workflow > Run workflow. Bot commits are made as user fh-data-bot.

Q: IMPORTANT: why does fresh bot data not show up instantly on the site?
A: A bot commit updates the repository. The live API holds a copy of the dataset baked into its Docker image, so new data reaches
   the live site on the next API deploy (which happens automatically when something is pushed to main touching backend/deploy/data).
   Live NAVs for the AI-picks backtest are the exception (fetched at request time).

Q: What does the collector loop (inside the API) fetch, and how often?
A: It wakes every 60 seconds and runs each source that is due:
   SRC_NSE_FNO (index levels, VIX, option chains, flows): 5 min.   SRC_RSS (news): 10 min.   SRC_IN_YIELDS (India yields): 30 min.
   SRC_ECB, SRC_CBOE, SRC_TREASURY, SRC_FRED: 1 hour.   SRC_AMFI, SRC_FACTSHEETS: 6 hours.   SRC_APMI (PMS universe): 12 hours.
   SRC_AMFI_TER, SRC_SCREENING (expense ratios, fund screening funnel): 24 hours.
   After a failure it retries soon, not after the full interval. Every run is logged (table collector_runs) and shown on the Data health page.
   It is switched on by FH_BACKOFFICE_COLLECTORS=true.

Q: How is the raw data processed before it is shown?
A: Mutual fund NAV pipeline (data/fundhorizon_mf_rag_dataset/build_dataset.py):
   1. Read the AMFI master; keep Regular and Direct, Growth option (IDCW/dividend options are left out so nothing is counted twice).
      Classify each scheme into Fund Horizon's own category keys (large_cap, mid_cap, ... see 6.1).
   2. Download full NAV history for each scheme from mfapi.in (parallel, with retries).
   3. Clean the series: detect NAV splits/bonus-like jumps and adjust them (recorded as "split_adjusted"); flag stale or flat NAV
      series; give each fund a data-quality label (ok, split_adjusted, others). Poor-quality funds stay out of scoring.
   4. Compute returns, volatility, Sharpe, Sortino, drawdown, rolling returns, calendar-year returns, alpha/beta/Treynor (section 5).
   5. Fetch AUM; merge Advisorkhoj capture ratios; write all_schemes_metrics.csv and monthly NAV files.
   6. At API start, the backend loads these CSVs into memory (app/data/loader.py), builds the screener table, and layers the
      scores (checklist, stars, quartiles, FH score, Next Wave) on top.
   Market data pipeline: the collector fetches, validates (units, dates, completeness) and stores observations in SQLite;
   analytics modules (analytics/yields_math.py, derivatives_math.py, pms_math.py, briefing_builder.py, attribution.py) compute
   spreads, put-call ratio, XIRR and the daily briefing text from stored numbers.

Q: What protects against bad or partial data?
A: (1) Daily refresh refuses a file under 90% of the old rows. (2) PMS/APMI readers use the newest COMPLETE month; writers refuse a
   partial scrape (a 1-row month once hid about 1,850 PMS strategies). (3) Missing values stay empty with a reason, never zero.
   (4) /health/core shows live counts and CI fails a deploy if counts drop below set floors. (5) Imports are previewed, validated
   row by row and committed atomically with rollback; leading = + - @ in cells are neutralised (formula-injection defence).


====================================================================================================
5. HOW RETURNS AND RISK NUMBERS ARE CALCULATED
====================================================================================================
All formulas below are from build_dataset.py, mf_screener.py and fh_catscore.py.

Q: How is a return for a period calculated?
A: Take the latest NAV and the NAV on or before the start date (start = latest date minus the period). Periods up to and including
   1 year are ABSOLUTE return (end / start - 1). Periods above 1 year are annualised, called CAGR: (end / start)^(1/years) - 1.
   If the fund is younger than the period (start date earlier than its first NAV), the value is blank, not zero.
   Periods shown: 1M, 3M, 6M, 1Y, 2Y, 3Y, 5Y, 7Y, 10Y and since inception. Percent values are shown to 1-2 decimals.

Q: Why are some 3Y/5Y numbers blank for a young fund?
A: A 3-year figure needs enough history. The builder produces 3Y risk numbers only from about 3.1 years of NAV. A fund with exactly
   3.0 years (example: Edelweiss Multi Cap, started 31-10-2023) therefore shows blank Sharpe, Sortino, beta, capture and 3Y CAGR
   until it has about a month more. That is genuine short history, not a data error.

Q: How are volatility, Sharpe and Sortino calculated?
A: Volatility = standard deviation of daily returns x square root of 252 (annualised).
   Sharpe = (CAGR - risk-free rate) / volatility. Sortino = (CAGR - risk-free rate) / downside deviation (only the bad days count).
   Risk-free rate in the dataset builder = 6.5%. Computed for 1, 3, 5 and 10 year windows; blank if history is shorter than the window.
   Note: the Fund Performance reports (6.8) use their own risk-free rate of 6.0% and month-end data, so their Sharpe/alpha can
   differ slightly from the screener's. This is by design (different tool, documented) - not a bug.

Q: How is maximum drawdown calculated?
A: The biggest fall from a peak to a later low. Shown for 3 years and for full history. Stored as a negative number; the FH score
   compares magnitudes.

Q: What are alpha, beta and Treynor here, and what is the catch?
A: Beta = how much the fund moves with the "market"; alpha = return above what beta predicts; Treynor = (return - risk-free) / beta.
   THE CATCH: the market used is the MEDIAN DAILY RETURN OF THE FUND'S OWN CATEGORY AND PLAN, not an index. So these are
   peer-relative and informational. True index-based alpha/beta/tracking error (columns "idx_*") stay empty until a real TRI
   series is ingested, and the screen says so. Treynor needs |beta| of at least 0.3.

Q: What are up capture, down capture and capture spread?
A: Up capture = how much of the market's gains the fund captured; down capture = how much of the falls. Higher up and lower down is
   better. Capture ratio (up/down) and spread are derived. These numbers are imported from Advisorkhoj (equity categories). A
   down capture of 0 or less, or capture above 300%, is treated as invalid, not rewarded.

Q: What are rolling returns and "rolling win %"?
A: Rolling return = the return over every possible window of fixed length sliding month by month (monthly sampling).
   "Rolling 1Y positive %" = share of 1-year windows with a return above zero (vs zero, NOT vs category).
   "Rolling 1Y win %" (roll_win_pct) = share of 1-year windows in the last 5 years where the fund beat the category median over the
   same window. "Calendar win %" = share of calendar years the fund beat the category median. "Calendar top-quartile years" =
   count of years in the top quarter. These consistency numbers are precomputed from month-end NAVs.

Q: What is the "category" and "peer group"?
A: Fund Horizon's own category keys group schemes (Equity: contra, dividend_yield, elss, flexi_cap, focused, large_mid_cap,
   large_cap, mid_cap, multi_cap, sectoral_thematic, small_cap, value. Hybrid: aggressive, arbitrage, balanced advantage, balanced
   hybrid, conservative, equity savings, multi asset. Debt: banking & PSU, corporate bond, credit risk, dynamic bond, fixed term,
   floater, gilt, liquid, medium to long, money market, other, overnight, short duration. Solution oriented: children's,
   retirement. Others: ETFs, FoF domestic, gold, index debt/equity/hybrid, international, other). A "peer group" is the same
   category AND the same plan (Direct vs Regular) so they are never mixed. Peer percentiles, category averages and quartiles all use it.

Q: What is the benchmark per category?
A: SEBI tier-1 benchmark labels are stored (for example NIFTY 500 TRI for flexi/contra/value/focused/ELSS; NIFTY 100 TRI for large cap;
   NIFTY Midcap 150 TRI; NIFTY Smallcap 250 TRI; NIFTY LargeMidcap 250 TRI; Multicap 50:25:25 TRI; CRISIL indices for debt/hybrid).
   There is no raw index series. To draw a benchmark line, the system uses the NAV of a passive index fund that tracks that
   benchmark (large cap -> a Nifty 100 index fund, mid cap, small cap, large&mid, multi cap, and a Nifty 500 fund for the rest).
   This lags the true TRI slightly (fund costs about 0.2%). Categories with no tracker cannot be compared to a benchmark.

Q: What is the "category average" and does it include the fund itself?
A: Equal-weight arithmetic mean over the peer group, and YES it includes the fund being scored (one documented policy).


====================================================================================================
6. MUTUAL FUNDS IN THE BACK OFFICE  (Menu: Mutual funds)
====================================================================================================
The Mutual funds menu has a dropdown with six pages: Fund Screener, Fund Performance, Fund Tools, Category Returns,
Investment Proposal, MF Research. Each is explained below. Any fund also has a detail page at /backoffice/mutual-funds/[code].

----------------------------------------------------------------------------------------------------
6.1 FUND SCREENER  (/backoffice/mutual-funds)
----------------------------------------------------------------------------------------------------
Q: What is the Fund Screener?
A: The main search table over every AMFI scheme in the dataset (Direct and Regular, Growth option). Staff pick a category group
   (Equity, Hybrid, Debt, Solution Oriented, Others) and a category, then sort and filter. It is the starting point for most research.

Q: What columns can be shown?
A: Fund, Category, Plan, FH Checklist Score /100, FH Star Rating, Quartile (computed), 1Y return, 2Y/3Y/5Y CAGR, Sharpe 3Y,
   Sortino 3Y, Alpha 3Y and Beta 3Y (vs category median), Volatility 3Y, Max drawdown 3Y, Up/Down capture 3Y and capture spread,
   Calmar 3Y, TER gap vs category+plan median, Expense ratio, AUM, Fund age, Rolling 1Y positive %, percentile columns for
   Sharpe/Sortino/Alpha/CAGR, Rolling 1Y win %, Calendar top-quartile years, Calendar win %, downside deviation, SIP CAGR 3Y/5Y,
   and index-based alpha/beta/tracking error (empty until TRI data exists). Also FH score, rating, coverage, signal, Next Wave score.
   Column picker and CSV/Excel export are available. Tables load 100 rows by default.

Q: What does the search box (universal search) do?
A: Finds funds by name or code across the dataset (backoffice/search.py, UniversalSearch component) and opens the fund drawer or page.

Q: What is the screening funnel?
A: A sequential filter engine (backoffice/screening/funnel.py, service.py, quartiles.py, ratios.py): step-by-step filters that remove funds
   until a shortlist remains, then rank survivors by an equal-weight z-score of Sharpe, Sortino, capture spread and rolling
   consistency (weights can be changed). Funds missing fields from imports (manager name, tenure, expense ratio) are flagged
   "needs_data"; funds whose metric cannot be computed because of short history are dropped as "insufficient history". The nightly
   refresh (SRC_SCREENING) runs it. The UI parts are ScreeningFilters, ScreeningFunnel, ScreeningTable, ScreeningFundDrawer.

----------------------------------------------------------------------------------------------------
6.2 FH CHECKLIST SCORE (/100) AND FH STAR RATING  (the simpler, older scores in the Screener)
----------------------------------------------------------------------------------------------------
Q: How is the FH Checklist Score calculated?
A: Four "pillars", each worth up to 25 points, each the average of the fund's PEER PERCENTILES (rank inside same category and plan,
   ties share the average rank):
   - Performance: 1-year return, 3-year CAGR, 5-year CAGR (higher is better).
   - Risk vs Reward: 3Y Sharpe, 3Y Sortino, 3Y max drawdown (smaller fall is better), 3Y volatility (lower is better).
   - Portfolio: fund size (AUM) and 3Y alpha.
   - Operations: cost (expense ratio, weight 60%) and fund age (weight 40%, age counts up to 5 years).
   Each pillar is labelled Good if it earns 19+ points of 25, Fair if 12-18, otherwise Weak. Total = sum of pillars, 0-100.

Q: How is the FH Star Rating calculated?
A: From a Morningstar-style weighted Sharpe: 3Y Sharpe 20%, 5Y 30%, 10Y 50% (missing windows are re-weighted). Funds are ranked
   as a percentile inside category + plan. Above the 90th percentile = 5 stars, above 67.5 = 4, above 32.5 = 3, above 10 = 2,
   otherwise 1. It needs at least 3 funds in the peer group. Funds under 3 years old get a PROVISIONAL rating from their 1Y Sharpe
   (needs 5+ peers) and the screen flags it. Stale or flat-NAV funds stay unrated. This is FH's own rating, not Morningstar's.

----------------------------------------------------------------------------------------------------
6.3 QUARTILE RANKINGS
----------------------------------------------------------------------------------------------------
Q: What is a quartile?
A: Funds in a category+plan are ranked by return and split into four equal groups. Quartile 1 (Q1) = top quarter, Q4 = bottom
   quarter. Formula: quartile = int((rank - 1) / number_of_funds x 4) + 1, with tied funds sharing average rank.

Q: Where do FH quartiles come from?
A: A cascade, first available wins: (1) EXTERNAL = Advisorkhoj / manual value; (2) COMPUTED by Fund Horizon from month-end NAVs;
   (3) unavailable. The source is shown next to the value.
   Advisorkhoj gives trailing 1Y, 3Y, 5Y quartiles (current quarter) and the last 5 calendar years, for Regular plans and EQUITY
   categories only (the 12 equity category labels). Advisorkhoj publishes NO Direct-plan quartiles.
   Computed quartiles cover YTD (year to date), previous calendar year (PY1) and the year before (PY2) per category+plan, and need at
   least 8 funds in the peer group; otherwise "unavailable".

Q: What are the quartile screens?
A: In Fund Tools > Rankings: "Quartile ranking - annual", "Quartile ranking - quarterly", "Top quartile funds". On the fund detail page and
   MF Research: quartile rank table (trailing and calendar years). The components are MfQuartileRankings, MfQuartileAnnual, FundQuartile.

Q: Why does a fund show no quartile?
A: Not an equity category, a Direct plan (Advisorkhoj has none), fewer than 8 peers for the computed method, or the fund is too new
   to have those calendar periods. The page shows "unavailable", never a made-up value.

----------------------------------------------------------------------------------------------------
6.4 THE FH SCORE (0-100)  - the main scoring model
----------------------------------------------------------------------------------------------------
Where: backend/app/backoffice/fh_score.py (filters), fh_catscore.py (ratio scoring against peers), config in data/fh_score_config.json
(overrides) with defaults inside fh_score.py. The score is deterministic: same data in, same score out. The "FH Score" panel and
the "explain" view in the UI show every filter's points and why.

Q: What are the five filters and their weights?
A: Default weights (total 100) when the optional drawdown filter is OFF:
   Filter 1 History 20 | Filter 2 Quartile consistency 20 | Filter 3 Risk-adjusted ratios 25 | Filter 4 Outperformance 20 |
   Filter 5 Excess return 15.
   If the drawdown filter is switched ON: History 20, Quartile 20, Ratios 20, Outperformance 15, Excess 15, Drawdown 10.
   Weights must always add to 100 or the config is rejected.

Q: Filter 1 - Fund manager and history. How?
A: Two parts averaged: manager tenure divided by 3 years, and fund age divided by 5 years, each capped at 100%. So a manager with 3+
   years and a fund 5+ years old earns full 20 points. Missing manager data earns 0 for that part and lowers coverage.
   [PROVISIONAL] The business source's two history criteria were undefined; the owner delegated the call. There is also a "custom"
   score that judges Filter 1 on manager tenure alone (tenure >= 3 years = full credit; below that scales by tenure/3).

Q: Filter 2 - Quartile consistency. How?
A: Looks at the fund's calendar-year quartiles: YTD (weight 25%), previous year (37.5%), year before (37.5%). Points per quartile:
   Q2 and Q3 = 1.0 (best), Q1 = 0.6, Q4 = 0. The order is intentional: the model prefers steady upper-middle funds over last year's
   top performer. If the fund is in Q2/Q3 in at least 2 periods it earns FULL credit. A period before the current manager's start
   date is flagged (never silently credited to the current manager).
   [PROVISIONAL] points, period weights and the two-period rule are proposed defaults.

Q: Filter 3 - Risk-adjusted ratios. How?
A: Capture, Sortino and Sharpe are each scored by PEER PERCENTILE in the same category+plan across 1, 3 and 5 years (period
   weights 20%/40%/40%). Component weights: capture 50%, Sortino 30%, Sharpe 20% (with drawdown ON: 40/35/25). Mode "B" (live) also
   adds a bounded bonus (up to 15% of the component maximum) when Sharpe or Sortino is above 1.0. Mode "A" is percentile only.
   Minimum 5 peers; below that the metric is unscored and coverage falls (never scored as poor). Down capture <= 0 is not scored.
   Beta and Treynor are shown for information only (no preferred direction is defensible).
   History: the earlier absolute-threshold scoring was removed on 30-10-2026; data/fh_scoring_baseline_legacy.json keeps old scores for reference.

Q: Filter 4 - Benchmark and category outperformance. How?
A: Six yes/no tests: fund return vs benchmark proxy for 1Y, 3Y, 5Y, and fund return vs category average for 1Y, 3Y, 5Y.
   Points = share of tests passed / 6. A tie counts as a FAIL (strict "beats"). Each failure also adds a penalty (below).

Q: Filter 5 - Magnitude of excess return. How?
A: Excess = fund return minus category average for 1Y, 3Y and 5Y. It is scaled by how spread-out the peer returns are (standard
   deviation) so beating a tight category by a little counts more than beating a wild one. Score = 0.5 + 0.5 x excess / (1.5 x
   peer standard deviation), limited to 0-1, then weighted by period (20/40/40). Needs 5+ peers.

Q: What is the optional drawdown filter?
A: Compares the fund's 3Y max-drawdown size with the category+plan average. Smaller fall than peers scores higher (band 50%).
   Off by default.

Q: What are penalties and the consistency adjustment?
A: Penalty: each failed outperformance test costs 1.5 points, growing for repeated failures (exponent 1.25: each extra failure costs more
   than the last). Consistency adjustment [CHECK which factors count in fh_score.py score_frame; config: 0.7+ is strong, under 0.4 is weak]: bonus +1.5 per strong factor beyond two
   (maximum +5); penalty -2 per weak factor (maximum -8). [PROVISIONAL] all of these are proposed defaults.
   Final score = base score - penalties + adjustment, limited to 0-100.

Q: How are coverage and missing data treated?
A: "Missing data never scores as a value and is never redistributed." A missing component earns 0 points and COVERAGE (share of
   weight with real data) is reported. A filter needs at least 50% of its own coverage. A rating needs 60% total coverage; the
   recommendation gate needs 80%. Separate machine-readable flags: data status (complete, partial, insufficient_history,
   missing_series, insufficient_peers, stale_or_bad_data) and review status (none, investment_review_required, data_incomplete).

Q: How does the score become stars and Buy/Hold/Sell?
A: Stars: score above 80 = 5, above 65 = 4, above 50 = 3, above 35 = 2, else 1 (needs 60% coverage). Signal mapping [PROVISIONAL]:
   4 or 5 stars = Buy, 3 = Hold, 1 or 2 = Sell, and "Needs review" when rating is missing, category unsupported or coverage < 60%.
   The UI also lists 2-3 plain-language reasons behind each signal. Flags: "Outstanding" at score 90+, "Poor" under 40,
   "Concentration" (one factor supplies 70%+ of points), "Inconsistent" (large spread across factors).
   The signal is an INTERNAL screening label, not advice and not a client suitability view.

Q: Does a high FH score automatically add a fund to FH Recommended?
A: No. recommend.auto_enabled is false. The gate (when enabled) is score >= 80 and coverage >= 80%, Regular plan only.
   Today the list is curated by people (see 6.5).

Q: Known calibration warning?
A: Moving from the old absolute-threshold scoring to percentile scoring lifted the average score by about 12 points and moved roughly
   0 -> 146 funds to "Buy". That is a level shift, not better selection. The 80-point threshold and star bands were designed for
   the old scale. Recalibrating (or keeping legacy) is a business decision still open. See docs/FH_SCORING_METHOD.md and
   docs/FH_SCORING_COMPARISON.md.

----------------------------------------------------------------------------------------------------
6.5 FH RECOMMENDED LIST AND ITS HISTORY
----------------------------------------------------------------------------------------------------
Q: What is the FH Recommended list?
A: The approved set of funds the firm stands behind (Regular plan, Growth). Stored by AMFI scheme code in
   backend/app/backoffice/fh_recommended.py (curated seed of 30 mutual funds across Large cap, Large & mid, Mid, Small, Multi, Flexi,
   Sectoral, Multi-asset) plus staff additions/removals saved in data/recommended_overrides.json and an auto file
   (data/fh_auto_recommended.json, unused while auto is off). Only the PICK is stored; every number shown comes from live feeds.
   The AI fund picks can ONLY choose from this list.

Q: How do staff change the list?
A: On a fund's page use "Toggle FH Recommended" (admin). Adding or removing needs a written reason. Every change is recorded.

Q: What is the recommendation history?
A: backoffice/fh_history.py keeps episodes, an append-only event log (Added, Reviewed, Updated, Removed, Re-added) and immutable
   snapshots (SQLite triggers block UPDATE/DELETE; corrections are new versions). Funds already on the list got a "migration"
   snapshot with no invented date, score or reason. Views: snapshot as of a date (never reconstructed), then-versus-now, outcome
   after a recorded date (while recommended / after removal), and reconstructed trailing returns (labelled; scores are never
   reconstructed). Limits: month-end NAV only; category outcomes use today's peers (survivorship bias); no TRI; mandate changes and
   mergers not tracked; auto-score-driven list changes are not logged (none occur).

Q: Where do factsheets for recommended funds come from?
A: MF_FACTSHEET_SOURCE maps each pick to the publisher's factsheet source (ICICI, DSP, Invesco, Nippon, HSBC, HDFC, Kotak, Edelweiss,
   WhiteOak, Bandhan, Helios, Mirae). A pick with no automated source says so on screen (360 ONE and Sundaram publish no
   public factsheet download).

----------------------------------------------------------------------------------------------------
6.6 FH NEXT WAVE
----------------------------------------------------------------------------------------------------
Q: What is FH Next Wave?
A: A forward-looking SCREEN that sits ON TOP of the FH score and never changes it. It hunts for "the next multi-bagger": funds that are
   in quartile 2 or 3, are climbing, show improving and steady performance, and whose size still lets the manager add value. It
   deliberately gives past return only a small share, because high returns alone would just rank last year's winners first
   (version 1 weights are kept in fh_next_wave_v1.py). It is a screen, NOT a forecast. Code: fh_next_wave.py (score),
   fh_next_wave_detail.py (drill-down data). UI: NextWavePanel, NextWaveMethod, NextWaveDetail.

Q: What are the seven parts and their weights?
A: Quartile 35, Momentum 10, Acceleration 15, Consistency 15, Risk skill 10, Size 10, Cost 5 (total 100). Each part is the average of
   its inputs:
   - Quartile (35): "level" = where the fund ranks now (Q1 0.75 points, Q2 1.0, Q3 0.9, Q4 0.2, averaged over YTD 25% / PY1 37.5% /
     PY2 37.5%) and "trend" = how many quartiles it climbed from oldest to latest period (Q4->Q1 = 1, no move = 0.5, Q1->Q4 = 0).
   - Momentum (10): 1-year return and 3-year CAGR.
   - Acceleration (15): 3Y CAGR minus 5Y CAGR (positive = getting better).
   - Consistency (15): rolling 1Y win % and calendar-year win % (both vs category median).
   - Risk skill (10): 3Y alpha, 3Y Sortino, 3Y max drawdown.
   - Size (10): "AUM fit" - 1.0 inside a category's sweet spot, fading below it and by 0.4 per doubling above it, never below 0.2.
     Sweet spots in Rs crore: small cap 500-10,000; mid 1,000-30,000; large 1,000-100,000; large&mid 1,000-50,000; flexi 1,000-100,000;
     multi 1,000-60,000; sectoral/thematic 300-8,000; focused and ELSS 500-40,000; default 500-100,000.
   - Cost (5): expense ratio (lower is better).

Q: How is the score produced?
A: Most inputs become PEER PERCENTILES inside the fund's category+plan (quartile level/trend and AUM fit are already 0-1 scores and are
   used as they are). Each part = mean of its inputs x its weight. Missing inputs are DROPPED and the remaining weights re-spread
   (a missing input never counts as zero). Raw score = earned points / available weight x 100.
   Confidence = 0.5 + 0.5 x (years of history / 5), capped at 1, so a 3-year-old fund keeps 80% of its own score. Final Next Wave
   score = confidence x raw + (1 - confidence) x 50 (pulled toward the middle, not excluded).
   Eligibility: at least 3 years of history, at least 8 peers in category+plan, at least 60% of weights present; otherwise
   a reason is shown ("Needs 3 years of history", "Fewer than 8 peers...", "Too many inputs missing"). PASS = score of 70 or more.

Q: What are the results today and how good is it, honestly?
A: Comparison (Regular plan, equity categories, 239 funds): 33 pass Next Wave; 23 have FH score 80+; 15 are in both; 20 are FH
   Recommended; 7 are both Recommended and Next Wave. Next Wave surfaces many funds under 5 years old that the FH score cannot rate
   (13 of 92 young funds pass Next Wave vs 0 for FH score 80+).
   Backtest (docs/FH_BACKTEST.md, point-in-time, top 20% of each category vs category median): Next Wave 12-month average excess
   +0.32 points a year (52% beat the median, small and not statistically strong); 36-month -0.30 (47%). Simply ranking by last-year
   return did slightly better in the test. Conclusion to tell clients and staff: it is a research SCREEN to prompt a closer look,
   not a proven predictor. Do not present it as a forecast.

Q: What does the drill-down show?
A: For every input: tiles, plain insights, a chart and a table of the history, and the peer ranking. Example: rolling windows won, longest
   winning and losing streak, 12-month window edge bars, calendar-year returns. History uses month-end NAV and the monthly median
   return of the category (same basis as the precomputed consistency columns, so totals match the table).

----------------------------------------------------------------------------------------------------
6.7 FUND DETAIL PAGE  (/backoffice/mutual-funds/[code])
----------------------------------------------------------------------------------------------------
Q: What does a fund page contain?
A: NAV history and NAV chart; Returns across horizons; Risk at a glance; FH score (with explain); Fund manager; Identification &
   settlement details; Toggle FH Recommended; Consistency of returns; Risk against peers; Peer comparison; Returns calculator;
   Asset allocation; Sector allocation; Holdings; Research coverage; Factsheets; Research & external links; Compare funds; Frequently
   asked questions; Quartile tables; Recommendation history (FhHistoryPanel); Next Wave breakdown; a one-pager PDF (MfOnePager).
   Metric names open an explainer (MfMetricExplain) that says how the number is built.

----------------------------------------------------------------------------------------------------
6.8 FUND PERFORMANCE  (/backoffice/mutual-funds/performance)
----------------------------------------------------------------------------------------------------
Q: What is it?
A: A set of report tabs (built to match the advisor tool the team used before): trailing returns, annual returns, returns comparison,
   lumpsum returns, consistent performers, comparison with asset classes, monthly/quarterly returns, top performing fund and
   point-to-point returns. Every report is a generic table with optional grouped columns and a note.

Q: What rules apply?
A: Up to 5 funds and 5 date ranges per report. Dates use month-end NAV (no daily NAV in the dataset). Returns under 1 year are
   absolute; 1 year and above are annualised (CAGR). Risk-free rate for Sharpe/alpha = 6.0%. Asset-class comparison uses
   index-fund, gold-fund and debt-category proxies. Categories are Fund Horizon's own. Launch dates come from the first NAV in the data.
   Footnote: "Past performance may not be sustained."

----------------------------------------------------------------------------------------------------
6.9 FUND TOOLS  (/backoffice/mutual-funds/tools)
----------------------------------------------------------------------------------------------------
Q: What tools are inside and how do they work?
A: A catalogue of calculators over real fund NAV history (fund_tools.py; each tool declares its own input form). Groups:
   SIP / STP / SWP: SIP returns; SIP with annual increase (top-up); Top performing SIP funds in a category; SWP returns; SWP with annual
     increase; Top SWP funds; SWP with multiple schemes; STP returns; STP with annual increase; STP profit-only transfers.
   Rolling returns: against category median; against a benchmark; multi-fund.
   Advanced tools: common stocks across funds; portfolio overlap (shared holdings); capture ratios by category; NAV changes; latest NAV;
     historical NAV; drawdown now; drawdown recovery vs a benchmark; ELSS vs PPF.
   Benchmark tools: benchmark returns (SIP/lumpsum), benchmark NAV, benchmark SWP, STP, rolling.
   Rankings: volatility ranking, risk-adjusted ranking, annual quartile ranking, quarterly quartile ranking, top-quartile funds.
   Method: SIP/STP/SWP simulate dated cash flows on month-end NAV, with a settable frequency and date range; the answer is the
   annualised return XIRR of those dated flows (xirr needs at least one outflow and one inflow). Dates must be inside the fund's history,
   otherwise a clear message says which date is too early. Percent results are labelled.

----------------------------------------------------------------------------------------------------
6.10 CATEGORY RETURNS  (/backoffice/mutual-funds/category-returns)
----------------------------------------------------------------------------------------------------
Q: What is it?
A: Category-wise return tables (average/median/best/worst by category over standard periods) for a chosen NAV date, with JSON,
   Excel and PDF downloads. Uses the same month-end NAV and category definitions as the screener.

----------------------------------------------------------------------------------------------------
6.11 INVESTMENT PROPOSAL  (/backoffice/mutual-funds/proposal)
----------------------------------------------------------------------------------------------------
Q: What is it and what modes exist?
A: A tool to build a client proposal PDF. Modes: Lumpsum, Lumpsum Custom, SIP, SIP Custom, STP, SWP, Lumpsum + SIP. (Original design was
   reverse-engineered from the advisor tool the firm used.)

Q: How does it choose the funds?
A: 1. Staff enter amount, horizon in years and risk level (Conservative, Moderately Conservative, Moderate, Moderately Aggressive,
      Aggressive). Minimum lumpsum Rs 5,000; minimum SIP Rs 500.
   2. A 5 x 5 grid (horizon band x risk level) gives the category mix across ten buckets: Debt-Liquid, Debt-Short Duration,
      Debt-Long Duration, Hybrid-Conservative, Hybrid-Aggressive, Equity-Large cap, Flexi cap, Mid cap, Small cap, Large & Mid cap.
      Horizon bands: up to 2 years, up to 4 years, 5 years and above (the original treated 5-7, 8-15, 15+ identically).
      Example: horizon band 3 + Moderate = Hybrid-Aggressive 30%, Large 30%, Mid 10%, Flexi 15%, Large&Mid 15%.
   3. Small amounts (Rs 50,000 or less) collapse categories (smallest categories merge) to avoid tiny pieces.
   4. Schemes are picked per category: ONE scheme per category when its share is 15% or less, TWO when above 15%. Ranked by the FH
      score (the original used Advisorkhoj ratings).
   5. Amounts are rounded to the nearest Rs 1,000, the last scheme takes the remainder.
   6. Expected portfolio return = weighted category expected returns (data/proposal_expected_returns.json), rounded to 2 decimals;
      future value = round-up of amount x (1 + r)^years.
   7. Output tables: allocation, trailing returns, rolling returns (month-end NAV), and holdings (from the shipped portfolio-disclosure
      snapshot, partial coverage shown). Download as PDF.
   Output is illustrative, with disclosures on every page.

----------------------------------------------------------------------------------------------------
6.12 MF RESEARCH  (/backoffice/mutual-funds/research)
----------------------------------------------------------------------------------------------------
Q: What is MF Research (V2)?
A: A wide research table plus per-fund research views. It adds columns the screener does not show and keeps data strictly honest
   ("a missing input yields None plus a reason, never 0, never a fabricated figure"). It also uses the wording "Marked pick" rather than
   "pick".

Q: What extra things does it compute?
A: Portfolio look-through (holdings, sector mix), consistency metrics (rolling win %, calendar win %, top-quartile years), downside
   deviation, SIP CAGR 3Y/5Y, co-manager handling and manager tenure (parses AMFI SSD text like "Managing Since <date>"), fund
   operations (TER gap vs category median), client overlap (which clients hold the fund), and true-index metrics (alpha, beta, tracking
   error, information ratio vs TRI) which stay NULL until a real TRI series exists (NSE login wall).
   All formulas are pure functions in mf_research_v2.py so they can be unit-tested without a database or network.

----------------------------------------------------------------------------------------------------
6.13 PORTFOLIO SCREENING (upload a client statement)
----------------------------------------------------------------------------------------------------
Q: What does it do?
A: Staff upload a client's CAMS, KFintech, CDSL or NSDL CAS PDF. It is parsed IN MEMORY (PDF and password never stored). Each holding is
   matched to the canonical AMFI scheme by ISIN, then scheme code, then close name match, preserving Direct vs Regular and
   Growth vs IDCW. Each holding gets the FH score /100, stars, Buy/Hold/Sell signal and short evidence reasons. Component:
   MfPortfolioScreen; engine: portfolio_screen.py. A fund that cannot be matched is shown as unmatched, never guessed.

----------------------------------------------------------------------------------------------------
6.14 FUND MANAGERS AND HOLDINGS DATA
----------------------------------------------------------------------------------------------------
Q: Where do fund manager names and start dates come from?
A: manager_resolver.py merges sources into table mf_managers, never overwriting a staff edit. Order of trust (first hit wins per scheme):
   (1) rows already stored (manual import / earlier sync); (2) data/mf_managers_seed.csv; (3) cached CSVs in data/mf_manager_cache/;
   (4) AMFI/SEBI reference snapshot; (5) the sibling plan of the same fund (Direct <-> Regular). Each row keeps its source and
   sync time. Sites whose terms forbid scraping (for example Groww's API) are NOT fetched. Staff can also import a CSV (template:
   docs/mf_managers_template.csv) or edit in the manager drawer (MfManagerDrawer). Manager profile pages are refreshed weekly.

Q: Where do holdings and sectors come from?
A: Monthly AMC portfolio disclosures, ingested by backend/scripts/ingest_holdings.py into data/mf_holdings/ CSVs with a manifest. Columns:
   scheme_code, holding_name, isin, sector, weight_pct, instrument_type (equity, debt, mf_units, cash, other). Sector is the
   disclosure's own Industry column, never inferred. Cash rows land in "Unclassified". Regular and Direct plans share one portfolio.
   Coverage is partial and the screen says so.


====================================================================================================
7. PMS TRACKER  (/backoffice/pms)
====================================================================================================
Q: What is the PMS tracker and what are its tabs?
A: Research and tracking of PMS (portfolio management services) strategies and client PMS accounts. Tabs (cards on the page):
   - All strategies: every PMS strategy (from the APMI universe) with returns, AUM, FH rating and signal, sortable and searchable.
   - FH Recommended: returns: the recommended strategies against the chosen benchmark, period by period.
   - FH Recommended: details: structure, fees, manager and inception for each recommended strategy.
   - Client accounts: client PMS accounts with XIRR, cash flows and high-water-mark fee checks.
   Extras: PMS matrix (compare strategies side by side), strategy drawer, manager drawer, methodology modal, and a document modal
   to parse a provider factsheet/disclosure document (pms_doc_parser.py).

Q: Which nine PMS strategies are FH Recommended?
A: (APMI strategy id) 174 Stallion Asset Core Fund; 781 ICICI Prudential PMS Value Strategy; 606 Buoyant Opportunities PMS;
   1193 Carnelian Capital Compounder Strategy; 2512 Abakkus Emerging Opportunities Approach; 731 360 ONE Multicap PMS;
   325 Sundaram S.E.L.F; 324 Sundaram SISOP; 327 Sundaram Rising Star. Benchmark used: BSE 500 TRI.
   Factsheet sources are connected for Stallion, Abakkus, Carnelian, ICICI PMS Value, Buoyant; 360 ONE and Sundaram show performance on-page
   only (no public download).

Q: Where does PMS data come from?
A: APMI monthly performance disclosures (strategy returns, AUM, benchmark) refreshed every 12 hours by the collector, with manual CSV/XLSX
   import available (columns: provider_name, strategy_name, investment_approach, aum_crore, return_1m_pct, return_1y_pct,
   return_3y_cagr_pct, benchmark_name, report_month). Imports have preview, row validation and atomic commit. Readers always use the
   newest COMPLETE month.

Q: How is the PMS score calculated?  (pms_screen.py, policy version 1.0.0-provisional)
A: Score out of 100 from three blocks:
   1. Benchmark-relative return (40 points): 1Y alpha and 3Y alpha vs the benchmark. For each: alpha >= 10 points = 20 points;
      0 to 10 = 14 + (alpha/10 x 6); slightly behind (down to -5) = 8; worse = 3 (1Y) or 2 (3Y).
   2. Consistency (30 points): share of reported horizons (1M, 3M, 6M, 1Y, 3Y) with positive return x 30. Needs at least 3 horizons.
   3. Downside protection and scale (30 points): up to 15 for resilience in the latest month when the benchmark fell (beat it = 15,
      lagged = 5, benchmark not down = 10); up to 15 for disclosed AUM (>= Rs 1,000 crore = 15, >= 200 crore = 10, else 5).
   Bands: 80+ = 5 stars Buy; 65-79.9 = 4 stars Buy; 50-64.9 = 3 stars Hold; 35-49.9 = 2 stars Sell; under 35 = 1 star Sell.
   "Needs review" if 1Y or 3Y return is missing or two or more inputs are missing. Up to 3 plain reasons are shown.
   Label shown in app: "Internal screening signal only. Does not constitute transaction instruction or client suitability assessment."
   [PROVISIONAL] the whole PMS policy is provisional. [CHECK] The code currently holds default BSE 500 TRI benchmark returns for
   September 2026 (1M -5.57, 1Y -2.33, 3Y +9.20, since inception +13.72) used when no live benchmark values are passed in; refresh
   these or wire live benchmark data before relying on later months.

Q: How is client PMS performance tracked?
A: pms_math.py computes XIRR from dated cash flows, Modified Dietz (when an opening value and period are known), CAGR (only for 90+ days
   with no external flows) and high-water-mark fee estimates. Anything that cannot be computed shows "Not available" with the reason.

Q: What are the Next Wave and FH score equivalents for PMS?
A: None. Next Wave and the FH score apply to mutual funds only.


====================================================================================================
8. EQUITIES, FINANCE DESK, TRADE
====================================================================================================
Q: What is Equities (/backoffice/equities)?
A: NSE stock search and live quotes pulled from Yahoo Finance (free, unofficial). It can occasionally fail or be delayed. A quirk: Yahoo
   rejects requests without a normal user-agent string.

Q: What is the Finance Desk (/backoffice/finance-desk; customer version /account/finance)?
A: A personal-finance summary: the person types income, expenses, debts and savings (no bank link, no third party). Python arithmetic
   (finance_calc.py) produces the numbers; the AI only explains them and its text is dropped in favour of the fixed one if it quotes a number
   we did not compute or uses banned wording. Staff view available for use with clients.

Q: What is the Trade desk (/backoffice/trade)?
A: A staff pipeline for NSE cash-equity day trading, PAPER (simulated) by default. Modules: scanner (daily chart and ORB opening-range
   breakout setups), universe, entry planning, exit plan, pre-trade risk checks (order validation, fresh-data limit of 15 minutes, order
   types market/limit/stop/stop-limit), budget, alerts, news, a "time machine" replay, a broker adapter and a store. Treat as
   experimental; no real orders unless someone deliberately configures a live broker. Not part of the core product.


====================================================================================================
9. CRM, CUSTOMER CHAT, SERVICE DESK
====================================================================================================
Q: What does the CRM hold?  (/backoffice/crm)
A: Households, contacts, leads, opportunities, cases, KYC, holdings, SIPs, insurance, fixed deposits, PMS accounts, mandates, campaigns,
   commissions, reports and CSV import. Detail pages exist for each household, contact, lead and opportunity. Code: crm_core.py,
   crm_extras.py, crm_phase3.py, crm_products.py, crm_reports.py, crm_auth.py (who sees which row), tables defined in models and repo_crm_*.py.
   Alembic migrations 0003 (CRM core) and 0004 (CRM products & compliance).

Q: Who sees what in the CRM?
A: Admin and compliance see everything (compliance is read-only); an RM sees only the households assigned to them/their team.

Q: How do leads arrive?
A: Staff create them, or visitors scan a QR code and use the public Crossword (/crossword), Lead form (/lead) or the risk-profile link
   (/risk-profile?ref=...). Public lead endpoints validate input and rate-limit; the lead lands in the CRM with its source.

Q: How does customer chat work?
A: Customers write at /account/messages; staff reply in Back Office > Customer chats (/backoffice/chats). Guest login cannot use staff chat.

Q: What is the Service desk? (/backoffice/service-desk)
A: One place for incoming client service queries and completed work, plus the monthly-report send tracker. A query has a client name, a
   category (operational, recommendation/investment or other; "other" needs free text) and notes whether it was dictated or typed.
   Same access rules as the CRM.


====================================================================================================
10. OPERATIONS  (/backoffice/operations)
====================================================================================================
Q: What is in Operations?
A: A launcher with: Form filling, Paperwork Processing, Client report, Monthly valuation, Calculators, Emails, Report preview, Filings
   register, Download Content, Portfolio review.

--- 10.1 Form filling (official forms)
Q: How do forms work and what is the rule?
A: Forms are the PUBLISHERS' OWN PDFs (CAMS, KFintech/Karvy, PMS, AMCs), listed in data/official_forms.json. Entries, ticks and the
   signature are drawn onto the original PDF (PdfFormFiller + SignaturePad on screen, pdf_fill.py in the backend). NEVER generate a
   lookalike of an RTA/AMC/PMS form, never invent a form code and never call a generated document "official". If no official PDF
   exists, link the publisher's page. A filed form is recorded in the filings register and can be emailed to the client.
Q: How is the form list refreshed?
A: Run "make forms" on a dev machine with visible Chrome (it harvests each AMC's forms page, rebuilds and link-checks the list). Headless Chrome
   is blocked by several AMC sites so there is no CI job. To add an AMC: add its page to AMCS in scripts/harvest_amc_forms.mjs, AMC_PAGES in
   backend/scripts/build_official_forms.py and AMC_ORDER in frontend/app/backoffice/operations/page.tsx. NEVER bypass or solve a
   CAPTCHA; for a gated site (Kotak) run with a human at the window or link only the forms page. Handoff notes: docs/HANDOFF_AMC_FORMS_BATCH2.md.

--- 10.2 Paperwork Processing
Q: What is it?
A: Monthly bucket reports built from client statements. The report is SAVED first, then emailed, so a failed or unconfigured email never loses
   the report. A successful email is also logged. It can split a distributor "Summary Report" bundle (MF summary, each PMS factsheet, direct
   equity page) and uses the printed portfolio XIRR from the dashboard page, labelled as provider-printed.

--- 10.3 Client report
Q: What does it do?
A: Upload any statements/factsheets, compute XIRR and investment matrices, render the Fund Horizon consolidated PDF, and push to the CRM
   and email.

--- 10.4 Monthly valuation  (/backoffice/operations/valuation)
Q: What is it?
A: Consolidates one client's monthly statements (FundsIndia MF, ProAffluence PMS, Stallion PMS) into a reconciled, approved,
   immutable snapshot and one consolidated PDF per client-month. Docs: docs/MONTHLY_VALUATION.md.
Q: What is the workflow?
A: Create a batch (client, month, valuation date) -> upload statements (many files; PDF passwords used in memory only) -> Process
   (extract) -> Review extracted records -> Validate & reconcile -> resolve warnings / override errors (admin, with a reason of 10+ characters)
   -> admin attests cash-flow completeness -> Approve (writes snapshot, can generate PDF v1) -> download PDF, month-end pack ZIP, or email
   (respecting the client's opt-out). History per client lists snapshots and report versions.
Q: What rules does it enforce?
A: - Accounts are never merged; securities match by account + ISIN. - Cash is added only when the provider's own total proves it is
   separate. - Consolidated XIRR = combined dated external flows + each account's closing value at its own valuation date; provider XIRRs
   are never averaged. - Internal transfers (matching in/out pair within one day) are excluded from external flows; unpaired ones block
   approval until confirmed. - Modified Dietz only if every account has an opening value; CAGR only for 90+ days with no flows; otherwise
   "Not available" with the reason. - Missing source values stay empty. - Approval needs validation run after the last change and no
   failed error check. - Approved snapshots, report versions and the audit log are APPEND-ONLY (database triggers): a correction is a new
   revision batch. - Identical files (SHA-256) are refused; same provider + account + statement date twice is a blocking duplicate. - A
   client identity check searches the PDF for the CRM client's name. - Files are stored content-addressed in a private folder, never
   in a web root. - Tolerances: Rs 1.00 absolute, 0.05% relative, row tolerance 0.5, month-on-month threshold 15%, date gap 3 days.
   Approval is IRREVERSIBLE; ask twice.
Q: What can it read?
A: Text-layer PDFs and Excel/CSV via header-driven column mapping. NO OCR: scanned/image PDFs are flagged for manual review. Layouts verified
   on two real demo statements (FundsIndia folio-wise report, distributor Summary Report bundle, PMS factsheet). The three provider adapters
   are still "verified = False" until a person checks each against real statements (checklist in the doc). Factsheet pages for MF
   lines are cut from the AMC's own PDF as Annexure D when the registry is populated.
Q: Are the client files private?
A: Yes: stored under the data volume (valuation_private/, permissions 0700/0600), reachable only through authenticated, client-scoped
   endpoints. Back up that folder separately (the daily SQLite backup does not include it).

--- 10.5 Calculators  (/backoffice/operations/calculators)
Q: Which calculators exist?
A: About 30, in groups. SIP & investing: SIP value, Step-up SIP, SIP to reach a target, Lumpsum value, Lumpsum + SIP, Impact of 1% return.
   Goal planning: Financial goal, Child education, Retirement, Lumpsum needed for a target, Goal setting, Future cost with inflation, NPS,
   Composite goal planner. Withdrawals: SWP how long it lasts, SWP with tax. Returns & allocation: CAGR, Portfolio rebalancing, Compounding,
   Asset allocation. Loans & deposits: EMI, RD, FD, PPF, Home loan vs SIP. Protection: Human life value. Tax: Capital gain with Cost
   Inflation Index. Planning: Net worth, Save more by spending less. Each has charts and an export (calcExport/xlsxFromTables).

--- 10.6 Emails, Report preview, Filings register, Download Content, Portfolio review
Q: What are these?
A: Emails = templates and send dialog for client mail (mailer.py; needs mail settings on the server). Report preview = view reports before sending.
   Filings register = log of every form filed/sent. Download Content = staff-only proxy to the cobalt media-download container
   (FH_COBALT_URL). Portfolio review = a PDF review of a client portfolio (portfolio_review.py).


====================================================================================================
11. HRMS  (/backoffice/hrms)
====================================================================================================
Q: What is HRMS?
A: The firm's HR module. Tabs: Overview & KPIs; Employees; ID Cards & QR; Document & Letter Generator; Indian Payroll & Payslips (execute a
   monthly payroll run, generate payslips and dispatch them); Attendance & Leaves. Code: api/hrms.py, hrms_db.py, report/hrms_docs.py.
   Letters (appointment, experience, etc.) open as PDFs. Employee ID cards carry a QR; /verify/employee is the public verification page for
   an employee. [CHECK] exact letter types and payroll rules (PF/ESI/TDS settings) in the code before changing statutory logic.


====================================================================================================
12. RISK PROFILING STUDIO  (/backoffice/risk-profiling)
====================================================================================================
Q: What is it?
A: Staff run the risk questionnaire with a client (or send the /risk-profile?ref link), get the risk band, asset allocation, AI fund picks
   (editable, with a backtest), and a Risk Profile PDF report.
Q: How is the band decided?
A: Two scores out of 100. Capacity (can they afford risk?) = age 20%, income stability 15%, dependents 10%, savings rate 15%, emergency fund
   15%, net-worth multiple 10%, debt burden 10%, insurance 5%. Tolerance (can they stomach it?) = mean of ten questionnaire answers
   rescaled. FINAL SCORE = the LOWER of the two. A mismatch note appears if they differ by more than 25 points. Emergency fund under 3 months
   caps the band at Moderate; dependents with no term cover adds an "Insurance first" action.
Q: What allocation does each band suggest?
A: Equity / Debt / Gold / Liquid (percent): Conservative 15/65/5/15; Moderately Conservative 30/52/8/10; Moderate 50/33/10/7;
   Moderately Aggressive 70/18/8/4; Aggressive 85/7/6/2. A goal-horizon cap limits equity: under 3 years 0% (half liquid, half short
   duration, no gold); 3-4 years 30%; 5-6 years 50%; 7-9 years 70%; 10+ years no cap. (Year 5 is 50%, year 7 is 70%.)
   Questionnaire: backend/app/config/questionnaire.json; rules: allocation.yaml, scoring.yaml; engine: engine/profiling.py, allocation.py.


====================================================================================================
13. MARKET BOARDS  (Back Office: Overview, Macro, Derivatives, Flows, Briefings, Markets, Research)
====================================================================================================
Q: What do they show and how are they calculated?
A: - Overview/Markets: index levels, India VIX and key tiles with a freshness badge (availability, frequency, freshness shown on every card).
   - Macro/Yields: US 10Y/2Y/30Y (FRED), India 10Y/2Y G-Sec, ECB FX reference rates, curves such as 10Y-2Y. Spread in basis points is
     (Yield_a - Yield_b) x 100 (so a 3.00 point difference = 300 bps). Cross-rates from ECB: USD/INR = INR_per_EUR / USD_per_EUR, etc.
     These are REFERENCE rates, not tradable quotes. The dollar chart is the FRED Trade Weighted Broad Dollar Index (never called DXY).
   - Derivatives: option chains for NIFTY etc. with open interest, volume, implied volatility; Put-Call Ratio by open interest and by
     volume, computed only from COMPLETE snapshots. Cash-index PCR is N/A.
   - Flows: FII/DII cash-market buy, sell and net in Rs crore, keeping provisional vs final status.
   - Briefings: an automatic daily market note written by deterministic templates from stored numbers (briefing_builder.py); no paid AI needed.
   - Impact engine (analytics/attribution.py): explains moves with continuous log returns and bps changes on aligned common dates (needs
     at least 80% paired dates). Bond duration shock: price change ~ -modified duration x yield change (+25 bps = +0.0025 in decimal).
   - Research: notes and watchlists (AddToWatchlist). News feed from RSS (NewsFeed).
   Market chart code: market_charts.py, market_desk.py; UI MarketDesk and MarketDeskNav.
Q: Manual import for these boards?
A: Templates for option chain and FII/DII flows (see docs/BACKOFFICE_SOURCES.md). Two stage: download template -> upload -> preview and
   validation -> atomic commit with rollback.


====================================================================================================
14. DATA HEALTH  (/backoffice/data-health)
====================================================================================================
Q: What is it for?
A: Health of every source: last run time, status, rows, how fresh. First stop when a page shows old, empty or odd numbers. Also check
   https://api.fundhorizon.website/health (service ok) and /health/core (record counts for the core PMS/MF data). All times shown in IST.


====================================================================================================
15. CUSTOMER-SIDE WEBSITE
====================================================================================================
Q: What does the plan wizard do step by step?  (/plan/new, then /plan/[id])
A: 1. PROFILE: capacity and comfort scores; the lower picks the band; priority actions such as "Build emergency fund first".
   2. ALLOCATE: mix per goal (shorter goals hold less equity) and a goal-weighted portfolio mix. Simple view = 4 buckets; Detailed =
      9 categories.
   3. SHORTLIST: at most 8 Regular-plan funds, max 2 per AMC, positions under 5% merged. Eligible: Regular, Growth, clean data, open-ended,
      latest NAV within 10 days, not exchange-traded gold; 5+ years history for equity, 3+ for debt/gold/liquid. Ranked by a percentile
      composite from scoring.yaml: growth funds = 5Y (or 3Y) return 25%, 3Y rolling median 20%, 3Y rolling % positive 15%, low rolling dispersion
      15%, 3Y Sharpe 15%, small drawdown 10%. Income funds (liquid, overnight, money market, short duration) = 3Y return 30%, 1Y rolling
      median 25%, 1Y rolling % positive 25%, low volatility 20% (never Sharpe). "Why it ranked" text plus the next three alternatives.
   4. STRESS TEST: the mix replayed on past NAVs including Feb-Mar 2020 (engine/stress.py).
   5. TAX: old vs new regime FY 2026-27, ranked saving ideas with switches, after-tax goal view, tax note per fund (see below).
   6. GOALS: future cost (with goal inflation), SIP needed, funded or not, chance of success via Monte Carlo, ways to close any gap.
   7. SAFETY NET: emergency fund (6 months of expenses + EMI; 9 for variable income), term cover by human-life-value, health cover (Rs 10 lakh,
      +5 lakh if age over 40 or 3+ dependents), with an illustrative list of researched cover plans when there is a gap.
   8. PDF report with disclosures on every page.
Q: What assumptions drive the maths?
A: Planning returns: equity 11%, debt 6.5%, gold 7.5%, liquid 6%. Goal inflation: education 9%, marriage 7%, others 6%. Post-retirement
   return 6.5%; life expectancy 85; retirement spending if not entered = 70% of current expenses. Monte Carlo: 5,000 paths, fixed seed
   20261009; equity mean 12% vol 17%, debt 6.5% / 2.5%, gold 8% / 14%, liquid 6% / 0.5%; correlations equity-debt 0.10, equity-gold 0.05,
   debt-gold 0.10; correlated lognormal annual returns, annual rebalance, monthly SIPs; target success level 80% for the "SIP for ~80%
   chance" figure. Full list and limitations: docs/ASSUMPTIONS.md. Editable in backend/app/config/assumptions.yaml (restart to apply; one plan can override).
Q: Why can a "funded" goal still show about 50% success?
A: "Funded" means the SIP reaches the inflated target on the central path at the planning return (11%), while the simulation mean is 12%
   with real volatility. So fully-sized goals sit near 50% success by design. Read the success % and the "SIP for ~80%" number beside it.
Q: How is tax computed?  (/tax; docs/TAX_RULES.md; config tax_rules.yaml, mf_tax_classes.yaml, tax_catalog.yaml)
A: Resident individuals, FY 2026-27 (AY 2027-28). New regime slabs 0-4L nil, 4-8L 5%, 8-12L 10%, 12-16L 15%, 16-20L 20%, 20-24L 25%, above
   24L 30%; standard deduction 75,000; 87A rebate up to 60,000 if income up to 12L with marginal relief; cess 4%; surcharge with marginal
   relief. Old regime with standard deduction 50,000 and the usual limits (80C 1.5L, 80CCD(1B) 50k, 80D, 24(b) 2L...). Equity MF LTCG 12.5%
   above 1.25L after 12 months, STCG 20%. Debt-fund gains at slab rate; gold has a 24-month rule. 24 savings options are explained in
   plain English. STATUS: compiled October 2026 from public sources, verified=false, NOT reviewed by a chartered accountant; the app says so.
   Out of scope: NRIs, HUFs, businesses, foreign income, AMT, loss set-off. Planning SIPs are PRE-TAX by default; "Show after tax" re-sizes
   goals on after-tax returns at the customer's marginal rate (1.25L equity exemption ignored).
Q: What are the portal pages?  (/portal/[id]/goals, planner, portfolio, funds, risk, analytics, reports)
A: A dashboard for one plan: edit inputs and recompute in place, see health, analytics, fund list, risk and reports.
Q: CAS reader  (/cas)?
A: A customer uploads a CAMS/KFintech CAS PDF; it is parsed in memory (engine/cas.py) and portfolio analysis shown. Raw PDF and password are
   never written to disk or database.
Q: Fund pages, compare, ask?  (/funds/[code], /funds/compare, /funds/ask)
A: Fund analytics from NAV history; side-by-side compare; question answering over a fund knowledge base (ChromaDB with bge-small embeddings,
   off by default) built from templates and live analytics.
Q: Academy  (/learn, /learn/[id]; admin /backoffice/learn)?
A: Lessons, quizzes, flashcards, XP, leaderboard, certificates and learning tracks, including taxation and a "Varsity" style path with
   mind-maps. Staff manage content from Back Office > Academy. Tables in models; API in api/learn.py.
Q: Knowledge pages  (/knowledge, /knowledge/data-guide, /knowledge/my-money, /knowledge/mcp-setup)?
A: Help pages: how the data works, a "my money" explainer, and the Claude connection setup.
Q: Customer area?
A: /account/plans (saved plans), /account/crm (read-only household view), /account/messages (chat with the team), /account/finance (personal finance).


====================================================================================================
16. THE AI LAYER
====================================================================================================
Q: What does the AI do and not do?
A: The AI NEVER calculates. Python computes every number. The AI only (a) chooses among already approved funds and (b) writes short wording,
   and everything is checked. Code: backend/app/ai (picks.py, backtest.py, explain.py, guardrails.py, client.py, control.py).
Q: How do AI fund picks work?
A: Input = the client's risk band + asset allocation + the latest market briefing. Candidates = top 2 funds per category from the FH
   Recommended list (about 11 of 31 shown to the model as short number rows). The prompt is about 500 tokens; OpenAI Responses API at low
   reasoning effort (model default set by FH_OPENAI_MODEL; effort FH_OPENAI_EFFORT). The answer is validated: every fund code must be on the
   FH list, weights must total 100, no digits or banned words in the text. If any check fails or there is no answer, FIXED RULE picks are used
   (highest 3Y Sharpe per category). Result is stored once per plan (plan_ai_picks), cached by risk band and allocation. The client can Edit
   weights; the server re-checks (only FH funds, total 100) before saving. A typical call is about 800 tokens.
Q: How does the backtest work?
A: Holds the chosen funds at their weights, rebalanced daily, using daily NAVs from mfapi.in (cached for the day; monthly files if mfapi
   is down). A fund that did not exist yet is left out of the early period and the others are rescaled. Reports 1, 3, 5, 10 year annualised return,
   whole-window return, volatility, maximum drawdown and worst 12 months. Past data only.
Q: What are the guardrails?
A: Banned wording (for example "best", "guaranteed", "advice", "advisory"), number checks (every number in text must exist in the engine
   output), personal-data scrubbing, and disclosures appended. The explanation layer is optional (FH_AI_ENABLED, default false); with
   no AI keys the whole product still works. Fallback provider chain (Groq, Gemini, OpenRouter, local Ollama) in config/ai.yaml.
Q: Where is the key?
A: OPENAI_API_KEY only on the server in /home/ubuntu/fh.env (never in Git).


====================================================================================================
17. CLAUDE (MCP) CONNECTION
====================================================================================================
Q: What is it?
A: A single MCP server at https://api.fundhorizon.website/mcp (backend/app/mcp_server.py, oauth in mcp_oauth.py). Staff connect Claude and
   ask questions in plain language; Claude calls Fund Horizon tools with the staff member's OWN permissions. Staff only.
Q: What can Claude do through it?
A: Read and act on: market overview, mutual fund screener/quartiles/peers/performance/overlap/score breakdown/methodology/managers, PMS
   providers/strategies/matrix/accounts, portfolio screening, recommended lists, risk questionnaire and evaluation, CRM households and clients,
   valuation (upload, validate, process, approve, report, email), forms (official forms list, fill), filings register, finance summary,
   data health, search, an API catalogue + generic API call for anything else, and an audit log of every call (mcp_audit_log).
   Rule: before any create/update/delete Claude must show current values, explain the change and wait for a clear yes (confirm=true).
   Approving a valuation is irreversible.
Q: How do I connect?
A: Back Office > Settings > Claude connection (MCP). Desktop: download the .mcpb file. Claude Code: copy the connect command. claude.ai and
   phones: Settings > Connectors > Add custom connector with the /mcp address, then sign in with staff email and password (OAuth with
   PKCE, 1-day access token, 90-day rotating refresh token). Needs a Claude paid plan. Remove a connection in Settings to cut access at
   once. Full guide: docs/MCP_SETUP.md.


====================================================================================================
18. SETTINGS AND STAFF MANAGEMENT  (/backoffice/settings)
====================================================================================================
Q: What is there?
A: Staff & permissions (create staff, set roles, restrict pages) and Claude connection (MCP) with My connections and Remove. The admin control
   centre at /admin shows plans, CAS sessions, customers, config; it fails closed unless FH_ADMIN_KEY is set (FH_ADMIN_OPEN=true is for local
   development only).


====================================================================================================
19. BACKEND AND INFRASTRUCTURE
====================================================================================================
Q: How does a click travel?
A: Browser -> Cloudflare (DNS and the web Worker) -> for data, /api/... is forwarded through a Cloudflare Tunnel (api.fundhorizon.website) ->
   cloudflared on the EC2 server -> API container (FastAPI) -> SQLite file. No web port is open on the server; all traffic uses the tunnel.
Q: What is inside the API (main.py)?
A: One FastAPI app that wires all routers, CORS, rate limits, security headers and two background loops: the daily database backup and the
   collector loop. Docs/Swagger is off in production.
Q: Where is the database and what is in it?
A: SQLite at /dbdata/plans.db (mounted from /home/ubuntu/fhdata on the server). Tables cover plans, funds, metrics, CAS sessions, customers and
   sessions, CRM (households, leads, opportunities, activities, cases, products), backoffice (source/instrument registries, observations, option
   snapshots, flows, PMS strategy observations, research notes, watchlists, audit events), valuation (val_* tables), HRMS, Academy, MCP
   tokens/OAuth, plan_ai_picks, mf_managers, collector_runs. Schema changes use Alembic migrations (0001 initial ... 0013 monthly
   valuation); the container runs "alembic upgrade head" on start and refuses to start if migrations are pending in production.
Q: How does a change go live?
A: Push to main. Web: deploy-web.yml builds with npm and OpenNext and deploys the Cloudflare Worker (about 2 minutes, runs when frontend/**
   changes). API: deploy-api.yml builds deploy/api.Dockerfile in GitHub Actions, pushes the image to GHCR (ghcr.io/debmukdm-jioinstitute/
   fund-horizon-api:<sha>), then uses AWS SSM to run deploy/redeploy.sh on the instance, which only pulls the image and does a HEALTH-GATED
   BLUE/GREEN swap with automatic rollback. Nothing is built on EC2. A deploy whose /health/core counts fall below set floors FAILS CI.
   Do not deploy by hand and never add a hotfix path that skips the health check. Details: docs/DEPLOY.md.
Q: What runs by itself on the server?
A: Docker containers fh-api and cobalt (restart automatically), the cloudflared tunnel service and a daily SQLite backup cron (7 days kept).
Q: How do I get onto the server?
A: AWS Session Manager (browser terminal) as the app user: use "sudo -iu ubuntu" (without it you cannot read the app folders). SSH is limited to
   one IP address in the AWS security group.
Q: Which settings control behaviour (environment variables)?
A: FH_DB_PATH, FH_COOKIE_SECURE=true, FH_GUEST_LOGIN, FH_INTERNAL_ONLY, FH_SEED_CRM=false (never insert demo data), FH_COBALT_URL,
   FH_CORS_ORIGINS, OPENAI_API_KEY, FH_OPENAI_MODEL/EFFORT, FH_BACKOFFICE_COLLECTORS=true, FH_AI_ENABLED=false, FH_RATE_LIMIT=true,
   FH_REQUIRE_PRODUCTION_MIGRATIONS=true, FRED_API_KEY (optional), FH_MCP_URL, FH_ADMIN_KEY, FH_VAL_* (valuation tolerances/store).
Q: Which accounts must be handed over?
A: GitHub (repo, Actions secrets incl. AWS deploy keys for IAM user fh-github-deploy), Cloudflare (DNS, Worker, tunnel), AWS (EC2 "fund-horizon-api"
   in Mumbai, Session Manager, security group), GoDaddy (domain registrar; only nameserver setting), OpenAI (API key), FRED (free key),
   the admin login of the site, the mail settings used by the mailer, and the Claude workspace if MCP is used.
Q: How to run locally and test?
A: See README Quick start. Run "make lint" (includes the Google Sans font check) and backend tests before pushing. Frontend has e2e tests including
   a font check; backend has more than 700 engine tests plus backoffice, auth and valuation tests. Engine coverage floor is 85%.


====================================================================================================
20. RULES THE TEAM MUST FOLLOW
====================================================================================================
1. FONT: Google Sans is the ONLY font everywhere (web, charts, PDFs, form controls). Never add another. The build and lint fail otherwise.
2. FORMS: only the publishers' own official forms; no lookalikes; never solve a CAPTCHA.
3. TABLES: 100 rows by default (DEFAULT_PAGE_SIZE in frontend/lib/pagination.ts).
4. DATES in DD-MM-YYYY on the site; times in IST when reporting.
5. LABELS in full words (Category average, percentage points, 1 Year), not abbreviations.
6. DEVICES: every screen must work on phone, iPad, Android, iOS and desktop.
7. CORE FIRST: PMS and mutual funds never regress. After any push, verify the live site (/health/core counts, then the page). Every core change
   needs a test. Do not bundle unrelated work into core pushes. Do not push without the owner's yes.
8. DATA: a new or partial month must never replace a complete one.
9. WORDING: compliance wording lives in backend/app/config/disclosures.py; banned words ("best", "guaranteed", "advice", "advisory").
10. CODE STYLE: smallest complete change, reuse existing code, a test for non-trivial logic, never cut security or error handling.
11. NEVER commit secrets.


====================================================================================================
21. TROUBLESHOOTING FAQ
====================================================================================================
Q: A page shows old or missing market data.
A: Open Data health. See which source failed and when. NSE feeds are often blocked: use the manual CSV import. FRED needs FRED_API_KEY.
Q: A fund is missing from the screener.
A: It may be a non-Growth option, failed data-quality checks (stale or flat NAV), not in the dataset yet, or the nightly refresh was rejected
   because the new file had under 90% of the old rows. Check the latest daily-refresh run in GitHub Actions.
Q: Fresh bot data is in GitHub but not on the site.
A: It reaches the site on the next API deploy (image bakes the data). Push any backend/data change or run deploy-api.yml.
Q: A fund has no 3Y numbers, no stars or no quartile.
A: History under about 3.1 years (3Y figures), under 3 funds in the peer group (stars), under 5 peers (percentile metrics) or under 8 peers
   (quartile and Next Wave), not an equity category (Advisorkhoj quartiles), or a Direct plan (no Advisorkhoj quartiles).
Q: Alpha/beta look odd.
A: They are against the category+plan median, not an index. Index-based versions are blank until TRI data exists.
Q: The FH score changed a lot after the method change.
A: On 30-10-2026 the absolute-threshold scoring was replaced by peer percentiles; scores rose about 12 points on average. Not better selection;
   see 6.4 calibration note.
Q: A PMS strategy vanished.
A: Check that the newest APMI month is complete. Readers pick the newest COMPLETE month; a partial month must not replace a full one.
Q: A statement will not read in Monthly valuation.
A: Scanned/image PDFs are not read (no OCR). Password-protected PDFs need the password at process time. Unknown header words are not read; the
   file shows "manual review". Extend the synonym lists in valuation/ingestion.py after seeing a real sample.
Q: An approved valuation is wrong.
A: Approved snapshots cannot be edited. Create a revision batch (revises_batch_id); the earlier snapshot and audit trail remain.
Q: Email did not send.
A: The report is already saved (save-first). Check mail settings on the server and the client's opt-out, then resend.
Q: The AI picks look off or missing.
A: If OpenAI fails or breaks a rule, fixed-rule picks are used (highest 3Y Sharpe per category). Check OPENAI_API_KEY in /home/ubuntu/fh.env.
Q: A deploy failed.
A: GitHub > Actions > deploy-api.yml or deploy-web.yml. API failures usually mean a failed health check (automatic rollback keeps the old
   version live) or /health/core counts under the floors. Read the log; fix and push again.
Q: Someone left; how do I cut Claude/MCP access?
A: Settings > Staff & permissions: remove or change the user's access [CHECK exact button]; Settings > Claude connection > My connections > Remove. An already-issued access token can
   live up to 1 day unless removed.


====================================================================================================
22. KNOWN LIMITS, PROVISIONAL ITEMS AND OPEN DECISIONS
====================================================================================================
- FH score: filter weights beyond History 20/Quartile 20, quartile points, penalties, consistency adjustment, flag thresholds, star bands,
  the 80 / 80% recommendation gate and the Buy/Hold/Sell mapping are PROVISIONAL (proposed defaults awaiting owner sign-off).
- FH score calibration after the 30-10-2026 change (80-point threshold) is an open business decision.
- No index TRI series: benchmarks use a passive-fund proxy; index alpha/beta/tracking error are empty (NSE login wall since 28-10-2026).
- Beta/alpha/Treynor are peer-relative (category median), not index-based.
- Monthly NAV windows: Fund Performance and History tools use month-end NAV, so windows snap to the observation at or before each date.
- Recommendation history: survivorship bias in category outcomes; manager history is the current record only.
- Next Wave is a screen, not a proven predictor (see backtest numbers in 6.6).
- PMS policy is provisional; benchmark defaults in code are fixed to September 2026 values.
- Monthly valuation: provider adapters not verified on enough real statements; no OCR; scanned PDFs need manual handling.
- Tax rules are not CA-reviewed (verified=false).
- Compliance wording marked TODO(owner-compliance-review).
- Guest login exposes staff data; public sign-up is open.
- Equities page depends on unofficial Yahoo data; Trade desk is paper trading.
- AMC forms refresh needs a human at a visible Chrome (some AMC sites block bots).
- Valuation source files are not in the SQLite backup; back up valuation_private/ separately.
- Advisorkhoj publishes no Direct-plan quartiles.


====================================================================================================
23. GLOSSARY
====================================================================================================
AMFI: Association of Mutual Funds in India. AMC: asset management company (fund house). APMI: Association of Portfolio Managers in India.
ARN: AMFI registration number of a distributor. AUM: assets under management. NAV: net asset value per unit.
Regular / Direct plan: Regular pays distributor commission (what Fund Horizon sells); Direct does not. Growth / IDCW: gains reinvested vs paid out.
CAGR: compounded annual growth rate. XIRR: annualised return of dated cash flows. Modified Dietz: return adjusted for cash-flow timing.
SIP / STP / SWP: systematic investment / transfer / withdrawal plan. TER: total expense ratio. TRI: total return index (includes dividends).
Sharpe: return above risk-free per unit of volatility. Sortino: same but only counts downside volatility. Drawdown: fall from a peak.
Alpha / Beta / Treynor: see section 5. Capture ratio: share of market gains/falls captured. Percentile: rank position from 0 to 100 in the peer group.
Quartile: which fourth of the peer group a fund sits in (Q1 top, Q4 bottom). PMS: portfolio management service (minimum Rs 50 lakh, run on
the investor's own demat). CAS: consolidated account statement. KYC: know-your-customer. RM: relationship manager.
MCP: Model Context Protocol, the connector that lets Claude use Fund Horizon tools. OAuth/PKCE: secure sign-in handshake.
Blue/green deploy: start the new version beside the old, check it is healthy, then switch traffic. Tunnel: private secure link from Cloudflare to the server.
HWM: high-water mark (fees only on new highs). FII/DII: foreign / domestic institutional investors. PCR: put-call ratio. VIX: volatility index.
G-Sec: government security. bps: basis points (0.01 percentage point). ORB: opening range breakout.

Where to read even more in the repo: README.md (architecture, journeys, glossary), CLAUDE.md (project rules), docs/ARCHITECTURE.md, docs/ASSUMPTIONS.md,
docs/TAX_RULES.md, docs/FH_SCORING_METHOD.md, docs/FH_SCORING_COMPARISON.md, docs/FH_NEXT_WAVE_COMPARISON.md, docs/FH_BACKTEST.md,
docs/MONTHLY_VALUATION.md, docs/MCP_SETUP.md, docs/BACKOFFICE_SOURCES.md, docs/BACKOFFICE_BUILD.md, docs/BACKOFFICE_DEPLOY.md, docs/DEPLOY.md,
docs/HANDOFF_AMC_FORMS_BATCH2.md, docs/HANDOFF_AMC_MANAGER_SCRAPERS.md.

```

---

# BOOK 2: SYSTEM REFERENCE (generated from code)


### PART A. BACKEND API: every endpoint

Format: `METHOD full-path` - handler - who can call - what it does (first line of its docstring). Router prefix is applied.

### backend/app/api/admin.py  (prefix `/api/admin`, 12 endpoints)

- `GET /api/admin/health` - `admin_health` (line 44) - Overall system health and connectivity audit.
- `GET /api/admin/stats` - `admin_stats` (line 75) - Executive KPI summary for admin dashboard.
- `GET /api/admin/plans` - `admin_list_plans` (line 104) - List customer plans with pagination and search.
- `GET /api/admin/plans/{plan_id}` - `admin_get_plan` (line 121) - Get full plan calculation and inputs.
- `DELETE /api/admin/plans/{plan_id}` - `admin_delete_plan` (line 134) - Delete a plan record.
- `GET /api/admin/cas-sessions` - `admin_list_cas_sessions` (line 147) - List parsed CAS sessions.
- `GET /api/admin/cas-sessions/{session_id}` - `admin_get_cas_session` (line 163) - Get complete CAS portfolio breakdown.
- `GET /api/admin/schemes` - `admin_list_schemes` (line 176) - Search and filter the mutual fund directory.
- `GET /api/admin/config` - `admin_get_config` (line 251) - Inspect model assumptions, asset allocation tables, and scoring parameters.
- `GET /api/admin/customers` - `admin_list_customers` (line 286) - auth: Annotated[dict, Depends(require_role('admin'))] - List customer accounts with plan counts. Session-role auth; never exposes password hashes.
- `PATCH /api/admin/customers/{customer_id}` - `admin_update_customer` (line 303) - auth: Annotated[dict, Depends(require_role('admin'))] - Update a customer's role or RM assignment. An admin cannot change their own role.
- `POST /api/admin/refresh` - `admin_trigger_refresh` (line 333) - Trigger data refresh orchestrator.

### backend/app/api/auth.py  (prefix `/api/auth`, 6 endpoints)

- `POST /api/auth/signup` - `signup` (line 390)
- `POST /api/auth/login` - `login` (line 418)
- `POST /api/auth/guest` - `guest_login` (line 438) - Passwordless read-only staff session. Off unless FH_GUEST_LOGIN is set.
- `POST /api/auth/logout` - `logout` (line 461)
- `GET /api/auth/me` - `me` (line 470) - auth: Annotated[dict, Depends(get_current_customer)]
- `GET /api/auth/me/plans` - `my_plans` (line 475) - auth: Annotated[dict, Depends(get_current_customer)]

### backend/app/api/backoffice.py  (prefix `/api/backoffice`, 97 endpoints)

- `GET /api/backoffice/search/scopes` - `search_scopes` (line 88) - auth: Annotated[dict, Depends(require_staff)]
- `GET /api/backoffice/search` - `universal_search_endpoint` (line 93) - auth: Annotated[dict, Depends(require_staff)] - One query across funds, managers, PMS, AMCs, CRM records and news/notes (CRM hits follow the RM's own book).
- `GET /api/backoffice/overview` - `backoffice_overview` (line 111) - auth: Annotated[dict, Depends(require_staff)] - Aggregate market overview and system telemetry for staff dashboard.
- `GET /api/backoffice/markets` - `market_desk_home` (line 138) - auth: Annotated[dict, Depends(require_staff)] - Live market dashboard HTML, served on this origin with third-party chrome stripped.
- `GET /api/backoffice/markets/{path:path}` - `market_desk_path` (line 144) - auth: Annotated[dict, Depends(require_staff)]
- `GET /api/backoffice/series/{instrument_id}` - `backoffice_series` (line 149) - auth: Annotated[dict, Depends(require_staff)] - Stored observation history for one overview indicator (FX, yields, VIX), oldest first.
- `GET /api/backoffice/news` - `backoffice_news` (line 171) - auth: Annotated[dict, Depends(require_staff)] - Latest headlines collected from open RSS feeds (RBI, SEBI, PIB and major Indian business outlets).
- `GET /api/backoffice/pms/strategies` - `backoffice_pms_strategies` (line 217) - auth: Annotated[dict, Depends(require_staff)] - All APMI-reported PMS strategies (latest month) plus any manually imported strategy rows.
- `GET /api/backoffice/pms/manager` - `backoffice_pms_manager` (line 327) - auth: Annotated[dict, Depends(require_staff)] - Strategies run by one APMI fund manager. APMI lists managers only on each strategy page, so check the firm's strategies.
- `GET /api/backoffice/pms/strategies/{ia_id}` - `backoffice_pms_strategy_detail` (line 348) - auth: Annotated[dict, Depends(require_staff)] - Everything known about one PMS strategy: monthly performance history, APMI profile, sibling strategies.
- `GET /api/backoffice/pms/providers` - `backoffice_pms_providers` (line 393) - auth: Annotated[dict, Depends(require_staff)] - Every SEBI-registered portfolio manager listed by APMI, with reported strategy count and total AUM.
- `POST /api/backoffice/pms/upload-document` - `backoffice_pms_upload_document` (line 409) - auth: Annotated[dict, Depends(require_staff)] - Staff upload of PMS factsheet, WealthSpectrum valuation, or attribution report. Processed strictly in memory with no raw storage of client PDF or passwords.
- `POST /api/backoffice/pms/attribution` - `backoffice_pms_attribution` (line 446) - auth: Annotated[dict, Depends(require_staff)] - Benchmark-relative Brinson-Fachler attribution given portfolio and benchmark sector weights & returns.
- `GET /api/backoffice/pms/matrix` - `backoffice_pms_matrix` (line 462) - auth: Annotated[dict, Depends(require_staff)] - Data availability matrix across the 9 curated PMS strategies.
- `GET /api/backoffice/pms/accounts` - `backoffice_pms_accounts` (line 514) - auth: Annotated[dict, Depends(require_staff)] - List PMS accounts within user's scope (RM scoped to assigned households, Admin sees all).
- `GET /api/backoffice/pms/accounts/{account_id}/tracker` - `backoffice_pms_account_tracker` (line 525) - auth: Annotated[dict, Depends(require_staff)] - Detailed PMS account ledger: holdings, cash flows, valuations, XIRR, and HWM fee estimates.
- `GET /api/backoffice/factsheets` - `backoffice_factsheets` (line 601) - auth: Annotated[dict, Depends(require_staff)] - Official factsheets (newest first) for a mutual fund (AMFI code: its AMC's factsheets) or PMS strategy (APMI id).
- `GET /api/backoffice/factsheets/{factsheet_id}/file` - `backoffice_factsheet_file` (line 638) - auth: Annotated[dict, Depends(require_staff)]
- `GET /api/backoffice/mutual-funds/{scheme_code}/peers` - `backoffice_mf_peers` (line 690) - auth: Annotated[dict, Depends(require_staff)] - Same-category, same-plan funds ranked by 3Y CAGR, plus this fund's own rank (any plan, unlike the public route).
- `GET /api/backoffice/mutual-funds/{scheme_code}/performance` - `backoffice_mf_performance` (line 708) - auth: Annotated[dict, Depends(require_staff)] - Trailing returns, risk stats and month-end NAV history for one scheme, from the AMFI + mfapi.in dataset.
- `GET /api/backoffice/mutual-funds/{scheme_code}/manager` - `backoffice_mf_manager` (line 775) - auth: Annotated[dict, Depends(require_staff)] - Named fund manager of one scheme (from the mf_managers table), or null when none is on file.
- `GET /api/backoffice/mutual-fund-managers/profile` - `backoffice_mf_manager_profile` (line 792) - auth: Annotated[dict, Depends(require_staff)] - Bio (data/mf_manager_profiles.json, if curated) plus every scheme the manager runs, with performance.
- `GET /api/backoffice/compare` - `backoffice_compare` (line 831) - auth: Annotated[dict, Depends(require_staff)] - Side-by-side compare for PMS strategies or MF schemes (staff only).
- `GET /api/backoffice/mutual-funds/tracker` - `backoffice_mf_tracker` (line 844) - auth: Annotated[dict, Depends(require_staff)] - Search and compare mutual fund schemes with AMFI daily NAV values and metrics.
- `GET /api/backoffice/mutual-funds/fh-score/methodology` - `backoffice_fh_methodology` (line 1027) - auth: Annotated[dict, Depends(require_staff)]
- `PUT /api/backoffice/mutual-funds/fh-score/config` - `backoffice_fh_config` (line 1055) - auth: Annotated[dict, Depends(require_role('admin'))]
- `GET /api/backoffice/mutual-funds/screener/explain` - `backoffice_mf_explain` (line 1065) - auth: Annotated[dict, Depends(require_staff)] - Why a fund has a given screener value, computed live from the same frame the table uses.
- `GET /api/backoffice/mutual-funds/next-wave/detail` - `backoffice_next_wave_detail` (line 1079) - auth: Annotated[dict, Depends(require_staff)] - Drill-down behind one Next Wave input: its history (windows, years, months) or the peer ranking.
- `GET /api/backoffice/mutual-funds/screener` - `backoffice_mf_screener` (line 1107) - auth: Annotated[dict, Depends(require_staff)] - Trendlyne-style screener over the AMFI + mfapi.in dataset: categories, returns, risk, FH checklist score.
- `GET /api/backoffice/ai/config` - `backoffice_ai_config` (line 1232) - auth: Annotated[dict, Depends(require_role('admin'))]
- `GET /api/backoffice/ai/status` - `backoffice_ai_status` (line 1237) - auth: Annotated[dict, Depends(require_role('admin'))] - Cheap live poll: provider health plus the config version, so the screen refetches the full config only when it changes.
- `PUT /api/backoffice/ai/config` - `backoffice_ai_config_save` (line 1243) - auth: Annotated[dict, Depends(require_role('admin'))]
- `DELETE /api/backoffice/ai/config` - `backoffice_ai_config_reset` (line 1251) - auth: Annotated[dict, Depends(require_role('admin'))]
- `POST /api/backoffice/ai/test/{provider}` - `backoffice_ai_test` (line 1256) - auth: Annotated[dict, Depends(require_role('admin'))]
- `POST /api/backoffice/mutual-funds/portfolio-screen` - `backoffice_portfolio_screen` (line 1268) - auth: Annotated[dict, Depends(require_staff)] - Internal MF portfolio screening: parse client statement (any file type) in memory, match holdings, assign FH scores and signals.
- `POST /api/backoffice/mutual-funds/resolve-holding` - `backoffice_resolve_holding` (line 1293) - auth: Annotated[dict, Depends(require_staff)] - Re-score a holding when staff manually assigns an AMFI scheme.
- `POST /api/backoffice/mutual-funds/ask-ai` - `backoffice_ask_ai` (line 1406) - auth: Annotated[dict, Depends(require_staff)] - Staff-only AI second opinion (Buy/Hold/Sell + reasons) for one matched fund. Facts come from the scored frame by scheme code, never from client-supplied text, so a crafted PDF name cannot steer the prompt.
- `GET /api/backoffice/mutual-funds/managers` - `backoffice_mf_managers` (line 1485) - auth: Annotated[dict, Depends(require_staff)] - Manager directory: repo managers joined to the screener frame.
- `GET /api/backoffice/mutual-funds/{scheme_code}/research-detail` - `backoffice_mf_research_detail` (line 1697) - auth: Annotated[dict, Depends(require_staff)] - One fund's research detail: computed quartiles/percentiles/manager from the screener frame, plus NAV-derived consistency metrics vs the category median.
- `GET /api/backoffice/mutual-funds/{scheme_code}/research-v2` - `backoffice_mf_research_v2` (line 1831) - auth: Annotated[dict, Depends(require_staff)] - MF Research V2 blocks for one fund (same payload the research detail carries): co-managers + change history + bio, operations snapshot, portfolio coverage, and vs-index metrics. Read-only.
- `GET /api/backoffice/mutual-funds/portfolio-coverage` - `backoffice_mf_portfolio_coverage` (line 1854) - auth: Annotated[dict, Depends(require_staff)] - Holdings snapshot coverage for the research page sector filter: which fund houses and sectors are on file, and the snapshot date. Funds outside this coverage keep 'Sector data unavailable'.
- `GET /api/backoffice/mutual-funds/portfolio-overlap` - `backoffice_mf_portfolio_overlap` (line 1871) - auth: Annotated[dict, Depends(require_staff)] - Overlap between two funds' holdings, from their snapshots.
- `GET /api/backoffice/mf-research/shortlist` - `list_mf_research_shortlist` (line 1978) - auth: Annotated[dict, Depends(require_staff)] - Staff-private research shortlist, joined to the screener frame.
- `POST /api/backoffice/mf-research/shortlist` - `add_mf_research_shortlist` (line 1998) - auth: Annotated[dict, Depends(require_staff)] - Add (or reactivate) a scheme on the staff member's research shortlist. Adding here never marks anything FH Recommended, and vice versa.
- `DELETE /api/backoffice/mf-research/shortlist/{scheme_code}` - `remove_mf_research_shortlist` (line 2010) - auth: Annotated[dict, Depends(require_staff)] - Soft-remove a scheme from the staff member's research shortlist.
- `GET /api/backoffice/mf-research/watchlists` - `list_mf_watchlists` (line 2031) - auth: Annotated[dict, Depends(require_staff)] - Staff-private watchlists with their scheme codes (so any fund page can show membership).
- `POST /api/backoffice/mf-research/watchlists` - `create_mf_watchlist` (line 2037) - auth: Annotated[dict, Depends(require_staff)]
- `DELETE /api/backoffice/mf-research/watchlists/{watchlist_id}` - `delete_mf_watchlist` (line 2046) - auth: Annotated[dict, Depends(require_staff)]
- `POST /api/backoffice/mf-research/watchlists/{watchlist_id}/funds` - `add_mf_watchlist_fund` (line 2054) - auth: Annotated[dict, Depends(require_staff)]
- `DELETE /api/backoffice/mf-research/watchlists/{watchlist_id}/funds/{scheme_code}` - `remove_mf_watchlist_fund` (line 2063) - auth: Annotated[dict, Depends(require_staff)]
- `GET /api/backoffice/mutual-funds/quartile-ranking` - `backoffice_mf_quartile_ranking` (line 2072) - auth: Annotated[dict, Depends(require_staff)] - Advisorkhoj quartile rankings (public page, robots-aware, cached 24h).
- `GET /api/backoffice/mutual-funds/quartile-annual` - `backoffice_mf_quartile_annual` (line 2096) - auth: Annotated[dict, Depends(require_staff)] - Advisorkhoj calendar-year quartile rankings (public page, robots-aware, cached 24h).
- `GET /api/backoffice/mutual-funds/nav-pair-check` - `backoffice_mf_nav_pair_check` (line 2119) - auth: Annotated[dict, Depends(require_staff)] - Growth/IDCW pairs sharing an identical latest NAV — data QA check.
- `GET /api/backoffice/watchlists` - `list_watchlists` (line 2133) - auth: Annotated[dict, Depends(require_staff)]
- `POST /api/backoffice/watchlists` - `add_watchlist` (line 2138) - auth: Annotated[dict, Depends(require_staff)]
- `DELETE /api/backoffice/watchlists/{item_id}` - `delete_watchlist` (line 2148) - auth: Annotated[dict, Depends(require_staff)]
- `GET /api/backoffice/imports/template/{import_type}` - `get_import_template` (line 2165) - auth: Annotated[dict, Depends(require_staff)] - Download CSV template for manual import.
- `POST /api/backoffice/imports/preview` - `preview_manual_import` (line 2175) - auth: Annotated[dict, Depends(require_staff)] - Validate and preview import file rows with detailed error reporting.
- `POST /api/backoffice/imports/commit` - `commit_manual_import` (line 2186) - auth: Annotated[dict, Depends(require_staff)] - Validate and atomically commit manual import rows.
- `GET /api/backoffice/data-health` - `backoffice_data_health` (line 2204) - auth: Annotated[dict, Depends(require_staff)] - Detailed data health, source statuses, quotas, and recent audit events.
- `POST /api/backoffice/sources/{source_id}/refresh` - `trigger_source_refresh` (line 2228) - auth: Annotated[dict, Depends(require_backoffice_role('admin', 'operations'))] - Manually trigger background refresh of an automated source.
- `GET /api/backoffice/staff` - `list_staff_members` (line 2251) - auth: Annotated[dict, Depends(require_role('admin'))] - Admin-only list of staff accounts.
- `POST /api/backoffice/staff/provision` - `provision_staff_member` (line 2257) - auth: Annotated[dict, Depends(require_role('admin'))] - Admin endpoint to create or promote staff accounts.
- `PATCH /api/backoffice/staff/{staff_id}` - `update_staff_member` (line 2333) - auth: Annotated[dict, Depends(require_role('admin'))] - Admin: change a staff member's role, deactivate/reactivate them, or reset their password.
- `DELETE /api/backoffice/staff/{staff_id}` - `delete_staff_member` (line 2373) - auth: Annotated[dict, Depends(require_role('admin'))] - Admin: permanently delete a staff record (irreversible; use deactivate to keep history).
- `GET /api/backoffice/screening/metrics` - `backoffice_screening_metrics` (line 2396) - auth: Annotated[dict, Depends(require_staff)] - Retrieve precomputed screening metrics and facets for S0 universe.
- `POST /api/backoffice/screening/run` - `backoffice_screening_run` (line 2416) - auth: Annotated[dict, Depends(require_staff)] - Execute sequential 5-stage screening funnel on precalculated metrics.
- `GET /api/backoffice/screening/runs/{run_id}` - `backoffice_screening_run_details` (line 2431) - auth: Annotated[dict, Depends(require_staff)] - Retrieve counts and filter metadata of a saved screening run.
- `GET /api/backoffice/screening/funds/{scheme_code}` - `backoffice_screening_fund_details` (line 2443) - auth: Annotated[dict, Depends(require_staff)] - Fetch scheme screening row, manager history, PMS cross-links, and research notes.
- `GET /api/backoffice/screening/presets` - `backoffice_list_presets` (line 2455) - auth: Annotated[dict, Depends(require_staff)] - List saved screening filter presets for current staff member.
- `POST /api/backoffice/screening/presets` - `backoffice_create_preset` (line 2462) - auth: Annotated[dict, Depends(require_staff)] - Save a new screening preset.
- `DELETE /api/backoffice/screening/presets/{preset_id}` - `backoffice_delete_preset` (line 2474) - auth: Annotated[dict, Depends(require_staff)] - Delete a screening preset owned by current staff member.
- `GET /api/backoffice/screening/export/{run_id}.csv` - `backoffice_export_screening_csv` (line 2488) - auth: Annotated[dict, Depends(require_staff)] - Export action (and optional retain) list to formula-sanitized CSV.
- `GET /api/backoffice/risk-profiling/questionnaire` - `backoffice_risk_questionnaire` (line 2522) - auth: Annotated[dict, Depends(require_staff)] - Return standard 10-question risk questionnaire.
- `POST /api/backoffice/risk-profiling/evaluate` - `backoffice_evaluate_risk_profile` (line 2531) - auth: Annotated[dict, Depends(require_staff)] - Evaluate customer risk capacity, tolerance score, final risk band, and target asset allocation.
- `POST /api/backoffice/risk-profiling/report.pdf` - `backoffice_risk_profile_report_pdf` (line 2677) - auth: Annotated[dict, Depends(require_staff)] - Generate and return official client Risk Profiling and Suitability PDF report.
- `GET /api/backoffice/recommended` - `backoffice_get_recommended` (line 2708)
- `POST /api/backoffice/recommended` - `backoffice_update_recommended` (line 2717) - auth: Annotated[dict, Depends(require_staff)]
- `POST /api/backoffice/mutual-funds/{code}/fh-review` - `backoffice_fh_review` (line 2748) - auth: Annotated[dict, Depends(require_staff)]
- `GET /api/backoffice/mutual-funds/{code}/fh-history` - `backoffice_fh_history` (line 2762) - auth: Annotated[dict, Depends(require_staff)]
- `GET /api/backoffice/mutual-funds/{code}/fh-snapshot` - `backoffice_fh_snapshot` (line 2767) - auth: Annotated[dict, Depends(require_staff)] - Question A, what did we know then: a stored snapshot by id or as of a date. Never reconstructed.
- `POST /api/backoffice/mutual-funds/{code}/fh-snapshot` - `backoffice_fh_snapshot_capture` (line 2782) - auth: Annotated[dict, Depends(require_staff)] - Save what the score view shows today, so it can be compared later (Then and now).
- `POST /api/backoffice/mutual-funds/fh-snapshot/{snapshot_id}/correct` - `backoffice_fh_snapshot_correct` (line 2796) - auth: Annotated[dict, Depends(require_role('admin'))]
- `GET /api/backoffice/mutual-funds/{code}/fh-then-now` - `backoffice_fh_then_now` (line 2806) - auth: Annotated[dict, Depends(require_staff)]
- `POST /api/backoffice/mutual-funds/fh-thesis-note` - `backoffice_fh_thesis_note` (line 2841) - auth: Annotated[dict, Depends(require_staff)]
- `GET /api/backoffice/mutual-funds/{code}/fh-outcome` - `backoffice_fh_outcome` (line 2846) - auth: Annotated[dict, Depends(require_staff)] - Question B, how did it perform after the recommendation. Needs a genuine recorded start; migration baselines have none. A custom start/end range is a retrospective window, not a recommendation record.
- `GET /api/backoffice/mutual-funds/{code}/fh-reconstructed` - `backoffice_fh_reconstructed` (line 2864) - auth: Annotated[dict, Depends(require_staff)] - Question C, labelled reconstruction from stored NAV only.
- `GET /api/backoffice/mutual-funds/{code}/fh-score-breakdown` - `backoffice_fh_breakdown` (line 2873) - auth: Annotated[dict, Depends(require_staff)] - Score breakdown with its explanations. `mode` previews the other scoring mode without changing the live one.
- `GET /api/backoffice/mutual-funds/{code}/fh-comparison` - `backoffice_fh_comparison` (line 2904) - auth: Annotated[dict, Depends(require_staff)] - Fund vs benchmark and fund vs category average, as two separate comparisons per period.
- `POST /api/backoffice/mutual-funds/fh-snapshots/run` - `backoffice_fh_snapshots_run` (line 2914) - auth: Annotated[dict, Depends(require_role('admin'))]
- `GET /api/backoffice/operations/official-forms` - `backoffice_official_forms` (line 2919) - auth: Annotated[dict, Depends(require_staff)] - Official CAMS / KFintech (Karvy) forms catalogue (same data the universal search reads).
- `GET /api/backoffice/operations/official-forms/pdf` - `backoffice_official_form_pdf` (line 2958) - auth: Annotated[dict, Depends(require_staff)] - The PDF of one catalogue form, proxied so the browser editor can open it.
- `POST /api/backoffice/operations/pdf-fill` - `backoffice_pdf_fill` (line 2964) - auth: Annotated[dict, Depends(require_staff)] - Draw the editor's typed text, marks, signatures and images onto a PDF (uploaded or from the catalogue).
- `GET /api/backoffice/operations/filings` - `backoffice_list_filings` (line 3026) - auth: Annotated[dict, Depends(require_staff)]
- `PATCH /api/backoffice/operations/filings/{filing_id}` - `backoffice_update_filing` (line 3035) - auth: Annotated[dict, Depends(require_staff)] - Move a filing forward: Downloaded -> Submitted to RTA -> Ack received.
- `GET /api/backoffice/operations/filings/{filing_id}/pdf` - `backoffice_filing_pdf` (line 3051) - auth: Annotated[dict, Depends(require_staff)]
- `GET /api/backoffice/operations/status` - `get_operations_status` (line 3059) - auth: Annotated[dict, Depends(require_staff)] - Return RTA and automated forms repository status.

### backend/app/api/category_returns.py  (prefix `/api/backoffice/mutual-funds/category-returns`, 3 endpoints)

- `GET /api/backoffice/mutual-funds/category-returns` - `category_returns` (line 24) - auth: Me
- `GET /api/backoffice/mutual-funds/category-returns/xlsx` - `xlsx` (line 29) - auth: Me
- `GET /api/backoffice/mutual-funds/category-returns/pdf` - `pdf` (line 43) - auth: Me

### backend/app/api/client_report.py  (prefix `/api/backoffice/client-report`, 6 endpoints)

- `POST /api/backoffice/client-report/parse` - `parse` (line 112) - auth: Me
- `POST /api/backoffice/client-report/analyze` - `analyze` (line 126) - auth: Me
- `POST /api/backoffice/client-report/pdf` - `render` (line 137) - auth: Me
- `POST /api/backoffice/client-report/push` - `push` (line 149) - auth: Me - Store the report on the client's CRM record and (optionally) email the PDF to the client.
- `GET /api/backoffice/client-report/customers/{customer_id}` - `history` (line 186) - auth: Me
- `GET /api/backoffice/client-report/{report_id}/pdf` - `stored_pdf` (line 198) - auth: Me

### backend/app/api/crm_core.py  (prefix `/api/crm`, 37 endpoints)

- `GET /api/crm/households` - `list_households` (line 467) - auth: Me
- `POST /api/crm/households` - `create_household` (line 496) - auth: Me
- `GET /api/crm/households/{household_id}` - `get_household` (line 515) - auth: Me
- `PATCH /api/crm/households/{household_id}` - `update_household` (line 553) - auth: Me
- `POST /api/crm/households/{household_id}/members` - `add_household_member` (line 579) - auth: Me
- `GET /api/crm/leads` - `list_leads` (line 612) - auth: Me
- `GET /api/crm/leads/{lead_id}` - `get_lead` (line 635) - auth: Me
- `POST /api/crm/public/lead` - `public_lead_capture` (line 650) - Public client intake endpoint (QR code scan). Creates a new lead with source='qr_code', status='new'. No staff session required.
- `POST /api/crm/public/risk-profile` - `public_risk_profile` (line 712) - Client-facing risk profiling: scores the client, creates their lead + portal account + suitability record, and returns the PDF report. No staff session required (rate limited like signup).
- `POST /api/crm/public/plan-lead` - `public_plan_lead` (line 770) - Goal-plan page: saves the visitor as a lead (once), logs a "Risk profiling" activity for Operations, and optionally emails them their plan PDF. No staff session; rate limited like signup.
- `POST /api/crm/public/crossword/check` - `public_crossword_check` (line 829) - Lets the game refuse a mobile number that already played, before the timer starts.
- `POST /api/crm/public/crossword` - `public_crossword_result` (line 835) - Public crossword game result (QR scan). Saves a lead with source='crossword' and returns a random token.
- `POST /api/crm/leads` - `create_lead` (line 858) - auth: Me
- `PATCH /api/crm/leads/{lead_id}` - `update_lead` (line 892) - auth: Me
- `POST /api/crm/leads/{lead_id}/convert` - `convert_lead` (line 922) - auth: Me
- `GET /api/crm/opportunities` - `list_opportunities` (line 984) - auth: Me
- `GET /api/crm/opportunities/{opportunity_id}` - `get_opportunity` (line 1015) - auth: Me
- `POST /api/crm/opportunities` - `create_opportunity` (line 1024) - auth: Me
- `PATCH /api/crm/opportunities/{opportunity_id}` - `update_opportunity` (line 1119) - auth: Me
- `GET /api/crm/pipeline` - `pipeline_summary` (line 1152) - auth: Me - Open pipeline by stage. Won and lost are excluded from the totals and reported under ``closed``.
- `GET /api/crm/activities` - `list_activities` (line 1185) - auth: Me
- `POST /api/crm/activities` - `create_activity` (line 1219) - auth: Me
- `POST /api/crm/email/extract` - `email_extract` (line 1387) - auth: Me - Suggest client / document type / subject / message from an attachment (local OCR, nothing is stored or sent).
- `POST /api/crm/email` - `email_customers` (line 1403) - auth: Me - Email one or more customers via Resend: a contact, a household's members, anyone found by search.
- `GET /api/crm/email/outbox` - `email_outbox` (line 1518) - auth: Me - Emails sent from the CRM (newest first), limited to the clients this user can see.
- `GET /api/crm/customers/{customer_id}/email-optout` - `get_email_optout` (line 1539) - auth: Me
- `PUT /api/crm/customers/{customer_id}/email-optout` - `set_email_optout` (line 1545) - auth: Me - Staff record a client's request not to be emailed (or reverse it).
- `API_ROUTE /api/crm/public/unsubscribe` - `public_unsubscribe` (line 1553) - One-click unsubscribe from the link in every email. The token is an HMAC of the customer id.
- `PATCH /api/crm/activities/{activity_id}` - `update_activity` (line 1562) - auth: Me
- `GET /api/crm/cases` - `list_cases` (line 1599) - auth: Me
- `GET /api/crm/cases/{case_id}` - `get_case` (line 1624) - auth: Me
- `POST /api/crm/cases` - `create_case` (line 1631) - auth: Me
- `PATCH /api/crm/cases/{case_id}` - `update_case` (line 1652) - auth: Me
- `GET /api/crm/dashboard` - `dashboard` (line 1685) - auth: Me
- `GET /api/crm/renewals` - `list_renewals` (line 1733) - auth: Me
- `GET /api/crm/maturities` - `list_maturities` (line 1742) - auth: Me
- `POST /api/crm/renewals/generate-tasks` - `generate_renewal_tasks` (line 1764) - auth: Me

### backend/app/api/crm_extras.py  (prefix `/api/crm`, 14 endpoints)

- `GET /api/crm/owners` - `owners` (line 69) - auth: Me - RM/admin accounts for owner avatars and filters.
- `GET /api/crm/new-counts` - `new_counts` (line 75) - auth: Me - Admin only: how many records of each kind were created after the given ``<tab>=<ISO time>`` query values. Drives the blue "new" bubbles on the CRM tab bar.
- `POST /api/crm/bulk-reassign` - `bulk_reassign` (line 93) - auth: Me
- `POST /api/crm/bulk-delete` - `bulk_delete` (line 121) - auth: Me
- `POST /api/crm/leads/bulk-delete` - `bulk_delete_leads` (line 147) - auth: Me
- `GET /api/crm/contacts` - `contacts` (line 162) - auth: Me
- `GET /api/crm/views` - `list_views` (line 190) - auth: Me
- `POST /api/crm/views` - `create_view` (line 198) - auth: Me
- `PATCH /api/crm/views/{view_id}` - `update_view` (line 204) - auth: Me
- `DELETE /api/crm/views/{view_id}` - `delete_view` (line 219) - auth: Me
- `GET /api/crm/search` - `global_search` (line 231) - auth: Me - ⌘K: households, contacts, leads, opportunities, cases; also matches ids, mobile, email, lead notes (e.g. game tokens) and PAN last 4.
- `POST /api/crm/duplicates/check` - `duplicates_check` (line 245) - auth: Me - Matches on mobile, email, PAN last 4 (strong) or name (weak). Out-of-scope matches are anonymised.
- `GET /api/crm/timeline` - `record_timeline` (line 258) - auth: Me - Activities, cases and audit changes for one record, newest first.
- `GET /api/crm/export/{entity}` - `export_csv` (line 346) - auth: Me

### backend/app/api/crm_phase3.py  (prefix `/api/crm`, 34 endpoints)

- `POST /api/crm/contacts` - `create_contact` (line 166) - auth: Me - Add a person to a household without giving them a login.
- `GET /api/crm/contacts/gaps` - `contact_gaps` (line 200) - auth: Me - Contacts missing a nominee, KYC, FATCA/CRS, or with an expired KYC.
- `GET /api/crm/contacts/{contact_id}` - `get_contact` (line 209) - auth: Me
- `PATCH /api/crm/contacts/{contact_id}` - `update_contact` (line 214) - auth: Me
- `GET /api/crm/contacts/{contact_id}/holdings` - `contact_holdings` (line 251) - auth: Me
- `GET /api/crm/households/{household_id}/aum` - `household_aum` (line 257) - auth: Me - Household AUM roll-up (units × latest AMFI NAV) with per-contact positions and the Direct-plan flag.
- `POST /api/crm/holdings` - `create_holding` (line 282) - auth: Me - Add or update a holding position directly from the CRM.
- `DELETE /api/crm/holdings/{holding_id}` - `delete_holding` (line 309) - auth: Me - Delete a holding position.
- `POST /api/crm/holdings/import` - `import_holdings` (line 400) - auth: Me - Import a CAMS/KFin CAS holdings CSV: positions are matched to contacts and upserted by (contact, folio, scheme). Rows that cannot be matched or parsed are reported, never silently dropped.
- `POST /api/crm/holdings/upload` - `upload_holdings` (line 453) - auth: Me - Upload a CAS PDF, Excel (.xlsx/.xls), or CSV file to import holdings.
- `POST /api/crm/sips` - `create_sip` (line 708) - auth: Me
- `GET /api/crm/sips` - `list_sips` (line 718) - auth: Me
- `GET /api/crm/sips/book` - `sip_book` (line 729) - auth: Me - Active SIP book: count and monthly ₹ (paise).
- `GET /api/crm/sips/alerts` - `sip_alerts` (line 735) - auth: Me
- `POST /api/crm/sips/generate-alerts` - `generate_sip_alerts` (line 740) - auth: Me - Turn SIP-ending, bounce and mandate-expiry alerts into follow-up tasks for the household's RM. Idempotent.
- `GET /api/crm/sips/{sip_id}` - `get_sip` (line 758) - auth: Me
- `PATCH /api/crm/sips/{sip_id}` - `update_sip` (line 767) - auth: Me
- `POST /api/crm/sips/{sip_id}/bounce` - `record_bounce` (line 778) - auth: Me - Record a failed instalment: the SIP is marked bounced and a follow-up task is raised on the next alert run.
- `PUT /api/crm/mandates/{mandate_id}/valid-until` - `set_mandate_valid_until` (line 792) - auth: Me - Mandate expiry date (drives the 'mandate expiring' SIP alert).
- `POST /api/crm/commissions/import` - `import_commissions` (line 830) - auth: Me - Upload a monthly brokerage CSV (folio, scheme_code, month, amount in ₹). Re-uploading a month replaces those lines. Lines whose folio and scheme are not in the holdings are kept but reported as unmatched.
- `GET /api/crm/commissions/summary` - `commission_summary` (line 870) - auth: Me - Trail by household, RM and month (your book only, unless you are admin or compliance).
- `GET /api/crm/suitability/questionnaire` - `suitability_questionnaire` (line 891) - auth: Me
- `POST /api/crm/suitability/assess` - `assess_suitability` (line 898) - auth: Me - Score the risk questionnaire, derive the risk band and the highest riskometer it allows, and set the review date.
- `GET /api/crm/suitability/status` - `suitability_status` (line 931) - auth: Me
- `POST /api/crm/suitability/check` - `suitability_check` (line 949) - auth: Me - What would happen if this product were proposed to this client (ok / warn / block).
- `GET /api/crm/campaigns` - `list_campaigns` (line 1011) - auth: Me
- `POST /api/crm/campaigns` - `create_campaign` (line 1018) - auth: Me
- `POST /api/crm/campaigns/preview` - `preview_campaign` (line 1025) - auth: Me - Who a segment would target, without saving anything.
- `GET /api/crm/campaigns/{campaign_id}` - `get_campaign` (line 1032) - auth: Me
- `PATCH /api/crm/campaigns/{campaign_id}` - `update_campaign` (line 1042) - auth: Me
- `POST /api/crm/campaigns/{campaign_id}/populate` - `populate_campaign` (line 1058) - auth: Me - Add everyone in your book who matches the campaign's segment (existing members are kept).
- `PATCH /api/crm/campaigns/{campaign_id}/members/{contact_id}` - `update_campaign_member` (line 1072) - auth: Me
- `GET /api/crm/teams` - `teams` (line 1090) - auth: Me - Reporting lines. Admins and compliance see all; an RM sees their own team.
- `PUT /api/crm/teams/{rm_id}` - `set_team` (line 1099) - auth: Me

### backend/app/api/crm_products.py  (prefix `/api/crm`, 21 endpoints)

- `GET /api/crm/policies` - `list_policies` (line 403) - auth: Me
- `POST /api/crm/policies` - `create_policy` (line 417) - auth: Me
- `PATCH /api/crm/policies/{policy_id}` - `update_policy` (line 426) - auth: Me
- `GET /api/crm/fds` - `list_fds` (line 443) - auth: Me
- `POST /api/crm/fds` - `create_fd` (line 457) - auth: Me
- `PATCH /api/crm/fds/{fd_id}` - `update_fd` (line 466) - auth: Me
- `GET /api/crm/pms` - `list_pms` (line 483) - auth: Me
- `POST /api/crm/pms` - `create_pms` (line 497) - auth: Me
- `PATCH /api/crm/pms/{pms_id}` - `update_pms` (line 507) - auth: Me
- `GET /api/crm/kyc` - `get_kyc` (line 526) - auth: Me
- `POST /api/crm/kyc` - `upsert_kyc` (line 539) - auth: Me
- `GET /api/crm/mandates` - `list_mandates` (line 560) - auth: Me
- `POST /api/crm/mandates` - `create_mandate` (line 572) - auth: Me
- `PATCH /api/crm/mandates/{mandate_id}` - `update_mandate` (line 584) - auth: Me
- `GET /api/crm/consents` - `list_consents` (line 599) - auth: Me
- `POST /api/crm/consents` - `upsert_consent` (line 609) - auth: Me
- `GET /api/crm/suitability` - `list_suitability` (line 626) - auth: Me
- `POST /api/crm/suitability` - `create_suitability` (line 636) - auth: Me
- `GET /api/crm/disclosures` - `list_disclosures` (line 655) - auth: Me
- `POST /api/crm/disclosures` - `create_disclosure` (line 674) - auth: Me
- `POST /api/crm/import/clients` - `import_clients` (line 707) - auth: Me - Bulk client import. Never fails the batch: bad or duplicate rows are reported in ``skipped`` with a reason. Resolves ``rm_email`` to an RM; creates a household (and a primary member link) when ``household_name`` is given.

### backend/app/api/crm_reports.py  (prefix `/api/crm/reports`, 1 endpoints)

- `GET /api/crm/reports/dashboard` - `reports_dashboard` (line 40) - auth: Me

### backend/app/api/customer_portal.py  (prefix `-`, 6 endpoints)

- `GET /api/me/crm` - `my_crm` (line 40) - auth: Annotated[dict, Depends(get_current_customer)]
- `GET /api/me/messages` - `my_messages` (line 64) - auth: Annotated[dict, Depends(get_current_customer)]
- `POST /api/me/messages` - `send_my_message` (line 91) - auth: Annotated[dict, Depends(get_current_customer)]
- `GET /api/staff/chats` - `staff_chats` (line 96) - auth: Annotated[dict, Depends(staff_only)]
- `GET /api/staff/chats/{customer_id}` - `staff_thread` (line 108) - auth: Annotated[dict, Depends(staff_only)]
- `POST /api/staff/chats/{customer_id}` - `staff_reply` (line 123) - auth: Annotated[dict, Depends(staff_only)]

### backend/app/api/download.py  (prefix `/api/staff/download`, 2 endpoints)

- `POST /api/staff/download` - `start_download` (line 49) - auth: Annotated[dict, Depends(staff_only)]
- `GET /api/staff/download/file` - `fetch_file` (line 82) - auth: Annotated[dict, Depends(staff_only)]

### backend/app/api/equities.py  (prefix `/api/backoffice/equities`, 9 endpoints)

- `GET /api/backoffice/equities/search` - `equities_search` (line 96) - auth: Annotated[dict, Depends(require_staff)]
- `GET /api/backoffice/equities/indices` - `equities_indices` (line 107) - auth: Annotated[dict, Depends(require_staff)]
- `GET /api/backoffice/equities/quotes` - `equities_quotes` (line 114) - auth: Annotated[dict, Depends(require_staff)]
- `PUT /api/backoffice/equities/baskets/{basket_id}/holdings/{symbol}` - `set_holding` (line 153) - auth: Annotated[dict, Depends(require_staff)]
- `GET /api/backoffice/equities/baskets` - `list_baskets` (line 165) - auth: Annotated[dict, Depends(require_staff)]
- `POST /api/backoffice/equities/baskets` - `create_basket` (line 171) - auth: Annotated[dict, Depends(require_staff)]
- `PUT /api/backoffice/equities/baskets/{basket_id}` - `set_basket_symbols` (line 181) - auth: Annotated[dict, Depends(require_staff)]
- `PATCH /api/backoffice/equities/baskets/{basket_id}` - `rename_basket` (line 195) - auth: Annotated[dict, Depends(require_staff)]
- `DELETE /api/backoffice/equities/baskets/{basket_id}` - `delete_basket` (line 210) - auth: Annotated[dict, Depends(require_staff)]

### backend/app/api/finance.py  (prefix `-`, 15 endpoints)

- `GET /api/me/finance` - `my_finance` (line 226) - auth: Annotated[dict, Depends(get_current_customer)]
- `POST /api/me/finance` - `add_entry` (line 242) - auth: Annotated[dict, Depends(get_current_customer)]
- `DELETE /api/me/finance/{entry_id}` - `delete_entry` (line 249) - auth: Annotated[dict, Depends(get_current_customer)]
- `POST /api/me/finance/import` - `import_statement` (line 255) - auth: Annotated[dict, Depends(get_current_customer)] - Bank statement CSV or PDF -> one monthly-average expense per category and one income line. Replaces the previous import.
- `POST /api/me/finance/ask` - `ask` (line 284) - auth: Annotated[dict, Depends(get_current_customer)]
- `POST /api/me/finance/afford` - `check_afford` (line 289) - auth: Annotated[dict, Depends(get_current_customer)]
- `POST /api/me/finance/tax` - `tax_view` (line 300) - auth: Annotated[dict, Depends(get_current_customer)]
- `POST /api/me/finance/bills.ics` - `bills_calendar` (line 309) - auth: Annotated[dict, Depends(get_current_customer)]
- `POST /api/me/finance/report.pdf` - `report` (line 318) - auth: Annotated[dict, Depends(get_current_customer)]
- `POST /api/me/finance/share` - `share_with_advisor` (line 326) - auth: Annotated[dict, Depends(get_current_customer)] - Send a short summary to the Fund Horizon team through the existing chat.
- `GET /api/me/finance/rates` - `rates` (line 336) - auth: Annotated[dict, Depends(get_current_customer)]
- `GET /api/me/finance/prefs` - `get_prefs` (line 346) - auth: Annotated[dict, Depends(get_current_customer)]
- `POST /api/me/finance/prefs` - `set_prefs` (line 351) - auth: Annotated[dict, Depends(get_current_customer)]
- `GET /api/me/finance/household` - `household` (line 360) - auth: Annotated[dict, Depends(get_current_customer)] - Combined totals for the household, counting only members who switched sharing on (and only if you did too). Nobody's individual entries are ever shown.
- `GET /api/staff/finance/{customer_id}` - `staff_finance` (line 407) - auth: Annotated[dict, Depends(staff_only)]

### backend/app/api/fund_performance.py  (prefix `/api/backoffice/mutual-funds/performance`, 13 endpoints)

- `GET /api/backoffice/mutual-funds/performance/meta` - `meta` (line 31) - auth: Me
- `GET /api/backoffice/mutual-funds/performance/trailing` - `trailing` (line 37) - auth: Me
- `GET /api/backoffice/mutual-funds/performance/annual` - `annual` (line 42) - auth: Me
- `GET /api/backoffice/mutual-funds/performance/compare` - `compare` (line 53) - auth: Me
- `GET /api/backoffice/mutual-funds/performance/lumpsum` - `lumpsum` (line 58) - auth: Me
- `GET /api/backoffice/mutual-funds/performance/trailing-mcap` - `trailing_mcap` (line 63) - auth: Me
- `GET /api/backoffice/mutual-funds/performance/lumpsum-multi` - `lumpsum_multi` (line 68) - auth: Me
- `GET /api/backoffice/mutual-funds/performance/consistent` - `consistent` (line 73) - auth: Me
- `GET /api/backoffice/mutual-funds/performance/monthly` - `monthly` (line 78) - auth: Me
- `GET /api/backoffice/mutual-funds/performance/best` - `best` (line 87) - auth: Me
- `GET /api/backoffice/mutual-funds/performance/p2p` - `p2p` (line 92) - auth: Me
- `GET /api/backoffice/mutual-funds/performance/assets` - `assets` (line 99) - auth: Me
- `POST /api/backoffice/mutual-funds/performance/pdf` - `pdf` (line 119) - auth: Me - The table the adviser is looking at, as a PDF. The table comes from the page, so it is only laid out here, never recomputed.

### backend/app/api/fund_tools.py  (prefix `/api/backoffice/mutual-funds/tools`, 2 endpoints)

- `GET /api/backoffice/mutual-funds/tools/spec` - `spec` (line 14) - auth: Me
- `GET /api/backoffice/mutual-funds/tools/run/{tool_id}` - `run` (line 20) - auth: Me

### backend/app/api/hrms.py  (prefix `/api/hrms`, 34 endpoints)

- `GET /api/hrms/stats` - `get_hrms_stats` (line 137) - auth: Annotated[dict, Depends(require_staff)] - Return top-level KPIs for HRMS dashboard.
- `GET /api/hrms/employees` - `list_employees` (line 209) - auth: Annotated[dict, Depends(require_staff)]
- `GET /api/hrms/employees/{emp_id}` - `get_employee` (line 235) - auth: Annotated[dict, Depends(require_staff)]
- `POST /api/hrms/employees` - `create_employee` (line 247) - auth: Annotated[dict, Depends(require_staff)]
- `PATCH /api/hrms/employees/{emp_id}` - `update_employee` (line 307) - auth: Annotated[dict, Depends(require_staff)]
- `DELETE /api/hrms/employees/{emp_id}` - `delete_employee` (line 342) - auth: Annotated[dict, Depends(require_staff)]
- `GET /api/hrms/letters/templates` - `get_letter_templates` (line 490) - auth: Annotated[dict, Depends(require_staff)] - Return available letter templates with default placeholders and texts.
- `GET /api/hrms/templates` - `get_letter_templates` (line 490) - auth: Annotated[dict, Depends(require_staff)] - Return available letter templates with default placeholders and texts.
- `GET /api/hrms/letters` - `list_letters` (line 496) - auth: Annotated[dict, Depends(require_staff)]
- `POST /api/hrms/letters/generate` - `generate_letter` (line 530) - auth: Annotated[dict, Depends(require_staff)]
- `GET /api/hrms/letters/{letter_id}/pdf` - `download_letter_pdf` (line 567) - auth: Annotated[dict, Depends(require_staff)] - Generate and return official letter PDF with company letterhead and signature stamp.
- `GET /api/hrms/payroll/runs` - `list_payroll_runs` (line 611) - auth: Annotated[dict, Depends(require_staff)]
- `POST /api/hrms/payroll/run` - `create_payroll_run` (line 622) - auth: Annotated[dict, Depends(require_staff)] - Execute monthly payroll run for all active and probation staff.
- `POST /api/hrms/payroll/runs` - `create_payroll_run` (line 622) - auth: Annotated[dict, Depends(require_staff)] - Execute monthly payroll run for all active and probation staff.
- `GET /api/hrms/payroll/slips` - `list_payslips` (line 754) - auth: Annotated[dict, Depends(require_staff)]
- `GET /api/hrms/payslips` - `list_payslips` (line 754) - auth: Annotated[dict, Depends(require_staff)]
- `GET /api/hrms/payroll/runs/{run_id}/slips` - `list_run_slips` (line 789) - auth: Annotated[dict, Depends(require_staff)] - Retrieve all payslips for a given payroll run.
- `GET /api/hrms/payroll/slips/{slip_id}/pdf` - `download_payslip_pdf` (line 796) - auth: Annotated[dict, Depends(require_staff)] - Generate and return official monthly salary slip PDF.
- `GET /api/hrms/payslips/{slip_id}/pdf` - `download_payslip_pdf` (line 796) - auth: Annotated[dict, Depends(require_staff)] - Generate and return official monthly salary slip PDF.
- `POST /api/hrms/payslips/{slip_id}/dispatch` - `dispatch_payslip` (line 821) - auth: Annotated[dict, Depends(require_staff)] - Mark a salary slip as dispatched to employee via company portal/email.
- `POST /api/hrms/payroll/runs/{run_id}/dispatch-all` - `dispatch_all_payslips` (line 834) - auth: Annotated[dict, Depends(require_staff)] - Bulk dispatch all salary slips in a payroll run.
- `GET /api/hrms/attendance` - `list_attendance` (line 861) - auth: Annotated[dict, Depends(require_staff)]
- `POST /api/hrms/attendance/punch` - `punch_attendance` (line 891) - auth: Annotated[dict, Depends(require_staff)] - Record or update employee daily attendance punch.
- `POST /api/hrms/attendance/bulk` - `mark_bulk_attendance` (line 921) - auth: Annotated[dict, Depends(require_staff)] - Mark all active employees present/absent for a given date.
- `GET /api/hrms/leaves` - `list_leaves` (line 951) - auth: Annotated[dict, Depends(require_staff)]
- `POST /api/hrms/leaves` - `apply_leave` (line 977) - auth: Annotated[dict, Depends(require_staff)]
- `PATCH /api/hrms/leaves/{leave_id}/status` - `update_leave_status` (line 1004) - auth: Annotated[dict, Depends(require_staff)]
- `GET /api/hrms/id-cards` - `list_id_cards` (line 1027) - auth: Annotated[dict, Depends(require_staff)] - Retrieve list of issued employee ID cards.
- `POST /api/hrms/id-cards/issue` - `issue_id_card` (line 1055) - auth: Annotated[dict, Depends(require_staff)] - Issue official Employee ID card with scannable verification QR code.
- `POST /api/hrms/id-cards/bulk-issue` - `bulk_issue_id_cards` (line 1120) - auth: Annotated[dict, Depends(require_staff)] - Bulk issue ID cards for all active/probation employees without an active card.
- `POST /api/hrms/id-cards/{card_id}/dispatch` - `dispatch_id_card` (line 1170) - auth: Annotated[dict, Depends(require_staff)] - Mark physical ID card as dispatched with courier tracking / handover notes.
- `POST /api/hrms/id-cards/bulk-dispatch` - `bulk_dispatch_id_cards` (line 1200) - auth: Annotated[dict, Depends(require_staff)] - Bulk dispatch multiple ID cards.
- `GET /api/hrms/id-cards/{card_id}/pdf` - `download_id_card_pdf` (line 1221) - auth: Annotated[dict, Depends(require_staff)] - Download official printable ID badge PDF (CR80 or A4 printable sheet).
- `GET /api/hrms/public/verify/{code}` - `public_verify_employee_credential` (line 1249) - Public employee credential verification endpoint for QR scanners. No authentication required.

### backend/app/api/investment_proposal.py  (prefix `/api/backoffice/investment-proposal`, 5 endpoints)

- `GET /api/backoffice/investment-proposal/options` - `options` (line 60) - auth: Me
- `POST /api/backoffice/investment-proposal/suggest` - `suggest` (line 65) - auth: Me
- `GET /api/backoffice/investment-proposal/scheme/{code}` - `scheme` (line 72) - auth: Me
- `POST /api/backoffice/investment-proposal/result` - `result` (line 85) - auth: Me
- `POST /api/backoffice/investment-proposal/pdf` - `pdf` (line 90) - auth: Me

### backend/app/api/learn.py  (prefix `/api/learn`, 15 endpoints)

- `GET /api/learn/me` - `me` (line 300) - auth: Staff
- `GET /api/learn/content/{module}` - `content` (line 362) - auth: Staff
- `POST /api/learn/lessons/{lesson_id}/complete` - `complete_lesson` (line 378) - auth: Staff
- `GET /api/learn/varsity/progress` - `varsity_progress` (line 432) - auth: Staff
- `POST /api/learn/varsity/progress` - `varsity_progress_set` (line 439) - auth: Staff
- `POST /api/learn/quiz/{quiz_id}/start` - `quiz_start` (line 478) - auth: Staff
- `POST /api/learn/quiz/attempts/{attempt_id}/answer` - `quiz_answer` (line 512) - auth: Staff - Practice-mode feedback. The first answer to a question is locked, so feedback cannot be mined for a better score.
- `POST /api/learn/quiz/{quiz_id}/submit` - `quiz_submit` (line 562) - auth: Staff
- `POST /api/learn/quiz/attempts/{attempt_id}/add-missed-to-cards` - `add_missed_to_cards` (line 593) - auth: Staff - Make the flashcards of every lesson with a missed question due now (state kept if already reviewed).
- `GET /api/learn/cards/due` - `cards_due` (line 636) - auth: Staff
- `POST /api/learn/cards/{card_id}/review` - `card_review` (line 657) - auth: Staff
- `GET /api/learn/leaderboard` - `leaderboard` (line 708) - auth: Staff
- `GET /api/learn/admin/user/{sid}` - `admin_user` (line 722) - auth: Admin - Full Academy picture for one staff member: profile, every test (attempted or not) and every attempt.
- `PUT /api/learn/prefs` - `set_prefs` (line 759) - auth: Staff
- `POST /api/learn/migrate-local` - `migrate_local` (line 785) - auth: Staff - Import the old browser-only progress once per staff member. Awards no XP.

### backend/app/api/monthly_report.py  (prefix `/api/backoffice/monthly-report`, 6 endpoints)

- `POST /api/backoffice/monthly-report/parse` - `parse` (line 99) - auth: Me
- `POST /api/backoffice/monthly-report/pdf` - `render` (line 115) - auth: Me
- `POST /api/backoffice/monthly-report/push` - `push` (line 232) - auth: Me - Store the report, then (optionally) email it.
- `GET /api/backoffice/monthly-report/customers/{customer_id}` - `history` (line 273) - auth: Me
- `GET /api/backoffice/monthly-report/customers/{customer_id}/latest` - `latest` (line 287) - auth: Me
- `GET /api/backoffice/monthly-report/{report_id}/pdf` - `stored_pdf` (line 303) - auth: Me

### backend/app/api/plan_picks.py  (prefix `-`, 4 endpoints)

- `GET /api/plans/{plan_id}/ai-picks` - `get_ai_picks` (line 52)
- `PUT /api/plans/{plan_id}/ai-picks` - `save_ai_picks` (line 70)
- `POST /api/staff/ai-picks` - `preview_ai_picks` (line 105) - auth: Annotated[dict, Depends(staff_only)] - Picks for a risk profile that has no saved plan (Risk Profiling Studio). Nothing is stored; repeats are cached.
- `POST /api/staff/ai-picks/backtest` - `backtest_picks` (line 120) - auth: Annotated[dict, Depends(staff_only)]

### backend/app/api/portal.py  (prefix `-`, 4 endpoints)

- `GET /api/plans/{plan_id}/dashboard` - `portal_dashboard` (line 21)
- `GET /api/plans/{plan_id}/health` - `portal_health` (line 27)
- `GET /api/plans/{plan_id}/analytics` - `portal_analytics` (line 33)
- `PATCH /api/plans/{plan_id}` - `patch_plan` (line 39) - Merge a partial body over the stored inputs, recompute and persist.

### backend/app/api/portfolio_review.py  (prefix `/api/backoffice/portfolio-review`, 6 endpoints)

- `POST /api/backoffice/portfolio-review/parse` - `parse` (line 1456) - auth: Me
- `POST /api/backoffice/portfolio-review/analyze` - `analyze` (line 1469) - auth: Me
- `POST /api/backoffice/portfolio-review/pdf` - `render` (line 1480) - auth: Me
- `POST /api/backoffice/portfolio-review/push` - `push` (line 1485) - auth: Me - Store the review on the client's CRM record and (optionally) email the PDF to the client.
- `GET /api/backoffice/portfolio-review/customers/{customer_id}` - `history` (line 1519) - auth: Me
- `GET /api/backoffice/portfolio-review/{review_id}/pdf` - `stored_pdf` (line 1531) - auth: Me

### backend/app/api/rm.py  (prefix `/api/rm`, 2 endpoints)

- `GET /api/rm/customers` - `rm_list_customers` (line 15) - auth: Annotated[dict, Depends(require_role('rm', 'admin'))] - Customers assigned to the signed-in RM. Admins see everyone.
- `GET /api/rm/customers/{customer_id}/plans` - `rm_customer_plans` (line 29) - auth: Annotated[dict, Depends(require_role('rm', 'admin'))] - Plans of one customer. RMs may only view customers assigned to them.

### backend/app/api/routes.py  (prefix `-`, 29 endpoints)

- `GET /healthz` - `healthz` (line 46)
- `GET /api/questionnaire` - `questionnaire` (line 54)
- `GET /api/meta` - `meta` (line 59)
- `POST /api/plans` - `create_plan` (line 89)
- `GET /api/plans/{plan_id}` - `get_plan` (line 103) - Stored plan. With any of step_up, regime, tax_view, apply or reinvest, recompute from the stored inputs (not persisted).
- `DELETE /api/plans/{plan_id}` - `delete_plan` (line 136)
- `GET /api/plans/{plan_id}/report.pdf` - `plan_report` (line 145)
- `GET /api/funds/compare` - `compare_funds` (line 159) - Side-by-side comparison of 2 to 8 funds including return correlation matrix.
- `GET /api/funds/{scheme_code}` - `fund_detail` (line 198)
- `GET /api/funds/{scheme_code}/reference` - `fund_reference` (line 242) - Full AMFI/SEBI reference detail for a scheme: scheme master fields, AMC, fund managers, benchmarks, SEBI category definition, manager changes and field provenance (public, no auth).
- `GET /api/funds/{scheme_code}/quartiles` - `fund_quartiles_route` (line 254) - Advisorkhoj quartile ranks for a scheme (public); ``data`` is null when the fund is not ranked / not covered.
- `GET /api/funds/{scheme_code}/portfolio` - `fund_portfolio` (line 271) - Holdings + sector split from the committed monthly-disclosure snapshot (public); ``data`` is null when the fund has none.
- `GET /api/funds/{scheme_code}/peers` - `fund_peers` (line 293) - Same-category eligible funds ranked by 3Y CAGR, with this fund's own rank (public).
- `GET /api/funds/{scheme_code}/analytics` - `fund_analytics` (line 309) - Deep analytics for a fund: CAGR, rolling returns, SIP XIRR, drawdown, and capture ratios.
- `GET /api/categories/{cat}/ranking` - `category_ranking` (line 370) - Rank all clean schemes in a canonical category by past-performance composite score.
- `POST /api/portfolio/analyze` - `analyze_portfolio` (line 386) - Analyze a user's portfolio: returns, return-correlation overlap, and alternative weights view.
- `POST /api/cas/upload` - `upload_cas` (line 425) - Parse a CAS statement PDF in memory, computing holdings, XIRR, and allocation.
- `GET /api/rag/ask` - `rag_ask_get` (line 459) - Retrieve schemes and synthesize a verifiable descriptive answer.
- `POST /api/rag/ask` - `rag_ask_post` (line 480) - POST variant of mutual fund question-answering with structured payload.
- `POST /api/rag/ingest` - `rag_ingest` (line 495) - Ingest markdown documents from knowledge base into ChromaDB.
- `POST /api/ai/explain/plan` - `ai_explain_plan` (line 513) - Explain a financial plan using AI guardrails with deterministic fallback.
- `POST /api/ai/explain/fund` - `ai_explain_fund` (line 531) - Explain a mutual fund scheme's metrics using AI guardrails with deterministic fallback.
- `POST /api/ai/explain/cas` - `ai_explain_cas` (line 546) - Explain CAS portfolio analysis using AI guardrails with deterministic fallback.
- `GET /api/insurance/document/{slug}` - `get_insurance_document` (line 557) - Access or download official insurance plan specifications and brochure document.
- `GET /api/tax/rules` - `tax_rules` (line 585) - The tax rules the planner uses, with their sources and review status.
- `GET /api/tax/catalog` - `tax_catalog` (line 596) - Instruments catalog: what each is, who it suits, lock-in and tax treatment.
- `GET /api/tax/catalog/{instrument_id}` - `tax_catalog_item` (line 612)
- `POST /api/tax/calc` - `tax_calc` (line 623) - Stateless calculator: both regimes, marginal rate, nudges and after-tax returns. Nothing is saved.
- `POST /api/ai/explain/tax` - `ai_explain_tax` (line 644) - Explain the tax section or one nudge, with guardrails and a deterministic fallback.

### backend/app/api/service_desk.py  (prefix `/api/service-desk`, 4 endpoints)

- `POST /api/service-desk/queries` - `create_query` (line 89) - auth: Me
- `GET /api/service-desk/queries` - `list_queries` (line 103) - auth: Me
- `PATCH /api/service-desk/queries/{query_id}` - `set_status` (line 125) - auth: Me
- `GET /api/service-desk/report-tracker` - `report_tracker` (line 140) - auth: Me - Reports generated and emailed in the current send cycle, and the ones still unsent.

### backend/app/api/trade.py  (prefix `/api/backoffice/trade`, 19 endpoints)

- `GET /api/backoffice/trade` - `trade_desk` (line 124) - auth: Annotated[dict, Depends(require_staff)] - Full Trade desk snapshot for the signed-in staff member.
- `PATCH /api/backoffice/trade/config` - `trade_config` (line 131) - auth: Annotated[dict, Depends(require_staff)]
- `GET /api/backoffice/trade/universe` - `trade_universe` (line 142) - auth: Annotated[dict, Depends(require_staff)]
- `POST /api/backoffice/trade/bars` - `trade_inject_bars` (line 150) - auth: Annotated[dict, Depends(require_staff)] - Inject offline / fixture chart bars (and optional 60d pool for Time Machine).
- `POST /api/backoffice/trade/scan/daily` - `trade_scan_daily` (line 164) - auth: Annotated[dict, Depends(require_staff)]
- `POST /api/backoffice/trade/scan/orb` - `trade_scan_orb` (line 185) - auth: Annotated[dict, Depends(require_staff)]
- `POST /api/backoffice/trade/entry` - `trade_entry` (line 207) - auth: Annotated[dict, Depends(require_staff)]
- `POST /api/backoffice/trade/plan` - `trade_plan` (line 228) - auth: Annotated[dict, Depends(require_staff)]
- `POST /api/backoffice/trade/timemachine` - `trade_timemachine` (line 241) - auth: Annotated[dict, Depends(require_staff)]
- `POST /api/backoffice/trade/size` - `trade_size` (line 256) - auth: Annotated[dict, Depends(require_staff)]
- `POST /api/backoffice/trade/risk` - `trade_risk` (line 269) - auth: Annotated[dict, Depends(require_staff)]
- `GET /api/backoffice/trade/tickets` - `trade_tickets` (line 282) - auth: Annotated[dict, Depends(require_staff)]
- `POST /api/backoffice/trade/approve` - `trade_approve` (line 287) - auth: Annotated[dict, Depends(require_staff)]
- `POST /api/backoffice/trade/fill` - `trade_fill` (line 297) - auth: Annotated[dict, Depends(require_staff)]
- `POST /api/backoffice/trade/flatten` - `trade_flatten` (line 307) - auth: Annotated[dict, Depends(require_staff)]
- `PUT /api/backoffice/trade/alerts` - `trade_set_alerts` (line 320) - auth: Annotated[dict, Depends(require_staff)]
- `POST /api/backoffice/trade/alerts/check` - `trade_check_alerts` (line 330) - auth: Annotated[dict, Depends(require_staff)]
- `POST /api/backoffice/trade/news` - `trade_news` (line 340) - auth: Annotated[dict, Depends(require_staff)]
- `POST /api/backoffice/trade/reset` - `trade_reset` (line 350) - auth: Annotated[dict, Depends(require_staff)]

### backend/app/api/valuation.py  (prefix `/api/backoffice/valuation`, 29 endpoints)

- `GET /api/backoffice/valuation/providers` - `providers` (line 105) - auth: Me
- `GET /api/backoffice/valuation/batches` - `list_batches` (line 111) - auth: Me
- `POST /api/backoffice/valuation/batches` - `create_batch` (line 121) - auth: Me
- `GET /api/backoffice/valuation/batches/{batch_id}` - `get_batch` (line 130) - auth: Me
- `POST /api/backoffice/valuation/batches/{batch_id}/files` - `upload` (line 136) - auth: Me
- `PATCH /api/backoffice/valuation/files/{file_id}/provider` - `set_provider` (line 153) - auth: Me
- `DELETE /api/backoffice/valuation/files/{file_id}` - `remove_file` (line 159) - auth: Me
- `POST /api/backoffice/valuation/batches/{batch_id}/process` - `process` (line 166) - auth: Me
- `GET /api/backoffice/valuation/batches/{batch_id}/preview` - `preview` (line 172) - auth: Me
- `GET /api/backoffice/valuation/batches/{batch_id}/reconciliation` - `reconciliation` (line 178) - auth: Me
- `POST /api/backoffice/valuation/batches/{batch_id}/validate` - `validate` (line 184) - auth: Me
- `POST /api/backoffice/valuation/checks/{check_id}/resolve` - `resolve` (line 190) - auth: Me, Annotated[dict | None, Depends(get_optional_customer)]
- `POST /api/backoffice/valuation/accounts/{account_id}/attest-flows` - `attest` (line 196) - auth: Me, Annotated[dict | None, Depends(get_optional_customer)]
- `GET /api/backoffice/valuation/batches/{batch_id}/consolidated` - `consolidated` (line 209) - auth: Me
- `POST /api/backoffice/valuation/batches/{batch_id}/approve` - `approve` (line 215) - auth: Me
- `GET /api/backoffice/valuation/snapshots/{snapshot_id}` - `snapshot` (line 225) - auth: Me
- `POST /api/backoffice/valuation/snapshots/{snapshot_id}/report` - `generate` (line 231) - auth: Me
- `GET /api/backoffice/valuation/reports/{version_id}/download` - `download` (line 240) - auth: Me
- `GET /api/backoffice/valuation/clients/{client_id}/history` - `history` (line 248) - auth: Me
- `PATCH /api/backoffice/valuation/holdings/{holding_id}` - `edit_holding` (line 258) - auth: Me
- `DELETE /api/backoffice/valuation/holdings/{holding_id}` - `remove_holding` (line 264) - auth: Me
- `POST /api/backoffice/valuation/accounts/{account_id}/holdings` - `add_holding` (line 270) - auth: Me
- `POST /api/backoffice/valuation/accounts/{account_id}/flows` - `add_flows` (line 276) - auth: Me
- `DELETE /api/backoffice/valuation/batches/{batch_id}` - `discard_batch` (line 282) - auth: Me
- `GET /api/backoffice/valuation/batches/{batch_id}/holdings` - `batch_holdings` (line 288) - auth: Me
- `POST /api/backoffice/valuation/reports/{version_id}/email` - `email_report` (line 300) - auth: Me - Email one report version to the client. The address always comes from the CRM record (never from an upload); an opted-out or address-less client is refused. Sent and failed attempts are written to the valuation audit log and the CRM activity feed.
- `GET /api/backoffice/valuation/reports/{version_id}/pack` - `download_pack` (line 341) - auth: Me - Month-end client pack: the report PDF plus every original statement it was built from, as one ZIP.
- `GET /api/backoffice/valuation/clients/{client_id}/files` - `client_files` (line 350) - auth: Me - File repository for a client: every uploaded statement (with SHA-256) and every generated report version.
- `GET /api/backoffice/valuation/files/{file_id}/download` - `download_file` (line 357) - auth: Me

### backend/app/backoffice/mf_reference.py  (prefix `/api/backoffice/mf-reference`, 4 endpoints)

- `GET /api/backoffice/mf-reference/summary` - `summary` (line 113) - auth: Annotated[dict, Depends(require_staff)]
- `GET /api/backoffice/mf-reference/tables/{table}` - `table_rows` (line 134) - auth: Annotated[dict, Depends(require_staff)]
- `GET /api/backoffice/mf-reference/schemes/{scheme_code}` - `scheme_detail` (line 200) - auth: Annotated[dict, Depends(require_staff)]
- `GET /api/backoffice/mf-reference/managers/{manager_id}` - `manager_detail` (line 208) - auth: Annotated[dict, Depends(require_staff)]

### backend/app/main.py  (prefix `-`, 2 endpoints)

- `GET /health/core` - `health_core` (line 334) - Counts of the core product data (PMS + mutual funds). CI fails a deploy whose counts drop below the floors.
- `GET /health` - `health_check` (line 348)

### backend/app/mcp_oauth.py  (prefix `-`, 9 endpoints)

- `GET /.well-known/oauth-protected-resource` - `protected_resource` (line 78)
- `GET /.well-known/oauth-protected-resource/mcp` - `protected_resource` (line 78)
- `GET /.well-known/oauth-authorization-server` - `authorization_server` (line 84)
- `GET /.well-known/oauth-authorization-server/mcp` - `authorization_server` (line 84)
- `POST /oauth/register` - `register` (line 101)
- `GET /oauth/font/{name}` - `font` (line 152) - The project's own Google Sans (same files the PDFs use), so the sign-in page matches the rest of Fund Horizon.
- `GET /oauth/authorize` - `authorize_form` (line 181)
- `POST /oauth/authorize` - `authorize_submit` (line 190)
- `POST /oauth/token` - `token` (line 259)

### backend/app/mcp_server.py  (prefix `-`, 6 endpoints)

- `POST /mcp` - `mcp_endpoint` (line 656)
- `GET /mcp` - `mcp_get` (line 690)
- `POST /api/mcp/tokens` - `create_token` (line 720) - auth: Annotated[dict, Depends(require_staff)]
- `GET /api/mcp/tokens` - `list_tokens` (line 737) - auth: Annotated[dict, Depends(require_staff)]
- `DELETE /api/mcp/tokens/{token_id}` - `revoke_token` (line 747) - auth: Annotated[dict, Depends(require_staff)]
- `POST /api/mcp/connector` - `download_connector` (line 810) - auth: Annotated[dict, Depends(require_staff)] - Create a token and return the personalised one-click connector (.mcpb).

### backend/app/worker_app.py  (prefix `-`, 3 endpoints)

- `GET /health` - `health_check` (line 65)
- `GET /healthz` - `health_check` (line 65)
- `GET /api/meta` - `meta` (line 74)

**Total endpoints found: 459**

### PART B. BACKEND MODULES: every file, class and function

Each file lists its purpose (module docstring) then every top-level function/class, with arguments and first docstring line. `_name` = private helper.

### backend/app/__init__.py  (0 lines)


### backend/app/ai/__init__.py  (4 lines)

Purpose: AI explanation package using LiteLLM with strict guardrails.


### backend/app/ai/backtest.py  (97 lines)

- `_daily(code)`
- `_monthly(code)`
- `_navs(codes)`
- `_trailing(growth, years)`
- `backtest(picks)` - picks: [{scheme_code, weight_pct}]. None when the oldest fund has under a year of NAVs.

### backend/app/ai/client.py  (190 lines)

- constant `PROVIDER_URLS` = {'groq': 'https://api.groq.com/openai/v1/chat/completions', 'gemini': 'https://generativelanguage.googleapis.com/v1beta/openai/chat/completions', 'openrouter': 'https://openrouter.ai/api/v1/chat/completions', 'deepseek': 'https://api.deepseek.com/chat/completions'}
- constant `_TRANSIENT` = (408, 425, 429, 500, 502, 503, 504)
- `load_ai_config()` - Effective config (yaml defaults + admin overrides), re-read every call so settings changes apply immediately.
- `_model_id(raw)` - Strip the litellm-style provider prefix: groq/llama-3.1-8b-instant -> llama-3.1-8b-instant, openrouter/a/b -> a/b.
- `_post(url, payload, api_key, timeout)`
- `_err(e, api_key)` - (short message with any key removed, worth retrying).
- `_try_provider(p, messages, settings, max_tokens, timeout, ignore_cooldown)` - One provider with retries. Returns (text, attempt record). Records health stats.
- `call_llm_ex(prompt, system_prompt, only, max_tokens, timeout, chain)` - Run the configured fallback chain. Returns {text, provider, model, attempts[]}; text is None when every provider failed.
- `call_llm(prompt, system_prompt, only, max_tokens, timeout, chain)` - (response_text, provider_name) from the first provider in the chain that answers, or (None, None).
- `probe_provider(name)` - One tiny live call to a single provider, ignoring cooldown (used by the Test button). Never raises.
- `call_openai_json(system_prompt, user_prompt, max_output_tokens)` - One OpenAI Responses API call that must return a JSON object. None on any failure (caller falls back).

### backend/app/ai/control.py  (236 lines)

- constant `CHAINS` = {'explain': 'Plan, fund, CAS and tax explanations', 'ask_ai': 'Ask AI second opinion on a holding'}
- constant `DEFAULT_CHAINS` = {'explain': None, 'ask_ai': ['groq-large', 'deepseek']}
- constant `SETTINGS_LIMITS` = {'timeout_seconds': (3, 180, 15), 'max_retries': (0, 5, 2), 'temperature': (0.0, 2.0, 0.1), 'max_tokens': (50, 32000, 800), 'failure_threshold': (1, 20, 3), 'cooldown_seconds': (5, 3600, 60)}
- constant `EFFORTS` = ('', 'minimal', 'low', 'medium', 'high')
- constant `_NAME` = re.compile('^[a-z0-9][a-z0-9_-]{1,31}$')
- constant `_ENV` = re.compile('^[A-Z][A-Z0-9_]{2,63}$')
- constant `_YAML` = Path(__file__).resolve().parent.parent / 'config' / 'ai.yaml'
- constant `_DDL` = 'CREATE TABLE IF NOT EXISTS fh_ai_config (id INTEGER PRIMARY KEY CHECK (id = 1), config TEXT NOT NULL, version INTEGER NOT NULL, updated_at TEXT NOT NULL, updated_by TEXT)'
- constant `_LOCK` = threading.Lock()
- `_conn()`
- `_yaml_defaults()`
- `saved()`
- `effective_config()` - yaml defaults + saved overrides, in the same shape the client has always read, plus `chains` and `picks`.
- `_num(v, key)`
- `_safe_url(url)`
- `validate(doc)` - Return a clean overrides document or raise ValueError. Unknown keys are dropped.
- `save(doc, actor)`
- `reset(actor)`
- `_stat(name)`
- `in_cooldown(name)`
- `record(name, ok, ms, error, settings)`
- `status()`
- `view()` - Everything the settings screen needs in one payload (no secrets).

### backend/app/ai/explain.py  (267 lines)

- constant `_CACHE_MAX` = 256
- `_cache_key(kind, data)`
- `_remember(ck, res)` - Cache only real AI answers (a template shown because the AI was briefly down must not stick), bounded in size.
- `explain_plan(plan_data)` - Explain a financial plan's allocation, goal SIPs, and stress test.
- `explain_fund(fund_data)` - Explain a fund's historical performance, volatility, and capture characteristics.
- `explain_cas(cas_data)` - Explain a CAS statement analysis: XIRR, asset allocation, and direct vs regular mix.
- `_inr(v)`
- `explain_tax(tax_data, nudge_id)` - Explain the tax section (or one nudge) in plain English.

### backend/app/ai/guardrails.py  (106 lines)

- constant `BANNED_PATTERN` = re.compile(f"\\b({'|'.join((re.escape(w) for w in BANNED_WORDS))})\\b", re.IGNORECASE)
- constant `PAN_PATTERN` = re.compile('\\b[A-Z]{5}[0-9]{4}[A-Z]\\b', re.IGNORECASE)
- constant `EMAIL_PATTERN` = re.compile('\\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Z|a-z]{2,}\\b')
- constant `PHONE_PATTERN` = re.compile('\\b(\\+91[\\-\\s]?)?[6-9]\\d{9}\\b')
- constant `NUMBER_PATTERN` = re.compile('(?<![A-Za-z_])(?:\\b\\d+(?:,\\d+)*(?:\\.\\d+)?%?)(?![A-Za-z_])')
- `normalize_number(raw)` - Normalize string number like '12.5%' or '1,23,456' to float.
- `extract_numbers_from_payload(obj)` - Recursively collect all numeric values in a JSON payload.
- `extract_numbers_from_text(text)` - Collect all numeric values mentioned in generated text.
- `verify_number_consistency(generated_text, payload_numbers)` - Check that numbers in generated output exist in payload (within tolerance).
- `scan_banned_wording(text)` - Returns True if text is clean; False if banned compliance wording is present.
- `scrub_pii(text_or_obj)` - Scrub PANs, emails, and phone numbers from strings or structured payloads.
- `append_statutory_disclosures(text)` - Append mandatory statutory attribution and educational notice.

### backend/app/ai/picks.py  (158 lines)

- constant `MAX_PICKS` = 6
- constant `_FIELDS` = ('ret_1y', 'cagr_3y', 'cagr_5y', 'vol_3y', 'sharpe_3y', 'max_drawdown_3y')
- constant `SYSTEM` = 'Pick 3-6 funds for an Indian investor using ONLY the candidate codes. Weights total 100. Fit the risk band, allocation and market. Reply JSON only: {"p":[["code",weight,"reason of at most 8 words, no digits"]],"m":"one short sentence on the market, no digits"}. ' + 'Never use prohibited promotional words: ' + ', '.join(sorted(BANNED_WORDS)) + '.'
- constant `PER_CATEGORY` = 2
- constant `MAX_OUTPUT_TOKENS` = 1200
- `_num(v)`
- `candidates()`
- `market_context(conn)`
- `_template_reason(c)`
- `_rule_picks(cands)`
- `_normalise(picks)`
- `validate_weights(picks, allowed)` - Raise ValueError unless picks are 1..MAX_PICKS distinct FH-list funds with weights totalling 100.
- `shortlist(cands)` - Strongest PER_CATEGORY funds by 3Y Sharpe in each category; funds without history are left out.
- `_parse(ai)`
- `generate(plan, conn)`

### backend/app/api/__init__.py  (0 lines)


### backend/app/api/_clip.py  (19 lines)

Purpose: BaseModel that truncates over-long str fields to their max_length instead of rejecting the request.

- class `ClipModel(BaseModel)`
    - `._clip(data)`

### backend/app/api/admin.py  (354 lines)

- `_verify_admin_key(x_admin_key)` - Validate the admin key from the X-Admin-Key header. Fails closed.
- `admin_health(x_admin_key)` [route GET /health] - Overall system health and connectivity audit.
- `admin_stats(x_admin_key)` [route GET /stats] - Executive KPI summary for admin dashboard.
- `admin_list_plans(limit, offset, search, x_admin_key)` [route GET /plans] - List customer plans with pagination and search.
- `admin_get_plan(plan_id, x_admin_key)` [route GET /plans/{plan_id}] - Get full plan calculation and inputs.
- `admin_delete_plan(plan_id, x_admin_key)` [route DELETE /plans/{plan_id}] - Delete a plan record.
- `admin_list_cas_sessions(limit, offset, x_admin_key)` [route GET /cas-sessions] - List parsed CAS sessions.
- `admin_get_cas_session(session_id, x_admin_key)` [route GET /cas-sessions/{session_id}] - Get complete CAS portfolio breakdown.
- `admin_list_schemes(search, amc, category, plan, sort_by, order, limit, offset, x_admin_key)` [route GET /schemes] - Search and filter the mutual fund directory.
- `admin_get_config(x_admin_key)` [route GET /config] - Inspect model assumptions, asset allocation tables, and scoring parameters.
- class `RefreshRequest(BaseModel)`
    - field `dry_run`: bool
- class `CustomerUpdate(BaseModel)`
    - field `role`: str | None
    - field `assigned_rm_id`: str | None
- `admin_list_customers(customer, limit, offset)` [route GET /customers] - List customer accounts with plan counts. Session-role auth; never exposes password hashes.
- `admin_update_customer(customer_id, body, customer)` [route PATCH /customers/{customer_id}] - Update a customer's role or RM assignment. An admin cannot change their own role.
- `admin_trigger_refresh(req, x_admin_key)` [route POST /refresh] - Trigger data refresh orchestrator.

### backend/app/api/auth.py  (477 lines)

- constant `SESSION_COOKIE` = 'fh_session'
- constant `SESSION_DAYS` = 30
- constant `SESSION_MAX_AGE` = SESSION_DAYS * 24 * 3600
- constant `PBKDF2_ITERATIONS` = 600000
- constant `AUTH_RATE_LIMIT` = 10
- constant `AUTH_RATE_WINDOW_S` = 60.0
- constant `_B` = '/api/backoffice/'
- `peek_customer(request)` - Session owner without side effects; expiry/revocation stay get_current_customer's job.
- `page_restriction_denies(customer, path)` - True if a page-restricted (non-admin) login may not call this API path.
- constant `STAFF_ROLES` = ('admin', 'analyst', 'rm', 'operations', 'read_only', 'compliance')
- constant `GUEST_EMAIL` = 'guest@fundhorizon.local'
- constant `_EMAIL_RE` = re.compile('^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}$')
- constant `_MOBILE_RE` = re.compile('^[6-9]\\d{9}$')
- `_reset_auth_rate_limits()` - Test hook: clear the in-memory auth rate-limit counters.
- `_client_ip(request)`
- `_check_auth_rate_limit(request)`
- `_pbkdf2_hex(password, salt_bytes, iters)`
- `_hash_password(password)`
- `_verify_password(password, stored)`
- constant `_DUMMY_HASH` = 'pbkdf2_sha256$600000$00000000000000000000000000000000$0000000000000000000000000000000000000000000000000000000000000000'
- `_normalize_mobile(raw)`
- constant `_LEGACY_PAGES` = {'/backoffice/macro', '/backoffice/derivatives'}
- constant `_REMOVED_PAGES` = {'/backoffice/flows', '/backoffice/research'}
- `migrate_pages(pages)` - Map removed pages away. Never return empty for a restricted login: an empty list means unrestricted.
- `_public_customer(row)`
- `_parse_dt(value)`
- `_new_session_token(customer_id)`
- `_cookie_settings()` - Same-origin internal deployment: Secure + HttpOnly + SameSite=Lax.
- `_set_session_cookie(response, token)`
- `_clear_session_cookie(response)`
- `_token_from_request(request)`
- `verify_csrf(request)` - CSRF validation for cookie-authenticated mutation requests.
- `get_current_customer(request)` - Return the signed-in customer/staff public record, or raise 401.
- `get_optional_customer(request)` - Return the signed-in customer, or None for anonymous requests.
- `require_role(*roles)` - Dependency factory: allow only accounts whose role is in ``roles``.
- `require_staff(customer)` - Dependency: require an active staff member.
- `require_backoffice_role(*roles)` - Dependency factory: require one of the specified backoffice roles.
- class `SignupRequest(BaseModel)`
    - field `name`: str
    - field `email`: str
    - field `mobile`: str
    - field `password`: str
    - field `consent`: bool
    - `._name(v)`
    - `._email(v)`
    - `._mobile(v)`
    - `._password(v)`
    - `._consent(v)`
- class `LoginRequest(BaseModel)`
    - field `email`: str
    - field `password`: str
- `signup(body, request, response)` [route POST /signup]
- `login(body, request, response)` [route POST /login]
- `guest_login(request, response)` [route POST /guest] - Passwordless read-only staff session. Off unless FH_GUEST_LOGIN is set.
- `logout(request, response)` [route POST /logout]
- `me(customer)` [route GET /me]
- `my_plans(customer, limit, offset)` [route GET /me/plans]

### backend/app/api/backoffice.py  (3077 lines)

- constant `_SERVICE` = BackofficeService()
- constant `_REPO` = BackofficeRepository()
- constant `_SCREENING_SERVICE` = ScreeningService(_REPO)
- `search_scopes(staff)` [route GET /search/scopes]
- `universal_search_endpoint(staff, q, scope)` [route GET /search] - One query across funds, managers, PMS, AMCs, CRM records and news/notes (CRM hits follow the RM's own book).
- `backoffice_overview(staff)` [route GET /overview] - Aggregate market overview and system telemetry for staff dashboard.
- `_market_desk(request, path)`
- `market_desk_home(request, staff)` [route GET /markets] - Live market dashboard HTML, served on this origin with third-party chrome stripped.
- `market_desk_path(path, request, staff)` [route GET /markets/{path:path}]
- `backoffice_series(instrument_id, staff, limit)` [route GET /series/{instrument_id}] - Stored observation history for one overview indicator (FX, yields, VIX), oldest first.
- `backoffice_news(staff, limit, category, source)` [route GET /news] - Latest headlines collected from open RSS feeds (RBI, SEBI, PIB and major Indian business outlets).
- constant `NSE_HOLIDAYS_SET` = {'2025-01-26', '2025-02-26', '2025-03-14', '2025-03-31', '2025-04-10', '2025-04-14', '2025-04-18', '2025-05-01', '2025-08-15', '2025-08-27', '2025-10-02', '2025-10-21', '2025-10-22', '2025-11-05', '2025-12-25', '2026-01-26', '2026-02-17', '2026-03-04', '2026-03-20', '2026-04-03', '2026-04-14', '2026-04-17', '2026-04-20', '2026-05-01', '2026-05-27', '2026-06-25', '2026-08-15', '2026-09-14', '2026-1 ...
- constant `_PMS_LIST_TTL_SECONDS` = 60.0
- `backoffice_pms_strategies(staff, provider)` [route GET /pms/strategies] - All APMI-reported PMS strategies (latest month) plus any manually imported strategy rows.
- constant `_PMS_DETAIL_TTL_SECONDS` = 24 * 3600.0
- `_pms_detail(ia_id)` - APMI strategy page facts: fresh cache, else a live fetch, else stale cache. Returns (detail, error).
- `_mgr_norm(name)`
- `backoffice_pms_manager(staff, name, provider)` [route GET /pms/manager] - Strategies run by one APMI fund manager. APMI lists managers only on each strategy page, so check the firm's strategies.
- `backoffice_pms_strategy_detail(ia_id, staff)` [route GET /pms/strategies/{ia_id}] - Everything known about one PMS strategy: monthly performance history, APMI profile, sibling strategies.
- `backoffice_pms_providers(staff)` [route GET /pms/providers] - Every SEBI-registered portfolio manager listed by APMI, with reported strategy count and total AUM.
- `backoffice_pms_upload_document(staff, file, password)` [route POST /pms/upload-document] - Staff upload of PMS factsheet, WealthSpectrum valuation, or attribution report. Processed strictly in memory with no raw storage of client PDF or passwords.
- `backoffice_pms_attribution(staff, body)` [route POST /pms/attribution] - Benchmark-relative Brinson-Fachler attribution given portfolio and benchmark sector weights & returns.
- `backoffice_pms_matrix(staff)` [route GET /pms/matrix] - Data availability matrix across the 9 curated PMS strategies.
- `backoffice_pms_accounts(staff)` [route GET /pms/accounts] - List PMS accounts within user's scope (RM scoped to assigned households, Admin sees all).
- `backoffice_pms_account_tracker(account_id, staff)` [route GET /pms/accounts/{account_id}/tracker] - Detailed PMS account ledger: holdings, cash flows, valuations, XIRR, and HWM fee estimates.
- `_enrich_pms_tracker(tracker)` - Attach valuation, XIRR, Modified Dietz and HWM fee estimates to a raw account ledger.
- `backoffice_factsheets(staff, kind, id)` [route GET /factsheets] - Official factsheets (newest first) for a mutual fund (AMFI code: its AMC's factsheets) or PMS strategy (APMI id).
- `backoffice_factsheet_file(factsheet_id, staff)` [route GET /factsheets/{factsheet_id}/file]
- constant `_PCT_METRICS` = ('ret_1m', 'ret_3m', 'ret_6m', 'ret_1y', 'cagr_3y', 'cagr_5y', 'cagr_7y', 'cagr_10y', 'cagr_since_inception', 'vol_3y', 'max_drawdown_3y', 'max_drawdown_all')
- `_num_or_none(v, scale)`
- `_benchmark_series(cat)` - Benchmark name plus a month-end NAV series of a passive fund tracking it; None when no tracker exists.
- `backoffice_mf_peers(scheme_code, staff, limit)` [route GET /mutual-funds/{scheme_code}/peers] - Same-category, same-plan funds ranked by 3Y CAGR, plus this fund's own rank (any plan, unlike the public route).
- `backoffice_mf_performance(scheme_code, request, staff)` [route GET /mutual-funds/{scheme_code}/performance] - Trailing returns, risk stats and month-end NAV history for one scheme, from the AMFI + mfapi.in dataset.
- `_mgr_key(name)`
- `_tenure_cagr(scheme_code, start)` - CAGR of the scheme's month-end NAV from the manager's start month (approximate: first month-end on/after start).
- `backoffice_mf_manager(scheme_code, staff)` [route GET /mutual-funds/{scheme_code}/manager] - Named fund manager of one scheme (from the mf_managers table), or null when none is on file.
- `backoffice_mf_manager_profile(name, staff)` [route GET /mutual-fund-managers/profile] - Bio (data/mf_manager_profiles.json, if curated) plus every scheme the manager runs, with performance.
- `backoffice_compare(staff, type, ids)` [route GET /compare] - Side-by-side compare for PMS strategies or MF schemes (staff only).
- `backoffice_mf_tracker(staff, search, amc, category, plan, recommended, limit, offset)` [route GET /mutual-funds/tracker] - Search and compare mutual fund schemes with AMFI daily NAV values and metrics.
- `_mf_manager_map()` - {scheme_code: (manager_name, manager_start)} from the repo managers table (seed data).
- `_holdings_snapshot()` - Holdings snapshot, never raising: an unreadable snapshot renders as 'unavailable' everywhere instead of failing the research page.
- `_ensure_benchmark_seed(instrument_id)` - Seed mf_benchmark_nav from the committed TRI seed file when the database has no series for this instrument (the scheduled job commits the seed; the API host cannot be written to from GitHub Actions). Best-effort and idempotent: any failure leaves the DB untouched and the caller falls back to the 'not yet ingested' state.
- `_tri_seed_available()` - True when any TRI series exists in the DB or the committed seed.
- constant `_FRAME_TTL_SECONDS` = 300
- constant `_FRAME_LOCK` = threading.Lock()
- `_build_frame(sig, custom)`
- `_refresh_in_background(sig, custom)`
- `_fh_frame(custom)` - Scored screener frame with manager and consistency inputs.
- `_fh_refresh(frame, force)` - Re-derive score-driven recommendations when the cached frame (data or scoring config) changed. Manual overrides stay on top.
- `_fh_status(df)`
- `backoffice_fh_methodology(staff)` [route GET /mutual-funds/fh-score/methodology]
- class `FhConfigPatch(BaseModel)`
    - field `patch`: dict
- `backoffice_fh_config(body, admin)` [route PUT /mutual-funds/fh-score/config]
- `backoffice_mf_explain(staff, code, metric, custom)` [route GET /mutual-funds/screener/explain] - Why a fund has a given screener value, computed live from the same frame the table uses.
- `backoffice_next_wave_detail(staff, code, input, kind)` [route GET /mutual-funds/next-wave/detail] - Drill-down behind one Next Wave input: its history (windows, years, months) or the peer ranking.
- `backoffice_mf_screener(staff, sector, category, plan, search, sort, order, f, recommended, next_wave, format, limit, offset, amc, manager, min_tenure, include_unknown, quartile, quartile_period, include_unavailable, watchlist, custom)` [route GET /mutual-funds/screener] - Trendlyne-style screener over the AMFI + mfapi.in dataset: categories, returns, risk, FH checklist score.
- `backoffice_ai_config(admin)` [route GET /ai/config]
- `backoffice_ai_status(admin)` [route GET /ai/status] - Cheap live poll: provider health plus the config version, so the screen refetches the full config only when it changes.
- `backoffice_ai_config_save(body, admin)` [route PUT /ai/config]
- `backoffice_ai_config_reset(admin)` [route DELETE /ai/config]
- `backoffice_ai_test(provider, admin)` [route POST /ai/test/{provider}]
- class `ResolveHoldingRequest(BaseModel)`
    - field `code`: str
    - field `raw_name`: str
    - field `statement_value`: float | None
    - field `total_value`: float | None
- `backoffice_portfolio_screen(staff, file, password)` [route POST /mutual-funds/portfolio-screen] - Internal MF portfolio screening: parse client statement (any file type) in memory, match holdings, assign FH scores and signals.
- `backoffice_resolve_holding(staff, body)` [route POST /mutual-funds/resolve-holding] - Re-score a holding when staff manually assigns an AMFI scheme.
- class `AskAiHolding(BaseModel)`
    - field `code`: str
    - field `weight_pct`: float | None
- class `AskAiRequest(BaseModel)`
    - field `code`: str
    - field `weight_pct`: float | None
    - field `portfolio`: list[AskAiHolding]
- constant `_ASK_AI_SYSTEM` = "You are a senior mutual-fund research analyst advising an admin at an AMFI-registered distributor about one holding in a client's portfolio. Write in plain, simple English a non-specialist can follow, and always explain WHY. You are given the fund's data (returns history, risk, ranks), how the client's portfolio is split by category, the holdings overlap between this fund and the client's other f ...
- constant `_ASK_AI_TEXT_KEYS` = ('summary', 'allocation_view', 'historical_view', 'macro_view', 'micro_view', 'cycle_view', 'primary_markets_view', 'secondary_markets_view', 'flows_view', 'rebalancing_view', 'what_would_change_view')
- constant `_ASK_AI_STANCES` = {'Buy', 'Hold', 'Sell'}
- `_ask_ai_json(text)`
- `_market_snapshot()` - Compact live market context from Fund Horizon's own collectors (indices, VIX, yields, FX, flows, headlines).
- `_ask_ai_portfolio_context(frame, code, holdings)` - Category split of the client's portfolio and this fund's holdings overlap with the others. Categories come from the scored frame by scheme code, never from client-supplied labels.
- `backoffice_ask_ai(staff, body)` [route POST /mutual-funds/ask-ai] - Staff-only AI second opinion (Buy/Hold/Sell + reasons) for one matched fund. Facts come from the scored frame by scheme code, never from client-supplied text, so a crafted PDF name cannot steer the prompt.
- constant `_PORTFOLIO_SUFFIXES` = (' - Direct Plan - Growth', ' - Regular Plan - Growth')
- `_portfolio_key(name)`
- `_round_or_none(v, ndigits)`
- `backoffice_mf_managers(staff, search, min_tenure, sort, order, limit, offset)` [route GET /mutual-funds/managers] - Manager directory: repo managers joined to the screener frame.
- `_month_end_series(nav)`
- `_calendar_year_returns(monthly)` - Calendar-year return per year with a full year of month-end NAVs (Dec prior year + all 12 months).
- `_manager_profiles()` - Published manager bios (data/mf_manager_profiles.json); empty on any read failure.
- `_v2_blocks(scheme_code, row, monthly)` - MF Research V2 blocks for one fund: co-managers + changes + bio, operations snapshot, portfolio coverage, and vs-index metrics.
- `backoffice_mf_research_detail(scheme_code, staff)` [route GET /mutual-funds/{scheme_code}/research-detail] - One fund's research detail: computed quartiles/percentiles/manager from the screener frame, plus NAV-derived consistency metrics vs the category median.
- `backoffice_mf_research_v2(scheme_code, staff)` [route GET /mutual-funds/{scheme_code}/research-v2] - MF Research V2 blocks for one fund (same payload the research detail carries): co-managers + change history + bio, operations snapshot, portfolio coverage, and vs-index metrics. Read-only.
- `backoffice_mf_portfolio_coverage(staff)` [route GET /mutual-funds/portfolio-coverage] - Holdings snapshot coverage for the research page sector filter: which fund houses and sectors are on file, and the snapshot date. Funds outside this coverage keep 'Sector data unavailable'.
- `backoffice_mf_portfolio_overlap(staff, code_a, code_b)` [route GET /mutual-funds/portfolio-overlap] - Overlap between two funds' holdings, from their snapshots.
- class `MfResearchShortlistCreateRequest(BaseModel)`
    - field `scheme_code`: str
    - field `reason`: str | None
- constant `_SHORTLIST_CSV_COLS` = [('scheme_code', 'Scheme Code'), ('fund', 'Fund Name'), ('category', 'Category'), ('plan', 'Plan'), ('score', 'FH Checklist Score'), ('ret_1y', '1Y %'), ('cagr_3y', '3Y CAGR %'), ('cagr_5y', '5Y CAGR %'), ('sharpe_3y', 'Sharpe 3Y'), ('cap_spread_3y', 'Capture Spread 3Y (%)'), ('quartile_2y', 'Quartile 2Y (computed)'), ('manager_name', 'Fund Manager'), ('manager_tenure_years', 'Manager Tenure (year ...
- `_shortlist_rows(staff_id)` - Active shortlist rows joined to the screener frame. Never reads FH Recommended state.
- `list_mf_research_shortlist(staff, format)` [route GET /mf-research/shortlist] - Staff-private research shortlist, joined to the screener frame.
- `add_mf_research_shortlist(body, request, staff)` [route POST /mf-research/shortlist] - Add (or reactivate) a scheme on the staff member's research shortlist. Adding here never marks anything FH Recommended, and vice versa.
- `remove_mf_research_shortlist(scheme_code, request, staff)` [route DELETE /mf-research/shortlist/{scheme_code}] - Soft-remove a scheme from the staff member's research shortlist.
- class `MfWatchlistRequest(BaseModel)`
    - field `name`: str
- class `MfWatchlistItemRequest(BaseModel)`
    - field `scheme_code`: str
- `list_mf_watchlists(staff)` [route GET /mf-research/watchlists] - Staff-private watchlists with their scheme codes (so any fund page can show membership).
- `create_mf_watchlist(body, request, staff)` [route POST /mf-research/watchlists]
- `delete_mf_watchlist(watchlist_id, request, staff)` [route DELETE /mf-research/watchlists/{watchlist_id}]
- `add_mf_watchlist_fund(watchlist_id, body, request, staff)` [route POST /mf-research/watchlists/{watchlist_id}/funds]
- `remove_mf_watchlist_fund(watchlist_id, scheme_code, request, staff)` [route DELETE /mf-research/watchlists/{watchlist_id}/funds/{scheme_code}]
- `backoffice_mf_quartile_ranking(staff, category, period, plan)` [route GET /mutual-funds/quartile-ranking] - Advisorkhoj quartile rankings (public page, robots-aware, cached 24h).
- `backoffice_mf_quartile_annual(staff, category, plan)` [route GET /mutual-funds/quartile-annual] - Advisorkhoj calendar-year quartile rankings (public page, robots-aware, cached 24h).
- `backoffice_mf_nav_pair_check(staff, limit)` [route GET /mutual-funds/nav-pair-check] - Growth/IDCW pairs sharing an identical latest NAV — data QA check.
- `list_watchlists(staff)` [route GET /watchlists]
- `add_watchlist(body, request, staff)` [route POST /watchlists]
- `delete_watchlist(item_id, request, staff)` [route DELETE /watchlists/{item_id}]
- `get_import_template(import_type, staff)` [route GET /imports/template/{import_type}] - Download CSV template for manual import.
- `preview_manual_import(body, request, staff)` [route POST /imports/preview] - Validate and preview import file rows with detailed error reporting.
- `commit_manual_import(body, request, staff)` [route POST /imports/commit] - Validate and atomically commit manual import rows.
- `backoffice_data_health(staff)` [route GET /data-health] - Detailed data health, source statuses, quotas, and recent audit events.
- `trigger_source_refresh(source_id, request, staff)` [route POST /sources/{source_id}/refresh] - Manually trigger background refresh of an automated source.
- `list_staff_members(admin)` [route GET /staff] - Admin-only list of staff accounts.
- `provision_staff_member(body, request, admin)` [route POST /staff/provision] - Admin endpoint to create or promote staff accounts.
- constant `STAFF_ROLES` = ('admin', 'analyst', 'rm', 'operations', 'read_only', 'compliance')
- constant `BACKOFFICE_PAGES` = ('/backoffice', '/backoffice/pms', '/backoffice/mutual-funds', '/backoffice/equities', '/backoffice/finance-desk', '/backoffice/trade', '/backoffice/data-health', '/backoffice/crm', '/backoffice/operations', '/backoffice/risk-profiling', '/backoffice/learn', '/backoffice/hrms', '/backoffice/settings')
- `_pages_json(pages)`
- `update_staff_member(staff_id, body, request, admin)` [route PATCH /staff/{staff_id}] - Admin: change a staff member's role, deactivate/reactivate them, or reset their password.
- `delete_staff_member(staff_id, request, admin)` [route DELETE /staff/{staff_id}] - Admin: permanently delete a staff record (irreversible; use deactivate to keep history).
- `backoffice_screening_metrics(staff, cat, amc, q_search, as_of)` [route GET /screening/metrics] - Retrieve precomputed screening metrics and facets for S0 universe.
- `backoffice_screening_run(body, request, staff)` [route POST /screening/run] - Execute sequential 5-stage screening funnel on precalculated metrics.
- `backoffice_screening_run_details(run_id, staff)` [route GET /screening/runs/{run_id}] - Retrieve counts and filter metadata of a saved screening run.
- `backoffice_screening_fund_details(scheme_code, staff)` [route GET /screening/funds/{scheme_code}] - Fetch scheme screening row, manager history, PMS cross-links, and research notes.
- `backoffice_list_presets(staff)` [route GET /screening/presets] - List saved screening filter presets for current staff member.
- `backoffice_create_preset(body, request, staff)` [route POST /screening/presets] - Save a new screening preset.
- `backoffice_delete_preset(preset_id, request, staff)` [route DELETE /screening/presets/{preset_id}] - Delete a screening preset owned by current staff member.
- `backoffice_export_screening_csv(run_id, staff, include_retain)` [route GET /screening/export/{run_id}.csv] - Export action (and optional retain) list to formula-sanitized CSV.
- class `BackofficeRiskProfileRequest(BaseModel)`
    - field `first_name`: str
    - field `age`: int
    - field `employment_type`: str
    - field `dependents`: int
    - field `monthly_income`: int
    - field `monthly_expenses`: int
    - field `monthly_emi`: int
    - field `liquid_assets`: int
    - field `investments`: int
    - field `liabilities`: int
    - field `term_cover`: int
    - field `health_cover`: int
    - field `retirement_age`: int
    - field `answers`: dict[str, int]
    - field `fund_picks`: list[dict[str, Any]] | None
- `backoffice_risk_questionnaire(staff)` [route GET /risk-profiling/questionnaire] - Return standard 10-question risk questionnaire.
- `backoffice_evaluate_risk_profile(req, staff)` [route POST /risk-profiling/evaluate] - Evaluate customer risk capacity, tolerance score, final risk band, and target asset allocation.
- `risk_profile_report(req)` - Score a client and render the Risk Profiling and Suitability PDF. Shared by staff and public-link flows.
- `backoffice_risk_profile_report_pdf(req, staff)` [route POST /risk-profiling/report.pdf] - Generate and return official client Risk Profiling and Suitability PDF report.
- class `RecommendedUpdateRequest(BaseModel)`
    - field `kind`: str
    - field `id`: str
    - field `name`: str
    - field `recommended`: bool
    - field `reason`: str
    - field `notes`: str
    - field `effective_date`: str | None
- `_actor(staff)`
- `backoffice_get_recommended()` [route GET /recommended]
- `backoffice_update_recommended(req, staff)` [route POST /recommended]
- class `FhReviewRequest(BaseModel)`
    - field `event_type`: str
    - field `reason`: str
    - field `notes`: str
- `backoffice_fh_review(code, body, staff)` [route POST /mutual-funds/{code}/fh-review]
- `backoffice_fh_history(code, staff)` [route GET /mutual-funds/{code}/fh-history]
- `backoffice_fh_snapshot(code, staff, on, snapshot_id)` [route GET /mutual-funds/{code}/fh-snapshot] - Question A, what did we know then: a stored snapshot by id or as of a date. Never reconstructed.
- `backoffice_fh_snapshot_capture(code, staff)` [route POST /mutual-funds/{code}/fh-snapshot] - Save what the score view shows today, so it can be compared later (Then and now).
- class `FhCorrection(BaseModel)`
    - field `reason`: str
    - field `patch`: dict
- `backoffice_fh_snapshot_correct(snapshot_id, body, admin)` [route POST /mutual-funds/fh-snapshot/{snapshot_id}/correct]
- `backoffice_fh_then_now(code, staff, then, now)` [route GET /mutual-funds/{code}/fh-then-now]
- class `ThesisNote(BaseModel)`
    - field `episode_id`: str
    - field `review_date`: str | None
    - field `missed`: str
    - field `future_selection`: str
    - field `conclusion`: str
- `backoffice_fh_thesis_note(body, staff)` [route POST /mutual-funds/fh-thesis-note]
- `backoffice_fh_outcome(code, staff, episode_id, start, end)` [route GET /mutual-funds/{code}/fh-outcome] - Question B, how did it perform after the recommendation. Needs a genuine recorded start; migration baselines have none. A custom start/end range is a retrospective window, not a recommendation record.
- `backoffice_fh_reconstructed(code, staff, as_of)` [route GET /mutual-funds/{code}/fh-reconstructed] - Question C, labelled reconstruction from stored NAV only.
- `backoffice_fh_breakdown(code, staff, mode)` [route GET /mutual-funds/{code}/fh-score-breakdown] - Score breakdown with its explanations. `mode` previews the other scoring mode without changing the live one.
- `_mode_frame(cfg)`
- `backoffice_fh_comparison(code, staff)` [route GET /mutual-funds/{code}/fh-comparison] - Fund vs benchmark and fund vs category average, as two separate comparisons per period.
- `backoffice_fh_snapshots_run(admin)` [route POST /mutual-funds/fh-snapshots/run]
- `backoffice_official_forms(staff)` [route GET /operations/official-forms] - Official CAMS / KFintech (Karvy) forms catalogue (same data the universal search reads).
- constant `_PDF_LIMIT` = 15000000
- constant `_BROWSER_UA` = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'
- `_fetch_official_pdf(url)` - Download a catalogue form server-side (the publishers send no CORS headers). Only catalogue URLs are fetched.
- `backoffice_official_form_pdf(url, staff)` [route GET /operations/official-forms/pdf] - The PDF of one catalogue form, proxied so the browser editor can open it.
- `backoffice_pdf_fill(staff, edits, drop_fields, url, file, filename, log_filing, form_title, household_id, client_name, folio)` [route POST /operations/pdf-fill] - Draw the editor's typed text, marks, signatures and images onto a PDF (uploaded or from the catalogue).
- constant `FILING_STATUSES` = ('Downloaded', 'Submitted to RTA', 'Ack received')
- `_log_filing_activity(staff, filing, subject)` - Best effort: record the filing on the household's CRM timeline; the register is the source of truth.
- `backoffice_list_filings(staff)` [route GET /operations/filings]
- class `FilingStatusRequest(BaseModel)`
    - field `status`: int
- `backoffice_update_filing(filing_id, body, request, staff)` [route PATCH /operations/filings/{filing_id}] - Move a filing forward: Downloaded -> Submitted to RTA -> Ack received.
- `backoffice_filing_pdf(filing_id, staff)` [route GET /operations/filings/{filing_id}/pdf]
- `get_operations_status(staff)` [route GET /operations/status] - Return RTA and automated forms repository status.

### backend/app/api/category_returns.py  (45 lines)

- `_data(fund_type, period, plan)`
- `category_returns(me, fund_type, period, plan)` [route GET ]
- `xlsx(me, fund_type, period, plan)` [route GET /xlsx]
- `pdf(me, fund_type, period, plan)` [route GET /pdf]

### backend/app/api/client_report.py  (208 lines)

Purpose: Backoffice > Operations > Client report: parse any uploaded statements/factsheets, compute XIRR + investment matrices, render the Fund Horizon consolidated PDF, and push to CRM + email.

- constant `_SCHEMA` = 'CREATE TABLE IF NOT EXISTS client_reports (\n id TEXT PRIMARY KEY, customer_id TEXT NOT NULL, report_date TEXT, data TEXT NOT NULL, pdf BLOB NOT NULL,\n emailed_at TEXT, created_at TEXT NOT NULL, created_by TEXT)'
- class `Row(BaseModel)`
    - field `name`: str
    - field `folio`: str
    - field `invested`: float
    - field `investments`: float
    - field `div_reinv`: float
    - field `div_payout`: float
    - field `units`: float
    - field `nav`: float
    - field `value`: float
    - field `ann_ret`: float
    - field `weight`: float
    - field `abs_ret`: float
    - field `isin`: str | None
    - field `code`: str | None
    - field `asset_class`: str
    - field `category`: str
    - field `from_date`: str
    - field `to_date`: str
    - field `days`: int | None
    - field `inst`: str
    - field `period`: str
    - field `flag`: str
    - field `flows`: list[list[Any]]
    - field `source_file`: str
    - field `provider`: str
    - field `lots`: list[list[Any]]
    - field `fy_values`: dict[str, float]
- class `SourceFileRef(BaseModel)`
    - field `id`: str
    - field `name`: str
    - field `kind`: str
    - field `size`: int
- class `Client(BaseModel)`
    - field `name`: str
    - field `date`: str
    - field `arn`: str
    - field `phone`: str
    - field `email`: str
    - field `pan`: str
    - field `inception`: str
    - field `timeframe`: str
- class `FactItem(BaseModel)`
    - field `label`: str
    - field `value`: str
- class `Factsheet(BaseModel)`
    - field `source`: str
    - field `items`: list[FactItem]
- class `Report(BaseModel)`
    - field `client`: Client
    - field `xirr`: float | None
    - field `rows`: list[Row]
    - field `factsheets`: list[Factsheet]
    - field `matrices`: dict[str, Any] | None
    - field `source_files`: list[SourceFileRef]
    - field `attach_statements`: bool
    - field `sections`: list[str] | None
    - field `txn_years`: list[str] | None
    - field `dashboard`: dict[str, Any] | None
- class `PushIn(BaseModel)`
    - field `customer_id`: str
    - field `report`: Report
    - field `send_email`: bool
- `_filename(r)`
- `parse(me, files, password)` [route POST /parse]
- `analyze(report, me)` [route POST /analyze]
- `render(report, me)` [route POST /pdf]
- `push(body, me)` [route POST /push] - Store the report on the client's CRM record and (optionally) email the PDF to the client.
- `history(customer_id, me)` [route GET /customers/{customer_id}]
- `stored_pdf(report_id, me)` [route GET /{report_id}/pdf]

### backend/app/api/crm_auth.py  (42 lines)

- constant `CRM_ROLES` = ('admin', 'rm', 'compliance')
- constant `UNSCOPED_ROLES` = ('admin', 'compliance')
- constant `_SAFE_METHODS` = {'GET', 'HEAD', 'OPTIONS'}
- constant `_READ_ONLY_POSTS` = {'/api/crm/duplicates/check'}
- `unscoped(me)` - True when the account sees every record (admin and compliance).
- `crm_user(request, customer)`

### backend/app/api/crm_core.py  (1808 lines)

- constant `PRODUCT_LINES` = ('mutual_fund', 'life_insurance', 'general_insurance', 'corporate_fd', 'pms')
- constant `WON_STAGE` = 'won'
- constant `LOST_STAGE` = 'lost'
- constant `CLOSED_STAGES` = (WON_STAGE, LOST_STAGE)
- `open_stages(line)`
- `allowed_transitions(line)` - Open stages move freely among themselves and to lost; only the last open stage can win. Won/lost are final.
- `default_probability(line, stage)`
- constant `LEAD_STATUSES` = ('new', 'contacted', 'qualified', 'converted', 'lost')
- constant `ACTIVE_LEAD_STATUSES` = ('new', 'contacted', 'qualified')
- constant `LEAD_SOURCES` = ('sip_calculator', 'website', 'blog', 'referral', 'plan_link', 'qr_code', 'crossword', 'other')
- constant `ACTIVITY_KINDS` = ('call', 'meeting', 'note', 'followup', 'email', 'review', 'whatsapp')
- constant `MEMBER_ROLES` = ('primary', 'spouse', 'child', 'dependent', 'other')
- constant `CASE_CATEGORIES` = ('onboarding', 'kyc', 'mandate', 'transaction', 'folio', 'charges', 'disclosure', 'platform', 'data_privacy', 'other')
- constant `CASE_STATUSES` = ('open', 'in_progress', 'resolved', 'escalated_amc', 'escalated_scores', 'closed')
- constant `CASE_OPEN_STATUSES` = ('open', 'in_progress', 'escalated_amc', 'escalated_scores')
- constant `CASE_RESOLVED_STATUSES` = ('resolved', 'closed')
- constant `GENERATE_TASK_TYPES` = ('policy', 'fd')
- constant `_EMAIL_RE` = re.compile('^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}$')
- constant `_MOBILE_RE` = re.compile('^[6-9]\\d{9}$')
- constant `_INTL_MOBILE_RE` = re.compile('^\\+[1-9]\\d{6,14}$')
- class `_Scope(NamedTuple)`
- `_scope(me)` - Household/customer ids visible to an RM (two queries). Admins are unscoped.
- `_owner(me, value)` - List filters accept the literal ``me`` for the signed-in user.
- `_viewer(me)` - The RM team (just themselves for a plain RM) to filter list queries by; None when unscoped.
- `_public_customer(row)`
- `_customer_or_404(customer_id)`
- `_customer_name(customer_id)`
- `_require_rm_account(rm_id)`
- `_assignee(me, value, create)` - Resolve ``assigned_rm_id``: RMs can only assign to themselves; admins to any RM/admin (or nobody).
- `_check_enum(value, allowed, field)`
- `lead_range_filters(source, created_from, created_to)` - Validated source list + IST date range for the leads list and its export.
- `_clean_str(value, field, min_len)`
- `_check_email(value, field)`
- `_check_mobile(value)` - 10-digit Indian mobile (optional +91/91/0 prefix), or ``+<cc><number>`` for NRIs.
- `_check_date(value, field)` - Accept YYYY-MM-DD or ISO-8601; return normalized ISO string.
- `_past_warnings(due_at)` - A due date before today (IST) is allowed but flagged.
- `_with_warnings(row, warnings)`
- `_visible_household(h, me, scope)`
- `_visible_lead(lead, me, scope)`
- `_visible_opportunity(opp, me, scope)`
- `_visible_case(case, me, scope)`
- `_visible_activity(act, me, scope)`
- `_get_visible(getter, rec_id, me, scope, visible_fn, noun)`
- `_utcnow()`
- class `HouseholdCreate(BaseModel)`
    - field `name`: str
    - field `primary_customer_id`: str | None
    - field `rm_id`: str | None
    - field `notes`: str | None
- class `HouseholdUpdate(BaseModel)`
    - field `name`: str | None
    - field `primary_customer_id`: str | None
    - field `rm_id`: str | None
    - field `notes`: str | None
- class `MemberCreate(BaseModel)`
    - field `customer_id`: str
    - field `role`: str
    - field `override`: bool
- class `LeadCreate(BaseModel)`
    - field `name`: str
    - field `email`: str | None
    - field `mobile`: str | None
    - field `source`: str
    - field `notes`: str | None
    - field `assigned_rm_id`: str | None
    - field `allow_duplicates`: bool
- class `LeadUpdate(BaseModel)`
    - field `name`: str | None
    - field `email`: str | None
    - field `mobile`: str | None
    - field `status`: str | None
    - field `assigned_rm_id`: str | None
    - field `notes`: str | None
- class `LeadConvert(BaseModel)`
    - field `household_name`: str | None
    - field `household_id`: str | None
    - field `member_role`: str | None
    - field `invite_to_portal`: bool
    - field `password`: str | None
- class `OpportunityCreate(BaseModel)`
    - field `household_id`: str | None
    - field `customer_id`: str | None
    - field `product_line`: str
    - field `title`: str
    - field `amount`: int | None
    - field `stage`: str | None
    - field `probability`: int | None
    - field `expected_close`: str | None
    - field `assigned_rm_id`: str | None
    - field `notes`: str | None
    - field `scheme_code`: str | None
    - field `riskometer`: int | None
    - field `suitability_override_reason`: str | None
- class `OpportunityUpdate(BaseModel)`
    - field `stage`: str | None
    - field `probability`: int | None
    - field `amount`: int | None
    - field `expected_close`: str | None
    - field `notes`: str | None
    - field `assigned_rm_id`: str | None
    - field `title`: str | None
    - field `lost_reason`: str | None
    - field `won_amount`: int | None
- class `ActivityCreate(BaseModel)`
    - field `kind`: str
    - field `subject`: str
    - field `body`: str | None
    - field `household_id`: str | None
    - field `customer_id`: str | None
    - field `opportunity_id`: str | None
    - field `case_id`: str | None
    - field `lead_id`: str | None
    - field `policy_id`: str | None
    - field `fd_id`: str | None
    - field `due_at`: str | None
    - field `assigned_rm_id`: str | None
- class `ActivityUpdate(BaseModel)`
    - field `done_at`: str | None
    - field `subject`: str | None
    - field `body`: str | None
    - field `due_at`: str | None
    - field `assigned_rm_id`: str | None
- class `CaseCreate(BaseModel)`
    - field `customer_id`: str
    - field `category`: str
    - field `subject`: str
    - field `body`: str | None
    - field `sla_due_at`: str | None
- class `CaseUpdate(BaseModel)`
    - field `status`: str | None
    - field `sla_due_at`: str | None
    - field `body`: str | None
- class `GenerateTasksRequest(BaseModel)`
    - field `type`: str
- `list_households(me, response, page, rm_id, tier)` [route GET /households]
- `create_household(body, me)` [route POST /households]
- `get_household(household_id, me)` [route GET /households/{household_id}]
- `update_household(household_id, body, me)` [route PATCH /households/{household_id}]
- `add_household_member(household_id, body, me)` [route POST /households/{household_id}/members]
- `list_leads(me, response, page, status, assigned_rm_id, source, created_from, created_to)` [route GET /leads]
- `get_lead(lead_id, me)` [route GET /leads/{lead_id}]
- class `PublicLeadCapture(BaseModel)`
    - field `name`: str
    - field `phone`: str
    - field `email`: str
    - field `interest`: str | None
    - field `notes`: str | None
- `public_lead_capture(body)` [route POST /public/lead] - Public client intake endpoint (QR code scan). Creates a new lead with source='qr_code', status='new'. No staff session required.
- class `PublicRiskProfile(BaseModel)`
    - field `name`: str
    - field `email`: str
    - field `phone`: str
    - field `password`: str
    - field `consent`: bool
    - field `ref`: str | None
    - field `age`: int
    - field `employment_type`: str
    - field `dependents`: int
    - field `monthly_income`: int
    - field `monthly_expenses`: int
    - field `monthly_emi`: int
    - field `liquid_assets`: int
    - field `investments`: int
    - field `liabilities`: int
    - field `term_cover`: int
    - field `health_cover`: int
    - field `retirement_age`: int
    - field `answers`: dict[str, int]
- `public_risk_profile(body, request)` [route POST /public/risk-profile] - Client-facing risk profiling: scores the client, creates their lead + portal account + suitability record, and returns the PDF report. No staff session required (rate limited like signup).
- class `PublicPlanLead(BaseModel)`
    - field `name`: str
    - field `email`: str
    - field `phone`: str
    - field `consent`: bool
    - field `ref`: str | None
    - field `plan`: dict[str, str]
    - field `recorded`: bool
    - field `pdf_base64`: str | None
- `public_plan_lead(body, request)` [route POST /public/plan-lead] - Goal-plan page: saves the visitor as a lead (once), logs a "Risk profiling" activity for Operations, and optionally emails them their plan PDF. No staff session; rate limited like signup.
- class `CrosswordResult(BaseModel)`
    - field `name`: str
    - field `phone`: str
    - field `puzzle_id`: int
    - field `words_correct`: int
    - field `words_total`: int
    - field `seconds_used`: int
- class `CrosswordCheck(BaseModel)`
    - field `phone`: str
- `_crossword_played(phone)`
- `public_crossword_check(body)` [route POST /public/crossword/check] - Lets the game refuse a mobile number that already played, before the timer starts.
- `public_crossword_result(body)` [route POST /public/crossword] - Public crossword game result (QR scan). Saves a lead with source='crossword' and returns a random token.
- `create_lead(body, me)` [route POST /leads]
- `update_lead(lead_id, body, me)` [route PATCH /leads/{lead_id}]
- `convert_lead(lead_id, body, me)` [route POST /leads/{lead_id}/convert]
- `_check_stage(product_line, stage, field)`
- `list_opportunities(me, response, page, product_line, stage, household_id, assigned_rm_id, open, won_this_month)` [route GET /opportunities]
- `get_opportunity(opportunity_id, me)` [route GET /opportunities/{opportunity_id}]
- `create_opportunity(body, me)` [route POST /opportunities]
- `_suitability_for(body, me, repo)` - Riskometer vs the client's assessed limit: warn one step over, block two or more (admin may override with a reason).
- `_stage_change_fields(opp, body)` - Validate a stage move against the transitions map and derive close fields.
- `update_opportunity(opportunity_id, body, me)` [route PATCH /opportunities/{opportunity_id}]
- `pipeline_summary(me, product_line)` [route GET /pipeline] - Open pipeline by stage. Won and lost are excluded from the totals and reported under ``closed``.
- `list_activities(me, response, page, assigned_rm_id, household_id, customer_id, opportunity_id, case_id, lead_id, done, due_before, overdue)` [route GET /activities]
- `create_activity(body, me)` [route POST /activities]
- constant `EMAIL_EXTS` = {'pdf', 'xlsx', 'xls', 'csv', 'docx', 'png', 'jpg', 'jpeg', 'txt'}
- constant `EXTRACT_MAX_BYTES` = 15 * 1024 * 1024
- constant `EMAIL_RE` = re.compile('[^@\\s<>,;]+@[^@\\s<>,;]+\\.[^@\\s<>,;]+')
- constant `PUBLIC_API_URL` = os.environ.get('PUBLIC_API_URL', 'https://api.fundhorizon.website')
- `_unsub_token(customer_id)`
- `_optouts()`
- constant `_EMAIL_HTML_TAGS` = {'p', 'br', 'strong', 'b', 'em', 'i', 'u', 'ul', 'ol', 'li', 'a', 'span', 'div', 'img'}
- constant `_EMAIL_HTML_DROP_CONTENT` = {'script', 'style'}
- constant `_EMAIL_SPAN_STYLES` = {'font-family', 'font-size', 'color'}
- `_clean_span_style(style)`
- `sanitize_email_html(value)` - Return ``value`` reduced to the email HTML allowlist above.
- `_parse_send_at(value)`
- `email_extract(me, file)` [route POST /email/extract] - Suggest client / document type / subject / message from an attachment (local OCR, nothing is stored or sent).
- `email_customers(me, subject, message, message_html, customer_ids, emails, files, statement, filing_id, send_at)` [route POST /email] - Email one or more customers via Resend: a contact, a household's members, anyone found by search.
- `email_outbox(me, response, page)` [route GET /email/outbox] - Emails sent from the CRM (newest first), limited to the clients this user can see.
- `_visible_customer(customer_id, me)`
- class `OptOut(BaseModel)`
    - field `opted_out`: bool
- `get_email_optout(customer_id, me)` [route GET /customers/{customer_id}/email-optout]
- `set_email_optout(customer_id, body, me)` [route PUT /customers/{customer_id}/email-optout] - Staff record a client's request not to be emailed (or reverse it).
- `public_unsubscribe(c, t)` [route API_ROUTE /public/unsubscribe] - One-click unsubscribe from the link in every email. The token is an HMAC of the customer id.
- `update_activity(activity_id, body, me)` [route PATCH /activities/{activity_id}]
- `list_cases(me, response, page, status, customer_id, sla_breaching)` [route GET /cases]
- `get_case(case_id, me)` [route GET /cases/{case_id}]
- `create_case(body, me)` [route POST /cases]
- `update_case(case_id, body, me)` [route PATCH /cases/{case_id}]
- `dashboard(me)` [route GET /dashboard]
- `_scoped_product_rows(rows, scope)`
- `_enrich_product_rows(rows)`
- `list_renewals(me, response, page, days)` [route GET /renewals]
- `list_maturities(me, response, page, days)` [route GET /maturities]
- `_resolve_task_rm(item, me, repo)` - RM for a renewal/maturity follow-up: household RM, else customer's RM, else me.
- `generate_renewal_tasks(body, me)` [route POST /renewals/generate-tasks]

### backend/app/api/crm_extras.py  (397 lines)

- constant `LIST_ENTITIES` = ('households', 'contacts', 'leads', 'opportunities', 'activities', 'cases')
- constant `BUILTIN_VIEWS` = [{'id': 'builtin:my-open-leads', 'entity': 'leads', 'name': 'My open leads', 'filters': {'status': ','.join(ACTIVE_LEAD_STATUSES), 'assigned_rm_id': 'me'}, 'columns': [], 'is_default': False}, {'id': 'builtin:overdue-tasks', 'entity': 'activities', 'name': 'Overdue tasks', 'filters': {'overdue': 'true'}, 'columns': [], 'is_default': False}, {'id': 'builtin:sla-breaching-cases', 'entity': 'cases',  ...
- `owners(me)` [route GET /owners] - RM/admin accounts for owner avatars and filters.
- `new_counts(request, me)` [route GET /new-counts] - Admin only: how many records of each kind were created after the given ``<tab>=<ISO time>`` query values. Drives the blue "new" bubbles on the CRM tab bar.
- class `BulkReassign(BaseModel)`
    - field `entity`: str
    - field `ids`: list[str]
    - field `assigned_rm_id`: str | None
- `bulk_reassign(body, me)` [route POST /bulk-reassign]
- class `BulkDelete(BaseModel)`
    - field `ids`: list[str]
    - field `code`: str
    - field `entity`: str
- `bulk_delete(body, me)` [route POST /bulk-delete]
- `bulk_delete_leads(body, me)` [route POST /leads/bulk-delete]
- `_gap_ids(me)`
- `contacts(me, response, page, household_id, gaps)` [route GET /contacts]
- class `ViewIn(BaseModel)`
    - field `entity`: str
    - field `name`: str
    - field `filters`: dict[str, Any]
    - field `columns`: list[str]
    - field `is_default`: bool
- class `ViewPatch(BaseModel)`
    - field `name`: str | None
    - field `filters`: dict[str, Any] | None
    - field `columns`: list[str] | None
    - field `is_default`: bool | None
- `list_views(me, entity)` [route GET /views]
- `create_view(body, me)` [route POST /views]
- `update_view(view_id, body, me)` [route PATCH /views/{view_id}]
- `delete_view(view_id, me)` [route DELETE /views/{view_id}]
- `global_search(me, q)` [route GET /search] - ⌘K: households, contacts, leads, opportunities, cases; also matches ids, mobile, email, lead notes (e.g. game tokens) and PAN last 4.
- class `DuplicateCheck(BaseModel)`
    - field `name`: str | None
    - field `email`: str | None
    - field `mobile`: str | None
    - field `pan_last4`: str | None
    - field `exclude_lead_id`: str | None
- `duplicates_check(body, me)` [route POST /duplicates/check] - Matches on mobile, email, PAN last 4 (strong) or name (weak). Out-of-scope matches are anonymised.
- `record_timeline(me, entity, id, limit)` [route GET /timeline] - Activities, cases and audit changes for one record, newest first.
- `_csv_safe(v)` - Neutralise spreadsheet formula injection (cells starting with = + - @).
- `_export_rows(entity, me, qp, page)`
- `export_csv(entity, request, me)` [route GET /export/{entity}]

### backend/app/api/crm_page.py  (51 lines)

- `_page_params(limit, offset, sort, q)`
- `send_total(response, page, total)`
- `guard(fn, *args, **kwargs)` - Run a repo call, turning ``CrmCoreError`` into a 422.
- `paginate_rows(rows, page)` - In-memory q/sort/limit/offset for lists that are not SQL-backed (sets ``page.total``).

### backend/app/api/crm_phase3.py  (1106 lines)

- `_contact_or_404(contact_id, me)`
- `_household_or_403(household_id, me)`
- `_iso_date(value, field)`
- `_kyc_row(customer_id)`
- `_contact_detail(c)`
- class `ContactIn(BaseModel)`
    - field `name`: str | None
    - field `email`: str | None
    - field `mobile`: str | None
    - field `household_id`: str | None
    - field `relation`: str | None
    - field `dob`: str | None
    - field `guardian_contact_id`: str | None
    - field `tax_status`: str | None
    - field `country`: str | None
    - field `nre_bank`: str | None
    - field `nro_bank`: str | None
    - field `nominee_name`: str | None
    - field `nominee_relation`: str | None
    - field `nominee_pct`: int | None
    - field `fatca_crs`: str | None
    - field `kyc_expiry`: str | None
- `_validate_contact(merged, household_id, self_id)` - Rules on the *resulting* contact, so create and patch share them.
- `_clean_contact_fields(body, fields)`
- `create_contact(body, me)` [route POST /contacts] - Add a person to a household without giving them a login.
- `gap_rows(me)` - Contacts missing a nominee, KYC, FATCA/CRS, or with an expired KYC (the book the viewer may see).
- `contact_gaps(me, response, page)` [route GET /contacts/gaps] - Contacts missing a nominee, KYC, FATCA/CRS, or with an expired KYC.
- `get_contact(contact_id, me)` [route GET /contacts/{contact_id}]
- `update_contact(contact_id, body, me)` [route PATCH /contacts/{contact_id}]
- `_holdings_payload(rows)`
- `contact_holdings(contact_id, me)` [route GET /contacts/{contact_id}/holdings]
- `household_aum(household_id, me)` [route GET /households/{household_id}/aum] - Household AUM roll-up (units × latest AMFI NAV) with per-contact positions and the Direct-plan flag.
- class `HoldingIn(BaseModel)`
    - field `contact_id`: str
    - field `folio`: str
    - field `scheme_code`: str
    - field `scheme_name`: str | None
    - field `units`: float
    - field `cost`: float | None
    - field `cost_paise`: int
    - field `as_of`: str | None
    - field `source`: str
- `create_holding(body, me)` [route POST /holdings] - Add or update a holding position directly from the CRM.
- `delete_holding(holding_id, me)` [route DELETE /holdings/{holding_id}] - Delete a holding position.
- class `HoldingsImport(BaseModel)`
    - field `csv_text`: str
    - field `as_of`: str | None
    - field `source`: str
    - field `dry_run`: bool
- constant `_HOLDING_ALIASES` = {'folio': ('folio_no', 'folio_number', 'folio_num'), 'scheme_code': ('amfi_code', 'amfi', 'code', 'scheme_amfi_code', 'schemecode'), 'scheme_name': ('scheme', 'fund', 'fund_name', 'scheme_description'), 'units': ('closing_units', 'balance_units', 'closing_balance', 'unit_balance', 'closing_unit_balance'), 'cost': ('cost_value', 'invested', 'invested_amount', 'cost_of_investment', 'amount_invested' ...
- `_digits10(v)`
- `_name_key(v)`
- class `_Matcher()` - Maps a registrar row to one contact in the importer's own book: contact id, PAN last 4, mobile, email, name.
    - `.match(row)`
- `import_holdings(body, me)` [route POST /holdings/import] - Import a CAMS/KFin CAS holdings CSV: positions are matched to contacts and upserted by (contact, folio, scheme). Rows that cannot be matched or parsed are reported, never silently dropped.
- `upload_holdings(file, password, contact_id, as_of, dry_run, source, me)` [route POST /holdings/upload] - Upload a CAS PDF, Excel (.xlsx/.xls), or CSV file to import holdings.
- class `SipIn(BaseModel)`
    - field `contact_id`: str
    - field `scheme_code`: str
    - field `scheme_name`: str | None
    - field `type`: str
    - field `amount_paise`: int
    - field `day`: int
    - field `start_date`: str
    - field `end_date`: str | None
    - field `mandate_id`: str | None
    - field `status`: str
- class `SipPatch(BaseModel)`
    - field `scheme_code`: str | None
    - field `scheme_name`: str | None
    - field `type`: str | None
    - field `amount_paise`: int | None
    - field `day`: int | None
    - field `start_date`: str | None
    - field `end_date`: str | None
    - field `mandate_id`: str | None
    - field `status`: str | None
- `_check_mandate(mandate_id, customer_id)`
- `_validate_sip(m, customer_id)`
- `create_sip(body, me)` [route POST /sips]
- `list_sips(me, response, page, contact_id, household_id, status)` [route GET /sips]
- `sip_book(me)` [route GET /sips/book] - Active SIP book: count and monthly ₹ (paise).
- `sip_alerts(me, days)` [route GET /sips/alerts]
- `generate_sip_alerts(me, days)` [route POST /sips/generate-alerts] - Turn SIP-ending, bounce and mandate-expiry alerts into follow-up tasks for the household's RM. Idempotent.
- `get_sip(sip_id, me)` [route GET /sips/{sip_id}]
- `update_sip(sip_id, body, me)` [route PATCH /sips/{sip_id}]
- `record_bounce(sip_id, me)` [route POST /sips/{sip_id}/bounce] - Record a failed instalment: the SIP is marked bounced and a follow-up task is raised on the next alert run.
- class `ValidUntil(BaseModel)`
    - field `valid_until`: str | None
- `set_mandate_valid_until(mandate_id, body, me)` [route PUT /mandates/{mandate_id}/valid-until] - Mandate expiry date (drives the 'mandate expiring' SIP alert).
- class `CommissionImport(BaseModel)`
    - field `csv_text`: str
    - field `source`: str | None
    - field `dry_run`: bool
- constant `_COMMISSION_ALIASES` = {'folio': ('folio_no', 'folio_number'), 'scheme_code': ('amfi_code', 'amfi', 'code', 'scheme_amfi_code'), 'month': ('period', 'brokerage_month', 'for_month'), 'amount': ('brokerage', 'trail', 'commission', 'trail_amount', 'brokerage_amount', 'amount_inr')}
- `import_commissions(body, me)` [route POST /commissions/import] - Upload a monthly brokerage CSV (folio, scheme_code, month, amount in ₹). Re-uploading a month replaces those lines. Lines whose folio and scheme are not in the holdings are kept but reported as unmatched.
- `commission_summary(me, month_from, month_to)` [route GET /commissions/summary] - Trail by household, RM and month (your book only, unless you are admin or compliance).
- class `AssessIn(BaseModel)`
    - field `customer_id`: str
    - field `answers`: dict[str, int]
    - field `notes`: str | None
- `suitability_questionnaire(me)` [route GET /suitability/questionnaire]
- `assess_suitability(body, me)` [route POST /suitability/assess] - Score the risk questionnaire, derive the risk band and the highest riskometer it allows, and set the review date.
- `suitability_status(me, customer_id)` [route GET /suitability/status]
- class `RiskCheckIn(BaseModel)`
    - field `customer_id`: str | None
    - field `riskometer`: int | None
    - field `scheme_code`: str | None
- `suitability_check(body, me)` [route POST /suitability/check] - What would happen if this product were proposed to this client (ok / warn / block).
- class `Segment(BaseModel)`
    - field `aum_min`: float | None
    - field `aum_max`: float | None
    - field `tier`: list[str] | None
    - field `tax_status`: list[str] | None
    - field `relation`: list[str] | None
    - field `sip_status`: str | None
    - field `has_direct_plan`: bool | None
- `_segment_dict(seg)`
- class `CampaignIn(BaseModel)`
    - field `name`: str
    - field `description`: str | None
    - field `segment`: Segment
- class `CampaignPatch(BaseModel)`
    - field `name`: str | None
    - field `description`: str | None
    - field `status`: str | None
    - field `segment`: Segment | None
- `_campaign_or_404(campaign_id, me)`
- `list_campaigns(me, response, page)` [route GET /campaigns]
- `create_campaign(body, me)` [route POST /campaigns]
- `preview_campaign(segment, me)` [route POST /campaigns/preview] - Who a segment would target, without saving anything.
- `get_campaign(campaign_id, me)` [route GET /campaigns/{campaign_id}]
- `update_campaign(campaign_id, body, me)` [route PATCH /campaigns/{campaign_id}]
- `populate_campaign(campaign_id, me)` [route POST /campaigns/{campaign_id}/populate] - Add everyone in your book who matches the campaign's segment (existing members are kept).
- class `MemberPatch(BaseModel)`
    - field `status`: str
    - field `notes`: str | None
- `update_campaign_member(campaign_id, contact_id, body, me)` [route PATCH /campaigns/{campaign_id}/members/{contact_id}]
- class `TeamIn(BaseModel)`
    - field `lead_id`: str | None
- `teams(me)` [route GET /teams] - Reporting lines. Admins and compliance see all; an RM sees their own team.
- `set_team(rm_id, body, me)` [route PUT /teams/{rm_id}]

### backend/app/api/crm_products.py  (777 lines)

- constant `_EMAIL_RE` = re.compile('^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}$')
- constant `_DATE_RE` = re.compile('^\\d{4}-\\d{2}-\\d{2}$')
- constant `_PAN4_RE` = re.compile('^[A-Za-z0-9]{4}$')
- constant `_PAN_RE` = re.compile('^[A-Z]{5}\\d{4}[A-Z]$')
- `_use_postgres()`
- `_store()`
- `_ensure_schema()`
- `_check_date(v, field)`
- class `PolicyIn(BaseModel)`
    - field `household_id`: str | None
    - field `customer_id`: str | None
    - field `policy_type`: PolicyType
    - field `insurer`: str | None
    - field `policy_no`: str | None
    - field `premium_amount`: int | None
    - field `premium_due_date`: str | None
    - field `renewal_date`: str | None
    - field `status`: Literal['active', 'lapsed', 'renewed', 'claimed']
    - field `notes`: str | None
    - `._dates(v, info)`
- class `PolicyPatch(BaseModel)`
    - field `household_id`: str | None
    - field `customer_id`: str | None
    - field `policy_type`: PolicyType | None
    - field `insurer`: str | None
    - field `policy_no`: str | None
    - field `premium_amount`: int | None
    - field `premium_due_date`: str | None
    - field `renewal_date`: str | None
    - field `status`: Literal['active', 'lapsed', 'renewed', 'claimed'] | None
    - field `notes`: str | None
    - `._dates(v, info)`
- class `FdIn(BaseModel)`
    - field `household_id`: str | None
    - field `customer_id`: str | None
    - field `company`: str | None
    - field `amount`: int | None
    - field `interest_rate`: float | None
    - field `start_date`: str | None
    - field `maturity_date`: str | None
    - field `status`: Literal['active', 'matured', 'reinvested', 'premature']
    - field `notes`: str | None
    - `._dates(v, info)`
    - `._rate(v)`
- class `FdPatch(BaseModel)`
    - field `household_id`: str | None
    - field `customer_id`: str | None
    - field `company`: str | None
    - field `amount`: int | None
    - field `interest_rate`: float | None
    - field `start_date`: str | None
    - field `maturity_date`: str | None
    - field `status`: Literal['active', 'matured', 'reinvested', 'premature'] | None
    - field `notes`: str | None
    - `._dates(v, info)`
- class `PmsIn(BaseModel)`
    - field `household_id`: str | None
    - field `customer_id`: str | None
    - field `provider`: str | None
    - field `agreement_date`: str | None
    - field `amount`: int | None
    - field `fee_fixed_pct`: float | None
    - field `fee_performance_pct`: float | None
    - field `hurdle_pct`: float | None
    - field `high_water_mark`: int
    - field `exit_load_pct`: float | None
    - field `disclosure_doc_version`: str | None
    - field `disclosure_given_at`: str | None
    - field `fee_acknowledged_at`: str | None
    - field `reporting_cycle`: Literal['monthly', 'quarterly']
    - field `last_report_at`: str | None
    - field `accredited_investor`: bool
    - field `status`: Literal['prospect', 'active', 'exited']
    - `._dates(v, info)`
- class `PmsPatch(BaseModel)`
    - field `household_id`: str | None
    - field `customer_id`: str | None
    - field `provider`: str | None
    - field `agreement_date`: str | None
    - field `amount`: int | None
    - field `fee_fixed_pct`: float | None
    - field `fee_performance_pct`: float | None
    - field `hurdle_pct`: float | None
    - field `high_water_mark`: int | None
    - field `exit_load_pct`: float | None
    - field `disclosure_doc_version`: str | None
    - field `disclosure_given_at`: str | None
    - field `fee_acknowledged_at`: str | None
    - field `reporting_cycle`: Literal['monthly', 'quarterly'] | None
    - field `last_report_at`: str | None
    - field `accredited_investor`: bool | None
    - field `status`: Literal['prospect', 'active', 'exited'] | None
    - `._dates(v, info)`
- class `KycIn(BaseModel)`
    - field `customer_id`: str
    - field `pan`: str | None
    - field `pan_last4`: str | None
    - field `kra_status`: Literal['validated', 'registered', 'on_hold', 'unknown']
    - field `ckyc_id`: str | None
    - `._full_pan(v)`
    - `._pan(v)`
- class `MandateIn(BaseModel)`
    - field `customer_id`: str
    - field `umrn`: str | None
    - field `bank_name`: str | None
    - field `amount_cap`: int | None
    - field `status`: Literal['registered', 'processing', 'approved', 'rejected']
- class `MandatePatch(BaseModel)`
    - field `umrn`: str | None
    - field `bank_name`: str | None
    - field `amount_cap`: int | None
    - field `status`: Literal['registered', 'processing', 'approved', 'rejected'] | None
- class `ConsentIn(BaseModel)`
    - field `customer_id`: str
    - field `purpose`: Literal['onboarding', 'regulatory_reporting', 'communications', 'marketing', 'data_sharing']
    - field `granted`: bool
    - field `notice_version`: str | None
- class `SuitabilityIn(BaseModel)`
    - field `customer_id`: str
    - field `financial_status`: str | None
    - field `investment_experience`: str | None
    - field `objectives`: str | None
    - field `risk_band`: str | None
    - field `assessment`: str | None
- class `DisclosureIn(BaseModel)`
    - field `customer_id`: str
    - field `opportunity_id`: str | None
    - field `schemes_compared`: list[str] | None
    - field `commissions_disclosed`: str | None
    - field `regular_plan_noted`: bool
- class `ImportRow(BaseModel)`
    - field `name`: str
    - field `email`: str
    - field `mobile`: str | None
    - field `household_name`: str | None
    - field `rm_email`: str | None
- class `ImportIn(BaseModel)`
    - field `rows`: list[ImportRow]
- `_scope_ids(me)` - (household ids, customer ids) the RM may act on. Admins bypass.
- `_row_visible(me, row, hh_ids, cust_ids)`
- `_check_customer_link(me, customer_id, cust_ids)`
- `_check_household_link(me, household_id, hh_ids)`
- `_resolve_links(me, customer_id, household_id)` - 404 on unknown ids, 403 on out-of-scope ids.
- `_consent_out(row)`
- `_audit_create(entity, table, rec, me, id_col)`
- `_audit_update(entity, table, old, new, me, id_col)`
- `_unique(fn, what)` - Run a store write; a unique-index violation (UMRN / policy number) becomes a 422.
- `_paged(rows, page, response)`
- `_blank_to_none(v)`
- `list_policies(me, response, page, household_id, customer_id)` [route GET /policies]
- `create_policy(body, me)` [route POST /policies]
- `update_policy(policy_id, body, me)` [route PATCH /policies/{policy_id}]
- `list_fds(me, response, page, household_id, customer_id)` [route GET /fds]
- `create_fd(body, me)` [route POST /fds]
- `update_fd(fd_id, body, me)` [route PATCH /fds/{fd_id}]
- `list_pms(me, response, page, household_id, customer_id)` [route GET /pms]
- `create_pms(body, me)` [route POST /pms]
- `update_pms(pms_id, body, me)` [route PATCH /pms/{pms_id}]
- `get_kyc(me, customer_id)` [route GET /kyc]
- `upsert_kyc(body, me)` [route POST /kyc]
- `list_mandates(me, response, page, customer_id)` [route GET /mandates]
- `create_mandate(body, me)` [route POST /mandates]
- `update_mandate(mandate_id, body, me)` [route PATCH /mandates/{mandate_id}]
- `list_consents(me, customer_id)` [route GET /consents]
- `upsert_consent(body, me)` [route POST /consents]
- `list_suitability(me, customer_id)` [route GET /suitability]
- `create_suitability(body, me)` [route POST /suitability]
- `list_disclosures(me, response, page, customer_id, opportunity_id)` [route GET /disclosures]
- `create_disclosure(body, me)` [route POST /disclosures]
- `_normalize_mobile(raw)`
- `_placeholder_mobile()`
- `_audit_created_core(entity, rec, me)`
- `import_clients(body, me)` [route POST /import/clients] - Bulk client import. Never fails the batch: bad or duplicate rows are reported in ``skipped`` with a reason. Resolves ``rm_email`` to an RM; creates a household (and a primary member link) when ``household_name`` is given.

### backend/app/api/crm_reports.py  (117 lines)

- constant `TIER_ORDER` = ('platinum', 'gold', 'silver', 'standard')
- constant `DEADLINE_DAYS` = 30
- `_link(tab, **params)`
- `reports_dashboard(me)` [route GET /dashboard]

### backend/app/api/customer_portal.py  (127 lines)

- `staff_only(staff)` - Staff chat holds private customer conversations, so the read-only guest is excluded.
- class `MessageIn(BaseModel)`
    - field `body`: str
    - `._body(v)`
- `my_crm(me)` [route GET /api/me/crm]
- `my_messages(me)` [route GET /api/me/messages]
- `_post(customer_id, sender_id, from_staff, body)`
- `send_my_message(body, me)` [route POST /api/me/messages]
- `staff_chats(_)` [route GET /api/staff/chats]
- `staff_thread(customer_id, _)` [route GET /api/staff/chats/{customer_id}]
- `staff_reply(customer_id, body, staff)` [route POST /api/staff/chats/{customer_id}]

### backend/app/api/download.py  (99 lines)

- constant `_TUNNEL_KEYS` = {'id', 'exp', 'sig', 'sec', 'iv'}
- `_base()`
- class `DownloadIn(BaseModel)`
    - field `url`: str
    - field `mode`: Literal['auto', 'audio', 'mute']
    - field `quality`: Literal['max', '2160', '1440', '1080', '720', '480', '360']
    - `._url(v)`
- `start_download(body, _)` [route POST ]
- `fetch_file(id, exp, sig, sec, iv, _)` [route GET /file]

### backend/app/api/equities.py  (215 lines)

Purpose: Staff Equities API: NSE stock search + live quotes from Yahoo Finance (free, unofficial).

- constant `_REPO` = BackofficeRepository()
- constant `UA` = 'Mozilla/5.0 (compatible; FundHorizon/1.0)'
- constant `SYMBOL` = re.compile('^[A-Z][A-Z0-9&-]{0,20}$')
- constant `TTL` = 15.0
- `_get(url)`
- `_cached(key, fn)`
- `_search(q)`
- `_quote(sym, suffix)`
- `equities_search(staff, q)` [route GET /search]
- constant `INDICES` = (('^NSEI', 'NIFTY 50'), ('^NSEBANK', 'BANK NIFTY'), ('^BSESN', 'SENSEX'))
- `equities_indices(staff)` [route GET /indices]
- `equities_quotes(staff, symbols)` [route GET /quotes]
- `_clean(symbols)`
- class `BasketCreate(BaseModel)`
    - field `name`: str
    - field `symbols`: list[str]
- class `BasketSymbols(BaseModel)`
    - field `symbols`: list[str]
- constant `_ABHIJIT_SEED` = [('TECHNOE', 22, 975.0), ('NETWEB', 6, 4124.0), ('WAAREEENER', 13, 2585.5), ('GVT&D', 9, 4399.5), ('POLYCAB', 5, 8139.0), ('BEL', 106, 404.5), ('PERSISTENT', 8, 6062.5), ('DIXON', 4, 12940.0)]
- class `HoldingBody(BaseModel)`
    - field `qty`: float | None
    - field `buy_price`: float | None
- `set_holding(basket_id, symbol, body, request, staff)` [route PUT /baskets/{basket_id}/holdings/{symbol}]
- `list_baskets(staff)` [route GET /baskets]
- `create_basket(body, request, staff)` [route POST /baskets]
- `set_basket_symbols(basket_id, body, request, staff)` [route PUT /baskets/{basket_id}]
- class `BasketRename(BaseModel)`
    - field `name`: str
- `rename_basket(basket_id, body, request, staff)` [route PATCH /baskets/{basket_id}]
- `delete_basket(basket_id, request, staff)` [route DELETE /baskets/{basket_id}]

### backend/app/api/finance.py  (411 lines)

- constant `IST` = ZoneInfo('Asia/Kolkata')
- constant `RATES_FILE` = Path(__file__).resolve().parents[1] / 'config' / 'finance_rates.json'
- constant `MAX_ENTRIES` = 100
- class `EntryIn(BaseModel)`
    - field `kind`: Kind
    - field `label`: str
    - field `amount`: int
    - field `category`: str
    - field `monthly_payment`: int
    - field `apr`: float
    - field `due_day`: int | None
    - field `liquid`: bool
    - field `years`: int | None
    - field `saved`: int
- class `AskIn(BaseModel)`
    - field `question`: str
- class `ImportIn(BaseModel)`
    - field `csv`: str | None
    - field `pdf_b64`: str | None
    - field `password`: str
- class `PrefsIn(BaseModel)`
    - field `reminders`: bool | None
    - field `share_household`: bool | None
- class `AffordIn(BaseModel)`
    - field `loan_amount`: int
    - field `apr`: float
    - field `years`: float
    - field `emi`: int
- class `TaxIn(BaseModel)`
    - field `age`: int
    - field `gross_annual`: int | None
    - field `ded_80c`: int
- `_rows(customer_id)`
- `missing_info(rows)` - Questions to ask the customer about what is still unknown, most important first.
- `summarize(rows, today, portfolio)` - All figures the UI, the AI and MCP use. Rupees and percentages; nothing here is an estimate beyond simple interest.
- `_fallback(sm)`
- constant `SYSTEM` = "You are the money-coach in Fund Horizon's customer account. Answer the customer's question using ONLY the JSON facts given. Quote only numbers present in the facts; if a figure is not there, say it is not available. If facts needed for the answer are in `missing`, ask for them first. Be short, plain and in Indian rupees. Do not name specific securities or promise returns; this is education only."
- `answer(question, sm)`
- `_portfolio(customer_id)` - What the customer already holds with us (cost, not market value) and their running SIPs.
- `_full(customer_id)`
- `_snapshot(customer_id, sm)` - Keep this month's headline numbers (once a month is enough) and return last month's for comparison.
- `_changes(sm, prev)`
- `my_finance(me)` [route GET /api/me/finance]
- `_insert(repo, customer_id, e)`
- `add_entry(body, me)` [route POST /api/me/finance]
- `delete_entry(entry_id, me)` [route DELETE /api/me/finance/{entry_id}]
- `import_statement(body, me)` [route POST /api/me/finance/import] - Bank statement CSV or PDF -> one monthly-average expense per category and one income line. Replaces the previous import.
- `ask(body, me)` [route POST /api/me/finance/ask]
- `check_afford(body, me)` [route POST /api/me/finance/afford]
- `tax_view(body, me)` [route POST /api/me/finance/tax]
- `bills_calendar(me)` [route POST /api/me/finance/bills.ics]
- `report(me)` [route POST /api/me/finance/report.pdf]
- `share_with_advisor(me)` [route POST /api/me/finance/share] - Send a short summary to the Fund Horizon team through the existing chat.
- `rates(_)` [route GET /api/me/finance/rates]
- `_prefs(customer_id)`
- `get_prefs(me)` [route GET /api/me/finance/prefs]
- `set_prefs(body, me)` [route POST /api/me/finance/prefs]
- `household(me)` [route GET /api/me/finance/household] - Combined totals for the household, counting only members who switched sharing on (and only if you did too). Nobody's individual entries are ever shown.
- `send_reminders(today)` - Email opted-in customers about bills due in the next 3 days and limits at 80% or more. Each item is sent once a month.
- `staff_finance(customer_id, _)` [route GET /api/staff/finance/{customer_id}]

### backend/app/api/fund_performance.py  (123 lines)

- constant `CAT` = Query(..., max_length=80)
- constant `PLAN` = Query('Regular', max_length=10)
- `_go(fn, *a)`
- `_codes(raw)`
- `meta(me)` [route GET /meta]
- `trailing(me, category, period, rank, plan)` [route GET /trailing]
- `annual(me, category, plan)` [route GET /annual]
- `_ranges(start, end)`
- `compare(me, codes, amount, start, end)` [route GET /compare]
- `lumpsum(me, codes, amount, start, end)` [route GET /lumpsum]
- `trailing_mcap(me, category, plan)` [route GET /trailing-mcap]
- `lumpsum_multi(me, category, years, amount, plan)` [route GET /lumpsum-multi]
- `consistent(me, category, plan)` [route GET /consistent]
- `monthly(me, category, mode, years, plan)` [route GET /monthly]
- `best(me, amc, category, period, ftype, plan)` [route GET /best]
- `p2p(me, category, start, end, plan)` [route GET /p2p]
- `assets(me, code, amount, start_year)` [route GET /assets]
- class `PdfColumn(BaseModel)`
    - field `key`: str
    - field `label`: str
    - field `group`: str | None
    - field `kind`: str | None
- class `PdfTable(BaseModel)`
    - field `title`: str
    - field `columns`: list[PdfColumn]
    - field `rows`: list[dict]
    - field `note`: str
    - field `as_of`: str
- `pdf(t, me)` [route POST /pdf] - The table the adviser is looking at, as a PDF. The table comes from the page, so it is only laid out here, never recomputed.

### backend/app/api/fund_tools.py  (29 lines)

- `spec(me)` [route GET /spec]
- `run(tool_id, request, me)` [route GET /run/{tool_id}]

### backend/app/api/hrms.py  (1323 lines)

- `_utcnow()`
- class `EmployeeCreate(BaseModel)`
    - field `emp_code`: str
    - field `name`: str
    - field `email`: str
    - field `phone`: str
    - field `designation`: str
    - field `department`: str
    - field `joining_date`: str
    - field `status`: str
    - field `manager_name`: str
    - field `pan`: str
    - field `uan`: str
    - field `bank_name`: str
    - field `bank_account`: str
    - field `bank_ifsc`: str
    - field `ctc`: int
    - field `basic`: int | None
    - field `hra`: int | None
    - field `special_allowance`: int | None
- class `EmployeeUpdate(BaseModel)`
    - field `emp_code`: str | None
    - field `name`: str | None
    - field `email`: str | None
    - field `phone`: str | None
    - field `designation`: str | None
    - field `department`: str | None
    - field `joining_date`: str | None
    - field `status`: str | None
    - field `manager_name`: str | None
    - field `pan`: str | None
    - field `uan`: str | None
    - field `bank_name`: str | None
    - field `bank_account`: str | None
    - field `bank_ifsc`: str | None
    - field `ctc`: int | None
    - field `basic`: int | None
    - field `hra`: int | None
    - field `special_allowance`: int | None
- class `LetterGenerateRequest(BaseModel)`
    - field `employee_id`: str | None
    - field `letter_type`: str
    - field `title`: str
    - field `placeholders`: dict[str, Any]
    - field `content`: str
- class `PayrollRunRequest(BaseModel)`
    - field `month`: int
    - field `year`: int
- class `AttendancePunchRequest(BaseModel)`
    - field `employee_id`: str
    - field `date`: str
    - field `status`: str
    - field `punch_in`: str | None
    - field `punch_out`: str | None
    - field `notes`: str | None
- class `LeaveRequestCreate(BaseModel)`
    - field `employee_id`: str
    - field `leave_type`: str
    - field `start_date`: str
    - field `end_date`: str
    - field `days`: int
    - field `reason`: str
- class `LeaveStatusUpdate(BaseModel)`
    - field `status`: str
- class `IdCardIssueRequest(BaseModel)`
    - field `employee_id`: str
    - field `blood_group`: str
    - field `emergency_contact`: str
    - field `validity_years`: int
- class `IdCardDispatchRequest(BaseModel)`
    - field `tracking_number`: str
    - field `notes`: str
- class `IdCardBulkDispatchRequest(BaseModel)`
    - field `card_ids`: list[str]
    - field `notes`: str
- `get_hrms_stats(user)` [route GET /stats] - Return top-level KPIs for HRMS dashboard.
- `list_employees(user, department, status, q)` [route GET /employees]
- `get_employee(emp_id, user)` [route GET /employees/{emp_id}]
- `create_employee(req, user)` [route POST /employees]
- `update_employee(emp_id, req, user)` [route PATCH /employees/{emp_id}]
- `delete_employee(emp_id, user)` [route DELETE /employees/{emp_id}]
- constant `TEMPLATES` = {'internship_offer': {'title': 'Internship Offer - Financial Analyst', 'description': "Exact Fund Horizon official internship offer letter with tenure, AI analytics responsibilities, confidentiality, and Mr. Manohar's signature & stamp.", 'default_placeholders': {'employee_name': 'Debabrata Mukherjee', 'subject': 'Internship Offer - Financial Analyst', 'designation': 'Financial Analyst', 'departme ...
- `get_letter_templates(user)` [route GET /letters/templates] - Return available letter templates with default placeholders and texts.
- `list_letters(user, letter_type, employee_id)` [route GET /letters]
- `generate_letter(req, user)` [route POST /letters/generate]
- `download_letter_pdf(letter_id, user)` [route GET /letters/{letter_id}/pdf] - Generate and return official letter PDF with company letterhead and signature stamp.
- `list_payroll_runs(user)` [route GET /payroll/runs]
- `create_payroll_run(req, user)` [route POST /payroll/run] - Execute monthly payroll run for all active and probation staff.
- `list_payslips(user, run_id, month, year, employee_id)` [route GET /payslips]
- `list_run_slips(run_id, user)` [route GET /payroll/runs/{run_id}/slips] - Retrieve all payslips for a given payroll run.
- `download_payslip_pdf(slip_id, user)` [route GET /payslips/{slip_id}/pdf] - Generate and return official monthly salary slip PDF.
- `dispatch_payslip(slip_id, user)` [route POST /payslips/{slip_id}/dispatch] - Mark a salary slip as dispatched to employee via company portal/email.
- `dispatch_all_payslips(run_id, user)` [route POST /payroll/runs/{run_id}/dispatch-all] - Bulk dispatch all salary slips in a payroll run.
- `list_attendance(user, date, month, employee_id)` [route GET /attendance]
- `punch_attendance(req, user)` [route POST /attendance/punch] - Record or update employee daily attendance punch.
- `mark_bulk_attendance(payload, user)` [route POST /attendance/bulk] - Mark all active employees present/absent for a given date.
- `list_leaves(user, status, employee_id)` [route GET /leaves]
- `apply_leave(req, user)` [route POST /leaves]
- `update_leave_status(leave_id, req, user)` [route PATCH /leaves/{leave_id}/status]
- `list_id_cards(user, status, employee_id)` [route GET /id-cards] - Retrieve list of issued employee ID cards.
- `issue_id_card(req, user)` [route POST /id-cards/issue] - Issue official Employee ID card with scannable verification QR code.
- `bulk_issue_id_cards(user)` [route POST /id-cards/bulk-issue] - Bulk issue ID cards for all active/probation employees without an active card.
- `dispatch_id_card(card_id, req, user)` [route POST /id-cards/{card_id}/dispatch] - Mark physical ID card as dispatched with courier tracking / handover notes.
- `bulk_dispatch_id_cards(req, user)` [route POST /id-cards/bulk-dispatch] - Bulk dispatch multiple ID cards.
- `download_id_card_pdf(card_id, layout, user)` [route GET /id-cards/{card_id}/pdf] - Download official printable ID badge PDF (CR80 or A4 printable sheet).
- `public_verify_employee_credential(code)` [route GET /public/verify/{code}] - Public employee credential verification endpoint for QR scanners. No authentication required.

### backend/app/api/investment_proposal.py  (95 lines)

- class `Suggest(BaseModel)`
    - field `mode`: str
    - field `amount`: float
    - field `sip`: float
    - field `years`: float
    - field `risk`: str
    - field `plan`: str
- class `Row(BaseModel)`
    - field `code`: str
    - field `amount`: float
    - field `sip`: float
    - field `exp_ret`: float
- class `Build(BaseModel)`
    - field `years`: float
    - field `rows`: list[Row]
    - field `amount`: float | None
    - field `client`: str
    - field `risk`: str
    - field `purpose`: str
    - field `cover`: bool
    - field `mode`: str
    - field `sip`: float | None
    - field `withdraw`: float
    - field `source`: str | None
- `_inputs()`
- `_run(fn)`
- `options(me)` [route GET /options]
- `suggest(b, me)` [route POST /suggest]
- `scheme(code, me)` [route GET /scheme/{code}]
- `_build(b)`
- `result(b, me)` [route POST /result]
- `pdf(b, me)` [route POST /pdf]

### backend/app/api/learn.py  (806 lines)

- constant `DATA` = Path(__file__).resolve().parent.parent / 'data' / 'academy'
- constant `XP` = {'lesson': 10, 'check': 5, 'card': 2, 'quiz_pass': 50, 'perfect': 100, 'daily': 20}
- constant `LEVEL_NAMES` = [(1, 'Trainee'), (3, 'Associate'), (6, 'Specialist'), (10, 'Expert'), (15, 'Mentor')]
- constant `STAGE_OF_SECTION` = {'L': 'L', 'E': 'E', 'A': 'A', 'R': 'R', 'N': 'N', 'Niche': 'Niche'}
- constant `MODULE_ORDER` = ['mf', 'pms', 'psych', 'compare', 'terms', 'bonds', 'idcw', 'goals', 'timing', 'sip', 'alloc', 'stepup', 'rebal', 'overlap', 'withdraw', 'nismra', 'nismva', 'nismia', 'nismder']
- `_content()`
- `_quiz_spec(quiz_id)` - -> {module, ids, pass_pct, title}; raises 404 for an unknown quiz id.
- `_db()`
- `_now()`
- `_iso(d)`
- `_ist_day(ts)`
- `_award(s, staff, kind, ref, xp)` - Insert one XP row; the unique index makes a repeat a no-op. Returns XP actually granted.
- `_xp_total(s, staff)`
- `level_xp(n)`
- `level_for(xp)` - XP needed for level n is 100 * n^1.5 (rounded up); everyone starts at level 1.
- `level_name(level)`
- `streak_for(days, today)` - (current streak, freezes left) from sorted unique IST activity dates.
- `_activity_days(s, staff)`
- `_badge(s, staff, bid, new)`
- `_passed(s, staff, quiz_id)`
- `_check_badges(s, staff, extra)`
- `_daily_goal(s, staff, today)` - +20 XP once per IST day when a lesson is completed or 10 cards are reviewed.
- `_week_start()`
- `_reviewed_today(s, staff)`
- `_due_ids(s, staff, module, daily_cards)` - Overdue cards plus never-seen cards, with new cards capped by what is left of today's 20-card budget.
- `me(staff)` [route GET /me]
- `_profile(sid, name)`
- `_counts(a)` - A finished attempt counts toward best score, passes and certificates unless it was a partial "retry wrong only".
- `_passed_attempt(a)`
- `_strip(les)`
- `content(module, staff)` [route GET /content/{module}]
- `complete_lesson(lesson_id, staff)` [route POST /lessons/{lesson_id}/complete]
- constant `VARSITY_SLUGS` = ('introduction-to-stock-markets', 'personal-finance-mutual-funds', 'personal-finance-insurance', 'nps-national-pension-system', 'fundamental-analysis', 'sector-analysis', 'integrated-financial-modelling', 'markets-and-taxation')
- `_varsity_chapter_id(value)`
- class `VarsityProgressBody(BaseModel)`
    - field `chapter_id`: str
    - field `read`: bool
- `varsity_progress(staff)` [route GET /varsity/progress]
- `varsity_progress_set(body, staff)` [route POST /varsity/progress]
- class `StartBody(BaseModel)`
    - field `mode`: str
    - field `only`: list[str] | None
- class `AnswerBody(BaseModel)`
    - field `qid`: str
    - field `choice`: int
- class `SubmitBody(BaseModel)`
    - field `attempt_id`: str
    - field `answers`: dict[str, int]
- `_load_attempt(s, sid, attempt_id, quiz_id)`
- `quiz_start(quiz_id, body, staff)` [route POST /quiz/{quiz_id}/start]
- `quiz_answer(attempt_id, body, staff)` [route POST /quiz/attempts/{attempt_id}/answer] - Practice-mode feedback. The first answer to a question is locked, so feedback cannot be mined for a better score.
- `_score(st, answers)`
- `quiz_submit(quiz_id, body, staff)` [route POST /quiz/{quiz_id}/submit]
- `add_missed_to_cards(attempt_id, staff)` [route POST /quiz/attempts/{attempt_id}/add-missed-to-cards] - Make the flashcards of every lesson with a missed question due now (state kept if already reviewed).
- class `ReviewBody(BaseModel)`
    - field `rating`: int
    - field `fsrs`: dict[str, Any]
    - field `due`: str
- `_parse_due(due)`
- `cards_due(staff, module, deck, lesson)` [route GET /cards/due]
- `card_review(card_id, body, staff)` [route POST /cards/{card_id}/review]
- `_iso_sum(s, sid, since)`
- `_board(s, period)`
- `_rank(s, sid, period)`
- `leaderboard(staff, period)` [route GET /leaderboard]
- `admin_user(sid, _)` [route GET /admin/user/{sid}] - Full Academy picture for one staff member: profile, every test (attempted or not) and every attempt.
- class `PrefsBody(BaseModel)`
    - field `leaderboard_optout`: bool
- `set_prefs(body, staff)` [route PUT /prefs]
- class `LegacyCard(BaseModel)`
    - field `card_id`: str
    - field `fsrs`: dict[str, Any]
    - field `due`: str
- class `LegacyBest(BaseModel)`
    - field `score`: int
    - field `total`: int
- class `MigrateBody(BaseModel)`
    - field `cards`: list[LegacyCard]
    - field `best`: dict[str, LegacyBest]
- `migrate_local(body, staff)` [route POST /migrate-local] - Import the old browser-only progress once per staff member. Awards no XP.

### backend/app/api/monthly_report.py  (313 lines)

- constant `_EMAIL_RE` = re.compile('^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$')
- constant `_SCHEMA` = 'CREATE TABLE IF NOT EXISTS monthly_reports (\n id TEXT PRIMARY KEY, customer_id TEXT NOT NULL, household_id TEXT, report_month TEXT, value_as_on TEXT,\n data TEXT NOT NULL, pdf BLOB NOT NULL, emailed_at TEXT, created_at TEXT NOT NULL, created_by TEXT)'
- class `Bucket(BaseModel)`
    - field `name`: str
    - field `invested`: float
    - field `current`: float
    - field `xirr`: float | None
    - field `show`: bool
- class `PmsRow(BaseModel)`
    - field `invested`: float
    - field `current`: float
    - field `xirr`: float | None
    - field `hide`: list[str]
- class `Client(BaseModel)`
    - field `name`: str
    - field `date`: str
    - field `arn`: str
    - field `phone`: str
- class `FactItem(BaseModel)`
    - field `label`: str
    - field `value`: str
    - field `show`: bool
- class `Factsheet(BaseModel)`
    - field `source`: str
    - field `items`: list[FactItem]
- class `MonthlyReport(BaseModel)`
    - field `client`: Client
    - field `month`: str
    - field `inception`: str
    - field `total_xirr`: float | None
    - field `buckets`: list[Bucket]
    - field `pms`: PmsRow
    - field `show_mf`: bool
    - field `factsheets`: list[Factsheet]
- class `CustomClient(BaseModel)`
    - field `name`: str
    - field `mobile`: str
    - field `email`: str
- class `PushIn(BaseModel)`
    - field `customer_id`: str | None
    - field `household_id`: str | None
    - field `custom_client`: CustomClient | None
    - field `report`: MonthlyReport
    - field `send_email`: bool
- `_filename(r)`
- `parse(me, files)` [route POST /parse]
- `render(report, me)` [route POST /pdf]
- `_resolve_or_create_custom_client(name, mobile, email, me)` - Resolve a custom client to a proper CRM customer + household.
- `_push_household(customer_id, household_id, report, send_email_flag, me)` - The existing household push, unchanged: store, then optionally email.
- `push(body, me)` [route POST /push] - Store the report, then (optionally) email it.
- `history(customer_id, me)` [route GET /customers/{customer_id}]
- `latest(customer_id, me)` [route GET /customers/{customer_id}/latest]
- `stored_pdf(report_id, me)` [route GET /{report_id}/pdf]

### backend/app/api/plan_picks.py  (122 lines)

- constant `_DDL` = 'CREATE TABLE IF NOT EXISTS plan_ai_picks (\n plan_id TEXT PRIMARY KEY, body TEXT NOT NULL, edited INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL)'
- class `PickIn(BaseModel)`
    - field `scheme_code`: str
    - field `weight_pct`: float
- class `PicksIn(BaseModel)`
    - field `picks`: list[PickIn]
- `_plan(plan_id)`
- `_view(body, edited)`
- `get_ai_picks(plan_id)` [route GET /api/plans/{plan_id}/ai-picks]
- `save_ai_picks(plan_id, body)` [route PUT /api/plans/{plan_id}/ai-picks]
- class `PreviewIn(BaseModel)`
    - field `band`: str
    - field `equity`: float
    - field `debt`: float
    - field `gold`: float
    - field `liquid`: float
- `preview_ai_picks(body, _)` [route POST /api/staff/ai-picks] - Picks for a risk profile that has no saved plan (Risk Profiling Studio). Nothing is stored; repeats are cached.
- `backtest_picks(body, _)` [route POST /api/staff/ai-picks/backtest]

### backend/app/api/portal.py  (51 lines)

- `_row_or_404(plan_id)`
- `portal_dashboard(plan_id)` [route GET /api/plans/{plan_id}/dashboard]
- `portal_health(plan_id)` [route GET /api/plans/{plan_id}/health]
- `portal_analytics(plan_id)` [route GET /api/plans/{plan_id}/analytics]
- `patch_plan(plan_id, request, body)` [route PATCH /api/plans/{plan_id}] - Merge a partial body over the stored inputs, recompute and persist.

### backend/app/api/portfolio_review.py  (1541 lines)

Purpose: Backoffice > Operations > Portfolio review: parse uploaded client statements, compute same-instalment market comparisons and live Fund Horizon analysis, render the 16:9 Portfolio Review PDF deck, and save/email it to the client's CRM record.

- constant `_SCHEMA` = 'CREATE TABLE IF NOT EXISTS portfolio_reviews (\n id TEXT PRIMARY KEY, customer_id TEXT NOT NULL, report_date TEXT, data TEXT NOT NULL, pdf BLOB NOT NULL,\n emailed_at TEXT, created_at TEXT NOT NULL, created_by TEXT)'
- constant `_LIVE_COLS` = ('name', 'cat', 'cat_label', 'nav_date', 'cagr_3y', 'cap_up_3y', 'cap_down_3y', 'cap_ratio_3y', 'max_dd_3y', 'max_dd_all', 'history_years', 'fh_score', 'fh_signal', 'is_fh_recommended')
- constant `_MON` = ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')
- `_infer_benchmark(cat, name, typ)` - Resolve (proxy_code, official_benchmark_label, four_index_key) from fund name/type first, then canonical category.
- class `Holding(BaseModel)`
    - field `code`: str
    - field `invested`: float
    - field `value`: float
    - field `name`: str
    - field `typ`: str
    - field `period`: str
    - field `inst`: str
    - field `ret`: float | None
    - field `flag`: str
- class `PerFund(BaseModel)`
    - field `pct`: float | None
    - field `inr`: float | None
- class `IndexRow(BaseModel)`
    - field `name`: str
    - field `index`: str
    - field `period`: str
    - field `ret`: float
    - field `idx`: float
    - field `lead`: float
    - field `inr`: float
- class `MatrixCell(BaseModel)`
    - field `idx`: float
    - field `lead`: float
    - field `val`: float
    - field `inr`: float
- class `MatrixRow(BaseModel)`
    - field `code`: str
    - field `name`: str
    - field `period`: str
    - field `ret`: float
    - field `invested`: float
    - field `value`: float
    - field `bench_key`: str
    - field `bench_label`: str
    - field `beaten`: int
    - field `cells`: dict[str, MatrixCell]
- class `Compare(BaseModel)` - Optional, computed from instalment-level data (CAS): without it the same-instalment index slides are left out.
    - field `portfolio_xirr`: float | None
    - field `nifty50_xirr`: float
    - field `nifty500_xirr`: float
    - field `mid150_xirr`: float
    - field `small250_xirr`: float
    - field `ahead_inr_500`: float
    - field `ahead_inr_50`: float
    - field `ahead_inr_mid150`: float
    - field `ahead_inr_small250`: float
    - field `funds_ahead_50`: int
    - field `indices_beaten`: int
    - field `primary_bench_key`: str
    - field `primary_bench_label`: str
    - field `primary_bench_ahead_inr`: float
    - field `benchmark_note`: str
    - field `total_invested`: float
    - field `total_value`: float
    - field `index_totals`: dict[str, MatrixCell]
    - field `per_fund`: dict[str, PerFund]
    - field `index_rows`: list[IndexRow]
    - field `matrix_rows`: list[MatrixRow]
- class `Client(BaseModel)`
    - field `name`: str
    - field `date`: str
- class `Review(BaseModel)`
    - field `client`: Client
    - field `holdings`: list[Holding]
    - field `compare`: Compare | None
    - field `branding`: bool
- class `PushIn(BaseModel)`
    - field `customer_id`: str
    - field `review`: Review
    - field `send_email`: bool
- class `AnalyzeHolding(BaseModel)`
    - field `code`: str
    - field `name`: str
    - field `typ`: str
    - field `invested`: float
    - field `value`: float
    - field `from_month`: str
    - field `to_month`: str
    - field `period`: str
    - field `inst`: str
    - field `ret`: float | None
    - field `flag`: str
    - field `flows`: list[tuple[str, float]]
- class `AnalyzeIn(BaseModel)`
    - field `date`: str
    - field `portfolio_xirr`: float | None
    - field `holdings`: list[AnalyzeHolding]
- `_frame()`
- `_nav(code)`
- `_ym_label(ym)`
- `_period_label(from_ym, to_ym)`
- `live_data(codes)` - Per scheme code: screener fields + each fund's own fall in the stress windows. Unknown codes are simply absent.
- `_back_extend(primary, earlier)`
- `_index_series(code)` - Month-end index-fund NAV series for `code`, back-extended for pre-inception dates so early SIPs are priced accurately.
- `_nav_on(s, d)` - Exact-date NAV lookup on `s`: interpolates linearly between adjacent NAV observations (or uses exact trading day when present), so an investment on Jan 1 uses the start-of-January NAV (= Dec 31 close) rather than Jan 31's month-end NAV.
- `_solve_implied_date(code, val_d, inv, val)` - For a holding without explicit transaction dates (e.g. a < 1 year folio-wise row where XIRR == Absolute Return), find the most recent date `d` in the scheme's own NAV history where `NAV(val_d) / NAV(d) == val / inv`.
- `_synth_monthly_flows(invested, from_ym, to_ym, inst_str, val_d)`
- `_active_flows(h, val_d)` - Dated purchase instalments summing to `h['invested']` (FIFO for redemptions; month range or XIRR-derived date fallback).
- `_flow_return(flows, terminal_val, val_d, span_days)`
- `compute_compare(holdings, val_date_str, portfolio_xirr, live)` - Compute same-instalment comparison against all 4 core Nifty indices (Nifty 50, Nifty 500 TRI, Nifty Midcap 150 TRI, Nifty Smallcap 250 TRI) and each fund's official SEBI benchmark.
- constant `_AMC_ALIASES` = (('\\bppfas\\b', 'parag parikh'), ('\\babsl\\b', 'aditya birla sun life'), ('\\baditya\\s+birla\\b(?!\\s+sun)', 'aditya birla sun life'), ('\\bwoc\\b|\\bwhite\\s*oak\\b', 'whiteoak capital'), ('\\bmosl\\b', 'motilal oswal'), ('\\bsbi\\s+magnum\\b', 'sbi'), ('\\bcanara\\s+rob\\b(?!\\s*eco)', 'canara robeco'), ('\\bnatural\\s+res\\b(?!\\s*ources)', 'natural resources'))
- constant `_AMFI_PREFIX` = re.compile('^(axis|bandhan|baroda|bajaj|canara|dsp|edelweiss|franklin|groww|hdfc|helios|hsbc|icici|invesco|iti|jm|jio|kotak|lic|mahindra|mirae|motilal|navi|nippon|parag|pgim|ppfas|quant|quantum|samco|sbi|shriram|sundaram|tata|taurus|trust|trustmf|union|uti|whiteoak|woc|zerodha|360|aditya)\\b')
- `_norm_scheme(text)`
- `_lookup_casparser_isin_by_name(raw_name, det_plan)` - Query `casparser_isin` SQLite catalog for renamed or unlisted AMFI schemes (e.g. HSBC Small Cap Fund).
- `_build_lookups(frame)`
- `_match_scheme(raw_name, isin, amfi, lookups, fallback_seq)`
- constant `_TX_SCHEME` = re.compile('^\\s*(?P<name>.+?)\\s*\\|\\s*(?P<isin>IN[A-Z0-9]{10})\\s+Avg NAV:\\s*[\\d.,]+\\s*\\|\\s*Curt NAV:\\s*(?P<nav>[\\d.,]+)(?:\\s*\\|\\s*NAV as on\\s*(?P<ndate>\\d{1,2}[-/]\\d{1,2}[-/]\\d{4}))?')
- constant `_TX_VAL` = re.compile('Amt inv:\\s*₹?\\s*(?P<inv>[\\d,.]+)\\s*\\|\\s*Curt val:\\s*₹?\\s*(?P<cur>[\\d,.]+)')
- constant `_TX_FOLIO` = re.compile('^\\s*(?P<holder>[^(\\n]+?)\\s*\\(PAN:[^)]*\\)\\s*\\|\\s*(?P<folio>[A-Za-z0-9/\\-]+)\\s*$')
- constant `_TX_ROW` = re.compile('^\\s*\\d+\\s+(?P<type>[A-Za-z][A-Za-z ./-]*?)\\s+(?P<date>\\d{1,2}-\\d{1,2}-\\d{4})\\s+₹\\s*(?P<amt>[\\d,]+(?:\\.\\d+)?)\\s+(?P<nav>[\\d,]+\\.?\\d*)\\s+(?P<units>[\\d,]+\\.?\\d*)\\s+(?P<bal>[\\d,]+\\.?\\d*)\\s+\\d+')
- `_parse_mf_txn_report(pages)` - ProAffluence 'MF Transaction Report': per-scheme holdings + dated purchase/SIP/redemption cash flows.
- constant `_SUM_HDR` = re.compile('^\\s*(?P<name>.+?\\S)\\s*\\|\\s*(?P<folio>[A-Za-z0-9/\\-]+)\\s*\\|\\s*(?P<holder>[A-Za-z][A-Za-z .]+?)\\s*$')
- `_parse_mf_summary_report(text)` - ProAffluence 'MF Summary Report' (single-line or multi-line layout): holdings with start date, invested, value, XIRR and holding days.
- `_cas_scheme_cost_and_flows(s)`
- `_parse_cas_pdf(data, password)` - Parse CAMS / KFintech / NSDL / CDSL CAS PDF via casparser (including cost and dated transactions).
- `_col_role(header)`
- `_norm_ym(v)`
- `_extract_table_rows(rows)` - Spreadsheet / CSV / Word / JSON rows -> holdings, client name and statement date.
- `_layout_holding(x)` - Layout-text row -> holding. A statement that prints invested + purchase date also gives its dated flow (XIRR).
- `_total_check(text, rows)` - Funds read must add up to the statement's own "Grand Total" rows (current value is the 6th figure); else say so.
- `_extract_single_file(name, data, password)` - Extract holdings, flows, client metadata and optional explicit compare JSON from one uploaded file.
- `build_analysis(holdings, val_date_str, portfolio_xirr, explicit_compare)` - Compute `compare` and live Fund Horizon `analysis` for the current holdings.
- `parse_review_files(files, password)` - Parse 1..MAX_FILES uploaded statements, match schemes, aggregate by scheme code and compute comparison + live analysis.
- `_pdf(rv)`
- `_filename(rv)`
- `parse(me, files, password)` [route POST /parse]
- `analyze(body, me)` [route POST /analyze]
- `render(review, me)` [route POST /pdf]
- `push(body, me)` [route POST /push] - Store the review on the client's CRM record and (optionally) email the PDF to the client.
- `history(customer_id, me)` [route GET /customers/{customer_id}]
- `stored_pdf(review_id, me)` [route GET /{review_id}/pdf]

### backend/app/api/rm.py  (44 lines)

- `rm_list_customers(customer, limit, offset)` [route GET /customers] - Customers assigned to the signed-in RM. Admins see everyone.
- `rm_customer_plans(customer_id, customer, limit, offset)` [route GET /customers/{customer_id}/plans] - Plans of one customer. RMs may only view customers assigned to them.

### backend/app/api/routes.py  (656 lines)

- `healthz(request)` [route GET /healthz]
- `questionnaire()` [route GET /api/questionnaire]
- `meta()` [route GET /api/meta]
- `_overrides_allowed()`
- `_compute(req, request)`
- `create_plan(req, request)` [route POST /api/plans]
- `get_plan(plan_id, request, step_up, regime, tax_view, apply, reinvest)` [route GET /api/plans/{plan_id}] - Stored plan. With any of step_up, regime, tax_view, apply or reinvest, recompute from the stored inputs (not persisted).
- `delete_plan(plan_id)` [route DELETE /api/plans/{plan_id}]
- `plan_report(plan_id)` [route GET /api/plans/{plan_id}/report.pdf]
- `compare_funds(request, codes)` [route GET /api/funds/compare] - Side-by-side comparison of 2 to 8 funds including return correlation matrix.
- `fund_detail(scheme_code, request)` [route GET /api/funds/{scheme_code}]
- `fund_reference(scheme_code)` [route GET /api/funds/{scheme_code}/reference] - Full AMFI/SEBI reference detail for a scheme: scheme master fields, AMC, fund managers, benchmarks, SEBI category definition, manager changes and field provenance (public, no auth).
- `fund_quartiles_route(scheme_code)` [route GET /api/funds/{scheme_code}/quartiles] - Advisorkhoj quartile ranks for a scheme (public); ``data`` is null when the fund is not ranked / not covered.
- `fund_portfolio(scheme_code)` [route GET /api/funds/{scheme_code}/portfolio] - Holdings + sector split from the committed monthly-disclosure snapshot (public); ``data`` is null when the fund has none.
- `fund_peers(scheme_code, request, limit)` [route GET /api/funds/{scheme_code}/peers] - Same-category eligible funds ranked by 3Y CAGR, with this fund's own rank (public).
- `fund_analytics(scheme_code, request)` [route GET /api/funds/{scheme_code}/analytics] - Deep analytics for a fund: CAGR, rolling returns, SIP XIRR, drawdown, and capture ratios.
- `category_ranking(cat, request)` [route GET /api/categories/{cat}/ranking] - Rank all clean schemes in a canonical category by past-performance composite score.
- `analyze_portfolio(req, request)` [route POST /api/portfolio/analyze] - Analyze a user's portfolio: returns, return-correlation overlap, and alternative weights view.
- `upload_cas(file, password, consent, target_band)` [route POST /api/cas/upload] - Parse a CAS statement PDF in memory, computing holdings, XIRR, and allocation.
- `rag_ask_get(query, category, plan, amc, top_k)` [route GET /api/rag/ask] - Retrieve schemes and synthesize a verifiable descriptive answer.
- `rag_ask_post(req)` [route POST /api/rag/ask] - POST variant of mutual fund question-answering with structured payload.
- `rag_ingest(limit)` [route POST /api/rag/ingest] - Ingest markdown documents from knowledge base into ChromaDB.
- `ai_explain_plan(req)` [route POST /api/ai/explain/plan] - Explain a financial plan using AI guardrails with deterministic fallback.
- `ai_explain_fund(req)` [route POST /api/ai/explain/fund] - Explain a mutual fund scheme's metrics using AI guardrails with deterministic fallback.
- `ai_explain_cas(req)` [route POST /api/ai/explain/cas] - Explain CAS portfolio analysis using AI guardrails with deterministic fallback.
- `get_insurance_document(slug, action)` [route GET /api/insurance/document/{slug}] - Access or download official insurance plan specifications and brochure document.
- `tax_rules()` [route GET /api/tax/rules] - The tax rules the planner uses, with their sources and review status.
- `tax_catalog(q, kind)` [route GET /api/tax/catalog] - Instruments catalog: what each is, who it suits, lock-in and tax treatment.
- `tax_catalog_item(instrument_id)` [route GET /api/tax/catalog/{instrument_id}]
- `tax_calc(req)` [route POST /api/tax/calc] - Stateless calculator: both regimes, marginal rate, nudges and after-tax returns. Nothing is saved.
- `ai_explain_tax(req)` [route POST /api/ai/explain/tax] - Explain the tax section or one nudge, with guardrails and a deterministic fallback.

### backend/app/api/serialize.py  (39 lines)

- `clean(o)`
- `plan_payload(plan_id, result, created_at, expires_at)` - Public plan envelope: engine result plus retention metadata.

### backend/app/api/service_desk.py  (164 lines)

- constant `CATEGORIES` = ('operational', 'recommendation', 'other')
- constant `STATUSES` = ('incoming', 'in_progress', 'completed')
- constant `SEND_BY_DAY` = 5
- constant `_SCHEMA` = "CREATE TABLE IF NOT EXISTS service_queries (\n id TEXT PRIMARY KEY, client_name TEXT NOT NULL, category TEXT NOT NULL, other_text TEXT, details TEXT,\n status TEXT NOT NULL DEFAULT 'incoming', source TEXT NOT NULL DEFAULT 'typed',\n created_at TEXT NOT NULL, completed_at TEXT, created_by TEXT, owner_id TEXT)"
- class `QueryIn(BaseModel)`
    - field `client_name`: str
    - field `category`: Literal['operational', 'recommendation', 'other']
    - field `other_text`: str
    - field `details`: str
    - field `source`: Literal['voice', 'typed']
    - `._clean()`
- class `StatusIn(BaseModel)`
    - field `status`: Literal['incoming', 'in_progress', 'completed']
- `_conn()`
- `_writer(me)`
- `_working_day_on_or_before(d)`
- `report_cycle(today)` - Month-end finalize date and send-by dates for the cycle in progress.
- `create_query(body, me)` [route POST /queries]
- `list_queries(me, status, limit, offset)` [route GET /queries]
- `set_status(query_id, body, me)` [route PATCH /queries/{query_id}]
- `report_tracker(me)` [route GET /report-tracker] - Reports generated and emailed in the current send cycle, and the ones still unsent.
- `get_names(ids)`

### backend/app/api/trade.py  (355 lines)

Purpose: Staff Trade desk API: NSE cash day-trading pipeline (paper by default).

- `_staff_id(staff)`
- `_err(exc)`
- class `ConfigPatch(BaseModel)`
    - field `budget`: float | None
    - field `cash_buffer_pct`: float | None
    - field `max_position_pct`: float | None
    - field `max_order_inr`: float | None
    - field `min_order_inr`: float | None
    - field `max_loss_per_trade_inr`: float | None
    - field `max_daily_loss_inr`: float | None
    - field `max_trades_per_day`: int | None
    - field `max_orders_per_day`: int | None
    - field `min_reward_risk`: float | None
    - field `no_entries_before`: str | None
    - field `no_entries_after`: str | None
    - field `flat_by`: str | None
    - field `paper`: bool | None
    - field `blocked`: list[str] | None
    - field `asm_gsm`: list[str] | None
    - field `at_circuit`: list[str] | None
    - field `intraday_only`: bool | None
    - field `friction_pct`: float | None
- class `BarsBody(BaseModel)`
    - field `symbol`: str
    - field `chart`: dict[str, Any]
    - field `bars_60d`: list[dict[str, Any]] | None
- class `ScanBody(BaseModel)`
    - field `symbols`: list[str] | None
    - field `universe`: str
    - field `now`: str | None
    - field `at`: str | None
    - field `or_minutes`: int
    - field `live`: bool
    - field `min_price`: float
    - field `min_volume`: int
- class `EntryBody(BaseModel)`
    - field `symbol`: str
    - field `setup`: str
    - field `or_minutes`: int
    - field `level`: float | None
    - field `now`: str | None
    - field `min_volume_x`: float | None
- class `PlanBody(BaseModel)`
    - field `symbol`: str | None
    - field `entry_price`: float | None
    - field `date`: str | None
    - field `setup`: str | None
    - field `stop`: str
    - field `target`: str
    - field `or_high`: float | None
    - field `or_low`: float | None
    - field `entry_time`: str | None
    - field `entry_bar`: int | None
    - field `flat_by`: str | None
    - field `opening_range`: dict[str, Any] | None
- class `TimeMachineBody(BaseModel)`
    - field `replays`: int
    - field `seed`: int
    - field `until`: str | None
- class `SizeBody(BaseModel)`
    - field `limit`: float | None
    - field `price`: float | None
- class `ApproveBody(BaseModel)`
    - field `index`: int
    - field `reply`: str
- class `FillBody(BaseModel)`
    - field `index`: int
    - field `price`: float | None
- class `FlattenBody(BaseModel)`
    - field `symbol`: str
    - field `price`: float
- class `AlertsBody(BaseModel)`
    - field `rules`: list[dict[str, Any]]
- class `NewsBody(BaseModel)`
    - field `items`: list[dict[str, Any]]
    - field `moves`: dict[str, dict[str, Any]] | None
- `trade_desk(staff)` [route GET ] - Full Trade desk snapshot for the signed-in staff member.
- `trade_config(body, request, staff)` [route PATCH /config]
- `trade_universe(staff, kind)` [route GET /universe]
- `trade_inject_bars(body, request, staff)` [route POST /bars] - Inject offline / fixture chart bars (and optional 60d pool for Time Machine).
- `trade_scan_daily(body, request, staff)` [route POST /scan/daily]
- `trade_scan_orb(body, request, staff)` [route POST /scan/orb]
- `trade_entry(body, request, staff)` [route POST /entry]
- `trade_plan(body, request, staff)` [route POST /plan]
- `trade_timemachine(body, request, staff)` [route POST /timemachine]
- `trade_size(body, request, staff)` [route POST /size]
- `trade_risk(request, staff, now)` [route POST /risk]
- `trade_tickets(staff)` [route GET /tickets]
- `trade_approve(body, request, staff)` [route POST /approve]
- `trade_fill(body, request, staff)` [route POST /fill]
- `trade_flatten(body, request, staff)` [route POST /flatten]
- `trade_set_alerts(body, request, staff)` [route PUT /alerts]
- `trade_check_alerts(request, staff, now)` [route POST /alerts/check]
- `trade_news(body, request, staff)` [route POST /news]
- `trade_reset(request, staff)` [route POST /reset]

### backend/app/api/valuation.py  (361 lines)

Purpose: Backoffice > Monthly Valuation API. Thin HTTP layer: auth, client-level access control, CSRF, then app.backoffice.valuation.service.

- `_reviewer_role(raw)` - The account's REAL role. ``crm_user`` maps every staff role outside admin/rm/compliance to ``admin`` for CRM scoping; overriding a material discrepancy must not inherit that, so it is checked against the stored role.
- `_call(fn, *a, **k)`
- `_client_of_batch(batch_id, me, request)`
- class `BatchIn(BaseModel)`
    - field `client_id`: str
    - field `report_month`: str
    - field `valuation_date`: str
    - field `revises_batch_id`: str | None
- class `ProcessIn(BaseModel)`
    - field `passwords`: dict[str, str]
- class `ProviderIn(BaseModel)`
    - field `provider`: str
- class `ResolveIn(BaseModel)`
    - field `action`: str
    - field `reason`: str
- class `AttestIn(BaseModel)`
    - field `reason`: str
- class `HoldingEditIn(BaseModel)`
    - field `reason`: str
    - field `security_name`: str | None
    - field `isin`: str | None
    - field `asset_type`: str | None
    - field `quantity`: float | None
    - field `avg_cost`: float | None
    - field `invested_amount`: float | None
    - field `price`: float | None
    - field `market_value`: float | None
    - field `unrealised_gain`: float | None
    - field `realised_gain`: float | None
    - field `income`: float | None
- class `FlowIn(BaseModel)`
    - field `date`: str
    - field `kind`: str
    - field `amount`: float
    - field `description`: str | None
- class `FlowsIn(BaseModel)`
    - field `reason`: str
    - field `flows`: list[FlowIn]
- class `ReasonIn(BaseModel)`
    - field `reason`: str
- class `ApproveIn(BaseModel)`
    - field `generate_report`: bool
- `providers(me)` [route GET /providers]
- `list_batches(me, client_id, month)` [route GET /batches]
- `create_batch(body, request, me)` [route POST /batches]
- `get_batch(batch_id, me)` [route GET /batches/{batch_id}]
- `upload(batch_id, request, me, files, provider, password)` [route POST /batches/{batch_id}/files]
- `set_provider(file_id, body, request, me)` [route PATCH /files/{file_id}/provider]
- `remove_file(file_id, request, me)` [route DELETE /files/{file_id}]
- `process(batch_id, body, request, me)` [route POST /batches/{batch_id}/process]
- `preview(batch_id, me)` [route GET /batches/{batch_id}/preview]
- `reconciliation(batch_id, me)` [route GET /batches/{batch_id}/reconciliation]
- `validate(batch_id, request, me)` [route POST /batches/{batch_id}/validate]
- `resolve(check_id, body, request, me, raw)` [route POST /checks/{check_id}/resolve]
- `attest(account_id, body, request, me, raw)` [route POST /accounts/{account_id}/attest-flows]
- `consolidated(batch_id, me)` [route GET /batches/{batch_id}/consolidated]
- `approve(batch_id, body, request, me)` [route POST /batches/{batch_id}/approve]
- `snapshot(snapshot_id, me)` [route GET /snapshots/{snapshot_id}]
- `generate(snapshot_id, request, me)` [route POST /snapshots/{snapshot_id}/report]
- `download(version_id, me)` [route GET /reports/{version_id}/download]
- `history(client_id, me)` [route GET /clients/{client_id}/history]
- `_fields(body)`
- `edit_holding(holding_id, body, request, me)` [route PATCH /holdings/{holding_id}]
- `remove_holding(holding_id, body, request, me)` [route DELETE /holdings/{holding_id}]
- `add_holding(account_id, body, request, me)` [route POST /accounts/{account_id}/holdings]
- `add_flows(account_id, body, request, me)` [route POST /accounts/{account_id}/flows]
- `discard_batch(batch_id, body, request, me)` [route DELETE /batches/{batch_id}]
- `batch_holdings(batch_id, me)` [route GET /batches/{batch_id}/holdings]
- class `EmailIn(BaseModel)`
    - field `confirm`: bool
    - field `include_sources`: bool
- `email_report(version_id, body, request, me)` [route POST /reports/{version_id}/email] - Email one report version to the client. The address always comes from the CRM record (never from an upload); an opted-out or address-less client is refused. Sent and failed attempts are written to the valuation audit log and the CRM activity feed.
- `download_pack(version_id, me)` [route GET /reports/{version_id}/pack] - Month-end client pack: the report PDF plus every original statement it was built from, as one ZIP.
- `client_files(client_id, me)` [route GET /clients/{client_id}/files] - File repository for a client: every uploaded statement (with SHA-256) and every generated report version.
- `download_file(file_id, me)` [route GET /files/{file_id}/download]

### backend/app/backoffice/analytics/attribution.py  (130 lines)

- `calculate_brinson_fachler(portfolio_sectors, benchmark_sectors, total_portfolio_return, total_benchmark_return)` - Calculate single-period Brinson-Fachler attribution across sectors.
- `calculate_portfolio_contribution(holdings)` - Calculate security / asset-level weighted contribution: Contribution_i = Weight_i * Return_i.

### backend/app/backoffice/analytics/briefing_builder.py  (1430 lines)

- constant `IST` = ZoneInfo('Asia/Kolkata')
- constant `BRIEFING_VERSION` = 1
- constant `BRIEFING_HOUR_IST` = 8
- constant `MARKED_PICK_LABEL` = 'Marked pick'
- constant `SECTION_ORDER` = [('market_pulse', 'Market pulse'), ('fund_movers', 'Fund movers'), ('screening_changes', 'Screening changes'), ('cost_manager_changes', 'Cost & manager changes'), ('regulatory_news', 'Regulatory & news'), ('pms', 'PMS'), ('client_actions', 'Client actions'), ('data_freshness', 'Data freshness')]
- constant `FII_CATEGORY` = 'FII'
- constant `DII_CATEGORY` = 'DII'
- constant `REGULATOR_FEED_IDS` = {'rbi_press', 'rbi_notif', 'sebi'}
- constant `BRIEFING_PREREQ_SOURCES` = ('SRC_AMFI', 'SRC_NSE_FNO', 'SRC_RSS', 'SRC_IN_YIELDS')
- `ist_today()` - Today's date in Asia/Kolkata as ``YYYY-MM-DD``.
- `ist_now_iso()` - Current time in Asia/Kolkata as ISO 8601 with offset.
- `to_ist_iso(raw)` - Defensive conversion of a stored timestamp to IST ISO 8601 with offset.
- `ist_date_of(raw)` - IST calendar date (``YYYY-MM-DD``) of a stored timestamp, or None.
- `fmt_pct(value, signed)` - Percentages to 2 dp, e.g. ``+1.60%`` / ``-0.25%`` / ``0.00%``.
- `fmt_bps(value)` - Basis points as integers, e.g. ``+285 bps``.
- `fmt_number(value, digits)` - Plain number to ``digits`` dp (FX 2 dp; USD/INR 4 dp).
- `_indian_group(int_part)` - 12,34,567-style grouping for the integer part of a number.
- `fmt_inr_crore(value, signed)` - ₹ Cr with Indian digit grouping, e.g. ``+1,23,456 Cr``.
- `_as_dt(raw)` - Defensive conversion of a stored timestamp to an aware IST datetime.
- `as_of_value(raw)` - Item ``as_of``: the IST datetime when a time is known, else the bare ``YYYY-MM-DD`` date — never a fabricated "00:00 IST".
- `_is_future(raw, gen_dt)` - True when the item's timestamp is after the briefing's ``generated_at``.
- `_calendar_days_between(older, newer)`
- `_trading_days_after(older, newer)` - Weekdays strictly after ``older`` up to and including ``newer``.
- `_stale_by_age(observed_at, brief_date, rule, max_days)` - Staleness flags: FX older than 1 trading day; screening/PMS older than 7 days.
- `calc_change(new, old)` - Return ``(change, change_pct, direction)``; Nones propagate, never NaN.
- `make_item(text, value, change, change_pct, direction, so_what, as_of, source, source_url, link, stale, benchmark)`
- `apply_so_what(metric_key, metrics)` - First matching rule for ``metric_key`` wins; None when nothing fires.
- `_latest_two(repo, instrument_id, not_after)` - Newest two observations with a numeric value, newest first.
- `_obs_on_or_before(repo, instrument_id, day, not_after)` - Latest non-future observation on or before IST calendar date ``day``.
- `_source_lookup(repo)`
- constant `_YIELD_SOURCE_LABEL` = 'India G-Sec Yields (FBIL / india_yields)'
- `_instrument_source(repo, instrument_id, sources)` - (source name, source url) for an instrument via the instrument registry.
- `_obs_item(repo, sources, instrument_id, label, unit, metric_key, metrics, digits, pct_change, not_after, stale_rule, brief_date)`
- `build_market_pulse(repo, generated_at, brief_date)` - Max 8 items: indices, yields+slope, FX, VIX, FII/DII. Returns (items, missing labels).
- `_asset_class_of(category)` - Coarse asset class from the AMFI category header text.
- `_median(values)`
- `build_fund_movers(repo, prev_history)` - Top 5 / bottom 5 Regular-plan funds by 1D % change, with category-median gaps.
- `build_screening_changes(repo, generated_at, brief_date)` - Funds whose quartile changed since the previous screening run.
- `build_cost_manager_changes(repo, prev_history)`
- `_norm_title(title)`
- `_norm_entity(name)`
- constant `_PR_NOISE_RE` = re.compile('\\b(techsprint|hackathon|first\\s+place|wins?\\s+at|wins?\\s+first|award|trophy|competition|quiz|essay|sports\\s+meet|pakhwada|vigilance\\s+awareness|inaugurat|conclave|seminar|celebrat)\\b', re.IGNORECASE)
- constant `_NOTICE_TYPE_RE` = re.compile('\\b(attachment(\\s+order)?|recovery(\\s+certificate|\\s+proceedings)?|demand\\s+notice|notice\\s+of\\s+demand|adjudication(\\s+order)?|show\\s*cause|appeal|interim\\s+order(\\s+cum\\s+show\\s+cause)?|confirmatory\\s+order|prohibitory\\s+order|release\\s+order|settlement\\s+order|final\\s+order|order\\s+in\\s+the\\s+matter\\s+of|in\\s+the\\s+matter\\s+of|rc\\s+no\\.?|rc\\s*\\d+|completi ...
- constant `_SCOPE_KEEP_RE` = re.compile('\\b(mutual\\s+funds?|portfolio\\s+manag(?:er|ers?|ement)|\\bpms\\b|asset\\s+management(\\s+compan(?:y|ies))?|\\bamc\\b|\\bamcs\\b|intermediar(?:y|ies)|alternative\\s+investment\\s+funds?|\\baif\\b|\\baifs\\b|investment\\s+advis(?:er|ers|or|ors|ory)|\\bria\\b|\\brias\\b|research\\s+analyst|\\bra\\b|\\bras\\b|distributor|distributors|\\bmfd\\b|\\bmfds\\b|wealth\\s+management|financial\\s ...
- constant `_REGULATORY_POLICY_RE` = re.compile('\\b(circular|master\\s+circular|consultation\\s+paper|discussion\\s+paper|board\\s+meeting|framework|guidelines?|advis[o]ry|sop\\b|regulations?|gazette\\s+notification|public\\s+comments)\\b', re.IGNORECASE)
- constant `_MARKET_EXCLUDE_RE` = re.compile('\\b(horoscope|astrology|bollywood|box\\s+office|celebrity|wedding|divorce|cricket|ipl\\b|football|match|actor|actress|movie|trailer|review|multibagger\\s+penny|penny\\s+stock|under\\s+rs\\s*\\d+|lottery)\\b', re.IGNORECASE)
- constant `_RBI_NOISE_RE` = re.compile('\\b(tender|canteen|catering|maintenance\\s+contract|recruitment|vacancy|vacancies|holiday|estate\\s+department|auction\\s+of\\s+scrap)\\b', re.IGNORECASE)
- constant `_PAN_RE` = re.compile('\\b[A-Z]{5}[0-9]{4}[A-Z]\\b', re.IGNORECASE)
- `mask_pan(text)` - Replace any PAN in text with the literal mask ``XXXXX1234X``.
- constant `_REG_TEXT_LIMIT` = 240
- `trim_sentence(text, limit)` - Trim to at most ``limit`` chars at a sentence boundary, appending "…".
- `_regulatory_keep(item)` - Drop noise and retain only items relevant to Fund Horizon's business (MFs, PMS, AMCs, wealth consulting, market benchmarks, RBI/SEBI policy).
- `build_regulatory_news(repo, generated_at)`
- `_sanity_filter_pms(strategies, as_on)` - Split strategies into (usable, rejected).
- `build_pms(repo, prev_history, generated_at, brief_date)`
- `build_client_actions(repo, mover_schemes)` - Households holding movers/screening funds + CRM follow-ups and cases due today.
- `build_data_freshness(repo)`
- `_previous_briefing(repo, brief_date)`
- `build_briefing_payload(repo, brief_date, generated_at)` - Assemble the full briefing payload for ``brief_date`` (IST). Pure read path.
- `build_daily_briefing(repo, brief_date, generated_at)` - Build today's briefing and upsert it keyed by ``brief_date`` (idempotent).
- `briefing_missing_today(repo)` - True when no briefing row exists for today's IST date.

### backend/app/backoffice/analytics/derivatives_math.py  (110 lines)

- `calculate_pcr(contracts, expiry_filter)` - Compute PCR_OI and PCR_volume for a set of option contracts.
- `compute_max_pain(contracts, expiry_filter)` - Calculate descriptive Max Pain strike for the given expiry.

### backend/app/backoffice/analytics/pms_math.py  (240 lines)

- `calculate_cagr(start_val, end_val, days)` - Calculate CAGR: (end_val / start_val) ** (365.25 / days) - 1.
- `calculate_xirr(cashflows, terminal_value, terminal_date, tol, max_iter)` - Calculate XIRR from dated cash flows.
- `calculate_modified_dietz(v_start, v_end, cashflows, period_start, period_end)` - Calculate Modified Dietz return:
- `estimate_hwm_fee(current_value_paise, high_water_mark_paise, perf_fee_pct, hurdle_pct, hurdle_amount_paise)` - Estimate PMS performance fee above High-Water Mark.

### backend/app/backoffice/analytics/yields_math.py  (73 lines)

- `calculate_spread_bps(yield_a_pct, yield_b_pct)` - Calculate yield spread in basis points: (yield_a - yield_b) * 100.
- `compute_yield_curve_summary(tenors, benchmark_10y_key, benchmark_2y_key)` - Compute slope (10Y - 2Y) and summarize curve tenors.
- `compute_cross_country_spread(country_a_10y, country_b_10y, country_a_name, country_b_name)` - Calculate cross-country sovereign yield spread in basis points.

### backend/app/backoffice/category_returns.py  (106 lines)

- constant `PERIODS` = {'ytd': ('YTD', None), '1w': ('1 Wk', 'week_chg'), '1m': ('1 Mon', 'ret_1m'), '3m': ('3 Mon', 'ret_3m'), '6m': ('6 Mon', 'ret_6m'), '1y': ('1 Yr', 'ret_1y'), '3y': ('3 Yrs', 'cagr_3y'), '5y': ('5 Yrs', 'cagr_5y'), '10y': ('10 Yrs', 'cagr_10y')}
- constant `MAX_PERIODS` = len(PERIODS)
- constant `_SECTOR` = [('Sectoral-Banking and Financial Services', 'bank|financ|bfsi'), ('Sectoral-FMCG', 'fmcg'), ('Sectoral-Pharma and Healthcare', 'pharma|health'), ('Sectoral-Technology', 'tech|\\bit\\b|digital'), ('Sectoral-Infrastructure', 'infra'), ('Thematic-Consumption', 'consum'), ('Thematic-Energy', 'energy|power'), ('Thematic-ESG', '\\besg\\b'), ('Thematic-MNC', '\\bmnc\\b'), ('Thematic-International', 'int ...
- class `CategoryReturnsError(ValueError)` - Bad input; the message is safe to show.
- `_label(r, groups)`
- `_ytd(codes)`
- `nav_as_of(frame)` - Latest NAV date in the frame as DD-MM-YYYY. nav_date is text like 04-Nov-2026, so it must be parsed: a text max picks 31-Oct-2025.
- `parse_periods(raw)`
- `build(frame, fund_type, periods, plan)`
- `flat_rows(r)`

### backend/app/backoffice/collectors.py  (381 lines)

- constant `_REPO` = BackofficeRepository()
- constant `_REFRESH_LOCK` = asyncio.Lock()
- constant `TICK_SECONDS` = 60
- constant `NSE_INDEX_SERIES` = {'VOL:IN:INDIAVIX': 'INDIA VIX', 'INDEX:IN:NIFTY50': 'NIFTY 50', 'INDEX:IN:NIFTYBANK': 'NIFTY BANK'}
- `_ingest(source_id, res)`
- `refresh_ter()`
- `refresh_apmi()`
- constant `APMI_HISTORY_MONTHS` = 48
- constant `APMI_BACKFILL_PER_RUN` = 12
- `_backfill_apmi_history()` - Fill month-ends APMI has published but we never stored, so strategy history keeps growing without manual runs.
- constant `FACTSHEET_BACKFILL_MONTHS` = 96
- constant `FACTSHEET_RECENT_MONTHS` = 4
- `factsheet_archive_dir()`
- `factsheet_links_file()`
- `refresh_factsheets()` - Look for newly released official factsheets for every curated source and record the ones that verify.
- `refresh_fh_score()` - Rebuild the scored screener frame, then record baselines and snapshots (idempotent: unchanged data stores nothing).
- `refresh_rss()`
- constant `IST` = ZoneInfo('Asia/Kolkata')
- `should_fetch_flows(force)` - Determine whether NSE FII/DII cash flows should be polled.
- `refresh_nse(force_flows)` - Pull India VIX / index levels and the latest FII-DII session from NSE (blocking; run in an executor).
- constant `RETRY_AFTER_FAILURE_SECONDS` = 300
- `refresh_source(source_id, force)` - Run one source, then schedule the next automatic run (soon after a failure, a full interval after success).
- `_refresh_source(source_id, force)` - Execute collection for a single source outside of request event loop.
- `_due_sources()`
- `run_collector_loop(interval_seconds)` - Supervised periodic background loop running during FastAPI lifespan.

### backend/app/backoffice/compare.py  (447 lines)

- constant `_CACHE_TTL` = 3600.0
- constant `_MFAPI` = MfapiProvider()
- `_cache_key(compare_type, ids)`
- `_nan_none(v)`
- `_pct(v)`
- `_parse_inception(raw)`
- `_month_end_nav(nav)`
- `_common_start(inceptions)`
- `_rebase_series(nav, start, max_points)`
- `_resolve_pms(repo, token, as_on)`
- `_pms_series_from_history(rows, start)`
- `_mf_nav_for_code(code)`
- `_screener_row_for_code(repo, code)` - One screener-frame row for a scheme (manager, computed quartile 2Y, AUM).
- `_dataset_ratio(row, col)` - Dataset 3Y ratio for a scheme, rounded exactly like the screener frame.
- `_mf_item(repo, code)`
- `_pms_item(repo, token)`
- `build_compare_payload(repo, compare_type, ids)`

### backend/app/backoffice/db.py  (542 lines)

- `_utcnow()`
- `init_backoffice_schema(conn)` - Create all backoffice tables and indexes in SQLite if they don't exist.
- `_init_backoffice_schema_raw(conn)`
- `_seed_default_registries(conn)` - Seed supported sources and baseline instruments.
- `_seed_default_registries_raw(conn)`
- `ensure_backoffice_schema()` - Ensure SQLite backoffice and CRM products schemas are loaded and registries are current.

### backend/app/backoffice/fh_catscore.py  (176 lines)

- constant `VERSION` = 'catscore-1'
- constant `PERIODS` = (1, 3, 5)
- constant `METHODOLOGY` = 'Sharpe/Sortino: trailing-window CAGR less 6.5% risk-free over annualised volatility / downside deviation. Capture: Advisorkhoj up/down capture (%, 100% = 1.0). Beta/Treynor: vs the category+plan median daily return (NOT a market index). Same builder and assumptions for every fund, so values are comparable.'
- constant `CLEAN` = ('ok', 'split_adjusted')
- constant `DEFAULTS` = {'min_peers': 5, 'bonus_fraction': 0.15, 'bonus_metrics': ['sharpe', 'sortino'], 'thresholds': {'sharpe': 1.0, 'sortino': 1.0}, 'capture_max_pct': 300.0, 'min_beta_for_treynor': 0.3}
- `settings(cfg)`
- `_num(df, col)`
- `peer_eligibility(df)` - (eligible, exclusion reason). Reasons are kept so the UI can say why a scheme is not a peer.
- `_clean_values(df, metric, y, s, eligible)` - (normalised value for every fund, value usable as a peer observation). Invalid -> NaN, never zero.
- `peer_count(df, col)` - Eligible peers with a finite value of `col`, per fund's category+plan (mode-independent; used for data status).
- `category_stats(df, cfg)` - Per fund, metric and period: value, category average, eligible-peer count, favourable percentile (mid-rank, 0..1).
- `ratios_filter(df, cfg, mode)` - The ratios filter: (raw 0..1, coverage 0..1). Missing = 0 points, never redistributed.
- `_fmt(v)`
- `metric_text(name, value, avg, n, pct, higher, thr, scored, s)` - Plain-English line generated from the actual numbers.
- `breakdown(r, cfg, mode, weight, as_of)` - Score breakdown rows for the ratios filter (one per metric and period) generated from the frame row.

### backend/app/backoffice/fh_history.py  (498 lines)

- constant `MODEL_VERSION` = 'fh-score-2'
- constant `EVENT_TYPES` = ('Added', 'Reviewed', 'Updated', 'Removed', 'Re-added')
- constant `NEEDS_REASON` = ('Added', 'Removed', 'Re-added')
- constant `SUGGESTED_REASONS` = {'Added': ['Strong category-relative risk-adjusted metrics', 'Consistent top-half category returns', 'Stable fund management and process', 'Client demand / mandate fit'], 'Removed': ['Sustained underperformance vs benchmark and category', 'Manager change', 'Mandate or category change', 'Merger or closure', 'Risk metrics deteriorated', 'Data no longer supports the thesis'], 'Re-added': ['Thesis res ...
- constant `BENCH_NOTE` = 'Benchmark returns come from the passive index fund tracking the category benchmark (no TRI series is ingested); they lag the true total-return index slightly.'
- constant `_DDL` = "\nCREATE TABLE IF NOT EXISTS fh_reco_episode (id TEXT PRIMARY KEY, scheme_code TEXT NOT NULL, plan TEXT, started_on TEXT, ended_on TEXT,\n origin TEXT NOT NULL, prev_episode_id TEXT, created_at TEXT NOT NULL);\nCREATE INDEX IF NOT EXISTS ix_fh_episode_code ON fh_reco_episode(scheme_code);\nCREATE UNIQUE INDEX IF NOT EXISTS ux_fh_episode_active ON fh_reco_episode(scheme_code) WHERE ended_on IS NUL ...
- `_conn()`
- constant `IST` = timezone(timedelta(hours=5, minutes=30))
- `_now()`
- `today_ist()`
- `_v(x)` - JSON-safe, NaN -> None.
- `config_hash(cfg)`
- constant `_RET` = {'1m': 'ret_1m', '3m': 'ret_3m', '1y': 'ret_1y', '3y': 'cagr_3y', '5y': 'cagr_5y'}
- `period_comparison(r, bench)` - Fund vs benchmark and fund vs category average, kept as two separate comparisons. Excess is a simple return difference in percentage points, never called alpha (Jensen alpha is a separate, imported figure).
- `_bench_returns(df, r)`
- `risk_comparison(df, r)` - Fund vs the benchmark stand-in fund vs the category-plan average, for a few risk measures. `good` says whether the fund is better than the reference on that measure (direction depends on the measure).
- `build_payload(df, code, cfg, note)` - Everything the system knew about a fund now, from the scored frame. Pure; stores nothing.
- `_hash(payload)`
- `_store_snapshot(conn, code, episode_id, kind, label, payload, supersedes)`
- `active_episode(conn, code)`
- `record_event(df, cfg, code, event_type, actor, reason, notes, effective_date)` - Append one recommendation event with a linked snapshot. Raises ValueError on a rule violation (nothing is written).
- `migrate_listed(df, cfg, codes, actor)` - One-off, idempotent: funds on the list with no history get a clearly labelled baseline from current data.
- `scheduled_snapshots(df, cfg)` - Snapshot every active episode; unchanged data stores nothing. Safe to run as often as the refresh runs.
- `capture_snapshot(df, cfg, code, actor, note)` - Staff-requested snapshot of what the system shows today, for any fund (listed or not). Same immutability rules.
- `correct_snapshot(snapshot_id, actor, reason, patch)` - Corrections never edit: they create version n+1 that points at the snapshot it supersedes, with an audit event.
- `history(code)`
- `snapshot(snapshot_id)`
- `snapshot_as_of(code, on)` - Question A: what did we know then? Latest REAL snapshot taken by the end of that day (IST); never reconstructed.
- `add_thesis_note(episode_id, actor, review_date, missed, future, conclusion)`
- `_diff(a, b)`
- `then_vs_now(then, now)` - Two snapshot payloads side by side. Quantitative changes come from numbers; qualitative events only from recorded facts, and no cause is inferred (a manager change is listed as an event, never as the reason for a metric move).
- constant `_PERIODS` = {'1m': 1, '3m': 3, '6m': 6, '12m': 12, '3y': 36, '5y': 60}
- `_window_return(s, start, end)` - Return between the observations at-or-before start and end (month-end NAV series; actual dates are reported).
- `nav_series(code)`
- `category_peers(df, code)`
- `outcome(df, code, start, end, removed_on, periods, series)` - Question B: performance after a genuine recommendation date. Retrospective: category = today's peers (survivors, current mapping).
- `reconstructed_returns(df, code, as_of, series)` - Question C. Only returns can be rebuilt from stored NAV; score and risk metrics cannot (no point-in-time inputs).

### backend/app/backoffice/fh_next_wave.py  (99 lines)

- constant `MIN_HISTORY_YEARS` = 3.0
- constant `MIN_PEERS` = 8
- constant `CONFIDENCE_YEARS` = 5
- constant `PASS_SCORE` = 70.0
- constant `MIN_COVERAGE` = 0.6
- constant `QUARTILE_POINTS` = {1: 0.75, 2: 1.0, 3: 0.9, 4: 0.2}
- constant `QUARTILE_PERIOD_WEIGHTS` = {'cal_q_ytd': 0.25, 'cal_q_py1': 0.375, 'cal_q_py2': 0.375}
- constant `AUM_BANDS` = {'small_cap': (500, 10000), 'mid_cap': (1000, 30000), 'large_cap': (1000, 100000), 'large_mid_cap': (1000, 50000), 'flexi_cap': (1000, 100000), 'multi_cap': (1000, 60000), 'sectoral_thematic': (300, 8000), 'focused': (500, 40000), 'elss': (500, 40000)}
- constant `AUM_DEFAULT` = (500, 100000)
- constant `AUM_FLOOR` = 0.2
- `quartile_scores(df)` - (level, trend), both 0-1. Level: quartile points averaged over the periods present, weighted. Trend: how many quartiles the fund moved up between its oldest and latest period (Q4 to Q1 = 1, no move = 0.5, Q1 to Q4 = 0). Trend needs two periods.
- `aum_fit(aum, cat)` - 0.2-1 size score: 1 inside the category's sweet spot, fading linearly below it and by 0.4 per doubling above it.
- `add(df)` - Return a copy of the scored frame with nw_score (0-100), nw_conf (0-1), nw_pass and the breakdown the UI shows: nw_pct_<input> (peer percentile 0-100, or the 0-100 score for direct inputs), nw_pts_<part> (percentile x weight), nw_wt_avail, nw_raw, nw_peers, nw_reason.

### backend/app/backoffice/fh_next_wave_detail.py  (437 lines)

- constant `ROLLING_YEARS` = 5
- constant `_PARTS` = ('quartile', 'momentum', 'acceleration', 'consistency', 'risk', 'size', 'cost')
- constant `ROW_ONLY` = ('q_level', 'q_trend', 'aum_fit')
- `_ms(d)`
- `_p(x, d, sign)`
- `_num(row, k)`
- `_out(inp, title, basis, tiles, insights, chart, table, reason)`
- `_signed_bars(title, x, y, unit)`
- `_lines(title, x, fund, med, unit, names)`
- `_streaks(won, dates)` - Longest winning and losing runs (consecutive windows, oldest first) and the run in progress.
- `_roll(m, d, n)` - Rolling n-month return of the fund and of the category median, aligned.
- `rolling_detail(m, d, row)`
- `calendar_detail(m, d, row)`
- `return_1y_detail(m, d, row)`
- `cagr_3y_detail(m, d, row)`
- `acceleration_detail(m, d, row)`
- `alpha_detail(m, d, row)`
- `sortino_detail(m, d, row)`
- `drawdown_detail(m, d, row)`
- `cost_detail(m, d, row)`
- `_periods(row)` - (label, quartile or None) from oldest to latest calendar period.
- `quartile_level_detail(m, d, row)`
- `quartile_trend_detail(m, d, row)`
- `aum_detail(m, d, row)`
- constant `BUILDERS` = {'roll_win_pct': rolling_detail, 'cal_win_pct': calendar_detail, 'ret_1y': return_1y_detail, 'cagr_3y': cagr_3y_detail, 'accel_3y_5y': acceleration_detail, 'alpha_3y': alpha_detail, 'sortino_3y': sortino_detail, 'max_dd_3y': drawdown_detail, 'ter': cost_detail, 'q_level': quartile_level_detail, 'q_trend': quartile_trend_detail, 'aum_fit': aum_detail}
- `_category_median(cat, stamp)` - Median monthly return of the Regular Growth funds in a category, exactly as the nightly screening job builds it.
- `nightly_basis(code, cat)` - The fund's month-end NAV and its category median return on the same basis as the precomputed consistency metrics.
- constant `_NEEDS_NIGHTLY` = {'roll_win_pct': 'rolling windows', 'cal_win_pct': 'calendar years'}
- `history(inp, row, monthly, median_monthly_returns)` - History behind one Next Wave input, or None for an unknown input.
- `peer_table(frame, code, inp)` - All funds in this fund's category and plan ranked on one Next Wave input, with each peer's Next Wave score and parts.

### backend/app/backoffice/fh_next_wave_v1.py  (63 lines)

- constant `MIN_HISTORY_YEARS` = 3.0
- constant `MIN_PEERS` = 8
- constant `CONFIDENCE_YEARS` = 5
- constant `PASS_SCORE` = 70.0
- constant `MIN_COVERAGE` = 0.6
- `add(df)` - Return a copy of the scored frame with nw_score (0-100), nw_conf (0-1), nw_pass and the breakdown the UI shows: nw_pct_<input> (peer percentile 0-100), nw_pts_<part> (percentile x weight), nw_wt_avail, nw_raw, nw_peers, nw_reason.

### backend/app/backoffice/fh_recommended.py  (188 lines)

- constant `OVERRIDES_FILE` = Path(__file__).resolve().parent.parent / 'data' / 'recommended_overrides.json'
- constant `AUTO_FILE` = Path(__file__).resolve().parent.parent / 'data' / 'fh_auto_recommended.json'
- `load_overrides()`
- `save_recommended_override(kind, item_id, name, recommended)`
- `_read(path)`
- `manual_state()` - (manual inclusions incl. the curated seed, manual exclusions). Persisted overrides survive every auto refresh.
- `auto_codes()`
- `_rebuild()`
- `apply_auto(codes, as_of)` - Store the score-driven recommendations and rebuild the live list. Returns True when the stored set changed.

### backend/app/backoffice/fh_score.py  (577 lines)

- constant `CONFIG_FILE` = Path(__file__).resolve().parent.parent / 'data' / 'fh_score_config.json'
- constant `PERIODS` = (1, 3, 5)
- constant `PROVISIONAL` = ["Filter 1 (fund manager and history): the source's two history criteria and the '20+3' example are undefined. The owner delegated the call, so the working definition is manager tenure >= 3 years and fund history >= 5 years (`history.confirmed` is true). Change both in config if the source meant something else.", 'Filter weights beyond history 20 and quartile 20 (ratios 25, outperformance 20, exce ...
- constant `FILTERS` = {'history': 'Fund manager and fund history', 'quartile': 'Quartile consistency', 'ratios': 'Risk-adjusted ratios', 'outperf': 'Benchmark and category outperformance', 'excess': 'Magnitude of excess returns', 'drawdown': 'Maximum drawdown vs category'}
- `_merge(base, over)`
- `active_weights(cfg)`
- `validate_config(cfg)`
- `load_config()`
- `custom_config()` - Standard config with Filter 1 judged on manager tenure alone (>= 3y = 100%, below = tenure/3). Every other filter is unchanged.
- `save_config(patch)` - Persist a partial override; rejects it (nothing written) if the merged weights stop totalling 100.
- `_c(s, lo, hi)`
- `_escalate(n, per, exponent)` - Penalty points for n failures: per * n**exponent, so each extra failure costs more than the last.
- `_f_history(df, cfg)`
- `_f_quartile(df, cfg, ref)`
- `_f_ratios(df, cfg)`
- `_bench_returns(df, col)`
- constant `_RET` = {1: ('ret_1y', 'ret_1y_cat'), 3: ('cagr_3y', 'cagr_3y_cat'), 5: ('cagr_5y', 'cagr_5y_cat')}
- `_f_outperf(df, cfg)`
- `_f_excess(df, cfg)`
- `_f_drawdown(df, cfg)`
- `score_frame(df, cfg, ref)` - Adds fh_* (shown) and fhd_* (detail, for explain) columns. `df` needs the screener frame's columns.
- constant `DATA_STATUS_TEXT` = {'complete': 'All inputs present and current.', 'partial': 'Some inputs are missing; the score covers only part of the model.', 'insufficient_history': 'The fund is too young for the 3-year window; metrics that need it do not exist yet.', 'missing_series': 'The fund is old enough but its 3-year metrics are absent: the NAV, benchmark or capture series is missing or failed to compute.', 'insufficien ...
- constant `MIN_3Y_HISTORY` = 3.1
- `_data_status(df, cfg, cov_total)` - Machine-readable data status (separate from performance). Precedence: quality > history > series > peers > partial.
- `_review_status(data_status, rating, flags)` - Investment review is triggered by evidence of weak performance only; incomplete data is its own status.
- `status(auto, score, blockers, includes, excludes, code)`
- constant `FLAG_TEXT` = {'outstanding': 'Outstanding: score at or above the outstanding threshold with enough data behind it.', 'poor': 'Poor: score below the poor-performance threshold.', 'concentrated': 'Concentrated: two filters supply most of the points, so the score leans on one or two strengths.', 'inconsistent': 'Inconsistent: the highest and lowest filter scores differ widely.', 'missing_data': 'Missing data: som ...
- constant `BLOCKER_TEXT` = {'score_below_threshold': 'Score is below the auto-shortlist threshold.', 'coverage_below_minimum': 'Data coverage is below the minimum for automatic inclusion.', 'history_criteria_unconfirmed': 'History criteria are not confirmed yet.', 'plan_not_offered': 'Only Regular plans are offered.', 'data_quality': 'NAV data quality is not clean.'}
- `_n(v)`
- `_b(v)`
- `signal_for_rating(rating, coverage, min_coverage)` - Provisional star rating to internal Buy/Hold/Sell signal mapping.
- `generate_signal_reasons(row, signal, cfg)` - Generate 2-3 concise, evidence-based bullet reasons for the signal.
- `explain_row(r, cfg)`

### backend/app/backoffice/fund_performance.py  (502 lines)

- constant `RF` = 6.0
- constant `MAX_FUNDS` = 5
- constant `MAX_RANGES` = 5
- constant `TAB_NOTE` = 'Returns under 1 year are absolute; 1 year and over are annualised (CAGR). Dates use month-end NAV. Past performance may not be sustained.'
- class `PerfError(ValueError)` - Bad input; the message is safe to show.
- `_short(name)`
- `dmy(d)`
- `_launch_dates()`
- `_nav(code)`
- `_labelled(frame)`
- `labelled(frame)`
- `meta(frame)`
- `_scope(frame, category, plan, open_only)`
- `_r(v, d)`
- `_table(title, cols, rows, note, **extra)` - cols: (key, label[, group[, kind]]); kind 'ret' gets red/green tone in the UI.
- `_date(s, name)`
- `_at(s, d, latest)` - NAV on or before `d` (month-end); a date at or after the latest NAV date uses the latest NAV.
- `_ret(a, b, years)` - (absolute %, CAGR %) from start NAV a to end NAV b; CAGR only for 1 year or more.
- `_ytd(s)`
- `_rank(vals, v)`
- `_cols_for(frame, codes)`
- constant `_GT` = [('1y', 'ret_1y', '1 Year'), ('3y', 'cagr_3y', '3 Years'), ('5y', 'cagr_5y', '5 Years'), ('10y', 'cagr_10y', '10 Years')]
- constant `_LT` = [('1m', 'ret_1m', '1 Month'), ('3m', 'ret_3m', '3 Months'), ('6m', 'ret_6m', '6 Months'), ('ytd', None, 'YTD')]
- `trailing(frame, category, period, rank, plan)`
- `annual(frame, category, plan)`
- `_monthly_returns(s)`
- `_risk(s, bench, start, end)`
- `_bench(frame, code)` - Equal-weight average monthly return of the fund's category and plan (the dataset has no index series).
- `_spans(ranges, n)` - One (start, end) per fund; a single range applies to every fund.
- `compare(frame, codes, amount, ranges)`
- `lumpsum(frame, codes, amount, ranges)`
- `consistent(frame, category, plan)`
- `monthly(frame, category, mode, years, plan)`
- `best(frame, amcs, category, period, ftype, plan)`
- `p2p(frame, category, ranges, plan)`
- constant `_ASSETS` = [('Equity: NIFTY 100 (index fund proxy)', '147666'), ('Equity: NIFTY 500 (index fund proxy)', '147625'), ('Equity: NIFTY Midcap 150 (index fund proxy)', '147622')]
- `_category_avg_series(frame, cat)`
- `assets(frame, code, amount, start_year)`
- `_mcap_sets(as_of)` - Market-cap classes from the holdings of index funds that track NIFTY 100 (large), Midcap 150 (mid) and Smallcap 250 (small): (ISINs, normalised names). Some fund houses disclose holdings without ISINs, so a stock also matches by name.
- `trailing_mcap(frame, category, plan)`
- constant `LUMPSUM_YEARS` = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15, 20)
- `lumpsum_multi(frame, category, years, amount, plan)`

### backend/app/backoffice/fund_quartile.py  (43 lines)

Purpose: Advisorkhoj quartile ranks for one fund: trailing 1/3/5Y (current quarter) and the last 5 calendar years.

- constant `EQUITY` = {'contra': 'Equity: Contra', 'dividend_yield': 'Equity: Dividend Yield', 'elss': 'Equity: ELSS (Tax Savings)', 'flexi_cap': 'Equity: Flexi Cap', 'focused': 'Equity: Focused', 'large_mid_cap': 'Equity: Large & Mid Cap', 'large_cap': 'Equity: Large Cap', 'mid_cap': 'Equity: Mid Cap', 'multi_cap': 'Equity: Multi Cap', 'sectoral_thematic': 'Equity: Sectoral/Thematic', 'small_cap': 'Equity: Small Cap', ...
- constant `_WORDS` = re.compile('\\b(direct|regular|reg|dir|plan|growth|gr|option|fund|scheme)\\b')
- `name_key(n)` - Advisorkhoj ("X Fund Reg Gr") and AMFI ("X Fund - Regular Plan - Growth") names agree once plan words are dropped.
- `fund_quartiles(name, cat, client)` - None when the category is not covered or the fund is not ranked; raises on Advisorkhoj failure.

### backend/app/backoffice/fund_tools.py  (872 lines)

- constant `NOTE` = 'Month-end NAV is used for every date (the dataset has no daily NAV). Past performance may not be sustained.'
- constant `BENCH` = {'NIFTY 100 (index fund proxy)': '147666', 'NIFTY 500 (index fund proxy)': '147625', 'NIFTY Midcap 150 (index fund proxy)': '147622', 'NIFTY Smallcap 250 (index fund proxy)': '147623', 'NIFTY LargeMidcap 250 (index fund proxy)': '152156', 'NIFTY 500 Multicap 50:25:25 (index fund proxy)': '152751'}
- constant `FREQ` = {'Monthly': 1, 'Quarterly': 3, 'Yearly': 12}
- constant `BUCKETS` = (-np.inf, 0, 8, 12, 15, 20, np.inf)
- constant `BNAMES` = ['negative', '0-8', '8-12', '12-15', '15-20', '>20']
- constant `PPF_RATE` = {2001: 9.5, 2002: 9, 2003: 8, 2004: 8, 2005: 8, 2006: 8, 2007: 8, 2008: 8, 2009: 8, 2010: 8, 2011: 8.6, 2012: 8.8, 2013: 8.7, 2014: 8.7, 2015: 8.7, 2016: 8.225, 2017: 7.875, 2018: 7.6, 2019: 8, 2020: 7.3, 2021: 7.1, 2022: 7.1, 2023: 7.1, 2024: 7.1, 2025: 7.1, 2026: 7.1}
- `xirr(flows)` - Annualised return (%) of dated cash flows; needs at least one outflow and one inflow.
- `_latest(frame)`
- `_end_date(s, d, latest)`
- `_dates(s, start, end, step)` - Month-end NAV points from the start month to the end month, every `step` months.
- `_flow_date(i, s, latest)`
- `_one(frame, code)`
- `_since(s, name, d, what)`
- `_need(s, name)`
- `_sip(s, amount, start, end, step, topup, latest)`
- `_ranges(start, end)`
- `_freq(v)`
- `_amount(v, lo)`
- `_fields(f, codes)`
- `sip_returns(frame, codes, amount, frequency, start, end)`
- `sip_topup(frame, code, amount, frequency, start, end, topup)`
- `sip_top(frame, category, amount, plan)`
- `_swp(s, units, amount, start, end, step, inc, latest)`
- `_swp_row(s, nm, lump, amount, step, inc, a0, a, b, lat)`
- `swp_returns(frame, code, lumpsum, invest_date, amount, frequency, start, end, increase)`
- `swp_top(frame, category, lumpsum, invest_date, amount, frequency, start, end, plan)`
- `swp_multi(frame, code1, amount1, code2, amount2, invest_date, withdrawal, frequency, start, end)`
- `_stp(frame, code_from, code_to, init, invest_date, transfer, frequency, start, end, increase, profit_only, title)`
- `stp_returns(frame, code_from, code_to, init, invest_date, transfer, frequency, start, end, increase)`
- `stp_profit(frame, code_from, code_to, init, invest_date, frequency, start, end)`
- `_monthly(s)` - One point per month (missing months carried forward up to two months) so a 12-step shift is exactly one year.
- `_roll(s, years, start)`
- `_roll_row(name, r)`
- constant `_ROLL_COLS` = [('scheme', 'Scheme / Category'), ('n', 'Windows'), ('avg', 'Average', 'Return statistics (%)'), ('median', 'Median', 'Return statistics (%)'), ('max', 'Maximum', 'Return statistics (%)'), ('min', 'Minimum', 'Return statistics (%)'), ('std', 'Std. Dev', 'Return statistics (%)')] + [(k, l, 'Return distribution (% of times)') for k, l in (('negative', 'Negative'), ('0-8', '0 - 8%'), ('8-12', '8 - 12 ...
- `_cat_index(frame, cat)`
- `rolling_category(frame, codes, start, years)`
- `_bench_series(frame, name)`
- `rolling_benchmark(frame, code, benchmark, start, years)`
- `rolling_multi(frame, codes, start, years)`
- `_holdings(frame, codes)`
- `_display_names(frame, codes)`
- `common_stocks(frame, category, codes, plan)`
- `overlap(frame, codes)`
- `capture(frame, category, period, plan)`
- `nav_changes(frame, category, plan, amc)`
- `latest_nav(frame, category, plan, amc)`
- `historical_nav(frame, code, start, end)`
- `drawdown_now(frame, codes, start, end)`
- `drawdown_recovery(frame, code, benchmark, threshold)`
- `elss_vs_ppf(frame, codes, mode, amount, frequency, start)`
- `bench_returns(frame, benchmark, mode, amount, frequency, start, end)`
- `bench_nav(frame, benchmark, start, end)`
- `_quart(vals, higher_better)` - 1 = best quarter of the peer group, 4 = worst.
- `_rank_table(frame, category, plan, spec, title, note)`
- `rank_volatility(frame, category, plan)`
- `rank_risk_adjusted(frame, category, plan)`
- `_calendar_quartiles(f, labels, title, details)`
- `quartile_annual(frame, category, plan)`
- `quartile_quarterly(frame, category, plan)`
- `top_quartile(frame, category, plan)`
- `bench_swp(frame, benchmark, lumpsum, invest_date, amount, frequency, start, end, increase)`
- `bench_stp(frame, benchmark_from, benchmark_to, init, invest_date, transfer, frequency, start, end)`
- `bench_rolling(frame, benchmarks, start, years)`
- `BENCH_CODE(name)`
- `_f(key, label, type_, **kw)`
- constant `_FREQ` = dict(options=list(FREQ), default='Monthly')
- constant `_START` = lambda y: dict(default=f'-{y}y')
- constant `_B` = list(BENCH)
- constant `BY_ID` = {t['id']: t for t in TOOLS}
- `spec()`
- `_parse(f, raw)`
- `run(frame, tool_id, params)`

### backend/app/backoffice/holdings_advisorkhoj.py  (77 lines)

Purpose: Equity holdings for funds whose AMC file cannot be fetched, from Advisorkhoj's public "common stocks across schemes" page.

- constant `BASE` = 'https://www.advisorkhoj.com/mutual-funds-research'
- constant `BATCH` = 5
- `scheme_names(post, category)`
- `clean_company(raw)` - 'ADANI ENTERPRISES LIMITED EQ NEW FV RE.1/-' -> 'Adani Enterprises Limited'.
- `company_key(name)`
- `sector_lookup(snapshot)` - company key -> sector, from holdings that carry the disclosure's own Industry column; ambiguous companies are dropped.
- `parse_table(page)` - (scheme names in column order, [(company, [weight or None per scheme])]) from the result page.
- `fetch_batch(get, category, schemes)` - {scheme name: [{"name", "weight_pct"}]} for 2 to 5 schemes of one category (empty when the page has no table).

### backend/app/backoffice/holdings_amc.py  (435 lines)

Purpose: Generic parser for AMC consolidated monthly-portfolio workbooks (one sheet per scheme).

- constant `_MON` = [x[:3].lower() for x in _MONTH_NAMES]
- constant `_ISIN` = re.compile('IN[A-Z0-9]{10}')
- constant `_CASH` = ('treps', 'tri-party', 'triparty', 'tri party', 'reverse repo', 'repo', 'net receivable', 'cblo', 'net current assets', 'cash & cash')
- constant `_NOT_TITLE` = re.compile('mutual fund|asset management|portfolio|as on|statement|live schemes|registered office|toll free|e-mail|www\\.', re.I)
- constant `_SCHEMEISH` = re.compile('\\b(fund|etf|fof|scheme|plan)\\b', re.I)
- constant `_TOTAL` = re.compile('\\b(sub\\s*total|grand\\s*total|total)\\b', re.I)
- constant `_TITLE_PATTERNS` = (re.compile('portfolio of\\s+(.+?)\\s+as on', re.I), re.compile('scheme name\\s*:?\\s*([^\\s:].*)', re.I))
- constant `_ASON` = re.compile('as on\\s+([A-Za-z]+)\\s+(\\d{1,2}),?\\s*(\\d{4})|as on\\s+(\\d{1,2})[-/ ]([A-Za-z]+)[-/ ](\\d{4})|as of\\s+(\\d{1,2})[-/](\\d{1,2})[-/](\\d{4})', re.I)
- constant `_SCHEME_MARKER` = re.compile('^scheme\\s*:\\s*(.+?)\\s*$', re.I)
- `_s(v)`
- `_instrument(section, name, isin)`
- `_find_header(rows)`
- `_title_and_date(rows)`
- `parse_sheet(rows, scheme_name)` - One scheme sheet -> {"scheme_name", "as_of", "holdings", "weight_sum"}; None when it is not a scheme sheet.
- `_marker_name(row)`
- `parse_sheet_all(rows)` - One sheet -> every scheme it holds.
- `_xls_sheets(data)` - Rows of every sheet of a legacy .xls (needs xlrd: run the ingest with `uv run --with xlrd`).
- `parse_workbook(data)` - Every scheme sheet of one .xlsx (index and non-scheme sheets are skipped).
- `parse_any(data)` - An .xlsx/.xls, or a zip of them (each may hold one or many scheme sheets).
- constant `ADVISORKHOJ` = 'https://www.advisorkhoj.com/mutual-funds-research/mutual-fund-portfolio'
- constant `WEIGHT_TOLERANCE` = (85.0, 115.0)
- constant `_FILE_LINK` = re.compile('\\.(xlsx?|zip)(\\?|$)', re.I)
- `amc_slug(amc_name)`
- `list_amcs(fetch)` - AMC names offered by Advisorkhoj's portfolio page selector.
- constant `_DATE_IN_URL` = ((re.compile('(\\d{2})[-_.](\\d{2})[-_.](\\d{4})'), lambda m: (m[3], m[2], m[1])), (re.compile('(\\d{2})(\\d{2})(20\\d{2})'), lambda m: (m[3], m[2], m[1])), (re.compile('(\\d{1,2})[-_ .,%20]*([A-Za-z]{3})[a-z]*[-_ .,%20]*(20\\d{2})'), lambda m: (m[3], f'{_MON.index(m[2].lower()) + 1:02d}' if m[2].lower() in _MON else '00', m[1])), (re.compile('([A-Za-z]{3})[a-z]*[-_ .,%20]*(\\d{1,2})[-_ .,%20]*(20 ...
- `_link_date(url)`
- `_page_links(page, base)`
- `disclosure_urls(fetch, amc_name, year)` - The AMC's newest monthly file link(s), and a reason when none can be fetched.
- `ingest_amc(fetch, amc_name, dataset_rows, fallback_as_of)` - Download the AMC's latest disclosure, parse every scheme sheet, match to AMFI codes by exact name.

### backend/app/backoffice/holdings_ingest.py  (378 lines)

Purpose: Holdings ingestion: AMC monthly portfolio disclosures -> snapshot CSVs.

- constant `MOTILAL_BASE` = 'https://www.motilaloswalmf.com'
- constant `MOTILAL_SITEMAP` = MOTILAL_BASE + '/sitemap.xml'
- constant `USER_AGENT` = 'Mozilla/5.0 FundHorizonHoldingsIngest/1.0 (monthly public disclosure ingest)'
- constant `REQUEST_SLEEP_SECONDS` = 0.3
- constant `MAX_SNAPSHOT_FILE_BYTES` = 120000
- constant `_MONTH_NAMES` = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
- constant `_DATE_RE` = re.compile('MONTHLY PORTFOLIO STATEMENT AS ON\\s+([A-Za-z]+)\\s+(\\d{1,2}),\\s*(\\d{4})', re.IGNORECASE)
- constant `_SECTION_RE` = re.compile('^\\(([A-Za-z])\\)$')
- constant `_PORTFOLIO_URL_RE` = re.compile('/content/dam/motilal-mf/sheets/fund-csvs/(Month_End_Portfolio_[A-Za-z]+_\\d{4})/([A-Za-z0-9]+\\.xlsx)')
- constant `_FUND_PAGE_RE` = re.compile('<loc>(https://www\\.motilaloswalmf\\.com/mutual-funds/[^<]+)</loc>')
- constant `_DEBT_KEYWORDS` = ('debt', 'debenture', 'bond', 'government securit', 'treasury bill', 'certificate of deposit', 'commercial paper', 'money market', 'non convertible', 'ncd', 'g-sec')
- `month_folder_name(year, month)` - Motilal month folder, e.g. Month_End_Portfolio_September_2026.
- `month_end_iso(year, month)` - Last calendar day of the month, ISO format.
- `previous_month(year, month)` - Previous calendar month (the month whose disclosure is due by the 10th).
- `_instrument_type(top_section, sub_section)`
- `parse_motilal_workbook(data, source_url)` - Parse one Motilal Oswal monthly-portfolio XLSX.
- `extract_motilal_portfolio_url(html, folder)` - Full XLSX URL for ``folder`` from a Motilal scheme page, or None.
- `motilal_fund_pages(sitemap_xml)` - Scheme page URLs from the Motilal sitemap.
- `default_fetcher(url)` - Rate-limited public fetch (no login, no cookies beyond the default handler). Raises on HTTP errors so the caller records a wall, never a silent empty result.
- `run_motilal_ingest(fetcher, dataset_rows, year, month, sleep_seconds, limit)` - Ingest Motilal Oswal month-end portfolios.
- `write_snapshot(out_dir, amc_slug, rows, schemes_meta, generated_at, existing_manifest)` - Write chunked snapshot CSVs + a merged manifest.

### backend/app/backoffice/index_tri.py  (216 lines)

Purpose: Total-return index (TRI) ingestion for MF Research V2.

- constant `NIFTY_TRI_URL` = 'https://niftyindices.com/Backpage.aspx/getTotalReturnIndexString'
- constant `NIFTY_HOME` = 'https://www.niftyindices.com/'
- class `TriLoginRequiredError(RuntimeError)` - The TRI endpoint redirected to a login page: anonymous access is walled. Callers must report this, never fall back to another series.
- `fetch_tri(index_name, start, end, timeout)` - Download TRI points [{date, value}] for one NSE index.
- `instrument_id_for(index_name)` - Stable mf_benchmark_nav instrument id for an NSE TRI index.
- constant `_DATE_FORMATS` = ('%d-%b-%Y', '%Y-%m-%d', '%d/%m/%Y', '%d-%B-%Y')
- `parse_tri_date(text)` - Parse an NSE TRI date string to a ``datetime.date`` (None if unknown).
- `to_month_end_points(points)` - Resample daily TRI points to month-end points.
- `tri_seed_path(data_dir)` - Path of the committed TRI seed file.
- `load_tri_seed(data_dir)` - Committed TRI seed ({instrument_id: {index_name, points}}), cached per file mtime. Empty dict when no seed file is on file.
- `clear_tri_seed_cache()` - Test helper: drop the cached TRI seed.

### backend/app/backoffice/investment_proposal.py  (385 lines)

- constant `RISKS` = ['Conservative', 'Moderately Conservative', 'Moderate', 'Moderately Aggressive', 'Aggressive']
- constant `MIN_AMOUNT` = 5000
- constant `ORDER` = ['liquid', 'short', 'long', 'hcons', 'hagg', 'large', 'flexi', 'mid', 'small', 'lmc']
- constant `BUCKET` = {'liquid': ('liquid', 'Debt: Liquid'), 'short': ('short_duration', 'Debt: Short Duration'), 'long': ('medium_long_duration', 'Debt: Long Duration'), 'hcons': ('conservative_hybrid', 'Hybrid: Conservative'), 'hagg': ('aggressive_hybrid', 'Hybrid: Aggressive'), 'large': ('large_cap', 'Equity: Large Cap'), 'flexi': ('flexi_cap', 'Equity: Flexi Cap'), 'mid': ('mid_cap', 'Equity: Mid Cap'), 'small': (' ...
- constant `_MERGE_ORDER` = ['small', 'mid', 'lmc', 'flexi', 'large', 'hagg', 'hcons', 'long', 'short', 'liquid']
- constant `_G2` = {'liquid': 20, 'short': 80}
- constant `_EXPECTED` = json.loads((Path(__file__).resolve().parent.parent / 'data' / 'proposal_expected_returns.json').read_text())
- constant `GROUP_LABEL` = {'Equity': 'Equity Schemes', 'Hybrid': 'Hybrid Schemes', 'Debt': 'Debt Schemes', 'Solution Oriented': 'Solution Oriented Schemes', 'Others': 'Other Schemes'}
- constant `MODES` = {'lumpsum': 'Lumpsum', 'lumpsum_custom': 'Lumpsum Custom', 'sip': 'SIP', 'sip_custom': 'SIP Custom', 'stp': 'STP', 'swp': 'SWP', 'lumpsum_sip': 'Lumpsum + SIP'}
- constant `MIN_SIP` = 500
- constant `_HAS_LUMP` = {'lumpsum', 'lumpsum_custom', 'stp', 'swp', 'lumpsum_sip'}
- constant `_HAS_SIP` = {'sip', 'sip_custom', 'lumpsum_sip'}
- class `ProposalError(ValueError)` - Bad input; the message is safe to show to the user.
- `_band(years)`
- `validate(amount, years, risk)`
- `check(mode, amount, sip, withdraw, years)` - Per-option input rules (the same messages the original tool shows for each option).
- `allocation(amount, years, risk)` - Category mix in percent for the risk profile and horizon; small tickets are collapsed into fewer categories.
- `expected_return(cat_key)`
- `_spread(shares, total, unit)` - Split total by share (%), rounded to the nearest unit; the last scheme takes the remainder so rows always add up.
- `source_fund(frame, plan)` - STP source: the top-scored liquid fund.
- `suggest(frame, amount, years, risk, plan, mode, sip)` - Scheme picks and the split of the lumpsum / monthly SIP. The last scheme takes the remainder so rows add up.
- `lookup(frame, code)` - A scheme the adviser adds by hand: its name, category and the category's standard expected return.
- `future_value(total, rate_pct, years)`
- `_cat_label(r)`
- `_group(r)`
- `_num(v, d)`
- `_split(rows, key, total)`
- `_rolling(code, months)`
- `_holdings(snapshot, rows, total)`
- `_sip_fv(p, rate, n)`
- `_project(mode, rows, years, ret, withdraw, src_rate, upto)` - Maturity value and the option-specific figures after `upto` years (default: the whole period). Lumpsum compounds yearly; SIP/STP/SWP monthly.
- `_kpis(mode, lump, sip, years, ret, x, withdraw, src_rate)`
- `build(frame, snapshot, years, rows, amount, mode, sip, withdraw, source)` - Everything the proposal shows, for the scheme rows the adviser settled on (amounts, expected return editable).

### backend/app/backoffice/manager_resolver.py  (301 lines)

- constant `_DATA` = data_dir().parent
- constant `CACHE_DIR` = _DATA / 'mf_manager_cache'
- constant `SEED` = _DATA / 'mf_managers_seed.csv'
- constant `SNAPSHOT` = _DATA / 'India_MF_Static_Reference_Consolidated.csv.gz'
- `_clean_date_str(t)`
- `_iso(text)` - Best-effort date from AMFI wording ('Managing Since March 26, 2014', '26/03/2014', '2014-03-26T..'); None if unreadable.
- `_read_csv(path)`
- `_seed()`
- `_cached()`
- `_name_key(name)` - Manager name key: lowercase, spaces collapsed, common honorific titles removed.
- `_name_matches(n1, n2)` - Check if two manager names match (allowing honorifics, initials, or multi-manager substring).
- `_parse_scheme_master_dates(n_raw, d_raw)`
- `_amfi()`
- `_fund_key(name)` - Normalize fund name to core fund key (stripping plan types, dividend/idcw/bonus options).
- `resolve(universe, stored)` - {scheme_code: row} for every scheme in `universe` (columns code, amc, name) that any source can place.
- `sync_managers(repo)` - Insert managers for schemes the table lacks and fill missing start dates on matching names.

### backend/app/backoffice/market_charts.py  (820 lines)

Purpose: Fill market-desk charts, CSV downloads and search without running upstream JS.

- constant `JSON_TTL` = 15 * 60
- constant `CATALOG_TTL` = 30 * 60
- constant `_MAX_JSON` = 16
- constant `_MAX_POINTS` = 160
- constant `_MAX_TABLE_ROWS` = 400
- constant `_SLOT` = {1: '1', 2: '2', 3: '3', 4: '4', 5: '5', 6: '6', 7: '7', 8: '8'}
- constant `_TONE` = {'hist': '10', 'pos': '3', 'neg': '2'}
- `_esc(text)`
- `_src_path(src)`
- `load_json(path)`
- `_prefetch(srcs)`
- `_dates_series(blob)`
- `_slice_from(dates, from_date)`
- `_rebase(values, base)`
- `_stride(n, cap)`
- `_fmt(v, fmt, digits)`
- `_slot_class(spec, prefix)`
- `_nice_ticks(lo, hi, n)`
- `_line_d(xs, ys)`
- `_prepare(cfg, blob)`
- `_axis(vals, zero)`
- `_y_map(vals, h, top, bot, zero)`
- `_x_map(vals, w, left, right, zero)`
- `_svg_line(cfg, blob, kind)`
- `_svg_outcomes(cfg)`
- `_svg_multiples(cfg)`
- `_svg_hbars(cfg, blob)`
- `render_chart(cfg, blob)`
- `_table_html(dates, cols, fmt, digits)`
- `_cfg_of(el)`
- `_replace_plot(el, svg)`
- `_fill_tableview(el, cfg, blob)`
- `_rewrite_csv(el, cfg)`
- `_harvest(root)`
- `_refresh_indices()`
- `search_catalog(q, fetch_live)`
- `_fill_search(root, path, query)`
- `_fill_charts(root)`
- `enhance_document(html_text, path, query)`
- `json_to_csv(blob, cols)`
- `tables_to_csv(sheets)`
- `csv_filename(path)`
- `json_csv_response(path, query)`

### backend/app/backoffice/market_desk.py  (369 lines)

Purpose: Staff market desk: fetch public market pages and serve them on this origin.

- constant `UPSTREAM` = 'https://tipsheet.markets'
- constant `PAGE_PREFIX` = '/backoffice/markets'
- constant `ASSET_PREFIX` = '/api/backoffice/markets'
- constant `TIMEOUT` = 20
- constant `_MAX` = 8 * 1024 * 1024
- constant `_ATTR` = re.compile('(?P<pre>\\b(?:href|src|action|poster|cite)\\s*=\\s*)(?P<q>["\\\'])(?P<url>.*?)(?P=q)', re.I | re.S)
- constant `_CSS_URL` = re.compile('url\\(\\s*(["\\\']?)(?P<url>[^)\\\'"]+)\\1\\s*\\)', re.I)
- constant `_FONT_FACE` = re.compile('@font-face\\s*\\{.*?\\}', re.S | re.I)
- constant `_SCRIPT` = re.compile('<script\\b[^>]*>.*?</script>', re.S | re.I)
- constant `_STYLE` = re.compile('<style\\b[^>]*>(.*?)</style>', re.S | re.I)
- constant `_BODY` = re.compile('<body\\b[^>]*>(.*)</body>', re.S | re.I)
- constant `_BLOCK` = re.compile('<(header|footer|nav)\\b[^>]*class=\\"[^\\"]*(?:mast|foot|sstrip)[^\\"]*\\"[^>]*>.*?</\\1>', re.S | re.I)
- constant `_SKIP` = re.compile('<a\\b[^>]*class="[^"]*\\bskip\\b[^"]*"[^>]*>.*?</a>', re.S | re.I)
- constant `_ONATTR` = re.compile('\\s+on[a-z]+\\s*=\\s*(?:\\"[^\\"]*\\"|\'[^\']*\'|[^\\s>]+)', re.I)
- constant `_BRAND` = re.compile('tipsheet(?:\\.markets)?', re.I)
- constant `_BRAND_TEXT` = re.compile('>[^<]+<')
- constant `_FONT_VARS` = re.compile('(--(?:sans|display|serif|mono)\\s*:)[^;]+')
- constant `_FONT_FAMILY` = re.compile('font-family\\s*:\\s*[^;}]+', re.I)
- `safe_path(path)`
- `classify(url_path)`
- `rebase(url)`
- `_rebase_attr(m)`
- `rewrite_urls(text)`
- `_scrub_brand_text(html)`
- `_hide_chrome(html)`
- `split_document(html)`
- `fetch_upstream(path, query)`
- `is_asset(path)`
- `query_string(params)`
- `json_payload(path, query)`
- `asset_response(path, query)`
- constant `_SHEET_BAD` = re.compile('[\\[\\]:*?/\\\\]')
- constant `_PCT` = re.compile('^([+\\-−–])?(\\d+(?:\\.\\d+)?)\\s*%$')
- constant `_NUM` = re.compile('^([+\\-−–])?(\\d+(?:\\.\\d+)?)$')
- constant `_FONT` = 'Google Sans'
- `_cell_text(cell)`
- `_coerce(value)`
- `_sheet_name(raw, used)`
- `_table_title(table, index)`
- `extract_tables(html)`
- `build_xlsx(sheets)`
- `xlsx_filename(path)`
- `xlsx_response(path, query)`
- `csv_response(path, query)`

### backend/app/backoffice/meta.py  (88 lines)

- constant `IST` = timezone(timedelta(hours=5, minutes=30))
- `format_ist_timestamp(dt_val)` - Format any date or timestamp string/datetime into an ISO IST timestamp.
- `with_meta(payload, source_key, fetched_at, source_url, field_or_group, stale)` - Attach provenance metadata to a backoffice GET response payload.

### backend/app/backoffice/mf_holdings.py  (276 lines)

Purpose: Holdings snapshot loader for MF Research.

- `holdings_dir(data_dir)` - Directory holding the snapshot CSVs and manifest.
- `_read_manifest(directory)`
- `load_snapshot(data_dir)` - Load the holdings snapshot.
- `_sector_key(s)`
- `normalize_holding_name(name)` - Holding-name key for fund-vs-fund overlap matching.
- `_sector_canon(labels)` - AMCs spell the same industry differently ("&" vs "and", truncated labels): map each to one display label.
- `clear_snapshot_cache()` - Test helper: drop the cached snapshot so a rewritten fixture reloads.
- `holdings_for_scheme(snapshot, scheme_code)` - One scheme's snapshot entry, or None when the scheme is not covered.
- `schemes_with_sector(snapshot, sector)` - Scheme codes holding at least one non-cash row in ``sector``.
- `overlap_holdings(snapshot, scheme_code)` - Holdings usable for fund-vs-fund overlap: cash rows excluded, since every fund holds TREPS / net receivables and sharing them is not a real portfolio overlap.
- constant `_PLAN_SUFFIXES` = (' - direct plan - growth', ' - regular plan - growth', ' - direct plan - idcw', ' - regular plan - idcw', ' - direct plan', ' - regular plan', ' - growth option', ' - idcw option', ' - dividend option')
- `normalize_scheme_name(name)` - Lowercase, punctuation- and space-free scheme name for matching.
- `portfolio_key(dataset_scheme_name)` - Dataset scheme name minus its plan/option suffix: the key shared by a scheme's Regular and Direct rows (one portfolio).
- `match_disclosure_scheme(disclosure_name, dataset_names)` - Dataset scheme names (full rows, both plans) whose portfolio key exactly matches the disclosure scheme name. Empty when nothing matches exactly; callers must never fuzzy-match the remainder. Returns the matching dataset names, not codes — the ingester maps those to scheme codes from the dataset frame itself.

### backend/app/backoffice/mf_reference.py  (277 lines)

- constant `PREFIX` = 'mfref_'
- constant `_IDX_COLS` = ('amfi_scheme_code', 'amc_id', 'manager_id', 'sebi_category', 'sub_category')
- constant `_SEARCH_COLS` = ('scheme_name', 'amc_name', 'full_name', 'isin_growth_or_idcw_payout', 'amfi_scheme_code', 'benchmark_name_tri')
- constant `_TABLE_RE` = re.compile('^[a-z_]+$')
- `_tname(record_type)`
- `load_csv(path, conn)` - Replace all mfref_* tables from the consolidated CSV. Columns kept per type = those with any value.
- `_conn()`
- `_tables(conn)`
- `_need(conn, table)`
- `_cols(conn, t)`
- `_query(table, q, filters, sort, order, limit, offset)`
- `summary(staff)` [route GET /summary]
- `table_rows(table, staff, q, sort, order, amc_id, sebi_category, sub_category, plan, amfi_scheme_code, manager_id, format, limit, offset)` [route GET /tables/{table}]
- `scheme_reference(scheme_code)` - Full snapshot payload for one scheme: scheme, AMC, fund managers, benchmarks, SEBI category, manager changes and field provenance. None when the code is not in the snapshot. Shared by the staff backoffice endpoint and the public /api/funds/{code}/reference route.
- `scheme_detail(scheme_code, staff)` [route GET /schemes/{scheme_code}]
- `manager_detail(manager_id, staff)` [route GET /managers/{manager_id}]
- constant `SNAPSHOT` = Path(__file__).resolve().parents[3] / 'data' / 'India_MF_Static_Reference_Consolidated.csv.gz'
- `ensure_loaded()` - Load the bundled snapshot when the DB has no reference tables yet (fresh deploy).
- `_name_key(name)`
- `manager_for_scheme(code)` - First manager of a scheme from the AMFI snapshot (fallback when mf_managers has no row).
- `schemes_for_manager(name)` - [{scheme_code, scheme_name, category, manager_start}] for a manager name, from the AMFI snapshot.

### backend/app/backoffice/mf_research_v2.py  (469 lines)

Purpose: MF Research V2 pure helpers: portfolio look-through, true-index metrics, consistency metrics, co-manager handling, fund operations, client overlap.

- constant `_MONTHS` = {'january': 1, 'february': 2, 'march': 3, 'april': 4, 'may': 5, 'june': 6, 'july': 7, 'august': 8, 'september': 9, 'october': 10, 'november': 11, 'december': 12, 'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'jun': 6, 'jul': 7, 'aug': 8, 'sep': 9, 'sept': 9, 'oct': 10, 'nov': 11, 'dec': 12}
- constant `_SSD_DATE_RE` = re.compile('(January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)\\s+(\\d{1,2}),\\s*(\\d{4})', re.IGNORECASE)
- `parse_ssd_date(text)` - Parse an AMFI SSD "Managing Since <Month> <day>, <year>" string to ISO date.
- `tenure_years(start_iso, as_of_iso)` - Years between a manager start date and an as-of date; None when unusable.
- `riskometer_level(text)` - SEBI riskometer wording -> 1..6 level. None when the wording is unknown.
- `_holding_isin(h)`
- `_holding_key(h)` - ISIN-first holding key, falling back to the normalised holding name.
- `sector_aggregation(holdings)` - Sector percentages from a holdings list [{name, isin, sector, weight_pct}].
- `portfolio_summary(holdings)` - Counts, concentration and cash share for one holdings snapshot.
- `fund_overlap(holdings_a, holdings_b)` - Overlap between two funds' holdings, matched on ISIN then name.
- `index_metrics(fund_monthly_nav, index_series, rf)` - Alpha, beta, tracking error and information ratio vs a real index series.
- `calendar_year_returns(monthly_nav)` - Calendar-year return per year with a full year of month-end NAVs.
- `compute_consistency(fund_monthly_nav, median_monthly_returns, peer_cal_by_year, scheme_code, quartile_fn)` - Rolling-win, calendar-win/top-quartile, downside deviation and SIP CAGR.
- `normalize_manager_name(name)` - Lowercase, collapse spaces, strip Mr/Mrs/Ms/Dr prefixes for matching.
- `manager_bio_from_profiles(name, profiles)` - Bio/education/experience for one manager from mf_manager_profiles.json.
- `co_managers_from_reference(managers_rows, as_of_iso)` - Normalise mfref manager_scheme_map rows into a co-manager list.
- `manager_changes_from_reference(changes_rows, manager_names)` - Resolve manager_history_changes rows (manager ids) to names + dates.
- `operations_from_reference(scheme)` - Operations facts for one scheme from the AMFI/SEBI snapshot.

### backend/app/backoffice/mf_screener.py  (542 lines)

- constant `_LABELS` = {k: lbl for items in CATEGORY_GROUPS.values() for k, lbl in items}
- constant `_YEARS` = (1, 3, 5, 10)
- constant `_PCT` = {'ret_1m': 'ret_1m', 'ret_3m': 'ret_3m', 'ret_6m': 'ret_6m', 'ret_1y': 'ret_1y', 'cagr_2y': 'ret_2y', 'cagr_3y': 'cagr_3y', 'cagr_5y': 'cagr_5y', 'cagr_7y': 'cagr_7y', 'cagr_10y': 'cagr_10y', 'max_drawdown_3y': 'max_dd_3y', 'max_drawdown_all': 'max_dd_all', 'cagr_since_inception': 'cagr_si', 'roll1y_pct_positive': 'roll1y_pos', 'day_chg': 'day_chg', 'week_chg': 'week_chg', **{f'{m}_{y}y': f'{m}_{y ...
- constant `_RAW` = ['sharpe_{}y', 'sortino_{}y', 'beta_{}y']
- constant `_CAPTURE` = ('cap_up', 'cap_down', 'cap_ratio')
- constant `_AVG_COLS` = ['ret_1m', 'ret_3m', 'ret_6m', 'ret_1y', 'ret_2y', 'cagr_3y', 'cagr_5y', 'cagr_7y', 'cagr_10y', 'cagr_si']
- constant `_QUARTILE_RET` = {'1y': 'ret_1y', '2y': 'ret_2y', '3y': 'cagr_3y', '5y': 'cagr_5y'}
- constant `_V2_NUMERIC_KEYS` = ['roll_win_pct', 'cal_topq_years', 'cal_win_pct', 'downside_dev_3y', 'sip_cagr_3y', 'sip_cagr_5y', 'idx_alpha_3y', 'idx_beta_3y', 'idx_tracking_error_3y', 'idx_information_ratio_3y']
- constant `_NEW_NUMERIC_KEYS` = [f'quartile_{p}' for p in _QUARTILE_RET] + [f'cap_spread_{y}y' for y in _YEARS] + ['ter_gap_pp', 'calmar_3y', 'manager_tenure_years'] + [f'pct_{m}' for m in ('sharpe_3y', 'sortino_3y', 'alpha_3y', 'vol_3y', 'max_dd_3y', 'ret_1y', 'cagr_3y', 'cagr_5y')] + _V2_NUMERIC_KEYS
- constant `FH_NUMERIC_KEYS` = ['fh_score', 'fh_rating', 'fh_coverage', 'fh_base', 'fh_penalties', 'fh_adj', 'nw_score', 'nw_conf']
- constant `NUMERIC_KEYS` = ['out_1y', 'out_3y', 'out_5y', 'score', 'perf', 'port', 'ops', 'risk', 'stars', 'aum_cr', 'nav', 'ter', 'history_years', 'hi52', 'lo52'] + list(_PCT.values()) + [t.format(y) for y in _YEARS for t in _RAW] + [f'{k}_{y}y' for y in _YEARS for k in _CAPTURE] + _NEW_NUMERIC_KEYS + FH_NUMERIC_KEYS
- constant `SORT_KEYS` = set(NUMERIC_KEYS) | {'name', 'fh_signal'}
- `_pillar(values, groups, higher_better)` - Percentile rank (0..1) inside each group; ties share the average rank; NaN stays NaN.
- constant `PILLAR_MAX` = 25
- constant `STAR_WEIGHTS` = {'sharpe_3y': 0.2, 'sharpe_5y': 0.3, 'sharpe_10y': 0.5}
- constant `STAR_CUTS` = (0.9, 0.675, 0.325, 0.1)
- constant `LOWER_BETTER` = ('vol_', 'cap_down_', 'ter', 'ter_gap_pp')
- constant `NO_RANK` = ('beta_', 'nav', 'hi52', 'lo52', 'day_chg', 'week_chg', 'cat_label')
- constant `PILLAR_TITLES` = {'perf': 'Performance', 'port': 'Portfolio', 'ops': 'Operations', 'risk': 'Risk vs Reward'}
- `_bucket(p)`
- `_pillar_mean(df, key, name)`
- `_stars(df, key)` - 1-5 stars from the percentile of a Morningstar-style weighted Sharpe (3Y 20%, 5Y 30%, 10Y 50%) in category and plan.
- `_label(points, good, mid, weak)`
- `_capture_data()`
- `_base_frame()`
- `_calendar_quartiles(nav_asof)` - Computed quartiles for YTD, previous and prior calendar year, per category + plan peer group (min 8 peers).
- `_manager_series(manager_map, df, field, pos)` - Manager name/start per scheme code. manager_map values are (name, start) tuples or dict rows.
- `_scored(ter, manager_map, consistency_map, index_map, cfg)`
- `screen(ter, categories, plans, search, ranges, sort, descending, amcs, manager, min_tenure, include_unknown, quartiles, quartile_period, include_unavailable, manager_map, consistency_map, index_map, frame)` - `frame` is an already scored frame (the API caches one); it is only read, never modified.
- `facets(df_all)`
- `all_frame(ter, manager_map, consistency_map, index_map, cfg)`
- `records(df)`
- `to_csv(df)`
- `_num(v)`
- `_part(grp, code, col, hb, label, weight)` - One input's standing inside the peer group (category + plan), computed from the live frame.
- `explain(df, code, metric, cfg)` - Live, per-fund breakdown of one screener value: its inputs, peer ranks and the rule that produced it.

### backend/app/backoffice/models.py  (411 lines)

- class `SourceRegistryModel(Base)`
- class `InstrumentRegistryModel(Base)`
- class `ObservationModel(Base)`
- class `OptionSnapshotModel(Base)`
- class `OptionContractModel(Base)`
- class `FlowModel(Base)`
- class `PmsStrategyObservationModel(Base)`
- class `PortfolioPositionModel(Base)`
- class `PortfolioCashflowModel(Base)`
- class `PortfolioValuationModel(Base)`
- class `FundHoldingModel(Base)`
- class `WatchlistModel(Base)`
- class `ResearchNoteModel(Base)`
- class `ImportJobModel(Base)`
- class `AuditEventModel(Base)`
- class `CollectorRunModel(Base)`
- class `MfManagerModel(Base)`
- class `MfQuartileExternalModel(Base)`
- class `MfBenchmarkNavModel(Base)`
- class `MfScreeningMetricsModel(Base)`
- class `ScreeningPresetModel(Base)`
- class `ScreeningRunModel(Base)`
- class `MfResearchShortlistModel(Base)` - MF Research shortlist (staff-private, distinct from the FH Recommended flag).

### backend/app/backoffice/pms_doc_parser.py  (151 lines)

- class `PmsDocumentError(Exception)`
- `classify_pms_document(text, filename)` - Determine document type based on structural headings and content.
- `parse_pms_pdf_bytes(pdf_bytes, password, filename)` - Parse a PMS document (PDF) in memory, extracting holdings, valuations and strategy metadata.

### backend/app/backoffice/pms_screen.py  (194 lines)

- constant `PROVISIONAL_POLICY_VERSION` = '1.0.0-provisional'
- `score_pms_strategy(strategy, benchmark_perf, history)` - Calculate score out of 100, star rating (1-5), FH signal, and concise reasons.

### backend/app/backoffice/portfolio_screen.py  (972 lines)

- class `PortfolioPDFError(Exception)`
- `clean_isin(val)`
- `clean_code(val)`
- `detect_plan(name)`
- `detect_option(name)`
- constant `_NORM_DROP` = re.compile('\\b(?:mutual|fund|growth|idcw|dividend|payout|reinvestment|direct|regular|dir|reg|plan|option|bonus|retail|institutional|g|d)\\b|[-/(),.]')
- `normalize_scheme_text(text)` - Normalize fund name for tolerant name matching (handles 'Fund-Reg(G)' style abbreviations).
- `extract_raw_holdings(parsed_cas)` - Extract clean holdings from parsed CAS folios, discarding closed/zero positions.
- constant `_STMT_DATE` = re.compile('(?:Report\\s*as\\s*on|Statement\\s*as\\s*of|As\\s*on\\s*Date|Portfolio\\s*as\\s*on)\\s*[:\\-]?\\s*([0-9]{1,2}[-/][A-Za-z0-9]+[-/][0-9]{2,4})', re.I)
- `_num(v)`
- `_col_field(header)` - Map a spreadsheet header cell to a holding field.
- `extract_from_rows(rows)` - Spreadsheet / CSV rows -> holdings, locating the header row and mapping columns by their titles.
- constant `_TOK_NUM` = re.compile('^[₹(]?-?\\d[\\d,]*(?:\\.\\d+)?%?\\)?$')
- constant `_FOLIO` = re.compile('^(?=[A-Za-z0-9/\\-]*\\d)[A-Za-z0-9]+[/\\-][A-Za-z0-9/\\-]+$|^\\d{6,}$')
- constant `_NOISE_NAME` = re.compile('(?i)\\b(grand\\s+total|sub\\s*total|total|invested|disclaimer|folio|summary)\\b')
- constant `_CONT` = re.compile('(?i)^(?:[-–(]|reg\\b|dir\\b|direct|regular|plan|fund|growth|idcw|dividend|option|\\(?g\\)|\\(?d\\))')
- constant `_DATE_ANY` = re.compile('\\b\\d{1,2}[ \\-/][A-Za-z]{3}[ \\-/]\\d{4}\\b|\\b\\d{1,2}[-/]\\d{1,2}[-/]\\d{4}\\b')
- `_val(tok)`
- `_units_nav_value(nums)` - Find (units, nav, value) with units * nav ~= value. Header-free and order-free, so it identifies the columns of any statement layout, and a line that has no such triple (disclaimer, total, address) is not a holding.
- `extract_from_layout_text(text)` - Any text layout (PDF layout text, Word/HTML tables, OCR, pasted rows) -> holdings.
- `read_table_rows(name, data)` - Excel (.xlsx/.xlsm/.xls) and CSV/TSV -> one row list per sheet. None when the file is not tabular.
- `extract_universal_from_text(full_text)` - Universal extractor: identifies mutual fund holdings and valuation figures from any text statement.
- `parse_portfolio_pdf_bytes(pdf_bytes, password, filename)` - Parse a client statement in memory. Any file type: PDF (CAS or distributor report, OCR for scans), Excel, CSV, Word, HTML, image, plain text. Type is sniffed from content, not the extension. shortcut: password applies to PDFs only (encrypted Excel/Word are rejected), add msoffcrypto if clients send them.
- `_parse_pdf(pdf_bytes, password)`
- `get_benchmark_for_fund(matched_row, raw_name)` - Return logically correct SEBI category benchmark TRI for a given holding.
- `match_and_screen_portfolio(holdings, frame, statement_date)` - Match extracted holdings against the scored screener frame and compile screening signals.
- `score_single_scheme_resolution(code, raw_name, statement_value, total_value, frame)` - Helper to re-score a holding when staff manually assigns a canonical scheme.

### backend/app/backoffice/providers/advisorkhoj.py  (202 lines)

- constant `ADVISORKHOJ_BASE_URL` = 'https://www.advisorkhoj.com'
- constant `ROBOTS_TXT_URL` = 'https://www.advisorkhoj.com/robots.txt'
- constant `ADVISORKHOJ_UA` = 'FundHorizon-Backoffice/1.0 (internal-research)'
- constant `_QUARTILE_RE` = re.compile('(?:Quartile\\s*(?:Rank(?:ing)?)?|Category\\s*Quartile)[^0-9]*([1-4])', re.IGNORECASE)
- class `AdvisorkhojProvider(BaseProvider)` - Fetches public quartile information from Advisorkhoj under robots.txt policy.
    - `.capabilities()`
    - `.check_robots_allowed(path)` - Check if path is allowed under Advisorkhoj robots.txt.
    - `.fetch()` - Fetch general status and category rankings if reachable.
    - `.parse_quartile_from_html(html)` - Extract category quartile 1..4 from HTML string if present.
- constant `QUARTILE_PATH` = '/mutual-funds-research/quartile-ranking'
- constant `ANNUAL_PATH` = '/mutual-funds-research/quartile-ranking-annual-returns'
- constant `QUARTILE_PERIODS` = ('1y', '2y', '3y', '4y', '5y', '10y')
- constant `QUARTILE_PLANS` = ('Direct', 'Regular')
- constant `_QUARTILE_TTL` = 24 * 3600
- `fetch_quartile_table(category, period, plan, client, path)` - Quartile-ranking table for one category/period/plan, parsed from the public page (server-rendered, 24h cache).
- `fetch_quartile_annual(category, plan, client)` - Calendar-year quartile table (2016..YTD) for one category/plan; same shape and cache as ``fetch_quartile_table``.

### backend/app/backoffice/providers/amfi.py  (249 lines)

- constant `AMFI_URL` = 'https://portal.amfiindia.com/spages/NAVAll.txt'
- `parse_amfi_date(raw_date)` - Parse AMFI date formats (e.g. 09-Oct-2026, 09-10-2026, 2026-10-09) to YYYY-MM-DD.
- constant `_MISSING_TOKENS` = {'', '-', '--', 'na', 'n.a.', 'n/a', 'nil', 'null', 'none'}
- `_clean_isin(raw)`
- `_cell(indices, row, key)`
- `classify_plan_option(scheme_name, plan_raw, option_raw)` - Derive Direct/Regular and Growth/IDCW/Bonus from AMFI plan/option columns or the scheme name.
- class `AmfiProvider(BaseProvider)` - AMFI bulk NAV file collector.
    - `.capabilities()`
    - `.fetch(cursor)`
    - `.parse_content(text_content)` - Parse raw AMFI NAVAll.txt content into normalized observations.

### backend/app/backoffice/providers/amfi_ter.py  (104 lines)

- constant `TER_URL` = 'https://www.amfiindia.com/api/populate-te-rdata-revised'
- constant `TER_HEADERS` = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/124.0 Safari/537.36', 'Referer': 'https://www.amfiindia.com/ter-of-mf-schemes', 'Accept': 'application/json'}
- constant `PAGE_SIZE` = 100
- `base_key(scheme_name)` - Normalized scheme identity shared by NAV names and TER names (drops the ' - Direct Plan - Growth' tail).
- `_ter(value)`
- `_get_page(client, month, page)`
- `fetch_month(month, workers, budget_seconds)` - Latest TER per scheme for ``month`` (``MM-YYYY``). Empty list if the month has no data.
- `fetch_latest()` - Try the current month, then the previous one (the new month's data appears on its first day).

### backend/app/backoffice/providers/apmi.py  (487 lines)

- constant `BASE` = 'https://www.apmiindia.org/apmi/welcomeiaperformance.htm'
- constant `PAGE_URL` = f'{BASE}?action=PMSmenu'
- constant `REPORT_URL` = f'{BASE}?action=loadIAReport'
- constant `UA` = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
- constant `STRATEGY_TYPES` = ('Equity', 'Debt', 'Hybrid', 'Multi Asset')
- constant `SERVICE_TYPES` = {'D': 'Discretionary', 'N': 'Non-Discretionary'}
- constant `RETURN_COLUMNS` = ('1m', '3m', '6m', '9m', '1y', '2y', '3y', '4y', '5y', 'since_inception')
- constant `_ROW_RE` = re.compile('<tr[^>]*>(.*?)</tr>', re.S)
- constant `_TD_RE` = re.compile('<td[^>]*>(.*?)</td>', re.S)
- constant `_TAG_RE` = re.compile('<[^>]+>')
- constant `_COMMENT_RE` = re.compile('<!--.*?-->', re.S)
- constant `_IAID_RE` = re.compile('IAID=(\\d+)')
- constant `_SELECT_RE` = re.compile('<select[^>]*id="pmsProvideName".*?</select>', re.S)
- constant `_OPTION_RE` = re.compile('<option[^>]*value="(\\d+)"[^>]*>(.*?)</option>', re.S)
- class `ApmiSnapshot()`
- `_text(fragment)`
- constant `_MISSING_NUM` = {'', '-', '--', 'na', 'n.a.', 'n/a', 'nil', '*'}
- `_num(raw)`
- `parse_providers(page_html)` - Every provider in APMI's dropdown: ``[{apmi_id, name}]``.
- `parse_report(report_html, strategy_type, service_code)` - Parse one ``loadIAReport`` response into strategy rows. Rows that do not look like data rows are skipped.
- `month_end(year, month)`
- `candidate_months(now, count)` - Most recent completed month-ends first (APMI publishes with a lag, so older ones are fallbacks).
- `_post_report(client, as_on, strategy_type, service, provider_ids)`
- `fetch_snapshot(months)` - Fetch the full industry snapshot for the newest month that has data. None if APMI is unreachable/empty.
- constant `INSIGHT_URL` = 'https://www.apmiindia.org/apmi/IaInsight.htm'
- constant `_SCRIPT_STYLE_RE` = re.compile('<script.*?</script>|<style.*?</style>|<!--.*?-->', re.S)
- constant `_MOJIBAKE` = (('Ã?Â¢??', '’'), ('â€™', '’'), ('â€œ', '“'), ('â€\x9d', '”'), ('â€“', '–'))
- constant `_KNOWN_HEADERS` = {'investment approach details', 'pms provider name', 'benchmark', 'strategy name', 'product name', 'date of inception', 'age', 'min. inv. amount', 'min. inv amount', 'fixed fees structure', 'variable fees structure', 'exit load', 'purpose', 'fund manager details', 'work exp.', 'email id', 'mobile no', 'details', '1 month turnover', '1 year turnover', 'turnover details'}
- `_clean_text(value, preserve_lines)`
- `_tokens(page_html)`
- `_after(tokens, label, start)` - Value token following ``label`` (exact match), plus the label's index. Never consumes a known header.
- `_is_corrupt_fee_value(val)`
- `_na(value, preserve_lines)`
- `enrich_strategy_fees(detail, ia_id)` - Sanitize shifted/corrupt fee labels and enrich missing fee disclosures from curated records.
- `parse_strategy_detail(page_html)` - Facts shown on an APMI strategy page. Personal contact details of fund managers are deliberately not kept.
- `fetch_strategy_detail(ia_id)` - Fetch and parse one strategy page. Raises ``httpx.HTTPError`` on network problems; None if unparseable.

### backend/app/backoffice/providers/base.py  (94 lines)

- constant `DEFAULT_TIMEOUT` = 15.0
- constant `MAX_RESPONSE_BYTES` = 25 * 1024 * 1024
- class `ProviderCapabilities()`
- class `NormalizedObservation()`
- class `FetchResult()`
- class `BaseProvider(ABC)` - Abstract base class for all backoffice data providers.
    - `.capabilities()`
    - `.fetch(cursor)`
    - `._http_get_with_retry(url, headers, max_retries)` - GET with bounded retries for transient HTTP errors.

### backend/app/backoffice/providers/cboe.py  (119 lines)

- constant `CBOE_VIX_URL` = 'https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv'
- `parse_cboe_date(raw_date)` - Parse MM/DD/YYYY or YYYY-MM-DD date.
- class `CboeProvider(BaseProvider)` - Cboe VIX index collector.
    - `.capabilities()`
    - `.fetch(cursor)`
    - `.parse_csv(csv_content, max_recent_rows)`

### backend/app/backoffice/providers/ecb.py  (194 lines)

- constant `ECB_URL` = 'https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml'
- constant `ECB_HIST_URL` = 'https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist-90d.xml'
- `compute_cross_rates(raw_rates_per_eur)` - Compute the 4 canonical FX reference rates using verified ECB conversion formulas.
- class `EcbProvider(BaseProvider)` - ECB reference rates collector.
    - `.capabilities()`
    - `.fetch(cursor)` - Fetch the last ~90 business days so series history is available, not just today's fixing.
    - `.parse_history_xml(xml_content)` - Parse an ECB multi-day feed: one dated Cube per day, each holding that day's currency rates.
    - `.parse_xml(xml_content)`

### backend/app/backoffice/providers/factsheets.py  (301 lines)

- constant `UA` = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'
- constant `MONTHS` = {name.lower(): i for i, name in enumerate(calendar.month_name) if name}
- constant `_PERIOD_RE` = re.compile('(january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sept|sep|oct|nov|dec)[\\W_]*(20\\d\\d)', re.I)
- class `Source()`
- class `Found()`
- `recent_months(count, now)`
- `_fmt(url, y, m)`
- `_is_pdf(r)`
- `_probe(client, url)` - GET headers only (stream, no body); some hosts reject HEAD.
- `discover_templates(client, src, months)`
- constant `_NUMERIC_PERIOD_RE` = re.compile('(?<!\\d)(20\\d\\d)[-_](0[1-9]|1[0-2])(?!\\d)')
- `period_from_name(name)`
- constant `_MON` = '(january|february|march|april|may|june|july|august|september|october|november|december|sept|jan|feb|mar|apr|jun|jul|aug|sep|oct|nov|dec)'
- constant `_PERIOD_TEXT_RES` = (re.compile(_MON + "[\\W_]*'?(20\\d\\d)", re.I), re.compile(_MON + '[\\W_]+\\d{1,2}(?:st|nd|rd|th)?[\\W_]+(20\\d\\d)', re.I), re.compile(_MON + "[\\W_]*'?(\\d\\d)(?![\\W_]*\\d)", re.I))
- constant `FACTSHEET_LINK_RE` = re.compile('fact[-_ ]?sheet|fachsheet|fund[-_ ]?facts', re.I)
- `period_from_text(text, latest)` - YYYY-MM from a filename or link label; accepts 2-digit years ("Sept26") but never a future month ("Mar 31").
- `discover_listing(client, src)`
- `discover_links_file(src, data)` - Links the CI browser scraper recorded from the publisher's own page.
- `discover_fixed(client, src, archive_dir, already)` - Archive the current version of an overwritten-in-place factsheet when its Last-Modified is new.
- `new_client()`

### backend/app/backoffice/providers/fred.py  (154 lines)

- constant `FRED_API_BASE` = 'https://api.stlouisfed.org/fred/series/observations'
- constant `FRED_SERIES_MAP` = {'DGS10': ('YIELD:US:10Y', 'percent'), 'DGS2': ('YIELD:US:2Y', 'percent'), 'DGS30': ('YIELD:US:30Y', 'percent'), 'DTWEXBGS': ('MACRO:US:BROAD_USD', 'index_pts'), 'INDIRLTLT01STM': ('YIELD:IN:10Y', 'percent'), 'INDIR3TIB01STM': ('YIELD:IN:3M', 'percent')}
- constant `FRED_REFRESH_SERIES` = ('DTWEXBGS', 'INDIRLTLT01STM', 'INDIR3TIB01STM')
- constant `MONTHLY_SERIES` = {'INDIRLTLT01STM', 'INDIR3TIB01STM'}
- class `FredProvider(BaseProvider)` - FRED macroeconomic & treasury yield provider.
    - `.capabilities()`
    - `.fetch(cursor)`
    - `.fetch_all()` - Fetch every series in ``FRED_REFRESH_SERIES``; succeeds if at least one series returns data.
    - `.fetch_series(series_id, limit)`

### backend/app/backoffice/providers/india_yields.py  (135 lines)

- constant `TE_INDIA_URL` = 'https://tradingeconomics.com/india/government-bond-yield'
- constant `BROWSER_UA` = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
- constant `SYMBOL_TENORS` = {'GIND3M': '3M', 'GIND6M': '6M', 'GIND1Y': '1Y', 'GIND2Y': '2Y', 'GIND3Y': '3Y', 'GIND5Y': '5Y', 'GIND7Y': '7Y', 'GIND10YR': '10Y', 'GIND30Y': '30Y'}
- constant `_ROW_RE` = re.compile('<tr[^>]*data-symbol="(?P<sym>[A-Z0-9]+):IND"[^>]*>(?P<body>.*?)</tr>', re.S)
- constant `_PRICE_RE` = re.compile('<td[^>]*id="p"[^>]*>\\s*(?P<v>[\\d.,]+)\\s*</td>', re.S)
- constant `_DATE_RE` = re.compile('<td[^>]*id="date"[^>]*>\\s*(?P<d>[A-Za-z]{3}/\\d{1,2})\\s*</td>', re.S)
- `_resolve_date(label, today)` - Turn TE's year-less ``Oct/13`` label into an ISO date, rolling back a year if it would be in the future.
- constant `SYMBOL_INDEXES` = {'SENSEX': 'INDEX:IN:SENSEX'}
- class `IndiaYieldsProvider(BaseProvider)`
    - `.capabilities()`
    - `.fetch(cursor)`
    - `.parse_html(html, today)`

### backend/app/backoffice/providers/manual.py  (233 lines)

- `sanitize_cell(value)` - Sanitize string values to defend against spreadsheet formula injection.
- `get_template_csv(import_type)` - Generate CSV string for the requested template.
- class `ManualImportValidator()` - Validates raw CSV content against target schema and prepares preview.
    - `.preview(import_type, csv_content, max_preview_rows)`
    - `._validate_row(import_type, row)`

### backend/app/backoffice/providers/mfapi.py  (127 lines)

- constant `BASE_URL` = 'https://api.mfapi.in/mf'
- `parse_mfapi_date(raw_date)` - Parse DD-MM-YYYY format to YYYY-MM-DD.
- class `MfapiProvider(BaseProvider)` - MFapi historical NAV collector and divergence checker.
    - `.capabilities()`
    - `.fetch(cursor)`
    - `.fetch_scheme(scheme_code, latest_only)` - Fetch scheme details and NAV history.
    - `.parse_json(scheme_code, data)`
    - `.check_divergence(amfi_nav, amfi_date, mfapi_nav, mfapi_date, tolerance_pct)` - Compare AMFI official NAV with MFapi observation for overlapping date.

### backend/app/backoffice/providers/nse.py  (248 lines)

- constant `NSE_HOME` = 'https://www.nseindia.com/'
- constant `NSE_UA` = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
- constant `SESSION_TTL_SECONDS` = 600.0
- constant `IST` = ZoneInfo('Asia/Kolkata')
- constant `NSE_DERIVATIVE_UNDERLYINGS` = {'NIFTY', 'BANKNIFTY', 'FINNIFTY', 'MIDCPNIFTY'}
- class `NseError(RuntimeError)` - Raised when NSE cannot be reached or returns an unusable payload.
- `_num(value)`
- `parse_nse_date(raw)` - Parse NSE date strings (``12-Oct-2026``, ``13-Oct-2026 13:42``, ``13-10-2026``) to ``YYYY-MM-DD``.
- `parse_nse_timestamp(raw)` - Parse ``13-Oct-2026 13:42:05`` style timestamps to ISO 8601 (no timezone; exchange local time).
- class `NseClient()` - Thread-safe NSE JSON client with a cached warmed cookie session.
    - `._session()`
    - `.get_json(path, params, referer)`
    - `.fetch_indices()` - Return ``{"as_of": date, "indices": {name: {last, previous_close, pct_change}}}``.
    - `.fetch_fii_dii()` - Latest session FII/FPI and DII cash-market activity in INR crore.
    - `.fetch_option_chain(symbol, expiry)` - Live index option chain for the requested (or nearest populated) expiry.
- constant `_NSE` = NseClient()
- `get_nse_client()`

### backend/app/backoffice/providers/rss.py  (127 lines)

- constant `UA` = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/124.0 Safari/537.36'
- constant `_TAG_RE` = re.compile('<[^>]+>')
- constant `_WS_RE` = re.compile('\\s+')
- constant `MAX_SUMMARY` = 300
- `clean_text(raw, limit)` - Strip markup/entities so feed text can be rendered as plain text.
- `safe_link(url)`
- `_parse_date(raw)`
- `_local(tag)`
- `parse_feed(xml_text, feed)` - Parse RSS 2.0 or Atom into normalized items. Malformed XML yields an empty list.
- `fetch_feed(feed, client)`
- `fetch_all(feeds)` - Fetch every feed concurrently. Returns (items, {feed_id: error}).

### backend/app/backoffice/providers/treasury.py  (99 lines)

- constant `TREASURY_URL` = 'https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/{year}/all?type=daily_treasury_yield_curve&field_tdr_date_value={year}&page&_format=csv'
- constant `TENOR_COLUMNS` = {'1 Mo': '1M', '2 Mo': '2M', '3 Mo': '3M', '4 Mo': '4M', '6 Mo': '6M', '1 Yr': '1Y', '2 Yr': '2Y', '3 Yr': '3Y', '5 Yr': '5Y', '7 Yr': '7Y', '10 Yr': '10Y', '20 Yr': '20Y', '30 Yr': '30Y'}
- class `TreasuryProvider(BaseProvider)`
    - `.capabilities()`
    - `.fetch(cursor)`
    - `.parse_csv(csv_content)`

### backend/app/backoffice/repository.py  (2059 lines)

- constant `_LIVE_TABLES_SQL` = "\nCREATE TABLE IF NOT EXISTS factsheets (\n id INTEGER PRIMARY KEY AUTOINCREMENT,\n source_key TEXT NOT NULL,\n period TEXT NOT NULL,\n title TEXT NOT NULL,\n url TEXT NOT NULL,\n size_bytes INTEGER,\n sha256 TEXT,\n archived_path TEXT,\n first_seen_at TEXT NOT NULL,\n verified_at TEXT NOT NULL,\n UNIQUE (source_key, period)\n);\nCREATE INDEX IF NOT EXISTS ix_factsheets_source ON factsheets(sourc ...
- `_utcnow()`
- `_new_id()`
- class `BackofficeRepository()` - Repository handling all backoffice queries and transactions.
    - `._conn()`
    - `.list_sources()`
    - `.get_source(source_id)`
    - `.update_source_health(source_id, status, error_message, success)`
    - `.upsert_observations(observations)`
    - `.get_latest_observation(instrument_id)`
    - `.get_previous_observation(instrument_id, before)`
    - `.get_observations_series(instrument_id, start_date, end_date, limit)`
    - `.list_instruments(asset_class)`
    - `.save_option_snapshot(snapshot, contracts)`
    - `.get_latest_option_snapshot(underlying)`
    - `.upsert_flows(flow_records)`
    - `.replace_flows(flow_records)` - Idempotent flow upsert keyed on (report_date, category, segment) in a single transaction.
    - `.has_flow_for_date(report_date)` - Check if both FII and DII rows exist for given report_date.
    - `.list_flows(start_date, end_date, limit)`
    - `.prune_option_snapshots(underlying, keep)` - Keep only the newest ``keep`` snapshots per underlying so live polling cannot grow the DB unbounded.
    - `.option_snapshot_age_seconds(underlying)` - Seconds since the newest snapshot was fetched, or None when none exists.
    - `.replace_mf_schemes(schemes)`
    - `.mf_ter_by_code()` - scheme_code -> net expense ratio % (plan-specific) for every scheme with a TER on file.
    - `.screening_consistency_map()` - MF Research V2: {scheme_code: consistency dict} from the nightly screening refresh. The metrics live inside mf_screening_metrics' provenance_json (no schema change, so existing databases need no migration); rows from before the V2 refresh simply have no entry and callers fall back to the live-NAV computation with a reason.
    - `.upsert_benchmark_nav(instrument_id, points)` - MF Research V2: store a TRI series in mf_benchmark_nav (date, value). Replaces the instrument's rows in one transaction; a failure writes nothing, so a half-downloaded series can never replace a good one.
    - `.benchmark_series(instrument_id)` - MF Research V2: stored TRI points for one instrument, oldest first.
    - `.benchmark_nav_count()` - MF Research V2: total stored TRI points (0 until the first ingest).
    - `.get_mf_schemes_by_codes(codes)`
    - `.get_pms_apmi_by_ia_id(ia_id, as_on)`
    - `.list_pms_apmi_history(provider, strategy_name)`
    - `._mf_where(search, amc, category, plan, codes)`
    - `.search_mf_schemes(search, amc, category, limit, offset, plan, codes)`
    - `.count_mf_schemes(search, amc, category, plan, codes)`
    - `.mf_scheme_facets()`
    - `.mf_identical_nav_pairs(limit)` - Growth/IDCW pairs (same base_key + plan) whose latest NAVs are identical.
    - `.replace_mf_ter(rows)`
    - `.replace_pms_universe(as_on, providers, strategies)` - Replace the provider list and that month's strategy rows (older months are kept as history).
    - `.pms_as_on_months()`
    - `.upsert_factsheet(source_key, f)` - Insert a newly seen factsheet (True) or just refresh verified_at on a known one (False).
    - `.get_mf_scheme_amc(scheme_code)`
    - `.factsheet_periods(source_key)`
    - `.list_factsheets(source_key)`
    - `.get_factsheet(factsheet_id)`
    - `.latest_pms_as_on()` - Newest month with a usable universe. A month holding under half the strategies of the largest recent month is a partial APMI ingest (it once hid ~1,850 strategies behind a single row), so it is skipped until it fills up.
    - `.list_pms_cached_benchmarks()` - ia_id -> benchmark name from cached APMI strategy pages (only where a source name exists).
    - `.list_pms_cached_managers()` - ia_id -> fund manager / principal officer from cached APMI strategy pages.
    - `.list_pms_cached_inceptions()` - ia_id -> inception date from cached APMI strategy pages.
    - `.list_pms_universe_strategies(as_on)`
    - `.list_pms_providers(as_on)` - Every APMI provider with strategy count and total AUM for ``as_on`` (zero when it reported nothing).
    - `.get_pms_strategy_detail_cache(ia_id)` - Cached APMI strategy-page facts and their age in seconds.
    - `.put_pms_strategy_detail_cache(ia_id, detail)`
    - `.list_pms_strategy_history(ia_id)` - Every stored monthly row for a strategy, newest first.
    - `.list_provider_strategies(provider, as_on, exclude_ia_id)`
    - `.upsert_news(items, keep)`
    - `.list_news(limit, category, source_id)`
    - `.list_pms_strategies(provider)`
    - `.mf_inputs_stamp()` - Cheap fingerprint of the manager and TER tables that feed the scored screener frame, so a cached frame notices edits.
    - `.list_mf_managers()`
    - `.upsert_mf_managers(managers)`
    - `.update_mf_manager_start(updates)`
    - `.list_external_quartiles(window_years)`
    - `.upsert_mf_quartiles(quartiles)`
    - `.upsert_pms_strategies(strategies)`
    - `.list_pms_accounts()`
    - `.get_pms_account_tracker(account_id)`
    - `.add_portfolio_positions(positions)`
    - `.add_portfolio_cashflows(flows)`
    - `.list_watchlists(staff_id)`
    - `.add_watchlist_item(staff_id, name, item_type, item_id)`
    - `.delete_watchlist_item(item_id, staff_id)`
    - `.list_mf_research_shortlist(staff_id)`
    - `.add_mf_research_shortlist(staff_id, scheme_code, reason)`
    - `.remove_mf_research_shortlist(staff_id, scheme_code)`
    - `.list_equity_baskets(staff_id)`
    - `.create_equity_basket(staff_id, name, symbols)` - None when the staff member already has a basket with this name.
    - `.rename_equity_basket(staff_id, basket_id, name)` - 'ok', 'missing' (not this staff member's) or 'dup' (name already used).
    - `.set_equity_basket_symbols(staff_id, basket_id, symbols)`
    - `.set_equity_holding(staff_id, basket_id, symbol, qty, buy_price)` - False when the basket is not this staff member's or does not contain the symbol.
    - `.seed_equity_basket_once(staff_id, name_prefix, holdings)` - One-off backfill: fill the staff member's basket named <prefix>* with these holdings, once per basket.
    - `.delete_equity_basket(staff_id, basket_id)`
    - `.list_mf_watchlists(staff_id)`
    - `.create_mf_watchlist(staff_id, name)` - None when the staff member already has a list with this name.
    - `.delete_mf_watchlist(staff_id, watchlist_id)`
    - `.mf_watchlist_codes(staff_id, watchlist_id)` - Scheme codes of one of the staff member's lists; None when it is not theirs.
    - `.set_mf_watchlist_item(staff_id, watchlist_id, scheme_code, present)`
    - `.list_research_notes(entity_type, entity_id)`
    - `.add_research_note(staff_id, entity_type, entity_id, title, content, tags)`
    - `.list_staff()`
    - `.add_filing(form_title, form_url, household_id, client_name, folio, staff_id, staff_name, pdf)`
    - `.list_filings(limit)`
    - `.get_filing(filing_id)`
    - `.get_filing_pdf(filing_id)`
    - `.email_opted_out(customer_id)`
    - `.set_email_optout(customer_id, opted_out, source)`
    - `.set_filing_status(filing_id, status)`
    - `.log_audit(staff_id, action, target_type, target_id, details, ip_address)`
    - `.list_audit_events(limit)`
    - `.upsert_briefing(brief_date, payload, version)` - Idempotent upsert keyed by ``brief_date`` (one row per IST date).
    - `._briefing_row(row)`
    - `.get_briefing_by_date(brief_date)`
    - `.get_latest_briefing()`
    - `.list_briefing_dates(limit)`
    - `.list_scheme_navs(plan)` - Latest NAV per scheme, optionally restricted to one plan.
    - `.list_mf_ter()`
    - `.list_screening_quartiles()`

### backend/app/backoffice/schemas.py  (73 lines)

- constant `T` = TypeVar('T')
- class `MarketResponseEnvelope(BaseModel, Generic[T])` - Standardized response envelope for shared market and backoffice data.
    - field `data`: T
    - field `source_ids`: list[str]
    - field `as_of`: str | None
    - field `published_at`: str | None
    - field `fetched_at`: str | None
    - field `frequency`: str
    - field `availability`: str
    - field `freshness`: str
    - field `quality_flags`: str
    - field `coverage`: str | None
    - field `method_version`: str
    - field `usd_shock_pct`: float
    - field `us_yield_shock_bps`: float
    - field `oil_shock_pct`: float
    - field `modified_duration`: float
- class `WatchlistCreateRequest(BaseModel)`
    - field `name`: str
    - field `item_type`: str
    - field `item_id`: str
- class `ImportPreviewRequest(BaseModel)`
    - field `import_type`: str
    - field `filename`: str
    - field `csv_content`: str
- class `ImportCommitRequest(BaseModel)`
    - field `import_type`: str
    - field `filename`: str
    - field `csv_content`: str
- class `StaffMemberCreateRequest(BaseModel)`
    - field `email`: str
    - field `name`: str
    - field `mobile`: str
    - field `role`: str
    - field `password`: str | None
    - field `temp_password`: bool
    - field `pages`: list[str] | None
- class `StaffMemberUpdateRequest(BaseModel)`
    - field `role`: str | None
    - field `status`: str | None
    - field `pages`: list[str] | None
    - field `reset_password`: bool
- class `ScreeningRunRequest(BaseModel)`
    - field `preset_id`: str | None
    - field `filters`: dict[str, Any]
- class `ScreeningPresetCreateRequest(BaseModel)`
    - field `name`: str
    - field `filters`: dict[str, Any]

### backend/app/backoffice/screening/__init__.py  (6 lines)

Purpose: Fund Screening backoffice package.


### backend/app/backoffice/screening/funnel.py  (281 lines)

- constant `IMPORTED_FIELDS` = {'manager_name', 'manager_tenure_years', 'tenure_ratio', 'expense_ratio', 'cat_median_ter'}
- constant `DEFAULT_WEIGHTS` = {'sharpe': 1.0, 'sortino': 1.0, 'capture_spread': 1.0, 'roll_consistency': 1.0}
- `_missing(r, fields)`
- `_z(vals)` - Z-score; missing values and zero-variance sets score 0.
- constant `CORE_METRICS` = ('sharpe', 'sortino', 'up_capture', 'down_capture')
- `_score(rows, weights)` - Score rows, z-scored within each category. Rows missing a core metric get no score and sort last.
- `apply_funnel(rows, filters, cat_median_ters, weights)` - Execute sequential 5-stage screening funnel.

### backend/app/backoffice/screening/jobs.py  (428 lines)

- `with_live_tail(s, last_nav_date, today)` - nav_monthly labels the running month with its month-end date, so a fund's freshest NAV sits in the future.
- constant `COVERAGE_MIN_HISTORY` = {'ret_1y': 1.05, 'cagr_3y': 3.1, 'cagr_5y': 5.1, 'cagr_si': 1.05, 'sharpe': 3.1, 'sortino': 3.1, 'up_capture': 3.1, 'down_capture': 3.1, 'quartile_2y': 3.1}
- constant `COVERAGE_FLOOR` = 0.9
- `check_coverage(rows, equity_cats)` - Log per-field coverage over equity schemes with enough history; raise if any field is under the floor.
- `seed_managers(repo)` - Fill mf_managers from every compliant source (seed, cached pulls, AMFI snapshot, plan siblings); never overwrites existing rows.
- `refresh_screening(repo)` - Execute complete screening metrics rebuild for S0 universe.

### backend/app/backoffice/screening/quartiles.py  (57 lines)

- `rank_to_quartile(rank, n)` - Map a 1-based rank (ties averaged) to quartile 1..4.
- `compute_category_quartiles(scheme_returns, min_peers)` - Rank schemes descending by return and compute quartiles 1..4.
- `resolve_quartile_cascade(scheme_code, computed_q, external_q, external_source)` - Quartile cascade: external (Advisorkhoj / manual) -> computed -> unavailable.

### backend/app/backoffice/screening/ratios.py  (159 lines)

- `compute_consistency_metrics(fund_monthly_nav, median_monthly_returns, peer_cal_by_year, scheme_code)` - MF Research V2 precompute: rolling-win, calendar-win/top-quartile, downside deviation and SIP CAGR vs the category median, from the NAV series the nightly refresh already holds in memory. Delegates to the single implementation in mf_research_v2 so the refresh, the detail fallback and the tests can never drift apart.
- `rolling_consistency(fund, bench)` - Share of rolling 1Y windows (monthly step, last 5Y) where the fund beat the benchmark.
- `compute_scheme_metrics(scheme_code, fund_nav, cat, amc, scheme_name, bench_nav, rf, manager_info, expense_ratio, first_nav_date, cat_medians_dict, benchmark_source, rf_source)` - Compute full metrics row for mf_screening_metrics table.

### backend/app/backoffice/screening/service.py  (491 lines)

- `_utcnow()`
- `normalise_research_filters(filters)` - Translate a research-page preset's filter shape to funnel shape.
- `_new_id()`
- class `ScreeningService()` - Orchestrates screening queries, funnel runs, and export generation.
    - `._default_filters(**over)` - Funnel defaults straight from screening.yaml, so UI, presets and API agree.
    - `._builtin_presets()` - Preset = yaml defaults overlaid with the preset's own settings (bounds merged per metric).
    - `.get_screening_metrics(cat, amc, q_search, columns, as_of)` - Fetch precomputed metrics from mf_screening_metrics table with facets.
    - `.run_screening(staff_id, preset_id, filters)` - Execute screening funnel on S0 universe and attach PMS matches.
    - `.get_screening_run(run_id, staff_id)` - Fetch saved screening run details.
    - `.get_screening_fund(scheme_code)` - Fetch single scheme row with manager, notes, and PMS matches.
    - `.list_presets(staff_id)` - List presets belonging to staff member.
    - `.save_preset(staff_id, name, filters)` - Create or update a preset.
    - `.delete_preset(staff_id, preset_id)` - Delete a preset scoped to staff member.
    - `.export_csv(staff_id, run_id, include_retain)` - Generate formula-sanitized CSV export for a run.

### backend/app/backoffice/search.py  (222 lines)

- `provider(scope, label)`
- `_hit(scope, type_, id_, title, subtitle, href, external, amc, pms)` - ``amc`` / ``pms`` let the UI show the fund house or PMS firm logo next to the result.
- `_like(q)`
- `_rows(sql, params)`
- `_funds(q)`
- `mutual_funds(q, limit, viewer)`
- `fund_managers(q, limit, viewer)`
- `pms(q, limit, viewer)`
- `amcs(q, limit, viewer)`
- `crm(q, limit, viewer)`
- `news(q, limit, viewer)`
- `official_forms()` - Official CAMS / KFintech (Karvy) forms from data/official_forms.json (rebuilt by scripts/build_official_forms.py).
- `markets(q, limit, viewer)`
- `forms(q, limit, viewer)`
- `scopes()`
- `run(q, scope, viewer)`
- constant `_SERIES` = 'numeric time series, reached through its parent record'
- constant `_SYSTEM` = 'system / operational log, not business data'
- constant `_CRM_CHILD` = 'child record, reached from the household / contact record page'

### backend/app/backoffice/service.py  (510 lines)

- constant `_CACHE_TTL_SECONDS` = 60.0
- constant `_OPTION_TTL_SECONDS` = 120.0
- constant `_OPTION_FAILURE_BACKOFF_SECONDS` = 60.0
- constant `_OPTION_LOCK` = threading.Lock()
- constant `_OVERVIEW_SERIES` = ('FX:USDINR', 'FX:EURINR', 'FX:GBPINR', 'FX:JPYINR', 'VOL:US:VIX', 'VOL:IN:INDIAVIX', 'YIELD:US:10Y', 'YIELD:US:2Y', 'YIELD:IN:10Y', 'YIELD:IN:2Y')
- class `BackofficeService()`
    - `._series_meta()`
    - `._latest(instrument_ids)` - Latest numeric observation per instrument plus the newest observed_at among them.
    - `._same_period(a, b, max_gap_days)` - True when both series have observations within ``max_gap_days`` of each other.
    - `._paired_latest(a, b, window_days)` - Latest date on which BOTH series have an observation, as (value_a, value_b, date).
    - `.get_market_overview()` - Aggregate shared market overview from live-collected observations (no static fallbacks).
    - `._refresh_option_chain(underlying, expiry)` - Fetch a live NSE chain into storage. Returns an error message on failure, else None.
    - `.get_derivatives_board(underlying, expiry)`
    - `.get_yields_board()`
    - `.commit_manual_import(import_type, filename, csv_content, staff_id)` - Validate and atomically commit manual import rows into the repository.
    - `.get_research_briefing(date)` - Stored daily briefing (read-only). Returns the payload dict, or None when absent.

### backend/app/backoffice/trade/__init__.py  (10 lines)

Purpose: Fund Horizon Trade desk — NSE cash day-trading toolkit (paper by default).


### backend/app/backoffice/trade/alerts.py  (75 lines)

Purpose: Price / time alerts for NSE cash (rings once per day unless rearmed).

- `evaluate_alerts(rules, prices, now, fired)` - rules: [{id, type, symbol?, price?, pct?, time?, before_close?, rearm?}]

### backend/app/backoffice/trade/broker.py  (223 lines)

Purpose: Paper order tickets: risk PASS + explicit yes + fill simulation. No live broker.

- constant `YES_WORDS` = {'yes', 'y', 'yeah', 'yep'}
- constant `BATCH_WORDS` = {'all', 'everything', 'batch', 'both', 'them'}
- constant `DOUBT_WORDS` = {'if', 'unless', 'but', 'maybe', 'perhaps', 'might', 'should'}
- `plain_parts(order)`
- `plain(order)`
- `amount_numbers(order)`
- `parse_yes(reply, order, batch_symbols)`
- `risk_verdict(risk, fp, today)`
- `status_of(order, risk, state, today)`
- `ticket_view(orders, risk, state, today)`
- `approve(orders, index, reply, risk, state, today)`
- `apply_fill(portfolio, symbol, side, qty, price)` - Mutate a copy of the paper portfolio.
- `fill(orders, index, state, portfolio, price, today)` - Paper-fill an approved order (entry at plan/limit price).

### backend/app/backoffice/trade/budget.py  (225 lines)

Purpose: Position sizing in INR for one day-trade bracket.

- constant `EPS` = 1e-09
- constant `SETUP_WORDS` = {'orb': 'opening-range breakout', 'flag': 'flag', 'bounce': 'oversold bounce'}
- `_f(x)`
- `round_cent(x)`
- `shares_for(inr, per_share)`
- `_price(x)`
- `size_trade(plan, cfg, budget, limit, price, cash, today)`
- `bracket_order(s)`

### backend/app/backoffice/trade/entry.py  (226 lines)

Purpose: Entry timer: first completed bar close above ORB high or a level.

- `_r2(x)`
- `evaluate(symbol, bars, now, setup, or_minutes, level, min_volume_x, cfg)` - bars: list of {t|start, o,h,l,c,v} for ONE session, oldest first. t may be unix UTC seconds or an IST datetime / ISO string.
- `entry_doc(res)`

### backend/app/backoffice/trade/exit_plan.py  (187 lines)

Purpose: Exit planner: stop and target before entry (INR).

- `parse_stop(text)`
- `parse_target(text)`
- `compute(entry, stop_rule, stop_param, target_rule, target_param, or_high, or_low, atr_value, atr_bars)`
- `build_plan(symbol, entry, date, setup, stop, target, or_high, or_low, entry_time, entry_bar, bars, flat_by, side)`

### backend/app/backoffice/trade/indicators.py  (113 lines)

Purpose: Pure chart maths: RSI, ATR, daily setups, ORB helpers.

- constant `MIN_DAILY_BARS` = 30
- constant `MIN_RISK_PCT` = Decimal('0.05')
- constant `PAISA` = Decimal('0.01')
- `rsi(closes, n)` - Wilder RSI on closes.
- `find_setups(closes)` - Daily setup tags from closes (oldest first, >= 30).
- `true_range(h, l, prev_c)`
- `atr(bars, n)` - Mean of last ≤n true ranges. bars have h/l/c, oldest first.
- `D(x)`
- `floor_paisa(x)`
- `round_paisa(x)`
- `orb_candidate(bars, n_range)`
- `orb_hit(bars, n_range)` - First completed bar to CLOSE above the opening-range high.

### backend/app/backoffice/trade/news.py  (71 lines)

Purpose: India-oriented headline tagging for Trade desk watchlists.

- `tag_headline(title)`
- `score_move(pct, move_pct)`
- `build_news_board(items, moves, move_pct)` - items: [{title, link?, published?, source?, ticker?}] from RSS or desk feeds.

### backend/app/backoffice/trade/risk.py  (252 lines)

Purpose: Pre-trade risk checks for NSE cash day trades (no FINRA PDT).

- constant `ORDER_FIELDS` = ('symbol', 'side', 'qty', 'notional', 'type', 'time_in_force', 'limit_price', 'stop_price', 'order_class', 'take_profit_limit_price', 'stop_loss_stop_price', 'stop_loss_limit_price', 'exchange', 'product')
- constant `TYPES` = {'market', 'limit', 'stop', 'stop_limit'}
- constant `TIFS` = {'day', 'gtc', 'ioc', 'fok'}
- constant `FRESH_MINUTES` = 15
- `fingerprint(order)`
- `_f(x)`
- `check(orders, cfg, portfolio, prices, state, today, now)`

### backend/app/backoffice/trade/scanner.py  (221 lines)

Purpose: Daily + ORB chart scanner for NSE cash equities.

- `_session_bars(series, day, cutoff)` - 5-minute bars of `day` complete at cutoff (naive IST).
- `_usable(bars, day, cutoff, n_range)`
- `scan_daily(data, symbols, now, min_price, min_volume)` - data = {SYM: {c:[...], t:[...], meta:{regularMarketPrice, regularMarketVolume}}}.
- `scan_orb(data, symbols, now, at, or_minutes, min_price, min_volume, max_confirm)`

### backend/app/backoffice/trade/service.py  (353 lines)

Purpose: Trade desk orchestration for NSE cash equities.

- class `TradeService()`
    - `.desk(staff_id)`
    - `.update_config(staff_id, patch)`
    - `.get_universe(kind)`
    - `.inject_bars(staff_id, symbol, chart, bars_60d)`
    - `._charts(staff_id, symbols, live)`
    - `.scan_daily(staff_id, symbols, universe, now, live, min_price, min_volume)`
    - `.scan_orb(staff_id, symbols, universe, now, at, or_minutes, live, min_price)`
    - `.check_entry(staff_id, symbol, setup, or_minutes, level, now, min_volume_x)`
    - `.make_plan(staff_id, body)`
    - `.run_timemachine(staff_id, replays, seed, until)`
    - `.size_order(staff_id, limit, price)`
    - `.check_risk(staff_id, now)`
    - `.tickets(staff_id)`
    - `.approve(staff_id, index, reply)`
    - `.fill(staff_id, index, price)`
    - `.flatten(staff_id, symbol, price)`
    - `.set_alerts(staff_id, rules)`
    - `.check_alerts(staff_id, now)`
    - `.ingest_news(staff_id, items, moves)`
    - `.reset(staff_id)`
- constant `_SERVICE` = TradeService()

### backend/app/backoffice/trade/session.py  (160 lines)

Purpose: NSE cash-equity session clock (Asia/Kolkata). No DST.

- constant `IST` = ZoneInfo('Asia/Kolkata')
- constant `UTC` = dt.timezone.utc
- constant `OPEN` = dt.time(9, 15)
- constant `CLOSE` = dt.time(15, 30)
- constant `BAR_MIN` = 5
- constant `SESSION_BARS` = 75
- constant `OPEN_MIN` = 9 * 60 + 15
- constant `CLOSE_MIN` = 15 * 60 + 30
- constant `DEFAULTS` = {'no_entries_before': '09:30', 'no_entries_after': '15:00', 'flat_by': '15:20', 'min_reward_risk': 1.0, 'budget': 500000, 'cash_buffer_pct': 10, 'max_position_pct': 75, 'max_order_inr': 400000, 'min_order_inr': 500, 'max_loss_per_trade_inr': 5000, 'max_daily_loss_inr': 15000, 'max_trades_per_day': 3, 'max_orders_per_day': 10, 'require_stop': True, 'paper': True, 'blocked': [], 'allow_options': Fal ...
- constant `NSE_HOLIDAYS` = {'2025-01-26', '2025-02-26', '2025-03-14', '2025-03-31', '2025-04-10', '2025-04-14', '2025-04-18', '2025-05-01', '2025-08-15', '2025-08-27', '2025-10-02', '2025-10-21', '2025-10-22', '2025-11-05', '2025-12-25', '2026-01-26', '2026-02-17', '2026-03-04', '2026-03-20', '2026-04-03', '2026-04-14', '2026-04-17', '2026-04-20', '2026-05-01', '2026-05-27', '2026-06-25', '2026-08-15', '2026-09-14', '2026-1 ...
- constant `HHMM` = re.compile('^([01]?\\d|2[0-3]):([0-5]\\d)$')
- constant `NSE_SYMBOL` = re.compile('^[A-Z][A-Z0-9.&-]{0,20}$')
- class `TradeError(ValueError)` - User-facing refusal from the Trade desk.
- `now_ist(now_utc)`
- `to_utc_naive(local_ist)` - Naive UTC from an IST-local naive or aware datetime.
- `parse_now(text)` - ISO / 'YYYY-MM-DD HH:MM' -> naive UTC. Bare local times are IST.
- `parse_hhmm(text, what)`
- `trading_day(d)`
- `session_times(d)`
- `slot_start(day, k)`
- `clock12(minutes)`
- `clock24(minutes)`
- `parse_clock(text, what)` - '10:15 AM', '10:15am', '15:20' -> minutes after midnight.
- `yahoo_symbol(sym, exchange)` - Bare NSE ticker -> Yahoo chart symbol (RELIANCE -> RELIANCE.NS).
- `bare_symbol(sym)`
- `money_inr(x)`

### backend/app/backoffice/trade/store.py  (97 lines)

Purpose: Per-staff paper Trade desk state in SQLite (JSON blob).

- `_ensure_table(conn)`
- `default_state()`
- `load_desk(staff_id, desk_id)`
- `save_desk(staff_id, state, desk_id)`

### backend/app/backoffice/trade/timemachine.py  (410 lines)

Purpose: Time Machine: Monte Carlo + history replay for an NSE day-trade plan.

- constant `MIN_SESSIONS` = 20
- constant `SAMPLE_PATHS` = 160
- constant `BAND_PATHS` = 2000
- constant `BAND_Q` = (0.05, 0.25, 0.5, 0.75, 0.95)
- constant `HIST_BINS` = 24
- constant `COIN_FLIP` = 0.05
- constant `STRONG` = 0.15
- constant `MANY_NEITHER` = 0.4
- `split_sessions(bars)`
- `full_sessions(days, before)`
- `build_pool(sessions)`
- `pct(a, q)`
- `simulate(pool, entry, stop, target, k, last, replays, seed, window, side)`
- `cents_away(x, long)`
- `opening_range(D, n)`
- `rule_stop(rule, oh, ol, entry, long)`
- `history_replay(sessions, rule, last, side)`
- `lean(mc)`
- `verdict(mc)`
- `verdict_notes(mc)`
- `normalize_plan(raw)`
- `run_time_machine(plan, bars_60d, replays, seed, window, until)` - bars_60d: [{date, slot, o,h,l,c}, ...] across many sessions.

### backend/app/backoffice/trade/universe.py  (76 lines)

Purpose: NSE equity universes for the Trade desk scanner.

- constant `DEMO_WATCH` = ['RELIANCE', 'TCS', 'INFY', 'HDFCBANK', 'ICICIBANK', 'SBIN', 'ITC', 'BHARTIARTL']
- `universe(kind)`
- `symbols(kind)`

### backend/app/backoffice/trade/yahoo.py  (110 lines)

Purpose: Optional Yahoo Finance chart fetch for NSE (.NS) / BSE (.BO). Offline-first.

- constant `UA` = 'Mozilla/5.0 (compatible; FundHorizon-Trade/1.0; +https://fundhorizon.website)'
- constant `HOSTS` = ('query2', 'query1')
- constant `PAUSE` = 0.35
- constant `BACKOFF` = 5.0
- `live_enabled()`
- `_get(url, timeout)`
- `fetch_chart(symbol, range_, interval, exchange)`
- `parse_offline_chart(doc, symbol)` - Accept either our shape or a raw Yahoo v8 chart JSON.

### backend/app/backoffice/valuation/__init__.py  (7 lines)

Purpose: Monthly portfolio valuation: multi-provider statements -> reconciled, approved, immutable consolidated report.


### backend/app/backoffice/valuation/bundle.py  (69 lines)

Purpose: Distributor 'summary report' PDFs bundle several statements (dashboard, MF summary, one factsheet per PMS, direct equity). Split them by page so each section is validated, reconciled and stored as its own statement. Pages with no start marker continue the previous section. Dashboard figures are provider-reported XIRRs, kept as context (``dashboard``), not a statement.

- constant `_START` = [('dashboard', re.compile('FY ANNUAL - DASHBOARD')), ('mf', re.compile('MF Summary Report')), ('pms', re.compile('(?is)^\\s*[^\\n]*(?:Private Limited|Limited|LLP)[^\\n]*\\n\\s*As of \\d')), ('direct', re.compile('Script Name\\s+Quantity\\s+Avg Unit\\s*Cost|Client Name[\\s\\S]{0,200}Script Name'))]
- `split(data, password)` - -> (sections, dashboard). sections: {kind, label, provider, pages, data}. Empty list = not a bundle.
- `_slice(data, pages, password)`

### backend/app/backoffice/valuation/canonical.py  (75 lines)

Purpose: Canonical in-memory structures produced by provider adapters. Missing source data stays ``None``.

- constant `ASSET_TYPES` = ('mutual_fund', 'equity', 'debt', 'cash', 'other')
- constant `FLOW_KINDS` = ('deposit', 'withdrawal', 'transfer_in', 'transfer_out', 'fee', 'income')
- constant `EXTERNAL_KINDS` = ('deposit', 'withdrawal')
- constant `TOTAL_KEYS` = ('total_value', 'total_invested', 'cash_balance', 'opening_value', 'realised_gain', 'unrealised_gain', 'income', 'fees')
- class `HoldingRec()`
- class `FlowRec()`
- class `ExtractedStatement()`
    - `.to_dict()`
- class `ExtractionError(Exception)` - Unreadable / unsupported / password-protected file. ``code`` is machine-readable.

### backend/app/backoffice/valuation/config.py  (37 lines)

Purpose: Tolerances and limits. Override with env vars (FH_VAL_*) without a code change.

- `_f(name, default)`
- constant `ABS_TOL` = _f('FH_VAL_ABS_TOL', 1.0)
- constant `REL_TOL` = _f('FH_VAL_REL_TOL', 0.0005)
- constant `ROW_TOL` = _f('FH_VAL_ROW_TOL', 0.5)
- constant `ROW_REL_TOL` = _f('FH_VAL_ROW_REL_TOL', 0.002)
- constant `MOM_THRESHOLD` = _f('FH_VAL_MOM_THRESHOLD', 0.15)
- constant `DATE_GAP_DAYS` = int(_f('FH_VAL_DATE_GAP_DAYS', 3))
- constant `MAX_FILES` = 20
- constant `MAX_BYTES` = 15 * 1024 * 1024
- constant `DETECT_MIN_SCORE` = 2
- `private_dir()` - Server-side storage outside any web root: next to the SQLite file (the persistent /srv/data volume in Docker).

### backend/app/backoffice/valuation/consolidation.py  (165 lines)

Purpose: Consolidation: combine reconciled accounts/holdings/flows into one payload (the content of an approved snapshot). Decimal arithmetic throughout; accounts are never merged, holdings are never merged by name across accounts.

- constant `Q2` = Decimal('0.01')
- `r2(v)`
- `_pct(part, whole)`
- `account_key(provider, account_no)`
- `consolidate(batch, accounts, holdings, flows, files, prev, recon_summary)` - accounts: ValAccount rows as dicts (closing_value/value_basis set by reconciliation). holdings/flows: row dicts with account_id. Returns a JSON-serialisable payload; every report figure comes from here.
- `reported_block(files, acc_out, dashboard)` - Figures PRINTED by providers (XIRR / IRR, distributor dashboard). Shown with their source, never mixed with computed metrics. The dashboard's latest-year value is cross-checked against the statements of the same bundle; a gap is reported, not hidden.

### backend/app/backoffice/valuation/detection.py  (31 lines)

Purpose: Provider detection from file content (and file name as a weak extra hint). Ambiguity -> None (manual selection).

- `opening_text(filename, data, password)`
- `scores(text, filename)`
- `detect(filename, data, password)` - (provider_id | None, note). PDF password errors propagate as ExtractionError.

### backend/app/backoffice/valuation/factsheets.py  (201 lines)

Purpose: Fund factsheet data and official AMC factsheet pages for the mutual funds in a valuation.

- constant `_ABBR` = {'pru': 'prudential', 'fin': 'financial', 'serv': 'services', 'res': 'resources', 'mgmt': 'management', 'inf': 'infrastructure'}
- constant `_NOISE` = {'fund', 'reg', 'g', 'plan', 'regular', 'growth', 'direct', 'option', 'and', 'of', 'the', 'dir'}
- constant `NAV_TOL` = 0.002
- constant `FETCH_BUDGET_S` = 40
- constant `MAX_NAV_AGE_DAYS` = 5
- constant `DATA_POINTS` = ('latest_nav', 'latest_nav_date', 'category', 'aum_cr', 'first_nav_date', 'ret_1m', 'ret_3m', 'ret_6m', 'ret_1y', 'cagr_3y', 'cagr_5y', 'cagr_10y', 'cagr_since_inception', 'vol_3y', 'sharpe_3y', 'max_drawdown_3y', 'beta_3y', 'alpha_3y')
- constant `PCT_POINTS` = ('ret_', 'cagr_', 'vol_', 'max_drawdown_', 'alpha_')
- `tokens(name)`
- `_pt(k, v)`
- `_d(s)`
- `match_scheme(name, nav, statement_date, df, default_plan)` - -> (dataset row | None, how). ``how`` is the evidence ('name+NAV') or the reason nothing was matched.
- `_prev_business_day(d)`
- `nav_check(nav, sd, latest)` - Statement NAV vs the dataset's latest AMFI NAV. A statement printed on day D carries the previous business day's NAV. Comparable only when the AMFI NAV date is exactly that previous business day (D's own NAV may be newer than the printed one); otherwise say why not.
- `_frame()`
- `fund_sheets(holdings, statement_dates, regular_only)` - One entry per mutual fund line in the valuation. ``holdings``: consolidated holding dicts. ``regular_only``: providers whose statements say they come from an AMFI-registered distributor (ARN): distributors can only sell Regular plans.
- `_fetch(url)`
- `amc_factsheet(amc, report_month, repo)` - Newest registry entry for the AMC not later than the report month, with the PDF bytes if they can be had.
- `page_heads(pdf)`
- `fund_pages(heads, scheme_name)` - Pages of an AMC factsheet where the scheme is the subject: its distinctive name words all appear in the page's opening lines.
- `attach_pages(sheets, report_month, repo)` - -> (merged PDF of the matched fund pages | None, evidence list). Evidence names every document and what was or was not found.

### backend/app/backoffice/valuation/ingestion.py  (657 lines)

Purpose: Format-level reading (PDF text layer, Excel, CSV) and header-driven table/label extraction shared by adapters.

- constant `MIN_TEXT_LETTERS` = 150
- `sha256(data)`
- `kind_of(name, data)`
- `read_pdf_pages(data, password, mode)`
- `is_scanned(pages)`
- `read_sheets(name, data)`
- constant `_MONTHS` = {m: i for i, m in enumerate(['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'], 1)}
- constant `DATE_RE` = '\\d{1,2}[-/. ]\\d{1,2}[-/. ]\\d{4}|\\d{4}-\\d{2}-\\d{2}|\\d{1,2}[-/. ](?:[A-Za-z]{3,9})[-/. ,]+\\d{4}|[A-Za-z]{3,9} \\d{1,2}, \\d{4}'
- `parse_date(v)` - ISO date or None. Day-first for numeric formats (Indian statements); never guesses an ambiguous two-digit year.
- `to_num(v)` - '1,23,456.78' / '(1,234.00)' / '-12' / 12 -> float. Blank, '-', 'NA', text -> None (never 0).
- constant `_NUM_TOK` = re.compile('^[₹(]?-?\\d[\\d,]*(?:\\.\\d+)?%?\\)?-?$')
- `is_num_tok(t)`
- constant `_SKIP` = '%|percent|xirr|return|weight|allocation|holding\\s*period|days?\\b'
- constant `_COL_RES` = [(f, re.compile(p, re.I)) for f, p in COLUMN_PATTERNS]
- constant `_TEXT_ORDER_RE` = re.compile('|'.join((f'(?P<{f}{i}>{p})' for i, (f, p) in enumerate(COLUMN_PATTERNS))), re.I)
- constant `_TOTAL_NAME` = re.compile('(?i)^\\s*(grand\\s+)?(sub\\s*)?total\\b|^net\\s+total')
- `classify_header(cell)`
- `map_header_row(row)`
- `is_holdings_header(cols)`
- `valid_isin(s)` - ISIN format + check digit (Luhn over the digit-expanded string).
- `_holding_from_cells(cell, page, row_no, warnings)`
- `holdings_from_rows(rows, sheet)` - Find holdings tables in a sheet. Returns (holdings, printed_total_row, warnings, [(holding, section_hint)]).
- `holdings_from_text(pages)` - PDF text lines -> holdings using the header line's column ORDER. A row whose trailing numeric run does not equal the number of numeric header columns is skipped and reported (never mapped by guesswork).
- `pdfium_pages(data, password)`
- `holdings_from_columns(data, password)` - Positional reader for multi-column PDFs (side panels, wrapped cells): columns come from the header words' x-range, rows from the market-value cells' y. Wrapped names are joined by nearest row.
- constant `_MF_NAME` = re.compile('^\\s*(?P<name>.+?\\S)\\s*\\|\\s*(?P<folio>[A-Za-z0-9/\\-]+)\\s*\\|\\s*(?P<holder>.+?)\\s*$')
- constant `_MF_FIG` = re.compile('^\\s*(?P<nav>\\d[\\d,]*\\.\\d+)\\s+(?P<date>\\d{1,2}-\\d{1,2}-\\d{4})\\s+(?P<units>\\d[\\d,]*(?:\\.\\d+)?)\\s+₹\\s*(?P<inv>-?[\\d,.]+)\\s+₹\\s*(?P<cur>-?[\\d,.]+)(?:\\s+₹\\s*(?P<gain>-?[\\d,.]+))?')
- `holdings_from_mf_blocks(pages)` - Distributor 'MF summary': '<scheme> | <folio> | <holder>' then 'NAV date units ₹invested ₹current ₹gain ...'.
- constant `_TX_SCHEME` = re.compile('^\\s*(?P<name>.+?)\\s*\\|\\s*(?P<isin>IN[A-Z0-9]{10})\\s+Avg NAV:\\s*[\\d.,]+\\s*\\|\\s*Curt NAV:\\s*(?P<nav>[\\d.,]+)')
- constant `_TX_VAL` = re.compile('Amt inv:\\s*₹?\\s*(?P<inv>[\\d,.]+)\\s*\\|\\s*Curt val:\\s*₹?\\s*(?P<cur>[\\d,.]+)')
- constant `_TX_FOLIO` = re.compile('\\(PAN:[^)]*\\)\\s*\\|\\s*(?P<folio>[A-Za-z0-9/\\-]+)\\s*$')
- constant `_TX_OPEN` = re.compile('Opening balance\\s+\\d{1,2}-\\d{1,2}-\\d{4}\\s+₹\\s*0(?:\\.0+)?\\s+0\\s+0\\b')
- constant `_TX_ROW` = re.compile('^\\s*\\d+\\s+(?P<type>[A-Za-z][A-Za-z ./-]*?)\\s+(?P<date>\\d{1,2}-\\d{1,2}-\\d{4})\\s+₹\\s*(?P<amt>[\\d,]+(?:\\.\\d+)?)\\s+(?P<nav>[\\d,]+\\.?\\d*)\\s+(?P<units>[\\d,]+\\.?\\d*)\\s+(?P<bal>[\\d,]+\\.?\\d*)\\s+\\d+')
- `mf_txn_report(pages)` - Distributor 'MF Transaction Report': per scheme a '<name> | <ISIN> ... Curt NAV' line, an 'Amt inv | Curt val' line, a '<holder>(PAN:..)|<folio>' line, then dated rows. Holding = scheme totals; flows = the dated rows (SIP/purchase in, redemption out).
- constant `_CARD_AMT` = re.compile('^₹(?P<inv>[\\d,]+(?:\\.\\d+)?)\\s+₹(?P<cur>[\\d,]+(?:\\.\\d+)?)')
- constant `_CARD_SKIP` = re.compile('^(invested|current|gains|prev\\.? day|change|ann\\. ret\\.|\\.\\.\\.|all|sort|total\\b)', re.I)
- `holdings_from_cards(pages)` - Web-page print of a portfolio (FundsIndia): wrapped scheme name lines, then '₹invested ₹current ...'. No units/NAV.
- constant `_PRINT_DATE` = re.compile('(\\d{1,2}/\\d{1,2}/\\d{4}),\\s*\\d{1,2}:\\d{2}')
- `pick_best(cands)` - Candidate readers' (holdings, totals, warnings, hints): prefer one whose sum matches the printed total, else most rows.
- constant `_LABEL_RES` = {k: re.compile(v, re.I) for k, v in LABELS.items()}
- constant `_ACCT` = re.compile('(?i)\\b(?:client|account|a/c|ucc|portfolio|pms|investor)(?:\\s*(?:code|no\\.?|number|id)\\s*[:\\-]?|\\s*:)\\s*((?=[A-Z0-9/\\-]*\\d)[A-Z0-9][A-Z0-9/\\-]{2,})')
- constant `_DATE_KW` = re.compile('(?i)(?:as\\s+(?:on|of|at)|valuation\\s+date|statement\\s+date|portfolio\\s+date|period\\s+ended?|for\\s+the\\s+month\\s+ended?|up\\s*to|to)\\s*[:\\-]?\\s*(' + DATE_RE + ')')
- constant `_PERIOD` = re.compile('(?i)(?:period|from)\\s*[:\\-]?\\s*(' + DATE_RE + ')\\s*(?:to|-|–)\\s*(' + DATE_RE + ')')
- `scan_scalars(lines, skip_prefixes)` - Label -> number pairs ('Cash Balance : 12,345.00'), statement/period dates and account number from free text lines. Conflicting values for one label leave it unset with a warning (never pick one).
- `sheet_lines(rows)` - Spreadsheet rows -> 'label value' lines so the same label scanner works on Excel and PDF.
- constant `_FLOW_RES` = [(k, re.compile(v, re.I)) for k, v in FLOW_WORDS]
- `classify_flow(text)`
- `flows_from_rows(rows, sheet)` - Transaction tables: header with a date column, a description/type column and amount (or debit/credit) columns.

### backend/app/backoffice/valuation/layouts.py  (363 lines)

Purpose: Readers for statement layouts seen on REAL files (FundsIndia folio-wise valuation, PMS factsheet 'Portfolio Summary', distributor direct-equity page, distributor dashboard). Every reader returns nothing when its layout is absent and never fills a missing value. Figures printed by the provider (XIRR, totals) are kept as ``reported_*`` and labelled as such.

- constant `_N` = '-?[\\d,]+\\.\\d\\d'
- constant `_PCT` = '-?[\\d.]+%'
- constant `_ROW_TAIL` = f' (.+?) ([\\d/]{{4,}}) ((?:{_N} ){{6}}{_N}) ({_PCT}) ({_PCT}) ({_PCT})'
- constant `_DATE` = '(\\d{1,2}[/-]\\d{1,2}[/-]\\d{4})'
- `_clean(s)`
- `_name(s)` - pypdf drops the space at a wrapped cell boundary ('SaverFund'); restore it at lower->Upper and UPPER->Upper+lower joins.
- `folio_wise_mf(pages)` - FundsIndia 'Portfolio Valuation Report - Folio Wise'. Row: S.No, name (may wrap), folio, 7 money columns (invested, investments, div reinvested, div payout, units, NAV, value), weight %, absolute %, XIRR %.
- constant `_TX_WISE_HDR` = re.compile('^\\s*(?P<name>.+?)\\s+Unrealised\\s+Gain\\s*/\\s*\\(Loss\\)\\s*:\\s*₹?\\s*(?P<gain>-?[\\d,]+(?:\\.\\d+)?)\\s*\\|\\s*Absolute\\s+Return\\s*:\\s*(?P<abs>-?[\\d.]+)%\\s*\\|\\s*Annualised\\s+Return\\s*\\(XIRR\\)\\s*:\\s*(?P<xirr>-?[\\d.]+%?|-)\\s*$', re.I)
- constant `_TX_WISE_ROW` = re.compile('^\\s*(?P<sno>\\d+)\\s+(?P<folio>[A-Za-z0-9/\\-]+)\\s+(?P<inv>[\\d,]+(?:\\.\\d+)?)\\s+(?P<date>\\d{2}-\\d{2}-\\d{4})\\s+(?P<div_reinv>[\\d,]+(?:\\.\\d+)?)\\s+(?P<pnav>[\\d,]+(?:\\.\\d+)?)\\s+(?P<bal>[\\d,]+(?:\\.\\d+)?)\\s+(?P<days>\\d+)\\s+(?P<cnav>[\\d,]+(?:\\.\\d+)?)\\s+(?P<val>[\\d,]+(?:\\.\\d+)?)\\s+(?P<abs>-?[\\d.]+)%\\s+(?P<xirr>-?[\\d.]+%?|-)\\s*$')
- constant `_TX_WISE_SUB` = re.compile('^\\s*Sub\\s+Total\\s+(?P<inv>[\\d,]+(?:\\.\\d+)?)\\s+(?P<units>[\\d,]+(?:\\.\\d+)?)\\s+(?P<val>[\\d,]+(?:\\.\\d+)?)\\s+(?P<abs>-?[\\d.]+)%\\s+(?P<xirr>-?[\\d.]+%?|-)\\s*$', re.I)
- `transaction_wise_mf(pages)` - 'Portfolio Valuation Report - Transaction Wise': per-(scheme, folio) sections with dated purchase rows and Sub Total row, plus top KPI banner (INVESTED AMOUNT, CURRENT VALUE, UNREALISED GAIN / (LOSS), ABSOLUTE RETURN, ANNUALISED RETURN (XIRR)).
- `folio_date(plain)` - Report date printed under the investor name on a FundsIndia folio-wise or transaction-wise report ('05 Nov 2026').
- `pms_summary(pages)` - PMS factsheet 'Portfolio Summary': contribution, withdrawal, profit/loss, value, strategy IRR since inception.
- `direct_equity(pages)` - Distributor 'Script Name / Quantity / Avg Unit Cost / Invested / Price / Value / P&L' page.
- `dashboard(pages)` - Distributor 'FY ANNUAL - DASHBOARD' page: provider-reported XIRR (client level) and per-year values.
- constant `_TOK` = '(?:-?\\d[\\d,]*(?:\\.\\d+)?%?|-)'
- `_dashboard_tables(t)` - SUMMARY / XIRR / Asset Allocation Movement tables, per FY, exactly as the provider printed them ('-' = blank).
- constant `_CASH_ROW` = re.compile('(?i)^(cash\\b|dividend\\s*/\\s*interest receivable)')
- `enrich_pms(st, plain)` - Apply a PMS factsheet 'Portfolio Summary' to a statement: net capital, provider totals, reported IRR, identity check.
- `is_distributor_report(plain)` - The report is issued by an AMFI-registered mutual fund distributor (so its MF lines are Regular plans).

### backend/app/backoffice/valuation/models.py  (211 lines)

Purpose: SQLAlchemy models (additive ``val_*`` tables). Money in rupees as Float; quantities/NAV as Float. shortcut: Float not Decimal storage, all arithmetic is done in Decimal (consolidation.py) and rounded to paise; move to Numeric on Postgres.

- `new_id()`
- `now()`
- `_s(n, **kw)`
- class `ValBatch(Base)`
- class `ValSourceFile(Base)`
- class `ValAccount(Base)`
- class `ValHolding(Base)`
- class `ValCashflow(Base)`
- class `ValReconciliation(Base)`
- class `ValSnapshot(Base)` - Immutable approved snapshot (UPDATE/DELETE are blocked by trigger on SQLite).
- class `ValReportVersion(Base)` - Immutable generated PDF; a regenerate or a corrected statement adds a row, never replaces one.
- class `ValAuditLog(Base)`
- constant `TABLES` = [m.__table__ for m in (ValBatch, ValSourceFile, ValAccount, ValHolding, ValCashflow, ValReconciliation, ValSnapshot, ValReportVersion, ValAuditLog)]
- constant `_IMMUTABLE` = ('val_snapshots', 'val_report_versions', 'val_audit_log')
- `immutability_ddl()`
- `ensure_schema(engine)` - Idempotent, additive: create missing val_* tables and (SQLite) the append-only triggers. Never alters/drops.

### backend/app/backoffice/valuation/normalizer.py  (48 lines)

Purpose: Raw adapter output -> canonical records. Rounds, classifies asset type, flags bad ISINs. Never fills missing values.

- constant `_TYPE_WORDS` = [('mutual_fund', 'mutual\\s*fund|\\bmf\\b|\\betf\\b|scheme|fund units?'), ('debt', 'debt|bond|debenture|\\bncd\\b|g-?sec|gilt|fixed\\s*income|fixed\\s*deposit|\\bfd\\b|t-?bill|commercial\\s*paper'), ('cash', '\\bcash\\b|bank|liquid|money\\s*market|overnight|receivable'), ('equity', 'equity|equities|stock|share|\\bipo\\b')]
- constant `_TYPE_RES` = [(t, re.compile(p, re.I)) for t, p in _TYPE_WORDS]
- `asset_type_for(hint, section, isin, default)`
- `finalize(stmt, hints, default_type)`

### backend/app/backoffice/valuation/performance.py  (117 lines)

Purpose: Performance metrics. Reuses the existing XIRR / Modified Dietz / CAGR in ``app.backoffice.analytics.pms_math``.

- constant `_ADD` = {'deposit', 'transfer_in'}
- constant `_OUT` = {'withdrawal', 'transfer_out'}
- `unavailable(reason)`
- `external_flows(flows, upto)` - (date, amount) with capital ADDED positive (Dietz convention). Fee/income and paired internal transfers are excluded.
- `xirr(accounts, flows)` - accounts: {key, closing_value, valuation_date, flows_complete}; flows: {account_key, ...}.
- `_opening(a, prev_by_key)`
- `dietz(accounts, flows, prev_accounts)` - Modified Dietz for the month. Consolidated only when every account has an opening value, the same period start and the same valuation date (otherwise windows differ and pooling would be wrong).
- `cagr(accounts, flows, prev, min_days)` - CAGR only for a window with no external flows and at least ``min_days`` of history; otherwise use XIRR.
- `all_metrics(accounts, flows, prev_payload)`

### backend/app/backoffice/valuation/providers/__init__.py  (6 lines)


### backend/app/backoffice/valuation/providers/base.py  (176 lines)

Purpose: Shared adapter skeleton. A provider subclass declares identity (markers), asset class and its own validation; reading and table mapping live in ingestion.py. Every adapter is ``verified = False`` until checked against REAL statements.

- class `ProviderAdapter()`
    - `.score(text, filename)` - Distinct marker hits in the statement's opening text; a marker in the file name counts too.
    - `.mf_text(pages)` - True when a nominally PMS provider's statement is really a mutual fund report (distributor 'MF summary').
    - `.check(st)` - Add provider-specific errors/warnings to ``st``.
    - `.extract(filename, data, password)`
    - `._mf_layout_fallback(text)` - Reuse the existing units x NAV = value reader for CAS-like MF layouts without a recognisable header.
    - `._flows_from_text(st, lines)` - Text transaction lines: '<date> <description> <amount>'. Unclassified lines are reported, not guessed.

### backend/app/backoffice/valuation/providers/fundsindia.py  (22 lines)

- class `FundsIndia(ProviderAdapter)`
    - `.check(st)`

### backend/app/backoffice/valuation/providers/proaffluence.py  (23 lines)

- class `ProAffluence(ProviderAdapter)`
    - `.mf_text(pages)`
    - `.check(st)`

### backend/app/backoffice/valuation/providers/stallion.py  (15 lines)

- class `Stallion(ProviderAdapter)`
    - `.check(st)`

### backend/app/backoffice/valuation/reconciliation.py  (157 lines)

Purpose: Batch-level reconciliation: cross-file checks (duplicates, dates, provider mapping, transfers, month-on-month).

- `_d(s)`
- `check_provider_mapping(file_id, filename, assigned, source, detected)`
- `check_duplicate_statements(files, others)` - files/others: {file_id, filename, provider, account_no, statement_date, batch_id?}. Identity = provider + account + statement date (never the file name). Same identity twice in the batch, or already sitting in another open batch for this client-month.
- `check_dates(batch_month, valuation_date, accounts)`
- `pair_transfers(flows)` - Transfers (switch/transfer in/out) are internal only when a matching opposite transfer exists (same amount, +-1 day). Returns ids of paired flows (to be marked non-external) and a check per unpaired transfer.
- `check_month_on_month(current_total, net_external, prev, current_accounts)`
- `check_flow_completeness(accounts)`
- constant `_TITLES` = {'mr', 'mrs', 'ms', 'miss', 'dr', 'shri', 'smt', 'sri', 'late'}
- `_tokens(name)`
- `name_matches(client_name, text)` - Most name words appear in the statement text (spelling slips like Shivnand/Shivanand tolerated by the 60% rule).
- `check_client_identity(client_name, files)` - files: (file_id, filename, text or None when unreadable). A statement of another person must never land in this client's report: no file naming the client is an error (admin override); a single non-matching file is a warning.

### backend/app/backoffice/valuation/report.py  (296 lines)

Purpose: Consolidated valuation PDF. Input is ONLY an approved snapshot payload: nothing here recomputes a financial figure (only layout: formatting, ordering, page numbers). Fonts: Google Sans via app.report.fonts.

- constant `LOGO` = Path(__file__).resolve().parents[2] / 'report' / 'assets' / 'fund-horizon-logo.png'
- constant `PROVIDER_ANNEXURES` = [('fundsindia', 'Annexure A: Mutual funds (FundsIndia)'), ('proaffluence', 'Annexure B: ProAffluence PMS'), ('stallion', 'Annexure C: Stallion PMS')]
- constant `PROVIDER_LABEL` = {'fundsindia': 'FundsIndia', 'proaffluence': 'ProAffluence', 'stallion': 'Stallion'}
- constant `ASSET_LABEL` = {'mutual_fund': 'Mutual funds', 'equity': 'Equity', 'debt': 'Debt', 'cash': 'Cash', 'other': 'Unclassified'}
- constant `H1` = ParagraphStyle('h1', fontName=BOLD_FONT, fontSize=15, leading=19, textColor=NAVY, spaceBefore=4, spaceAfter=6, keepWithNext=1)
- constant `H2` = ParagraphStyle('h2', fontName=BOLD_FONT, fontSize=10.5, leading=14, textColor=BLUE, spaceBefore=10, spaceAfter=4, keepWithNext=1)
- constant `P` = ParagraphStyle('p', fontName=BODY_FONT, fontSize=8.5, leading=12, textColor=colors.HexColor('#1F2937'))
- constant `SM` = ParagraphStyle('sm', parent=P, fontSize=7.5, leading=10, textColor=GREY)
- constant `CELL` = ParagraphStyle('c', parent=P, fontSize=7.5, leading=9.5)
- constant `CELLR` = ParagraphStyle('cr', parent=CELL, alignment=TA_RIGHT)
- `_m(v)` - Rupees with paise and Indian grouping; reuses the app's grouping helper for the whole-rupee part.
- `_pct(v, d)`
- `_dt(s)`
- `_month(s)`
- `_tbl(rows, widths, right_from, header)`
- class `_Numbered(rl_canvas.Canvas)`
    - `.showPage()`
    - `.save()`
- `build_pdf(payload, client_name, version_no, evidence)`
- `_short(v)`

### backend/app/backoffice/valuation/service.py  (943 lines)

Purpose: Workflow service: the only module that talks to the database. All writes are transactional (one ``scope()`` = one commit). Approved snapshots, report versions and the audit log are append-only (also enforced by SQLite triggers).

- constant `OPEN` = ('draft', 'processed', 'reconciled')
- class `ServiceError(Exception)`
- `engine()`
- `scope()`
- `row(o)`
- `audit(s, actor, action, batch, detail, client_id)`
- `_mirror(key, data)` - Second copy of every stored file in R2 when configured (the data volume holds the primary). Never blocks the workflow.
- `_batch(s, batch_id)`
- `_editable(b)`
- `batch_client(batch_id)` - Client id of a batch (for the API's access check before anything else is read).
- `file_batch(file_id)`
- `check_batch(check_id)`
- `snapshot_client(snapshot_id)`
- `report_client(version_id)`
- `create_batch(client_id, report_month, valuation_date, actor, revises)`
- `add_file(batch_id, filename, data, actor, provider, password)`
- `add_upload(batch_id, filename, data, actor, provider, password)` - Like add_file, but a bundled distributor report is split into one file per statement section (dashboard figures are attached to every section as provider-reported context). The original bundle is kept in the content-addressed store.
- `set_provider(file_id, provider, actor)`
- `remove_file(file_id, actor)`
- constant `HOLDING_FIELDS` = ('security_name', 'isin', 'asset_type', 'quantity', 'avg_cost', 'invested_amount', 'price', 'market_value', 'unrealised_gain', 'realised_gain', 'income')
- constant `_NUMERIC` = {'quantity', 'avg_cost', 'invested_amount', 'price', 'market_value', 'unrealised_gain', 'realised_gain', 'income'}
- `_clean_fields(fields)`
- `list_holdings(batch_id)` - Every extracted/edited holding of a batch with its id (needed to correct or remove one).
- `holding_batch(holding_id)`
- `account_batch(account_id)`
- `edit_holding(holding_id, fields, reason, actor)` - Correct a holding. The before/after values and the reason go to the audit log; the batch must be validated again.
- `add_holding(account_id, fields, reason, actor)`
- `add_flows(account_id, rows, reason, actor)` - Dated external cash flows typed or pasted by an operator (statements without a transaction list carry none). They feed XIRR only after an administrator also attests the history is complete; any change sends the batch back to re-validation.
- `remove_holding(holding_id, reason, actor)`
- `discard_batch(batch_id, reason, actor)` - Withdraw an unapproved batch. It is marked rejected and kept in the audit trail; approved snapshots are never touched.
- `_clear_extraction(s, file_id)`
- `_store_extraction(s, f, st)`
- `process(batch_id, actor, passwords)`
- `preview(batch_id)`
- `_statement(s, f)`
- `previous_snapshot(s, client_id, report_month)`
- `reconcile(batch_id, actor)`
- `_client_name(client_id)` - CRM name, or '' when it cannot be resolved (then the identity check is skipped rather than guessed).
- `_plain_text(f)`
- `_detected(f)`
- `reconciliation_report(batch_id)`
- `resolve_check(check_id, action, reason, actor, role)`
- `attest_flows_complete(account_id, reason, actor, role)`
- `_snapshot_payload(s, b)`
- `reconciliation_report_in(s, b)`
- `consolidated_preview(batch_id)`
- `approve(batch_id, actor)`
- `get_snapshot(snapshot_id)`
- `_merge_pdfs(first, second)`
- `generate_report(snapshot_id, actor, client_name)`
- `audit_event(actor, action, client_id, detail)`
- `file_client(file_id)`
- `file_bytes(file_id)`
- `source_files(version_id)` - (filename, bytes) of every statement behind a report version: the files of the batch its snapshot was approved from. Names are made unique (file order) so a repeated name never overwrites another statement.
- `pack_bytes(version_id)` - Month-end client pack (ZIP): the report PDF (factsheet annexure included) + the original statements it was built from.
- `client_files(client_id)`
- `report_bytes(version_id)`
- `history(client_id)`
- `list_batches(client_ids, client_id, month)` - client_ids None = unscoped (admin/compliance).

### backend/app/backoffice/valuation/validation.py  (161 lines)

Purpose: Statement-level checks on one extracted statement. Pure functions: no DB, no I/O.

- constant `NON_OVERRIDABLE` = {'file_unreadable'}
- class `Check()`
    - `.fingerprint()`
- `D(v)`
- `within(a, b, abs_tol, rel_tol)` - Tolerances are read at call time so FH_VAL_* / config changes apply without re-import.
- `_cmp(code, subject, msg, expected, actual, severity, abs_tol, rel_tol)`
- `holdings_sum(st)`
- `value_basis(st)` - How the provider's own total relates to holdings and cash. Cash is added ONLY when the total proves it is separate, so cash already inside a provider valuation is never counted twice.
- `validate_statement(st)` - Returns (checks, value_basis, closing_value).

### backend/app/backup.py  (129 lines)

- constant `KEEP` = int(os.environ.get('FH_BACKUP_KEEP', '14'))
- `uses_sqlite()`
- `warn_if_ephemeral()` - On Railway a SQLite file outside the attached volume is wiped on every deploy.
- `restore_if_needed()` - On startup, if SQLite DB is missing or empty and R2 is enabled, restore the newest backup.
- `backup_sqlite()` - Take a consistent SQLite snapshot, gzip and upload to R2 (or fallback to local disk).

### backend/app/cli/bootstrap_admin.py  (95 lines)

- `main()`

### backend/app/config/__init__.py  (121 lines)

- constant `CONFIG_DIR` = Path(__file__).parent
- `_load_yaml(name)`
- `deep_merge(base, overrides)` - Return base with overrides merged recursively (neither input mutated).
- `_assumptions_default()`
- `load_assumptions(overrides)` - Assumptions dict, optionally with per-plan overrides merged on top.
- `load_allocation()`
- `load_scoring()`
- `load_questionnaire()`
- `load_analytics()`
- `load_tax_rules()` - FY-dated Indian income-tax rules (tax_rules.yaml). Owner/CA edits once a year.
- `load_tax_catalog()` - Plain-English catalog of savings and investment instruments (tax_catalog.yaml).
- `load_mf_tax_classes()` - How each canonical fund category is taxed (mf_tax_classes.yaml).
- `load_screening()` - Fund screening thresholds and ratio catalog (screening.yaml).
- `load_sebi_benchmarks()` - SEBI category benchmark definitions (sebi_benchmarks.yaml).

### backend/app/config/_embedded.py  (1 lines)

- constant `EMBEDDED_CONFIGS` = {'ai.yaml': {'providers': [{'name': 'groq', 'model': 'groq/llama-3.1-8b-instant', 'env_key': 'GROQ_API_KEY'}, {'name': 'gemini', 'model': 'gemini/gemini-1.5-flash', 'env_key': 'GEMINI_API_KEY'}, {'name': 'openrouter', 'model': 'openrouter/meta-llama/llama-3-8b-instruct:free', 'env_key': 'OPENROUTER_API_KEY'}, {'name': 'ollama', 'model': 'ollama/llama3', 'api_base_env': 'OLLAMA_BASE_URL', 'default_ ...

### backend/app/config/disclosures.py  (181 lines)

Purpose: All user-facing compliance copy. Reused by the API, UI and PDF.

- constant `ARN` = 'ARN 345439'
- constant `FIRM` = 'Fund Horizon'
- constant `DISCLOSURE_LINES` = [f'AMFI-registered Mutual Fund Distributor, {ARN}.', 'Fund Horizon is an execution-only distributor and is not a SEBI-registered investment adviser.', 'Investments in Mutual Funds are subject to Market Risks. Read all scheme related documents carefully.', 'Past performance may or may not be sustained.', 'We deal in Regular Plans only and earn a trailing commission; disclosure of commission is made ...
- constant `SHORTLIST_HEADING` = 'Illustrative shortlist (ranked by past-performance composite; not a recommendation)'
- constant `TAX_INFO` = "All SIP amounts, future costs and success figures are pre-tax illustrations. They do not imply the SIP is enough after tax. Tax treatment varies by fund type and current law; debt-fund gains are typically taxed at the investor's slab after April 2023. Switch on 'Show after tax' in the tax section to size SIPs on after-tax returns. Confirm with a tax professional."
- constant `TAX_PER_GOAL_NOTE` = 'Pre-tax illustration: the SIP, future cost and chance figures for this goal ignore tax. Debt and liquid sleeves are especially affected on short horizons. This is not an after-tax sufficiency statement.'
- constant `TAX_RULES_NOTE` = 'Tax figures follow the rules for FY 2026-27 for resident individuals, compiled in October 2026 from public sources and not yet reviewed by a chartered accountant. They are illustrations from the details you entered, not a tax filing or a professional tax opinion. Confirm with a tax professional before acting.'
- constant `TAX_NUDGE_NOTE` = 'Each saving shown is an estimate of what may be possible if you are eligible and the details you entered are right. Lock-ins and market risk apply to some options. Nothing here is an offer to buy any product.'
- constant `POST_TAX_NOTE` = 'After-tax view: SIPs are sized on returns after capital gains or slab tax at your estimated tax rate, applied once at the end of each goal. The 1.25 lakh equity exemption is ignored, so equity is slightly understated.'
- constant `TAX_SCOPE_NOTE` = 'Tax features cover resident individuals. NRIs, HUFs, businesses and people with foreign income need a tax professional.'
- constant `SUCCESS_PROB_NOTE` = 'Sized at the assumed (central) planning return is not the same as likely to succeed. A goal that is fully sized only means the allocated SIP reaches the inflated target on the central path; Monte Carlo success is often near 50% even then. P(success) is the share of 5,000 simulated paths that reach the inflated goal with the allocated SIP. The SIP for about 80% chance is shown in the same row. Sim ...
- constant `SCHEME_DOCS_NOTE` = 'SEBI requires every scheme to publish a riskometer in its offer documents. This illustration does not show per-scheme riskometer images. Before investing, read the SID and KIM on the AMC website or via AMFI (https://www.amfiindia.com).'
- constant `CONSENT_TEXT` = 'I consent to Fund Horizon processing the details I enter to generate an illustrative plan. I understand this is an illustration and no outcome is assured.'
- constant `ALLOCATION_HEADING` = 'Illustrative allocation'
- constant `ANALYTICS_DISCLAIMER` = 'All figures are historical illustrations and do not assure future performance.'
- constant `COMPARE_DISCLAIMER` = 'Illustrative comparison; not an investment recommendation.'
- constant `RANKING_DISCLAIMER` = 'Ranked by past-performance composite score; illustrative and not a recommendation.'
- constant `PORTFOLIO_DISCLAIMER` = 'Illustrative portfolio analysis; does not constitute an investment recommendation.'
- constant `INSURANCE_SHORTLIST_NOTE` = 'Illustrative research shortlist, compiled October 2026 from the IRDAI Annual Report 2024-25 and insurer public disclosures. Not a recommendation. Claim-settlement ratios describe past years and can change. Premiums vary by age, health, occupation, city and sum insured — take a personalised quote from the insurer. Read the policy wording before buying.'
- constant `CAS_PRIVACY_NOTICE` = 'Your Consolidated Account Statement (CAS) is processed in memory for illustrative portfolio analysis. The PDF file and password are never stored on any server or disk. Portfolio data is deleted immediately after processing unless you choose to save it to an illustrative plan.'
- constant `CAS_CONSENT_TEXT` = 'I consent to Fund Horizon temporarily parsing my Consolidated Account Statement (CAS) in memory to extract my portfolio holdings for illustrative analysis. I understand my PDF and password will not be stored.'
- constant `CAS_DISCLAIMER` = 'Portfolio analysis from Consolidated Account Statement (CAS) is purely illustrative. Fund Horizon distributes Regular plans only under ARN 345439. Mutual fund investments are subject to market risks; read all scheme related documents carefully.'
- constant `RAG_DISCLAIMER` = 'Descriptive performance metrics computed from AMFI scheme master and mfapi.in NAV histories. Illustrative information; not an investment recommendation. Past performance may or may not be sustained. Regular mutual fund plans distributed under ARN 345439.'
- constant `SIZED_STATUS_LABELS` = {'funded': 'Sized (central path)', 'partially_funded': 'Partly sized (central path)', 'unfunded': 'Not sized'}
- constant `BANNED_WORDS` = ['best', 'guaranteed', 'advice', 'advisory', 'recommend you buy', 'suggested', 'recommend']
- `all_disclosures()` - Payload sent to clients via /api/meta and embedded in plan responses.

### backend/app/crm_csv.py  (103 lines)

- constant `MAX_CSV_BYTES` = 5000000
- constant `MAX_ROWS` = 20000
- class `CsvError(ValueError)`
- `_norm(header)`
- `read_csv(text, aliases, required)` - Rows as (line number, {canonical field: raw string}). Raises ``CsvError`` for an unusable file.
- `parse_decimal(value)` - '1,23,456.78', '₹ 5,000', '(500.00)' -> Decimal; empty -> None; junk -> ValueError.
- `to_paise(value)`
- constant `_DATE_FORMATS` = ('%Y-%m-%d', '%d-%m-%Y', '%d/%m/%Y', '%d-%b-%Y', '%d %b %Y', '%d-%B-%Y')
- `parse_date(value)`
- `parse_month(value)` - '2026-09', 'Sep-2026', 'September 2026', '01-09-2026' -> '2026-09'.

### backend/app/crm_seed.py  (399 lines)

- `_now()`
- `_future_date(days)`
- `seed_crm_if_empty()` - Populate default CRM records if database is empty.

### backend/app/data/__init__.py  (0 lines)


### backend/app/data/categories.py  (77 lines)

- constant `_COMPILED` = [(k, re.compile(p)) for k, p in _CATEGORY_RULES]
- constant `_GOLD_NAME` = re.compile('\\bgold\\b', re.IGNORECASE)
- constant `_ETF_NAME` = re.compile('\\betf\\b|exchange traded', re.IGNORECASE)
- constant `_FOF_NAME` = re.compile('fund of fund|\\bfof\\b', re.IGNORECASE)
- constant `_INDEX_DEBT_NAME` = re.compile('gilt|bond|g-sec|sdl|debt|liquid|maturity', re.IGNORECASE)
- `normalise_category(category, scheme_name)` - Canonical key for a raw category label and scheme name.
- `needs_demat(category, scheme_name)` - True for exchange-traded gold units (need a demat account); FoFs do not.

### backend/app/data/insurance_plans.py  (160 lines)

Purpose: Illustrative insurance-plan research shortlist (curated October 2026).

- constant `RESEARCHED_ON` = '2026-10'

### backend/app/data/loader.py  (71 lines)

- constant `DEFAULT_DATA_DIR` = Path(__file__).resolve().parents[3] / 'data' / 'fundhorizon_mf_rag_dataset'
- `data_dir()`
- `load_metrics()`
- `eligible_funds(df, asof)` - Funds eligible for any shortlist.
- `asof_date()`
- `load_nav(scheme_code)` - Month-end NAV series (index = Timestamp) for a scheme.

### backend/app/db/__init__.py  (55 lines)

- `get_repository()` - Return the process-wide cached DatabaseRepository instance.
- `reset_repository_cache()` - Test helper to reset process-wide repo cache when swapping DB configs.

### backend/app/db/base.py  (190 lines)

- class `DatabaseRepository(ABC)` - Abstract persistence interface for Fund Horizon.
    - `.save_plan(request, result, plan_id, created_at, customer_id)` - Persist a planning calculation request and response.
    - `.list_customer_plans(customer_id, limit, offset)` - List plan summaries belonging to one customer.
    - `.count_customer_plans(customer_id)` - Return the number of plans belonging to one customer.
    - `.create_customer(name, email, mobile, password_hash, role, assigned_rm_id)` - Create a customer account. Returns the public customer record (no password hash).
    - `.get_customer_by_id(customer_id)` - Retrieve a customer by id, including the password hash (internal use).
    - `.get_customer_by_email(email)` - Retrieve a customer by lowercased email, including the password hash (internal use).
    - `.get_customer_by_mobile(mobile)` - Retrieve a customer by digits-only mobile, including the password hash (internal use).
    - `.list_customers(limit, offset, assigned_rm_id)` - List public customer records with plan counts, optionally filtered by assigned RM.
    - `.count_customers(assigned_rm_id)` - Return total customer count, optionally filtered by assigned RM.
    - `.update_customer(customer_id, fields)` - Update allowed customer fields (role, assigned_rm_id). Returns the public record.
    - `.delete_customer(customer_id)` - Permanently delete a customer row and its login sessions. Returns True if a row was removed.
    - `.create_auth_session(customer_id, token_sha256, expires_at)` - Persist a login session keyed by the SHA-256 of the bearer token.
    - `.get_auth_session(token_sha256)` - Retrieve a login session by token hash.
    - `.delete_auth_session(token_sha256)` - Delete a login session. Returns True if one was removed.
    - `.purge_expired_auth_sessions()` - Delete expired login sessions. Returns the number removed.
    - `.get_plan(plan_id)` - Retrieve a stored plan by its UUID string.
    - `.list_plans(limit, offset, search)` - List stored plans with pagination and optional search query.
    - `.count_plans()` - Return total count of stored plans.
    - `.delete_plan(plan_id)` - Delete a stored plan by id. Returns True if deleted, False if not found.
    - `.save_cas_session(payload, investor_name, total_value, xirr, session_id)` - Persist an anonymized CAS statement analysis session.
    - `.get_cas_session(session_id)` - Retrieve a stored CAS analysis session by its UUID string.
    - `.list_cas_sessions(limit, offset)` - List stored CAS sessions with pagination.
    - `.count_cas_sessions()` - Return total count of stored CAS analysis sessions.
    - `.upsert_funds(funds)` - Upsert fund scheme directory entries. Returns number of rows touched.
    - `.get_fund(scheme_code)` - Retrieve a fund scheme by scheme_code.
    - `.list_funds(limit, offset)` - List fund schemes with pagination.
    - `.upsert_metrics(metrics)` - Upsert calculated fund metrics. Returns number of rows touched.
    - `.get_metrics(scheme_code)` - Retrieve performance metrics for a scheme code.
    - `.get_db_info()` - Return status metadata about the database backend.

### backend/app/db/d1.py  (583 lines)

- `set_d1_database(db)` - Register the Cloudflare D1 database binding.
- `get_d1_database()` - Return the active Cloudflare D1 database binding if registered.
- `on_workers()` - Return True if running in Cloudflare Workers.
- class `D1Row(dict)` - Simulate sqlite3.Row with both dict and integer index access.
    - `.get(key, default)`
- class `D1Result()` - Result set wrapper from D1 statement execution.
    - `.fetchone()`
    - `.fetchall()`
- `execute(sql, params)` - Execute SQL with ? params on env.DB binding asynchronously.
- `fetchone(sql, params)`
- `fetchall(sql, params)`
- `executemany(sql, seq_of_params)`
- class `D1Repository(SQLiteRepository)` - D1 repository adapter for Cloudflare Workers.
    - `._db()`
    - `._first(sql, params)`
    - `._all(sql, params)`
    - `._run(sql, params)`
    - `.get_db_info()`
    - `.purge_expired()`
    - `.save_plan(request, result, plan_id, created_at, customer_id)`
    - `.update_plan(plan_id, request, result)`
    - `.get_plan(plan_id)`
    - `.list_plans(limit, offset, search)`
    - `.count_plans()`
    - `.delete_plan(plan_id)`
    - `.list_customer_plans(customer_id, limit, offset)`
    - `.count_customer_plans(customer_id)`
    - `.create_customer(name, email, mobile, password_hash, role, assigned_rm_id)`
    - `.get_customer_by_id(customer_id)`
    - `.get_customer_by_email(email)`
    - `.get_customer_by_mobile(mobile)`
    - `.list_customers(limit, offset, assigned_rm_id)`
    - `.count_customers(assigned_rm_id)`
    - `.update_customer(customer_id, fields)`
    - `.delete_customer(customer_id)`
    - `.create_auth_session(customer_id, token_sha256, expires_at)`
    - `.get_auth_session(token_sha256)`
    - `.delete_auth_session(token_sha256)`
    - `.purge_expired_auth_sessions()`
    - `.save_cas_session(payload, investor_name, total_value, xirr, session_id)`
    - `.get_cas_session(session_id)`
    - `.list_cas_sessions(limit, offset)`
    - `.count_cas_sessions()`
    - `.upsert_funds(funds)`
    - `.get_fund(scheme_code)`
    - `.list_funds(limit, offset)`
    - `.upsert_metrics(metrics)`
    - `.get_metrics(scheme_code)`

### backend/app/db/models.py  (96 lines)


### backend/app/db/postgres.py  (581 lines)

- `normalize_postgres_url(url)` - Normalize postgres URLs to use psycopg driver.
- `_orm_plan_summary(p)` - Shared plan-list summary shape used by list_plans and list_customer_plans.
- `_orm_customer_full(c)`
- `_orm_customer_public(c)`
- class `PostgresRepository(DatabaseRepository)` - PostgreSQL implementation of DatabaseRepository using SQLAlchemy 2.0.
    - `.init_schema()` - Create tables if they do not exist (useful for testing or initial setup).
    - `.get_session()`
    - `.save_plan(request, result, plan_id, created_at, customer_id)`
    - `.update_plan(plan_id, request, result)` - Replace the stored request/result for a plan, preserving created_at.
    - `.get_plan(plan_id)`
    - `.list_plans(limit, offset, search)`
    - `.count_plans()`
    - `.delete_plan(plan_id)`
    - `.list_customer_plans(customer_id, limit, offset)`
    - `.count_customer_plans(customer_id)`
    - `.create_customer(name, email, mobile, password_hash, role, assigned_rm_id)`
    - `.get_customer_by_id(customer_id)`
    - `.get_customer_by_email(email)`
    - `.get_customer_by_mobile(mobile)`
    - `.list_customers(limit, offset, assigned_rm_id)`
    - `.count_customers(assigned_rm_id)`
    - `.update_customer(customer_id, fields)`
    - `.delete_customer(customer_id)`
    - `.create_auth_session(customer_id, token_sha256, expires_at)`
    - `.get_auth_session(token_sha256)`
    - `.delete_auth_session(token_sha256)`
    - `.purge_expired_auth_sessions()`
    - `.save_cas_session(payload, investor_name, total_value, xirr, session_id)`
    - `.get_cas_session(session_id)`
    - `.list_cas_sessions(limit, offset)`
    - `.count_cas_sessions()`
    - `.upsert_funds(funds)`
    - `.get_fund(scheme_code)`
    - `.list_funds(limit, offset)`
    - `.upsert_metrics(metrics)`
    - `.get_metrics(scheme_code)`
    - `.get_db_info()`

### backend/app/db/refresh.py  (200 lines)

- constant `FUND_COLS` = ['scheme_code', 'isin_growth_or_payout', 'isin_reinvest', 'scheme_name', 'plan_raw', 'option_raw', 'latest_nav_date', 'amc', 'structure', 'category', 'plan', 'option', 'first_nav_date', 'last_nav_date', 'data_quality', 'extreme_return_flag', 'nav_adjustments', 'nav_shocks']
- constant `METRIC_COLS` = ['scheme_code', 'latest_nav', 'history_years', 'nav_points', 'ret_1m', 'ret_3m', 'ret_6m', 'ret_1y', 'cagr_3y', 'cagr_5y', 'cagr_7y', 'cagr_10y', 'max_drawdown_all', 'cagr_since_inception', 'vol_3y', 'sharpe_3y', 'sortino_3y', 'max_drawdown_3y', 'roll1y_min', 'roll1y_median', 'roll1y_max', 'roll1y_pct_positive', 'roll3y_min', 'roll3y_median', 'roll3y_max', 'roll3y_pct_positive', 'roll5y_min', 'rol ...
- constant `NAV_COLS` = ['scheme_code', 'nav_date', 'nav']
- constant `_DATE_COLS` = {'latest_nav_date', 'first_nav_date', 'last_nav_date'}
- constant `_INT_COLS` = {'nav_points'}
- constant `_BOOL_COLS` = {'extreme_return_flag'}
- `_none(value)`
- `_date(value)`
- `_bool(value)`
- `_float(value)`
- `_int(value)`
- `_field(column, value)`
- `_tuple(row, columns)`
- `fund_tuple(row)`
- `metric_tuple(row)`
- `nav_rows(scheme_code, frame)`
- `_copy(cur, table, columns, rows)`
- `sync(conn, data_dir, nav_batch)`

### backend/app/db/sqlite.py  (1054 lines)

- `get_default_db_path()`
- `db_path()`
- `get_default_connection()`
- class `SQLiteRepository(DatabaseRepository)` - SQLite implementation of DatabaseRepository.
    - `._get_connection()`
    - `._init_schema()`
    - `._all(sql, params)`
    - `._first(sql, params)`
    - `._run(sql, params)`
    - `.purge_expired()`
    - `.save_plan(request, result, plan_id, created_at, customer_id)`
    - `.update_plan(plan_id, request, result)` - Replace the stored request/result for a plan, preserving created_at.
    - `.get_plan(plan_id)`
    - `.list_plans(limit, offset, search)`
    - `.count_plans()`
    - `.delete_plan(plan_id)`
    - `.list_customer_plans(customer_id, limit, offset)`
    - `.count_customer_plans(customer_id)`
    - `.create_customer(name, email, mobile, password_hash, role, assigned_rm_id)`
    - `.get_customer_by_id(customer_id)`
    - `.get_customer_by_email(email)`
    - `.get_customer_by_mobile(mobile)`
    - `.list_customers(limit, offset, assigned_rm_id)`
    - `.count_customers(assigned_rm_id)`
    - `.update_customer(customer_id, fields)`
    - `.delete_customer(customer_id)`
    - `.create_auth_session(customer_id, token_sha256, expires_at)`
    - `.get_auth_session(token_sha256)`
    - `.delete_auth_session(token_sha256)`
    - `.purge_expired_auth_sessions()`
    - `.save_cas_session(payload, investor_name, total_value, xirr, session_id)`
    - `.get_cas_session(session_id)`
    - `.list_cas_sessions(limit, offset)`
    - `.count_cas_sessions()`
    - `.upsert_funds(funds)`
    - `.get_fund(scheme_code)`
    - `.list_funds(limit, offset)`
    - `.upsert_metrics(metrics)`
    - `.get_metrics(scheme_code)`
    - `.get_db_info()`
- `ttl_days()`
- `_parse_dt(value)`
- `_plan_summary(row)` - Shared plan-list summary shape used by list_plans and list_customer_plans.
- `expires_at(created_at)`
- `_is_expired(created_at)`
- `purge_expired()`
- `save_plan(request, result, customer_id)`
- `update_plan(plan_id, request, result)`
- `get_plan(plan_id)`
- `list_plans(limit, offset, search)`
- `count_plans()`
- `delete_plan(plan_id)`
- `list_cas_sessions(limit, offset)`
- `count_cas_sessions()`
- `get_db_info()`
- `save_cas_session(payload, investor_name, total_value, xirr, session_id)`
- `get_cas_session(session_id)`
- `list_customer_plans(customer_id, limit, offset)`
- `count_customer_plans(customer_id)`
- `create_customer(name, email, mobile, password_hash, role, assigned_rm_id)`
- `get_customer_by_id(customer_id)`
- `get_customer_by_email(email)`
- `get_customer_by_mobile(mobile)`
- `list_customers(limit, offset, assigned_rm_id)`
- `count_customers(assigned_rm_id)`
- `update_customer(customer_id, fields)`
- `delete_customer(customer_id)`
- `create_auth_session(customer_id, token_sha256, expires_at)`
- `get_auth_session(token_sha256)`
- `delete_auth_session(token_sha256)`
- `purge_expired_auth_sessions()`

### backend/app/db_crm_core.py  (181 lines)

- `init_crm_core_schema(conn)` - Create the CRM core tables if they do not exist yet.

### backend/app/db_crm_products.py  (540 lines)

- `_now()`
- `_new_id()`
- `init_crm_products_schema(conn)` - Create the CRM products & compliance tables if they do not exist yet.
- `_connect()`
- `ensure_crm_products_schema()` - Create W2 (and missing W1 core) tables on the configured SQLite DB.
- `_one(query, params)`
- `_all(query, params)`
- `_insert(table, data)`
- `_patch(table, row_id, fields)`
- `list_policies(household_id, customer_id)`
- `create_policy(data)`
- `get_policy(policy_id)`
- `patch_policy(policy_id, fields)`
- `list_fds(household_id, customer_id)`
- `create_fd(data)`
- `get_fd(fd_id)`
- `patch_fd(fd_id, fields)`
- `list_pms(household_id, customer_id)`
- `create_pms(data)`
- `get_pms(pms_id)`
- `patch_pms(pms_id, fields)`
- `get_kyc(customer_id)`
- `upsert_kyc(data)`
- `list_mandates(customer_id)`
- `create_mandate(data)`
- `get_mandate(mandate_id)`
- `patch_mandate(mandate_id, fields)`
- `list_consents(customer_id)`
- `upsert_consent(data)` - Upsert on (customer_id, purpose). ``granted`` is stored as 0/1; on grant sets ``granted_at`` and clears ``withdrawn_at``; on revoke does the reverse.
- `list_suitability(customer_id)`
- `create_suitability(data)`
- `list_disclosures(customer_id, opportunity_id)`
- `create_disclosure(data)`
- `get_customer(customer_id)`
- `get_customer_by_email(email)`
- `create_import_customer(name, email, mobile, password_hash, assigned_rm_id)`
- `get_household(household_id)`
- `create_household(name, rm_id)`
- `add_household_member(household_id, customer_id, role)`
- `set_household_primary(household_id, customer_id)`
- `rm_household_ids(rm_id)`
- `rm_customer_ids(rm_id)` - Customers an RM may act on: directly assigned, or members of their households.
- `get_household_for_scope(household_id)`

### backend/app/email_extract.py  (114 lines)

Purpose: Read an uploaded document and suggest the client, document type, subject and message for the email composer.

- constant `MAX_CHARS` = 6000
- constant `OCR_PAGES` = 2
- constant `NAME_RE` = re.compile("(?i:investor|client|account holder|name of (?:the )?(?:investor|holder)|holder|dear|name)(?i:\\s*name)?[ \\t]*[:\\-]?[ \\t]*((?i:mr|mrs|ms|shri|smt|dr)\\.?[ \\t]+)?([A-Z][A-Za-z.']+(?:[ \\t]+[A-Z][A-Za-z.']+){0,3})")
- constant `ACCOUNT_RE` = re.compile("Account:?[ \\t]*\\w+[ \\t]*-[ \\t]*([A-Za-z][A-Za-z .']+?)[ \\t]*-")
- constant `PAN_RE` = re.compile("^([A-Za-z][A-Za-z .']{2,60}?)[ \\t]*\\n[ \\t]*\\(?[A-Z]{5}\\d{4}[A-Z]\\)?", re.M)
- constant `PERIOD_RE` = re.compile('(?:as\\s*on|as\\s*of|for the (?:month|period|year)(?: of| ended)?|period)\\s*[:\\-]?\\s*(\\d{1,2}[-/ .][A-Za-z0-9]{1,9}[-/ .]\\d{2,4}|[A-Za-z]{3,9}\\s+\\d{4})', re.I)
- constant `_STOP` = {'name', 'investor', 'client', 'statement', 'account', 'folio', 'pan', 'email', 'address', 'date'}
- `_ocr()`
- `_ocr_image(img)`
- `_pdf_text(data)`
- `extract_text(name, data)`
- `suggest(name, text)`

### backend/app/engine/__init__.py  (0 lines)


### backend/app/engine/allocation.py  (86 lines)

- `band_by_name(name)`
- `equity_cap(years)` - Horizon cap on equity %: <3y 0; 3-5y 30; 5-7y 50; 7-10y 70; >=10y none.
- `asset_mix_for_goal(band_name, years)` - Equity/debt/gold/liquid % for a goal.
- `goal_allocation(band_name, years)` - Category-level allocation (%) for a goal of the given horizon.
- `to_asset_classes(cat_alloc)` - Collapse a category allocation to equity/debt/gold/liquid %.
- `weighted_allocation(items)` - Weighted average of category allocations; weights need not be normalised.

### backend/app/engine/analytics.py  (659 lines)

- `nav_at(s, ts)` - NAV on or immediately before timestamp ts. Returns NaN if before first date.
- `trailing_return(s, years, months)` - Trailing return over specified years or months.
- `cagr(s, years)` - Annualised CAGR over years (or full series length if years is None).
- `rolling_returns(s, window_years)` - Monthly-sampled rolling CAGR series for a given window in years.
- `rolling_return_stats(s, window_years)` - Summary statistics of rolling CAGR: min, median, max, pct_positive, and dispersion.
- `annualized_volatility(s, periods_per_year)` - Annualised volatility of percentage changes in NAV.
- `sharpe_ratio(cagr_val, ann_vol, rf)` - Annualised Sharpe ratio: (CAGR - rf) / volatility. Returns None if vol is negligible.
- `sortino_ratio(s, cagr_val, rf, periods_per_year)` - Annualised Sortino ratio using downside standard deviation.
- `_monthly_excess(s, rf)` - Monthly NAV returns minus the monthly risk-free rate (rf is an annual rate).
- `sharpe_monthly(s, rf)` - Annualised Sharpe: mean monthly excess return / its std, scaled by sqrt(12). Needs a month-end NAV series.
- `sortino_monthly(s, rf)` - Annualised Sortino: mean monthly excess / downside deviation (below rf), scaled by sqrt(12).
- `max_drawdown(s)` - Maximum peak-to-trough decline (negative or 0.0).
- `max_drawdown_duration(s)` - Find the longest underwater period and the duration of the deepest drawdown.
- `sip_xirr(s, pmt, cash_flows, years)` - Calculate annualised XIRR for a regular monthly SIP (or arbitrary cash flows).
- `xirr(cash_flows)` - Calculate annualised internal rate of return for arbitrary dated cash flows.
- constant `_RETURN_LIKE_ABS` = 1.0
- constant `_RETURN_LIKE_SHARE` = 0.9
- constant `_MIN_BENCH_MOVE` = 0.0001
- `_as_periodic_returns(s)` - NAV levels -> pct_change; already-return series (category medians) left as-is.
- `_compounded_capture(fund_rets, bench_rets)` - Geometric capture in percent, or None when the ratio is not meaningful.
- `capture_ratios(fund_series, benchmark_series)` - Compute upside and downside capture ratio of fund vs benchmark over common dates.
- `return_correlation_matrix(schemes_navs, threshold)` - Correlation matrix of monthly NAV returns and high-overlap pairs.
- `optimize_portfolio_weights(schemes_navs, min_weight, max_weight, rf)` - Illustrative alternative weights view via PyPortfolioOpt (Max Sharpe, Min Volatility, HRP).
- `beta(fund_series, benchmark_series)` - Compute Beta of fund vs benchmark: cov(R_p, R_b) / var(R_b).
- `jensen_alpha(cagr_p, cagr_b, beta_val, rf)` - Jensen's Alpha: CAGR_p - [rf + beta * (CAGR_b - rf)].
- `r_squared(fund_series, benchmark_series)` - R-squared (coefficient of determination): corr(R_p, R_b)^2.
- `tracking_error(fund_series, benchmark_series, periods_per_year)` - Annualized tracking error: std(R_p - R_b) * sqrt(periods_per_year).
- `information_ratio(cagr_p, cagr_b, te)` - Information ratio: (CAGR_p - CAGR_b) / tracking_error.
- `treynor_ratio(cagr_val, beta_val, rf)` - Treynor ratio: (CAGR_p - rf) / beta.
- `tenure_ratio(manager_start, as_of, window_years, fund_first_date)` - Ratio of manager tenure over measurement window (default 3Y or fund age if younger).

### backend/app/engine/cas.py  (1002 lines)

- constant `MAX_CAS_PDF_SIZE_BYTES` = 15 * 1024 * 1024
- class `CASValidationError(Exception)` - Raised when uploaded file fails initial validation (size, magic bytes, etc.).
- class `CASPasswordError(Exception)` - Raised when password provided for encrypted CAS is incorrect.
- class `CASParsingError(Exception)` - Raised when casparser fails to parse the document structure.
- `_get_doc_text_samples(doc, max_pages)` - Extract bounded text from up to max_pages of a pypdfium2 document.
- `resilient_detect_file_type(pdf_path, password, _doc)` - Identify the CAS issuer with deep heuristic fallback for diverse statement formats.
- `resilient_detect_cas_type(pdf_path, password, _doc)` - Identify whether statement is SUMMARY or DETAILED without failing on cover pages.
- `_apply_casparser_patches()` - Safely monkeypatch casparser's issuer detectors to handle real-world CAS PDFs.
- `normalize_cas_dict(parsed)` - Ensure parsed CAS data is a python dictionary and normalize Demat accounts into standard folios.
- `resolve_isin_metadata(isin)` - Resolve canonical scheme name, amfi code, and asset type from casparser_isin.
- `format_scheme_name(raw_name)` - Format all-uppercase scheme names into clean, readable title casing preserving acronyms.
- `infer_scheme_category(name, default_type)` - Infer standardized AMFI category from scheme name or asset type.
- `extract_cas_via_text_fallback(pdf_bytes, password)` - Fallback in-memory text extractor for custom, aggregator, or non-standard CAS PDFs.
- `parse_cas_pdf_bytes(pdf_bytes, password, max_size)` - Parse a CAS PDF strictly in memory.
- `build_isin_lookup(metrics_df)` - Build fast lookup mapping normalized ISIN to scheme metrics row.
- `infer_asset_class(cat, scheme_name)` - Infer high-level asset class (equity, debt, hybrid, commodities, cash) from cat or name.
- `analyze_cas_data(cas_dict, metrics_df, target_band)` - Extract portfolio holdings, compute folio and overall XIRRs, and analyze asset allocation.

### backend/app/engine/finmath.py  (115 lines)

- `monthly_rate(annual)` - Effective monthly rate: (1+annual)^(1/12) - 1. Conservative vs annual/12.
- `inflate(amount, rate, years)` - amount * (1+rate)^years.
- `fv_lumpsum(pv, annual_rate, years)` - pv * (1+annual_rate)^years.
- `sip_fv_factor(r, n, due, step_up)` - Future value of a SIP of Rs 1/month for n months at monthly rate r.
- `sip_fv(pmt, r, n, due, step_up)` - FV = pmt * sip_fv_factor. Ordinary annuity by default (matches textbook anchor).
- `required_sip(target, r, n, due, step_up, existing_fv)` - Monthly SIP (first-year amount) needed to reach `target` after crediting `existing_fv`.
- `growing_annuity_due_pv(first_payment, growth, rate, n)` - PV of n payments, first at t=0, growing at `growth`, discounted at `rate`.
- `level_annuity_pv(payment, rate, n, due)` - PV of n equal annual payments (ordinary by default).
- `retirement_corpus(annual_expense_today, inflation, years_to_retirement, post_return, years_in_retirement)` - Corpus needed at retirement.
- `indian_format(amount)` - Format as Indian digit grouping, e.g. 1234567 -> '₹12,34,567'.

### backend/app/engine/funds.py  (341 lines)

- constant `_FEE_STACKED_FOF` = re.compile('(?:etf.+(?:fof|fund of fund)|(?:fof|fund of fund).+etf|passive fund of fund)', re.IGNORECASE)
- constant `_FOF_NAME` = re.compile('fund of fund|\\bfof\\b', re.IGNORECASE)
- constant `_CAPPED_RETURN_KEYS` = frozenset({'cagr_5y_or_3y', 'cagr_3y', 'roll3y_median', 'roll1y_median'})
- `is_fee_stacked_fof(name)` - True for FoF-over-ETF (or named passive FoF) schemes whose expenses stack.
- `is_fof(name)`
- `_weights_for(cat, custom_weights)`
- `_cagr_cap_for_row(cat, name)`
- `_apply_return_caps(s, df, cat)` - Winsorise recent-return metrics for gold and fee-stacked FoFs.
- `_metric_series(df, key, cat)` - Higher-is-better series for a scoring metric key.
- `is_income_category(cat)`
- `min_history(cat, a)`
- `_drop_fee_stacked_if_alternative(pool)` - Prefer non-ETF-FoF schemes when the category still has a viable alternative.
- `score_pool(pool, cat, custom_weights)` - Pool with `score` (0-1) plus `_top_*` columns (rank as 'top N%'); unscored rows dropped.
- `candidate_pool(df, cat, a, custom_weights)` - Eligible funds of a canonical category passing history, demat and data quality rules, scored.
- `_pct(v, digits)`
- `_top_label(row, key, suffix)`
- `explain_fund(row, cat)` - Template-generated reasons from the numbers (no LLM). Matches the consistency-first score.
- `_num(v)`
- constant `_METRIC_COLS` = ['ret_1y', 'cagr_3y', 'cagr_5y', 'cagr_10y', 'vol_3y', 'sharpe_3y', 'max_drawdown_3y', 'history_years', 'roll3y_median']
- `_pick_to_dict(row, cat, weight, sleeve)`
- `select_funds(category_weights, df, a)` - Pick the top fund per category, honouring AMC cap, min weight and max fund count.
- `_merge_small(picks, sel)` - Merge funds below min weight, then the smallest while count exceeds max_funds.
- `rank_category_funds(cat, df)` - Rank all clean schemes in a category using the same consistency-first composite as the plan.

### backend/app/engine/insurance.py  (59 lines)

- `term_need(age, retirement_age, monthly_income, investments, liquid, liabilities, ins, dependents)` - Human-life-value term-cover need.
- `health_target(age, dependents, ins)` - Health cover target: base, plus extra if age > health_extra_age or dependents >= N.

### backend/app/engine/insurance_suggest.py  (84 lines)

- `_inr_short(v)`
- `_block(kind, gap, plans, pick_reason)`
- `suggest_term_cover(term_gap, age, dependents)` - Illustrative term-plan shortlist, or None when there is no term gap.
- `suggest_health_cover(health_gap, age, dependents, health_target)` - Illustrative health-plan shortlist, or None when there is no health gap.
- `suggest_cover_plans(client, insurance)` - {'term': block|None, 'health': block|None} for the plan payload.

### backend/app/engine/montecarlo.py  (122 lines)

- constant `ASSETS` = ['equity', 'debt', 'gold', 'liquid']
- `_corr_matrix(c)`
- `draw_returns(years, mc, method, historical_returns)` - Simple annual returns, shape (sims, years, 4). Deterministic given mc['seed'].
- `simulate(mix_pct, years, initial, sip, step_up, target, mc, draws, method, historical_returns)` - Simulate a goal. Returns probability of reaching `target`, P10/P50/P90 end values and the year-by-year percentile fan (length years+1, including year 0).
- `sip_for_success(mix_pct, years, initial, step_up, target, mc, goal_prob, method, historical_returns)` - Smallest monthly SIP (rupees) with success >= goal_prob (default config), by bisection.

### backend/app/engine/pipeline.py  (158 lines)

- constant `_EMPTY_ASSET` = {'equity': 0.0, 'debt': 0.0, 'gold': 0.0, 'liquid': 0.0}
- `_empty_stress()`
- `_category_to_fund(funds)`
- `_fallback_fund(funds, cat)` - If a goal category was merged away, land rupees on the same sleeve, never on equity when the source category is defensive.
- `assign_goal_sips(funds, goals)` - Paint each fund's suggested SIP from per-goal sleeves, not the blended mix.
- `build_full_plan(req, eligible)` - profile -> goal plan -> portfolio allocation -> fund shortlist -> stress test.

### backend/app/engine/planning.py  (312 lines)

- constant `DEFAULT_MIN_YEARS_IN_RETIREMENT` = 20
- `cashflow(client)` - Monthly surplus, savings rate and net-worth statement.
- `emergency_fund(client, a)` - Target = months x (expenses + EMI); months 6 (9 for variable income). Gap closes at a share of the monthly surplus.
- `insurance_plan(client, a)`
- `cap_earmarks(amounts, cap)` - Scale earmarks so their sum does not exceed declared investments.
- `_expected_return(mix_pct, a)`
- `_years_in_retirement(client, a)` - Years the retirement corpus must last. Floored so a late retirement age is not a 5-year plan.
- `_future_cost(goal, client, a)` - (future cost or retirement corpus, annual spending today used for retirement else target, years in retirement or None).
- `_req_sip(future, ret, years, existing, step_up, grow_at)`
- `_earmark_growth(goal_return, a)` - Grow earmarks at the more conservative of the goal mix and the debt planning rate.
- `goal_base(goal, client, band, a, step_up, earmarked, emergency)` - Unfunded goal maths: allocation, future cost, expected return, required SIP.
- `_levers(g, budget, a)` - Ways to close a SIP shortfall, recalculated: longer horizon, step-up, lower target.
- `fund_goals(goals, surplus, a)` - Fund by priority (1 first, then shorter horizon). Adds allocated_sip, shortfall, status, levers (when underfunded).
- `add_monte_carlo(g, a)` - Attach success probability at the funded SIP, P10/P50/P90, fan and SIP for target success.
- `rebalancing_rules(a)`
- `_split_fund(base, reserved, other_budget, a)` - Fund emergency-type goals from the reserved EF share; all other goals from leftover surplus.
- `build_plan(client, goals, band, assumptions, step_up, post_tax_marginal, extra_surplus)` - Assemble the complete planning section (without fund selection).

### backend/app/engine/portal.py  (414 lines)

- constant `_DISCLAIMER` = 'This is an illustration, not a recommendation.'
- constant `_DECLARED_LABEL` = 'As declared in your plan inputs — not live market values.'
- constant `_BUCKETS` = ('equity', 'debt', 'gold', 'liquid')
- constant `_BAND_EQUITY` = {b['name']: float(b['equity']) for b in load_allocation()['bands']}
- constant `_STATUS_LABELS` = {'funded': 'Fully funded', 'partially_funded': 'Partially funded', 'unfunded': 'Not funded'}
- `_pct_to_frac(v)` - Defensive percent -> fraction: values above 1 are divided by 100.
- `_int(v)`
- `_opt_float(v)`
- `_inr(v)`
- `_today()`
- `_client_name(stored_request)`
- `_allocation_fractions(result)`
- `_target_date(as_of, years)`
- `_goal_progress(goal)`
- `_goal_view(goal, as_of)`
- `_gaps(planning)`
- `_next_step(planning, goals)`
- `_alerts(planning, goals)`
- `build_dashboard(plan_id, row)` - Portal dashboard view for one stored plan.
- `_diversification(result)`
- `_health_context(result, planning, goals)`
- `_improvement(key, ctx)`
- `build_health(plan_id, row)` - Financial-health scores (0-100) plus the three weakest areas to work on.
- `build_analytics(plan_id, row)` - Allocation, category and AMC mix for one stored plan.
- `recompute_plan(row, body, eligible)` - Merge a partial patch over the stored inputs, revalidate and rebuild.

### backend/app/engine/profiling.py  (263 lines)

- constant `WEIGHTS` = {'age': 0.2, 'income_stability': 0.15, 'dependents': 0.1, 'savings_rate': 0.15, 'emergency_fund': 0.15, 'net_worth': 0.1, 'debt_burden': 0.1, 'insurance': 0.05}
- constant `STABILITY` = {EmploymentType.govt_psu: 100, EmploymentType.salaried_private: 75, EmploymentType.business_professional: 55, EmploymentType.freelance_variable: 45, EmploymentType.retired_none: 25}
- constant `MISMATCH_GAP` = 20.0
- constant `ACTION_EMERGENCY` = 'Build emergency fund first'
- constant `ACTION_TERM_GAP` = 'Bridge term life insurance cover shortfall'
- constant `ACTION_HEALTH_GAP` = 'Procure dedicated health insurance cover'
- `_step(value, table, floor)` - First (threshold, score) with value >= threshold; lower bound inclusive. Else floor.
- `score_age(age)` - <=30:100; 31-40:85; 41-50:65; 51-60:40; >60:20.
- `score_dependents(n)`
- `score_savings_rate(rate)` - >=40%:100; [30,40):85; [20,30):70; [10,20):50; [0,10):30; <0:10.
- `score_emergency_months(m)` - >=12:100; [6,12):85; [3,6):55; [1,3):30; <1:10.
- `score_net_worth_multiple(x)` - >=5:100; [3,5):80; [1,3):55; [0,1):35; <0:10.
- `score_debt_burden(ratio)` - <10%:100; [10,20):80; [20,35):55; [35,50):30; >=50:10.
- `score_term_adequacy(multiple)` - Term adequacy = term cover / annual income. >= 15x: 100; [10, 15): 80; [7, 10): 60; [5, 7): 40; < 5 (including none): 20.
- `score_health_cover(cover)` - >= 25L: 100; [10L, 25L): 60; < 10L (including none): 20.
- `score_insurance(term_cover, annual_income, health_cover)`
- `band_for(score)` - Band row from allocation.yaml for a score. Lower inclusive, upper exclusive, top band inclusive [80, 100].
- `_zero_income_metrics(client, outgo, nw)` - Savings rate, NW multiple and debt burden when monthly income is 0.
- `risk_capacity(client, assumptions)` - Weighted capacity score with a per-factor breakdown.
- `risk_tolerance(answers)` - tolerance = (mean(option scores) - 1)/4 x 100. Raises ValueError on bad/missing answers.
- `build_profile(client, answers, assumptions)` - Combine capacity and tolerance into the final ProfileResult dict.

### backend/app/engine/stress.py  (87 lines)

- `_category_median_returns(codes, min_funds)`
- `category_median_series(df, cat, min_funds)`
- `stress_test(funds, df, a)` - funds: picks with scheme_code, cat, weight_pct. df: eligible funds (for category medians).

### backend/app/engine/tax.py  (293 lines)

- constant `SENIOR_AGE` = 60
- constant `SUPER_SENIOR_AGE` = 80
- class `TaxInputs()` - Everything the regime maths needs. Build with `inputs_from_profile`.
    - `.age_band()`
- `_slab_tax(taxable, slabs)` - Progressive tax: slabs are [upper_bound or None, rate].
- `slab_tax(taxable, regime, age_band, rules)` - Tax on taxable income before rebate, surcharge and cess.
- `_surcharge_rate(income, table)`
- `surcharge(tax, income, regime, age_band, rules)` - Surcharge on `tax` for total `income`, with marginal relief at each threshold.
- `hra_exemption(i, rules)` - HRA exemption (old regime): least of HRA received, rent less 10% of basic, 50% / 40% of basic.
- `employer_nps_deduction(i, regime, rules)`
- `deductions(i, regime, extra, rules)` - Deductions allowed under the regime. `extra` adds hypothetical amounts, e.g. {"80c": 50000}.
- `capital_gains_tax(i, rules)` - Special-rate tax on gains realised this year (equity-oriented): 20% STCG, 12.5% LTCG above 1.25 lakh.
- `regime_tax(i, regime, extra, rules)` - Full tax under one regime ("old" or "new").
- `marginal_rate(i, regime, extra, rules, step)` - Tax on the next 10,000 of income, as a share, including surcharge and cess. Zero inside the rebate zone.
- `_breakeven(i, target, rules)` - Extra old-regime deductions (beyond those already claimed) that bring old tax down to `target`.
- `compare_regimes(i, rules)` - Old vs new regime. `breakeven_extra_deductions` = extra deductions the old regime would need to match the new.
- `post_tax_returns(asset_returns, years, marginal, rules)` - After-tax planning return for equity / debt / gold / liquid over a goal horizon.
- `apply_post_tax(a, years, marginal, rules)` - Copy of the assumptions with planning returns and simulation means lowered to after-tax values.
- `tax_tag_for_category(cat, needs_demat)` - How a fund of this canonical category is taxed (shown beside every shortlisted fund).

### backend/app/engine/tax_nudges.py  (339 lines)

- constant `LONG_GOALS` = {'retirement', 'child_education', 'child_marriage', 'home', 'custom'}
- constant `SHORT_HORIZON_YEARS` = 3
- `_inr(v)`
- `_label(rules, key)`
- `_saving(i, regime, extra, rules)`
- `_nudge(**kw)`
- `_has_long_goal(goals)`
- `_only_short_goals(goals)`
- `build_nudges(i, profile, goals, regime, comparison, rules)` - Nudges for the regime in force (`regime` = "old" or "new").
- `rank_nudges(out)` - Sort by estimated saving, number the nudges and attach display names for the learn links.
- `apply_nudges(i, regime, nudges, apply_ids, rules)` - Tax after applying the switched-on deduction nudges, for the regime in force.

### backend/app/engine/tax_plan.py  (116 lines)

- constant `SALARIED` = {'govt_psu', 'salaried_private', 'retired_none'}
- constant `DEFAULT_BASIC_SHARE` = 0.4
- `inputs_from_profile(age, employment_type, tp)` - Map the customer's TaxProfile (dict) to TaxInputs. Amounts are yearly rupees.
- `_bracket_nudges(age, tp, goals, rules)` - Simplified nudges when only the tax bracket is known: savings are amount x bracket (with cess).
- `build_tax_section(age, employment_type, tax_profile, goals, switches)` - The `tax` block of a plan. `goals`: [{"name", "type", "years"}]; `switches`: TaxSwitches dict.

### backend/app/finance_calc.py  (252 lines)

- constant `EXPECTED_RETURN` = 0.1
- constant `MAX_CSV_BYTES` = 2000000
- constant `MAX_CSV_ROWS` = 20000
- constant `STMT_SUFFIX` = ' (from statement)'
- constant `CATEGORY_WORDS` = {'Food': ('swiggy', 'zomato', 'grocer', 'bigbasket', 'blinkit', 'zepto', 'restaurant', 'cafe', 'dominos', 'mcdonald'), 'Travel': ('uber', 'ola ', 'irctc', 'indigo', 'flight', 'fuel', 'petrol', 'diesel', 'metro', 'fastag', 'redbus'), 'Home': ('rent', 'electric', 'bescom', 'maintenance', 'gas ', 'water', 'broadband', 'society'), 'Shopping': ('amazon', 'flipkart', 'myntra', 'ajio', 'nykaa', 'meesho') ...
- constant `INCOME_WORDS` = ('salary', 'payroll', 'interest credit', 'dividend', 'refund')
- `category_for(desc)`
- `_amount(v)`
- `_month(v)`
- `parse_statement(text)` - Bank statement CSV -> monthly averages. Needs a date column and either debit+credit columns or one signed amount column.
- constant `_DATE` = '(\\d{1,2}[-/ ](?:\\d{1,2}|[A-Za-z]{3})[-/ ]\\d{2,4})'
- constant `_AMT` = re.compile('-?[\\d,]+\\.\\d{2}')
- `pdf_to_csv(data, password)` - Bank statement PDF -> CSV text that parse_statement reads. Text PDFs only (no scans).
- `payoff(balance, apr, emi, extra)` - Months and total interest to clear a loan paying `emi + extra` a month. None if the payment never covers the interest.
- `debt_plan(debts)` - Per loan: payoff now and with 10% more each month. Listed highest rate first (the order that saves most interest).
- `emi_for(principal, apr, years)`
- `afford(income, outgo, existing_emi, new_emi)` - Would a new monthly payment fit? Comfortable up to 30% of income in EMIs, stretch up to 40%, beyond that too high.
- `goal_plan(goals)` - Monthly SIP each goal needs, at an illustrative 10% a year, after crediting what is already saved for it.
- `tax_view(age, gross_annual, ded_80c)`
- `bills_ics(bills, today)` - Monthly repeating calendar events for every bill or EMI that has a due day.
- `report_pdf(sm, prev, month)`

### backend/app/hrms_db.py  (249 lines)

- `get_db_path()`
- constant `DB_PATH` = get_db_path()
- `_utcnow()`
- `get_db()`
- `init_hrms_tables()` - Idempotently create all HRMS tables and indexes.
- `calculate_salary_breakdown(annual_ctc)` - Calculate monthly earnings and statutory deductions from annual CTC (in INR).

### backend/app/mailer.py  (56 lines)

- constant `RESEND_URL` = 'https://api.resend.com/emails'
- class `MailerError(Exception)` - Email could not be sent. ``configured`` is False when env config is missing.
- `send_email(to, subject, text, attachments, scheduled_at, headers, html)` - Send a message with optional (filename, bytes) attachments. Returns Resend's email id.

### backend/app/main.py  (375 lines)

- `_flag(name, default)`
- `_int_env(name, default)`
- `_readable(err)`
- `_client_ip(request)`
- class `InProcessRateLimiter()` - Sliding-window limiter. No extra process or paid service.
    - `.allow(bucket, key, max_requests, window_s)`
- `_plan_post(path)`
- `_plan_get_recompute(path, request)`
- `lifespan(app)`
- `create_app()`

### backend/app/mcp_oauth.py  (297 lines)

Purpose: OAuth 2.1 for the Fund Horizon MCP server, so Claude on the web and phones can connect with "Add custom connector".

- constant `ACCESS_DAYS` = 1
- constant `REFRESH_DAYS` = 90
- constant `CODE_SECONDS` = 300
- constant `LOCK_AFTER` = 5
- constant `LOCK_MINUTES` = 15
- constant `MAX_CLIENTS` = 5000
- `base_url()` - Public origin of this API. Fixed from config, never taken from the request (no host-header spoofing).
- `resource_metadata_url()`
- `_db()`
- `_sha(s)`
- `_now()`
- `_json(data, status)`
- `_oerr(code, desc, status)`
- `protected_resource()` [route GET /.well-known/oauth-protected-resource]
- `authorization_server()` [route GET /.well-known/oauth-authorization-server]
- `_valid_redirect(uri)`
- `register(request)` [route POST /oauth/register]
- `_client(client_id)`
- constant `_PAGE` = '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n<title>Connect Fund Horizon</title><style>\n@font-face{{font-family:"Google Sans";font-weight:400;src:url(/oauth/font/GoogleSans-Regular.ttf) format("truetype")}}\n@font-face{{font-family:"Google Sans";font-weight:700;src:url(/oauth/font/GoogleSans-Bold.ttf) format("true ...
- `font(name)` [route GET /oauth/font/{name}] - The project's own Google Sans (same files the PDFs use), so the sign-in page matches the rest of Fund Horizon.
- constant `_PARAMS` = ('client_id', 'redirect_uri', 'code_challenge', 'state', 'scope', 'resource')
- `_page(p, client, error, status)`
- `_validate(p)`
- `authorize_form(request)` [route GET /oauth/authorize]
- `authorize_submit(request)` [route POST /oauth/authorize]
- `_issue(staff, client_id, label)`
- `_active(row)` - Any active account may connect: staff get every tool, customers only their own My money tools (enforced in mcp_server).
- `_staff(customer_id)`
- `token(request)` [route POST /oauth/token]

### backend/app/mcp_server.py  (817 lines)

Purpose: Fund Horizon MCP server (Model Context Protocol, streamable HTTP, JSON responses) at ``POST /mcp``.

- constant `SERVER_INFO` = {'name': 'fund-horizon', 'title': 'Fund Horizon', 'version': '1.0.0'}
- constant `PROTOCOLS` = ('2025-06-18', '2025-03-26', '2024-11-05')
- constant `MAX_CHARS` = 60000
- constant `MAX_BINARY` = 8000000
- constant `IST` = ZoneInfo('Asia/Kolkata')
- constant `INSTRUCTIONS` = "Fund Horizon is a PMS (portfolio management services) and mutual fund research and operations platform.\nRules for answering with this server:\n- Report only figures returned by tools. Quote the as-on / as-of date that came with them. Never estimate, fill gaps or recall numbers from memory.\n- If a value is null or a cell is empty, say it is not available and give the reason the tool returned (fu ...
- `_t(name, description, props, required, method, path, query, body, write, binary)`
- constant `S` = {'type': 'string'}
- constant `I` = {'type': 'integer'}
- constant `B` = {'type': 'boolean'}
- constant `LIM` = {'type': 'integer', 'minimum': 1, 'maximum': 200, 'description': 'Rows to return (max 200).'}
- constant `OFF` = {'type': 'integer', 'minimum': 0, 'description': 'Rows to skip (paging).'}
- constant `CODE` = {'type': 'string', 'description': 'AMFI scheme code, e.g. 108466.'}
- constant `FILE` = {'type': 'string', 'description': 'File content, base64 encoded.'}
- constant `BY_NAME` = {t['name']: t for t in TOOLS}
- constant `CUSTOM` = [{'name': 'pms_strategies', 'description': 'List/filter PMS strategies from APMI (latest complete month): search, approach, provider, recommended_only, sort, paging. Returns total, as_on and the requested page; never the whole universe at once.', 'inputSchema': {'type': 'object', 'additionalProperties': False, 'properties': {'search': S, 'provider': S, 'approach': {**S, 'description': 'e.g. Equity ...
- constant `ALL_TOOLS` = [{k: v for k, v in t.items() if k in ('name', 'description', 'inputSchema')} for t in TOOLS + CUSTOM]
- constant `WRITE_TOOLS` = {t['name'] for t in TOOLS + CUSTOM if t['write']}
- `_stamp()`
- `_shrink(data, limit)` - Trim the largest list until the JSON fits; report exactly what was cut.
- `_ok(endpoint, data, extra_content)`
- `_err(msg)`
- `_from_response(endpoint, r, name)`
- `_client(request, token)`
- `_decode(b64)`
- `_run_route(c, tool, args)`
- `_pms_strategies(c, a)`
- `_widgets(pdf)`
- `_form_pdf(c, url)`
- `_form_fields(c, a)`
- `_form_fill(c, a)`
- `_portfolio_screen(c, a)`
- `_valuation_upload(c, a)`
- constant `CUSTOM_RUN` = {'pms_strategies': _pms_strategies, 'form_fields': _form_fields, 'form_fill': _form_fill, 'portfolio_screen': _portfolio_screen, 'valuation_upload': _valuation_upload}
- constant `DENY_PREFIXES` = ('/api/mcp', '/api/auth', '/mcp', '/docs', '/redoc', '/openapi', '/health', '/api/backoffice/staff')
- constant `CONFIRM_METHODS` = {'PUT', 'PATCH', 'DELETE'}
- constant `CONFIRM_WORDS` = ('approve', 'discard', 'remove', 'delete', 'purge', 'reset', 'revoke', 'archive', 'provision')
- `_schema_props(spec, schema)`
- `_operations(app)`
- `_public(op)`
- `_api_catalog(request, a)`
- `_audit(user_id, method, path, status, args, before)`
- `_api_call(c, request, staff, a)`
- `_audit_log(request, staff, a)`
- constant `ALL_TOOLS` = [{k: v for k, v in t.items() if k in ('name', 'description', 'inputSchema')} for t in TOOLS + CUSTOM]
- constant `WRITE_TOOLS` = {t['name'] for t in TOOLS + CUSTOM if t['write']}
- constant `CUSTOMER_NAMES` = {'my_finance', 'my_finance_rates', 'my_finance_add'}
- constant `STAFF_TOOLS` = [t for t in ALL_TOOLS if t['name'] not in CUSTOMER_NAMES]
- constant `CUSTOMER_TOOLS` = [t for t in ALL_TOOLS if t['name'] in CUSTOMER_NAMES]
- constant `CUSTOMER_INSTRUCTIONS` = "You are connected to the customer's own Fund Horizon 'My money'. Use my_finance for their numbers and my_finance_rates for official rates. Report only figures the tools return, with their dates; if a figure is missing say so and ask for it. Ask the `missing` questions when they matter to the answer. Before my_finance_add, state exactly what will be added and wait for a clear yes. You can see only ...
- `call_tool(request, token, staff, name, args, customer)`
- `_rpc_error(id_, code, msg)`
- `_handle(request, token, staff, msg, customer)`
- `_bearer(request)`
- `mcp_endpoint(request)` [route POST /mcp]
- `mcp_get()` [route GET /mcp]
- `_db()`
- `_touch(token)`
- class `TokenCreate(BaseModel)`
    - field `label`: str
    - field `days`: int
- `create_token(body, staff)` [route POST /api/mcp/tokens]
- `list_tokens(staff)` [route GET /api/mcp/tokens]
- `revoke_token(token_id, staff)` [route DELETE /api/mcp/tokens/{token_id}]
- constant `MAX_TOKENS_PER_USER` = 25
- `_new_token(staff, label, days)`
- `build_connector(server_url, token, who)` - A .mcpb file: Claude Desktop installs it on double-click. The token is baked in, so the person pastes nothing.
- class `ConnectorRequest(BaseModel)`
    - field `days`: int
- `download_connector(staff, body)` [route POST /api/mcp/connector] - Create a token and return the personalised one-click connector (.mcpb).

### backend/app/models/__init__.py  (8 lines)


### backend/app/models/crm_core.py  (197 lines)


### backend/app/models/crm_phase3.py  (121 lines)


### backend/app/models/crm_products.py  (157 lines)


### backend/app/models/learn.py  (100 lines)


### backend/app/rag/__init__.py  (5 lines)

Purpose: RAG (Retrieval-Augmented Generation) package for mutual fund scheme knowledge base.


### backend/app/rag/qa.py  (164 lines)

- `fmt_pct(val)`
- `fmt_num(val)`
- `fallback_keyword_search(query, top_k)` - Scan in-memory metrics CSV for keyword matches if Chroma collection is empty.
- `answer_query(query, filters, top_k)` - Retrieve schemes and synthesize a structured, verifiable answer with cited sources.

### backend/app/rag/store.py  (194 lines)

- `get_chroma_dir()` - Return persistent directory for ChromaDB storage.
- `get_embedding_model()` - Lazy-load fastembed BAAI/bge-small-en-v1.5 embedding model.
- `get_chroma_client()` - Get persistent Chroma client.
- `get_collection()` - Get or create the fundhorizon_schemes collection.
- `parse_frontmatter(content)` - Extract YAML frontmatter fields from markdown text.
- `ingest_documents(docs_dir, limit, batch_size)` - Ingest markdown files from schemes_md into ChromaDB with fastembed.
- `search_schemes(query, filters, top_k)` - Search for relevant schemes using semantic embedding similarity and optional metadata filters.

### backend/app/repo_crm_core.py  (1140 lines)

- constant `PRODUCT_TABLES` = ('insurance_policies', 'fixed_deposits', 'pms_accounts', 'kyc_records', 'mandates', 'consents', 'suitability_records', 'disclosure_logs')
- constant `_AUDIT_COLUMNS` = (('created_by', 'VARCHAR(36)'), ('updated_by', 'VARCHAR(36)'), ('updated_at', 'VARCHAR(50)'))
- constant `_PRODUCT_EXTRA_COLUMNS` = {'mandates': (('valid_until', 'VARCHAR(10)'),), 'suitability_records': (('score', 'FLOAT'), ('answers', 'TEXT'), ('review_due', 'VARCHAR(10)'), ('max_riskometer', 'INTEGER'))}
- constant `_PRODUCT_UNIQUE` = (('uq_mandates_umrn', 'mandates', 'umrn'), ('uq_policies_policy_no', 'insurance_policies', 'policy_no'))
- constant `_LEGACY_WON_STAGES` = ('closed', 'renewed', 'reinvested')
- constant `IST` = timezone(timedelta(hours=5, minutes=30))
- class `CrmCoreError(ValueError)` - Constraint violation with a machine-friendly code.
- class `Page()` - Pagination/sort/search request; ``total`` is filled in by list methods.
- `_utcnow()`
- `month_start_utc()` - Start of the current calendar month in IST, as a UTC ISO timestamp (matches ``closed_at``).
- `ist_day_utc(day, end)` - 'YYYY-MM-DD' (an IST calendar day) -> UTC ISO timestamp of its start, or of the start of the next day when ``end``.
- `today_ist()`
- `_new_id()`
- `_row(model)`
- `_resolve_url()`
- `_add_missing_columns(engine, tables)`
- `_harden_core(engine)`
- `ensure_products_hardening()` - Add audit columns + unique business keys to the W2 tables (once they exist).
- constant `RELATION_FOR_ROLE` = {'primary': 'self', 'spouse': 'spouse', 'child': 'child', 'dependent': 'dependent', 'other': 'other'}
- `_backfill_contacts(engine)` - Give every existing household member a contact row (idempotent).
- `_ensure_contact(s, household_id, customer_id, role, actor_id)`
- `_get_engine()`
- `_session()`
- `_page(s, stmt, model, page, search_cols)` - Apply q/sort/limit/offset; fills ``page.total``. Returns scalars.
- `rm_ids(rm)` - Normalise a viewer (one RM id or a team) to a list for ``IN`` clauses.
- `_scope_customers(col, rm)` - Predicate: ``col`` is a customer in a household owned by ``rm`` (primary or member).
- `_opp_visible(rm)`
- `_case_visible(rm)`
- `_activity_visible(rm)`
- `_str(v)`
- `_audit(s, entity, entity_id, actor_id, old, new)`
- `_create(s, model, entity, actor_id, **values)`
- `_update(s, model, entity, rec_id, fields, allowed, actor_id)`
- class `CrmCoreRepository()` - CRUD for the CRM core tables.
    - `.scope_ids(rm)` - (household ids, customer ids) an RM (or a team) can see — a few queries, no per-row lookups.
    - `.customer_names(ids)`
    - `.household_names(ids)`
    - `.customer_memberships(customer_id)`
    - `.create_household(name, primary_customer_id, rm_id, notes, actor_id)`
    - `.get_household(household_id)`
    - `.list_households(rm_id, ids, page)`
    - `.update_household(household_id, fields, actor_id)`
    - `.add_household_member(household_id, customer_id, role, actor_id)`
    - `.list_household_members(household_id)`
    - `.count_household_members(household_id)`
    - `.member_counts(household_ids)`
    - `.create_lead(name, email, mobile, source, status, assigned_rm_id, notes, actor_id)`
    - `.get_lead(lead_id)`
    - `.list_leads(status, statuses, assigned_rm_id, viewer_rm_id, sources, created_from, created_to, page)`
    - `.update_lead(lead_id, fields, actor_id)`
    - `.count_created_since(since)` - Rows created after each given UTC ISO timestamp, keyed by CRM tab (households, contacts, leads, ...).
    - `.crossword_played(last10)` - True when a crossword-game lead already exists for this mobile (matched on its last 10 digits).
    - `.delete_lead(lead_id, actor_id)` - Hard-delete a lead and its activities; leaves an audit row.
    - `.delete_household(household_id, actor_id)` - Hard-delete a household and related members, contacts, activities, opportunities; leaves audit rows.
    - `.delete_contact(contact_id, actor_id)` - Hard-delete a contact; leaves audit row.
    - `.delete_opportunity(opportunity_id, actor_id)` - Hard-delete an opportunity and its activities; leaves audit row.
    - `.delete_activity(activity_id, actor_id)` - Hard-delete an activity/task; leaves audit row.
    - `.delete_case(case_id, actor_id)` - Hard-delete a case/grievance and its activities; leaves audit row.
    - `.convert_lead(lead_id, actor_id, owner_rm_id, password_hash, household_id, household_name, member_role)` - Atomically turn a lead into a customer + household membership.
    - `.create_opportunity(household_id, customer_id, product_line, title, amount, stage, probability, expected_close, assigned_rm_id, notes, scheme_code, riskometer, suitability_note, actor_id)`
    - `.get_opportunity(opportunity_id)`
    - `.list_opportunities(product_line, stage, household_id, assigned_rm_id, exclude_stages, closed_from, viewer_rm_id, page)`
    - `.update_opportunity(opportunity_id, fields, actor_id)`
    - `.count_open_opportunities(household_id)`
    - `.open_opp_counts(household_ids)`
    - `.create_activity(kind, subject, body, household_id, customer_id, opportunity_id, case_id, lead_id, policy_id, fd_id, due_at, assigned_rm_id, source_ref, actor_id)`
    - `.get_activity(activity_id)`
    - `.list_activities(assigned_rm_id, household_id, customer_id, opportunity_id, case_id, lead_id, policy_id, fd_id, kind, done, due_before, overdue_before, viewer_rm_id, page)`
    - `.update_activity(activity_id, fields, actor_id)`
    - `.open_followup_exists(policy_id, fd_id, source_ref)`
    - `.create_case(customer_id, category, subject, body, status, sla_due_at, actor_id)`
    - `.get_case(case_id)`
    - `.list_cases(status, statuses, customer_id, customer_ids, sla_before, viewer_rm_id, page)`
    - `.update_case(case_id, fields, actor_id)`
    - `.record_audit(entity, entity_id, actor_id, old, new)` - Audit a write that happened outside this repo (W2 product tables).
    - `.stamp(table, rec_id, actor_id, created, id_col)` - Set created_by/updated_by/updated_at on a W2 product row (table names are internal constants).
    - `.list_audit(entity, entity_id, limit)`
    - `.table_exists(name)`
    - `._w2_rows(table, where, params)`
    - `._date_window(days)`
    - `.list_policy_renewals(days)` - Active insurance policies (W2 table) with renewal_date within N days.
    - `.list_fd_maturities(days)` - Active fixed deposits (W2 table) maturing within N days.
- `get_crm_repository()` - Return a CRM core repository bound to the configured database.

### backend/app/repo_crm_extras.py  (365 lines)

- constant `CONTACT_SORTS` = {'name', 'email', 'mobile', 'household_name', 'relation', 'tax_status', 'dob', 'role'}
- `_like(q)`
- `digits(value)` - Last 10 digits of a phone-ish string (drops +91/0 prefixes) for comparisons.
- `_t(sql)` - ``text()`` that expands the ``:rms`` team list when the query uses it.
- `list_owners()`
- `list_contacts(viewer_rm_id, page, household_id, ids)`
- `search(q, viewer_rm_id, per_type)`
- `_has_table(s, name)`
- `find_duplicates(name, email, mobile, pan_last4, viewer_rm_id, exclude_lead_id)` - Existing customers/leads that match on mobile, email, PAN last 4 or (weakly) name.
- `_view_row(r)`
- constant `_VIEW_COLS` = 'id, entity, name, filters, columns, is_default'
- `list_views(user_id, entity)`
- `get_view(user_id, view_id)`
- `save_view(user_id, entity, name, filters, columns, is_default, view_id)`
- `delete_view(user_id, view_id)`
- `timeline(entity, entity_id, customer_ids, opportunity_ids, limit)` - Merged activities, cases and audit changes for a record, newest first.

### backend/app/repo_crm_phase3.py  (723 lines)

- constant `TAX_STATUSES` = ('resident', 'nri', 'oci')
- constant `RELATIONS` = ('self', 'spouse', 'child', 'parent', 'sibling', 'dependent', 'other')
- constant `FATCA_CRS` = ('not_collected', 'self_certified', 'resident_india_only', 'us_person', 'other_foreign_tax_resident')
- constant `SIP_TYPES` = ('sip', 'stp', 'swp')
- constant `SIP_STATUSES` = ('active', 'paused', 'ended', 'bounced')
- constant `CAMPAIGN_STATUSES` = ('draft', 'active', 'completed')
- constant `MEMBER_STATUSES` = ('targeted', 'contacted', 'responded', 'converted', 'declined')
- constant `TIERS` = (('platinum', 10000000 * 100), ('gold', 2500000 * 100), ('silver', 500000 * 100), ('standard', 0))
- constant `RISKOMETER_LABELS` = {1: 'Low', 2: 'Low to Moderate', 3: 'Moderate', 4: 'Moderately High', 5: 'High', 6: 'Very High'}
- constant `BAND_MAX_RISKOMETER` = {'Conservative': 2, 'Moderately Conservative': 3, 'Moderate': 4, 'Moderately Aggressive': 5, 'Aggressive': 6}
- `tier_for(aum_paise)`
- `riskometer_for_category(category)` - Category-typical SEBI riskometer (1 Low … 6 Very High). A scheme's own SID riskometer should be passed explicitly when known; this is only the default.
- `latest_navs(codes)` - AMFI NAV per scheme code. Missing or unreadable data yields no entry; callers must treat that as 'not valued', never as zero.
- `team_ids(rm_id)` - ``rm_id`` plus everyone who reports to them, directly or indirectly (depth-limited, cycle-safe).
- `set_team_lead(rm_id, lead_id)`
- `list_team_links()`
- `_age(dob, today)`
- `_contact_view(row, cust, hh)`
- `get_contact(contact_id)`
- `contact_by_customer(customer_id)`
- `create_contact(name, email, mobile, household_id, relation, owner_rm_id, password_hash, actor_id, **fields)` - Create the person, their customer record (no usable login) and household membership in one transaction. Email and mobile are optional; a clearly-marked placeholder fills whichever is missing.
- constant `_CONTACT_FIELDS` = {'relation', 'dob', 'guardian_contact_id', 'tax_status', 'country', 'nre_bank', 'nro_bank', 'nominee_name', 'nominee_relation', 'nominee_pct', 'fatca_crs', 'kyc_expiry'}
- `update_contact(contact_id, fields, actor_id)`
- `contact_ids_for_household(household_id)`
- `upsert_holdings(rows, actor_id)` - Insert or replace positions keyed on (contact, folio, scheme); returns (created, updated).
- `get_holding(holding_id)`
- `delete_holding(holding_id, actor_id)`
- `list_holdings(contact_ids, household_id, viewer_rm, page)`
- `value_holdings(rows)` - Add NAV, value and a Direct-plan flag. A position with no NAV is *unvalued*, not zero.
- `households_in_tier(viewer_rm, tier)` - Ids of the households (in the viewer's book) whose AUM falls in ``tier``.
- `household_aum(household_ids)` - Per-household roll-up of valued holdings, with the Direct-plan flag the distributor must watch.
- `create_sip(actor_id, **fields)`
- `get_sip(sip_id)`
- `update_sip(sip_id, fields, actor_id)`
- `list_sips(contact_id, household_id, status, viewer_rm, page)`
- `sip_book(viewer_rm)` - Active SIP book: monthly ₹ (paise) and count, SIPs only.
- `sip_alerts(viewer_rm, horizon_days)` - SIPs ending within the horizon, bounced SIPs, and mandates expiring within the horizon that back a live SIP.
- `resolve_positions(keys)` - (folio, scheme_code) -> contact/household/RM, from the holdings the brokerage line belongs to.
- `upsert_commissions(rows, actor_id)`
- `commission_summary(viewer_rm, month_from, month_to)` - Trail by household and by RM over a month range; rows with no matching holding appear under 'unmatched'.
- `_campaign_row(r)`
- `create_campaign(name, description, segment, owner_id, actor_id)`
- `get_campaign(campaign_id)`
- `list_campaigns(viewer_rm, page)`
- `update_campaign(campaign_id, fields, actor_id)`
- `add_campaign_members(campaign_id, contact_ids)`
- `list_campaign_members(campaign_id, viewer_rm)`
- `update_campaign_member(campaign_id, contact_id, status, notes)`
- `segment_contacts(segment, viewer_rm)` - Contacts matching a segment: AUM range (₹), household tier, tax status, SIP status, Direct-plan flag.
- `delete_campaign_members(campaign_id)`
- `latest_suitability(customer_id)`
- `suitability_check(riskometer, customer_id)` - Compare a product's riskometer with the client's assessed limit.

### backend/app/repo_crm_products.py  (374 lines)

- constant `_PRODUCT_MODELS` = (InsurancePolicyModel, FixedDepositModel, PmsAccountModel, KycRecordModel, MandateModel, ConsentModel, SuitabilityRecordModel, DisclosureLogModel)
- constant `_HOUSEHOLD_DDL` = "\nCREATE TABLE IF NOT EXISTS households (\n id TEXT PRIMARY KEY,\n name TEXT NOT NULL,\n primary_customer_id TEXT,\n rm_id TEXT,\n notes TEXT,\n created_at TEXT NOT NULL\n);\nCREATE TABLE IF NOT EXISTS household_members (\n id TEXT PRIMARY KEY,\n household_id TEXT NOT NULL,\n customer_id TEXT NOT NULL,\n role TEXT NOT NULL DEFAULT 'other',\n UNIQUE(household_id, customer_id)\n);\n"
- `_now()`
- `_row_to_dict(obj)`
- class `CrmProductsPostgres()` - Postgres-backed store with the same surface as ``app/db_crm_products``.
    - `.ensure_schema()`
    - `._one(model, pk)`
    - `.list_policies(household_id, customer_id)`
    - `.create_policy(data)`
    - `.get_policy(policy_id)`
    - `.patch_policy(policy_id, fields)`
    - `.list_fds(household_id, customer_id)`
    - `.create_fd(data)`
    - `.get_fd(fd_id)`
    - `.patch_fd(fd_id, fields)`
    - `.list_pms(household_id, customer_id)`
    - `.create_pms(data)`
    - `.get_pms(pms_id)`
    - `.patch_pms(pms_id, fields)`
    - `.get_kyc(customer_id)`
    - `.upsert_kyc(data)`
    - `.list_mandates(customer_id)`
    - `.create_mandate(data)`
    - `.get_mandate(mandate_id)`
    - `.patch_mandate(mandate_id, fields)`
    - `.list_consents(customer_id)`
    - `.upsert_consent(data)`
    - `.list_suitability(customer_id)`
    - `.create_suitability(data)`
    - `.list_disclosures(customer_id, opportunity_id)`
    - `.create_disclosure(data)`
    - `.get_customer(customer_id)`
    - `.get_customer_by_email(email)`
    - `.create_import_customer(name, email, mobile, password_hash, assigned_rm_id)`
    - `.get_household(household_id)`
    - `.get_household_for_scope(household_id)`
    - `.create_household(name, rm_id)`
    - `.add_household_member(household_id, customer_id, role)`
    - `.set_household_primary(household_id, customer_id)`
    - `.rm_household_ids(rm_id)`
    - `.rm_customer_ids(rm_id)`
    - `._create(model, data, **extra)`
    - `._patch(model, pk, fields)`
- `get_store()`

### backend/app/report/__init__.py  (0 lines)


### backend/app/report/category_returns.py  (36 lines)

- constant `BODY` = ParagraphStyle('b', fontName=BODY_FONT, fontSize=8, leading=11)
- constant `H1` = ParagraphStyle('h', parent=BODY, fontName=BOLD_FONT, fontSize=15, leading=19, textColor=NAVY, spaceAfter=4)
- constant `DISCLAIMER` = 'Mutual fund investments are subject to market risks, read all scheme related documents carefully. Past performance may or may not be sustained in the future. This is not an investment recommendation or personal financial, investment or professional advice.'
- `build_pdf(r)`

### backend/app/report/charts.py  (115 lines)

- constant `PALETTE` = ['#0B2545', '#13A89E', '#F2A541', '#6C8EAD', '#8E5572', '#B8B8D1', '#3D5A80', '#98C1D9', '#E0FBFC']
- constant `LABELS` = {'large_cap': 'Large cap', 'flexi_cap': 'Flexi cap', 'mid_cap': 'Mid cap', 'small_cap': 'Small cap', 'corporate_bond': 'Corporate bond', 'banking_psu': 'Banking & PSU', 'short_duration': 'Short duration', 'gold': 'Gold', 'liquid': 'Liquid'}
- `_png(fig)`
- `donut(by_category, palette)`
- `stress_chart(path)`
- `backtest_chart(growth)`
- `fan_chart(fan, target, title)`
- `growth_chart(curve, value_label, invested_label)` - Money put in vs projected value, point by point (curve = [{year, invested, value}]).
- `returns_bar(rows, period)` - Scheme return vs category average for one trailing period (rows are the proposal's `trailing` entries).

### backend/app/report/client_report.py  (2616 lines)

Purpose: Monthly client report: parse ANY uploaded statements/factsheets (CAS, Folio-Wise, Transaction-Wise, ProAffluence MF Summary & Transaction, FundsIndia Web/OCR, PMS, Direct Equity, Excel, CSV, Word, HTML, OCR images), calculate XIRR and all investment matrices, and render the Fund Horizon branded consolidated PDF. Google Sans only (see CLAUDE.md).

- constant `LOGO_PATH` = Path(__file__).resolve().parent / 'assets' / 'fund-horizon-logo.png'
- constant `LOGO_DARK_PATH` = Path(__file__).resolve().parent / 'assets' / 'logo-header-dark.png'
- constant `_STMT_TTL` = 6 * 3600
- constant `HEAT_PALETTE` = ('#EA6B66', '#F39075', '#F9C77B', '#FDF2A0', '#D6EDB9', '#A7D89B', '#6CC283')
- `heat_color(val, col_vals, invert)` - ValueMetrics / Fund Horizon 7-stop diverging heatmap colour (Red -> Amber -> Yellow -> Green).
- constant `_STMT_SCHEMA` = 'CREATE TABLE IF NOT EXISTS client_report_files (id TEXT PRIMARY KEY, name TEXT NOT NULL, data BLOB NOT NULL, created_at REAL NOT NULL)'
- `_decrypted(name, data, password)` - An encrypted statement PDF is stored decrypted, so the password is never kept and the attachment survives a restart.
- `store_statement_blob(name, data, password)` - Keep an uploaded statement (SQLite, 6 h) keyed by SHA-256 prefix so `/pdf` and `/push` can attach it, across restarts and deploys.
- `load_statement_blob(fid)`
- constant `ROW_FIELDS` = ('invested', 'investments', 'div_reinv', 'div_payout', 'units', 'nav', 'value', 'weight', 'abs_ret', 'ann_ret')
- constant `NOTES` = ['Annualised Return is calculated on an Absolute basis for < 1 Year (marked †) and on an XIRR basis for >= 1 Year.', 'Same-instalment index comparison invests each dated purchase into Nifty 50, Nifty 500 TRI, Nifty Midcap 150 TRI and Nifty Smallcap 250 TRI on the exact purchase date.', f'This Report is Strictly Private and confidential only for clients of {FIRM}. The Information given above is cor ...
- constant `_NUM` = re.compile('^[₹(]?-?[\\d,]*\\d(?:\\.\\d+)?%?\\)?$')
- constant `_FACTS` = ('AUM', 'NAV', 'Expense Ratio', 'Benchmark', 'Exit Load', 'Fund Manager', 'Riskometer', 'Inception Date', 'Minimum Investment', '1 Year', '3 Year', '5 Year', 'Since Inception', 'Standard Deviation', 'Sharpe Ratio', 'Portfolio Turnover')
- `_num(tok)`
- `ind(v, d)` - Indian digit grouping: 3,23,64,866.08.
- constant `_OCR_LOCK` = threading.Lock()
- `_ocr_raw(img)`
- `_ocr_boxes(img)` - (left x, centre y, text) per OCR box, in image pixels.
- `_ocr_lines(img)`
- constant `_PDFIUM_LOCK` = threading.Lock()
- `render_pages(data, scale, password)` - PDF -> PIL pages. PDFium is not thread-safe, so rendering is serialised; OCR stays parallel.
- constant `_IMG_EXT` = ('.png', '.jpg', '.jpeg', '.webp', '.bmp', '.gif', '.tif', '.tiff')
- constant `_IMG_MAGIC` = (b'\x89PNG', b'\xff\xd8\xff', b'GIF8', b'BM', b'II*\x00', b'MM\x00*')
- `is_pdf(name, data)`
- `is_image(name, data)`
- `_xml_text(xml)`
- `_zip_text(name, data)` - docx / pptx / odt / xlsx-as-zip -> text. None when the zip is not an office file.
- `_sheet_text(data)`
- `_decode(name, data)`
- `extract_text(name, data)` - Any supported upload -> text. PDF: text layer, else OCR. Image: OCR. Word/Excel/PowerPoint/CSV/HTML/Markdown/plain text: read directly.
- `_trailing_numbers(tokens, n)`
- `parse_statement(text)` - Folio-wise or Transaction-wise valuation table -> client header + rows. None when no fund rows are found.
- `parse_factsheet(name, text)`
- `_fmt_date(s)`
- `_iso_date(s)`
- `_period_label(from_d, to_d, days, inst)`
- `_make_row(name, folio, invested, investments, div_reinv, div_payout, units, nav, value, ann_ret, isin, code, asset_class, category, from_date, to_date, days, inst, flag, flows, source_file, lots)`
- `_classify_asset_group(asset_class, category)`
- `_ym_short(ym)`
- `build_report_charts(data)` - Render 4 analytical charts in Google Sans via matplotlib and return base64 PNG strings.
- `enrich_and_compute_matrices(data)` - Match rows against AMFI/FH universe, calculate exact XIRR from dated cash flows (or implied dates), and compute all investment matrices (4-index Nifty matrix, SEBI benchmark matrix, capture/drawdown, asset/category allocation, stress tests).
- `_extract_universal_file(name, data, password, from_bundle)` - One unified scraping pipeline for ANY statement file: 1) Valuation / Folio-wise / Transaction-wise / ProAffluence MF Summary 2) ProAffluence MF Transaction Report 3) CAMS / KFintech / NSDL / CDSL Consolidated Account Statement (CAS) 4) Direct Equity statement 5) PMS Portfolio Summary & Factsheet 6) FundsIndia Web Printout / Cards or OCR Boxes 7) Spreadsheet / CSV / Word / HTML / Generic PDF Table / Universal Text & OCR fallback
- `parse_files(files, password)`
- `summarize(data)` - Recompute gain, weights and absolute returns from the (possibly edited) rows.
- `_annex_jpegs(fid, name, data, pw)` - Render + JPEG-encode a statement once; every preview rebuild reuses it (the slow part of a 20-page report).
- constant `SECTION_KEYS` = ('kpi', 'summary', 'pms', 'holdings', 'fy', 'charts', 'alloc', 'heatmap', 'cashflow', 'benchmark', 'risk', 'stress', 'transactions', 'factsheets', 'notes', 'annex')
- constant `DEFAULT_SECTIONS` = tuple((k for k in SECTION_KEYS if k != 'transactions'))
- `build_client_report(data)`

### backend/app/report/fmt.py  (46 lines)

- `inr(v)`
- `short_inr(v)` - ₹1.25 Cr / ₹12.5 L / ₹45,000.
- `pct(v, digits)`
- `xml_escape(text)` - Escape user-supplied text for ReportLab Paragraph (XML markup).
- `canvas_text(text)` - Neutralise markup for canvas.drawString without showing XML entities.
- `sized_status(status)` - Map engine funding status to wording that does not read as 'likely'.

### backend/app/report/fonts.py  (56 lines)

- constant `FONT_DIR` = Path(__file__).resolve().parent / 'fonts'
- constant `REGULAR_TTF` = FONT_DIR / 'GoogleSans-Regular.ttf'
- constant `BOLD_TTF` = FONT_DIR / 'GoogleSans-Bold.ttf'
- constant `BODY_FONT` = 'GS'
- constant `BOLD_FONT` = 'GS-B'
- constant `MATPLOTLIB_FAMILY` = 'Google Sans'
- `register()` - Idempotently register Google Sans with reportlab and make it matplotlib default family.

### backend/app/report/fy_matrix.py  (206 lines)

Purpose: Financial-year summary for the client report: value at 31 Mar, net new investments, XIRR (portfolio / MF / PMS / stock) and DEBT / EQUITY allocation, per Indian FY (Apr-Mar). Nothing is estimated: a cell is "-" (None) when a holding's history is not in the uploaded statements.

- constant `CLASSES` = ('MF', 'PMS', 'STOCK')
- constant `_DEBT` = re.compile('\\b(liquid|overnight|money market|bond|gilt|debt|banking\\s*(?:&|and)\\s*psu|duration|corporate|credit risk|floater|treasury)\\b', re.I)
- constant `_OTHER` = re.compile('\\b(hybrid|balanced|multi.?asset|arbitrage|equity savings|gold|silver|commodity)\\b', re.I)
- `fy_of(d)` - FY start year of an ISO date (FY 2024-25 -> 2024).
- `_cls(r)`
- `_bucket(r)`
- `_nav_at(nav, d)`
- `_lots(r, nav)` - (date, units) lots and whether they are exact. Exact = statement gave units per lot; else rebuilt from flows / NAV.
- `_compute(data, nav_loader)`
- `_fy_key(y)`
- `fy_matrix(data, nav_loader)` - Computed FY table (exact, from statements) topped up with the provider's own FY dashboard where history is missing. Provider-filled cells are listed in year['rep'] so the PDF marks them; computed cells are never overwritten.

### backend/app/report/hrms_docs.py  (834 lines)

- constant `ASSETS_DIR` = Path(__file__).resolve().parent / 'assets'
- constant `LOGO_PATH` = ASSETS_DIR / 'offer_header_logo.png'
- constant `MANOHAR_STAMP_PATH` = ASSETS_DIR / 'manohar_signature_and_stamp.png'
- constant `MANOHAR_SIG_PATH` = ASSETS_DIR / 'signature_manohar.png'
- constant `STAMP_PATH` = ASSETS_DIR / 'signature_stamp.png'
- constant `PRIMARY_COLOR` = colors.HexColor('#0B2545')
- constant `SECONDARY_TEAL` = colors.HexColor('#006F64')
- constant `DARK_NAVY` = colors.HexColor('#172033')
- constant `TEXT_MUTED` = colors.HexColor('#4A5568')
- constant `BORDER_COLOR` = colors.HexColor('#CBD5E1')
- constant `BG_LIGHT` = colors.HexColor('#F8FAFC')
- constant `MONTH_NAMES` = ['', 'January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
- `_format_inr(v)` - Format number in Indian numbering format: ₹1,50,000.
- `_num_to_words(n)` - Convert integer to Indian English words (Lakhs / Crores).
- `render_hrms_letter_pdf(letter_type, title, recipient, placeholders, content)` - Generate official company letter PDF matching the Fund Horizon paper template.
- `render_payslip_pdf(emp, slip)` - Generate official corporate monthly payslip PDF with Indian formatting.
- constant `CARD_W` = 54 * mm
- constant `CARD_H` = 85.6 * mm
- `_draw_id_card_front(c, x, y, emp, card)` - Draw front side of Fund Horizon official ID badge at origin (x, y).
- `_draw_id_card_back(c, x, y, emp, card)` - Draw back side of Fund Horizon official ID badge at origin (x, y).
- `render_id_card_pdf(emp, card, layout)` - Generate official printable ID card PDF with verification QR and Mr. Manohar Hemdev's signature/stamp.

### backend/app/report/insurance_doc.py  (125 lines)

- constant `NAVY` = colors.HexColor('#0B2545')
- constant `TEAL` = colors.HexColor('#0D9488')
- constant `LIGHT` = colors.HexColor('#F0FDFA')
- constant `BORDER_COLOR` = colors.HexColor('#99F6E4')
- constant `DARK_GRAY` = colors.HexColor('#334155')
- constant `BODY` = ParagraphStyle('ins_body', fontName=BODY_FONT, fontSize=9, leading=13, textColor=DARK_GRAY)
- constant `TITLE` = ParagraphStyle('ins_title', fontName=BOLD_FONT, fontSize=18, leading=22, textColor=NAVY)
- constant `SUBTITLE` = ParagraphStyle('ins_sub', fontName=BODY_FONT, fontSize=11, leading=15, textColor=TEAL)
- constant `H2` = ParagraphStyle('ins_h2', fontName=BOLD_FONT, fontSize=12, leading=16, textColor=NAVY, spaceBefore=10, spaceAfter=4)
- constant `SMALL` = ParagraphStyle('ins_small', fontName=BODY_FONT, fontSize=7.5, leading=10, textColor=colors.HexColor('#64748B'))
- `build_insurance_plan_pdf(plan_info)` - Build an official, downloadable A4 product summary document for an insurance plan.

### backend/app/report/investment_proposal.py  (167 lines)

- constant `BRAND` = ['#183883', '#5BB031', '#13A89E', '#F2A541', '#6C8EAD', '#8E5572', '#B8B8D1', '#3D5A80', '#98C1D9']
- constant `LOGO` = Path(__file__).parent / 'assets' / 'logo-full.png'
- constant `BODY` = ParagraphStyle('b', fontName=BODY_FONT, fontSize=8.5, leading=11.5)
- constant `CELL` = ParagraphStyle('c', parent=BODY, fontSize=7.4, leading=9.2)
- constant `H1` = ParagraphStyle('h1', parent=BODY, fontName=BOLD_FONT, fontSize=17, leading=22, textColor=NAVY, spaceAfter=6)
- constant `H2` = ParagraphStyle('h2', parent=BODY, fontName=BOLD_FONT, fontSize=11, leading=14, textColor=NAVY, spaceBefore=9, spaceAfter=4)
- constant `DISCLAIMER` = "Mutual fund investments are subject to market risks, read all scheme related documents carefully. Past performance may or may not be sustained in the future. This is not an investment recommendation or personal financial, investment or professional advice. Expected returns are assumptions, not guarantees. Returns under 1 year are absolute; over 1 year are annualised (CAGR). The risk level of any  ...
- `_img(png, w_mm)`
- `_row(*cells, widths)`
- `kpi_text(x)`
- `_kpis(r, W)`
- `_p(t, st)`
- `_f(v, d)`
- `_tbl(rows, widths, right_from, header)`
- `_split(title, rows, W, col)`
- `build_pdf(r, client, risk, purpose, cover)`

### backend/app/report/monthly_report.py  (471 lines)

- constant `LOGO_PATH` = Path(__file__).resolve().parent / 'assets' / 'fund-horizon-logo.png'
- constant `PREFILL_BUCKET_NAME` = 'Valuation total (split into buckets)'
- constant `_NUM` = re.compile('^[₹(]?-?[\\d,]*\\d(?:\\.\\d+)?%?\\)?$')
- constant `_VALUE_ON` = re.compile('Value\\s*As\\s*On[^0-9]*(\\d{1,2}[-/]\\d{1,2}[-/]\\d{2,4})', re.IGNORECASE)
- constant `_INCEPTION` = re.compile('Inception\\s*Date[^A-Za-z0-9]*(\\d{1,2}\\s*[A-Za-z]{3,9}\\s*\\d{4})', re.IGNORECASE)
- `_despace(s)` - Re-insert spaces OCR dropped between words: 'DebtPortfolio' -> 'Debt Portfolio'.
- `_num(tok)`
- `_trailing5(tokens)` - Split a table line into (name, [invested, current, gain, weight, xirr]).
- `parse_monthly_buckets(text)` - Bucket table -> client header + buckets + PMS row + portfolio XIRR. None when no bucket rows.
- `_extraction_method(fname, data)` - How extract_text read this file: 'ocr' for images and scanned PDFs, else 'text'.
- `_read(fname, data)` - (text, method, provider statement, error). Never raises: the error carries the exact reason.
- `_direct_equity(data)` - Distributor direct-equity page -> one bucket (invested, current from its own total row; no XIRR is invented).
- `_expand_bundles(files)` - A distributor 'Summary Report' bundles an MF summary, one factsheet per PMS and direct equity: split it per section (same splitter as Monthly valuation) so every section is read, not just the first. Not a bundle / unreadable = kept as is.
- `parse_monthly_files(files)` - Parse uploaded monthly reports, folio-wise valuations (cross-check only) and factsheets.
- `summarize_monthly(data)` - Recompute gains and weights from the (possibly edited) buckets. XIRRs are never averaged.
- `_pct(v)`
- `build_monthly_report(data)`

### backend/app/report/pdf.py  (405 lines)

- constant `LIGHT` = colors.HexColor('#EEF6F6')
- constant `BODY` = ParagraphStyle('body', fontName=BODY_FONT, fontSize=8.5, leading=11.5, alignment=TA_LEFT)
- constant `SMALL` = ParagraphStyle('small', parent=BODY, fontSize=7, leading=9)
- constant `CELL` = ParagraphStyle('cell', parent=BODY, fontSize=7.2, leading=9)
- constant `H1` = ParagraphStyle('h1', parent=BODY, fontName=BOLD_FONT, fontSize=15, leading=19, textColor=NAVY, spaceAfter=6)
- constant `H2` = ParagraphStyle('h2', parent=BODY, fontName=BOLD_FONT, fontSize=10.5, leading=14, textColor=NAVY, spaceBefore=8, spaceAfter=4)
- constant `LABELS` = charts.LABELS
- constant `FACTOR_LABELS` = {'age': 'Age', 'income_stability': 'Income stability', 'dependents': 'Dependents', 'savings_rate': 'Savings rate', 'emergency_fund': 'Emergency fund (months)', 'net_worth': 'Net worth / annual income', 'debt_burden': 'Debt burden (EMI / income)', 'insurance': 'Insurance adequacy'}
- `_tbl(rows, widths, header, zebra)`
- `_img(png, width_mm)`
- `_P(text, style)`
- constant `_DED_LABELS` = {'std': 'Standard deduction', 'hra': 'HRA exemption', '80c': 'Section 80C', '80ccd1b': 'NPS 80CCD(1B)', '80ccd2': 'Employer NPS 80CCD(2)', '80d': 'Health insurance 80D', '24b': 'Home loan interest', '80e': 'Education loan interest', '80tt': 'Senior interest 80TTB'}
- `_tax_story(r, W)` - Tax planning page: regime comparison, ranked saving ideas, fund tax tags, after-tax sizing.
- `build_pdf(first_name, r)` - Render the report for a stored plan result dict `r` (see pipeline.build_full_plan).
- `_wrap(text, width)`

### backend/app/report/pdf_fill.py  (184 lines)

- constant `MAX_EDITS` = 800
- constant `MAX_IMAGE_BYTES` = 3000000
- constant `_HEX` = re.compile('^#[0-9a-fA-F]{6}$')
- class `PdfFillError(ValueError)` - The input PDF or an edit cannot be applied; the message is safe to show to the user.
- `_rgb(value)`
- `_image(data_url)`
- `_full_name(annot)`
- `_draw_field(c, e, x, by, w, h)` - A value typed into a form field: drawn inside the field's own rectangle so it lines up with the printed boxes.
- `_draw(c, e, page_h)` - Draw one edit. x/y/w/h are top-left based; reportlab is bottom-left based.
- `apply_edits(src, edits, drop_fields)` - Return ``src`` with ``edits`` drawn on top. Form fields named in ``drop_fields`` are removed (their typed values arrive as text/mark edits), so the result looks the same in every viewer.

### backend/app/report/portfolio_review.py  (651 lines)

Purpose: Client "Portfolio Review" deck (16:9 PDF): holdings, 4-index market comparison matrix, live Fund Horizon view, capture ratios, worst falls, recommendations, and stress test. Google Sans only (see CLAUDE.md). Pure rendering: the API layer supplies holdings and live fund data.

- constant `MINUS` = '−'
- constant `BUCKETS` = {'flexi_cap': 'Flexi, multi & large-mid cap', 'multi_cap': 'Flexi, multi & large-mid cap', 'large_mid_cap': 'Flexi, multi & large-mid cap', 'elss': 'Flexi, multi & large-mid cap', 'mid_cap': 'Mid cap', 'small_cap': 'Small cap', 'large_cap': 'Large cap', 'gold': 'Gold & silver', 'sectoral_thematic': 'Sector funds'}
- constant `SIGNAL_COL` = {'Buy': GREEN, 'Hold': AMBER, 'Sell': RED, 'Needs review': RED}
- constant `STRESS_WINDOWS` = {'covid': ('2020-01-01', '2020-04-30', 'Repeat of Covid crash (Jan to Mar 2020)'), 'fall2425': ('2024-09-01', '2025-03-31', 'Repeat of 2024-25 fall (Sep 2024 to Feb 2025)')}
- constant `_GLYPHS` = None
- `_load_logo()` - Load and auto-crop the official Fund Horizon logo (`logo.png` / `fund-horizon-logo.png`).
- `_draw_logo(fig, dark, branded)`
- `_clean(v)` - Replace/drop any character Google Sans lacks (a fallback font would break the typeface rule): double dagger becomes '*'.
- `inr(n)`
- `rs(n, sign)`
- `pc(x, d, sign)`
- `col(x)`
- `wrap(t, n)`
- `_fit_cell(v, max_chars, max_lines)` - Wrap cell text cleanly to `max_chars` per line (up to `max_lines`) so long names never bleed into adjacent columns.
- `window_fall(nav, start, end)` - Fund's own peak-to-trough fall (%) inside a window of its month-end NAVs; None if it did not exist then.
- class `_Deck()`
    - `.page(dark)`
    - `.save(fig)`
- `_title(ax, t, size)`
- `_note(ax, t, y, italic)`
- `_card(ax, x, y, w, h, big, small, bigcol, size)`
- `_table(ax, x, y, cols, rows, widths, rh, fs, colors, aligns, fills, hh, bold_rows)`
- `_hbar(fig, rect, labels, vals, colors, fmt, xlabel, fs)`
- `_matrix_slides(dk, cmp_, cl_date, inv, val)` - Render the 'The portfolio beat X of 4 Nifty indices' comparison slide(s), matching the Fund Horizon benchmark layout.
- `summarize_review(d, live)` - Enrich holdings with live FH data, bucket weights, recommendations and stress-test rows (shared by PDF and UI).
- `build_portfolio_review(d, live)` - d = {client:{name,date}, holdings:[{code,name,invested,value,typ,period,inst,ret,flag}], compare:{...}|None, fetched_at}. live[code] = screener-row fields + 'falls'. Funds without live data render '-' (never estimated).

### backend/app/report/risk_profile_doc.py  (424 lines)

- constant `NAVY` = colors.HexColor('#111111')
- constant `TEAL` = colors.HexColor('#111111')
- constant `LIGHT` = colors.HexColor('#F2F2F2')
- constant `BORDER_COLOR` = colors.HexColor('#BDBDBD')
- constant `DARK_GRAY` = colors.HexColor('#222222')
- constant `SLATE` = colors.HexColor('#666666')
- constant `YELLOW` = colors.HexColor('#FFE45C')
- constant `RED` = colors.HexColor('#C00000')
- constant `GREYS` = ['#111111', '#4D4D4D', '#808080', '#B3B3B3', '#D9D9D9']
- constant `BODY` = ParagraphStyle('rp_body', fontName=BODY_FONT, fontSize=8, leading=11, textColor=DARK_GRAY)
- constant `SMALL` = ParagraphStyle('rp_small', parent=BODY, fontSize=6.8, leading=9, textColor=SLATE)
- constant `CELL` = ParagraphStyle('rp_cell', parent=BODY, fontSize=7.2, leading=9.5)
- constant `CELL_BOLD` = ParagraphStyle('rp_cell_b', parent=CELL, fontName=BOLD_FONT)
- constant `H1` = ParagraphStyle('rp_h1', parent=BODY, fontName=BOLD_FONT, fontSize=13, leading=16, textColor=NAVY, spaceAfter=4)
- constant `H2` = ParagraphStyle('rp_h2', parent=BODY, fontName=BOLD_FONT, fontSize=9.5, leading=13, textColor=NAVY, spaceBefore=6, spaceAfter=3)
- constant `FACTOR_LABELS` = {'age': 'Age', 'income_stability': 'Income Stability', 'dependents': 'Dependents', 'savings_rate': 'Savings Rate (% of income)', 'emergency_fund': 'Emergency Fund (months)', 'net_worth': 'Net Worth / Annual Income Multiple', 'debt_burden': 'Debt Burden (EMI / income)', 'insurance': 'Insurance Adequacy'}
- `_tbl(rows, widths, header, zebra)`
- `_img(png, width_mm)`
- `_signature_stamp()` - The firm's signature and stamp, placed above the signatory line on every report. Empty if the file is missing.
- `build_risk_profile_pdf(client_name, profile, client_inputs, questionnaire_responses, fund_picks, fund_backtest)` - Build a client-ready 2-page A4 Risk Profiling and Suitability Assessment PDF.

### backend/app/report/statement_doc.py  (53 lines)

- `build_holdings_statement(client_name, holdings)` - ``holdings`` are rows from ``repo_crm_phase3.value_holdings`` (paise amounts; value may be None).

### backend/app/report/statements.py  (293 lines)

- constant `W` = 842.0
- constant `_FIX` = str.maketrans({'l': '1', 'I': '1', '|': '1', 'O': '0', "'": ','})
- constant `_TOK` = re.compile('-?\\d[\\d,]*(?:\\.\\d+)?')
- constant `_MONTHS` = {m: i + 1 for i, m in enumerate('jan feb mar apr may jun jul aug sep oct nov dec'.split())}
- `_f(tok)`
- `_dmy(s)` - 26-Oct-2026 / 27/10/2026 -> 26-10-2026 (site date format is DD-MM-YYYY).
- `_total(invested, current, **kw)`
- `parse_proaffluence(text)`
- constant `_AMT` = re.compile('-?\\d{1,3}(?:,\\d{2,3})+(?:\\.\\d+)?|-?\\d+(?:\\.\\d+)?')
- constant `_COLHDR` = re.compile('(?i)^\\W*(invested|current|gains|prev\\.?\\s*day|change|ann\\.?\\s*ret\\.?)\\W*$')
- `_amts(text)` - Amounts in one OCR box, without the (percent) groups and bare percentages.
- `_anchor(text)` - The Invested box of a row: needs 3+ real digits and starts with an amount.
- `_fund_row(anchor, rest)`
- `_page_sections(boxes, section, out)`
- `parse_fundsindia(pages)` - pages: OCR boxes (left x, centre y, text) per page, x already scaled to ``W`` units.
- constant `_NUMBER` = '₹?\\s*(-?[\\d,]+(?:\\.\\d+)?)'
- constant `_PMS_IN` = '(?:Total\\s+)?(?:Contribution|Capital\\s+Contributed|Amount\\s+Invested|Total\\s+Investment|Corpus)'
- constant `_PMS_VAL` = '(?:Net\\s+)?(?:Portfolio|Closing|Current|Market)\\s+Value'
- constant `_PCT_ROW` = re.compile('(?m)^[ \\t]*([A-Za-z][^%\\n]*?)[ \\t]+((?:-?\\d+(?:\\.\\d+)?%[ \\t]*){3,})')
- `_stacked_summary(t)` - Stallion / WealthSpectrum print the Portfolio Summary labels in one block and their amounts in the next (Contribution, Withdrawal, Profit/Loss, Portfolio Value(date), then 4 numbers). Re-pair them onto one line each.
- `parse_pms(text)` - Portfolio Summary (contribution, withdrawal, profit, value) + Performance(IRR) rows. None if not a PMS factsheet.
- `pms_factsheet(st)` - Key PMS metrics as report 'Factsheet highlights' rows (label/value pairs).
- `fundsindia_pages(name, data)` - OCR each page (PDF or screenshot) at 3x and scale x to the print width.
- `parse_provider_statement(name, data, text)`

### backend/app/report/table_pdf.py  (68 lines)

- constant `BODY` = ParagraphStyle('b', fontName=BODY_FONT, fontSize=8, leading=11)
- constant `H1` = ParagraphStyle('h', parent=BODY, fontName=BOLD_FONT, fontSize=15, leading=19, textColor=NAVY, spaceAfter=4)
- constant `DISCLAIMER` = 'Mutual fund investments are subject to market risks, read all scheme related documents carefully. Past performance may or may not be sustained in the future. This is not an investment recommendation or personal financial, investment or professional advice.'
- `_cell(v)`
- `build_table_pdf(t)`

### backend/app/schemas.py  (250 lines)

- constant `MAX_MONEY_RUPEES` = 1000000000
- constant `MAX_MC_SIMS` = 5000
- constant `MIN_MC_SIMS` = 100
- class `EmploymentType(str, Enum)`
- class `GoalType(str, Enum)`
- class `TaxProfile(BaseModel)` - Optional tax details (resident individuals). Every field is optional so older requests still validate.
    - field `mode`: str
    - field `regime_current`: str
    - field `bracket_pct`: int | None
    - field `gross_income_annual`: int
    - field `other_income_annual`: int
    - field `basic_annual`: int
    - field `hra_received`: int
    - field `rent_paid_monthly`: int
    - field `metro`: bool
    - field `employer_nps_pct`: float
    - field `ded_80c_used`: int
    - field `nps_self_annual`: int
    - field `health_premium_self`: int
    - field `health_premium_parents`: int
    - field `parents_senior`: bool
    - field `home_loan_interest`: int
    - field `edu_loan_interest`: int
    - field `fd_interest_annual`: int
    - field `realised_stcg`: int
    - field `realised_ltcg`: int
    - field `unrealised_equity_gain`: int
    - field `spouse_income_band`: str
    - field `lock_in_comfort`: str
    - field `govt_backed_pref`: bool
    - field `employer_offers_nps`: bool
    - field `employer_offers_vpf`: bool
    - `._bracket_valid(v)`
    - `._bracket_needed()`
- class `TaxSwitches(BaseModel)` - What the customer has switched on in the tax section. All defaults leave the plan unchanged.
    - field `regime`: str
    - field `tax_view`: str
    - field `apply`: list[str]
    - field `reinvest`: bool
- class `Client(BaseModel)`
    - field `first_name`: str
    - field `age`: int
    - field `employment_type`: EmploymentType
    - field `dependents`: int
    - field `monthly_income`: int
    - field `monthly_expenses`: int
    - field `monthly_emi`: int
    - field `liquid_assets`: int
    - field `investments`: int
    - field `liabilities`: int
    - field `term_cover`: int
    - field `health_cover`: int
    - field `retirement_age`: int
    - field `tax`: TaxProfile | None
    - `._retire_after_now()`
- class `Goal(BaseModel)`
    - field `name`: str
    - field `type`: GoalType
    - field `target_amount_today`: int
    - field `years_to_goal`: int
    - field `priority`: int
    - field `existing_investment_earmarked`: int
- class `AssetReturnOverrides(BaseModel)` - Allowlisted planning-return tweaks. Bounds block optimistic / DoS values.
    - field `equity`: float | None
    - field `debt`: float | None
    - field `gold`: float | None
    - field `liquid`: float | None
- class `MonteCarloOverrides(BaseModel)`
    - field `sims`: int | None
- class `AssumptionOverrides(BaseModel)` - Only asset-return and MC sim count may be overridden; everything else is rejected.
    - field `asset_returns`: AssetReturnOverrides | None
    - field `montecarlo`: MonteCarloOverrides | None
- class `PlanRequest(BaseModel)`
    - field `client`: Client
    - field `goals`: list[Goal]
    - field `answers`: dict[str, int]
    - field `assumption_overrides`: dict | None
    - field `step_up`: float
    - field `consent`: bool
    - field `tax_switches`: TaxSwitches
    - `._answers_nonneg(v)`
    - `._allowlist_overrides(v)`
    - `._consent_required(v)`
    - `._cross_field_rules()`
- class `PortfolioHolding(BaseModel)`
    - field `scheme_code`: str
    - field `weight_pct`: float
- class `PortfolioAnalyzeRequest(BaseModel)`
    - field `holdings`: list[PortfolioHolding]
    - field `correlation_threshold`: float
- class `RagAskRequest(BaseModel)`
    - field `query`: str
    - field `category`: str | None
    - field `plan`: str | None
    - field `amc`: str | None
    - field `top_k`: int
- class `ExplainPlanRequest(BaseModel)`
    - field `plan_id`: str | None
    - field `plan_data`: dict[str, Any] | None
- class `ExplainFundRequest(BaseModel)`
    - field `scheme_code`: str
- class `ExplainCasRequest(BaseModel)`
    - field `cas_data`: dict[str, Any]
- class `ExplainTaxRequest(BaseModel)`
    - field `plan_id`: str | None
    - field `tax_data`: dict[str, Any] | None
    - field `nudge_id`: str | None
- class `TaxCalcGoal(BaseModel)`
    - field `type`: GoalType
    - field `years`: int
- class `TaxCalcRequest(BaseModel)` - Stateless tax calculator: nothing is saved.
    - field `age`: int
    - field `employment_type`: EmploymentType
    - field `tax`: TaxProfile
    - field `goals`: list[TaxCalcGoal]
    - field `switches`: TaxSwitches

### backend/app/storage/__init__.py  (0 lines)


### backend/app/storage/r2.py  (168 lines)

- `set_worker_files(files_binding)` - Register the Cloudflare Worker env.FILES binding.
- `get_worker_files()` - Return the active Cloudflare Worker env.FILES binding if registered.
- `enabled()` - True when running with env.FILES binding on Workers or S3 credentials set.
- `get_client()` - Return a boto3 S3 client configured for Cloudflare R2.
- `put_file(local_path, key, content_type)` - Upload a local file to R2 under key. Returns key.
- `put_bytes(data, key, content_type)` - Upload raw bytes to R2 under key. Returns key.
- `url_for(key, expires_in)` - Return a public URL if R2_PUBLIC_BASE_URL is set, else presigned or worker URL.
- `exists(key)` - Check if object exists in R2 bucket.
- `get_file(key, local_path)` - Download object from R2 to local_path. Returns Path(local_path).
- `list_keys(prefix)` - List all object keys under prefix in R2 bucket.
- `delete(key)` - Delete an object from R2 bucket.

### backend/app/worker_app.py  (107 lines)

- `_readable(err)`
- `create_worker_app()`

### backend/scripts/backfill_apmi_history.py  (38 lines)

Purpose: Backfill past monthly APMI PMS snapshots so strategy history has more than one point.

- `main()`

### backend/scripts/build_capture_ratio.py  (117 lines)

Purpose: Crawl AdvisorKhoj's Market Capture Ratio tool and write data/fundhorizon_mf_rag_dataset/capture_ratio.json (keyed by AMFI scheme code).

- constant `BASE` = 'https://www.advisorkhoj.com/mutual-funds-research'
- constant `OUT` = Path(__file__).resolve().parents[2] / 'data' / 'fundhorizon_mf_rag_dataset' / 'capture_ratio.json'
- constant `PERIODS` = (1, 3, 5, 10)
- constant `BATCH` = 8
- constant `_EQ` = lambda *n: [f'Equity: {x}' for x in n]
- constant `_NOISE` = {'fund', 'plan', 'option', 'growth', 'gr', 'regular', 'reg', 'direct', 'dir', 'the', 'and', 'of', 'a'}
- constant `_S` = requests.Session()
- `norm_key(text)` - (name with filler words removed and spaces collapsed, plan) from an AK slug or one of our scheme names.
- `suggest(query, category)`
- `fetch(category, schemes, period)`
- `_num(s)`
- `main()`

### backend/scripts/build_google_sans_ttf.py  (50 lines)

Purpose: Rebuild the static Google Sans TTFs used by the PDF reports and matplotlib charts.

- constant `ROOT` = Path(__file__).resolve().parents[2]
- constant `SRC` = ROOT / 'frontend/node_modules/@fontsource-variable/google-sans/files'
- constant `OUT` = Path(__file__).resolve().parents[1] / 'app/report/fonts'
- constant `SUBSETS` = ('latin', 'latin-ext')
- constant `WEIGHTS` = {'Regular': 400, 'Bold': 700}
- `build(style, wght)`

### backend/scripts/build_official_forms.py  (196 lines)

Purpose: Rebuild data/official_forms.json: official CAMS and KFintech (Karvy) forms.

- constant `C` = 'https://www.camsonline.com'
- constant `CI` = C + '/Investors'
- constant `CD` = C + '/assets/PDF/'
- constant `K` = 'https://mfs.kfintech.com'
- constant `KG` = K + '/mfs/Generalpages/downloads/'
- constant `KI` = K + '/mfs/InvestorServices/'
- constant `KT` = K + '/investor/img/guidelinestransmission/img/'
- constant `R` = 'https://ris.kfintech.com/clientservices/investors/Templates/'
- constant `KR` = 'https://karisma.kfintech.com/downloads/'
- constant `F` = []
- `a(src, cat, title, url, kw)`
- constant `SA` = 'https://www.stallionasset.com'
- constant `AMC_PAGES` = {'ICICI Prudential': 'https://www.icicipruamc.com/media-center/downloads?currentTabFilter=Forms', 'DSP': 'https://www.dspim.com/downloads?category=Forms', 'WhiteOak Capital': 'https://mf.whiteoakamc.com/resources/downloads/forms', 'Invesco India': 'https://www.invescomutualfund.com/literature-forms/forms/application', 'Bandhan': 'https://bandhanmutual.com/downloads/forms', 'Edelweiss': 'https://ww ...
- constant `AMC_PDFS` = [('ICICI Prudential', 'Common Application Form (KIM cum application)', 'https://www.icicipruamc.com/blob/downloads/Application-Forms/Common%20Application%20Form.pdf')]
- constant `CATEGORY_RULES` = [('Transmission & incapacitation', 'transmission|deceased|demise|karta|indemnity|affidavit|annexure|incapacit|qtp|deletion.of.name'), ('KYC & compliance', 'kyc|fatca|crs|\\bubo\\b|\\bnpo\\b|declaration|self.cert|form.?121|\\b121\\b|\\bpan\\b|aadhaar'), ('Nomination', 'nomin'), ('Bank mandate & payments', 'bank|mandate|\\botm\\b|\\bnach\\b|payout|e.?payout|ifsc|banker|lien|third.party|pledge|idcw|u ...
- `_categorise(text)`
- `_pretty(title, url, amc)`
- `chk(f)`

### backend/scripts/collect_amc_managers.py  (1189 lines)

Purpose: Collect fund manager names and start dates directly from AMC public disclosures.

- constant `_BACKEND_DIR` = Path(__file__).resolve().parents[1]
- constant `_REPO_ROOT` = _BACKEND_DIR.parent
- constant `UA` = 'FundHorizon-Backoffice/1.0 (internal-research)'
- constant `CACHE_DIR` = _BACKEND_DIR / '.cache' / 'amc_factsheets'
- constant `OUT_DIR` = _REPO_ROOT / 'data' / 'mf_manager_cache'
- constant `_MONS` = '(?:January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)'
- constant `_DATE_PAT` = re.compile(f'(\\d{{1,2}}(?:st|nd|rd|th)?[\\s\\-\\/]+{_MONS}[\\s\\-\\/]+\\d{{2,4}}|{_MONS}[\\s\\-\\/]+\\d{{1,2}}(?:st|nd|rd|th)?,?[\\s\\-\\/]+\\d{{2,4}}|{_MONS}[\\s\\-\\/]+\\d{{2,4}}|\\d{{1,2}}[\\/\\-]\\d{{1,2}}[\\/\\-]\\d{{2,4}})', re.I)
- constant `_MONTHS_MAP` = {'jan': 1, 'january': 1, 'feb': 2, 'february': 2, 'mar': 3, 'march': 3, 'apr': 4, 'april': 4, 'may': 5, 'jun': 6, 'june': 6, 'jul': 7, 'july': 7, 'aug': 8, 'august': 8, 'sep': 9, 'sept': 9, 'september': 9, 'oct': 10, 'october': 10, 'nov': 11, 'november': 11, 'dec': 12, 'december': 12}
- `is_allowed_by_robots(url, user_agent)` - Verify that the target URL is permitted by the origin's robots.txt.
- `default_fetcher(url)` - Fetch URL respecting rate limits, robots.txt, and caching to backend/.cache/.
- `parse_amc_date(s)` - Parse Indian mutual fund disclosure dates into ISO YYYY-MM-DD.
- `clean_manager_name(name)` - Normalize manager name string.
- `match_scheme(amc_name, scheme_name, plan, base_df)` - Match scheme_name to base_df records for amc_name.
- `collect_icici_prudential(fetcher)`
- `collect_hdfc(fetcher)`
- `collect_sbi(fetcher)`
- `collect_absl(fetcher)`
- `collect_nippon_india(fetcher)`
- `collect_bandhan(fetcher)`
- `collect_tata(fetcher)`
- `collect_invesco(fetcher)`
- `collect_dsp(fetcher)`
- `collect_ppfas(fetcher)`
- `collect_mirae(fetcher)`
- `collect_quant(fetcher)`
- `collect_baroda_bnp(fetcher)`
- `collect_union(fetcher)`
- `collect_motilal(fetcher)`
- `collect_axis(fetcher)`
- `collect_lic(fetcher)`
- `collect_zerodha(fetcher)`
- `collect_quantum(fetcher)`
- `collect_samco(fetcher)`
- `collect_franklin_templeton(fetcher)`
- `collect_groww(fetcher)`
- `collect_pgim(fetcher)`
- `collect_shriram(fetcher)`
- `collect_360_one(fetcher)`
- `run_collection(selected_amc, dry_run, fetcher)` - Run AMC collectors and emit CSVs into data/mf_manager_cache/.
- `main()`

### backend/scripts/fh_backtest.py  (233 lines)

Purpose: Point-in-time backtest: FH Next Wave vs a replica of the traditional FH score vs plain return chasing.

- constant `ROOT` = Path(__file__).resolve().parents[2]
- constant `CATS` = ['large_cap', 'mid_cap', 'small_cap', 'multi_cap', 'flexi_cap', 'value', 'large_mid_cap']
- constant `NAV` = pd.DataFrame(cols).sort_index()
- constant `NAV` = NAV.reindex(pd.date_range(NAV.index.min(), NAV.index.max(), freq='ME'))
- constant `R` = NAV.pct_change(fill_method=None)
- constant `R12` = NAV / NAV.shift(12) - 1
- `cat_median(frame)`
- constant `CM12` = cat_median(R12)
- constant `CMR` = cat_median(R)
- constant `AR` = Dec / Dec.shift(1) - 1
- constant `CMA` = cat_median(AR)
- `pct(s, k)`
- `feats(i)` - Everything known at row i (month end T).
- `traditional(f)` - Approximate replica of the five FH filters (no drawdown), missing windows count as zero as on the live site.
- `parts(f, T_)` - Each Next Wave part and input on its own, plus each traditional pillar on its own (higher is better).
- `nextwave(f)`
- constant `L` = ['# FH Next Wave backtest', '', 'Point in time: each row uses only data known at the test date. Top 20 percent of each category by each score,', 'forward return measured against the median fund of the same category. Regular plan Growth, equity categories.', '', '| Horizon | Method | Tests | Avg excess return (points per year) | Share beating median | Rank correlation |', '|---|---|---|---|---|---| ...
- constant `SPLIT` = pd.Timestamp('2022-01-01')

### backend/scripts/fh_next_wave_compare.py  (30 lines)

Purpose: FH Next Wave vs FH score / FH Recommended on the live screener frame. Writes docs/FH_NEXT_WAVE_COMPARISON.md.

- constant `ROOT` = Path(__file__).resolve().parents[2]
- constant `L` = ['# FH Next Wave vs FH score and FH Recommended', '', 'Generated by `backend/scripts/fh_next_wave_compare.py` (Regular plan, equity categories).', '', '| Group | Funds | Next Wave | FH score 80+ | Both | FH Recommended | Rec. and Next Wave |', '|---|---|---|---|---|---|---|']

### backend/scripts/fh_scoring_compare.py  (41 lines)

Purpose: Side-by-side of FH scoring modes A and B on the live screener frame. Writes docs/FH_SCORING_COMPARISON.md.

- constant `ROOT` = Path(__file__).resolve().parents[2]

### backend/scripts/generate_docs.py  (288 lines)

Purpose: Generate RAG markdown and JSON documents from existing dataset CSVs.

- `pct(x, d)`
- `num(x, d)`
- `slug(s)`
- `nav_at(s, dt)`
- `compute_calendar_returns(nav_file, n)`
- `build_scheme_md(r, cal, asof)`
- `generate_all(dataset_dir, limit)`
- `main()`

### backend/scripts/ingest_holdings.py  (128 lines)

Purpose: Monthly holdings ingest: AMC portfolio disclosures -> data/mf_holdings/.

- constant `AMC_SLUGS` = {'motilal': 'motilal_oswal'}
- `repo_root()`
- `load_dataset_rows(dataset_csv)`
- `main()`

### backend/scripts/ingest_holdings_advisorkhoj.py  (104 lines)

Purpose: Equity holdings from Advisorkhoj's common-stocks tool for funds no AMC file covered (blocked / JavaScript-only AMC sites).

- constant `UA` = 'Mozilla/5.0 FundHorizonHoldingsIngest/1.0 (monthly public disclosure ingest)'
- constant `OUT` = Path(__file__).resolve().parents[2] / 'data' / 'mf_holdings'
- constant `NOTE` = "Equity holdings only, from Advisorkhoj (its tool has no debt, cash or derivatives); sector copied from other funds' disclosures of the same company."
- `_curl(args)`
- `get(url)`
- `post(url, data)`
- `main()`

### backend/scripts/ingest_holdings_amc.py  (67 lines)

Purpose: Ingest AMC monthly portfolio disclosures (found via Advisorkhoj's AMC pages) into data/mf_holdings/.

- constant `UA` = 'Mozilla/5.0 FundHorizonHoldingsIngest/1.0 (monthly public disclosure ingest)'
- constant `OUT` = Path(__file__).resolve().parents[2] / 'data' / 'mf_holdings'
- `fetch(url)`
- `main()`

### backend/scripts/migrate_factsheets_to_r2.py  (114 lines)

Purpose: Migrate local factsheet archive files to Cloudflare R2 and vacuum SQLite.

- `migrate()`

### backend/scripts/refresh_data.py  (135 lines)

Purpose: Daily data-refresh orchestrator for Fund Horizon.

- `refresh_fund_database(dry_run)` - Sync metrics and master data into the database repository.
- `regenerate_docs()` - Regenerate markdown & JSON scheme documents.
- `main()`

### backend/scripts/refresh_manager_profiles.py  (117 lines)

Purpose: Rebuild data/mf_manager_profiles.json from Groww fund pages.

- constant `ROOT` = Path(__file__).resolve().parents[2]
- constant `PROFILES` = ROOT / 'data' / 'mf_manager_profiles.json'
- constant `BASE` = 'https://groww.in/mutual-funds/'
- constant `HEADERS` = {'User-Agent': 'Mozilla/5.0 (compatible; fh-data-bot)'}
- constant `NEXT_DATA` = re.compile('__NEXT_DATA__[^>]*>(.*?)</script>', re.S)
- `fetch(slug)`
- `crawl(seeds)` - slug -> page data, following funds_managed links to a fixed point.
- `key(name)`
- `initial_of(short, full)` - 'krishnaa n' is 'krishnaa narayan': same first name, last token an initial/prefix of the other's.
- `main()`

### backend/scripts/refresh_tri.py  (133 lines)

Purpose: Scheduled TRI population for MF Research (see index_tri.py).

- constant `RATE_LIMIT_SLEEP_SECONDS` = 2.0
- constant `DEFAULT_YEARS` = 5
- `fmt_nse(d)` - NSE date format: 01-Jan-2020.
- `run_refresh(fetcher, years, index_names, sleep_seconds, today)` - Fetch + month-end-resample the mapped TRI indices.
- `main()`

### backend/scripts/scrape_factsheets_browser.py  (156 lines)

Purpose: Collect factsheet links from publisher pages that only render in a real browser (Playwright / headless Chromium).

- constant `UA` = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'
- constant `MONTH_NAMES` = {n.lower(): i for i, n in enumerate(calendar.month_name) if n}
- constant `ANCHORS` = "els => els.map(a => ({h: a.href, t: (a.innerText || '').replace(/\\s+/g, ' ').trim(), ctx: (() => { let e = a; for (let i = 0; i < 6 && e; i++, e = e.parentElement) { if (e.innerText && /Factsheet as at/i.test(e.innerText) && e.innerText.length < 400) return e.innerText.replace(/\\s+/g, ' '); } return ''; })()}))"
- `goto(page, url)`
- `entry(period, title, url)`
- `whiteoak(page)`
- `helios(page)`
- `bandhan(page)`
- `carnelian(page)`
- `icici_pms(page)`
- `generic(url)` - Any AMC's own factsheet page: factsheet PDFs from the page's links and from the JSON its scripts load.
- constant `SCRAPERS` = {'helios': helios, 'bandhan': bandhan, 'carnelian_compounder': carnelian, 'icici_pms_value': icici_pms}
- `main()`

### backend/scripts/test_db_connection.py  (48 lines)

Purpose: Utility script to verify connection to Supabase or PostgreSQL.

- `test_connection()`

### PART C. DATABASE TABLES

Every `CREATE TABLE` found in Python source (SQLite) and every SQLAlchemy model. Column list is verbatim.

### table `fh_ai_config`  (defined in backend/app/ai/control.py)
- id INTEGER PRIMARY KEY CHECK (id = 1)
- config TEXT NOT NULL
- version INTEGER NOT NULL
- updated_at TEXT NOT NULL
- updated_by TEXT

### table `client_reports`  (defined in backend/app/api/client_report.py)
- id TEXT PRIMARY KEY
- customer_id TEXT NOT NULL
- report_date TEXT
- data TEXT NOT NULL
- pdf BLOB NOT NULL
- emailed_at TEXT
- created_at TEXT NOT NULL
- created_by TEXT

### table `monthly_reports`  (defined in backend/app/api/monthly_report.py)
- id TEXT PRIMARY KEY
- customer_id TEXT NOT NULL
- household_id TEXT
- report_month TEXT
- value_as_on TEXT
- data TEXT NOT NULL
- pdf BLOB NOT NULL
- emailed_at TEXT
- created_at TEXT NOT NULL
- created_by TEXT

### table `plan_ai_picks`  (defined in backend/app/api/plan_picks.py)
- plan_id TEXT PRIMARY KEY
- body TEXT NOT NULL
- edited INTEGER NOT NULL DEFAULT 0
- updated_at TEXT NOT NULL

### table `portfolio_reviews`  (defined in backend/app/api/portfolio_review.py)
- id TEXT PRIMARY KEY
- customer_id TEXT NOT NULL
- report_date TEXT
- data TEXT NOT NULL
- pdf BLOB NOT NULL
- emailed_at TEXT
- created_at TEXT NOT NULL
- created_by TEXT

### table `service_queries`  (defined in backend/app/api/service_desk.py)
- id TEXT PRIMARY KEY
- client_name TEXT NOT NULL
- category TEXT NOT NULL
- other_text TEXT
- details TEXT
- status TEXT NOT NULL DEFAULT 'incoming'
- source TEXT NOT NULL DEFAULT 'typed'
- created_at TEXT NOT NULL
- completed_at TEXT
- created_by TEXT
- owner_id TEXT

### table `source_registry`  (defined in backend/app/backoffice/db.py)
- id TEXT PRIMARY KEY
- name TEXT NOT NULL
- official_docs_url TEXT
- adapter_id TEXT NOT NULL
- adapter_version TEXT NOT NULL DEFAULT '1.0.0'
- terms_notes TEXT
- configured_permissions TEXT NOT NULL DEFAULT 'public_view_only'
- enabled INTEGER NOT NULL DEFAULT 1
- rate_budget INTEGER NOT NULL DEFAULT 60
- timezone TEXT NOT NULL DEFAULT 'Asia/Kolkata'
- supported_frequency TEXT NOT NULL DEFAULT 'daily'
- health_status TEXT NOT NULL DEFAULT 'ready'
- last_attempt_at TEXT
- last_success_at TEXT
- error_message TEXT
- created_at TEXT NOT NULL
- updated_at TEXT NOT NULL

### table `instrument_registry`  (defined in backend/app/backoffice/db.py)
- id TEXT PRIMARY KEY
- exchange TEXT NOT NULL DEFAULT 'NSE'
- symbol TEXT NOT NULL
- name TEXT NOT NULL
- asset_class TEXT NOT NULL
- currency TEXT NOT NULL DEFAULT 'INR'
- base_currency TEXT
- quote_currency TEXT
- unit TEXT NOT NULL DEFAULT 'index_pts'
- source_id TEXT NOT NULL
- source_identifier TEXT
- contract_convention TEXT
- valid_from TEXT
- valid_to TEXT
- created_at TEXT NOT NULL

### table `observations`  (defined in backend/app/backoffice/db.py)
- id INTEGER PRIMARY KEY AUTOINCREMENT
- instrument_id TEXT NOT NULL
- observed_at TEXT NOT NULL
- reference_period TEXT
- published_at TEXT
- fetched_at TEXT NOT NULL
- value_numeric REAL
- value_text TEXT
- frequency TEXT NOT NULL DEFAULT 'daily'
- vintage TEXT NOT NULL DEFAULT 'initial'
- provenance TEXT NOT NULL DEFAULT 'automated'
- quality_flags TEXT NOT NULL DEFAULT 'ok'
- raw_hash TEXT
- UNIQUE(instrument_id, observed_at, vintage, provenance)

### table `option_snapshots`  (defined in backend/app/backoffice/db.py)
- id TEXT PRIMARY KEY
- exchange TEXT NOT NULL
- underlying_symbol TEXT NOT NULL
- underlying_price REAL
- snapshot_timestamp TEXT NOT NULL
- fetched_at TEXT NOT NULL
- source TEXT NOT NULL
- pcr_oi REAL
- pcr_volume REAL
- total_call_oi INTEGER
- total_put_oi INTEGER
- total_call_volume INTEGER
- total_put_volume INTEGER

### table `option_contracts`  (defined in backend/app/backoffice/db.py)
- id TEXT PRIMARY KEY
- snapshot_id TEXT NOT NULL
- exchange TEXT NOT NULL
- underlying_symbol TEXT NOT NULL
- expiry_date TEXT NOT NULL
- strike_price REAL NOT NULL
- option_type TEXT NOT NULL
- contract_id TEXT
- lot_size INTEGER NOT NULL DEFAULT 1
- last_price REAL
- oi INTEGER NOT NULL DEFAULT 0
- oi_change INTEGER NOT NULL DEFAULT 0
- volume INTEGER NOT NULL DEFAULT 0
- implied_vol REAL

### table `flows`  (defined in backend/app/backoffice/db.py)
- id TEXT PRIMARY KEY
- source_id TEXT NOT NULL
- report_date TEXT NOT NULL
- category TEXT NOT NULL
- segment TEXT NOT NULL
- gross_buy REAL NOT NULL
- gross_sell REAL NOT NULL
- net REAL NOT NULL
- unit TEXT NOT NULL DEFAULT 'inr_crore'
- status TEXT NOT NULL DEFAULT 'provisional'
- vintage TEXT NOT NULL DEFAULT 'initial'
- created_at TEXT NOT NULL

### table `pms_strategy_observations`  (defined in backend/app/backoffice/db.py)
- id TEXT PRIMARY KEY
- provider TEXT NOT NULL
- strategy_name TEXT NOT NULL
- approach TEXT
- category TEXT
- report_month TEXT NOT NULL
- aum_crore REAL
- return_1m REAL
- return_3m REAL
- return_6m REAL
- return_1y REAL
- cagr_3y REAL
- cagr_5y REAL
- cagr_since_inception REAL
- inception_date TEXT
- benchmark_name TEXT
- benchmark_return_1y REAL
- fee_structure_desc TEXT
- source TEXT NOT NULL DEFAULT 'APMI'
- created_at TEXT NOT NULL

### table `portfolio_positions`  (defined in backend/app/backoffice/db.py)
- id TEXT PRIMARY KEY
- account_id TEXT NOT NULL
- valuation_date TEXT NOT NULL
- security_type TEXT NOT NULL
- symbol_or_isin TEXT NOT NULL
- security_name TEXT NOT NULL
- quantity REAL NOT NULL
- cost_price_paise INTEGER
- market_price_paise INTEGER
- market_value_paise INTEGER NOT NULL
- weight_pct REAL
- created_at TEXT NOT NULL

### table `portfolio_cashflows`  (defined in backend/app/backoffice/db.py)
- id TEXT PRIMARY KEY
- account_id TEXT NOT NULL
- flow_date TEXT NOT NULL
- flow_type TEXT NOT NULL
- amount_paise INTEGER NOT NULL
- description TEXT
- created_at TEXT NOT NULL

### table `portfolio_valuations`  (defined in backend/app/backoffice/db.py)
- id TEXT PRIMARY KEY
- account_id TEXT NOT NULL
- valuation_date TEXT NOT NULL
- nav_per_unit REAL
- total_units REAL
- total_value_paise INTEGER NOT NULL
- cash_balance_paise INTEGER NOT NULL DEFAULT 0
- fees_accrued_paise INTEGER NOT NULL DEFAULT 0
- holdings_coverage_pct REAL NOT NULL DEFAULT 100.0
- xirr_pct REAL
- twr_pct REAL
- source TEXT NOT NULL DEFAULT 'statement_import'
- created_at TEXT NOT NULL

### table `fund_holdings`  (defined in backend/app/backoffice/db.py)
- id TEXT PRIMARY KEY
- scheme_code TEXT NOT NULL
- disclosure_date TEXT NOT NULL
- isin TEXT
- company_name TEXT NOT NULL
- sector TEXT
- asset_class TEXT NOT NULL DEFAULT 'equity'
- weight_pct REAL NOT NULL
- rating TEXT
- created_at TEXT NOT NULL

### table `watchlists`  (defined in backend/app/backoffice/db.py)
- id TEXT PRIMARY KEY
- staff_id TEXT NOT NULL
- name TEXT NOT NULL
- item_type TEXT NOT NULL
- item_id TEXT NOT NULL
- created_at TEXT NOT NULL

### table `research_notes`  (defined in backend/app/backoffice/db.py)
- id TEXT PRIMARY KEY
- staff_id TEXT NOT NULL
- entity_type TEXT NOT NULL
- entity_id TEXT NOT NULL
- title TEXT NOT NULL
- content TEXT NOT NULL
- tags TEXT
- created_at TEXT NOT NULL
- updated_at TEXT NOT NULL

### table `import_jobs`  (defined in backend/app/backoffice/db.py)
- id TEXT PRIMARY KEY
- staff_id TEXT NOT NULL
- import_type TEXT NOT NULL
- filename TEXT NOT NULL
- total_rows INTEGER NOT NULL DEFAULT 0
- valid_rows INTEGER NOT NULL DEFAULT 0
- error_rows INTEGER NOT NULL DEFAULT 0
- status TEXT NOT NULL DEFAULT 'preview'
- summary_json TEXT
- errors_json TEXT
- created_at TEXT NOT NULL
- committed_at TEXT

### table `operations_filings`  (defined in backend/app/backoffice/db.py)
- id TEXT PRIMARY KEY
- created_at TEXT NOT NULL
- form_title TEXT NOT NULL
- form_url TEXT
- household_id TEXT
- client_name TEXT
- folio TEXT
- filled_by_id TEXT
- filled_by_name TEXT
- status INTEGER NOT NULL DEFAULT 0
- pdf BLOB

### table `email_optouts`  (defined in backend/app/backoffice/db.py)
- customer_id TEXT PRIMARY KEY
- created_at TEXT NOT NULL
- source TEXT NOT NULL

### table `audit_events`  (defined in backend/app/backoffice/db.py)
- id TEXT PRIMARY KEY
- staff_id TEXT
- action TEXT NOT NULL
- target_type TEXT NOT NULL
- target_id TEXT
- details_json TEXT
- ip_address TEXT
- created_at TEXT NOT NULL

### table `collector_runs`  (defined in backend/app/backoffice/db.py)
- id TEXT PRIMARY KEY
- source_id TEXT NOT NULL
- status TEXT NOT NULL
- records_ingested INTEGER NOT NULL DEFAULT 0
- error_message TEXT
- duration_ms INTEGER NOT NULL DEFAULT 0
- started_at TEXT NOT NULL
- completed_at TEXT

### table `fh_reco_episode`  (defined in backend/app/backoffice/fh_history.py)
- id TEXT PRIMARY KEY, scheme_code TEXT NOT NULL, plan TEXT, started_on TEXT, ended_on TEXT, origin TEXT NOT NULL, prev_episode_id TEXT, created_at TEXT NOT NULL); CREATE INDEX IF NOT EXISTS ix_fh_episode_code ON fh_reco_episode(scheme_code); CREATE UNIQUE INDEX IF NOT EXISTS ux_fh_episode_active ON fh_reco_episode(scheme_code) WHERE ended_on IS NULL; CREATE TABLE IF NOT EXISTS fh_snapshot (id TEXT PRIMARY KEY, scheme_code TEXT NOT NULL, episode_id TEXT, kind TEXT NOT NULL, label TEXT NOT NULL, version INTEGER NOT NULL DEFAULT 1, supersedes_id TEXT, captured_at TEXT NOT NULL, as_of TEXT, content_hash TEXT NOT NULL, model_version TEXT, config_hash TEXT, payload TEXT NOT NULL); CREATE INDEX IF NOT EXISTS ix_fh_snapshot_code ON fh_snapshot(scheme_code, captured_at); CREATE TABLE IF NOT EXISTS fh_reco_event (id TEXT PRIMARY KEY, episode_id TEXT NOT NULL, scheme_code TEXT NOT NULL, plan TEXT, event_type TEXT NOT NULL, event_ts TEXT NOT NULL, effective_date TEXT, actor TEXT NOT NULL, reason TEXT, notes TEXT, prev_state TEXT, new_state TEXT, snapshot_id TEXT, model_version TEXT, config_hash TEXT); CREATE INDEX IF NOT EXISTS ix_fh_event_code ON fh_reco_event(scheme_code, event_ts); CREATE TABLE IF NOT EXISTS fh_thesis_note (id TEXT PRIMARY KEY, episode_id TEXT NOT NULL, review_date TEXT, actor TEXT NOT NULL, missed TEXT, future_selection TEXT, conclusion TEXT, created_at TEXT NOT NULL); CREATE TRIGGER IF NOT EXISTS fh_snapshot_no_update BEFORE UPDATE ON fh_snapshot BEGIN SELECT RAISE(ABORT, 'fh_snapshot is immutable'); END; CREATE TRIGGER IF NOT EXISTS fh_snapshot_no_delete BEFORE DELETE ON fh_snapshot BEGIN SELECT RAISE(ABORT, 'fh_snapshot is immutable'); END; CREATE TRIGGER IF NOT EXISTS fh_event_no_update BEFORE UPDATE ON fh_reco_event BEGIN SELECT RAISE(ABORT, 'fh_reco_event is append-only'); END; CREATE TRIGGER IF NOT EXISTS fh_event_no_delete BEFORE DELETE ON fh_reco_event BEGIN SELECT RAISE(ABORT, 'fh_reco_event is append-only'); END; """ _READY: set[str] = set() def _conn() -> sqlite3.Connection: conn = _sqlite.get_default_connection() key = str(_sqlite.get_default_db_path()) if key not in _READY: with conn: for stmt in _DDL.split(";\n"): # triggers contain no inner ';' followed by newline if stmt.strip(): conn.execute(stmt) _READY.add(key) return conn IST = timezone(timedelta(hours=5, minutes=30)) def _now() -> str: return datetime.now(UTC).isoformat() def today_ist() -> date: return datetime.now(IST).date() def _v(x: Any) -> Any: """JSON-safe
- NaN -> None.""" if x is None: return None if isinstance(x
- (np.floating, float)): return None if np.isnan(x) else round(float(x), 6) if isinstance(x
- (np.integer,)): return int(x) if isinstance(x
- (np.bool_,)): return bool(x) if isinstance(x
- (list, tuple)): return [_v(i) for i in x] return x def config_hash(cfg: dict) -> str: return hashlib.sha1(json.dumps(cfg, sort_keys=True, default=str).encode()).hexdigest()[:10] # --- snapshot payload --------------------------------------------------------------------------------------------------- _RET = {"1m": "ret_1m"
- 3m": "ret_3m"
- 1y": "ret_1y"
- 3y": "cagr_3y"
- 5y": "cagr_5y"} def period_comparison(r: pd.Series, bench: dict[str, float | None]) -> list[dict]: """Fund vs benchmark and fund vs category average
- kept as two separate comparisons. Excess is a simple return difference in percentage points
- never called alpha (Jensen alpha is a separate, imported figure).""" out = [] for label
- col in _RET.items(): fund
- cat = _v(r.get(col))
- _v(r.get(f"{col}_cat")) b = bench.get(col) out.append({ "period": label
- fund": fund
- benchmark": b
- category_average": cat
- excess_vs_benchmark_pp": None if fund is None or b is None else round(fund - b, 3)
- excess_vs_category_pp": None if fund is None or cat is None else round(fund - cat, 3)
- return_basis": "absolute" if label in ("1m", "3m") else ("absolute (1Y

### table `mf_managers`  (SQLAlchemy model `MfManagerModel` in backend/app/backoffice/models.py)
- scheme_code: String(64), primary_key=True
- manager_name: String(120), nullable=False
- manager_start: String(20), nullable=True
- source: String(64), nullable=False, default="manual_import"
- provenance: String(64), nullable=False, default="manual"
- updated_at: String(50), nullable=False

### table `mf_quartile_external`  (SQLAlchemy model `MfQuartileExternalModel` in backend/app/backoffice/models.py)
- scheme_code: String(64), primary_key=True
- window_years: Integer, primary_key=True, default=2
- as_of: String(20), primary_key=True
- quartile: Integer, nullable=False
- source: String(64), nullable=False
- source_url: String(255), nullable=True
- fetched_at: String(50), nullable=False

### table `mf_benchmark_nav`  (SQLAlchemy model `MfBenchmarkNavModel` in backend/app/backoffice/models.py)
- instrument_id: String(64), primary_key=True
- date: String(20), primary_key=True
- nav: Float, nullable=False
- provenance: String(64), nullable=False, default="imported"

### table `mf_screening_metrics`  (SQLAlchemy model `MfScreeningMetricsModel` in backend/app/backoffice/models.py)
- scheme_code: String(64), primary_key=True
- as_of: String(20), nullable=False
- cat: String(64), index=True, nullable=False
- amc: String(120), index=True, nullable=True
- scheme_name: String(255), nullable=False
- manager_name: String(120), nullable=True
- manager_tenure_years: Float, nullable=True
- tenure_ratio: Float, nullable=True
- alpha: Float, nullable=True
- beta: Float, nullable=True
- std_dev: Float, nullable=True
- r_squared: Float, nullable=True
- information_ratio: Float, nullable=True
- tracking_error: Float, nullable=True
- treynor: Float, nullable=True
- sharpe: Float, nullable=True
- sortino: Float, nullable=True
- up_capture: Float, nullable=True
- down_capture: Float, nullable=True
- max_drawdown: Float, nullable=True
- expense_ratio: Float, nullable=True
- ret_1y: Float, nullable=True
- cagr_3y: Float, nullable=True
- cagr_5y: Float, nullable=True
- cagr_si: Float, nullable=True
- bench_1y: Float, nullable=True
- bench_3y: Float, nullable=True
- bench_5y: Float, nullable=True
- bench_si: Float, nullable=True
- cat_avg_1y: Float, nullable=True
- cat_avg_3y: Float, nullable=True
- cat_avg_5y: Float, nullable=True
- cat_avg_si: Float, nullable=True
- quartile_2y: Integer, nullable=True
- quartile_source: String(64), nullable=True
- rf_source: String(64), nullable=True
- benchmark_source: String(64), nullable=True
- history_years: Float, nullable=True
- quality_flags: String(120), nullable=True
- provenance_json: Text, nullable=True

### table `screening_presets`  (SQLAlchemy model `ScreeningPresetModel` in backend/app/backoffice/models.py)
- id: String(36), primary_key=True
- staff_id: String(36), index=True, nullable=False
- name: String(120), nullable=False
- filters_json: Text, nullable=False
- created_at: String(50), nullable=False
- updated_at: String(50), nullable=False

### table `screening_runs`  (SQLAlchemy model `ScreeningRunModel` in backend/app/backoffice/models.py)
- id: String(36), primary_key=True
- staff_id: String(36), index=True, nullable=False
- preset_id: String(36), nullable=True
- filters_json: Text, nullable=False
- stage_counts_json: Text, nullable=False
- created_at: String(50), nullable=False

### table `mf_research_shortlist`  (SQLAlchemy model `MfResearchShortlistModel` in backend/app/backoffice/models.py)
- id: String(36), primary_key=True
- staff_id: String(36), index=True, nullable=False
- scheme_code: String(64), nullable=False
- reason: Text, nullable=True
- status: String(32), nullable=False, default="active"
- created_at: String(50), nullable=False
- updated_at: String(50), nullable=False

### table `factsheets`  (defined in backend/app/backoffice/repository.py)
- id INTEGER PRIMARY KEY AUTOINCREMENT
- source_key TEXT NOT NULL
- period TEXT NOT NULL
- title TEXT NOT NULL
- url TEXT NOT NULL
- size_bytes INTEGER
- sha256 TEXT
- archived_path TEXT
- first_seen_at TEXT NOT NULL
- verified_at TEXT NOT NULL
- UNIQUE (source_key, period) ); CREATE INDEX IF NOT EXISTS ix_factsheets_source ON factsheets(source_key, period DESC); CREATE TABLE IF NOT EXISTS mf_schemes ( scheme_code TEXT PRIMARY KEY, scheme_name TEXT NOT NULL, amc TEXT, category TEXT, plan TEXT, scheme_option TEXT, isin TEXT, isin_reinvest TEXT, latest_nav REAL, nav_date TEXT, base_key TEXT, updated_at TEXT NOT NULL ); CREATE INDEX IF NOT EXISTS ix_mf_schemes_name ON mf_schemes(scheme_name); CREATE INDEX IF NOT EXISTS ix_mf_schemes_plan ON mf_schemes(plan); CREATE INDEX IF NOT EXISTS ix_mf_schemes_amc ON mf_schemes(amc); CREATE INDEX IF NOT EXISTS ix_mf_schemes_category ON mf_schemes(category); CREATE INDEX IF NOT EXISTS ix_mf_schemes_nav_date ON mf_schemes(nav_date); CREATE TABLE IF NOT EXISTS mf_ter ( base_key TEXT PRIMARY KEY, scheme_name TEXT NOT NULL, regular_ter_pct REAL, direct_ter_pct REAL, as_of TEXT, updated_at TEXT NOT NULL ); CREATE TABLE IF NOT EXISTS pms_providers ( apmi_id TEXT PRIMARY KEY, name TEXT NOT NULL, updated_at TEXT NOT NULL ); CREATE TABLE IF NOT EXISTS pms_apmi_strategies ( provider TEXT NOT NULL
- strategy_name TEXT NOT NULL
- strategy_type TEXT NOT NULL
- service_type TEXT NOT NULL
- as_on TEXT NOT NULL
- ia_id TEXT
- aum_crore REAL
- return_1m REAL
- return_3m REAL
- return_6m REAL
- return_9m REAL
- return_1y REAL
- return_2y REAL
- return_3y REAL
- return_4y REAL
- return_5y REAL
- return_since_inception REAL
- updated_at TEXT NOT NULL
- PRIMARY KEY (provider, strategy_name, strategy_type, service_type, as_on) ); CREATE INDEX IF NOT EXISTS ix_pms_apmi_as_on ON pms_apmi_strategies(as_on); CREATE TABLE IF NOT EXISTS pms_strategy_details ( ia_id TEXT PRIMARY KEY, detail_json TEXT NOT NULL, fetched_at TEXT NOT NULL ); CREATE TABLE IF NOT EXISTS news_items ( id TEXT PRIMARY KEY, source_id TEXT NOT NULL, source_name TEXT NOT NULL, category TEXT NOT NULL, title TEXT NOT NULL, link TEXT NOT NULL, summary TEXT, published_at TEXT, fetched_at TEXT NOT NULL ); CREATE INDEX IF NOT EXISTS ix_news_published ON news_items(published_at); CREATE TABLE IF NOT EXISTS mf_managers ( scheme_code TEXT PRIMARY KEY, manager_name TEXT NOT NULL, manager_start TEXT, source TEXT NOT NULL, provenance TEXT NOT NULL, updated_at TEXT NOT NULL ); CREATE TABLE IF NOT EXISTS mf_quartile_external ( scheme_code TEXT
- window_years INTEGER
- as_of TEXT
- quartile INTEGER
- source TEXT
- source_url TEXT
- fetched_at TEXT
- PRIMARY KEY (scheme_code, window_years, as_of) ); CREATE TABLE IF NOT EXISTS mf_benchmark_nav ( instrument_id TEXT
- date TEXT
- nav REAL
- provenance TEXT
- PRIMARY KEY (instrument_id, date) ); CREATE TABLE IF NOT EXISTS mf_screening_metrics ( scheme_code TEXT PRIMARY KEY, as_of TEXT NOT NULL, cat TEXT NOT NULL, amc TEXT, scheme_name TEXT NOT NULL, manager_name TEXT, manager_tenure_years REAL, tenure_ratio REAL, alpha REAL, beta REAL, std_dev REAL, r_squared REAL, information_ratio REAL, tracking_error REAL, treynor REAL, sharpe REAL, sortino REAL, up_capture REAL, down_capture REAL, max_drawdown REAL, expense_ratio REAL, ret_1y REAL, cagr_3y REAL, cagr_5y REAL, cagr_si REAL, bench_1y REAL, bench_3y REAL, bench_5y REAL, bench_si REAL, cat_avg_1y REAL, cat_avg_3y REAL, cat_avg_5y REAL, cat_avg_si REAL, quartile_2y INTEGER, quartile_source TEXT, rf_source TEXT, benchmark_source TEXT, history_years REAL, quality_flags TEXT, provenance_json TEXT ); CREATE INDEX IF NOT EXISTS ix_mf_screening_cat ON mf_screening_metrics(cat); CREATE INDEX IF NOT EXISTS ix_mf_screening_amc ON mf_screening_metrics(amc); CREATE TABLE IF NOT EXISTS screening_presets ( id TEXT PRIMARY KEY, staff_id TEXT NOT NULL, name TEXT NOT NULL, filters_json TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL ); CREATE INDEX IF NOT EXISTS ix_screening_presets_staff ON screening_presets(staff_id); CREATE TABLE IF NOT EXISTS screening_runs ( id TEXT PRIMARY KEY, staff_id TEXT NOT NULL, preset_id TEXT, filters_json TEXT NOT NULL, stage_counts_json TEXT NOT NULL, created_at TEXT NOT NULL ); CREATE INDEX IF NOT EXISTS ix_screening_runs_staff ON screening_runs(staff_id); CREATE TABLE IF NOT EXISTS briefings ( brief_date TEXT PRIMARY KEY, generated_at TEXT NOT NULL, version INTEGER NOT NULL DEFAULT 1, payload_json TEXT NOT NULL ); CREATE INDEX IF NOT EXISTS ix_briefings_date ON briefings(brief_date DESC); CREATE TABLE IF NOT EXISTS mf_research_shortlist ( id TEXT PRIMARY KEY
- staff_id TEXT NOT NULL
- scheme_code TEXT NOT NULL
- reason TEXT
- status TEXT NOT NULL DEFAULT 'active'
- created_at TEXT NOT NULL
- updated_at TEXT NOT NULL
- UNIQUE (staff_id, scheme_code) ); CREATE INDEX IF NOT EXISTS ix_mf_research_shortlist_staff ON mf_research_shortlist(staff_id, status); CREATE TABLE IF NOT EXISTS mf_research_watchlists ( id TEXT PRIMARY KEY
- staff_id TEXT NOT NULL
- name TEXT NOT NULL
- created_at TEXT NOT NULL
- UNIQUE (staff_id, name) ); CREATE TABLE IF NOT EXISTS mf_research_watchlist_items ( watchlist_id TEXT NOT NULL REFERENCES mf_research_watchlists(id) ON DELETE CASCADE
- scheme_code TEXT NOT NULL
- created_at TEXT NOT NULL
- PRIMARY KEY (watchlist_id, scheme_code) ); CREATE TABLE IF NOT EXISTS equity_baskets ( id TEXT PRIMARY KEY
- staff_id TEXT NOT NULL
- name TEXT NOT NULL
- symbols TEXT NOT NULL DEFAULT '[]'
- created_at TEXT NOT NULL
- updated_at TEXT NOT NULL
- UNIQUE (staff_id, name) ); CREATE TABLE IF NOT EXISTS equity_holdings ( basket_id TEXT NOT NULL REFERENCES equity_baskets(id) ON DELETE CASCADE
- symbol TEXT NOT NULL
- qty REAL
- buy_price REAL
- PRIMARY KEY (basket_id, symbol) ); CREATE TABLE IF NOT EXISTS equity_seed_done (basket_id TEXT PRIMARY KEY); """ _LIVE_TABLES_READY: set[str] = set() def _utcnow() -> str: return datetime.now(UTC).isoformat() def _new_id() -> str: return uuid.uuid4().hex class BackofficeRepository: """Repository handling all backoffice queries and transactions.""" # MF facet lists (AMCs, categories, plan counts) change only when the AMFI # feed refreshes
- so cache them briefly to avoid 3 heavy scans per request. _MF_FACETS_TTL_SECONDS = 3600.0 def __init__(self) -> None: ensure_backoffice_schema() self._mf_facets_cache: dict[str
- Any] | None = None self._mf_facets_cached_at: float = 0.0 def _conn(self): ensure_backoffice_schema() conn = _sqlite.get_default_connection() key = str(_sqlite.get_default_db_path()) if key not in _LIVE_TABLES_READY: try: # Tables added after the 0005 migration are created lazily so existing volumes need no migration. with conn: for stmt in _LIVE_TABLES_SQL.strip().split(";"): if stmt.strip(): conn.execute(stmt) cols = {r["name"] for r in conn.execute("PRAGMA table_info(mf_schemes

### table `trade_desk`  (defined in backend/app/backoffice/trade/store.py)
- staff_id TEXT NOT NULL
- desk_id TEXT NOT NULL DEFAULT 'default'
- state TEXT NOT NULL
- updated_at TEXT NOT NULL
- PRIMARY KEY (staff_id, desk_id)

### table `val_batches`  (SQLAlchemy model `ValBatch` in backend/app/backoffice/valuation/models.py)
- revision_no: Integer, nullable=False, default=1

### table `val_source_files`  (SQLAlchemy model `ValSourceFile` in backend/app/backoffice/valuation/models.py)
- batch_id: ForeignKey("val_batches.id"), nullable=False, index=True
- size_bytes: Integer, nullable=False
- warnings_json: Text, nullable=True
- errors_json: Text, nullable=True

### table `val_accounts`  (SQLAlchemy model `ValAccount` in backend/app/backoffice/valuation/models.py)
- batch_id: ForeignKey("val_batches.id"), nullable=False, index=True
- source_file_id: ForeignKey("val_source_files.id"), nullable=False
- cash_balance: Float, nullable=True
- provider_total_value: Float, nullable=True
- provider_total_invested: Float, nullable=True
- opening_value: Float, nullable=True
- realised_gain: Float, nullable=True
- unrealised_gain: Float, nullable=True
- income: Float, nullable=True
- fees: Float, nullable=True

### table `val_holdings`  (SQLAlchemy model `ValHolding` in backend/app/backoffice/valuation/models.py)
- batch_id: ForeignKey("val_batches.id"), nullable=False, index=True
- account_id: ForeignKey("val_accounts.id"), nullable=False, index=True
- source_file_id: ForeignKey("val_source_files.id"), nullable=False
- quantity: Float, nullable=True
- avg_cost: Float, nullable=True
- invested_amount: Float, nullable=True
- price: Float, nullable=True
- market_value: Float, nullable=True
- unrealised_gain: Float, nullable=True
- realised_gain: Float, nullable=True
- income: Float, nullable=True
- source_row: Integer, nullable=True

### table `val_cashflows`  (SQLAlchemy model `ValCashflow` in backend/app/backoffice/valuation/models.py)
- batch_id: ForeignKey("val_batches.id"), nullable=False, index=True
- account_id: ForeignKey("val_accounts.id"), nullable=False
- source_file_id: ForeignKey("val_source_files.id"), nullable=False
- external: Integer, nullable=False, default=1) # 0 = internal transfer (excluded from XIRR
- source_row: Integer, nullable=True

### table `val_reconciliation`  (SQLAlchemy model `ValReconciliation` in backend/app/backoffice/valuation/models.py)
- batch_id: ForeignKey("val_batches.id"), nullable=False, index=True
- expected: Float, nullable=True
- actual: Float, nullable=True
- difference: Float, nullable=True
- run_no: Integer, nullable=False, default=1

### table `val_snapshots`  (SQLAlchemy model `ValSnapshot` in backend/app/backoffice/valuation/models.py)
- batch_id: ForeignKey("val_batches.id"), nullable=False, unique=True
- revision_no: Integer, nullable=False
- total_value: Float, nullable=False
- payload_json: Text, nullable=False

### table `val_report_versions`  (SQLAlchemy model `ValReportVersion` in backend/app/backoffice/valuation/models.py)
- snapshot_id: ForeignKey("val_snapshots.id"), nullable=False, index=True
- size_bytes: Integer, nullable=False

### table `val_audit_log`  (SQLAlchemy model `ValAuditLog` in backend/app/backoffice/valuation/models.py)
- id: Integer, primary_key=True, autoincrement=True
- detail: Text, nullable=True

### table `plans`  (SQLAlchemy model `Base` in backend/app/db/models.py)
- id: String(36), primary_key=True
- created_at: String(50), nullable=False
- request: Text, nullable=False
- result: Text, nullable=False
- customer_id: String(36), nullable=True
- id: String(36), primary_key=True
- name: String(120), nullable=False
- email: String(255), nullable=False, unique=True
- mobile: String(16), nullable=False, unique=True
- password_hash: String(255), nullable=False
- role: String(16), nullable=False, default="customer"
- assigned_rm_id: String(36), nullable=True
- is_staff: Integer, nullable=False, default=0
- status: String(16), nullable=False, default="active"
- must_change_password: Integer, nullable=False, default=0
- revoked_before: String(50), nullable=True
- pages: String(2000), nullable=True
- created_at: String(50), nullable=False
- token_sha256: String(64), primary_key=True
- customer_id: String(36), nullable=False
- created_at: String(50), nullable=False
- expires_at: String(50), nullable=False
- scheme_code: String(32), primary_key=True
- scheme_name: String(255), nullable=False
- amc: String(120), nullable=False
- category: String(120), nullable=False
- plan: String(32), nullable=False, default="Regular"
- option: String(32), nullable=False, default="Growth"
- isin: String(32), nullable=True
- latest_nav: Float, nullable=True
- latest_nav_date: String(32), nullable=True
- data_quality: String(32), nullable=False, default="ok"
- scheme_code: String(32), primary_key=True
- ret_1m: Float, nullable=True
- ret_3m: Float, nullable=True
- ret_6m: Float, nullable=True
- ret_1y: Float, nullable=True
- cagr_3y: Float, nullable=True
- cagr_5y: Float, nullable=True
- cagr_7y: Float, nullable=True
- cagr_10y: Float, nullable=True
- vol_3y: Float, nullable=True
- sharpe_3y: Float, nullable=True
- sortino_3y: Float, nullable=True
- max_drawdown_3y: Float, nullable=True
- max_drawdown_all: Float, nullable=True
- data_asof: String(32), nullable=False, default="2026-10-09"
- id: Integer, primary_key=True, autoincrement=True
- scheme_code: String(32), index=True, nullable=False
- date: String(32), index=True, nullable=False
- nav: Float, nullable=False
- session_id: String(36), primary_key=True
- created_at: String(50), nullable=False
- investor_name: String(120), nullable=True
- total_value: Float, nullable=False, default=0.0
- xirr: Float, nullable=True
- payload: Text, nullable=False

### table `customers`  (defined in backend/app/db/sqlite.py)
- id TEXT PRIMARY KEY
- name TEXT NOT NULL
- email TEXT NOT NULL UNIQUE
- mobile TEXT NOT NULL UNIQUE
- password_hash TEXT NOT NULL
- role TEXT NOT NULL DEFAULT 'customer'
- assigned_rm_id TEXT
- is_staff INTEGER NOT NULL DEFAULT 0
- status TEXT NOT NULL DEFAULT 'active'
- must_change_password INTEGER NOT NULL DEFAULT 0
- revoked_before TEXT
- created_at TEXT NOT NULL

### table `sessions`  (defined in backend/app/db/sqlite.py)
- token_sha256 TEXT PRIMARY KEY
- customer_id TEXT NOT NULL
- created_at TEXT NOT NULL
- expires_at TEXT NOT NULL

### table `cas_sessions`  (defined in backend/app/db/sqlite.py)
- session_id TEXT PRIMARY KEY
- created_at TEXT NOT NULL
- investor_name TEXT
- total_value REAL NOT NULL DEFAULT 0.0
- xirr REAL
- payload TEXT NOT NULL

### table `funds`  (defined in backend/app/db/sqlite.py)
- scheme_code TEXT PRIMARY KEY
- scheme_name TEXT NOT NULL
- amc TEXT NOT NULL
- category TEXT NOT NULL
- plan TEXT NOT NULL DEFAULT 'Regular'
- option TEXT NOT NULL DEFAULT 'Growth'
- isin TEXT
- latest_nav REAL
- latest_nav_date TEXT
- data_quality TEXT NOT NULL DEFAULT 'ok'

### table `metrics`  (defined in backend/app/db/sqlite.py)
- scheme_code TEXT PRIMARY KEY
- ret_1m REAL
- ret_3m REAL
- ret_6m REAL
- ret_1y REAL
- cagr_3y REAL
- cagr_5y REAL
- cagr_7y REAL
- cagr_10y REAL
- vol_3y REAL
- sharpe_3y REAL
- sortino_3y REAL
- max_drawdown_3y REAL
- max_drawdown_all REAL
- data_asof TEXT NOT NULL DEFAULT '2026-10-09'

### table `chat_messages`  (defined in backend/app/db/sqlite.py)
- id TEXT PRIMARY KEY
- customer_id TEXT NOT NULL
- sender_id TEXT NOT NULL
- from_staff INTEGER NOT NULL DEFAULT 0
- body TEXT NOT NULL
- created_at TEXT NOT NULL
- read_at TEXT

### table `fin_entries`  (defined in backend/app/db/sqlite.py)
- id TEXT PRIMARY KEY
- customer_id TEXT NOT NULL
- kind TEXT NOT NULL
- label TEXT NOT NULL
- amount INTEGER NOT NULL
- category TEXT NOT NULL DEFAULT ''
- monthly_payment INTEGER NOT NULL DEFAULT 0
- apr REAL NOT NULL DEFAULT 0
- due_day INTEGER
- liquid INTEGER NOT NULL DEFAULT 0
- created_at TEXT NOT NULL

### table `fin_prefs`  (defined in backend/app/db/sqlite.py)
- customer_id TEXT PRIMARY KEY
- reminders INTEGER NOT NULL DEFAULT 0
- share_household INTEGER NOT NULL DEFAULT 0

### table `fin_reminder_log`  (defined in backend/app/db/sqlite.py)
- customer_id TEXT NOT NULL
- key TEXT NOT NULL
- sent_at TEXT NOT NULL
- PRIMARY KEY (customer_id, key)

### table `fin_snapshots`  (defined in backend/app/db/sqlite.py)
- customer_id TEXT NOT NULL
- month TEXT NOT NULL
- data TEXT NOT NULL
- PRIMARY KEY (customer_id, month)

### table `holdings`  (defined in backend/app/db/sqlite.py)
- id TEXT PRIMARY KEY
- contact_id TEXT NOT NULL
- folio TEXT NOT NULL
- scheme_code TEXT NOT NULL
- scheme_name TEXT
- units REAL NOT NULL
- cost_paise INTEGER NOT NULL DEFAULT 0
- as_of TEXT NOT NULL
- source TEXT
- created_at TEXT NOT NULL
- updated_at TEXT
- created_by TEXT
- updated_by TEXT
- UNIQUE (contact_id, folio, scheme_code)

### table `sip_schedules`  (defined in backend/app/db/sqlite.py)
- id TEXT PRIMARY KEY
- contact_id TEXT NOT NULL
- scheme_code TEXT NOT NULL
- scheme_name TEXT
- type TEXT NOT NULL DEFAULT 'sip'
- amount_paise INTEGER NOT NULL
- day INTEGER NOT NULL
- start_date TEXT NOT NULL
- end_date TEXT
- mandate_id TEXT
- status TEXT NOT NULL DEFAULT 'active'
- bounce_count INTEGER NOT NULL DEFAULT 0
- last_bounce_at TEXT
- created_at TEXT NOT NULL
- updated_at TEXT
- created_by TEXT
- updated_by TEXT

### table `households`  (defined in backend/app/db_crm_core.py)
- id TEXT PRIMARY KEY
- name TEXT NOT NULL
- primary_customer_id TEXT
- rm_id TEXT
- notes TEXT
- created_at TEXT NOT NULL
- updated_at TEXT
- created_by TEXT
- updated_by TEXT

### table `household_members`  (defined in backend/app/db_crm_core.py)
- id TEXT PRIMARY KEY
- household_id TEXT NOT NULL
- customer_id TEXT NOT NULL
- role TEXT NOT NULL DEFAULT 'other'
- UNIQUE(household_id, customer_id)

### table `leads`  (defined in backend/app/db_crm_core.py)
- id TEXT PRIMARY KEY
- sr_no INTEGER
- name TEXT NOT NULL
- email TEXT
- mobile TEXT
- source TEXT NOT NULL DEFAULT 'other'
- status TEXT NOT NULL DEFAULT 'new'
- assigned_rm_id TEXT
- notes TEXT
- created_at TEXT NOT NULL
- converted_household_id TEXT
- converted_at TEXT
- updated_at TEXT
- created_by TEXT
- updated_by TEXT

### table `opportunities`  (defined in backend/app/db_crm_core.py)
- id TEXT PRIMARY KEY
- household_id TEXT
- customer_id TEXT
- product_line TEXT NOT NULL
- title TEXT NOT NULL
- amount INTEGER
- stage TEXT NOT NULL
- probability INTEGER NOT NULL DEFAULT 0
- expected_close TEXT
- assigned_rm_id TEXT
- notes TEXT
- created_at TEXT NOT NULL
- updated_at TEXT NOT NULL
- lost_reason TEXT
- closed_at TEXT
- won_amount INTEGER
- created_by TEXT
- updated_by TEXT

### table `activities`  (defined in backend/app/db_crm_core.py)
- id TEXT PRIMARY KEY
- kind TEXT NOT NULL
- subject TEXT NOT NULL
- body TEXT
- household_id TEXT
- customer_id TEXT
- opportunity_id TEXT
- case_id TEXT
- lead_id TEXT
- policy_id TEXT
- fd_id TEXT
- due_at TEXT
- done_at TEXT
- assigned_rm_id TEXT
- created_at TEXT NOT NULL
- updated_at TEXT
- created_by TEXT
- updated_by TEXT

### table `cases`  (defined in backend/app/db_crm_core.py)
- id TEXT PRIMARY KEY
- customer_id TEXT NOT NULL
- category TEXT NOT NULL
- subject TEXT NOT NULL
- body TEXT
- status TEXT NOT NULL DEFAULT 'open'
- sla_due_at TEXT
- created_at TEXT NOT NULL
- resolved_at TEXT
- updated_at TEXT
- created_by TEXT
- updated_by TEXT

### table `audit_log`  (defined in backend/app/db_crm_core.py)
- id TEXT PRIMARY KEY
- entity TEXT NOT NULL
- entity_id TEXT NOT NULL
- field TEXT NOT NULL
- old TEXT
- new TEXT
- actor_id TEXT
- at TEXT NOT NULL

### table `crm_list_views`  (defined in backend/app/db_crm_core.py)
- id TEXT PRIMARY KEY
- user_id TEXT NOT NULL
- entity TEXT NOT NULL
- name TEXT NOT NULL
- filters TEXT NOT NULL DEFAULT '{}'
- columns TEXT NOT NULL DEFAULT '[]'
- is_default INTEGER NOT NULL DEFAULT 0
- created_at TEXT NOT NULL
- updated_at TEXT NOT NULL
- UNIQUE(user_id, entity, name)

### table `insurance_policies`  (defined in backend/app/db_crm_products.py)
- id TEXT PRIMARY KEY
- household_id TEXT
- customer_id TEXT
- policy_type TEXT NOT NULL
- insurer TEXT
- policy_no TEXT
- premium_amount INTEGER
- premium_due_date TEXT
- renewal_date TEXT
- status TEXT NOT NULL DEFAULT 'active'
- notes TEXT
- created_at TEXT NOT NULL
- updated_at TEXT NOT NULL

### table `fixed_deposits`  (defined in backend/app/db_crm_products.py)
- id TEXT PRIMARY KEY
- household_id TEXT
- customer_id TEXT
- company TEXT
- amount INTEGER
- interest_rate REAL
- start_date TEXT
- maturity_date TEXT
- status TEXT NOT NULL DEFAULT 'active'
- notes TEXT
- created_at TEXT NOT NULL
- updated_at TEXT NOT NULL

### table `pms_accounts`  (defined in backend/app/db_crm_products.py)
- id TEXT PRIMARY KEY
- household_id TEXT
- customer_id TEXT
- provider TEXT
- agreement_date TEXT
- amount INTEGER
- fee_fixed_pct REAL
- fee_performance_pct REAL
- hurdle_pct REAL
- high_water_mark INTEGER NOT NULL DEFAULT 0
- exit_load_pct REAL
- disclosure_doc_version TEXT
- disclosure_given_at TEXT
- fee_acknowledged_at TEXT
- reporting_cycle TEXT NOT NULL DEFAULT 'quarterly'
- last_report_at TEXT
- accredited_investor INTEGER NOT NULL DEFAULT 0
- status TEXT NOT NULL DEFAULT 'prospect'
- created_at TEXT NOT NULL
- updated_at TEXT NOT NULL

### table `kyc_records`  (defined in backend/app/db_crm_products.py)
- customer_id TEXT PRIMARY KEY
- pan_last4 TEXT
- kra_status TEXT NOT NULL DEFAULT 'unknown'
- ckyc_id TEXT
- updated_at TEXT NOT NULL

### table `mandates`  (defined in backend/app/db_crm_products.py)
- id TEXT PRIMARY KEY
- customer_id TEXT NOT NULL
- umrn TEXT
- bank_name TEXT
- amount_cap INTEGER
- status TEXT NOT NULL DEFAULT 'registered'
- created_at TEXT NOT NULL

### table `consents`  (defined in backend/app/db_crm_products.py)
- id TEXT PRIMARY KEY
- customer_id TEXT NOT NULL
- purpose TEXT NOT NULL
- granted INTEGER NOT NULL
- notice_version TEXT
- granted_at TEXT
- withdrawn_at TEXT
- UNIQUE(customer_id, purpose)

### table `suitability_records`  (defined in backend/app/db_crm_products.py)
- id TEXT PRIMARY KEY
- customer_id TEXT NOT NULL
- financial_status TEXT
- investment_experience TEXT
- objectives TEXT
- risk_band TEXT
- recorded_by_rm_id TEXT
- recorded_at TEXT NOT NULL

### table `disclosure_logs`  (defined in backend/app/db_crm_products.py)
- id TEXT PRIMARY KEY
- customer_id TEXT NOT NULL
- opportunity_id TEXT
- schemes_compared TEXT
- commissions_disclosed TEXT
- regular_plan_noted INTEGER NOT NULL DEFAULT 0
- created_at TEXT NOT NULL

### table `hrms_employees`  (defined in backend/app/hrms_db.py)
- id TEXT PRIMARY KEY, emp_code TEXT UNIQUE NOT NULL, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, phone TEXT, designation TEXT NOT NULL, department TEXT NOT NULL, joining_date TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'active', manager_name TEXT, pan TEXT, uan TEXT, bank_name TEXT, bank_account TEXT, bank_ifsc TEXT, ctc INTEGER NOT NULL DEFAULT 0, basic INTEGER NOT NULL DEFAULT 0, hra INTEGER NOT NULL DEFAULT 0, special_allowance INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL, updated_at TEXT NOT NULL ); CREATE TABLE IF NOT EXISTS hrms_letters ( id TEXT PRIMARY KEY
- employee_id TEXT REFERENCES hrms_employees(id), letter_type TEXT NOT NULL, title TEXT NOT NULL, placeholders_json TEXT NOT NULL, content TEXT NOT NULL, created_at TEXT NOT NULL, generated_by TEXT ); CREATE TABLE IF NOT EXISTS hrms_payroll_runs ( id TEXT PRIMARY KEY, month INTEGER NOT NULL, year INTEGER NOT NULL, total_gross INTEGER NOT NULL DEFAULT 0, total_deductions INTEGER NOT NULL DEFAULT 0, total_net INTEGER NOT NULL DEFAULT 0, employee_count INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'draft', created_at TEXT NOT NULL ); CREATE TABLE IF NOT EXISTS hrms_payslips ( id TEXT PRIMARY KEY
- run_id TEXT REFERENCES hrms_payroll_runs(id)
- employee_id TEXT REFERENCES hrms_employees(id), month INTEGER NOT NULL, year INTEGER NOT NULL, days_in_month INTEGER NOT NULL DEFAULT 30, days_worked INTEGER NOT NULL DEFAULT 30, gross_pay INTEGER NOT NULL DEFAULT 0, basic INTEGER NOT NULL DEFAULT 0, hra INTEGER NOT NULL DEFAULT 0, special_allowance INTEGER NOT NULL DEFAULT 0, pf_deduction INTEGER NOT NULL DEFAULT 0, pt_deduction INTEGER NOT NULL DEFAULT 0, tds_deduction INTEGER NOT NULL DEFAULT 0, total_deductions INTEGER NOT NULL DEFAULT 0, net_pay INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'draft', dispatched_at TEXT, created_at TEXT NOT NULL ); CREATE TABLE IF NOT EXISTS hrms_attendance ( id TEXT PRIMARY KEY
- employee_id TEXT REFERENCES hrms_employees(id)
- date TEXT NOT NULL
- status TEXT NOT NULL
- punch_in TEXT
- punch_out TEXT
- notes TEXT
- UNIQUE(employee_id, date) ); CREATE TABLE IF NOT EXISTS hrms_leaves ( id TEXT PRIMARY KEY
- employee_id TEXT REFERENCES hrms_employees(id), leave_type TEXT NOT NULL, start_date TEXT NOT NULL, end_date TEXT NOT NULL, days INTEGER NOT NULL DEFAULT 1, reason TEXT, status TEXT NOT NULL DEFAULT 'pending', reviewed_by TEXT, created_at TEXT NOT NULL ); CREATE TABLE IF NOT EXISTS hrms_id_cards ( id TEXT PRIMARY KEY
- employee_id TEXT NOT NULL REFERENCES hrms_employees(id), card_number TEXT UNIQUE NOT NULL, issue_date TEXT NOT NULL, valid_until TEXT NOT NULL, blood_group TEXT DEFAULT '', emergency_contact TEXT DEFAULT '', status TEXT NOT NULL DEFAULT 'issued', dispatched_at TEXT, dispatch_tracking_number TEXT, dispatch_notes TEXT, qr_verification_code TEXT UNIQUE NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL ); CREATE INDEX IF NOT EXISTS ix_hrms_emp_dept ON hrms_employees(department, status); CREATE INDEX IF NOT EXISTS ix_hrms_payslips_emp ON hrms_payslips(employee_id, year, month); CREATE INDEX IF NOT EXISTS ix_hrms_attendance_date ON hrms_attendance(date); CREATE INDEX IF NOT EXISTS ix_hrms_leaves_emp ON hrms_leaves(employee_id, status); CREATE INDEX IF NOT EXISTS ix_hrms_id_cards_emp ON hrms_id_cards(employee_id); CREATE INDEX IF NOT EXISTS ix_hrms_id_cards_qr ON hrms_id_cards(qr_verification_code); """ ) for col
- col_def in [ ("blood_group", "TEXT DEFAULT ''")
- ("emergency_contact", "TEXT DEFAULT ''")
- ("photo_url", "TEXT DEFAULT ''")
- ]: try: conn.execute(f"ALTER TABLE hrms_employees ADD COLUMN {col} {col_def}") except sqlite3.OperationalError: pass # Seed initial dummy/starter employees if table is empty cnt = conn.execute("SELECT COUNT(*) FROM hrms_employees").fetchone()[0] if cnt == 0: now = _utcnow() seed_emps = [ ( "emp_1", "FH-001", "Arun Sharma", "arun.sharma@fundhorizon.com", "+91 98201 12345", "Principal Wealth Strategist", "Wealth Advisory", "2023-04-01", "active", "Debabrata Mukherjee", "ABCPS1234A", "100293847561", "HDFC Bank", "50100234918231", "HDFC0000123", 2400000, 100000, 50000, 50000, now, now )
- ( "emp_2", "FH-002", "Priya Nair", "priya.nair@fundhorizon.com", "+91 98192 67890", "Senior Research Analyst", "Research & Analytics", "2023-08-15", "active", "Arun Sharma", "BPRPN5678B", "100984736251", "ICICI Bank", "001101928374", "ICIC0000011", 1500000, 62500, 31250, 31250, now, now )
- ( "emp_3", "FH-003", "Rohan Verma", "rohan.verma@fundhorizon.com", "+91 98765 43210", "Operations Specialist", "Operations", "2024-01-10", "active", "Arun Sharma", "CPRPV9012C", "100473829104", "Axis Bank", "91401004827189", "UTIB0000914", 900000, 37500, 18750, 18750, now, now )
- ( "emp_4", "FH-004", "Ananya Deshmukh", "ananya.d@fundhorizon.com", "+91 99203 11223", "Client Relationship Manager", "Client Services", "2024-06-01", "probation", "Arun Sharma", "DPRAD3456D", "100674829105", "Kotak Mahindra Bank", "4019283746", "KKBK0000401", 1200000, 50000, 25000, 25000, now, now )
- ] conn.executemany( """ INSERT INTO hrms_employees ( id, emp_code, name, email, phone, designation, department, joining_date, status, manager_name, pan, uan, bank_name, bank_account, bank_ifsc, ctc, basic, hra, special_allowance, created_at, updated_at ) VALUES (?
- ?
- ?
- ?
- ?
- ?
- ?
- ?
- ?
- ?
- ?
- ?
- ?
- ?
- ?
- ?
- ?
- ?
- ?
- ?
- ?

### table `mcp_oauth_clients`  (defined in backend/app/mcp_oauth.py)
- client_id TEXT PRIMARY KEY
- name TEXT
- redirect_uris TEXT NOT NULL
- created_at TEXT NOT NULL

### table `mcp_oauth_codes`  (defined in backend/app/mcp_oauth.py)
- code_sha TEXT PRIMARY KEY
- client_id TEXT NOT NULL
- customer_id TEXT NOT NULL
- redirect_uri TEXT NOT NULL
- challenge TEXT NOT NULL
- expires_at TEXT NOT NULL

### table `mcp_oauth_fails`  (defined in backend/app/mcp_oauth.py)
- email TEXT NOT NULL
- at TEXT NOT NULL

### table `mcp_oauth_refresh`  (defined in backend/app/mcp_oauth.py)
- refresh_sha TEXT PRIMARY KEY
- client_id TEXT NOT NULL
- customer_id TEXT NOT NULL
- token_id TEXT NOT NULL
- label TEXT NOT NULL
- expires_at TEXT NOT NULL

### table `mcp_audit`  (defined in backend/app/mcp_server.py)
- id TEXT PRIMARY KEY
- at TEXT NOT NULL
- customer_id TEXT NOT NULL
- method TEXT NOT NULL
- path TEXT NOT NULL
- status INTEGER
- args_json TEXT
- before_json TEXT

### table `mcp_tokens`  (defined in backend/app/mcp_server.py)
- id TEXT PRIMARY KEY
- customer_id TEXT NOT NULL
- label TEXT NOT NULL
- token_sha256 TEXT NOT NULL UNIQUE
- created_at TEXT NOT NULL
- expires_at TEXT NOT NULL
- last_used_at TEXT

### table `learn_progress`  (SQLAlchemy model `LearnProgressModel` in backend/app/models/learn.py)
- staff_id: String(36), primary_key=True
- lesson_id: String(32), primary_key=True
- completed_at: String(50), nullable=False
- staff_id: String(36), primary_key=True
- chapter_id: String(80), primary_key=True
- completed_at: String(50), nullable=False
- id: String(36), primary_key=True
- staff_id: String(36), nullable=False, index=True
- quiz_id: String(48), nullable=False
- mode: String(16), nullable=False
- score: Integer, nullable=True
- total: Integer, nullable=True
- answers_json: Text, nullable=False, default="{}"
- started_at: String(50), nullable=False
- finished_at: String(50), nullable=True
- staff_id: String(36), primary_key=True
- card_id: String(32), primary_key=True
- fsrs_json: Text, nullable=True
- due_at: String(50), nullable=False, index=True
- id: Integer, primary_key=True, autoincrement=True
- staff_id: String(36), nullable=False, index=True
- kind: String(16), nullable=False
- ref_id: String(80), nullable=False
- xp: Integer, nullable=False
- ts: String(50), nullable=False
- staff_id: String(36), primary_key=True
- badge_id: String(32), primary_key=True
- earned_at: String(50), nullable=False
- staff_id: String(36), primary_key=True
- leaderboard_optout: Integer, nullable=False, default=0
- migrated_at: String(50), nullable=True

### table `client_report_files`  (defined in backend/app/report/client_report.py)
- id TEXT PRIMARY KEY
- name TEXT NOT NULL
- data BLOB NOT NULL
- created_at REAL NOT NULL

**Total tables found: 81**

### Alembic migrations

- backend/alembic/env.py
- backend/alembic/versions/0001_initial_schema.py - Initial schema for plans, cas_sessions, funds, metrics, and nav_monthly.
- backend/alembic/versions/0002_customer_accounts.py - Customer accounts: customers/sessions tables and plans.customer_id.
- backend/alembic/versions/0003_crm_core.py - CRM core tables: households, household_members, leads, opportunities, activities, cases.
- backend/alembic/versions/0004_crm_products.py - CRM products & compliance tables (W2): insurance policies, FDs, PMS, KYC, mandates, consents, suitability records, disclosure logs.
- backend/alembic/versions/0005_internal_backoffice.py - Internal Backoffice tables: staff fields, registries, observations, derivatives, flows, PMS strategies, valuations.
- backend/alembic/versions/0006_fund_screening.py - Fund Screening tables: managers, external quartiles, benchmark navs, metrics cache, presets, and runs.
- backend/alembic/versions/0007_crm_hardening.py - CRM hardening: audit_log, audit columns, lead conversion + opportunity close fields, indexes, unique keys.
- backend/alembic/versions/0008_crm_list_views.py - CRM saved list views (per-user filters + columns for the Salesforce-style list pages).
- backend/alembic/versions/0009_crm_phase3.py - CRM phase 3: contacts, holdings, SIP schedules, commissions, campaigns, RM teams, suitability scoring.
- backend/alembic/versions/0009_flows_dedup_unique_idx.py - Flows dedup cleanup and unique index on (report_date, category, segment).
- backend/alembic/versions/0010_merge_heads.py - Merge the CRM phase 3 and flows dedup branches (both descend from crm_list_views_0008).
- backend/alembic/versions/0011_academy.py - FH Academy: lesson progress, quiz attempts, FSRS card state, XP events, badges and preferences.
- backend/alembic/versions/0012_lead_sr_no.py - Leads: sequential customer-facing serial number (sr_no), backfilled in created order.
- backend/alembic/versions/0013_monthly_valuation.py - Monthly valuation module: additive ``val_*`` tables (batches, files, accounts, holdings, cash flows, reconciliation, snapshots, report versions, audit log) plus SQLite append-only triggers on snapshots, report versions and the audit log.

### PART D. CONFIG FILES (business rules you can change without code)

### backend/app/config/__init__.py  (121 lines)

Python constants: CONFIG_DIR

### backend/app/config/ai.yaml  (52 lines)

Keys (top two levels):

    providers:
    settings:
      timeout_seconds: 15
      max_retries: 2
      temperature: 0.1
      max_tokens: 800
    guardrails:
      enforce_number_consistency: true
      banned_words:
      append_disclosures: true
      strip_pii: true
    system_prompt: |

Header comments: LiteLLM Explanation Layer Configuration | Providers and models attempted in fallback order

### backend/app/config/allocation.yaml  (73 lines)

Keys (top two levels):

    bands:
    horizon_equity_cap:
    equity_split:
      Conservative:             {large_cap: 70, flexi_cap: 30, mid_cap: 0,  small_cap: 0}
      Moderate:                 {large_cap: 40, flexi_cap: 30, mid_cap: 20, small_cap: 10}
      Aggressive:               {large_cap: 25, flexi_cap: 30, mid_cap: 25, small_cap: 20}
    debt_split: {corporate_bond: 40, banking_psu: 30, short_duration: 30}
    short_goal_split: {liquid: 50, short_duration: 50}
    freed_equity_targets: [debt, liquid]
    gold_category: gold
    liquid_category: liquid
    asset_class:
      large_cap: equity
      flexi_cap: equity
      mid_cap: equity
      small_cap: equity
      corporate_bond: debt
      banking_psu: debt
      short_duration: debt
      gold: gold
      liquid: liquid
    selection:
      max_funds: 8
      min_weight_pct: 5
      max_per_amc: 2
      sleeve_of:
      merge_prefer:
      merge_fallback: {liquid: debt, gold: debt, equity: debt, debt: liquid}

Header comments: Strategic allocation (%) by risk band: equity / debt / gold / liquid | Max equity % by goal horizon (years). First row whose upper bound > years applies. | Equity sleeve split (large / flexi / mid / small), % of equity | Debt sleeve for goals >= 3y | Goals < 3y: no equity, no gold; the non-equity money is split as below | When a horizon cap trims equity, the freed % goes to these classes in the band's own | proportions. Spec text says debt/gold/liquid; gold is excluded by default because the | literal rule pushes e.g. a 4y goal in the Aggressive band to 28% gold. Add `gold` to restore. | Category -> asset class used for return/volatility assumptions

### backend/app/config/analytics.yaml  (9 lines)

Keys (top two levels):

    risk_free_rate: 0.065
    rolling_windows_years: [1, 3, 5]
    correlation_overlap_threshold: 0.80
    min_funds_for_category_capture: 3
    optimization:
      min_weight: 0.02
      max_weight: 0.40
      target_return_rf: 0.065

Header comments: Analytics assumptions and calculation tunables

### backend/app/config/assumptions.yaml  (67 lines)

Keys (top two levels):

    data_asof: "2026-10-09"
    stale_days: 10
    min_history_years: {equity: 5, other: 3}
    asset_returns: {equity: 0.11, debt: 0.065, gold: 0.075, liquid: 0.06}
    inflation:
      education: 0.09
      child_education: 0.09
      child_marriage: 0.07
      home: 0.06
      vehicle: 0.06
      travel: 0.06
      retirement: 0.06
      emergency: 0.06
      custom: 0.06
    retirement:
      post_retirement_return: 0.065
      life_expectancy: 85
      spend_ratio_if_unspecified: 0.70   # share of current household expenses assumed in retirement
    emergency:
      months: 6
      months_variable_income: 9
      surplus_share_for_gap: 0.5
    insurance:
      personal_share: 0.30
      min_real_rate: 0.02
      debt_return_for_discount: 0.065
      inflation: 0.06
      cap_income_multiple: 25
      reference_multiples: [15, 20]
      adequacy_threshold: 0.80
      health_base: 1000000
      health_extra: 500000
      health_extra_age: 40
      health_extra_dependents: 3
    planning:
      step_up_default: 0.0
      step_up_options: [0.0, 0.05, 0.10]
      extend_horizon_max_years: 10
    montecarlo:
      sims: 5000
      seed: 20261009
      target_success: 0.80
      asset_mean: {equity: 0.12, debt: 0.065, gold: 0.08, liquid: 0.06}
      asset_vol: {equity: 0.17, debt: 0.025, gold: 0.14, liquid: 0.005}
      correlations:
    rebalancing:
      drift_band_pp: 5
      review: annual
    stress:
      window_years: 15
      illustration_amount: 1000000
      crash_peak: "2020-01-31"      # month-end NAV before the Feb-Mar 2020 fall
      crash_end: "2020-03-31"
      min_funds_for_category_median: 3

Header comments: Forward-looking planning assumptions. Editable by the owner. Rates are annual decimals.

### backend/app/config/disclosures.py  (181 lines)

Python constants: ARN, FIRM, DISCLOSURE_LINES, SHORTLIST_HEADING, TAX_INFO, TAX_PER_GOAL_NOTE, TAX_RULES_NOTE, TAX_NUDGE_NOTE, POST_TAX_NOTE, TAX_SCOPE_NOTE, SUCCESS_PROB_NOTE, SCHEME_DOCS_NOTE, CONSENT_TEXT, ALLOCATION_HEADING, ANALYTICS_DISCLAIMER, COMPARE_DISCLAIMER, RANKING_DISCLAIMER, PORTFOLIO_DISCLAIMER, INSURANCE_SHORTLIST_NOTE, CAS_PRIVACY_NOTICE, CAS_CONSENT_TEXT, CAS_DISCLAIMER, RAG_DISCLAIMER, SIZED_STATUS_LABELS, BANNED_WORDS

### backend/app/config/finance_rates.json  (18 lines)

Top of file: `{ "updated": "2026-11-06", "note": "Reference rates for planning, copied from the sources shown. Small-savings rates are set each quarter and EPF each year: check the source before relying on them.", "items": [ {"group": "RBI policy rates", "name": "Policy repo rate", "rate": 5.50, "as_of": "2026-11-06", "source": "RBI", "url": "https://www.rbi.org.in/"}, {"group": "RBI policy rates", "name": "Standing deposit facility rate", "rate": 5.25, "as_of": "2026-11-06", "source": "RBI", "url": "https:// ...`

### backend/app/config/mf_tax_classes.yaml  (95 lines)

Keys (top two levels):

    as_of: "2026-10"
    classes:
      equity:
      specified_debt:
      other_24m:
      gold_fof:
      international:
    categories:
      large_cap: {class: equity}
      large_mid_cap: {class: equity}
      mid_cap: {class: equity}
      small_cap: {class: equity}
      flexi_cap: {class: equity}
      multi_cap: {class: equity}
      focused: {class: equity}
      value: {class: equity}
      contra: {class: equity}
      dividend_yield: {class: equity}
      sectoral_thematic: {class: equity}
      elss: {class: equity}
      index_equity: {class: equity}
      arbitrage: {class: equity}
      aggressive_hybrid: {class: equity, check_factsheet: true}
      balanced_advantage: {class: equity, check_factsheet: true}
      equity_savings: {class: equity, check_factsheet: true}
      balanced_hybrid: {class: other_24m, check_factsheet: true}
      conservative_hybrid: {class: specified_debt, check_factsheet: true}
      multi_asset: {class: other_24m, check_factsheet: true}
      index_hybrid: {class: other_24m, check_factsheet: true}
      solution_retirement: {class: other_24m, check_factsheet: true}
      solution_children: {class: other_24m, check_factsheet: true}
      overnight: {class: specified_debt}
      liquid: {class: specified_debt}
      money_market: {class: specified_debt}
      short_duration: {class: specified_debt}
      corporate_bond: {class: specified_debt}
      banking_psu: {class: specified_debt}
      gilt: {class: specified_debt}
      credit_risk: {class: specified_debt}
      dynamic_bond: {class: specified_debt}
      medium_long_duration: {class: specified_debt}
      floater: {class: specified_debt}
      fixed_term: {class: specified_debt}
      other_debt: {class: specified_debt}
      index_debt: {class: specified_debt}
      gold: {class: gold_fof}
      international: {class: international}
      fof_domestic: {class: other_24m, check_factsheet: true}
      etf_other: {class: equity, check_factsheet: true}
      other: {class: other_24m, check_factsheet: true}

Header comments: How each canonical mutual-fund category is taxed in FY 2026-27 (Finance Act 2026), for resident | individuals. Source: AMC tax reckoner snapshot listed in tax_rules.yaml. | TODO(owner-ca-review): classes for hybrid, multi-asset and solution-oriented funds depend on the | scheme's actual equity / debt split in its factsheet; those entries carry check_factsheet: true.

### backend/app/config/questionnaire.json  (263 lines)

Top of file: `{ "questions": [ { "id": "q1", "text": "Your investing experience", "options": [ { "text": "None", "score": 1 }, { "text": "Only FDs and savings", "score": 2 }, { "text": "Mutual funds for less than 3 years", "score": 3 }, { "text": "Mutual funds and stocks for more than 3 years", "score": 4 }, { "text": "Derivatives or advanced products", "score": 5 } ] }, { "id": "q2", "text": "Your main objective", "options": [ { "text": "Protect capital", "score": 1 }, { "text": "Regular income", "score": 2  ...`

### backend/app/config/scoring.yaml  (40 lines)

Keys (top two levels):

    growth:   # equity / hybrid / gold
      cagr_5y_or_3y: 0.25
      roll3y_median: 0.20
      roll3y_pct_positive: 0.15
      neg_roll3y_dispersion: 0.15
      sharpe_3y: 0.15
      neg_abs_max_drawdown_3y: 0.10
    income:   # liquid / overnight / money market / short duration
      cagr_3y: 0.30
      roll1y_median: 0.25
      roll1y_pct_positive: 0.25
      neg_vol_3y: 0.20
    income_categories: [liquid, overnight, money_market, short_duration]
    category_ranking:
      growth:
      income:
    cagr_cap:
      gold: 0.12
      fee_stacked_fof: 0.12
    avoid_fee_stacked_fof: true

Header comments: Composite score = weighted mean of within-category percentile ranks. | Plan shortlist and category ranking share these consistency-first weights | (rolling % positive and dispersion over a single-period CAGR beauty contest). | Same weights under the historical key so rank_category_funds and select_funds stay aligned. | Winsorise recent-return inputs (decimal CAGR / rolling median) so a metal or FoF | rally cannot dominate the composite. Not a forecast cap. | Drop FoF-over-ETF names when a same-category alternative exists (fee stack).

### backend/app/config/screening.yaml  (111 lines)

Keys (top two levels):

    min_tenure_years: 3
    equity_categories: [flexi_cap, large_cap, mid_cap, small_cap, large_mid_cap, multi_cap, focused, value, contra, dividend_yield, elss]
    risk_window_years: 3
    capture_window_years: 2
    quartile_window_years: 2
    default_columns:
    ratios:
    bounds_defaults:
      sharpe:
      sortino:
      up_capture:
      down_capture:
      tenure_ratio:
    quartiles:
      action: [2, 3]
      retain: 1
      min_peers: 8
    score_weights:
      sharpe: 1.0
      sortino: 1.0
      capture_spread: 1.0
      roll_consistency: 1.0
    presets:

Header comments: Fund Screening thresholds, windows, ratio catalog, and funnel defaults | Categories the job must cover >= 90% (see jobs.check_coverage); debt/liquid are scored but not gated | Calibrated to the 3Y window ending Oct 2026: flexi-cap Sharpe medians ~0.3 (max ~0.6), so >= 1 selects nothing. | Capture bounds are vs the category-median benchmark, so >100% up / <100% down is almost only Q1 funds. | Composite pick score weights (z-scored across funnel survivors)

### backend/app/config/sebi_benchmarks.yaml  (124 lines)

Keys (top two levels):

    large_cap:
      name: "NIFTY 50 TRI"
      instrument_id: "INDEX:IN:NIFTY50"
    mid_cap:
      name: "NIFTY Midcap 150 TRI"
      instrument_id: null
    small_cap:
      name: "NIFTY Smallcap 250 TRI"
      instrument_id: null
    large_mid_cap:
      name: "NIFTY LargeMidcap 250 TRI"
      instrument_id: null
    flexi_cap:
      name: "NIFTY 500 TRI"
      instrument_id: null
    multi_cap:
      name: "NIFTY 500 Multicap 50:25:25 TRI"
      instrument_id: null
    elss:
      name: "NIFTY 500 TRI"
      instrument_id: null
    focused:
      name: "NIFTY 500 TRI"
      instrument_id: null
    value:
      name: "NIFTY 500 TRI"
      instrument_id: null
    contra:
      name: "NIFTY 500 TRI"
      instrument_id: null
    dividend_yield:
      name: "NIFTY Dividend Opportunities 50 TRI"
      instrument_id: null
    sectoral_thematic:
      name: "NIFTY 500 TRI"
      instrument_id: null
    aggressive_hybrid:
      name: "CRISIL Hybrid 35+65 Aggressive Index"
      instrument_id: null
    conservative_hybrid:
      name: "CRISIL Hybrid 85+15 Conservative Index"
      instrument_id: null
    balanced_hybrid:
      name: "CRISIL Hybrid 50+50 Moderate Index"
      instrument_id: null
    balanced_advantage:
      name: "NIFTY 50 Hybrid Composite Debt 50:50 Index"
      instrument_id: null
    multi_asset:
      name: "CRISIL Multi Asset Allocation Index"
      instrument_id: null
    arbitrage:
      name: "NIFTY 50 Arbitrage Index"
      instrument_id: null
    equity_savings:
      name: "NIFTY Equity Savings Index"
      instrument_id: null
    liquid:
      name: "CRISIL Liquid Fund Index"
      instrument_id: null
    overnight:
      name: "CRISIL Overnight Fund Index"
      instrument_id: null
    money_market:
      name: "CRISIL Money Market Index"
      instrument_id: null
    short_duration:
      name: "CRISIL Short Duration Debt Index"
      instrument_id: null
    corporate_bond:
      name: "CRISIL Corporate Bond Index"
      instrument_id: null
    banking_psu:
      name: "CRISIL Banking and PSU Debt Index"
      instrument_id: null
    gilt:
      name: "CRISIL 10 Year Gilt Index"
      instrument_id: null
    credit_risk:
      name: "CRISIL Credit Risk Debt Index"
      instrument_id: null
    dynamic_bond:
      name: "CRISIL Dynamic Bond Index"
      instrument_id: null
    medium_long_duration:
      name: "CRISIL Medium to Long Duration Debt Index"
      instrument_id: null
    floater:
      name: "CRISIL Short Term Bond Index"
      instrument_id: null
    fixed_term:
      name: "CRISIL Composite Bond Fund Index"
      instrument_id: null
    other_debt:
      name: "CRISIL Composite Bond Fund Index"
      instrument_id: null
    index_equity:
      name: "NIFTY 50 TRI"
      instrument_id: null
    index_debt:
      name: "CRISIL Composite Bond Fund Index"
      instrument_id: null
    index_hybrid:
      name: "CRISIL Hybrid 50+50 Moderate Index"
      instrument_id: null
    solution_retirement:
      name: "NIFTY 500 TRI"
      instrument_id: null
    solution_children:
      name: "NIFTY 500 TRI"
      instrument_id: null
    international:
      name: "MSCI World Index"
      instrument_id: null
    fof_domestic:
      name: "NIFTY 500 TRI"
      instrument_id: null
    etf_other:
      name: "NIFTY 50 TRI"
      instrument_id: null
    gold:
      name: "Domestic Price of Physical Gold"
      instrument_id: null

Header comments: SEBI category benchmark definitions

### backend/app/config/tax_catalog.yaml  (513 lines)

Keys (top two levels):

    as_of: "2026-10"
    fy: "2026-27"
    kinds:
      govt_scheme: "Government small savings"
      retirement: "Retirement"
      insurance: "Insurance"
      mutual_fund: "Mutual funds"
      bank: "Bank and post office"
      bond: "Bonds"
      market: "Markets and property"
    instruments:

Header comments: Plain-English catalog of savings and investment instruments, with how each is taxed (FY 2026-27). | Educational only. TODO(owner-ca-review): confirm tax treatment and rates before wide release. | Wording rules: no "best", "guaranteed", "advice", "advisory", "recommend", "suggested" (scanned by tests).

### backend/app/config/tax_rules.yaml  (93 lines)

Keys (top two levels):

    fy: "2026-27"
    ay: "2027-28"
    as_of: "2026-10"
    verified: false
    cess: 0.04
    sources:
    new_regime:
      std_deduction: 75000
      slabs: [[400000, 0.0], [800000, 0.05], [1200000, 0.10], [1600000, 0.15], [2000000, 0.20], [2400000, 0.25], [null, 0.30]]
      rebate: {income_limit: 1200000, max: 60000}     # section 87A, with marginal relief just above the limit
      surcharge: [[5000000, 0.0], [10000000, 0.10], [20000000, 0.15], [null, 0.25]]
    old_regime:
      std_deduction: 50000
      slabs:
      rebate: {income_limit: 500000, max: 12500}
      surcharge: [[5000000, 0.0], [10000000, 0.10], [20000000, 0.15], [50000000, 0.25], [null, 0.37]]
    limits:
      sec_80c: 150000
      sec_80ccd_1b: 50000
      employer_nps_pct_new: 0.14          # of basic + DA, both employer types, new regime
      employer_nps_pct_old_govt: 0.14
      employer_nps_pct_old_other: 0.10
      sec_80d_self: 25000
      sec_80d_self_senior: 50000
      sec_80d_parents: 25000
      sec_80d_parents_senior: 50000
      sec_80d_max: 100000
      sec_24b_self_occupied: 200000
      sec_80tta: 10000
      sec_80ttb: 50000
      hra_metro_pct: 0.50
      hra_other_pct: 0.40
      hra_basic_share_rent: 0.10
      employer_contribution_cap: 750000   # PF + NPS + superannuation, taxable above this
      rebate_cliff_note_band: 100000      # warn when taxable income is within this much of the 87A limit
    capital_gains:
      equity_holding_months: 12
      equity_ltcg: 0.125
      equity_stcg: 0.20
      equity_ltcg_exemption: 125000
      nonequity_ltcg: 0.125
      nonequity_holding_months: 24        # gold / international fund-of-funds; ETFs use 12
      etf_holding_months: 12
    tds:
      fd_interest_threshold: 50000
      fd_interest_threshold_senior: 100000
    small_savings:                        # Oct-Dec 2026 quarter; PPF/SSY reset quarterly, SCSS locks at opening
      as_of: "2026-Q3-FY27"
      ppf: {rate: 0.071, lock_in_years: 15}
      ssy: {rate: 0.082, lock_in_years: 21}
      nsc: {rate: 0.077, lock_in_years: 5}
      scss: {rate: 0.082, lock_in_years: 5}
      kvp: {rate: 0.075, lock_in_years: 9.6}
      mis: {rate: 0.074, lock_in_years: 5}
      post_office_td_5y: {rate: 0.075, lock_in_years: 5}
    section_labels:

Header comments: Indian personal income-tax rules used by the planner. Resident individuals only. | TODO(owner-ca-review): every value below was compiled from secondary sources in October 2026 | (see `sources`). `verified` stays false until a chartered accountant signs off. Update once a | year after the Union Budget, then re-run `make test`. Amounts are rupees; rates are decimals. | IT Act 2025 section numbers appear only where several secondary sources agree. | Legacy labels (80C ...) stay primary because that is what customers and employers still say.

### PART E. WEBSITE PAGES (every route, what is on it, every dropdown)

Route = URL path. `[x]` is a variable (fund code, client id...). Dropdown values are read from the code; where a dropdown is generated from a list the list name is shown and the list itself follows as LIST.

### Area: /

**Route `/`** (layout.tsx)
#### frontend/app/layout.tsx  (57 lines)
- Titles: ${BRAND.name} | ${BRAND.tagline}
- Uses components: AuthContext, terminal/ThemeContext, terminal/GlobalHeader, terminal/GlobalFooter

**Route `/`** (page.tsx)
#### frontend/app/page.tsx  (5 lines)
- Uses components: auth/AuthPortal

### Area: /account

**Route `/account/crm`** (page.tsx)
#### frontend/app/account/crm/page.tsx  (74 lines)
- Headings on screen: My records
- Titles: Household and relationship manager | Holdings | SIPs
- Field/column/section labels: Scheme | Folio | Units | Cost | Type | Amount | Day | Status
- Uses components: AuthContext

**Route `/account/finance`** (page.tsx)
#### frontend/app/account/finance/page.tsx  (257 lines)
- Headings on screen: My money
- Field/column/section labels: Ask about your money | Upload a bank statement (CSV or PDF) | Type | Name | Amount | Rate | As of | Source
- Buttons and links: Ask | Check | Compare | Add | Remove
- Input hints: Where is my money going? Which loan should I clear first?
- DROPDOWN `Type`: {k.label}  [generated from: KINDS]
- DROPDOWN `Cover type`: Life or health? / Life / Health
- Calls API: /api/me/finance/report.pdf, /api/me/finance/bills.ics

**Route `/account`** (layout.tsx)
#### frontend/app/account/layout.tsx  (57 lines)
- LIST `TABS` = [ { href: "/account/plans", label: "My plans" }, { href: "/account/crm", label: "My CRM" }, { href: "/account/finance", label: "My money" }, { href: "/account/messages", label: "Messages" }, ]
- Uses components: Logo, AuthContext

**Route `/account/messages`** (page.tsx)
#### frontend/app/account/messages/page.tsx  (13 lines)
- Headings on screen: Messages
- Uses components: ChatThread

**Route `/account/plans`** (page.tsx)
#### frontend/app/account/plans/page.tsx  (124 lines)
- Headings on screen: My plans
- Buttons and links: Create your first plan
- Uses components: AuthContext

### Area: /admin

**Route `/admin`** (page.tsx)
#### frontend/app/admin/page.tsx  (165 lines)
- Headings on screen: Admin key required | Administrative Connection Error
- Field/column/section labels: Admin key
- Buttons and links: Unlock | Retry Connection
- LIST `CRM_TABS` = ["crm-home", "households", "leads", "pipelines", "activities", "import"]
- Uses components: admin/AdminHeader, admin/AdminDashboardTab, admin/AdminPlansTab, admin/AdminCasTab, admin/AdminFundsTab, admin/AdminConfigTab, admin/AdminOperationsTab, admin/PlanDrawer, admin/AdminCustomersTab, crm/CrmHome, crm/HouseholdsTab, crm/LeadsTab, crm/PipelinesTab, crm/ActivitiesTab, crm/ImportTab, admin/account-api

### Area: /backoffice

**Route `/backoffice/briefings`** (page.tsx)
#### frontend/app/backoffice/briefings/page.tsx  (5 lines)

**Route `/backoffice/chats`** (page.tsx)
#### frontend/app/backoffice/chats/page.tsx  (19 lines)
- Buttons and links: Open chats in CRM

**Route `/backoffice/crm/contacts/[id]`** (page.tsx)
#### frontend/app/backoffice/crm/contacts/[id]/page.tsx  (9 lines)
- Uses components: crm/RecordPage

**Route `/backoffice/crm/households/[id]`** (page.tsx)
#### frontend/app/backoffice/crm/households/[id]/page.tsx  (9 lines)
- Uses components: crm/RecordPage

**Route `/backoffice/crm/leads/[id]`** (page.tsx)
#### frontend/app/backoffice/crm/leads/[id]/page.tsx  (9 lines)
- Uses components: crm/RecordPage

**Route `/backoffice/crm/opportunities/[id]`** (page.tsx)
#### frontend/app/backoffice/crm/opportunities/[id]/page.tsx  (9 lines)
- Uses components: crm/RecordPage

**Route `/backoffice/crm`** (page.tsx)
#### frontend/app/backoffice/crm/page.tsx  (121 lines)
- Uses components: crm/CrmHome, crm/HouseholdsTab, crm/LeadsTab, crm/PipelinesTab, crm/ActivitiesTab, crm/ImportTab, crm/DeadlinesTab, crm/ChatsTab, crm/EntityLists, crm/NewContactForm, crm/NewOpportunityForm, crm/useCanWrite, crm/CrmTabBar, crm/tabs

**Route `/backoffice/data-health`** (page.tsx)
#### frontend/app/backoffice/data-health/page.tsx  (350 lines)
- Headings on screen: Data Health &amp; Upstream Source Registry
- Field/column/section labels: Adapter Status Category | Count | System Condition | Source / Adapter | Frequency | Rate Budget | Attribution Notes | Actions | Import Dataset
- Buttons and links: Download CSV Template
- DROPDOWN `(unnamed)`: PMS Strategy Performance / Macro Sovereign Yield Series / Derivatives EOD Bhavcopy
- Uses components: InfoTip

**Route `/backoffice/derivatives`** (page.tsx)
#### frontend/app/backoffice/derivatives/page.tsx  (332 lines)
- Headings on screen: Index Derivatives, Open Interest & PCR Analytics
- Titles: PCR > 1.20 leans bullish · 0.80–1.20 neutral · < 0.80 leans bearish | Strike where option writers | Open interest in contracts
- Field/column/section labels: Derivative Metric | Value | Analytical Breakdown | Status / Expiry | CALLS (CE) | STRIKE | PUTS (PE) | Call OI (contracts) | Volume (contracts) | IV (%) | Strike (₹) | Put OI (contracts)
- Buttons and links: NSE Official F&amp;O Reports
- Uses components: InfoTip

**Route `/backoffice/equities`** (page.tsx)
#### frontend/app/backoffice/equities/page.tsx  (456 lines)
- Titles: Open on Screener.in
- Field/column/section labels: Stock | CMP (₹) | Shares | Buy price (₹) | Invested | Value | P&amp;L | Weight
- Buttons and links: − | + | Create | + New basket | Save changes | Cancel | Edit holdings | Refresh prices | Rename basket | Delete basket… | retry
- Input hints: Basket name | Search by name or ticker

**Route `/backoffice/finance-desk`** (page.tsx)
#### frontend/app/backoffice/finance-desk/page.tsx  (11 lines)
- Titles: Finance Desk
- Buttons and links: Open Finance Desk in a new tab

**Route `/backoffice/flows`** (page.tsx)
#### frontend/app/backoffice/flows/page.tsx  (535 lines)
- Headings on screen: Institutional FII / FPI & DII Capital Flows
- Titles: Force refresh NSE flows feed
- Field/column/section labels: From | Investor Class | Net Flow (₹ Cr) | Market Segment | Reporting Status
- Buttons and links: Apply | Reset to Last 365 Days | Retry Connection | Retry Poll | Retry
- Uses components: terminal/SignedValue, InfoTip

**Route `/backoffice/hrms`** (page.tsx)
#### frontend/app/backoffice/hrms/page.tsx  (2355 lines)
- Headings on screen: Human Resources & Payroll | Department Distribution | Monthly Payroll Runs | Official Letter Generator | Daily Punch Register | Leave Requests | Employee ID Cards & Verification QR | No ID Cards Found | {editingEmp.id ? "Edit Employee Profile" : "Add New Employee"} | Submit Leave Request | Issue Official ID Card | Dispatch Employee ID Card
- Titles: Open public verification page | Standard 54x85.6mm PVC Badge PDF | A4 Printable Sheet with Front & Back
- Field/column/section labels: Period | Staff Count | Gross Pay | Deductions | Net Payout | Status | Emp Code | Employee Details | Department & Role | Joining Date | Annual CTC | Actions | Document Type | Date | Recipient | Document Title | Type | Generated By | PDF | Employee | Worked | Basic (50%) | HRA | Special All. | PF (12%) | PT / TDS | Net Pay | Card # | Blood / Emergency | Validity | Status & Dispatch | Verification QR | Emp Code * | Full Name * | Email * | Mobile Phone | Designation * | Department | Employment Status | Reporting Manager
- Buttons and links: PDF | Mark All Present Today | Bulk Issue for Active Staff | CR80 PDF | Print Sheet | Save Employee Record | Submit Request | CR80 Badge (PDF) | A4 Print Sheet (PDF)
- Input hints: Search by name, code, designation or email... | Search by card #, employee name, code, dept or QR code... | ABCDE1234F | 100XXXXXXXXX | 50100XXXXXXX | HDFC0000123 | +91 98765 43210 | State reason for absence... | e.g. DTDC-884920492 / In-Hand Handover | e.g. Dispatched via BlueDart Air to Bangalore office or handed over at Mumbai HQ
- DROPDOWN `(unnamed)`: All Departments / {d}  [generated from: uniqueDepartments]
- DROPDOWN `(unnamed)`: Internship Offer Letter (Sample Paper - Mr. Manohar) / Full-Time Offer of Employment (CTC Annexure A) / Promotion & Compensation Revision / Termination Notice & Settlement Terms / Relieving & Experience Certificate
- DROPDOWN `(unnamed)`: -- Choose Employee or Fill Below -- / {e.emp_code} - {e.name} ({e.designation})  [generated from: employees]
- DROPDOWN `(unnamed)`: {m}
- DROPDOWN `(unnamed)`: {y}
- DROPDOWN `(unnamed)`: {new Date(r.year, r.month - 1).toLocaleString("en-US", { month: "long", year: "numeric" })} · {r.employee_count} Staff ({formatInr(r.total_net)})  [generated from: payrollRuns]
- DROPDOWN `(unnamed)`: All Statuses / Pending Dispatch (Issued) / Dispatched / Revoked
- DROPDOWN `(unnamed)`: Wealth Advisory / Research & Analytics / Operations / Client Services / Compliance / Information Technology
- DROPDOWN `(unnamed)`: Active / Probation / Notice Period / Resigned / Terminated
- DROPDOWN `(unnamed)`: {bg}
- DROPDOWN `(unnamed)`: -- Choose Employee -- / {e.emp_code} - {e.name}  [generated from: employees]
- DROPDOWN `(unnamed)`: Casual Leave (CL) / Sick Leave (SL) / Earned / Privilege Leave (EL) / Unpaid Leave
- DROPDOWN `(unnamed)`: -- Choose Employee -- / {e.emp_code} - {e.name} ({e.designation})  [generated from: employees]
- DROPDOWN `(unnamed)`: {bg}
- DROPDOWN `(unnamed)`: 1 Year / 2 Years / 3 Years (Recommended) / 5 Years

**Route `/backoffice`** (layout.tsx)
#### frontend/app/backoffice/layout.tsx  (226 lines)
- Headings on screen: App Launcher
- Titles: App Launcher | Email a client | Fund Horizon home
- Uses components: Logo, backoffice/NavTabs, backoffice/navItems, crm/CommandPalette, crm/EmailDialog, AuthContext, terminal/ThemeContext, DropdownClose

**Route `/backoffice/learn`** (page.tsx)
#### frontend/app/backoffice/learn/page.tsx  (124 lines)
- Headings on screen: FH Academy
- Buttons and links: 📖 Glossary
- Uses components: academy/AcademyContext, academy/api, academy/Flashcards, academy/Home, academy/Leaderboard, academy/Lesson, academy/migrate, academy/ModulePath, academy/Quiz, academy/ui, academy/Varsity, academy/Taxation, academy/Tracks

**Route `/backoffice/macro`** (page.tsx)
#### frontend/app/backoffice/macro/page.tsx  (242 lines)
- Headings on screen: Global Sovereign Yields & Macro Curve Matrix
- Field/column/section labels: Spread Metric | Spread (bps) | Formula / Series | Source | Tenor | Yield (%) | Observed Date
- Buttons and links: Trading Economics (indicative) | US Treasury
- Uses components: terminal/SignedValue, InfoTip

**Route `/backoffice/markets/[[...path]]`** (page.tsx)
#### frontend/app/backoffice/markets/[[...path]]/page.tsx  (11 lines)
- Uses components: backoffice/MarketDesk

**Route `/backoffice/mutual-funds/[code]`** (page.tsx)
#### frontend/app/backoffice/mutual-funds/[code]/page.tsx  (40 lines)
- Uses components: backoffice/FundDetailPage

**Route `/backoffice/mutual-funds/category-returns`** (page.tsx)
#### frontend/app/backoffice/mutual-funds/category-returns/page.tsx  (14 lines)
- Uses components: Breadcrumb, backoffice/CategoryReturns

**Route `/backoffice/mutual-funds`** (page.tsx)
#### frontend/app/backoffice/mutual-funds/page.tsx  (1118 lines)
- Headings on screen: Mutual fund screener{!home ? ` · ${section.replace("Vs", "vs")}` : ""}
- Titles: Choose a view | Settings & manage FH Recommended mutual funds | Fund return minus its category-plan average, in percentage points
- Buttons and links: Apply | All Settings →
- Input hints: Search fund, AMC or scheme code | Scheme Code (e.g. 108466)
- DROPDOWN `(unnamed)`: {n}  [generated from: PAGE_SIZES]
- LIST `SECTIONS` = ["Summary", "Checklist", "Returns", "Risk Vs Reward", "Capture Ratio", "One-Pager", "Quartile Rankings"]
- LIST `PAGE_SIZES` = [5, 8, 10, 20, 25, 50, 100]
- LIST `DEFAULT_CATEGORIES` = ["flexi_cap", "multi_cap"]
- LIST `COLUMNS` = { "One-Pager": [], "Quartile Rankings": [], Summary: [ { key: "cat_label", label: "Category", kind: "text" }, pct("out_1y", "1Y", undefined, "Fund 1Yr return minus its category-plan average, in percentage points"), pct("out_3y", "3Y"), pct("out_5y", "5Y"), { key: "fh_score", label: "FH score / 100", kind: "score" }, { key: "fh_rating", label: "FH rating / 5★", kind: "stars" }, { key: "fh_signal", label: "FH signal", kind: "signal", tip: "Internal Buy/Hold/Sell screening signal derived from score and star rating." }, { key: "nw_score", label: "FH Next Wave / 100", kind: "nw", tip: "Forward looking screen: recent, widening and steady leadership ...
- Uses components: BrandLogo, backoffice/mfDisplayName, backoffice/MfMetricExplain, backoffice/MfQuartileRankings, compare/CompareTray, compare/CompareView, InfoTip, backoffice/MfPortfolioScreen, DropdownClose, backoffice/SectionLauncher

**Route `/backoffice/mutual-funds/performance`** (page.tsx)
#### frontend/app/backoffice/mutual-funds/performance/page.tsx  (14 lines)
- Uses components: Breadcrumb, backoffice/FundPerformance

**Route `/backoffice/mutual-funds/proposal`** (page.tsx)
#### frontend/app/backoffice/mutual-funds/proposal/page.tsx  (14 lines)
- Uses components: Breadcrumb, backoffice/InvestmentProposal

**Route `/backoffice/mutual-funds/research`** (page.tsx)
#### frontend/app/backoffice/mutual-funds/research/page.tsx  (1420 lines)
- Headings on screen: MF Research | Fund universe
- Titles: Click to view full FH Checklist scoring methodology and pillar breakdown | Click to view full FH Checklist scoring methodology and pillar breakdown
- Field/column/section labels: Actions | Manager | Schemes | Portfolios | Longest tenure (yrs) | Avg tenure (yrs) | AUM estimate (distinct portfolios, Rs cr) | Fund | Category | Plan | Score | Sharpe 3Y | Capture spread 3Y (%) | Quartile 2Y (computed) | Manager + tenure | Reason | Date added
- Buttons and links: Add to shortlist | Create | Reset filters | Done | Export CSV | Save preset | Retry | One-pager | Previous | Refresh
- Input hints: e.g. Consistent top-quartile returns, low TER | New watchlist… | Search funds or AMCs | Manager name | Preset name | Search manager name…
- DROPDOWN `(unnamed)`: {p.toUpperCase()}  [generated from: QUARTILE_PERIODS]
- DROPDOWN `(unnamed)`: {p.toUpperCase()}  [generated from: CAPTURE_PERIODS]
- DROPDOWN `(unnamed)`: All sectors / {s}  [generated from: coverage.sectors]
- DROPDOWN `Sector filter (unavailable)`: Sector data unavailable
- DROPDOWN `Load preset`: Load a preset… / {p.name}{p.builtin ? " (built-in)" : ""}  [generated from: presets]
- DROPDOWN `Delete preset`: Delete a preset… / {p.name}
- DROPDOWN `(unnamed)`: {n}  [generated from: PAGE_SIZES]
- DROPDOWN `(unnamed)`: Schemes / Tenure / AUM estimate / Name
- DROPDOWN `(unnamed)`: {n}  [generated from: PAGE_SIZES]
- LIST `PAGE_SIZES` = [5, 10, 20, 25, 50, 100]
- LIST `QUARTILE_PERIODS` = ["1y", "2y", "3y", "5y"]
- LIST `CAPTURE_PERIODS` = ["1y", "3y", "5y", "10y"]
- LIST `DEFAULT_COLUMNS` = [ "fund", "category", "plan", "score", "stars", "quartile_period", "ret_1y", "cagr_3y", "cagr_5y", "sharpe_3y", "sortino_3y", "cap_spread_3y", "ter_gap_pp", "aum_cr", "ter", "manager", ]
- LIST `ALL_COLUMNS` = [ { key: "fund", label: "Fund" }, { key: "category", label: "Category" }, { key: "plan", label: "Plan" }, { key: "score", label: "FH Checklist Score / 100", sortable: "score", digits: 0 }, { key: "stars", label: "FH Star Rating", sortable: "stars", digits: 0 }, { key: "quartile_period", label: "Quartile (computed)", sortable: "quartile_period" }, { key: "ret_1y", label: "1Y return %", sortable: "ret_1y", pct: true }, { key: "ret_2y", label: "2Y CAGR %", sortable: "ret_2y", pct: true }, { key: "cagr_3y", label: "3Y CAGR %", sortable: "cagr_3y", pct: true }, { key: "cagr_5y", label: "5Y CAGR %", sortable: "cagr_5y", pct: true }, { key: "sharpe_ ...
- Uses components: Breadcrumb, backoffice/MfManagerDrawer, backoffice/AddToWatchlist, backoffice/MfOnePager, compare/CompareTray, compare/CompareView, backoffice/mfDisplayName, backoffice/MfMetricExplain

**Route `/backoffice/mutual-funds/tools`** (page.tsx)
#### frontend/app/backoffice/mutual-funds/tools/page.tsx  (14 lines)
- Uses components: Breadcrumb, backoffice/FundTools

**Route `/backoffice/operations/calculators/[id]`** (page.tsx)
#### frontend/app/backoffice/operations/calculators/[id]/page.tsx  (224 lines)
- Headings on screen: Calculator not found
- Buttons and links: Calculate | Reset | Download PDF | Download image | Share
- Uses components: operations/CalcCharts, operations/CalcClient

**Route `/backoffice/operations/calculators`** (page.tsx)
#### frontend/app/backoffice/operations/calculators/page.tsx  (40 lines)
- Headings on screen: Calculators

**Route `/backoffice/operations/emails`** (page.tsx)
#### frontend/app/backoffice/operations/emails/page.tsx  (118 lines)
- Headings on screen: Sent emails
- Uses components: crm/EmailDialog

**Route `/backoffice/operations`** (page.tsx)
#### frontend/app/backoffice/operations/page.tsx  (716 lines)
- Headings on screen: Operations | ★ Most used by your team | Recently used | What are you doing today? | Source | AMC / Fund house | Category | Reference — separate from MF operations | Download Content
- Field/column/section labels: Client / Household
- Buttons and links: Fill &amp; Sign | Change | Clear all filters | Clear all | Re-download | Email client | ← Operations
- Input hints: Folio no. (optional) | Search AMCs… | Paste a link
- DROPDOWN `clientSel`: No client selected — browse forms only / {h.name}  [generated from: households]
- DROPDOWN `(unnamed)`: Video / Audio only / Video without sound
- DROPDOWN `(unnamed)`: {q === "max" ? "Best quality" : `${q}p`}
- Uses components: crm/EmailDialog, operations/UpdatesFeed, operations/ClientReport, operations/PortfolioReview, operations/PdfFormFiller, BrandLogo
- Calls API: /api/backoffice/operations/filings/${r.id}/pdf

**Route `/backoffice/operations/paperwork`** (page.tsx)
#### frontend/app/backoffice/operations/paperwork/page.tsx  (19 lines)
- Headings on screen: Paperwork Processing
- Uses components: operations/PaperworkReport

**Route `/backoffice/operations/report-preview`** (page.tsx)
#### frontend/app/backoffice/operations/report-preview/page.tsx  (153 lines)
- Headings on screen: PDF preview — {report.client?.name || "Client"}
- Titles: Consolidated PDF preview
- Buttons and links: Clear | All years | None | Open the full PDF
- LIST `SECTIONS` = [ ["kpi", "Headline KPI banner"], ["summary", "Portfolio summary (asset-class totals, XIRR, data gaps)"], ["pms", "PMS accounts (provider, contribution, withdrawal, value as on)"], ["holdings", "1. Folio & holding-wise valuation table"], ["fy", "Financial-year summary (value, new investments, XIRR, allocation)"], ["charts", "1B. Visual analytics & graphs"], ["alloc", "2. Asset-class & category allocation"], ["heatmap", "2B. Category-wise flows & valuation heatmap"], ["cashflow", "2C/2D. Period cash-flow & monthly inflow trend"], ["benchmark", "3. Nifty index benchmark comparison"], ["risk", "4. Quality, risk, capture & drawdown matrix"], ["st ...
- Uses components: operations/ClientReport

**Route `/backoffice/operations/valuation/[id]`** (page.tsx)
#### frontend/app/backoffice/operations/valuation/[id]/page.tsx  (304 lines)
- Headings on screen: Needs attention | Resolved or overridden | Add dated cash flows (for XIRR) | Cash-flow history | Asset allocation | Provider-wise contribution | Performance | Holdings
- Buttons and links: Download PDF | Download pack (PDF + statements) | Remove | Run validation | Re-run validation
- Input hints: Reason (min 10 characters) | Source of these flows, e.g. client ledger (min 10 characters)
- DROPDOWN `(unnamed)`: Select provider / {v}
- DROPDOWN `(unnamed)`: {PROVIDER_LABEL[a.provider] ?? a.provider} {a.account_no ?? ""}  [generated from: accounts]
- Uses components: AuthContext, valuation/ui

**Route `/backoffice/operations/valuation/new`** (page.tsx)
#### frontend/app/backoffice/operations/valuation/new/page.tsx  (158 lines)
- Headings on screen: New valuation | Detected statements
- Buttons and links: Create | Retry
- Input hints: New household name | New client name
- DROPDOWN `(unnamed)`: Select household / {h.name} / + Create new household…  [generated from: households]
- DROPDOWN `(unnamed)`: Select client / {m.name} / + Create new client…  [generated from: members]
- DROPDOWN `(unnamed)`: Select provider / {v}
- Uses components: valuation/ui

**Route `/backoffice/operations/valuation`** (page.tsx)
#### frontend/app/backoffice/operations/valuation/page.tsx  (103 lines)
- Headings on screen: Monthly valuation
- Buttons and links: New valuation | Open
- DROPDOWN `(unnamed)`: Select a client / {name}  [generated from: clients]
- Uses components: valuation/ui

**Route `/backoffice`** (page.tsx)
#### frontend/app/backoffice/page.tsx  (23 lines)
- Buttons and links: Open in new tab →
- Uses components: backoffice/UniversalSearch, backoffice/MarketDesk, backoffice/navItems

**Route `/backoffice/pms`** (page.tsx)
#### frontend/app/backoffice/pms/page.tsx  (1279 lines)
- Headings on screen: PMS Performance & Account Tracker
- Titles: All strategies | FH Recommended: returns | FH Recommended: details
- Field/column/section labels: FH Signal | Benchmark | Type | Min Investment | Inception | Principal Officer | Approach | Account Metric | Valuation / Return | Benchmark / HWM | Methodology | Status | Asset Name | Symbol / Class | Quantity | Market Value | Valuation Date
- Buttons and links: All Settings → | Clear filters | APMI Disclosures
- Input hints: Search PMS provider, strategy or manager… | APMI ID (e.g. 174) | Strategy name (optional) | e.g. acc_pms_01
- DROPDOWN `(unnamed)`: All Approaches / ★ FH Recommended ({fhRecCount}) / {opt}  [generated from: approachOptions]
- DROPDOWN `(unnamed)`: {b}
- Uses components: backoffice/SectionLauncher, BrandLogo, compare/CompareTray, compare/CompareView, terminal/SignedValue, backoffice/PmsStrategyDrawer, backoffice/PmsManagerDrawer, backoffice/PmsDocumentModal, backoffice/PmsMatrixModal, backoffice/PmsMethodologyModal, InfoTip, DropdownClose

**Route `/backoffice/research`** (page.tsx)
#### frontend/app/backoffice/research/page.tsx  (883 lines)
- Headings on screen: Market Briefings, Research &amp; Fund Screening
- Titles: Observation is older than the freshness limit for this source
- Field/column/section labels: Target Instrument | Identifier (Code or Symbol) | Note Title | Research Content &amp; Rationale
- Buttons and links: Details
- Input hints: e.g. 119551 or INFY | e.g. Q2 Portfolio Rebalancing Commentary | Detail observations, macro context, fee structure, or risk flags…
- DROPDOWN `(unnamed)`: No archive / {formatBriefDate(d)}  [generated from: briefingDates]
- DROPDOWN `(unnamed)`: Mutual Fund Scheme / PMS Strategy / Micro Issuer / Stock / Macro Indicator
- Uses components: AuthContext, backoffice/FundScreening, InfoTip

**Route `/backoffice/risk-profiling`** (page.tsx)
#### frontend/app/backoffice/risk-profiling/page.tsx  (27 lines)
- Headings on screen: How do you want your money to grow? | What's the money for? | Your numbers | How your money is split | Funds from the FH Recommended List | Add PMS? For larger portfolios | Mutual Funds only | Mutual Funds + PMS mix | PMS only \u2014 talk to us | PMS strategies for this portion \u2014 from the FH list | Before you invest \u2014 3 quick checks | Your details
- Field/column/section labels: Target amount | Time you have | How much can you invest as a lump sum today? | Full name | Email ID | Phone number (mobile) | Email this report to the customer
- Buttons and links: Not sure? Answer 3 quick questions \u2192 | Take it out. Safety first | Wait and watch | Invest more \u2014 it's cheaper now | Within 3 years | In 3 to 7 years | After 7 years | Protect what I have | Growth with some safety | Maximum growth | Switch to Moderate | Reset to the style mix | Under \u20b950 Lakh | See all PMS on FH list | Talk to Fund Horizon | Yes | Not yet | Download PDF report | Email PDF | Start over | Close this page | Start a new plan
- Uses components: BackBar

**Route `/backoffice/service-desk`** (page.tsx)
#### frontend/app/backoffice/service-desk/page.tsx  (162 lines)
- Headings on screen: Service desk | New service query | Monthly portfolio review reports | Tools
- Buttons and links: Start | Mark completed | Reopen | Open monthly report
- DROPDOWN `(unnamed)`: Select… / {c.label}  [generated from: CATEGORIES]

**Route `/backoffice/settings/mcp`** (page.tsx)
#### frontend/app/backoffice/settings/mcp/page.tsx  (104 lines)
- Headings on screen: Use Fund Horizon inside Claude | Claude Desktop (the Claude app on your computer) | Claude on your phone and the web (iPhone, Android, claude.ai) | Claude Code (for developers) | What Claude can and cannot do
- Field/column/section labels: Name | Account | Created | Expires | Last used
- Buttons and links: Download the Claude app | Copy the Fund Horizon address | Help
- Uses components: McpCapabilities

**Route `/backoffice/settings`** (page.tsx)
#### frontend/app/backoffice/settings/page.tsx  (818 lines)
- Headings on screen: Settings | Lead generation
- Titles: Copy link | Copy link
- Field/column/section labels: Action | Watchlist Group | Item Type | Identifier | Group Name
- Buttons and links: View CRM ↗ | Test form ↗ | Test game ↗
- Input hints: e.g. Core Equity | Scheme Code or Symbol
- DROPDOWN `(unnamed)`: Mutual Fund Scheme / Micro Issuer / Stock / PMS Strategy
- Uses components: AuthContext, backoffice/navItems, backoffice/AiControlCentre

**Route `/backoffice/settings/staff`** (page.tsx)
#### frontend/app/backoffice/settings/staff/page.tsx  (454 lines)
- Headings on screen: {member.name} | Staff &amp; permissions
- Field/column/section labels: Staff member | Role | Page access | Status | Actions
- Buttons and links: Reset password | Close | Settings
- Input hints: Search staff
- DROPDOWN `(unnamed)`: All roles / {label}  [generated from: rolesPresent]
- DROPDOWN `(unnamed)`: All statuses / Active / Inactive
- Uses components: AuthContext, backoffice/StaffDrawer, backoffice/staffGroups, DropdownClose

**Route `/backoffice/trade`** (page.tsx)
#### frontend/app/backoffice/trade/page.tsx  (7 lines)
- Uses components: backoffice/trade/TradeDesk

### Area: /cas

**Route `/cas`** (page.tsx)
#### frontend/app/cas/page.tsx  (24 lines)
- Headings on screen: Consolidated Account Statement (CAS) Analysis
- Titles: CAS Portfolio Analysis
- Uses components: Breadcrumb, CasUpload

### Area: /crossword

**Route `/crossword`** (page.tsx)
#### frontend/app/crossword/page.tsx  (257 lines)
- Headings on screen: Fund Horizon Word Hunt
- Buttons and links: Start game (2:00)
- Input hints: Full name | 10-digit mobile number
- Uses components: Logo

### Area: /finance-desk-app

**Route `/finance-desk-app/[[...path]]`** (route.ts)
#### frontend/app/finance-desk-app/[[...path]]/route.ts  (101 lines)

### Area: /funds

**Route `/funds/[code]`** (page.tsx)
#### frontend/app/funds/[code]/page.tsx  (585 lines)
- Headings on screen: Scheme & Fund Manager Details | {detail.scheme_name} | NAV History | Rolling Returns Consistency | Risk & Volatility Profile | Market Capture vs Category | Historical Drawdown & Underwater Episodes | Quartile Rankings | Peer Comparison | Returns Calculator | Asset Allocation | Sector Allocation
- Titles: Scheme | Asset management company | Benchmark
- Field/column/section labels: Source &amp; notes
- Buttons and links: Compare Scheme → | Compare →
- LIST `TABS` = [ { id: "fund-price", label: "Fund Price" }, { id: "performance", label: "Performance" }, { id: "peers", label: "Peer Comparison" }, { id: "calculator", label: "Calculator" }, { id: "asset-allocation", label: "Asset Allocation" }, { id: "sector-allocation", label: "Sector Allocation" }, { id: "holdings", label: "Holdings" }, { id: "fund-overview", label: "Overview" }, { id: "about", label: "About" }, { id: "compare", label: "Compare Funds" }, { id: "faqs", label: "FAQs" }, ]
- Uses components: BrandLogo, Breadcrumb, ExplainModal, FundCharts, InfoTip, fund/FundTabs, fund/FundExtras

**Route `/funds/ask`** (page.tsx)
#### frontend/app/funds/ask/page.tsx  (24 lines)
- Headings on screen: Mutual Fund Scheme Knowledge Base
- Titles: Ask About Any Fund · Knowledge Base
- Uses components: Breadcrumb, FundRagSearch

**Route `/funds/compare`** (page.tsx)
#### frontend/app/funds/compare/page.tsx  (77 lines)
- Headings on screen: Side-by-Side Scheme Comparison
- Titles: Compare Mutual Funds
- Uses components: Breadcrumb

### Area: /knowledge

**Route `/knowledge/data-guide`** (page.tsx)
#### frontend/app/knowledge/data-guide/page.tsx  (39 lines)
- Headings on screen: Reading the data: why a value is empty | Empty labels | Where numbers come from | Freshness
- Titles: Reading the data
- Buttons and links: Knowledge base

**Route `/knowledge/mcp-setup`** (page.tsx)
#### frontend/app/knowledge/mcp-setup/page.tsx  (94 lines)
- Headings on screen: Use Fund Horizon inside Claude | On your phone (iPhone and Android) | What Claude can and cannot do | Things to ask | Stay safe and accurate | For customers | If something does not work
- Titles: Connect Fund Horizon to Claude | Download your connector | Open the file
- Buttons and links: Knowledge base | Settings, Claude connection | get Claude here | My money | Reading the data
- Uses components: McpCapabilities

**Route `/knowledge/my-money`** (page.tsx)
#### frontend/app/knowledge/my-money/page.tsx  (62 lines)
- Headings on screen: My money | Get your numbers in | What you see | Tools | Privacy and limits
- Titles: My money: personal finance in Fund Horizon
- Buttons and links: Knowledge base | My money | tax planner | Fund Horizon inside Claude

**Route `/knowledge`** (page.tsx)
#### frontend/app/knowledge/page.tsx  (29 lines)
- Headings on screen: Knowledge base
- Titles: Knowledge base | Connect Fund Horizon to Claude (MCP) | My money: your personal finance in Fund Horizon

### Area: /lead

**Route `/lead`** (page.tsx)
#### frontend/app/lead/page.tsx  (298 lines)
- Headings on screen: Connect with Fund Horizon | Thank You, {name}!
- Field/column/section labels: Primary Investment Focus
- Buttons and links: Submit Another Response | Explore Fund Horizon
- Input hints: e.g. Rahul Sharma | e.g. 98201 12345 | e.g. rahul@example.com | e.g. Planning a lumpsum allocation or SIP portfolio across multicap funds...
- DROPDOWN `lead-interest`: {opt}  [generated from: INTEREST_OPTIONS]
- LIST `INTEREST_OPTIONS` = [ "Mutual Funds (SIP & Lumpsum)", "Portfolio Management Services (PMS)", "Comprehensive Wealth Advisory", "Fixed Income & Corporate FDs", "Retirement & Tax Planning", "General Portfolio Review", ]
- Uses components: Logo

### Area: /learn

**Route `/learn/[id]`** (page.tsx)
#### frontend/app/learn/[id]/page.tsx  (98 lines)
- Headings on screen: How it is taxed (FY {fy}) | Watch out for | Related options
- Buttons and links: See all options | See how it fits my goals | Check my tax
- Uses components: Breadcrumb

**Route `/learn`** (page.tsx)
#### frontend/app/learn/page.tsx  (95 lines)
- Headings on screen: Savings and tax-saving options, explained
- Field/column/section labels: Search | Type | Money needed in
- Input hints: PPF, lock-in, senior, gold…
- DROPDOWN `kind`: All types / {label}
- DROPDOWN `lock`: Any time / Within about 3 years / 8 years or more

### Area: /login

**Route `/login`** (page.tsx)
#### frontend/app/login/page.tsx  (5 lines)
- Uses components: auth/AuthPortal

### Area: /plan

**Route `/plan/[id]`** (page.tsx)
#### frontend/app/plan/[id]/page.tsx  (14 lines)

**Route `/plan/new`** (page.tsx)
#### frontend/app/plan/new/page.tsx  (441 lines)
- Headings on screen: About you | Income and finances | Your goals | Comfort with risk | Review and consent | Goals | Tax | Risk answers
- Buttons and links: Back | Continue
- Uses components: Field, TaxSteps

### Area: /portal

**Route `/portal/[id]/analytics`** (page.tsx)
#### frontend/app/portal/[id]/analytics/page.tsx  (196 lines)
- Headings on screen: Analytics & Financial Health | Dimension scores | Financial health | Category mix | AMC mix

**Route `/portal/[id]/funds`** (page.tsx)
#### frontend/app/portal/[id]/funds/page.tsx  (408 lines)
- Headings on screen: Compare schemes | Need two schemes to compare | Explore & Compare Funds
- Field/column/section labels: Compare | Scheme | Score | Metric
- Buttons and links: Explore tab | Explore
- Input hints: Scheme or AMC name | Scheme code (e.g. 120503)
- DROPDOWN `(unnamed)`: {CATEGORY_LABELS[c] ?? c}  [generated from: CATEGORIES]
- Uses components: BrandLogo

**Route `/portal/[id]/goals`** (page.tsx)
#### frontend/app/portal/[id]/goals/page.tsx  (295 lines)
- Headings on screen: We couldn&apos;t find this plan | Couldn&apos;t load your goals | My Goals
- Buttons and links: Go to the home page | Cancel

**Route `/portal/[id]`** (layout.tsx)
#### frontend/app/portal/[id]/layout.tsx  (180 lines)
- Titles: Overview | Invest | Understand
- LIST `SECTIONS` = [ { title: "Overview", items: [ { label: "Dashboard", href: (id) => `/portal/${id}`, kind: "overview" }, { label: "My Goals", href: (id) => `/portal/${id}/goals`, kind: "prefix" }, { label: "Financial Planner", href: (id) => `/portal/${id}/planner`, kind: "prefix" }, ], }, { title: "Invest", items: [ { label: "Explore Funds", href: (id) => `/portal/${id}/funds`, kind: "funds" }, { label: "My Portfolio", href: (id) => `/portal/${id}/portfolio`, kind: "prefix" }, { label: "Compare Funds", href: (id) => `/portal/${id}/funds?tab=compare`, kind: "compare" }, ], }, { title: "Understand", items: [ { label: "Portfolio Analytics", href: (id) => `/port ...

**Route `/portal/[id]`** (page.tsx)
#### frontend/app/portal/[id]/page.tsx  (340 lines)
- Headings on screen: We couldn&apos;t find this plan | Couldn&apos;t load your dashboard | {shortInr(dash.declared_portfolio_value)} | Planned allocation | Goals | Worth a look
- Buttons and links: Go to Fund Horizon home | Full analytics → | Manage goals →

**Route `/portal/[id]/planner`** (page.tsx)
#### frontend/app/portal/[id]/planner/page.tsx  (176 lines)
- Headings on screen: Financial Planner | How much SIP do I need for a target? | What could my SIP grow into? | What will a goal cost in the future?
- Uses components: Field

**Route `/portal/[id]/portfolio`** (page.tsx)
#### frontend/app/portal/[id]/portfolio/page.tsx  (209 lines)
- Headings on screen: My Portfolio | Allocation by asset class | Your funds
- Buttons and links: Retry
- Uses components: charts

**Route `/portal/[id]/reports`** (page.tsx)
#### frontend/app/portal/[id]/reports/page.tsx  (41 lines)
- Headings on screen: Reports | Financial plan report

**Route `/portal/[id]/risk`** (page.tsx)
#### frontend/app/portal/[id]/risk/page.tsx  (247 lines)
- Headings on screen: Risk Profile | Re-take the risk questionnaire
- Buttons and links: Retry

### Area: /risk-profile

**Route `/risk-profile`** (page.tsx)
#### frontend/app/risk-profile/page.tsx  (154 lines)
- Headings on screen: Your Risk Profile | Thank you, {f.name}! | About you | Your finances | Your comfort with risk
- Buttons and links: Sign in
- DROPDOWN `(unnamed)`: Select… / {l}  [generated from: EMPLOYMENT]
- Uses components: Logo

### Area: /signup

**Route `/signup`** (page.tsx)
#### frontend/app/signup/page.tsx  (5 lines)
- Uses components: auth/AuthPortal

### Area: /tax

**Route `/tax`** (page.tsx)
#### frontend/app/tax/page.tsx  (151 lines)
- Headings on screen: Tax calculator | The {result.regimes.better} regime costs about {inr(result.regimes.saving)} less | Saving ideas | What tax does to returns
- Field/column/section labels: Deductions and other details (optional) | Held for | Equity | Debt | Gold | Liquid
- Buttons and links: Start a plan | Explore every option
- Uses components: Field, TaxSection

### Area: /verify

**Route `/verify/employee`** (page.tsx)
#### frontend/app/verify/employee/page.tsx  (295 lines)
- Headings on screen: Official Employee Credential Verification | Verification Failed | VERIFIED OFFICIAL CREDENTIAL | INACTIVE / EXPIRED RECORD | UNVERIFIED CREDENTIAL | {data.employee_name}
- Input hints: Enter Employee ID (e.g. FH-001) or Verification Code...

### PART F. UI COMPONENTS (shared building blocks)

#### frontend/components/AiPicks.tsx  (150 lines)
- Exports: AiPicksSection, AiPicksPreview
- Buttons and links: Remove
- DROPDOWN `Add a fund`: Add a fund from the FH Marked list… / {c.scheme_name}

#### frontend/components/AuthContext.tsx  (90 lines)
- Exports: AuthProvider, useAuth

#### frontend/components/BackBar.tsx  (22 lines)
- Exports: BackBar

#### frontend/components/BrandLogo.tsx  (58 lines)
- Exports: InsurerLogo, AmcLogo, AmcName, PmsLogo, PmsName

#### frontend/components/Breadcrumb.tsx  (46 lines)
- Exports: Breadcrumb

#### frontend/components/CasUpload.tsx  (470 lines)
- Exports: CasUpload
- Headings on screen: Statutory Privacy & In-Memory Processing Guarantee | Upload Consolidated Account Statement (CAS) | {result.investor_name || "Investor Portfolio"} | Direct vs Regular Plan Breakdown | Asset Allocation vs Target Profile ({result.band_comparison.target_band}) | Folios &amp; Scheme Holdings
- Field/column/section labels: CAS PDF Document | Target Asset Allocation Profile | Asset Class | Current Share | Target Share | Rebalancing Gap | Status | Scheme Name &amp; Code | Folio / Demat | Category | Plan | Units | NAV | Invested Value | Current Valuation | Returns (XIRR / CAGR)
- Input hints: Leave blank if PDF is not password-protected
- DROPDOWN `target-band`: {b}  [generated from: TARGET_BANDS]
- Uses components: ExplainModal

#### frontend/components/ChatThread.tsx  (84 lines)
- Exports: ChatThread
- Buttons and links: Send
- Input hints: Type a message

#### frontend/components/CustomerLogin.tsx  (116 lines)
- Exports: CustomerLogin
- Buttons and links: Log in | Sign up | Log out
- Uses components: AuthContext, DropdownClose

#### frontend/components/DropdownClose.tsx  (11 lines)
- Exports: DropdownClose
- Titles: Close

#### frontend/components/ExplainModal.tsx  (187 lines)
- Exports: ExplainModal
- Headings on screen: Educational Explanation

#### frontend/components/Field.tsx  (73 lines)
- Exports: TextField, NumberField, SelectField
- DROPDOWN `(unnamed)`: {o.label}  [generated from: options]

#### frontend/components/Footer.tsx  (50 lines)
- Exports: Footer
- Uses components: Logo

#### frontend/components/FundCharts.tsx  (337 lines)
- Exports: NavChart, DrawdownEpisodesTable, RollingDistributionCard, CaptureRatioBarChart
- Field/column/section labels: Rank | Max Drawdown | Peak Date (NAV) | Trough Date (NAV) | Recovery Date (NAV) | Underwater Duration | Status
- Uses components: InfoTip

#### frontend/components/FundRagSearch.tsx  (177 lines)
- Exports: FundRagSearch
- Headings on screen: Knowledge Base Response | Referenced Scheme Sources
- Field/column/section labels: Ask or Search Knowledge Base | Plan Option
- Buttons and links: View Details →
- Input hints: e.g. HDFC Banking and PSU Debt, Large Cap Funds...
- DROPDOWN `rag-plan`: All Plans / Regular Plan / Direct Plan
- Uses components: BrandLogo

#### frontend/components/InfoTip.tsx  (396 lines)
- Exports: InfoTip

#### frontend/components/Logo.tsx  (72 lines)
- Exports: Logo

#### frontend/components/McpCapabilities.tsx  (27 lines)
- Exports: McpCapabilities
- Field/column/section labels: Area | Do not

#### frontend/components/Results.tsx  (788 lines)
- Exports: extraDisclosures, safeHeading, FALLBACK_SUCCESS_NOTE, FALLBACK_TAX_PER_GOAL, FALLBACK_SCHEME_DOCS, FALLBACK_SHORTLIST_LINE, SectionTitle, extraTotals, unusedSurplus, emergencyReserved, isShortlistOmitted, termNeedRange, buildSequencedActions, SequencedActions, ProfileCard, FundTable, fundingBadge, GoalCard, hasHugeGoal, CashflowCard, EmergencyCard, InsuranceCard, InsuranceSuggestions, FundComparisons, PlanLinkCard, SanityBanner
- Headings on screen: {children} | Monthly cashflow | Emergency fund | Insurance cover | Cover plans worth researching | Fund-by-fund comparison with marked pick
- Titles: Emergency fund | Term cover | Health cover
- Field/column/section labels: Cover | Illustrative need | You have | Gap
- Buttons and links: Compare All Shortlisted Schemes → | Deep Analytics → | Access Plan ↗ | Open full comparison →
- Uses components: BrandLogo, charts
- Calls API: /api/insurance/document/${pickSlug}?action=download, /api/insurance/document/${slug}?action=download

#### frontend/components/TaxSection.tsx  (282 lines)
- Exports: RegimeColumn, TaxSection
- Headings on screen: Switches | Old regime or new regime | Saving ideas, ranked by estimated impact | What after-tax sizing changes
- Field/column/section labels: How it works and what to check | Goal | SIP before tax | SIP after tax | Extra needed
- Buttons and links: Start a plan with tax details | Try the tax calculator | Explore savings and tax-saving options | Explore every scheme and how it is taxed | Tax calculator
- Uses components: ExplainModal

#### frontend/components/TaxSteps.tsx  (184 lines)
- Exports: TaxBasicsStep, TaxDetailsStep
- Headings on screen: Your tax picture | Deductions, gains and preferences | Salary details | Deductions you already use this year | Interest and investment gains | Preferences
- Titles: Work it out for me | I know my tax bracket | Skip tax for now
- LIST `MODES` = [ { value: "detailed", title: "Work it out for me", body: "Enter your yearly income. We compare the old and new regimes and find deductions you may be missing." }, { value: "bracket_only", title: "I know my tax bracket", body: "Pick your highest slab rate. We estimate savings from that alone." }, { value: "skip", title: "Skip tax for now", body: "The plan will not include tax features. You can add them by starting a new plan." }, ]
- Uses components: Field

#### frontend/components/ThemeToggle.tsx  (60 lines)
- Exports: ThemeToggle

#### frontend/components/academy/AcademyContext.tsx  (123 lines)
- Exports: useAcademy, AcademyProvider
- Headings on screen: Glossary
- Buttons and links: Close
- Input hints: Search terms

#### frontend/components/academy/Certificate.tsx  (34 lines)
- Exports: Certificate
- Headings on screen: 🏆 Certificate ready | Certificate of Completion
- Buttons and links: Print certificate

#### frontend/components/academy/Flashcards.tsx  (147 lines)
- Exports: restoreCard, Flashcards
- Headings on screen: Flashcards | Session complete 🎉
- Buttons and links: Review more
- DROPDOWN `Lesson deck`: {l.title}

#### frontend/components/academy/Home.tsx  (134 lines)
- Exports: Home
- Headings on screen: 👋 New here? Start with {firstP?.title ?? "Module 1"} → Lesson 1 | Continue: {nl.title} | All lessons complete 🎉 | Taxation guide — PMS, mutual funds, equity and F&O | Zerodha Varsity library
- Titles: Your stats | Taxation guide | Zerodha Varsity library

#### frontend/components/academy/Leaderboard.tsx  (113 lines)
- Exports: Leaderboard
- Headings on screen: Leaderboard
- Buttons and links: This week | All time | Close

#### frontend/components/academy/Lesson.tsx  (170 lines)
- Exports: Lesson
- Headings on screen: Quick check | ✓ Say this to clients | ✗ Never say | Related lessons in other modules | Where next
- Titles: After this lesson you can | Worked example | Talk-track: say and never say
- Buttons and links: Start quick check | 📖 Glossary | Complete lesson (+10 XP)

#### frontend/components/academy/Markdown.tsx  (100 lines)
- Exports: Markdown

#### frontend/components/academy/ModulePath.tsx  (133 lines)
- Exports: STAGE_LABEL, stageLabel, ModulePath
- Headings on screen: By the end you can | Lessons by stage

#### frontend/components/academy/Quiz.tsx  (214 lines)
- Exports: Quiz
- Headings on screen: Quizzes | Review what you missed ({result.missed.length})
- Titles: Practice exam (NISM V-A style) | Checkpoint quiz ${i + 1}
- Buttons and links: Back | Review in lesson → | Retake | All quizzes | ← Back | Next →

#### frontend/components/academy/Taxation.tsx  (413 lines)
- Exports: TAX_FY, TAX_CHECKED, TAX_DISCLAIMER, TAX_SOURCES, TaxationHub, TaxationPage
- Headings on screen: Background reading on Zerodha Varsity | Taxation guide — PMS, mutual funds, equity and F&O | Decision map — pick a product, follow its path | Which return form is normally used | Related FH Academy module | F&O background chapters on Zerodha Varsity
- Titles: Equity — listed shares | Mutual funds | PMS — portfolio management services
- Buttons and links: Open Markets and Taxation on Zerodha ↗

#### frontend/components/academy/Tracks.tsx  (111 lines)
- Exports: ModuleCard, TrackSection, TrackPage

#### frontend/components/academy/Varsity.tsx  (431 lines)
- Exports: VARSITY_ATTRIBUTION, varsityChapterId, useVarsityProgress, VarsityHub, VarsityDetail
- Headings on screen: Zerodha Varsity library — focus set | Key topics in this module | Chapters · {m.count} on Zerodha
- Titles: This chapter
- Buttons and links: Read on Zerodha ↗ | Module page ↗ | Retry sync | Mindmap view | List view | Open module → | Open on Zerodha ↗ | Open this module on Zerodha ↗
- Input hints: Try “NAV”, “Delta”, “Banking”… | Search chapters in this module…

#### frontend/components/academy/VarsityIllustrations.tsx  (99 lines)
- Exports: VARSITY_ILLUSTRATIONS

#### frontend/components/academy/VarsityMindmap.tsx  (165 lines)
- Exports: VarsityMindmap, VarsityConceptMap
- Buttons and links: Reset zoom | Collapse all | Show as list instead

#### frontend/components/academy/api.ts  (107 lines)
- Exports: academy

#### frontend/components/academy/canvas-confetti.d.ts  (5 lines)

#### frontend/components/academy/confetti.ts  (13 lines)
- Exports: celebrate

#### frontend/components/academy/migrate.ts  (35 lines)
- Exports: migrateLegacyProgress

#### frontend/components/academy/ui.tsx  (76 lines)
- Exports: card, muted, accent, btn, btnPrimary, btnGhost, chip, Bar, Ring, Spinner, LEVEL_LABEL, Collapse

#### frontend/components/admin/AdminCasTab.tsx  (216 lines)
- Exports: AdminCasTab
- Headings on screen: CAS Portfolio Statements
- Field/column/section labels: Investor | Total Valuation | Portfolio XIRR | Holdings | Direct vs Regular | Date | Details
- Buttons and links: Refresh

#### frontend/components/admin/AdminConfigTab.tsx  (174 lines)
- Exports: AdminConfigTab
- Headings on screen: Deterministic Model Assumptions & Allocation Rules
- Field/column/section labels: Band | Target Equity % | Target Debt % | Target Gold % | Score Range | Description

#### frontend/components/admin/AdminCustomersTab.tsx  (49 lines)
- Exports: AdminCustomersTab
- Headings on screen: Admin access required

#### frontend/components/admin/AdminCustomersView.tsx  (234 lines)
- Exports: AdminCustomersView
- Headings on screen: Customers
- Field/column/section labels: Customer | Contact | Role | Assigned RM | Plans | Joined
- Buttons and links: Refresh
- DROPDOWN `(unnamed)`: Customer / Relationship manager / Admin
- DROPDOWN `(unnamed)`: Unassigned / {r.name}  [generated from: rms]

#### frontend/components/admin/AdminDashboardTab.tsx  (256 lines)
- Exports: AdminDashboardTab
- Headings on screen: Deterministic Math Engine | Vector Knowledge Base | Explanation & Guardrails | Recent Client Plans | Recent CAS Portfolios
- Buttons and links: View

#### frontend/components/admin/AdminFundsTab.tsx  (342 lines)
- Exports: AdminFundsTab
- Headings on screen: Mutual Fund Master Catalog
- Field/column/section labels: Category & AMC | NAV | Deep Analytics
- Buttons and links: Analytics →
- Input hints: Search scheme name or code...
- DROPDOWN `(unnamed)`: All AMCs ({amcs.length}) / {a}  [generated from: amcs]
- DROPDOWN `(unnamed)`: All Categories ({categories.length}) / {c}  [generated from: categories]
- DROPDOWN `(unnamed)`: All Plans / Regular Only / Direct Only

#### frontend/components/admin/AdminHeader.tsx  (102 lines)
- Exports: AdminHeader
- Headings on screen: Control Center
- Uses components: Logo

#### frontend/components/admin/AdminOperationsTab.tsx  (239 lines)
- Exports: AdminOperationsTab
- Headings on screen: Operations & System Diagnostics

#### frontend/components/admin/AdminPlansTab.tsx  (265 lines)
- Exports: AdminPlansTab
- Headings on screen: Client Planning Repository
- Titles: Download PDF | Delete Plan
- Field/column/section labels: Client | Risk Profile | Target Corpus | Monthly SIP | Goals | Created Date | Actions
- Buttons and links: Refresh | View | PDF
- Input hints: Search by client name or ID...

#### frontend/components/admin/AdminRmView.tsx  (182 lines)
- Exports: AdminRmView
- Headings on screen: My customers
- Buttons and links: Refresh | Open portal

#### frontend/components/admin/PlanDrawer.tsx  (194 lines)
- Exports: PlanDrawer
- Headings on screen: {String(client.first_name || "")} {String(client.last_name || "")}
- Field/column/section labels: View Raw Calculation Payload

#### frontend/components/admin/account-api.ts  (106 lines)
- Exports: API_URL, fetchMe, fetchCustomers, patchCustomer, fetchRmCustomers, fetchRmCustomerPlans

#### frontend/components/auth/AuthPortal.tsx  (770 lines)
- Exports: AuthPortal
- Headings on screen: Welcome to Fund Horizon | Reset password | Create your account
- Field/column/section labels: Email | Password | Registered Email | Full Name | Email Address | Indian Mobile Number | Password (min. 8 characters)
- Buttons and links: Send instructions
- Input hints: Enter your password | you@fundhorizon.com | e.g. Ramesh Kumar | ramesh@example.com | 9876543210 | ••••••••••••
- Uses components: AuthContext

#### frontend/components/backoffice/AddToWatchlist.tsx  (51 lines)
- Exports: AddToWatchlist
- Buttons and links: Add
- Input hints: New watchlist…
- Uses components: DropdownClose

#### frontend/components/backoffice/AiControlCentre.tsx  (199 lines)
- Exports: AiControlCentre
- Headings on screen: AI control centre | Models and health | Behaviour | Fund picks (OpenAI)
- Field/column/section labels: System prompt and custom models
- Buttons and links: Test
- DROPDOWN `(unnamed)`: + add fallback… / {p.name} · {p.model}
- DROPDOWN `(unnamed)`: {x ? `effort: ${x}` : "effort: default"}  [generated from: cfg.efforts]
- DROPDOWN `(unnamed)`: {x ? `effort: ${x}` : "effort: default"}  [generated from: cfg.efforts]

#### frontend/components/backoffice/CategoryReturns.tsx  (171 lines)
- Exports: CategoryReturns
- Headings on screen: Mutual fund category returns
- Buttons and links: PDF | Excel | Previous
- Input hints: Search category
- DROPDOWN `(unnamed)`: {t}
- DROPDOWN `(unnamed)`: Regular / Direct / Both
- DROPDOWN `(unnamed)`: {n === 0 ? "All" : n}  [generated from: SIZES]
- LIST `SIZES` = [10, 15, 25, 50, DEFAULT_PAGE_SIZE, 0]
- LIST `FALLBACK_TYPES` = ["Equity Schemes", "Debt Schemes", "Hybrid Schemes", "Index Fund", "Fund Of Funds", "ETFs"]
- LIST `FALLBACK_PERIODS` = [["ytd", "YTD"], ["1w", "1 Week"], ["1m", "1 Month"], ["3m", "3 Months"], ["6m", "6 Months"], ["1y", "1 Year"], ["3y", "3 Years"], ["5y", "5 Years"], ["10y", "10 Years"]]
- Calls API: /api/backoffice/mutual-funds/category-returns?${new

#### frontend/components/backoffice/FactsheetList.tsx  (59 lines)
- Exports: FactsheetList

#### frontend/components/backoffice/FhHistoryPanel.tsx  (172 lines)
- Exports: MUTED, BOX, PILL, arrow, Title, StatusChips, Comparison, RiskMeasures, useModeExplain, PanelBoundary
- Field/column/section labels: Period | This fund | Benchmark | Similar funds | Fund vs benchmark | Fund vs similar funds | Measure | Against benchmark | Against similar funds
- Uses components: operations/CalcCharts

#### frontend/components/backoffice/FhScorePanel.tsx  (190 lines)
- Exports: FhScorePanel
- Field/column/section labels: Period | This fund | Benchmark | Similar funds | Vs benchmark | Vs similar funds
- Buttons and links: Make this the live style
- LIST `MODES` = { A: ["Ranked against peers", "Points come only from how the fund ranks among similar funds."], B: ["Ranked, with a quality bonus", "Same ranking, plus a small bonus when Sharpe or Sortino is above 1.0."], }
- Uses components: AuthContext, operations/CalcCharts

#### frontend/components/backoffice/FundDetailPage.tsx  (394 lines)
- Exports: FundDetailPage
- Titles: NAV history | Returns across horizons | Risk at a glance
- Field/column/section labels: As on | NAV (₹)
- Buttons and links: Export CSV | Mutual funds | Save | Public page ↗ | Historical NAV feed ↗ | Google Finance search ↗ | Open the screener →
- Input hints: Reason (optional)
- DROPDOWN `Year`: All years / Year: {y}  [generated from: years]
- DROPDOWN `(unnamed)`: {s}  [generated from: PAGE_SIZES]
- LIST `TABS` = [ { id: "fund-price", label: "Fund Price" }, { id: "performance", label: "Performance" }, { id: "peers", label: "Peer Comparison" }, { id: "calculator", label: "Calculator" }, { id: "asset-allocation", label: "Asset Allocation" }, { id: "sector-allocation", label: "Sector Allocation" }, { id: "holdings", label: "Holdings" }, { id: "fund-overview", label: "Overview" }, { id: "about", label: "About" }, { id: "compare", label: "Compare Funds" }, { id: "faqs", label: "FAQs" }, ]
- LIST `PAGE_SIZES` = [5, 10, 25, 50, 100]
- Uses components: BrandLogo, backoffice/FactsheetList, backoffice/FhScorePanel, backoffice/FhHistoryPanel, backoffice/FundQuartile, backoffice/MfManagerDrawer, backoffice/MfResearchBlocks, FundCharts, fund/FundTabs, fund/FundExtras, terminal/SignedValue, backoffice/mfDisplayName

#### frontend/components/backoffice/FundPerformance.tsx  (258 lines)
- Exports: FundPicker, Result, FundPerformance
- Headings on screen: Fund performance
- Buttons and links: × | Excel (CSV) | Previous | Category Returns | Remove
- Input hints: Search
- DROPDOWN `(unnamed)`: {n === 0 ? "All" : n}  [generated from: SIZES]
- DROPDOWN `(unnamed)`: {c}
- DROPDOWN `(unnamed)`: Regular / Direct
- DROPDOWN `(unnamed)`: Greater than 1 year / Less than 1 year
- DROPDOWN `(unnamed)`: With rank / Without rank
- DROPDOWN `(unnamed)`: {y} {y === 1 ? "year" : "years"}  [generated from: LUMP_YEARS]
- DROPDOWN `(unnamed)`: {y}
- DROPDOWN `(unnamed)`: Monthly / Quarterly
- DROPDOWN `(unnamed)`: {l}  [generated from: PERIODS]
- DROPDOWN `(unnamed)`: Open ended / Closed ended
- DROPDOWN `(unnamed)`: {a}
- LIST `TABS` = [["trailing", "Trailing returns"], ["mcap", "Trailing returns with market cap"], ["annual", "Annual returns"], ["compare", "Returns comparison"], ["lumpsum", "Lumpsum returns"], ["lumpsum-multi", "Lumpsum returns, multiple funds"], ["consistent", "Consistent performers"], ["assets", "Comparison with asset classes"], ["monthly", "Monthly / quarterly returns"], ["best", "Top performing fund"], ["p2p", "Point to point returns"]]
- LIST `PERIODS` = [["ytd", "YTD"], ["1w", "1 Week"], ["1m", "1 Month"], ["3m", "3 Months"], ["6m", "6 Months"], ["1y", "1 Year"], ["3y", "3 Years"], ["5y", "5 Years"], ["10y", "10 Years"], ["si", "Since launch"]]
- LIST `SIZES` = [10, 15, 25, 50, DEFAULT_PAGE_SIZE, 0]
- Uses components: backoffice/FundSearch
- Calls API: /api/backoffice/mutual-funds/performance/pdf, /api/backoffice/mutual-funds/performance/meta, /api/backoffice/mutual-funds/performance/${q}

#### frontend/components/backoffice/FundQuartile.tsx  (275 lines)
- Exports: FundQuartile
- Field/column/section labels: Calendar years
- LIST `PERIODS` = [ { key: "1y", label: "1Y" }, { key: "2y", label: "2Y" }, { key: "3y", label: "3Y" }, { key: "5y", label: "5Y" }, ]

#### frontend/components/backoffice/FundScreening.tsx  (391 lines)
- Exports: FundScreening
- Titles: Includes Q1 Retain peers in the CSV export
- LIST `DEFAULT_COLUMNS` = [ "sharpe", "sortino", "up_capture", "down_capture", "expense_ratio", ]
- LIST `DEFAULT_FILTERS` = { cat: "flexi_cap", min_tenure_years: 3, columns: DEFAULT_COLUMNS, bounds: { sharpe: { min: 1.0 }, sortino: { min: 1.0 }, up_capture: { min: 1.0 }, down_capture: { max: 1.0 }, expense_ratio: { max: null }, }, quartiles_action: [2, 3], include_retain: false, filter_ter_median: true, include_missing: true, }

#### frontend/components/backoffice/FundSearch.tsx  (69 lines)
- Exports: FundSearch
- Calls API: /api/backoffice/mutual-funds/screener?${p}

#### frontend/components/backoffice/FundTools.tsx  (134 lines)
- Exports: FundTools
- Headings on screen: Fund tools
- Buttons and links: ×
- Input hints: Type a fund name or scheme code
- DROPDOWN `(unnamed)`: {c}
- DROPDOWN `(unnamed)`: Regular / Direct
- DROPDOWN `(unnamed)`: All fund houses / {a}
- DROPDOWN `(unnamed)`: {o}
- Uses components: backoffice/FundSearch, backoffice/FundPerformance
- Calls API: /api/backoffice/mutual-funds/tools/spec, /api/backoffice/mutual-funds/tools/run/${tool.id}?${p}

#### frontend/components/backoffice/IndicatorDrawer.tsx  (181 lines)
- Exports: IndicatorDrawer
- Field/column/section labels: As on | Value | Change

#### frontend/components/backoffice/InvestmentProposal.tsx  (291 lines)
- Exports: InvestmentProposal
- Headings on screen: Investment proposal — {MODES.find((m) => m[0] === mode)![1]} | Investment proposal — {res.title} | Suggested portfolio allocation | Trailing returns | Rolling return analysis (equity and hybrid schemes)
- Titles: AMC Allocation | Asset Allocation | Category Allocation
- Field/column/section labels: Scheme | Category | SIP (Rs./month) | Expected return (%)
- Input hints: Enter Client Name | Enter Amount | Enter SIP Amount | Enter Withdrawal | Enter years | Enter Purpose
- DROPDOWN `(unnamed)`: {l}  [generated from: MODES]
- DROPDOWN `(unnamed)`: Select Risk Profile / {r}  [generated from: RISKS]
- DROPDOWN `(unnamed)`: Select Expected Returns / Standard expected returns / Custom expected returns
- DROPDOWN `(unnamed)`: Regular / Direct
- LIST `MODES` = [["lumpsum", "Lumpsum"], ["lumpsum_custom", "Lumpsum Custom"], ["sip", "SIP"], ["sip_custom", "SIP Custom"], ["stp", "STP"], ["swp", "SWP"], ["lumpsum_sip", "Lumpsum + SIP"]]
- Uses components: backoffice/FundSearch
- Calls API: /api/backoffice/investment-proposal/suggest, /api/backoffice/investment-proposal/scheme/${h.code}, /api/backoffice/investment-proposal/result, /api/backoffice/investment-proposal/pdf

#### frontend/components/backoffice/MarketDesk.tsx  (314 lines)
- Exports: MarketDesk
- Uses components: terminal/ThemeContext, backoffice/MarketDeskNav

#### frontend/components/backoffice/MarketDeskNav.tsx  (173 lines)
- Exports: MarketDeskNav
- Field/column/section labels: Search markets
- Input hints: Search markets

#### frontend/components/backoffice/MfManagerDrawer.tsx  (165 lines)
- Exports: MfManagerDrawer
- Titles: Fund CAGR from the manager
- Field/column/section labels: Fund | Managing since | Under manager | Sharpe 3Y | Max DD 3Y
- Uses components: backoffice/PmsManagerDrawer, terminal/SignedValue

#### frontend/components/backoffice/MfMetricExplain.tsx  (233 lines)
- Exports: MfMetricExplain
- Headings on screen: Result | What it is | How this score is worked out | Why this fund got this value
- Buttons and links: Close ✕
- Uses components: BrandLogo

#### frontend/components/backoffice/MfOnePager.tsx  (422 lines)
- Exports: MfOnePager
- Titles: Returns vs category average | FH checklist breakdown | Calendar-year returns
- Uses components: BrandLogo, Logo

#### frontend/components/backoffice/MfPortfolioScreen.tsx  (894 lines)
- Exports: MfPortfolioScreen
- Headings on screen: Portfolio Screening | Upload client portfolio statement
- Field/column/section labels: Fund &amp; Scheme | Statement Value | Weight | Screening Evidence | Action
- Buttons and links: Upload Another Statement | Fund detail →
- Input hints: Enter PAN or statement password (if encrypted) | Search holding or ISIN...
- Uses components: BrandLogo, InfoTip

#### frontend/components/backoffice/MfQuartileAnnual.tsx  (311 lines)
- Exports: MfQuartileAnnual
- Headings on screen: Quartile rankings
- Field/column/section labels: Fund / category | AUM (₹ Cr) | Calendar-year quartile
- Buttons and links: Retry | View on Advisorkhoj ↗ | Advisorkhoj
- Input hints: Search funds
- DROPDOWN `Category`: Category: All / {c}  [generated from: categories]
- DROPDOWN `Plan`: Plan: Regular / Plan: Direct
- DROPDOWN `Year range`: {o.label}  [generated from: rangeOptions]

#### frontend/components/backoffice/MfQuartileRankings.tsx  (242 lines)
- Exports: EQUITY_ADVISORKHOJ, nameKey, MfQuartileRankings
- Headings on screen: Quartile Rankings — {labels.length} {labels.length === 1 ? "category" : "categories"} · Regular · {periodLabel(period)} · {idx.length} funds
- Buttons and links: Download Excel | Advisorkhoj
- DROPDOWN `Period`: {periodLabel(p)}  [generated from: PERIODS]
- LIST `PERIODS` = ["1y", "2y", "3y", "4y", "5y", "10y"]

#### frontend/components/backoffice/MfResearchBlocks.tsx  (251 lines)
- Exports: MfResearchBlocks
- Buttons and links: AMC notice

#### frontend/components/backoffice/MutualFundDrawer.tsx  (774 lines)
- Exports: MutualFundDrawer
- Headings on screen: {scheme.scheme_name}
- Titles: Click to toggle FH Recommended status
- Field/column/section labels: Horizon | Return | As on | NAV (₹)
- Buttons and links: AMC notice | Open Analytics ↗
- Input hints: Why does this fund belong here? (optional)
- Uses components: terminal/SignedValue, backoffice/MfManagerDrawer, backoffice/FactsheetList, BrandLogo

#### frontend/components/backoffice/NavTabs.tsx  (248 lines)
- Exports: NavTabs

#### frontend/components/backoffice/NewsFeed.tsx  (83 lines)
- Exports: NewsFeed
- LIST `CATEGORIES` = [ { id: "", label: "All" }, { id: "markets", label: "Markets" }, { id: "regulator", label: "RBI / SEBI" }, { id: "macro", label: "Govt / Macro" }, ]

#### frontend/components/backoffice/NextWaveDetail.tsx  (250 lines)
- Exports: NextWaveDetail
- Headings on screen: What the history says | Where this fund sits among {d.peers_with_data} peers | Peer ranking
- Field/column/section labels: Rank | Fund | Value | Against this fund | Next Wave | History
- Buttons and links: Close ✕

#### frontend/components/backoffice/NextWaveMethod.tsx  (106 lines)
- Exports: NextWaveMethod
- Headings on screen: How the FH Next Wave score works | What it looks for | The seven parts (100 points) | Quartile: level and trend | Fund size (AUM) check | Worked example
- Field/column/section labels: Part | Points | What it asks | Quartile | Why | Category | Full score between (crore rupees) | How
- Buttons and links: Close ✕

#### frontend/components/backoffice/NextWavePanel.tsx  (278 lines)
- Exports: NextWavePanel
- Headings on screen: Where the points came from | From points to the final score | Rules to be scored | Read this before using it
- Titles: How this score works, with examples | See every quartile detail for this fund | See the history behind this number
- Uses components: operations/CalcCharts

#### frontend/components/backoffice/PmsDocumentModal.tsx  (203 lines)
- Exports: PmsDocumentModal
- Headings on screen: Upload PMS Document / Factsheet
- Field/column/section labels: Select PMS PDF Statement | PDF Password | Security | Weight | Return | Contribution
- Buttons and links: Cancel | Done
- Input hints: Enter PAN or statement password

#### frontend/components/backoffice/PmsManagerDrawer.tsx  (369 lines)
- Exports: initialsOf, avatarBgFor, PmsManagerDrawer
- Headings on screen: {displayName}
- Titles: AUM not disclosed in latest monthly APMI filing
- Field/column/section labels: Strategy | AUM (₹ Cr) | Since inception
- Uses components: BrandLogo, terminal/SignedValue

#### frontend/components/backoffice/PmsMatrixModal.tsx  (174 lines)
- Exports: PmsMatrixModal
- Field/column/section labels: Strategy &amp; Provider | AUM (₹ Cr) | Benchmark | Data Level | Score / 100 | Rating | Signal | Evidence-Based Reasons | Action
- Buttons and links: Close

#### frontend/components/backoffice/PmsMethodologyModal.tsx  (366 lines)
- Exports: PmsMethodologyModal
- Headings on screen: Step-by-Step Mathematical Evaluation
- Field/column/section labels: Score Band | Star Rating | FH Screening Signal | Staff Action
- Buttons and links: Close Breakdown
- DROPDOWN `pms-bench-select`: {bKey} ({PMS_BENCHMARKS[bKey].category})
- Uses components: terminal/SignedValue

#### frontend/components/backoffice/PmsStrategyDrawer.tsx  (572 lines)
- Exports: PmsStrategyDrawer
- Headings on screen: {strategy.strategy_name}
- Titles: Click to toggle FH Recommended status | Click to view formulas & step-by-step mathematical calculations
- Field/column/section labels: Horizon | Type | Return | As on | AUM (₹ Cr)
- Buttons and links: APMI Portal ↗
- Uses components: terminal/SignedValue, backoffice/FactsheetList, BrandLogo, backoffice/PmsMethodologyModal

#### frontend/components/backoffice/ScreeningFilters.tsx  (434 lines)
- Exports: ScreeningFilters
- Titles: Delete selected preset
- Field/column/section labels: Min tenure: | TER ≤ Cat Median
- Input hints: Search scheme name or code (e.g. HDFC, 119551)… | 100 | none | Min | Max | e.g. Strict Alpha & Low Vol
- DROPDOWN `(unnamed)`: All Categories ({categories.length}) / {c.replace(/_/g, " ")}  [generated from: categories]
- DROPDOWN `(unnamed)`: All AMCs ({amcs.length}) / {a}  [generated from: amcs]
- DROPDOWN `(unnamed)`: Presets ({presets.length}) / {p.name}  [generated from: presets]

#### frontend/components/backoffice/ScreeningFundDrawer.tsx  (346 lines)
- Exports: ScreeningFundDrawer
- Headings on screen: {fund?.scheme_name || `Scheme ${schemeCode}`}
- Field/column/section labels: Period | Fund | Benchmark | Cat Median
- Uses components: BrandLogo, terminal/SignedValue

#### frontend/components/backoffice/ScreeningFunnel.tsx  (185 lines)
- Exports: ScreeningFunnel
- Titles: Funds with missing data at this stage

#### frontend/components/backoffice/ScreeningTable.tsx  (238 lines)
- Exports: ScreeningTable
- Titles: Z-scored Sharpe, Sortino, capture spread and rolling-return consistency | Tenure / 3Y Window
- Field/column/section labels: Code | Scheme Name &amp; Category | Manager &amp; Tenure | Score
- Uses components: terminal/SignedValue, InfoTip, BrandLogo

#### frontend/components/backoffice/SectionLauncher.tsx  (36 lines)
- Exports: SectionLauncher, useFullScreen

#### frontend/components/backoffice/StaffDrawer.tsx  (555 lines)
- Exports: StaffDrawer, accessSummary
- Headings on screen: Choose role &amp; access | {isEdit ? "Edit access" : "Add staff"} | Review account
- Field/column/section labels: Role | Allowed pages | Full name | Email / username | Mobile (optional) | Password (optional)
- Buttons and links: Done | Cancel | Continue
- Input hints: Find a page | 9876543210 | Blank = a temporary password is generated
- DROPDOWN `staff-role`: {r.label}  [generated from: ROLE_META]

#### frontend/components/backoffice/StatusBadge.tsx  (115 lines)
- Exports: StatusBadge
- Titles: Source observation time

#### frontend/components/backoffice/UniversalSearch.tsx  (152 lines)
- Exports: UniversalSearch
- Headings on screen: One search. Your entire workspace.
- Field/column/section labels: Search scope
- DROPDOWN `universal-scope`: {s.label}  [generated from: scopes]
- Uses components: BrandLogo

#### frontend/components/backoffice/marketDeskNavData.ts  (39 lines)
- Exports: MARKET_HOME, TERMINAL_HOME, MARKET_SECTIONS, deskSegments, parentHref, homeHref, sectionIndex
- LIST `MARKET_SECTIONS` = [ { slug: "", href: MARKET_HOME, label: "Overview" }, { slug: "indices", href: `${MARKET_HOME}/indices`, label: "Indices" }, { slug: "trend", href: `${MARKET_HOME}/trend`, label: "Trend" }, { slug: "markets", href: `${MARKET_HOME}/markets`, label: "Breadth" }, { slug: "valuation", href: `${MARKET_HOME}/valuation`, label: "Valuation" }, { slug: "activity", href: `${MARKET_HOME}/activity`, label: "Turnover" }, { slug: "flows", href: `${MARKET_HOME}/flows`, label: "Flows" }, { slug: "funds", href: `${MARKET_HOME}/funds`, label: "Funds" }, { slug: "economy", href: `${MARKET_HOME}/economy`, label: "Economy" }, { slug: "global", href: `${MARKET_HOM ...

#### frontend/components/backoffice/mfDisplayName.ts  (39 lines)
- Exports: normalizeDisplayName, shortDisplayName

#### frontend/components/backoffice/navItems.tsx  (240 lines)
- Exports: NAV_ITEMS, canAccessPage
- LIST `NAV_ITEMS` = [ { href: "/backoffice", label: "Overview", description: "Key market indicators, benchmark index levels, and macro rates", icon: (p) => ( <svg {...p} fill="none" stroke="currentColor" viewBox="0 0 24 24"> <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M4 5a1 1 0 011-1h5a1 1 0 011 1v5a1 1 0 01-1 1H5a1 1 0 01-1-1V5zm9 0a1 1 0 011-1h5a1 1 0 011 1v5a1 1 0 01-1 1h-5a1 1 0 01-1-1V5zM4 14a1 1 0 011-1h5a1 1 0 011 1v5a1 1 0 01-1 1H5a1 1 0 01-1-1v-5zm9 0a1 1 0 011-1h5a1 1 0 011 1v5a1 1 0 01-1 1h-5a1 1 0 01-1-1v-5z" /> </svg> ), }, {

#### frontend/components/backoffice/staffGroups.ts  (114 lines)
- Exports: ROLE_META, roleLabel, roleDescription, PAGE_GROUPS, ALL_PAGE_HREFS, pageLabel, hasAllPages, avatarTone, initialsOf, normaliseMobile

#### frontend/components/backoffice/trade/TradeDesk.tsx  (605 lines)
- Exports: TradeDesk
- Headings on screen: Trade
- Field/column/section labels: Symbol | Setups | Price | ORB | RSI | Qty
- Input hints: type 
- DROPDOWN `(unnamed)`: {n}
- LIST `TABS` = [ { id: "scanner", label: "Scanner" }, { id: "entry", label: "Entry" }, { id: "plan", label: "Exit plan" }, { id: "timemachine", label: "Time machine" }, { id: "risk", label: "Budget & risk" }, { id: "tickets", label: "Tickets" }, { id: "portfolio", label: "Paper book" }, ]

#### frontend/components/backoffice/usePolling.ts  (23 lines)
- Exports: usePolling

#### frontend/components/charts.tsx  (102 lines)
- Exports: PALETTE, Donut, StressChart, FanChart, Gauge

#### frontend/components/compare/CompareTray.tsx  (49 lines)
- Exports: CompareTray
- Buttons and links: Clear

#### frontend/components/compare/CompareView.tsx  (549 lines)
- Exports: CompareView
- Headings on screen: Compare | Growth (rebased to 100) | Shared holdings
- Titles: Returns | Risk | Risk-adjusted
- Field/column/section labels: Metric | Holding
- Buttons and links: Retry | Export CSV
- Uses components: InfoTip

#### frontend/components/crm/ActivitiesTab.tsx  (374 lines)
- Exports: ActivitiesTab
- Headings on screen: RM agenda
- Titles: Overdue | Due today | Upcoming
- Input hints: e.g. Call to confirm SIP debit date | optional
- DROPDOWN `(unnamed)`: {k}  [generated from: KINDS]
- DROPDOWN `(unnamed)`: Unassigned / {o.name}  [generated from: owners]

#### frontend/components/crm/AddContactForm.tsx  (75 lines)
- Exports: AddContactForm
- Buttons and links: Add contact | Cancel
- DROPDOWN `(unnamed)`: {r}  [generated from: RELATIONS]
- DROPDOWN `(unnamed)`: Choose… / {g.name}  [generated from: guardians]
- DROPDOWN `(unnamed)`: {t.toUpperCase()}  [generated from: TAX_STATUSES]

#### frontend/components/crm/ChatsTab.tsx  (40 lines)
- Exports: ChatsTab
- Uses components: ChatThread

#### frontend/components/crm/CommandPalette.tsx  (21 lines)
- Exports: CommandPalette
- Uses components: backoffice/UniversalSearch

#### frontend/components/crm/ContactRecord.tsx  (198 lines)
- Exports: ContactRecord
- Headings on screen: Details | Tax residency | KYC &amp; compliance | Nominee
- Titles: Holdings
- Field/column/section labels: Tax status | Country | NRE bank | NRO bank
- Buttons and links: Email
- DROPDOWN `tax-status`: {t.toUpperCase()}  [generated from: TAX_STATUSES]

#### frontend/components/crm/ContactSips.tsx  (111 lines)
- Exports: ContactSips
- Headings on screen: SIP / STP / SWP
- Field/column/section labels: Scheme | Type | Amount | Day | Ends | Status
- Buttons and links: Save schedule | Bounced
- DROPDOWN `(unnamed)`: SIP / STP / SWP
- DROPDOWN `(unnamed)`: None / {m.bank_name ?? "Bank"} · {m.umrn ?? "no UMRN"} · {m.status}  [generated from: mandates]

#### frontend/components/crm/ConvertLeadDialog.tsx  (119 lines)
- Exports: ConvertLeadDialog
- Headings on screen: Convert lead: {lead.name}
- Field/column/section labels: Household name
- Buttons and links: Open household | Done | Cancel
- DROPDOWN `convert-household`: Create a new household / {h.name}  [generated from: households]

#### frontend/components/crm/CrmHome.tsx  (142 lines)
- Exports: CrmHome
- Headings on screen: CRM overview | Top trail earners
- Titles: AUM by household tier | Pipeline by stage | Pipeline by RM
- Uses components: backoffice/UniversalSearch

#### frontend/components/crm/CrmTabBar.tsx  (105 lines)
- Exports: CrmTabBar
- Uses components: AuthContext

#### frontend/components/crm/DeadlinesTab.tsx  (263 lines)
- Exports: DeadlinesTab
- Field/column/section labels: Client
- Buttons and links: Cancel
- DROPDOWN `(unnamed)`: Select… / {h.name}  [generated from: households]
- DROPDOWN `(unnamed)`: {l}  [generated from: POLICY_TYPES]
- DROPDOWN `Deadline type`: {l}  [generated from: KINDS]
- DROPDOWN `Window`: Next {d} days  [generated from: DAYS]
- LIST `POLICY_TYPES` = [ ["sip", "SIP"], ["swp", "SWP"], ["top_up", "Top up"], ["mf", "MF"], ["pms", "PMS"], ]

#### frontend/components/crm/DeleteConfirmDialog.tsx  (100 lines)
- Exports: DeleteConfirmDialog
- Headings on screen: {title}
- Buttons and links: Cancel
- Input hints: Hint: 0000

#### frontend/components/crm/DuplicateDialog.tsx  (54 lines)
- Exports: DuplicateDialog
- Headings on screen: Possible duplicates
- Buttons and links: Open existing | Cancel | Continue anyway

#### frontend/components/crm/EmailDialog.tsx  (407 lines)
- Exports: EmailDialog
- Headings on screen: New message
- Titles: Minimise | Close | Bold
- Buttons and links: Done | ×
- Input hints: Search clients, households or enter email | Subject
- DROPDOWN `Font`: Sans Serif / Serif / Monospace
- DROPDOWN `Font size`: Small / Normal / Large / Huge
- DROPDOWN `Alignment`: Align left / Align centre / Align right / Justify
- Uses components: DropdownClose

#### frontend/components/crm/EntityLists.tsx  (266 lines)
- Exports: fmtDate, HouseholdsList, ContactsList, LeadsList, OpportunitiesList, TasksList
- Buttons and links: Close

#### frontend/components/crm/HouseholdAum.tsx  (703 lines)
- Exports: HoldingsCard
- Headings on screen: Add Holding Directly | Import Holdings Statement
- Titles: Delete holding position
- Field/column/section labels: Scheme | Holder | Folio | Units | Value | Gain | Action | Account Holder * | Popular funds (click to auto-fill) | Scheme / AMFI Code * | Scheme Name (optional) | Folio Number * | Units * | Invested Cost (₹) | As Of Date | Assign To Member (Optional) | Or Paste CSV Text (Optional)
- Input hints: e.g. 118834 or 100001 | e.g. Parag Parikh Flexi Cap Fund | e.g. 1234567/89 | e.g. 150.250 | e.g. 25000 | e.g. ABCDE1234F | folio,scheme_code,units,cost,as_of&#10;12345/67,118834,150.25,25000,2026-10-13
- DROPDOWN `holding-holder`: Select household member... / {m.name}  [generated from: members]
- DROPDOWN `import-holder`: Auto-match from statement (PAN / Email / Name) / {m.name}  [generated from: members]

#### frontend/components/crm/HouseholdView.tsx  (413 lines)
- Exports: HouseholdView
- Headings on screen: Members
- Titles: Members | Opportunities | Insurance policies
- Field/column/section labels: Add member (customer ID) | Role
- Input hints: Customer ID
- DROPDOWN `(unnamed)`: {l}

#### frontend/components/crm/HouseholdsTab.tsx  (79 lines)
- Exports: HouseholdsTab
- Headings on screen: Households
- Field/column/section labels: Household name | Notes (optional)
- Input hints: e.g. Sharma family | Relationship context, preferences…

#### frontend/components/crm/ImportTab.tsx  (293 lines)
- Exports: ImportTab
- Headings on screen: Import clients | Preview — {preview.length} row{preview.length === 1 ? "" : "s"} | Import report
- Field/column/section labels: Status | Email | Reason
- Buttons and links: Preview rows
- LIST `EXPECTED_COLUMNS` = ["name", "email", "mobile", "household_name", "rm_email"]

#### frontend/components/crm/InlineField.tsx  (101 lines)
- Exports: InlineField
- Titles: Click to edit
- Buttons and links: Save
- DROPDOWN `(unnamed)`: {o.label}

#### frontend/components/crm/LeadsTab.tsx  (304 lines)
- Exports: LeadsTab
- Headings on screen: Leads
- Input hints: Name * | Email | Mobile | Notes (optional)
- DROPDOWN `(unnamed)`: {STATUS_LABELS[s]}
- DROPDOWN `(unnamed)`: {s.replaceAll("_", " ")}  [generated from: LEAD_SOURCES]

#### frontend/components/crm/ListView.tsx  (588 lines)
- Exports: ListView
- Field/column/section labels: List view | New owner
- Buttons and links: Update view | Delete view | Save | Reassign owner
- Input hints: View name
- DROPDOWN `(unnamed)`: All records / {v.name}{v.is_default ? " (default)" : ""}  [generated from: views]
- DROPDOWN `(unnamed)`: {f.label}: all / {o.label}  [generated from: options]
- DROPDOWN `(unnamed)`: Unassigned / {o.name}  [generated from: owners]
- DROPDOWN `(unnamed)`: {n}  [generated from: PAGE_SIZES]
- LIST `PAGE_SIZES` = [10, 25, 50, 100]
- Uses components: AuthContext, DropdownClose

#### frontend/components/crm/NewContactForm.tsx  (71 lines)
- Exports: NewContactForm
- Buttons and links: Cancel
- DROPDOWN `(unnamed)`: Select… / {h.name}  [generated from: households]
- DROPDOWN `(unnamed)`: {r}  [generated from: RELATIONS]

#### frontend/components/crm/NewOpportunityForm.tsx  (141 lines)
- Exports: NewOpportunityForm
- Headings on screen: New opportunity
- Buttons and links: New opportunity | Cancel
- Input hints: e.g. Sharma family | e.g. Client signed the risk-acceptance form
- DROPDOWN `(unnamed)`: None / {h.name} / + Create new household…  [generated from: households]
- DROPDOWN `(unnamed)`: {p.label}  [generated from: PRODUCT_LINES]
- DROPDOWN `(unnamed)`: From the scheme&apos;s category / {k} · {v}
- Uses components: AuthContext

#### frontend/components/crm/OwnerAvatar.tsx  (53 lines)
- Exports: useOwners, initials, OwnerAvatar

#### frontend/components/crm/PathBar.tsx  (49 lines)
- Exports: PathBar

#### frontend/components/crm/PipelinesTab.tsx  (350 lines)
- Exports: PipelinesTab
- Headings on screen: Mark “{losing.title}” as lost
- Titles: Mark as lost
- Field/column/section labels: Reason (required)
- Buttons and links: Mark lost

#### frontend/components/crm/RecordPage.tsx  (346 lines)
- Exports: RecordPage
- Headings on screen: Details | Mark “{opp.title}” as lost | Contacts
- Field/column/section labels: Reason (required)
- Buttons and links: Convert | Open household | Mark lost

#### frontend/components/crm/RecordShell.tsx  (100 lines)
- Exports: card, muted, btn, Layout, Skeleton, OwnerField, useRecord
- Uses components: Breadcrumb, AuthContext

#### frontend/components/crm/RelatedLists.tsx  (92 lines)
- Exports: RelatedLists
- Headings on screen: Mandates ({mandates.length}) | KYC ({kyc.length}) | Consents ({consents.length})

#### frontend/components/crm/SuitabilityPanel.tsx  (101 lines)
- Exports: SuitabilityPanel
- Headings on screen: Risk profile | Risk questionnaire
- Buttons and links: Cancel

#### frontend/components/crm/Timeline.tsx  (186 lines)
- Exports: Timeline
- Input hints: Details (optional)

#### frontend/components/crm/tabs.ts  (30 lines)
- Exports: CRM_TABS, resolveTab, tabHref
- LIST `CRM_TABS` = [ ["home", "Home"], ["households", "Households"], ["contacts", "Contacts"], ["chats", "Chats"], ["leads", "Leads"], ["opportunities", "Opportunities"], ["activities", "Tasks"], ["deadlines", "Deadlines"], ["import", "Import"], ]

#### frontend/components/crm/ui.ts  (28 lines)
- Exports: cardCls, mutedCls, inputCls, btnCls, ghostBtnCls, errCls, headCls, thCls, tdCls, rupees, toPaise, tierTone

#### frontend/components/crm/useCanWrite.ts  (9 lines)
- Exports: useCanWrite
- Uses components: AuthContext

#### frontend/components/fund/FundExtras.tsx  (171 lines)
- Exports: ReturnsCalculator, PeerTable, AssetAllocation, SectorAllocation, HoldingsTable
- Field/column/section labels: Fund | Sharpe 3Y | Company | Sector | Weight

#### frontend/components/fund/FundTabs.tsx  (84 lines)
- Exports: FundTabs

#### frontend/components/landing/Hero.tsx  (224 lines)
- Exports: Hero
- Buttons and links: Explore tools

#### frontend/components/landing/Sections.tsx  (286 lines)
- Exports: FeatureStrip, GoalCards, RiskAndFunds, DashboardPreview
- Headings on screen: Know Your Risk Profile | Discover the Right Funds | Your Complete Financial Plan
- Buttons and links: Compare funds →

#### frontend/components/landing/motion.tsx  (89 lines)
- Exports: MotionRoot, Reveal, Stagger, StaggerItem, CountUp

#### frontend/components/operations/CalcCharts.tsx  (105 lines)
- Exports: CountUp, CalcCharts

#### frontend/components/operations/CalcClient.tsx  (106 lines)
- Exports: saveCalc, loadSaved, ClientPicker
- Buttons and links: Change | Cancel
- Input hints: Search customers by name, mobile, email | Full name | Mobile (optional) | Email (optional)
- Uses components: DropdownClose

#### frontend/components/operations/ClientReport.tsx  (827 lines)
- Exports: PREVIEW_KEY, call, ClientReport
- Headings on screen: Client report — monthly portfolio valuation | Factsheet highlights — {f.source} | Saved client reports for this client
- Field/column/section labels: Fund | Period | Your return | Indices beaten
- Input hints: PDF password (if encrypted CAS) | Auto | e.g. Jan-20 – Oct-26

#### frontend/components/operations/PaperworkReport.tsx  (676 lines)
- Exports: PaperworkReport
- Headings on screen: Paperwork Processing — monthly client report | PORTFOLIO XIRR | COMPLETE PORTFOLIO | Factsheet highlights — {f.source} | Email this report to the client? | Past monthly reports for this client
- Field/column/section labels: Client / Household | IRR %
- Buttons and links: Start with empty buckets
- Input hints: e.g. Satish Nandlal Vora | Optional | Optional — needed only if email is ticked | e.g. 1-09-2026 | e.g. 30 Apr 2020
- DROPDOWN `ppClient`: Pick a client household / Custom client — enter details / {h.name}  [generated from: households]
- DROPDOWN `Month`: {m}  [generated from: MONTHS]

#### frontend/components/operations/PdfFormFiller.tsx  (445 lines)
- Exports: PdfFormFiller
- Headings on screen: Client details
- Buttons and links: Undo | Redo | Close | Delete selected | Cancel | Use it — then click the page
- DROPDOWN `(unnamed)`: {w.options.map((o) => {o.label}  [generated from: w.options]
- Calls API: /api/backoffice/operations/official-forms/pdf?url=${encodeURIComponent, /api/backoffice/operations/pdf-fill

#### frontend/components/operations/PortfolioReview.tsx  (866 lines)
- Exports: PortfolioReview
- Headings on screen: Portfolio review — your portfolio vs the market | Saved portfolio reviews for this client
- Field/column/section labels: Fund | Your return | Indices beaten
- Buttons and links: Add pasted funds | ✕
- Input hints: PDF password (if encrypted CAS) | e.g. Aditya Parchure | Start typing a fund name or scheme code, e.g. Parag Parikh Flexi Cap | (from Fund Horizon) | e.g. 36 | auto
- Calls API: /api/backoffice/portfolio-review/customers/${customerId}, /api/backoffice/search?q=${encodeURIComponent, /api/backoffice/portfolio-review/analyze, /api/backoffice/portfolio-review/parse, /api/backoffice/portfolio-review/pdf, /api/backoffice/portfolio-review/push, /api/backoffice/portfolio-review/${id}/pdf

#### frontend/components/operations/SignaturePad.tsx  (345 lines)
- Exports: SignaturePad
- Titles: Undo stroke | Clear signature
- Buttons and links: Undo | Clear
- Input hints: Type investor full name to sign...

#### frontend/components/operations/UpdatesFeed.tsx  (141 lines)
- Exports: nextDebit, UpdatesFeed
- Headings on screen: Recent updates | Upcoming SIPs · next 30 days
- Titles: New lead: ${l.name} | New household: ${h.name}

#### frontend/components/terminal/GlobalFooter.tsx  (59 lines)
- Exports: GlobalFooter
- Buttons and links: Knowledge base | Connect to Claude (MCP) | Reading the data
- Uses components: Logo

#### frontend/components/terminal/GlobalHeader.tsx  (99 lines)
- Exports: GlobalHeader
- Buttons and links: Terminal Overview | Tax Simulator | CAS Analysis | Scheme Master | Staff Sign In
- Uses components: Logo, AuthContext

#### frontend/components/terminal/SignedValue.tsx  (73 lines)
- Exports: SignedValue
- Titles: Data not available

#### frontend/components/terminal/ThemeContext.tsx  (68 lines)
- Exports: ThemeProvider, useTheme

#### frontend/components/valuation/ui.tsx  (60 lines)
- Exports: card, muted, blue, btn, btnPrimary, input, th, td, money, pct, num, dateFmt, monthFmt, Badge, Notice, Stat, Tabs

### PART G. FRONTEND LIBRARY (calculators, API clients, helpers)

#### frontend/lib/admin-api.ts  (250 lines)
Purpose: TODO(owner-compliance-review): this file contains user-facing copy.
- Functions: `readAdminKey()`; `saveAdminKey(key: string)`; `fetchAdminStats(key?: string)`; `fetchAdminHealth(key?: string)`; `fetchAdminPlans( limit = 50, offset = 0, search?: string, key?: string, )`; `fetchAdminPlan(id: string, key?: string)`; `deleteAdminPlan(id: string, key?: string)`; `fetchAdminCasSessions( limit = 50, offset = 0, key?: string, )`; `fetchAdminCasSession(id: string, key?: string)`; `fetchAdminSchemes( params: { search?: string; amc?: string; category?: string; plan?: string; sort_by?: str ...`; `fetchAdminConfig(key?: string)`; `triggerAdminRefresh( dryRun = false, key?: string, )`
- Types: AdminStats, AdminPlanSummary, AdminCasSummary, AdminSchemeRecord, AdminSchemesResponse, AdminConfigResponse, AdminHealthResponse

#### frontend/lib/api.ts  (426 lines)
- Functions: `resolveApiUrl(url: string)`; `getMetaServer()`; `getPlanServer(id: string, stepUp?: number)`; `getFundDetailServer(code: string)`; `getFundReferenceServer(code: string)`; `getFundQuartiles(code: string)`; `getFundPortfolio(code: string)`; `getFundPeers(code: string)`; `getFundAnalyticsServer(code: string)`; `compareFundsServer(codes: string[])`; `uploadCas( file: File, password: string, consent: boolean, targetBand?: string, )`; `askFundRag( query: string, filters?: { category?: string; plan?: string; amc?: string }, top_k = 4,  ...`; `explainPlan(planId?: string, planData?: Record<string, unknown>)`; `explainFund(schemeCode: string)`; `explainCas(casData: Record<string, unknown>)`
- Constants: API_URL, getMeta, getQuestionnaire, createPlan, getPlan, reportUrl, getPortalDashboard, patchPortalPlan, getPortalHealth, getPortalAnalytics, getFundDetail, getFundAnalytics, compareFunds, getTaxCatalog, getTaxInstrument, calcTax, explainTax, signupCustomer, loginCustomer, loginGuest, logoutCustomer, getMe, getMyPlans, getMyCrm, getMyMessages, sendMyMessage, getStaffChats, getStaffThread, sendStaffReply, startDownload, getAiPicks, saveAiPicks, previewAiPicks, backtestPicks, getMyFinance, addFinEntry, deleteFinEntry, askFinance, importStatement, getFinRates, getFinPrefs, setFinPrefs, getHousehold, checkAfford, getTaxView, shareFinance
- Types: FundQuartiles, ChatMessage, ChatThread, MyCrm, DownloadResult, AiFund, Backtest, AiPicks, FinKind, FinEntry, FinSummary, FinChanges, FinRates, FinPrefs

#### frontend/lib/apiGet.ts  (33 lines)
- Functions: `apiBlob(path: string, body: unknown)`

#### frontend/lib/backoffice-display.ts  (362 lines)
Purpose: Display helpers for PMS and AMFI backoffice tables. Null missing stay blank; real zeros are kept.
- Functions: `isMissingNumber(value: unknown)`; `normalizeApproach(raw?: string | null)`; `approachesMatch(rowValue: string | undefined, filterValue: string)`; `normalizeProviderName(raw?: string | null)`; `pmsCellReturnWarning( horizon: "1m" | "3m" | "6m" | "1y" | "3y" | "5y" | "si", value?: number | null, )`; `pmsReturnWarning(args: { return_1y_pct?: number; return_3y_cagr_pct?: number; return_5y_cagr_pct?: number; ...`; `sourceBenchmark(name?: string | null)`; `istYmd(from: Date = new Date()`; `previousBusinessDay(ymd: string)`; `isNavStale(navDate?: string | null, todayIst?: string)`; `classifyPlanOption(schemeName?: string | null, planRaw?: string | null, optionRaw?: string | null)`; `blankDash(value?: string | null)`; `getPmsMissingReturnReason( horizon: "1m" | "3m" | "6m" | "1y" | "3y" | "5y" | "si", strategy: { inception_date?: st ...`; `getMfMissingReason( metricKey: string, historyYears?: number | null, period?: string | number, )`
- Types: MissingReturnReason

#### frontend/lib/backoffice.ts  (2428 lines)
- Functions: `pmsInceptionYears(inception?: string, now = Date.now()`; `pmsTrackYears(item: { inception_date?: string; return_1y_pct?: number; return_3y_cagr_pct?: number }, n ...`; `evaluatePmsScreening( item: { inception_date?: string; return_1m_pct?: number; return_3m_pct?: number; return_ ...`; `mfScreenerParams(o: MfScreenerQuery)`; `screenPortfolioPdf(file: File, password = "")`; `resolvePortfolioHolding(payload: { code: string; raw_name: string; statement_value?: number | null; total_value?: ...`; `askAiAboutFund( code: string, weightPct: number | null | undefined, portfolio: { code: string; weight_pc ...`
- Constants: getPmsMatrix, uploadPmsDocument, FH_RECOMMENDED_IA_IDS, getFactsheets, getMutualFundPerformance, getMfManager, getOfficialForms, getMfManagerProfile, getMfNavPairCheck, getBackofficeOverview, getObservationSeries, searchEquities, getEquityBaskets, createEquityBasket, saveEquityBasket, saveEquityHolding, renameEquityBasket, deleteEquityBasket, getEquityQuotes, getEquityIndices, PMS_BENCHMARKS, getPmsManager, getPmsStrategies, getPmsProviders, getPmsAccountTracker, getMutualFundsTracker, getBackofficeCompare, getWatchlists, createWatchlist, deleteWatchlist, getDataHealth, refreshSource, importTemplateUrl, previewImport, commitImport, listStaffMembers, createStaffMember, updateStaffMember, deleteStaffMember, FILING_STATUSES, getFilings, setFilingStatus, getNews, getPmsStrategyDetail, getScreeningMetrics, runScreening, getScreeningFund, listScreeningPresets, saveScreeningPreset, deleteScreeningPreset, screeningExportUrl, getMfScreener, getFhMethodology, getNextWaveDetail, getMfExplain, getMfQuartileRanking, getMfQuartileAnnual, mfScreenerCsvUrl, getMfManagers, getMfResearchDetail, getMfPortfolioCoverage, getMfFundOverlap, listMfShortlist, addMfShortlist, removeMfShortlist, mfShortlistCsvUrl, mfRowToItem, mfDetailPath, getMfPeers, listMfWatchlists, createMfWatchlist, deleteMfWatchlist, setMfWatchlistFund, getFhComparison, getFhBreakdown, getFhHistory, getFhSnapshotAsOf, getFhThenNow, saveFhSnapshot, getFhOutcome, getAiConfig, getAiStatus, saveAiConfig, resetAiConfig, testAiProvider, setFhScoringMode, getTradeDesk, patchTradeConfig, getTradeUniverse, injectTradeBars, tradeScanDaily, tradeScanOrb, tradeEntry, tradePlan, tradeTimeMachine, tradeSize, tradeRisk, tradeTickets, tradeApprove, tradeFill, tradeFlatten, tradeReset, tradeNews
- Types: BackofficeEnvelope, MarketOverviewData, BriefingFreshness, SourceItem, SourceHealthData, CompareMetrics, ComparePayload, PmsStrategyItem, PmsMatrixItem, PmsAttributionResult, PmsUploadResult, PmsProviderItem, PmsPositionItem, PmsAccountTrackerData, MutualFundItem, FactsheetItem, FactsheetResult, MfPerformance, MfManagerInfo, MfManagedFund, MfNavPair, MutualFundsTrackerResult, NewsItem, WatchlistItem, ImportJobData, StaffMemberItem, StaffProvisionResponse, SeriesPoint, EquitySuggestion, EquityQuote, EquityHolding, EquityBasket, PmsBenchmarkData, PmsScreeningBreakdown, Filing, PmsHistoryRow, PmsStrategyDetail, MfScreeningRatioMeta, MfScreeningRow, ScreeningMetricsData, ScreeningFunnelCounts, ScreeningDropped, ScreeningRunData, ScreeningFundDetail, ScreeningPresetItem, MfScreenerRow, PortfolioHoldingCandidate, PortfolioHolding, PortfolioScreenSummary, PortfolioScreenResponse, MfScreenerGroup, MfScreenerFreshness, MfScreenerResult, MfScreenerQuery, MfExplainPart, MfExplain, FhComponent, FhFilter, FhExplain, FhMethodology, NwHistory, NwPeerRow, NwPeers, MfQuartileData, MfManagerDirectoryRow, MfManagersResult, MfCoManager, MfResearchV2Blocks, MfResearchDetail, MfPortfolioCoverage, MfFundOverlap, MfShortlistItem, MfWatchlist, AskAiResult, FhPeriodRow, FhRiskRow, FhComparison, FhBreakdownRow, FhHistory, FhThenNow, FhOutcome, FhOutcomeBlock, AiProvider, AiStat, AiStatus, AiConfig, TradeDeskData, TradeHit, TradeOrder, TradeRiskResult, TradeTicket
- LIST `FILING_STATUSES` = ["Downloaded", "Submitted to RTA", "Ack received"]

#### frontend/lib/brand.ts  (13 lines)
Purpose: Single source for Fund Horizon's brand facts (metadata, manifest, docs BRAND.md). Typeface is Google Sans only (CLAUDE.md).
- Constants: BRAND

#### frontend/lib/brands.ts  (134 lines)
Purpose: Original brand logos (insurers and fund houses), stored in public brands. Logos belong to their owners and are shown only to identify the company.
- Functions: `insurerLogoSrc(name: string)`; `amcLogoSrc(name: string)`; `normFirm(name: string)`; `pmsLogoSrc(name: string)`

#### frontend/lib/calcExport.ts  (339 lines)
Purpose: Branded client report: A4-proportioned canvases, saved as PNG (first page) or wrapped in a multi-page PDF. No dependencies. Text uses whatever family the page resolves (Google Sans), so exports match the site typeface. Parity rule: the PDF must carry everything the on-screen result shows — hero + metrics, notes, charts, assumptions, the "How it was calculated" steps, and the result table — in the  ...
- Functions: `renderReport(d: CardData)`; `renderCard(d: CardData)`; `pdfBlob(pages: HTMLCanvasElement | HTMLCanvasElement[])`; `download(b: Blob, name: string)`
- Constants: PALETTE, toBlob
- Types: CardData

#### frontend/lib/calcViz.ts  (78 lines)
Purpose: Chart data for each calculator, derived from its inputs and result. Pure; shared by the live charts and the PNG PDF export.
- Functions: `vizFor(id: string, v: Values, r: Outcome)`
- Types: Slice, Pt, Growth, Bars, Viz

#### frontend/lib/calculators-more.ts  (303 lines)
Purpose: More backoffice calculators, reverse-engineered from the advisor tool's calculator suite and checked against its outputs (frontend scripts calc-stress.ts replays recorded originals plus edge cases). Pure functions only. Conventions (the original's): SIP goal NPS NPS-style schemes invest at the START of each month and the monthly rate is the effective one, (1 + annual rate)^(1 12) - 1. Lump sums an ...
- Functions: `assetAllocation(risk: number, horizon: number, midSmall: boolean)`
- Constants: monthlyRate, sipDue, CII, PPF_RATE, MORE

#### frontend/lib/calculators.ts  (339 lines)
Purpose: Backoffice calculators. Pure functions only; the UI in app backoffice operations calculators renders them. Conventions (calibrated to PrimeInvestor's published examples, see docs on each calculator): - SIPs invest at month-end, monthly rate = annual rate 12 (education example: 10L, 5y, 6%, 12% -> 16,386 month). - Lump sums and goal inflation maths compound annually (CAGR 2x in 5y = 14.87%; term co ...
- Functions: `validate(fields: Field[], v: Partial<Record<string, number>>)`; `pmsFees(p: { invest: number; fixedPct: number; perfPct: number; hurdlePct: number; otherPct: numb ...`; `calculate(c: Calculator, raw: Partial<Record<string, number>>)`
- Constants: sipFactor, PMS_MAX_YEARS, CALCULATORS, CATEGORIES
- Types: Values, Field, Metric, Table, Outcome, Failure, Result, Preset, Calculator, Category, PmsYear
- LIST `CATEGORIES` = ["SIP & investing", "Goal planning", "Withdrawals", "Returns & allocation", "Loans & deposits", "Tax", "Planning", "PMS", "Protection"]

#### frontend/lib/compare-selection.ts  (132 lines)
- Functions: `pmsCompareId(item: { ia_id?: string; provider_name: string; strategy_name: string })`; `mfCompareId(item: { scheme_code: string })`; `useCompareSelection(kind: CompareKind)`

#### frontend/lib/crmApi.ts  (430 lines)
Purpose: TODO(owner-compliance-review): this file contains user-facing copy.
- Functions: `withListLimit(path: string)`
- Constants: PRODUCT_LINES, LEAD_STATUSES, ACTIVITY_KINDS, fetchHouseholds, createHousehold, fetchHouseholdDetail, patchHousehold, addHouseholdMember, fetchLeads, createLead, patchLead, fetchLead, fetchOpportunity, fetchCase, convertLead, fetchOpportunities, createOpportunity, patchOpportunity, fetchPipeline, fetchActivities, createActivity, patchActivity, fetchCases, createCase, patchCase, fetchDashboard, fetchRenewals, fetchMaturities, generateRenewalTasks, importClients, fetchNewCounts
- Types: ProductLine, LeadStatus, ActivityKind, Household, HouseholdMember, Opportunity, Activity, CrmCase, HouseholdDetail, Lead, ConvertResult, PipelineStage, PipelineSummary, CrmDashboard, RenewalItem, MaturityItem, ImportRow, ImportResult
- LIST `LEAD_STATUSES` = ["new", "contacted", "qualified", "converted", "lost"]

#### frontend/lib/crmEmail.ts  (68 lines)
Purpose: Email clients from the backoffice (POST api crm email, multipart: attachments allowed).
- Functions: `sendClientEmail(customerIds: string[], subject: string, message: string, files: File[], extras: EmailExtr ...`; `fetchOutbox(offset: number, limit = 50)`; `extractEmailFields(file: File)`
- Constants: CUSTOM, isEmail, EMAIL_ACCEPT, EMAIL_MAX_BYTES, AUTOFILL_MAX_BYTES, EMAIL_TEMPLATES
- Types: EmailResult, EmailOutcome, EmailExtras, OutboxRow, EmailSuggestion

#### frontend/lib/crmListApi.ts  (152 lines)
Purpose: Typed helpers for the CRM Phase 2 endpoints: server-paged lists, saved views, owners, search, duplicates, timelines, bulk reassign and CSV export. Cookie auth, same as . crmApi.
- Functions: `downloadCsv(entity: ListEntity, params: Omit<PageParams, "limit" | "offset">, format: "csv" | "xlsx"  ...`
- Constants: fetchOwners, fetchViews, createView, patchView, deleteView, bulkReassign, bulkDeleteRecords, bulkDeleteLeads, searchCrm, checkDuplicates, fetchTimeline
- Types: ListEntity, Owner, SavedView, DuplicateMatch, SearchResult, TimelineItem, PageParams, PageResult

#### frontend/lib/crmPhase3Api.ts  (273 lines)
Purpose: Typed helpers for the CRM Phase 3 endpoints (contacts, holdings AUM, SIPs, commissions, suitability, campaigns, teams).
- Constants: TAX_STATUSES, RELATIONS, FATCA_CRS, TIERS, RISKOMETER_LABELS, fetchContact, createContact, patchContact, fetchContactGaps, fetchHouseholdAum, fetchContactHoldings, importHoldings, createHolding, deleteHolding, uploadHoldingsFile, fetchSips, createSip, patchSip, bounceSip, fetchSipBook, fetchSipAlerts, generateSipAlerts, importCommissions, fetchCommissionSummary, fetchQuestionnaire, assessSuitability, fetchSuitabilityStatus, checkSuitability, fetchCampaigns, fetchCampaign, createCampaign, patchCampaign, previewCampaign, populateCampaign, setMemberStatus, fetchTeams, setTeamLead
- Types: ContactDetail, Holding, AumPayload, ImportResult, Sip, SipAlert, CommissionSummary, Assessment, Questionnaire, SuitabilityCheck, Segment, Campaign, HoldingInput
- LIST `TAX_STATUSES` = ["resident", "nri", "oci"]

#### frontend/lib/crmProductsApi.ts  (440 lines)
Purpose: TODO(owner-compliance-review): this file contains user-facing copy. W4-owned fetch helpers for CRM product compliance endpoints (policies, FDs, PMS, KYC, mandates, consents, suitability, disclosures) plus the W4-local opportunity pipeline activity case helpers used by the pipeline, agenda, and case tabs. No cross-worker imports: only . api is reused.
- Functions: `formatRupeesFromPaise(paise: number | null | undefined)`; `stageLabel(stage: string)`
- Constants: PRODUCT_LINES, STAGES_BY_LINE, CLOSED_STAGES, isClosedStage, CONSENT_PURPOSES, getPolicies, createPolicy, patchPolicy, getFds, createFd, patchFd, getPmsAccounts, createPmsAccount, patchPmsAccount, getKyc, upsertKyc, getMandates, createMandate, patchMandate, getConsents, upsertConsent, getSuitability, createSuitability, getDisclosures, createDisclosure, getOpportunities, patchOpportunity, getPipeline, getActivities, createActivity, patchActivity, getCases, createCase, patchCase
- Types: ProductLine, InsurancePolicy, FixedDeposit, PmsAccount, KycRecord, Mandate, Consent, SuitabilityRecord, DisclosureLog, Opportunity, PipelineStageStat, PipelineSummary, ActivityKind, Activity, CaseStatus, CrmCase

#### frontend/lib/crmReportsApi.ts  (33 lines)
Purpose: Phase 4 dashboard payload. Every widget carries `link` = the CRM tab + list filters that reproduce its number.
- Functions: `linkHref(link: WidgetLink)`
- Constants: fetchReportsDashboard
- Types: WidgetLink, Dashboard

#### frontend/lib/crmSchemas.ts  (77 lines)
Purpose: Client-side validation for CRM forms. Mirrors the backend rules (app api crm_core.py) so users see the problem before submitting; the server remains the source of truth.
- Functions: `todayIst(now: Date = new Date()`; `pastDueWarning(due: string | undefined | null)`
- Constants: emailSchema, mobileSchema, PAN_RE, panSchema, leadSchema, taskSchema, caseSchema, lostSchema

#### frontend/lib/crossword.ts  (113 lines)
Purpose: Basic financial-literacy crosswords. 20 fixed puzzles, built deterministically from a seed (puzzle id).
- Functions: `buildPuzzle(id: number)`
- Constants: PUZZLE_COUNT, WORDS_PER_PUZZLE
- Types: Placed, Puzzle

#### frontend/lib/draft.ts  (279 lines)
Purpose: TODO(owner-compliance-review): this file contains user-facing copy.
- Functions: `retirementHorizonYears(age: number, retirementAge: number)`; `syncRetirementYears(d: Draft)`; `isHugeTarget(amount: number)`; `draftHasHugeTarget(d: Draft)`; `stripMoneyFromDraft(d: Draft)`; `readStoredWizard(raw: string | null)`; `writeStoredWizard(draft: Draft, step: number)`; `toTaxProfile(t: TaxDraft)`; `toRequest(d: Draft)`; `validateAbout(d: Draft)`; `validateFinances(d: Draft)`; `validateGoals(d: Draft)`; `validateTax(d: Draft)`; `employmentLabel(value: Draft["employment_type"])`
- Constants: GOAL_TYPES, EMPLOYMENT, HUGE_TARGET_TODAY, DRAFT_STORAGE_KEY, DRAFT_STORAGE_LEGACY_KEY, emptyGoal, emptyTax, BRACKETS, emptyDraft
- Types: GoalDraft, TaxDraft, Draft, Errors
- LIST `GOAL_TYPES` = [ { value: "retirement", label: "Retirement", preset: "Retirement" }, { value: "child_education", label: "Child education", preset: "Child education" }, { value: "child_marriage", label: "Child marriage", preset: "Child marriage" }, { value: "home", label: "Home", preset: "Home" }, { value: "vehicle", label: "Vehicle", preset: "Vehicle" }, { value: "travel", label: "Travel", preset: "Travel" }, { value: "emergency", label: "Emergency corpus", preset: "Emergency corpus" }, { value: "custom", label: "Other", preset: "" }, ]

#### frontend/lib/drawdown.ts  (71 lines)
- Functions: `computeDrawdownEpisodes(navs: FundNavPoint[])`

#### frontend/lib/format.ts  (48 lines)
Purpose: TODO(owner-compliance-review): this file contains user-facing copy.
- Functions: `inr(v: number | null | undefined)`; `shortInr(v: number | null | undefined)`; `pct(v: number | null | undefined, digits = 1)`
- Constants: CATEGORY_LABELS, ASSET_CLASS_LABELS, STATUS_LABELS

#### frontend/lib/hrmsApi.ts  (477 lines)
- Functions: `fetchHrmsStats()`; `fetchEmployees(params?: { department?: string; status?: string; q?: string; })`; `createEmployee(data: Partial<Employee>)`; `updateEmployee(id: string, data: Partial<Employee>)`; `deleteEmployee(id: string)`; `fetchLetterTemplates()`; `fetchLetters(params?: { letter_type?: string; employee_id?: string; })`; `generateLetter(payload: { employee_id?: string; letter_type: string; title: string; placeholders: Record ...`; `getLetterPdfUrl(letterId: string)`; `fetchPayrollRuns()`; `createPayrollRun(month: number, year: number)`; `fetchPayslips(params?: { run_id?: string; month?: number; year?: number; employee_id?: string; })`; `getPayslipPdfUrl(slipId: string)`; `dispatchPayslip(slipId: string)`; `dispatchAllPayslips(runId: string)`; `fetchAttendance(params?: { date?: string; month?: string; employee_id?: string; })`; `punchAttendance(payload: { employee_id: string; date: string; status: string; punch_in?: string; punch_ou ...`; `markBulkAttendance(dateStr: string, status = "present")`; `fetchLeaves(params?: { status?: string; employee_id?: string; })`; `submitLeave(payload: { employee_id: string; leave_type: string; start_date: string; end_date: string; ...`; `updateLeaveStatus( leaveId: string, status: "approved" | "rejected" )`; `formatInr(val: number | null | undefined)`; `fetchIdCards(params?: { status?: string; employee_id?: string; })`; `issueIdCard(payload: { employee_id: string; blood_group?: string; emergency_contact?: string; validit ...`; `bulkIssueIdCards()`; `dispatchIdCard( cardId: string, payload: { tracking_number?: string; notes?: string } )`; `bulkDispatchIdCards( cardIds: string[], notes?: string )`; `getIdCardPdfUrl(cardId: string, layout: "cr80" | "a4_sheet" = "cr80")`; `fetchPublicVerification(code: string)`
- Types: SalaryBreakdown, Employee, LetterTemplate, LetterRecord, PayrollRun, Payslip, AttendanceRecord, LeaveRecord, HrmsStats, IdCardRecord, PublicCredentialVerification

#### frontend/lib/mcp.ts  (39 lines)
- Functions: `downloadConnector(days = 90)`
- Constants: MCP_URL, listMcpTokens, createMcpToken, revokeMcpToken
- Types: McpToken

#### frontend/lib/metrics/registry.ts  (1396 lines)
- Constants: METRICS
- Types: Direction, MetricDef

#### frontend/lib/metrics/sources.ts  (20 lines)
- Constants: SOURCES
- Types: SourceDef, SourceKey

#### frontend/lib/officialForms.ts  (11 lines)
Purpose: Official CAMS KFintech (Karvy) Stallion forms. The catalogue lives in data official_forms.json on the API (also read by universal search), so a form added there shows up here and in search with no frontend change.
- Types: OfficialForm

#### frontend/lib/operations.ts  (44 lines)
Purpose: Operations page: the jobs people actually do, mapped onto the official forms catalogue (no forms are invented here).
- Functions: `jobForms(job: Job, forms: OfficialForm[])`
- Constants: JOBS, isReference, domain
- Types: Job

#### frontend/lib/pagination.ts  (2 lines)
Purpose: Every paginated table loads this many rows by default. Use it for any new table (see CLAUDE.md).
- Constants: DEFAULT_PAGE_SIZE

#### frontend/lib/pms-managers.ts  (279 lines)
Purpose: Fund-manager profiles for the PMS backoffice. Bio fields are compiled from free public sources (firm team pages, APMI disclosures, reputable news interviews). Any field that could not be verified is recorded as "Not publicly disclosed" — never guessed. Strategy-level figures (AUM, returns) always come from the live PMS dataset, not from this file.
- Functions: `normalizeManagerName(raw: string)`; `findManagerProfile(principalOfficer: string | undefined | null)`; `managerSlug(name: string)`
- Constants: PMS_MANAGERS
- Types: PmsManagerCareerEntry, PmsManagerSource, PmsManagerProfile, PmsStrategyLike

#### frontend/lib/profiling.ts  (448 lines)
- Functions: `getBandForScore(score: number)`; `computeClientProfileLocally( c: ClientCapacityInputs, answers: Record<string, number> )`
- Constants: QUESTIONNAIRE_QUESTIONS, MISMATCH_THRESHOLD_POINTS, BANDS, BLANK_CLIENT, PROFILING_PRESETS
- Types: ClientCapacityInputs, FactorScore, RiskProfileResult
- LIST `PROFILING_PRESETS` = [ { name: "Young Tech Professional", icon: "⚡", desc: "Age 28, tech employee, high savings rate, strong risk appetite", client: { firstName: "Arjun", age: 28, employmentType: "salaried_private", dependents: 0, monthlyIncome: 220000, monthlyExpenses: 65000, monthlyEmi: 0, liquidAssets: 600000, investments: 1400000, liabilities: 0, termCover: 25000000, healthCover: 1500000, retirementAge: 60, }, answers: { q1: 3, q2: 4, q3: 3, q4: 3, q5: 3, q6: 3, q7: 3, q8: 3, q9: 4, q10: 3 }, }, { name: "Balanced Family Wealth", icon: "⚖️", desc: "Age 42, 2 school-going children, home loan EMI, balanced objectives", client: { firstName: "Vikram & Neha", age:  ...

#### frontend/lib/recommended.ts  (218 lines)
- Functions: `initRecommended()`; `getRecommendedMfMap()`; `getRecommendedPmsMap()`; `isMfRecommended(code?: unknown)`; `isPmsRecommended(iaId?: unknown)`; `setRecommendedItem( kind: "mf" | "pms", id: string, recommended: boolean, name = "" )`; `useRecommended()`
- Constants: DEFAULT_MF_RECOMMENDED, DEFAULT_PMS_RECOMMENDED

#### frontend/lib/serviceDesk.ts  (48 lines)
- Constants: CATEGORIES, STATUSES, listQueries, createQuery, setQueryStatus, reportTracker, dmy
- Types: Category, Status, ServiceQuery, ReportTracker
- LIST `CATEGORIES` = [ { id: "operational", label: "Operational" }, { id: "recommendation", label: "Recommendation or investment" }, { id: "other", label: "Other" }, ]
- LIST `STATUSES` = [ { id: "incoming", label: "Incoming" }, { id: "in_progress", label: "In progress" }, { id: "completed", label: "Completed" }, ]

#### frontend/lib/site.ts  (7 lines)
Purpose: Public web origin for sitemap, robots, and Open Graph.
- Functions: `siteUrl()`
- Constants: DEFAULT_SITE_URL

#### frontend/lib/terminal-format.ts  (98 lines)
Purpose: Terminal formatting utilities for Fund Horizon. Strictly implements IST timestamps, em-dash missing values, and signed value conventions.
- Functions: `formatISTDateTime(dateInput?: string | number | Date | null)`; `formatISTDate(dateInput?: string | number | Date | null)`; `formatNumber( val?: number | null, decimals: number = 2, options?: { fallback?: string; prefix?: strin ...`; `formatCurrencyPaiseToINR( paise?: number | null, options?: { showCrore?: boolean; decimals?: number } )`; `formatCrore( crore?: number | null, decimals: number = 2 )`; `formatPercent( val?: number | null, decimals: number = 2, includeSign: boolean = false )`; `formatBps( bps?: number | null, decimals: number = 1, includeSign: boolean = true )`

#### frontend/lib/types.ts  (692 lines)
- Types: EmploymentType, GoalType, ClientInput, TaxMode, RegimeChoice, TaxProfileInput, TaxSwitches, GoalInput, PlanRequest, Questionnaire, Disclosures, Meta, Factor, Profile, FundPick, InsurancePlanEntry, InsuranceBlock, InsuranceSuggestions, FanPoint, Levers, GoalPlan, TaxTag, TaxNudge, RegimeResult, RegimeComparison, TaxSection, CatalogInstrument, CatalogResponse, TaxCalcResult, Plan, FundNavPoint, FundDetail, MfRefRow, FundReference, RollingStats, DrawdownEpisode, DrawdownDuration, FundAnalytics, CompareFundItem, CorrelationMatrix, CompareResponse, CasHoldingItem, CasFolioItem, CasBandComparisonRow, CasAnalysisResult, RagSourceItem, RagAnswerResult, ExplainResponse, PortalGoal, PortalNextStep, PortalAlert, PortalAllocation, PortalDashboard, PortalHealthScore, PortalImprovement, PortalHealth, PortalAnalytics, PortalPlanPatch, Customer, SignupCustomerBody, LoginCustomerBody, MyPlan, FundPortfolio, FundPeers

#### frontend/lib/universalSearch.ts  (25 lines)
- Constants: fetchSearchScopes, universalSearch
- Types: SearchHit, SearchScope

#### frontend/lib/valuationApi.ts  (97 lines)
- Functions: `parseFlows(text: string)`
- Constants: PROVIDER_LABEL, listBatches, createBatch, uploadFiles, getPreview, processBatch, setProvider, removeFile, getRecon, validateBatch, resolveCheck, attestFlows, getConsolidated, approveBatch, generateReport, getHistory, emailReport, reportPackUrl, addFlows, reportDownloadUrl
- Types: Provider, Batch, Account, HoldingRow, FileRow, Preview, Check, Recon, Metric, Payload, ReportVersion, HistoryRow, FlowRow

#### frontend/lib/varsityCatalogue.ts  (38 lines)
Purpose: Zerodha Varsity catalogue, FOCUSED scope: 8 modules listed in full. Only module names, chapter titles, order and chapter URLs are stored. No chapter body text and no Zerodha descriptions are stored here. A chapter with url: null has no collected chapter link; the UI falls back to the module page (or the modules index). Introduction to Stock Markets now has its full 15-chapter list (collected 2026- ...
- Constants: VARSITY_MODULES_INDEX, VARSITY_MODULES, DEFERRED_MODULES, VARSITY_FOCUS_STATED_TOTAL
- Types: VarsityChapter, VarsityModule, DeferredModule

#### frontend/lib/varsityFoBackground.ts  (11 lines)
Purpose: F&O background chapter lists, used ONLY inside the Taxation section's F&O page as background reading. These are not hub modules: no mindmap, no illustration, no progress tracking. Titles only; no chapter URLs were collected for these modules, so each module button opens its module page on Zerodha where one is stored (Options Theory), otherwise the Varsity modules index (Futures Trading).
- Constants: FO_BACKGROUND
- Types: FoChapter

#### frontend/lib/varsityNotes.ts  (119 lines)
Purpose: FH-original notes for the Zerodha Varsity catalogue. Nothing here is copied from Zerodha: blurbs, topic labels and mapping notes are written for Fund Horizon staff in plain English. Topic chapter numbers refer to the stored chapter lists in varsityCatalogue.ts; a topic with chapter: null links to the module's chapter list (or, where no list is stored, to the module page). Words the repo compliance ...
- Constants: VARSITY_NOTES
- Types: VarsityTopic, VarsityNote

#### frontend/lib/xlsxFromTables.ts  (322 lines)
Purpose: Build a real Office Open XML .xlsx (ZIP) in the browser. No extra packages.
- Functions: `buildXlsx(sheets: Sheet[])`; `sheetsFromRoot(root: ParentNode)`; `xlsxFilename(path: string)`
- Types: Sheet

### PART H. AUTOMATION: GitHub Actions workflows (robots)

### .github/workflows/amc-managers-refresh.yml - Monthly AMC Managers Refresh
- Schedule (UTC cron): 0 3 1 * *
- Triggers: schedule, workflow_dispatch
- Jobs: schedule, workflow_dispatch, refresh
- Secrets used: none
- step: python -m pip install --upgrade pip
- step: PYTHONPATH=backend python backend/scripts/collect_amc_managers.py
- step: PYTHONPATH=backend python -c '
- step: git config user.name "fh-data-bot"

### .github/workflows/capture-ratio-refresh.yml - Monthly Capture Ratio Refresh
- Schedule (UTC cron): 0 4 8 * *
- Triggers: schedule
- Jobs: schedule, refresh
- Secrets used: none
- step: python -m pip install --upgrade pip
- step: python backend/scripts/build_capture_ratio.py
- step: git config user.name "fh-data-bot"

### .github/workflows/daily-refresh.yml - Daily Data Refresh
- Schedule (UTC cron): 30 18 * * 1-5
- Triggers: schedule, workflow_dispatch
- Jobs: schedule, workflow_dispatch, refresh
- Secrets used: DATABASE_URL
- step: description: 'Dry run mode (no database writes)'
- step: python -m pip install --upgrade pip
- step: pip install pandas numpy
- step: if [ "${{ inputs.dry_run }}" = "true" ]; then
- step: git config user.name "fh-data-bot"

### .github/workflows/deploy-api.yml - Deploy API (AWS)
- Schedule (UTC cron): none (push / manual only)
- Triggers: push, workflow_dispatch
- Jobs: push, workflow_dispatch, build, deploy
- Secrets used: AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, GITHUB_TOKEN
- step: echo "AWS secrets missing, so Actions did not build or deploy the API."
- step: a=$(aws ec2 describe-instances --filters "Name=tag:Name,Values=fund-horizon-api" "Name=instance-state-name,Values=running" --query 'Reservations[0].Instances[0] ...
- step: set -euo pipefail
- step: curl -sf https://api.fundhorizon.website/health
- step: d=$(curl -sf https://api.fundhorizon.website/health/core); echo "$d"

### .github/workflows/deploy-web.yml - Deploy web (Cloudflare)
- Schedule (UTC cron): none (push / manual only)
- Triggers: push, workflow_dispatch
- Jobs: push, workflow_dispatch, deploy
- Secrets used: CLOUDFLARE_ACCOUNT_ID, CLOUDFLARE_API_TOKEN
- step: working-directory: frontend
- step: npm ci
- step: npm run lint
- step: npx tsc --noEmit
- step: npm run cf:build
- step: npm run cf:deploy

### .github/workflows/factsheets-browser.yml - Factsheet Links (browser)
- Schedule (UTC cron): 30 2 * * *
- Triggers: schedule, workflow_dispatch
- Jobs: schedule, workflow_dispatch, scrape
- Secrets used: none
- step: python -m pip install --upgrade pip
- step: python backend/scripts/scrape_factsheets_browser.py
- step: git config user.name "fh-data-bot"

### .github/workflows/heavy-jobs.yml - Heavy Jobs (D1 / R2)
- Schedule (UTC cron): 0 2 * * *
- Triggers: schedule, workflow_dispatch
- Jobs: schedule, workflow_dispatch, run-heavy-job
- Secrets used: ADMIN_BOOTSTRAP_PASSWORD, CF_API_TOKEN, FH_SECRET_KEY, R2_ACCOUNT_ID, R2_BUCKET
- step: pip install --upgrade pip
- step: cd backend

### .github/workflows/holdings-refresh.yml - Monthly Holdings Refresh
- Schedule (UTC cron): 0 3 15 * *
- Triggers: schedule
- Jobs: schedule, refresh
- Secrets used: none
- step: pip install openpyxl xlrd pandas numpy requests
- step: python backend/scripts/ingest_holdings.py
- step: python backend/scripts/ingest_holdings_amc.py --all
- step: python backend/scripts/ingest_holdings_advisorkhoj.py
- step: git config user.name "fh-data-bot"

### .github/workflows/manager-profiles.yml - Fund Manager Profiles
- Schedule (UTC cron): 0 3 * * 0
- Triggers: schedule, workflow_dispatch
- Jobs: schedule, workflow_dispatch, refresh
- Secrets used: none
- step: python -m pip install --upgrade pip
- step: python backend/scripts/refresh_manager_profiles.py
- step: git config user.name "fh-data-bot"

### .github/workflows/tri-refresh.yml - TRI Refresh
- Schedule (UTC cron): 30 3 16 * *
- Triggers: schedule
- Jobs: schedule, refresh
- Secrets used: none
- step: pip install httpx
- step: python backend/scripts/refresh_tri.py --years 5
- step: git config user.name "fh-data-bot"

### PART I. SCRIPTS, DEPLOY AND BUILD FILES

- `scripts/audit_fund_managers.py` (310 lines) - Sanity check: verify fund manager data pulls line up across sources.
- `scripts/check-infotips.ts` (86 lines) - check-infotips.ts Scans all backoffice pages for InfoTip usages and validates all metric keys against METRICS registry.
- `scripts/gen_handover_reference.py` (403 lines) - Generate docs/HANDOVER_SYSTEM_REFERENCE_GENERATED.md: an exhaustive, code-derived inventory.
- `scripts/harvest_amc_forms.mjs` (82 lines) - Collect form-like document links from each AMC's own forms pages with a real browser (the pages render their lists with JavaScript). Output: data/amc_forms_raw.json, merged and link-checked by backend/scripts/build_official_forms.py. node scripts/harvest_amc_forms.mjs [amc-name ...]
- `scripts/refresh_data.py` (39 lines) - Copy local scheme metrics and month-end NAVs into Supabase.
- `scripts/sqlite_to_d1.sh` (15 lines) - (no header comment)
- `scripts/test_db_connection.py` (60 lines) - Verify DATABASE_URL in backend/.env. Does not create tables.
- `scripts/verify_production.mjs` (84 lines) - (no header comment)
- `scripts/verify_terminal.mjs` (97 lines) - (no header comment)
- `deploy/auto-deploy.sh` (4 lines) - Retired: the server no longer builds or polls. GitHub Actions (deploy-api.yml) builds the image and calls deploy/redeploy.sh. Kept as a stub so servers that still have the old timer installed do nothing until redeploy.sh removes it.
- `deploy/compose.internal.yml` (65 lines) - (no header comment)
- `deploy/install-auto-deploy.sh` (0 lines) - (no header comment)
- `deploy/nginx.internal.conf` (46 lines) - (no header comment)
- `deploy/redeploy.sh` (83 lines) - Zero-downtime API deploy of a PRE-BUILT image. GitHub Actions builds and pushes it to GHCR (deploy-api.yml); this server only pulls it, starts it beside the live one, waits until it is healthy, switches a small nginx proxy (reload, no dropped requests), then retires the old container. If the new image is unhealthy it is discarded and the old one keeps serving. Nothing is built or installed here. S ...
- `frontend/scripts/calc-stress.ts` (109 lines) - Stress test for every backoffice calculator: recorded outputs of the original advisor tool, invariants, boundaries and fuzzing. Run: npx tsx scripts/calc-stress.ts (exits non-zero on any failure)
- `frontend/scripts/check-copy.mjs` (37 lines) - Fails if banned compliance words appear in frontend source. Word-boundary, case-insensitive. Bare "suggested" / "recommend" are advice-tone; "recommendation" remains allowed. WS4 owns these surfaces and still has legacy "suggested" copy; they consume softened strings from /api/meta. CORE_BANNED still applies to them.
- `frontend/scripts/check-fonts.mjs` (98 lines) - Enforces the site-wide typeface rule: GOOGLE SANS ONLY. Fails (exit 1) if source introduces any other font. Allowed: the `--font-google-sans` variable, the "Google Sans" / "Google Sans Variable" family names, `inherit`, and the generic `sans-serif` fallback inside the single canonical stack. Everything else is rejected, including next/font imports, @font-face for other families, font-family/fontFa ...
- `frontend/scripts/check-pms-calc.mjs` (22 lines) - Self-check: the PMS fee engine reproduces the published fee illustration to the rupee. Run: node scripts/check-pms-calc.mjs Geojit published figures for this plan and inputs
- `frontend/scripts/copy-pdf-worker.mjs` (18 lines) - Copy the pdf.js worker into public/ so Next serves it as a static file. Bundling it through `new URL(..., import.meta.url)` makes webpack emit an ESM asset that Terser cannot parse ("'import' and 'export' cannot be used outside of module code"), which fails `next build`. Served from /pdf.worker.min.mjs the worker stays a module worker and is never minified.
- `backend/scripts/backfill_apmi_history.py` (38 lines) - Backfill past monthly APMI PMS snapshots so strategy history has more than one point.
- `backend/scripts/build_capture_ratio.py` (117 lines) - Crawl AdvisorKhoj's Market Capture Ratio tool and write data/fundhorizon_mf_rag_dataset/capture_ratio.json (keyed by AMFI scheme code).
- `backend/scripts/build_google_sans_ttf.py` (50 lines) - Rebuild the static Google Sans TTFs used by the PDF reports and matplotlib charts.
- `backend/scripts/build_official_forms.py` (196 lines) - Rebuild data/official_forms.json: official CAMS and KFintech (Karvy) forms.
- `backend/scripts/collect_amc_managers.py` (1189 lines) - Collect fund manager names and start dates directly from AMC public disclosures.
- `backend/scripts/fh_backtest.py` (233 lines) - Point-in-time backtest: FH Next Wave vs a replica of the traditional FH score vs plain return chasing.
- `backend/scripts/fh_next_wave_compare.py` (30 lines) - FH Next Wave vs FH score / FH Recommended on the live screener frame. Writes docs/FH_NEXT_WAVE_COMPARISON.md.
- `backend/scripts/fh_scoring_compare.py` (41 lines) - Side-by-side of FH scoring modes A and B on the live screener frame. Writes docs/FH_SCORING_COMPARISON.md.
- `backend/scripts/generate_docs.py` (288 lines) - Generate RAG markdown and JSON documents from existing dataset CSVs.
- `backend/scripts/ingest_holdings.py` (128 lines) - Monthly holdings ingest: AMC portfolio disclosures -> data/mf_holdings/.
- `backend/scripts/ingest_holdings_advisorkhoj.py` (104 lines) - Equity holdings from Advisorkhoj's common-stocks tool for funds no AMC file covered (blocked / JavaScript-only AMC sites).
- `backend/scripts/ingest_holdings_amc.py` (67 lines) - Ingest AMC monthly portfolio disclosures (found via Advisorkhoj's AMC pages) into data/mf_holdings/.
- `backend/scripts/migrate_factsheets_to_r2.py` (114 lines) - Migrate local factsheet archive files to Cloudflare R2 and vacuum SQLite.
- `backend/scripts/refresh_data.py` (135 lines) - Daily data-refresh orchestrator for Fund Horizon.
- `backend/scripts/refresh_manager_profiles.py` (117 lines) - Rebuild data/mf_manager_profiles.json from Groww fund pages.
- `backend/scripts/refresh_tri.py` (133 lines) - Scheduled TRI population for MF Research (see index_tri.py).
- `backend/scripts/scrape_factsheets_browser.py` (156 lines) - Collect factsheet links from publisher pages that only render in a real browser (Playwright / headless Chromium).
- `backend/scripts/test_db_connection.py` (48 lines) - Utility script to verify connection to Supabase or PostgreSQL.

### Makefile targets

- `make .PHONY`
- `make setup`
- `make dev`
- `make test`
- `make lint`
- `make capture`
- `make forms`

### npm scripts (frontend/package.json)

- `npm run dev` = `next dev`
- `npm run build` = `node scripts/check-fonts.mjs && next build`
- `npm run start` = `next start`
- `npm run lint` = `next lint && node scripts/check-fonts.mjs`
- `npm run lint:fonts` = `node scripts/check-fonts.mjs`
- `npm run prebuild` = `node scripts/copy-pdf-worker.mjs`
- `npm run predev` = `node scripts/copy-pdf-worker.mjs`
- `npm run cf:build` = `API_INTERNAL_URL=https://api.fundhorizon.website NEXT_PUBLIC_API_URL=https://api.fundhorizon.website CF_BUILD=1 opennextjs-cloudflare build --dangerouslyUseUnsupportedNextVersion`
- `npm run cf:deploy` = `opennextjs-cloudflare deploy`

### PART J. ENVIRONMENT VARIABLES AND SECRETS

Where each variable is read. Values are NOT stored here: see the password manager / `/home/ubuntu/fh.env` on the server / GitHub secrets / Cloudflare.

- `API_INTERNAL_URL` - read in: frontend/app/finance-desk-app/[[...path]]/route.ts, frontend/app/funds/compare/page.tsx, frontend/lib/api.ts, frontend/next.config.mjs
- `CF_BUILD` - read in: frontend/next.config.mjs
- `CF_WORKER` - read in: backend/app/db/__init__.py, backend/app/db/d1.py, backend/app/main.py, backend/src/entry.py
- `CRM_DELETE_CODE` - read in: backend/app/api/crm_extras.py
- `DATABASE_URL` - read in: backend/alembic/env.py, backend/app/api/crm_products.py, backend/app/backup.py, backend/app/db/__init__.py, backend/app/repo_crm_core.py, backend/app/repo_crm_products.py
- `EMAIL_FROM` - read in: backend/app/mailer.py
- `EMAIL_REPLY_TO` - read in: backend/app/mailer.py
- `EMAIL_UNSUB_SECRET` - read in: backend/app/api/crm_core.py
- `FD_PASS` - read in: frontend/app/finance-desk-app/[[...path]]/route.ts
- `FD_USER` - read in: frontend/app/finance-desk-app/[[...path]]/route.ts
- `FH_ADMIN_BOOTSTRAP_PASSWORD` - read in: backend/app/cli/bootstrap_admin.py
- `FH_ADMIN_KEY` - read in: backend/app/api/admin.py
- `FH_ADMIN_OPEN` - read in: backend/app/api/admin.py
- `FH_ALLOW_ASSUMPTION_OVERRIDES` - read in: backend/app/api/routes.py, backend/tests/test_api.py
- `FH_AUDIT_DB` - read in: scripts/audit_fund_managers.py
- `FH_BACKUP_KEEP` - read in: backend/app/backup.py
- `FH_CHROMA_DIR` - read in: backend/app/rag/store.py, backend/tests/conftest.py
- `FH_COBALT_URL` - read in: backend/app/api/download.py
- `FH_COOKIE_SECURE` - read in: backend/app/api/auth.py
- `FH_CORS_ORIGINS` - read in: backend/app/api/admin.py, backend/app/api/auth.py, backend/app/main.py, backend/app/worker_app.py
- `FH_DATA_DIR` - read in: backend/app/data/loader.py, scripts/refresh_data.py
- `FH_DB_PATH` - read in: backend/alembic/env.py, backend/app/db/__init__.py, backend/app/db/sqlite.py, backend/app/hrms_db.py, backend/tests/conftest.py, backend/tests/test_api.py
- `FH_FACTSHEET_DIR` - read in: backend/app/backoffice/collectors.py
- `FH_GUEST_LOGIN` - read in: backend/app/api/auth.py
- `FH_INTERNAL_ONLY` - read in: backend/app/api/auth.py
- `FH_MCP_URL` - read in: backend/app/mcp_oauth.py, backend/app/mcp_server.py
- `FH_MOCK_LLM_RESPONSE` - read in: backend/app/ai/client.py, backend/app/ai/control.py
- `FH_OPENAI_EFFORT` - read in: backend/app/ai/control.py
- `FH_OPENAI_MODEL` - read in: backend/app/ai/control.py
- `FH_PLAN_TTL_DAYS` - read in: backend/app/db/sqlite.py
- `FH_RATE_LIMIT` - read in: backend/tests/test_api.py, backend/tests/test_tax_api.py
- `FH_REAL_STATEMENTS` - read in: backend/tests/test_valuation_real_statements.py
- `FH_SCRAPE_WHITEOAK` - read in: backend/scripts/scrape_factsheets_browser.py
- `FH_TRADE_LIVE` - read in: backend/app/backoffice/trade/yahoo.py
- `FH_VAL_ALLOW_DROP` - read in: backend/alembic/versions/0013_monthly_valuation.py
- `FH_VAL_STORE` - read in: backend/app/backoffice/valuation/config.py
- `FRED_API_KEY` - read in: backend/app/backoffice/collectors.py, backend/app/backoffice/db.py, backend/app/backoffice/providers/fred.py
- `NEXT_PUBLIC_API_URL` - read in: frontend/app/funds/compare/page.tsx, frontend/components/admin/account-api.ts, frontend/lib/api.ts, frontend/lib/recommended.ts, frontend/next.config.mjs
- `NEXT_PUBLIC_SITE_URL` - read in: frontend/lib/site.ts
- `NODE_ENV` - read in: frontend/components/InfoTip.tsx, frontend/next.config.mjs
- `OPENAI_API_KEY` - read in: backend/app/ai/client.py
- `PUBLIC_API_URL` - read in: backend/app/api/crm_core.py
- `R2_ACCESS_KEY_ID` - read in: backend/app/storage/r2.py
- `R2_ACCOUNT_ID` - read in: backend/app/storage/r2.py
- `R2_BUCKET` - read in: backend/app/storage/r2.py
- `R2_PUBLIC_BASE_URL` - read in: backend/app/storage/r2.py
- `R2_SECRET_ACCESS_KEY` - read in: backend/app/storage/r2.py
- `RAILWAY_ENVIRONMENT` - read in: backend/app/backup.py, backend/app/rag/store.py
- `RAILWAY_VOLUME_MOUNT_PATH` - read in: backend/app/backup.py
- `RESEND_API_KEY` - read in: backend/app/api/crm_core.py, backend/app/mailer.py
- `WORKERS_RUNTIME` - read in: backend/app/db/__init__.py, backend/app/db/d1.py, backend/app/main.py, backend/src/entry.py

### PART K. TESTS (what is protected)

- `backend/tests/__init__.py` - 0 tests: 
- `backend/tests/conftest.py` - 0 tests: 
- `backend/tests/make_golden.py` - 0 tests: 
- `backend/tests/test_admin.py` - 11 tests: test_admin_health; test_admin_stats; test_admin_plans_crud; test_admin_cas_sessions; test_admin_schemes; test_admin_config; test_admin_refresh_dry_run; test_admin_api_key_auth; test_admin_fails_closed_without_key; test_admin_open_flag_is_explicit_opt_in; test_admin_key_wins_over_open_flag
- `backend/tests/test_advisorkhoj_quartile.py` - 3 tests: test_parse_quartile_table; test_fetched_at_preserved_on_cache_hit_and_refreshed_after_expiry; test_annual_uses_annual_path_without_period
- `backend/tests/test_ai.py` - 9 tests: test_guardrail_number_consistency; test_guardrail_banned_wording; test_guardrail_pii_scrubbing; test_statutory_disclosure_appended; test_explain_plan_deterministic_fallback; test_explain_plan_mocked_llm_valid; test_explain_plan_mocked_llm_rejected_by_guardrail; test_api_explain_endpoints; test_explain_plan_real_result_shape_uses_capacity_score_not_band
- `backend/tests/test_ai_control.py` - 8 tests: test_defaults_and_primary_then_fallback_order; test_saved_order_applies_to_next_call_and_disabled_is_skipped; test_retries_transient_errors_but_not_auth_errors; test_circuit_breaker_skips_dead_provider_until_cooldown_ends; test_missing_key_is_reported_not_silent; test_validation_rejects_bad_input_and_never_stores_secrets; test_explain_cache_ignores_failures_and_respects_settings_version; test_api_roundtrip_admin_only_and_probe
- `backend/tests/test_ai_picks.py` - 8 tests: test_ai_answer_is_used_when_valid; test_bad_answer_falls_back_to_rule; test_edit_validation; test_preview_needs_staff_login; test_risk_profile_pdf_lists_fund_picks; test_backtest_daily_extends_to_oldest_fund_and_falls_back_to_monthly; test_risk_pdf_shows_question_text_and_100_scale; test_risk_pdf_always_carries_signature_stamp
- `backend/tests/test_allocation.py` - 7 tests: test_rows_sum_to_100; test_short_goals_never_have_equity_or_gold; test_equity_cap_boundaries; test_band_equity_matches_config_at_long_horizon; test_equity_cut_by_horizon_and_freed_to_debt_liquid; test_weighted_allocation_is_weighted_average; test_equity_split_matches_config
- `backend/tests/test_analytics.py` - 19 tests: test_trailing_return_and_cagr; test_rolling_return_stats_matches_dataset_csv; test_sip_xirr_positive_growth; test_volatility_sharpe_sortino; test_max_drawdown_and_duration; test_capture_ratios; test_correlation_matrix_and_overlap; test_pyportfolioopt_weights; test_montecarlo_bootstrap_mode; test_api_fund_analytics; test_api_funds_compare; test_api_category_ranking; test_nav_at_and_trailing_edge_cases; test_rolling_and_risk_edge_cases; test_sip_xirr_cash_flows_and_failures; test_capture_accepts_category_median_returns; test_correlation_and_optimize_edge_cases; test_live_debt_fund_capture_is_san ...
- `backend/tests/test_api.py` - 20 tests: test_health_and_meta; test_questionnaire; test_happy_path_create_and_fetch; test_recompute_with_step_up_changes_sip; test_unknown_plan_404; test_validation_errors_are_readable_422; test_missing_and_invalid_answers_422; test_assumption_overrides_apply; test_assumption_overrides_rejected_when_disabled; test_delete_plan; test_expired_plan_is_gone; test_head_healthz; test_rate_limit_plan_post_and_step_up_get; test_fund_detail; test_no_nan_in_json; test_cors_header; test_security_headers; test_docs_off_by_default; test_docs_enabled_toggle; test_fund_detail_direct_and_ineligible
- `backend/tests/test_attribution.py` - 2 tests: test_brinson_fachler_reconciliation; test_portfolio_contribution
- `backend/tests/test_auth.py` - 18 tests: test_signup_ok_sets_cookie; test_signup_duplicate_email; test_signup_duplicate_mobile; test_signup_duplicate_email_case_insensitive; test_signup_validation_errors; test_signup_mobile_normalization; test_login_ok_and_wrong_password; test_me_requires_auth; test_me_plans_lists_only_mine; test_logout_revokes_session; test_admin_bootstrap_via_env; test_admin_customers_requires_admin; test_admin_update_customer; test_rm_sees_only_assigned_customers; test_expired_session_rejected_and_purged; test_bearer_header_fallback; test_auth_rate_limit_trips; test_guest_login_is_gated_and_read_only
- `backend/tests/test_backoffice_analytics.py` - 8 tests: test_spread_bps_exact_300_bps_example; test_yield_curve_summary; test_cagr_calculation; test_xirr_solver_known_cashflows; test_xirr_diagnostics_on_invalid_inputs; test_modified_dietz; test_hwm_fee_estimation; test_derivatives_pcr_calculation
- `backend/tests/test_backoffice_api.py` - 24 tests: test_backoffice_overview_api; test_backoffice_series_api; test_backoffice_watchlists_crud; test_backoffice_manual_import_lifecycle; test_admin_staff_provisioning_api; test_admin_staff_update_deactivate_and_reset; test_admin_staff_delete; test_admin_staff_update_pages_guard; test_mutual_fund_tracker_pagination_dates_and_plan_filter; test_upsert_observations_keeps_dict_provenance; test_backoffice_mf_performance_api; test_backoffice_mf_tracker_fh_recommended_filter; test_provenance_meta_attached; test_backoffice_risk_profiling_endpoints; test_risk_profiling_report_validation_errors; test_equities ...
- `backend/tests/test_backoffice_auth.py` - 9 tests: test_anonymous_access_denied_on_backoffice; test_customer_role_denied_staff_access; test_staff_roles_authorized; test_suspended_staff_account_rejected; test_session_revocation_enforced; test_csrf_protection_on_cookie_mutation; test_rm_idor_guard_across_clients; test_learn_only_login_limited_to_learn_api; test_admin_provisions_page_restricted_login
- `backend/tests/test_backoffice_compare.py` - 5 tests: test_backoffice_compare_requires_two_ids; test_backoffice_compare_mf_two_known_schemes; test_compare_matches_screener_frame_for_tenure_and_sharpe; test_compare_sharpe_matches_row_for_live_recheck_funds; test_compare_sharpe_uses_dataset_when_frame_lookup_fails
- `backend/tests/test_backoffice_factsheets.py` - 11 tests: test_period_from_name_handles_publisher_filename_styles; test_template_urls_format_every_placeholder; test_template_discovery_only_records_verified_pdfs; test_soft_404_html_is_not_a_factsheet; test_every_mapped_pick_points_at_a_known_source; test_factsheets_api_lists_newest_first_and_reports_empty_sources; test_numeric_period_names_and_links_file_ingest; test_pms_without_public_factsheet_is_flagged_not_blank; test_period_from_text_two_digit_years_and_dates; test_every_amc_in_the_scheme_list_has_a_factsheet_source; test_factsheets_api_covers_any_scheme_through_its_amc
- `backend/tests/test_backoffice_flows.py` - 5 tests: test_flows_upsert_on_conflict_and_dedup; test_flows_query_filters_singly; test_flows_import_normalization; test_flows_import_rejections; test_collector_should_fetch_flows
- `backend/tests/test_backoffice_live_feeds.py` - 8 tests: test_treasury_csv_parses_every_tenor_and_skips_blanks; test_treasury_rejects_unexpected_schema; test_ecb_history_keeps_each_day_separate; test_nse_date_parsing; test_fii_dii_maps_categories_and_negative_net; test_option_chain_skips_empty_expiry_and_parses_legs; test_option_chain_never_serves_expired_series; test_option_chain_rejects_non_nse_underlying
- `backend/tests/test_backoffice_mf_screener.py` - 20 tests: test_screener_requires_staff; test_screener_filters_sorts_and_scores; test_screener_range_filter_and_validation; test_screener_csv; test_screener_recommended_flag; test_screener_aum_stars_and_risk_columns; test_screener_returns_category_averages_for_every_period; test_research_quartile_small_group_unavailable_and_source; test_research_quartile_top_return_is_q1_and_plans_separate; test_research_capture_spread_and_ter_gap_and_calmar; test_research_manager_tenure_rules; test_research_percentiles_bounded_and_rounded; test_research_screen_filters_amc_manager_tenure_quartile; test_screener_meta_and_ ...
- `backend/tests/test_backoffice_pms_universe.py` - 11 tests: test_providers_include_those_without_strategies; test_report_rows_handle_missing_9m_column_and_na; test_candidate_months_are_latest_completed_first; test_universe_roundtrip_and_api; test_strategy_detail_parser_extracts_profile_and_drops_contact_details; test_strategy_detail_endpoint_merges_history_and_handles_apmi_failure; test_failed_refresh_retries_soon_not_after_a_full_interval; test_strategy_detail_parser_empty_fees_do_not_bleed_into_next_labels; test_enrich_strategy_fees_curated_lookup_and_healing; test_partial_latest_month_does_not_hide_the_universe; test_core_health_reports_pms_and_mf_c ...
- `backend/tests/test_backoffice_providers.py` - 10 tests: test_amfi_8_column_header_parser; test_amfi_live_navall_plan_option_and_missing_isin; test_classify_plan_option_from_name_and_columns; test_amfi_historical_header_and_invalid_rows; test_ecb_all_four_cross_rates; test_ecb_xml_parsing; test_cboe_vix_csv_parsing; test_fred_needs_key_state_when_unconfigured; test_mfapi_divergence_check; test_manual_import_template_and_preview
- `backend/tests/test_backoffice_regressions.py` - 6 tests: test_sanitize_keeps_signed_numbers_but_neutralizes_formulas; test_flows_import_accepts_negative_net_outflow; test_data_health_returns_summary; test_commit_invalid_rows_returns_422_not_500; test_staff_list_and_provision_without_password; test_backoffice_peers_any_plan
- `backend/tests/test_backoffice_scrapers.py` - 8 tests: test_india_yields_parse_and_sanity_bounds; test_india_yields_year_rollover_and_layout_change; test_rss_parse_strips_markup_and_drops_unsafe_links; test_atom_and_malformed_feeds; test_ter_base_key_matches_nav_and_ter_names; test_ter_keeps_latest_day_per_scheme; test_fred_fetch_all_requires_key_and_covers_india; test_news_and_mf_ter_repository_roundtrip
- `backend/tests/test_briefing_builder.py` - 38 tests: test_calc_change_basic; test_calc_change_down_and_flat; test_calc_change_none_propagates_never_nan; test_so_what_rules_fire; test_so_what_rules_quiet_when_calm; test_so_what_copy_is_compliant; test_ist_today_uses_kolkata; test_to_ist_iso_converts_utc; test_brief_date_is_kolkata_calendar_day; test_payload_contract_shape; test_market_pulse_items_have_provenance_and_rules; test_empty_database_degrades_without_500; test_fund_movers_change_vs_previous_briefing; test_upsert_idempotent_identical_payload; test_briefing_dates_newest_first; test_ter_change_threshold; test_manager_data_not_loaded_note; t ...
- `backend/tests/test_cas.py` - 11 tests: test_cas_validation_rejects_empty_file; test_cas_validation_rejects_non_pdf; test_cas_validation_rejects_oversized_file; test_cas_analysis_synthetic_portfolio; test_api_cas_upload_requires_consent; test_api_cas_upload_rejects_non_pdf; test_api_cas_upload_handles_bad_pdf_bytes; test_resilient_detect_file_type_heuristics; test_normalize_cas_dict_demat_accounts; test_analyze_cas_data_with_demat_account; test_tabular_demat_row_token_extraction_and_resolution
- `backend/tests/test_cas_fallback.py` - 9 tests: test_fallback_header_fields; test_fallback_schemes_all_token_layouts; test_fallback_scheme_name_comes_from_previous_line_and_is_title_cased; test_fallback_folio_and_amc; test_fallback_empty_pdf_has_no_folios; test_format_scheme_name; test_infer_scheme_category; test_infer_scheme_category_defaults; test_parse_cas_pdf_bytes_wrong_password_and_garbage
- `backend/tests/test_categories.py` - 5 tests: test_normalise_examples; test_goldman_is_not_gold; test_gold_etf_needs_demat_fof_does_not; test_no_unmapped_eligible_categories; test_every_allocator_category_has_five_eligible_schemes
- `backend/tests/test_category_returns.py` - 5 tests: test_stats_per_category_ignore_missing_and_plan_filter; test_sectoral_split_by_name_and_empty_types; test_period_validation; test_api_json_xlsx_pdf_and_errors; test_nav_date_is_the_real_latest_not_the_text_max
- `backend/tests/test_client_report.py` - 24 tests: test_ind_grouping; test_statement_text_parses_and_pdf_builds_with_matrices_and_google_sans; test_universal_client_report_parses_mf_txn_spreadsheet_pms_and_direct_equity; test_edit_and_recompute_matrices; test_sample_pdf_if_present; test_stress_many_files_rows_flows_and_attachments; test_fy_summary_from_transaction_wise_statement_is_exact; test_fy_summary_never_estimates_holdings_without_history; test_fy_summary_stress_many_years_rows_and_pdf_layout; test_provider_dashboard_is_parsed_exactly_flat_or_lined; test_dashboard_upload_fills_pms_and_stock_history_and_never_overrides_computed; test_pms_ ...
- `backend/tests/test_collect_amc_managers.py` - 6 tests: test_parse_amc_date_formats; test_clean_manager_name; test_match_scheme_maps_regular_and_direct; test_match_scheme_with_plan_filter; test_match_scheme_refuses_ambiguous; test_collector_mock_fetcher_no_network
- `backend/tests/test_compliance_copy.py` - 4 tests: test_banned_list_catches_advice_tone; test_no_banned_words_in_user_facing_strings; test_required_disclosure_wording; test_new_copy_keeps_compliance_review_marker
- `backend/tests/test_crm_core.py` - 36 tests: test_household_crud_admin; test_household_requires_name; test_household_not_found; test_add_member_and_duplicate_422; test_add_member_bad_role_422; test_rm_household_gets_own_rm_id; test_lead_lifecycle; test_lead_convert_creates_customer_and_household; test_lead_convert_with_explicit_password; test_lead_convert_duplicate_email_422; test_lead_convert_missing_contact_422; test_opportunity_stage_defaults_and_validation; test_opportunity_patch_stage_and_updated_at; test_pipeline_math_excludes_lost; test_activity_done_reopen; test_activity_kind_validation; test_case_resolve_sets_resolved_at; test_c ...
- `backend/tests/test_crm_phase1.py` - 28 tests: test_rm_cannot_add_other_rms_customer_to_household; test_rm_can_add_brand_new_customer_but_not_override; test_admin_needs_explicit_override_for_second_household; test_rm_cannot_assign_to_another_rm; test_admin_can_assign_anyone_and_unassigned_leads_are_admin_only; test_rm_a_cannot_see_add_or_reassign_rm_b_records; test_convert_without_invite_creates_no_usable_login; test_convert_requires_only_one_of_email_or_mobile; test_convert_into_existing_household_and_one_way; test_convert_is_atomic_on_failure; test_rm_cannot_convert_into_other_rms_household; test_lost_requires_reason_and_sets_closed_at;  ...
- `backend/tests/test_crm_phase2.py` - 13 tests: test_builtin_views_listed_and_read_only; test_saved_views_persist_per_user_and_default_is_unique; test_builtin_view_filters_work_against_list_endpoints; test_contacts_scoped_sorted_searchable; test_owners_and_bulk_reassign_admin_only; test_search_finds_mobile_pan_and_respects_scope; test_duplicate_check_and_lead_enforcement; test_import_skips_duplicate_mobile; test_timeline_merges_activities_cases_audit_and_is_scoped; test_csv_export_honours_filters_scope_and_neutralises_formulas; test_lead_activities_timeline_and_inline_edit; test_bulk_delete_leads_needs_admin_and_code; test_search_matches_id ...
- `backend/tests/test_crm_phase3.py` - 22 tests: test_contact_has_no_login_and_shows_in_list; test_existing_members_are_backfilled_as_contacts; test_nri_minor_and_nominee_rules; test_contact_gaps_report_nominee_kyc_and_expiry; test_direct_holding_crud; test_upload_excel_holdings; test_cas_import_matches_values_and_rolls_up_household_aum; test_cas_reimport_updates_and_dry_run_writes_nothing; test_cas_import_validation_and_header_aliases; test_cas_import_is_scoped_to_the_importers_book; test_household_tiers; test_sip_validation_and_mandate_ownership; test_sip_alerts_become_idempotent_tasks_for_the_household_rm; test_trail_commission_upload_sum ...
- `backend/tests/test_crm_phase4.py` - 5 tests: test_dashboard_numbers_equal_list_view_counts; test_dashboard_is_scoped_to_the_viewers_book; test_sip_book_and_top_trail_on_dashboard; test_new_list_filters; test_compliance_reads_dashboard_unscoped
- `backend/tests/test_crm_products.py` - 14 tests: test_unauthenticated_returns_401; test_customer_role_is_forbidden; test_policy_crud; test_policy_bad_input_422; test_fd_crud; test_pms_crud; test_kyc_pan_last4_validation; test_mandate_crud; test_consent_grant_withdraw_cycle; test_suitability_append_only_latest_first; test_disclosure_logging; test_rm_scoping; test_import_clients_report; test_import_rm_caller_scoped_to_self
- `backend/tests/test_customer_portal.py` - 1 tests: test_chat_and_crm_scoping
- `backend/tests/test_db.py` - 8 tests: test_normalize_postgres_url; test_sqlite_plan_lifecycle; test_sqlite_cas_session_lifecycle; test_sqlite_funds_and_metrics_upsert; test_postgres_repo_with_orm; test_get_repository_factory; test_refresh_fund_database_dry_run; test_alembic_migrations
- `backend/tests/test_download.py` - 1 tests: test_download_is_staff_only_and_sanitises
- `backend/tests/test_email_extract.py` - 4 tests: test_suggest_from_statement_text; test_suggest_falls_back_to_filename; test_txt_and_unknown_ext; test_real_layouts
- `backend/tests/test_fh_catscore.py` - 8 tests: test_category_average_includes_subject_and_percentile_direction; test_invalid_values_are_excluded_not_zeroed_and_reasons_kept; test_below_min_peers_is_unscored_not_poor; test_mode_b_bonus_only_for_sharpe_sortino_and_capped; test_below_threshold_but_above_category_still_earns_credit; test_downside_capture_text_and_informational_beta; test_non_finite_inputs_are_invalid_not_extreme; test_insufficient_peers_status_is_reported_in_default_legacy_mode
- `backend/tests/test_fh_history.py` - 11 tests: test_reason_required_and_episode_lifecycle; test_snapshots_and_events_are_immutable_and_corrections_are_new_versions; test_migration_snapshot_invents_nothing_and_is_idempotent; test_scheduled_snapshot_dedupes_and_as_of_never_reconstructs; test_then_vs_now_has_no_quant_change_for_identical_and_flags_manager_event; test_outcome_does_not_show_horizons_not_yet_reached; test_outcome_splits_active_and_after_removal; test_concurrent_adds_create_one_active_episode; test_scheduled_snapshot_for_readded_episode_is_not_skipped_by_old_episode; test_as_of_uses_ist_day_and_rejects_impossible_dates; test_manu ...
- `backend/tests/test_fh_history_api.py` - 4 tests: test_recommended_update_requires_staff; test_remove_needs_reason_keeps_history_and_readd_links_episode; test_comparison_and_breakdown_modes; test_review_on_seeded_fund_without_prior_history_and_bad_dates
- `backend/tests/test_fh_next_wave.py` - 9 tests: test_best_fund_passes_worst_fails; test_young_fund_scored_not_zeroed_and_trusted_less; test_too_new_or_small_group_is_not_scored; test_input_frame_untouched; test_breakdown_columns_add_up; test_unscored_fund_says_why; test_q2_q3_climber_beats_q1_and_q4_faller; test_aum_band_per_category; test_returns_are_a_small_part_and_quartile_the_biggest
- `backend/tests/test_fh_next_wave_detail.py` - 7 tests: test_every_input_has_a_history_payload; test_rolling_and_calendar_totals_equal_the_precomputed_metrics; test_too_little_history_says_why_instead_of_guessing; test_unknown_input_is_none; test_peer_table_ranks_and_marks_this_fund; test_detail_endpoint; test_quartile_detail_lists_every_period
- `backend/tests/test_fh_score.py` - 12 tests: test_strong_fund_recommended_at_boundary_and_blocked_when_unconfirmed; test_quartile_preference_q2q3_over_q1_over_q4; test_two_qualifying_periods_give_full_credit; test_ratios_are_scored_against_category_peers_not_fixed_thresholds; test_capture_undefined_for_zero_or_negative_downside; test_missing_history_is_not_zero_filled_or_redistributed; test_drawdown_sign_and_toggle_weights; test_concentration_flag_when_two_filters_carry_score; test_config_weights_must_total_100; test_manual_overrides_survive_auto_refresh; test_explain_is_json_safe_for_every_fund; test_custom_score_manager_tenure_full_at_ ...
- `backend/tests/test_finance.py` - 10 tests: test_summarize_and_missing; test_api_scoping_and_ask; test_calc; test_full_flow; test_pdf_statement; test_rates_file; test_pdf_import_api_and_prefs; test_household_needs_both_opt_ins; test_reminders; test_customer_mcp_is_scoped
- `backend/tests/test_finmath.py` - 11 tests: test_sip_fv_anchor_ordinary; test_sip_fv_anchor_due; test_required_sip_inverts_fv; test_required_sip_credits_existing_and_floors_zero; test_step_up_reduces_initial_sip; test_monthly_rate_effective; test_growing_annuity_edge_equal_rates; test_growing_annuity_known_value; test_retirement_corpus_positive_and_scales; test_level_annuity_pv; test_indian_format
- `backend/tests/test_fund_performance.py` - 16 tests: test_requires_staff; test_nav_date_shown_is_the_latest_real_one; test_meta; test_trailing_rank_one_is_the_best_and_columns_follow_options; test_monthly_compounds_to_annual_and_quarterly_to_monthly; test_lumpsum_equals_point_to_point_and_compare; test_p2p_multiple_ranges_and_fund_launched_after_start; test_consistent_ratings_follow_the_rule; test_best_one_row_per_amc_and_largest_fund_houses; test_assets_proxies; test_bad_input_is_a_readable_422; test_direct_plan_and_empty_category_do_not_crash; test_market_cap_breakup; test_lumpsum_multi_matches_trailing_cagr; test_compare_per_fund_date_ranges; ...
- `backend/tests/test_fund_public_extras.py` - 1 tests: test_portfolio_and_peers_public
- `backend/tests/test_fund_quartile.py` - 2 tests: test_name_key_matches_advisorkhoj_and_amfi_names; test_fund_quartiles
- `backend/tests/test_fund_tools.py` - 11 tests: test_xirr_known_values; test_sip_on_flat_and_growing_nav; test_swp_stops_when_units_run_out_and_conserves_money; test_rolling_constant_growth_has_no_spread; test_quartiles; test_ppf_rates_cover_every_year; test_requires_staff; test_spec_is_complete_and_unique; test_every_tool_runs_with_its_defaults; test_cross_checks_between_tools; test_bad_input_is_readable
- `backend/tests/test_funds.py` - 13 tests: test_selection_rules; test_scores_between_0_and_1_and_ranked; test_income_categories_use_income_formula_not_sharpe; test_amc_cap_enforced_with_synthetic_pool; test_merge_small_positions; test_missing_metrics_renormalise; test_no_pool_raises; test_plan_uses_category_ranking_weights; test_gold_recent_cagr_is_capped_in_score; test_fee_stacked_fof_dropped_when_alternative_exists; test_gold_explain_is_honest_about_cap_and_fof; test_select_and_rank_share_weights; test_picks_carry_ranked_alternatives
- `backend/tests/test_holdings_advisorkhoj.py` - 2 tests: test_parse_table_union_rows_and_per_fund_holdings; test_company_key_matches_disclosure_spelling
- `backend/tests/test_holdings_amc.py` - 6 tests: test_parse_sheet_leading_code_column_fractions_and_derivative_rows; test_parse_sheet_name_after_isin_and_non_scheme_sheet; test_parse_sheet_all_splits_uti_stacked_sheet_and_reads_name_column; test_parse_sheet_skips_interest_rate_swap_rows; test_page_links_ignores_information_ratio_workbooks; test_sector_canon_merges_spellings_and_truncations_only
- `backend/tests/test_hrms.py` - 4 tests: test_salary_breakdown_calculation; test_hrms_database_and_crud; test_hrms_letter_pdf_generation; test_hrms_payslip_pdf_generation
- `backend/tests/test_hrms_stress.py` - 6 tests: test_calculate_salary_breakdown_edge_cases; test_concurrent_employee_creation_and_uniqueness; test_letters_stress_all_templates_and_pdf_generation; test_payroll_run_calculation_and_bulk_dispatch_stress; test_attendance_and_leave_workflow_stress; test_id_cards_issue_dispatch_pdf_and_verification
- `backend/tests/test_insurance_suggest.py` - 10 tests: test_term_shortlist_is_csr_ordered_with_marked_pick; test_no_term_gap_gives_no_block; test_health_shortlist_with_marked_pick; test_no_health_gap_gives_no_block; test_suggest_cover_plans_wires_client_and_insurance; test_no_banned_words_in_insurance_copy; test_pipeline_attaches_suggestions; test_pipeline_omits_term_block_without_gap; test_insurance_document_generation_pdf; test_insurance_document_endpoint
- `backend/tests/test_investment_proposal.py` - 8 tests: test_allocation_grid_matches_original; test_small_amounts_collapse_into_fewer_categories_and_still_total_100; test_future_value_matches_original_capture; test_validation; test_api_suggest_result_pdf; test_pdf_is_branded_with_charts; test_mode_math; test_api_all_modes
- `backend/tests/test_investment_proposal_hostile.py` - 1 tests: test_hostile
- `backend/tests/test_learn.py` - 24 tests: test_catalog_syllabus_and_links; test_content_is_consistent; test_every_lesson_check_and_final_question_resolves; test_pms_aprn_date_is_flagged_for_compliance_review; test_certificate_needs_all_thirteen_finals_and_names_them; test_levels_follow_100_n_1_5; test_streak_freeze_and_reset; test_staff_only; test_new_user_home_and_content_hides_answers; test_lesson_xp_is_not_farmable; test_quiz_is_shuffled_scored_and_pays_once; test_exam_mode_scores_on_server_and_fail_pays_nothing; test_practice_answer_is_locked_after_first_try; test_timed_out_exam_pays_nothing; test_lesson_check_awards_5xp_per_corre ...
- `backend/tests/test_manager_resolver.py` - 9 tests: test_iso_parses_amfi_wordings; test_priority_stored_over_seed_over_cache_over_amfi; test_plan_sibling_inherits_manager_and_start; test_cache_csv_dir_is_read; test_sync_never_overwrites_existing_rows; test_sync_fills_missing_start_on_same_name; test_sync_does_not_change_when_names_differ; test_sync_never_touches_manual_import; test_sync_does_not_overwrite_existing_start
- `backend/tests/test_market_desk.py` - 13 tests: test_rebase_keeps_pages_on_this_origin; test_split_document_strips_chrome_scripts_fonts_and_brand; test_markets_requires_staff; test_markets_json_from_upstream; test_path_traversal_rejected; test_extract_tables_reads_index_grid; test_xlsx_is_openxml_and_coerces_percents; test_xlsx_requires_staff; test_xlsx_endpoint_returns_workbook; test_xlsx_without_tables_is_404; test_charts_render_svg_and_csv_link; test_markets_json_fills_charts; test_csv_endpoint_returns_series
- `backend/tests/test_mcp.py` - 10 tests: test_catalogue_is_consistent; test_shrink_flags_what_was_cut; test_auth_required_and_token_lifecycle; test_tools_return_real_api_data_with_source_and_time; test_pms_strategies_pages_and_never_silently_drops; test_write_guards_and_errors_are_reported_not_hidden; test_one_click_connector_is_a_valid_personalised_bundle_and_its_token_works; test_gateway_reaches_every_operation_with_guards; test_crm_holding_full_cycle_through_the_gateway; test_token_list_shows_account
- `backend/tests/test_mcp_oauth.py` - 7 tests: test_unauthenticated_mcp_points_to_oauth_metadata; test_register_rejects_bad_redirect; test_full_flow_refresh_and_revoke; test_wrong_verifier_password_refused_and_customer_scoped; test_unregistered_redirect_is_not_followed; test_consent_page_keeps_its_own_csp_so_styles_load; test_account_locks_after_repeated_wrong_passwords
- `backend/tests/test_mf_reference.py` - 9 tests: test_load_and_query; test_public_fund_reference_endpoint; test_staff_scheme_endpoint_still_requires_auth; test_search_dedupes_per_period_rows; test_pms_manager_lookup_matches_firm_strategies; test_lead_sr_no_ascending; test_lead_source_and_date_range_filters; test_lead_delete_keeps_snapshot_and_backup_rotates; test_new_counts_since
- `backend/tests/test_mf_research.py` - 11 tests: test_managers_requires_staff; test_managers_directory_dedup_and_filters; test_research_detail_consistency_block; test_shortlist_scoping_reactivation_csv_and_no_recommended_touch; test_compare_joins_screener_frame; test_v2_research_blocks_and_screener_columns; test_v2_portfolio_overlap_honest_unavailable; test_shortlist_add_without_reason_reads_back; test_research_csv_matches_json_rows_and_header; test_research_filters_cap_spread_and_ter_gap_accepted; test_watchlists_scoping_and_screener_filter
- `backend/tests/test_mf_research_holdings.py` - 15 tests: test_parse_motilal_workbook_sections_and_cash; test_parse_motilal_workbook_missing_header_raises; test_motilal_url_extraction_and_month_folder; test_scheme_matching_exact_only; test_snapshot_write_load_sector_and_overlap; test_fund_overlap_isin_first_then_normalised_name; test_portfolio_overlap_endpoint_missing_side_is_honest; test_tri_month_end_resampling; test_tri_login_redirect_raises; test_refresh_tri_rate_limit_and_month_end; test_refresh_tri_idempotent_db_upsert_and_index_metrics; test_tri_seed_loader; test_snapshot_default_path_is_repo_data_dir; test_portfolio_summary_cash_by_instrument ...
- `backend/tests/test_mf_research_v2.py` - 11 tests: test_parse_ssd_date_and_riskometer; test_sector_aggregation_and_summary; test_fund_overlap_shared_and_missing; test_index_metrics_identical_series_and_short_series; test_compute_consistency_vs_median; test_co_managers_and_changes; test_operations_snapshot_and_history_flags; test_funnel_v2_manager_search_and_quartile_period; test_funnel_v2_capture_spread_bound; test_preset_normalisation_research_to_funnel; test_screener_consistency_columns_from_map
- `backend/tests/test_montecarlo.py` - 10 tests: test_reproducible; test_draw_moments_close_to_config; test_correlations_close; test_success_monotone_in_sip; test_equity_widens_spread; test_percentiles_ordered_and_fan_length; test_sip_for_success_hits_target; test_sip_for_success_zero_when_already_funded; test_step_up_improves_success; test_zero_volatility_matches_deterministic
- `backend/tests/test_monthly_report.py` - 25 tests: test_monthly_bucket_text_parses_to_six_rows_and_exact_totals; test_total_xirr_is_never_an_average_of_bucket_xirrs; test_gain_and_weight_recompute_when_a_value_is_edited; test_pms_zero_report_builds_and_pdf_starts_with_magic; test_parse_monthly_files_keeps_valuation_as_cross_check_only; test_non_monthly_text_returns_none; test_custom_create_makes_customer_household_primary_and_report_retrievable; test_custom_duplicate_email_reuses_existing_customer; test_custom_duplicate_mobile_reuses_existing_customer; test_custom_email_and_mobile_matching_different_customers_is_422; test_custom_blank_name_is_ ...
- `backend/tests/test_operations_filings.py` - 3 tests: test_register_roundtrip_status_and_redownload; test_fill_without_register_stores_nothing; test_stress_many_filings_and_concurrent_writes
- `backend/tests/test_paperwork_stress.py` - 9 tests: test_monthly_report_in_every_format; test_any_two_formats_any_order; test_ten_mixed_files_at_once; test_hostile_input_never_500s_and_says_why; test_encrypted_pdf_says_password; test_one_bad_file_does_not_poison_the_batch; test_limits_are_clean_422s; test_duplicate_names_and_repeat_uploads; test_scanned_image_goes_through_ocr
- `backend/tests/test_pdf_fill.py` - 5 tests: test_text_marks_signature_and_whiteout_are_drawn_in_google_sans; test_bad_inputs_are_rejected_with_a_readable_message; test_endpoints_proxy_catalogue_only_and_fill_an_upload; test_comb_field_puts_one_character_in_each_cell_and_covers_hints; test_field_text_respects_alignment_inside_its_rectangle
- `backend/tests/test_personas.py` - 6 tests: test_matches_golden; test_young_aggressive; test_mid_career_not_aggressive_and_underfunded; test_near_retirement_two_year_goals_have_no_equity; test_low_emergency_fund_flags; test_negative_surplus_omits_shortlist
- `backend/tests/test_planning.py` - 26 tests: test_cashflow; test_cashflow_zero_income; test_emergency_fund_math; test_emergency_fund_variable_income_and_no_gap_or_surplus; test_term_need_formula; test_dependents_increase_hlv; test_term_need_floor_and_cap; test_term_gap_and_health_targets; test_goal_base_future_cost_and_sip_roundtrip; test_education_uses_higher_inflation; test_existing_investment_reduces_sip; test_earmarks_grow_at_conservative_rate; test_cap_earmarks_scales_to_investments; test_build_plan_caps_earmarks_and_does_not_mark_funded; test_step_up_reduces_first_year_sip; test_retirement_goal_uses_corpus_formula; test_retirement_ ...
- `backend/tests/test_pms_api.py` - 1 tests: test_pms_screening_and_matrix_api
- `backend/tests/test_pms_screen.py` - 3 tests: test_score_pms_strategy_complete_data; test_score_pms_strategy_lagging_returns; test_score_pms_strategy_incomplete_data
- `backend/tests/test_portal.py` - 20 tests: test_dashboard_shape; test_dashboard_declared_values; test_dashboard_fraction_scale; test_goal_progress_math; test_goal_target_date; test_dashboard_alerts; test_next_step_emergency_first; test_next_step_term_then_health; test_next_step_lowest_progress_goal; test_health_scores_bounds_and_overall; test_health_three_improvements; test_health_diversification_penalties; test_health_risk_alignment; test_health_emergency_readiness; test_analytics_shape_and_scale; test_recompute_plan_merges_patch; test_recompute_plan_invalid_raises; test_update_plan_roundtrip_sqlite; test_pct_to_frac_defensive; test_n ...
- `backend/tests/test_portfolio_review.py` - 12 tests: test_window_fall_is_the_funds_own_peak_to_trough_and_none_if_too_young; test_pdf_builds_google_sans_only_and_missing_live_data_is_dashed_not_estimated; test_branding_flag_removes_logo; test_comparison_slides_only_with_instalment_data; test_input_validation_rejects_bad_codes_and_negative_amounts; test_parse_mf_transaction_report_scrapes_holdings_instalments_and_computes_compare; test_parse_mf_summary_and_spreadsheet_and_deduplicate_same_folio; test_four_nifty_indices_matrix_benchmark_mapping_and_pagination; test_transaction_wise_valuation_report_reconciles_100_percent; test_parallel_benchmark_d ...
- `backend/tests/test_portfolio_screen.py` - 14 tests: test_rating_to_signal_mapping; test_signal_reasons_generation; test_extract_and_deduplicate_holdings; test_direct_regular_and_growth_idcw_distinctions; test_screener_and_portfolio_score_equality; test_portfolio_screen_api_access_control; test_universal_distributor_statement_extraction; test_name_normalisation_handles_abbreviations_and_dividend_yield; test_any_file_type_is_parsed; test_unreadable_and_empty_files_are_rejected_cleanly; test_abbreviated_names_normalise_and_regular_wins_when_plan_missing; test_folio_wise_valuation_report_pdf_is_parsed; test_unknown_templates_are_read_by_figures_not ...
- `backend/tests/test_profiling.py` - 21 tests: test_weights_sum_to_one; test_age_boundaries; test_emergency_boundaries; test_savings_rate_boundaries; test_net_worth_boundaries; test_debt_burden_boundaries; test_dependents; test_term_adequacy_boundaries; test_health_cover_boundaries; test_insurance_scoring; test_exactly_three_months_and_twenty_percent_on_client; test_tolerance_range_and_validation; test_final_is_min_and_bands; test_band_edges; test_mismatch_triggers_at_20; test_emergency_override_caps_band_and_adds_action; test_emergency_cap_binds_on_high_scores; test_insurance_actions_follow_actual_gaps; test_zero_income_retiree_is_not_max ...
- `backend/tests/test_public_risk_profile.py` - 3 tests: test_public_risk_profile_creates_account_and_pdf; test_public_risk_profile_rejects_duplicate_and_bad_input; test_public_plan_lead_saves_once_and_emails
- `backend/tests/test_rag.py` - 4 tests: test_rag_frontmatter_parser; test_rag_answer_query_templated; test_rag_ingest_sample; test_rag_api_endpoints
- `backend/tests/test_report.py` - 8 tests: test_pdf_endpoint; test_pdf_pages_and_offline; test_formatters; test_pdf_escapes_markup_in_names; test_pdf_page1_success_probability_and_tax_copy; test_pdf_has_tax_page_when_tax_details_given; test_pdf_without_tax_details_still_renders; test_pdf_and_charts_use_google_sans_only
- `backend/tests/test_screening_api.py` - 10 tests: test_screening_requires_staff; test_screening_metrics_schema; test_screening_run_endpoint; test_screening_preset_crud_isolation; test_screening_csv_export_and_sanitization; test_screening_fund_details_endpoint; test_mf_manager_endpoints; test_mf_manager_profile_one_row_per_fund_with_metrics; test_research_shaped_preset_lists_in_funnel_and_runs_normalised; test_refresh_self_populates_managers_and_screening_gate
- `backend/tests/test_screening_funnel.py` - 6 tests: test_funnel_sequential_subset_and_s1_drop; test_funnel_missing_ter_marked_insufficient; test_missing_data_passes_flagged_and_drops_are_explained; test_uncomputable_metrics_drop_as_insufficient_history_even_when_missing_included; test_score_is_per_category_and_unscorable_rows_sort_last; test_zero_threshold_is_honoured_and_zeroed_reasons_name_the_rule
- `backend/tests/test_screening_quartiles.py` - 5 tests: test_8_peer_quartiles; test_7_peers_unavailable; test_tied_returns_share_quartile; test_quartile_cascade; test_advisorkhoj_robots_disallow_short_circuit
- `backend/tests/test_screening_ratios.py` - 8 tests: test_beta_and_r_squared; test_jensen_alpha; test_tracking_error_and_information_ratio; test_treynor_ratio; test_tenure_ratio; test_capture_ratio_wrap_and_match; test_sharpe_and_sortino_consistency; test_monthly_sharpe_sortino_and_coverage_gate
- `backend/tests/test_screening_tail.py` - 3 tests: test_future_month_end_point_is_relabelled_to_real_last_nav_date; test_missing_or_not_newer_date_falls_back_to_dropping_the_point; test_series_without_future_point_is_untouched
- `backend/tests/test_service_desk.py` - 5 tests: test_other_needs_free_text_and_others_drop_it; test_lifecycle_and_scoping; test_compliance_read_only_and_bad_status; test_report_cycle_dates; test_tracker_counts_unsent
- `backend/tests/test_statements.py` - 5 tests: test_proaffluence_reads_client_not_distributor_and_grand_total; test_fundsindia_sections_total_and_ocr_repair; test_provider_statement_feeds_buckets_and_contact; test_multiple_statements_combine_and_warn_on_different_clients; test_pms_factsheet_fills_pms_row_and_highlights
- `backend/tests/test_storage_r2.py` - 8 tests: test_r2_disabled_by_default; test_r2_enabled_and_operations; test_factsheet_file_redirect_when_r2_enabled; test_migrate_factsheets_to_r2; test_r2_get_list_delete; test_backup_upload_and_retention; test_restore_on_boot; test_health_endpoint
- `backend/tests/test_stress.py` - 4 tests: test_equity_portfolio_stress; test_debt_portfolio_is_milder_than_equity; test_short_history_funds_flagged_as_substituted; test_no_equity_crash_note_is_honest
- `backend/tests/test_tax.py` - 32 tests: test_new_regime_salaried_12_75_lakh_pays_nil; test_new_regime_15_lakh_salaried; test_new_regime_15_75_lakh_salaried_full_slabs; test_new_regime_marginal_relief_just_above_rebate_limit; test_new_regime_non_salaried_gets_no_standard_deduction; test_old_regime_10_lakh_no_deductions; test_old_regime_with_80c; test_old_regime_80c_is_capped_at_limit; test_old_regime_rebate_up_to_5_lakh_taxable; test_senior_slabs_and_super_senior; test_zero_income; test_surcharge_none_below_50_lakh; test_surcharge_full_when_well_above_threshold; test_surcharge_marginal_relief_at_50_lakh; test_old_regime_top_surcharge ...
- `backend/tests/test_tax_api.py` - 13 tests: test_create_plan_with_tax_profile; test_plan_without_tax_still_works; test_recompute_with_switches_not_persisted; test_recompute_rejects_bad_switch_values; test_step_up_still_recomputes_and_keeps_tax; test_tax_profile_validation; test_bad_tax_switches_rejected; test_tax_rules_endpoint; test_catalog_endpoints; test_tax_calc_endpoint_stateless; test_fund_detail_has_tax_tag; test_ai_explain_plan_by_id_no_longer_500; test_ai_explain_tax_deterministic
- `backend/tests/test_tax_nudges.py` - 22 tests: test_80c_fires_with_headroom_and_saving_equals_tax_difference; test_80c_absent_when_limit_used_or_new_regime; test_80c_warns_about_lock_in_for_short_goals; test_80c_prefers_govt_products_when_asked; test_nps_1b_fires_and_respects_headroom; test_employer_nps_needs_flag_and_basic; test_health_80d_fires_and_senior_limits; test_hra_nudge_needs_rent_and_hra; test_rebate_cliff_new_regime_only_near_limit; test_ltcg_harvest_and_stcg_timing; test_fd_vs_funds_needs_high_bracket; test_senior_nudges; test_spouse_split_only_for_high_bracket_with_low_earning_spouse; test_regime_nudge_wording_follows_current ...
- `backend/tests/test_tax_pipeline.py` - 14 tests: test_hand_checked_tax_numbers; test_no_tax_profile_leaves_plan_unchanged_and_disabled; test_adding_tax_profile_does_not_change_pre_tax_plan; test_post_tax_view_raises_required_sip_for_every_goal; test_post_tax_without_tax_profile_changes_nothing; test_regime_switch_changes_tax_in_force_and_nudges; test_applying_nudges_and_reinvesting_adds_sip; test_skip_mode_disables_tax; test_bracket_only_mode_in_pipeline; test_fund_tax_tags_on_shortlist; test_old_if_maxed_insight; test_every_category_key_has_a_tax_class; test_tax_rules_are_dated_sourced_and_flagged; test_catalog_integrity
- `backend/tests/test_trade_desk.py` - 16 tests: test_yahoo_symbol_nse; test_session_bars_count; test_rsi_and_setups; test_orb_hit_and_entry_trigger; test_exit_plan_or_mid_1r; test_timemachine_reproducible; test_budget_and_risk_and_yes; test_news_tags_india; test_alerts_stop_rings_once; test_stress_daily_scan_nifty_universe; test_stress_risk_blocks_over_daily_loss; test_stress_timemachine_10000_replays; test_service_full_pipeline; test_api_requires_staff; test_api_pipeline; test_backoffice_pages_includes_trade
- `backend/tests/test_universal_search.py` - 5 tests: test_every_table_is_searched_or_explicitly_exempt; test_search_endpoint_returns_funds_crm_and_scopes; test_markets_pages_are_searchable; test_official_forms_searchable_by_karvy_alias; test_amc_forms_searchable_by_fund_house
- `backend/tests/test_valuation_api.py` - 18 tests: test_full_workflow_totals_report_and_history; test_duplicate_upload_by_content_not_filename; test_same_account_and_date_in_two_files_blocks_approval; test_provider_mapping_error_and_manual_correction; test_scanned_file_blocks_and_cannot_be_overridden; test_material_discrepancy_needs_admin_override_with_recorded_reason; test_revision_preserves_earlier_snapshot_report_and_audit; test_month_on_month_uses_previous_approved_snapshot; test_snapshots_and_audit_are_append_only_at_database_level; test_approval_is_atomic_when_a_step_fails; test_encrypted_pdf_flow_uses_password_in_memory_only; test_input ...
- `backend/tests/test_valuation_calc.py` - 22 tests: test_clean_statements_validate_and_cash_basis_is_detected; test_cash_already_inside_total_is_not_double_counted; test_total_mismatch_is_a_blocking_error_with_difference; test_cash_without_total_is_blocking_and_tolerance_is_configurable; test_missing_fields_duplicate_rows_and_qty_price_inconsistency; test_missing_statement_date_and_unreadable_file_block; test_printed_total_vs_extracted_rows; test_duplicate_statement_identity_ignores_filenames; test_provider_mapping_and_dates; test_internal_transfers_are_paired_and_unpaired_ones_block; test_month_on_month_check; test_xirr_single_flow_closed_form ...
- `backend/tests/test_valuation_extraction.py` - 16 tests: test_no_adapter_claims_real_sample_verification; test_fundsindia_excel_extraction_matches_reference; test_proaffluence_pdf_extraction_matches_reference; test_stallion_excel_extraction_matches_reference; test_provider_detection; test_detection_is_content_based_not_filename_only_and_ambiguity_is_manual; test_scanned_pdf_is_flagged_for_manual_review_not_guessed; test_unsupported_and_corrupt_files; test_password_protected_pdf_requires_password; test_unrecognised_layout_is_flagged_not_invented; test_incomplete_row_keeps_missing_values_missing; test_pdf_row_with_wrong_column_count_is_skipped_with_wa ...
- `backend/tests/test_valuation_hostile.py` - 2 tests: test_junk_never_500s_and_good_files_survive; test_many_files_fast
- `backend/tests/test_valuation_identity.py` - 2 tests: test_name_matching_tolerates_spelling_slips_and_titles; test_no_file_naming_client_is_an_error_one_odd_file_a_warning
- `backend/tests/test_valuation_real_statements.py` - 4 tests: test_folio_wise_matches_provider_totals; test_bundle_split_into_sections; test_report_has_provider_returns_dashboard_gap_and_factsheet_annexure; test_paperwork_reads_every_section_of_the_bundle_and_flags_mixed_clients
- `backend/tests/test_valuation_stress.py` - 8 tests: test_folio_reader_handles_digits_in_names_and_alpha_folios; test_folio_reader_flags_a_row_it_cannot_read; test_direct_equity_with_thousands_separators; test_pms_identity_gap_is_an_error; test_bundle_merges_repeated_mf_header_and_ignores_plain_statements; test_bundle_upload_is_all_or_nothing; test_match_scheme_never_guesses; test_nav_check_dates
- `backend/tests/valuation_fixtures.py` - 0 tests: 
- `frontend/e2e/briefing.spec.ts` - 5 tests: backoffice briefing tab (Round 2); restores view and date from the URL on reload; advisor view is the default and shows the five composed sections; changing the view updates the URL without a reload; archive select options come only from stored briefing dates
- `frontend/e2e/fonts.spec.ts` - 1 tests: Google Sans only on ${path}
- `frontend/e2e/fund-detail.spec.ts` - 2 tests: fund detail page: header, stat strip, tabs and NAV history; fund detail page: a bare link (no ?s=) looks the fund up by code
- `frontend/e2e/fund-tools.spec.ts` - 3 tests: fund tools: rich fund dropdown, groups, validation, request and result; fund performance: per-fund dates, market cap tab, PDF download, rows and groups; category returns: select all periods, latest NAV date shown
- `frontend/e2e/pms-since-inception.spec.ts` - 1 tests: PMS table: Since Inception columns show data, sort best-first with gaps last, never invent a date
- `frontend/e2e/risk-profiling-back.spec.ts` - 1 tests: risk profiling: back button on step 1 and back to styles on step 2
- `frontend/e2e/risk-profiling-rebalance.spec.ts` - 1 tests: risk profiling: unticking an asset class rebalances, nudges and updates the plan
- `frontend/e2e/smoke.spec.ts` - 17 tests: complete the wizard and download the PDF; wizard warns on huge targets and does not persist money fields; home page offers plan retrieval and execution-only wording; negative surplus hides the buy-list and leads with cashflow; unknown plan renders real 404 page; sitemap and robots use the public site URL; home page renders exactly one disclosure block in the footer; security headers are present on responses; fund analytics deep page renders metrics, rolling returns, and capture chart; fund comparison page renders side-by-side comparison and correlation matrix; compare page with one code pre-fi ...

### PART L. DATA FILES SHIPPED IN THE REPO

- `data/.DS_Store` - 6 KB
- `data/India_MF_Static_Reference_Consolidated.csv.gz` - 1085 KB
- `data/amc_forms_raw.json` - 91 KB
- `data/factsheet_links/` - folder, 1 files
- `data/fh_scoring_baseline_legacy.json` - 147 KB
- `data/fundhorizon_mf_rag_dataset/` - folder, 3715 files
- `data/mf_holdings/` - folder, 107 files
- `data/mf_manager_cache/` - folder, 26 files
- `data/mf_manager_profiles.json` - 355 KB
- `data/mf_managers_seed.csv` - 25 KB
- `data/official_forms.json` - 144 KB

