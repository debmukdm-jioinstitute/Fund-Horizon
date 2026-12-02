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
