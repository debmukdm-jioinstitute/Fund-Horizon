# Client XIRR Summary Report: method, step by step

Read in order. Reference code: `statement_parsers.py` (reads statements) and `xirr_core.py` (maths).

## Step 1. Collect the files
| Source | Needed? | Why |
|---|---|---|
| FundsIndia full transaction statement, all investors, from first date | Required | Every cash flow, plus current NAV and value per holding |
| ProAffluence "All Transactions" | Required for money held there | Same purpose |
| Prudent "Client Wise Valuation Report" | Required for money held there | The only Prudent input. Redemptions left out, see below |
| FundsIndia valuation report | Optional | Cross-check only. Lists units still held |
| PMS factsheet (WealthSpectrum format), one per account | Required for PMS | Contribution, withdrawal, value, returns |

A transaction statement does not print XIRR. We calculate it. A valuation report alone cannot give yearly figures,
because redeemed and switched units are missing from it.

### Prudent: calculated from the valuation report only
Prudent gives transaction statements for one financial year at a time, not for the whole history. Decision
(03-12-2026): calculate Prudent from its valuation report, leave redemptions out, and include it in the same mutual
fund figures as the other platforms (no separate row).

| Item | Prudent treatment |
|---|---|
| Cash flows | Each lot still held: purchase amount on its date (negative). Its value goes into the closing value |
| Left out | Redemptions, SWP, switch outs, STP outs, schemes fully exited |
| Switch in / STP in lots still held | Count as a new investment on that date, although it may not have been new money |
| Dividends | The sample has none. A dividend on any lot stops the run until the treatment is agreed |
| 31 March value | Units of held lots bought up to that date x AMFI NAV |
| Year-wise and since-inception XIRR | One XIRR on the pooled flows: ledger platforms (all transactions) plus Prudent lots |
| Net investment and gain | Prudent adds the cost of units held and its unrealised gain only |

Footnote that must appear on every page showing a figure that includes Prudent:
> Includes Prudent holdings calculated on units currently held. Prudent redemptions and switch-outs are not included
> in any year, so these figures are not fully on an all-transactions basis.

Past years can change: if Prudent units are redeemed later, they drop out of earlier 31 March values and XIRR in the
next report. Keep each issued report, and do not expect a new one to restate it exactly.

## Step 2. Check the files belong together
Same family (PAN or CRM household). Each statement starts before the first investment. Note every statement date.
The same money must not appear twice (two platforms reporting one folio).

## Step 3. Read the files
`detect(text)` picks the format from content (`pdftotext -layout`). `PARSERS[format](text)` returns the rows.
Prudent rows carry `basis = "units_held"`; `prudent_printed_xirr(text)` returns Prudent's own figure.
An unknown format or transaction type stops the run. Never default.

## Step 4. Reconcile before calculating (any failure blocks the report)
1. Number of dated lines equals number of parsed rows.
2. Running units after each row equal the printed balance, and the closing balance equals the printed units.
3. Sum of holding values equals the account and grand totals (tolerance Rs 1).
4. Switch in total equals switch out total.
5. Value less first-in-first-out cost (units x purchase NAV) equals the printed gain for growth holdings.
6. ProAffluence ledger: each scheme's opening balance is zero (otherwise the statement starts too late), and net
   invested and current value equal the MF overview totals.
7. Prudent (checks 2, 4 and 5 do not apply): lots add up to each scheme total and the grand total for amount, units
   and value (tolerance 1), and our XIRR is within 0.02 point of the printed "XIRR-Since Beginning".

## Step 5. Classify each scheme
`classify(name)` gives sub category and class: Debt, Equity, Hybrid, Commodity. PMS is its own class and is never
counted as equity. An unmatched scheme stops the run; confirm it against AMFI and add a rule. Order matters
(for example "Banking and PSU Debt" must be tested before sector words).

## Step 6. Sign every cash flow
| Type | Sign |
|---|---|
| New or additional investment, SIP, switch in, STP in | negative |
| Redemption, SWP, switch out, STP out, dividend paid out | positive |
| Dividend reinvestment, bonus, split, pledge, unpledge | no flow |
| Reversal or rejection (for example "SIP Reversal") | opposite sign and units of the entry it undoes |

An STP is a redemption (STP out) from one scheme and a purchase (STP in) of another. FundsIndia labels it Switch Out
and Switch In. Use the amount as printed:
- STT: charged on selling equity-oriented schemes, including an STP or switch out of one. The printed amount is
  already net of it. Do not deduct it again.
- Stamp duty: already inside the purchase amount, including STP in.
- TDS on dividends: the printed payout is already net.

At family or member level both legs of a switch cancel. Closing value is positive.
Flag purchases dated after July 2020 with no stamp duty: they look like units transferred in. Ask for the original
dates and cost, because returns otherwise start from the transfer date.

## Step 7. Value each 31 March
For Prudent use held lots only (Step 1).

Units held on that date (sum of unit movements) x AMFI NAV dated 31 March. Include schemes redeemed later.
If the scheme has no NAV dated 31 March (non-working day), take its closest earlier NAV, never a later one. Choose
the date scheme by scheme: many funds publish a 31 March NAV even on a holiday, and that one is then used.
If the closest earlier NAV is more than 7 days old, stop and check the scheme mapping. The same rule applies to any
other valuation date.
NAV source: github.com/captn3m0/historical-mf-data, release file `funds.db.zst`. Match a scheme to its AMFI code by
requiring its transaction NAVs to agree (redemptions can differ by exit load) and the same growth or IDCW option.

## Step 8. Returns
- Money under one year old: absolute return, (value + money received - purchases) / purchases. Mark with ^.
- One year or more: XIRR on all dated flows plus closing value.
- Full financial year: XIRR of opening value (negative), flows in the year, closing value.
- Part year (first year, current year): Modified Dietz, marked ^.
- No XIRR for MF and PMS combined, and never average two XIRRs.
- Prudent: pool its held-lot flows with the other platforms' flows and solve once (Step 1).

## Step 9. PMS
One row per account exactly as printed: contribution, value, profit or loss, withdrawal, 1m or MTD, 3m or QTD,
since inception (label IRR or TWRR), benchmark. Absolute % = (value + withdrawal - contribution) / contribution.
Do not recalculate returns and do not build yearly PMS figures.

## Step 10. Build the report
1. Page 1: header; portfolio at a glance (MF, PMS, total: net investment, value, gain; XIRR for MF only);
   mutual funds year wise (value on 31/03, new investments, redemptions and payouts, XIRR, totals, net investment);
   PMS rows; asset allocation (Debt, Equity, Hybrid, PMS, plus Commodity if held on a shown date); member wise; footnotes.
2. MF summary by sub category, holdings with units.
3. Schemes fully redeemed or switched out.
4. PMS factsheets, unchanged.

No stock section. No Portfolio column. Net investment = new money in - redemptions - dividends paid.
Gain = value - net investment. New investments exclude switches.
Prudent holdings are part of every mutual fund total, year-wise row, allocation and member figure. Add the footnote
from Step 1 wherever they are included.

## Step 11. Review before issue
Open the workbook first: Checks sheet all zero, no formula errors, returns recomputed independently.
Then view every PDF page. State each as-on date. List what is still open.

## Step 12. Comparing with the platform's own XIRR
The report figure is standard XIRR, on all transactions except for Prudent money (units held only), with the closing value dated at the NAV date. The
platform figure is a cross-check. First find out what the platform's figure covers.

| Platform report | What it says it covers | Result in the sample tested |
|---|---|---|
| FundsIndia valuation | Units still held only; absolute below one year | Differences in some schemes and members |
| ProAffluence MF overview | "Lifetime XIRR (All Transactions)" | Total and all 4 schemes match to 0.01. No redemptions in this sample |
| Prudent valuation | XIRR since beginning, on units held | Our XIRR on the same lots matches (13.22%) |

Prudent: compare only with "XIRR-Since Beginning" (13.22% in the sample). Its "Portfolio CAGR" (13.09%) and the
per-scheme "Ret CAGR" are weighted lot figures, not XIRR.

For Prudent only steps 1, 2 and 4 apply. Reconcile in this order, per member, and keep the table in the workbook's Checks sheet:
1. Platform printed figure.
2. Our XIRR on the same units and same date. A gap here is the platform's method.
3. All transactions, same date. The change from step 2 is redemptions, switches and dividends.
4. Report figure at the report date. The change from step 3 is the date, and absolute instead of XIRR below one year.

FundsIndia: every lot-level return reproduced exactly as (value / invested) ^ (365 / days) - 1. Most scheme figures
matched standard XIRR on the same lots; 8 of 27 differed by more than 0.10 point and could not be reproduced. It also
annualises some member totals only a few months old. Ask FundsIndia for its formula before explaining those gaps.

## Test values
| Case | Expected |
|---|---|
| FundsIndia full ledger sample | 846 rows, 78 holdings, no unit breaks, since-inception XIRR 8.11% |
| Prudent valuation sample, 4 schemes, 60 lots, on 01-12-2026 | invested 1,500,000, value 1,630,571.90, XIRR 13.22% as printed |
| FundsIndia valuation sample, 304 lots | value 18,948,822.79; XIRR 10.09% |
| ProAffluence ledger sample, value 1,339,787.23 on 01-12-2026 | 46 cash flows, XIRR 16.33% |
| ProAffluence second sample (SIPs with 4 reversals), value 8,353,428.87 on 01-12-2026 | 272 rows, net invested 3,300,000, XIRR 19.48% as printed by the platform |
