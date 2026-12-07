# Task: Client XIRR Summary Report (Fund Horizon, Operations > Client Report)

Read `docs/xirr/XIRR_METHODOLOGY.md` and `docs/xirr/xirr_core.py` first. They are the specification.

## Before writing code
1. Find the existing client-report code behind /api/backoffice/client-report/{parse,analyze,pdf,push} and
   /audit, and the monthly-valuation adapters. Report what exists, what you will reuse and what you will change.
2. Wait for my approval of the plan. Extend the existing engine; do not build a second one.

## Build, in this order, one commit each, tests first
1. Port statement_parsers.py and xirr_core.py with synthetic fixtures (methodology steps 3 and 6).
2. Upload screen: FundsIndia and ProAffluence transaction statements, the Prudent valuation report (units held
   only, merged into the same MF figures, footnoted; step 1), FundsIndia valuation (optional), PMS factsheets (steps 1 and 2).
3. Reconciliation gates (step 4). A failure blocks the report and shows file, page and row.
4. Scheme classification with a confirm screen for unknown names (step 5).
5. NAV history store and 31-March valuation (step 7).
6. Calculator (steps 8 and 9), Decimal for money, no I/O.
7. Report pages in the order of step 10, then the review screen of step 11 with a manual override that is audited.
8. Platform comparison: store the printed XIRR and show the four-line reconciliation of step 12 on the review screen.

## Fix these, seen in the 03-12-2026 audit run 44093d1c70d64950 and related runs
- Direct equity rows from a PMS statement are being matched to mutual fund scheme codes.
- The Abakkus factsheet is read as a generic table; it must be a PMS account reporting TWRR.
- Holdings without dates are given an implied purchase date and enter the portfolio XIRR.
- A Stallion run assumed a single contribution date.
- Statements of different investors are merged under the first name with only a warning.

## Rules
- Never guess a number, date or classification. Missing input prints "N/A" plus what is needed.
- Never commit client files, names, PAN, phone, email or account numbers. Fixtures are synthetic copies of
  each layout. Real samples are tested only from a local folder given by env var XIRR_SAMPLES (git-ignored).
- Do not log statement contents or PDF passwords.
- Do not push, deploy, email or change production data without my approval.

## Done when
- Test values in the methodology reproduce within 0.02 points and Rs 1.
- A synthetic client with switches, redemptions, dividends and two PMS accounts produces every page, hand-checked.
