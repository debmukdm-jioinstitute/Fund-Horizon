# ruff: noqa: E701, E702, E741
# The ported reference keeps the boss's original one-line style; do not reformat it.
"""MF statement parsers: FundsIndia full ledger and valuation, ProAffluence ledger, Prudent valuation.
Ported faithfully from the boss's reference statement_parsers.py (methodology step 3).
Input: `pdftotext -layout` text. Sign: invested < 0, received > 0. Redeemed history exists only in the transaction ledgers.

Additions in this module (not in the reference): prudent_printed_xirr(),
Abakkus PMS detection/routing (Bug 2: an Abakkus factsheet must report TWRR
as a PMS account, never through the generic table path), a WealthSpectrum
PMS factsheet parser, route_statement(), and the direct-equity guard
(Bug 1: an INE ISIN is a listed share and is never matched to an MF
scheme code). Money stays float inside the parsers, exactly as in the
reference; Decimal conversion happens at the calculator boundary in
xirr_core, not by rewriting parser maths."""
import re
from datetime import datetime, timedelta

num = lambda s: float(s.replace(",", "").replace("₹", ""))
day = lambda s, f="%d-%m-%Y": datetime.strptime(s, f).date()

SUBCATEGORY = [  # (pattern on scheme name, sub category, asset class); first match wins
    (r"gold|silver", "Gold / Silver FoF", "Commodity"),
    (r"banking (and|&) psu", "Banking and PSU", "Debt"),
    (r"liquid", "Liquid", "Debt"), (r"money market", "Money Market", "Debt"), (r"gilt", "Gilt", "Debt"),
    (r"multi asset", "Multi Asset Allocation", "Hybrid"),
    (r"aggressive hybrid|equity ?& ?debt", "Aggressive Hybrid", "Hybrid"),
    (r"natural res|comma|commodit|pharma|health|technology|infra|bank|consum", "Sectoral / Thematic", "Equity"),
    (r"elss|tax saver", "ELSS (Tax Saver)", "Equity"), (r"large ?(&|and) ?mid", "Large & Mid Cap", "Equity"),
    (r"small ?cap", "Small Cap", "Equity"), (r"mid ?cap", "Mid Cap", "Equity"), (r"multi ?cap", "Multi Cap", "Equity"),
    (r"flexi ?cap", "Flexi Cap", "Equity"), (r"large ?cap", "Large Cap", "Equity"), (r"focused", "Focused", "Equity"),
    (r"value", "Value", "Equity"), (r"contra", "Contra", "Equity"),
]

def classify(scheme):
    for pattern, sub, asset in SUBCATEGORY:
        if re.search(pattern, scheme, re.I):
            return sub, asset
    raise ValueError(f"No category for scheme: {scheme}. Confirm against AMFI before reporting.")

def detect(text):
    if "Wealth India" in text and "Transaction Details" in text: return "fundsindia_ledger"
    if "Transaction Wise" in text and "Fundsindia" in text: return "fundsindia"
    if "MF Transaction Report" in text: return "proaffluence_ledger"
    if "Client Wise Valuation Report" in text: return "prudent"
    if "abakkus" in text.lower(): return "abakkus_pms"
    if "wealthspectrum" in text.lower(): return "pms_factsheet"
    raise ValueError("Unknown statement format")


def prudent_printed_xirr(text):
    """Prudent's own printed figure: the number after 'XIRR-Since Beginning'.

    Returns the figure in percent (13.22 means 13.22%). Raises ValueError
    when the figure is not printed, so a missing figure is never guessed.
    """
    m = re.search(r"XIRR\s*[-–]?\s*Since Beginning[^0-9\-]*(-?[\d,]+\.\d+)\s*%", text)
    if not m:
        m = re.search(r"XIRR-Since Beginning\s*:?\s*(-?[\d,]+\.\d+)", text)
    if not m:
        raise ValueError("Prudent printed XIRR-Since Beginning not found")
    return float(m[1].replace(",", ""))


def parse_abakkus(text):
    """Abakkus PMS account factsheet: a PMS account reporting TWRR, never
    the generic table path. Contribution / withdrawal / profit / portfolio
    value plus the TWRR 'Since Inception' figure. Raises ValueError when
    the contribution or value is not printed."""
    t = re.sub(r"[ \t]+", " ", text)
    inv = re.search(r"(?im)^\s*(?:Total\s+)?(?:Contribution|Capital\s+Contributed|Amount\s+Invested)\s*:?\s*₹?\s*(-?[\d,]+(?:\.\d+)?)", t)
    val = re.search(r"(?im)^\s*(?:Net\s+)?(?:Portfolio|Closing|Current|Market)\s+Value\s*(?:\([\d/.-]+\))?\s*:?\s*₹?\s*(-?[\d,]+(?:\.\d+)?)", t)
    if not (inv and val):
        raise ValueError("Abakkus factsheet: contribution or portfolio value not printed")
    wd = re.search(r"(?im)^\s*Withdrawals?\s*:?\s*₹?\s*(-?[\d,]+(?:\.\d+)?)", t)
    pl = re.search(r"(?im)^\s*Profit\s*/?\s*Loss\s*:?\s*₹?\s*(-?[\d,]+(?:\.\d+)?)", t)
    twrr = re.search(r"(?im)^\s*Since\s+Inception\b.*?(?:TWRR)?\s*:?\s*(-?[\d,]+\.\d+)\s*%", t)
    if twrr is None:
        twrr = re.search(r"TWRR\s*\(?Since\s+Inception\)?\s*:?\s*(-?[\d,]+\.\d+)\s*%", t)
    on = re.search(r"As\s+(?:of|on)\s*(\d{1,2}/\d{1,2}/\d{2,4}|\d{1,2}-[A-Za-z]{3}-\d{4})", t)
    contribution, value = num(inv[1]), num(val[1])
    withdrawal = num(wd[1]) if wd else 0.0
    profit = num(pl[1]) if pl else value + withdrawal - contribution
    return {"kind": "pms", "provider": "Abakkus", "return_basis": "TWRR",
            "contribution": contribution, "withdrawal": withdrawal,
            "profit": profit, "value": value,
            "twrr_since_inception": float(twrr[1].replace(",", "")) if twrr else None,
            "as_on": on[1] if on else ""}


def parse_pms_factsheet(text):
    """WealthSpectrum PMS factsheet: Portfolio Summary (contribution,
    withdrawal, profit/loss, portfolio value) plus Performance (IRR) rows.
    The labels may be stacked in one block with the amounts in the next;
    re-pair them before reading. Raises ValueError when the contribution
    or value is not printed."""
    t = re.sub(r"[ \t]+", " ", text)
    m = re.search(r"(?is)Contribution\s+Withdrawal\s+Profit\s*/?\s*Loss\s+(Portfolio\s+Value\s*(?:\([\d/.-]+\))?)\s+"
                  r"(-?[\d,]+(?:\.\d+)?)\s+(-?[\d,]+(?:\.\d+)?)\s+(-?[\d,]+(?:\.\d+)?)\s+(-?[\d,]+(?:\.\d+)?)", t)
    if m:
        t = t[:m.start()] + f"\nContribution {m[2]}\nWithdrawal {m[3]}\nProfit/Loss {m[4]}\n{m[1]} {m[5]}\n" + t[m.end():]
    inv = re.search(r"(?im)^\s*(?:Total\s+)?(?:Contribution|Capital\s+Contributed|Amount\s+Invested)\s*:?\s*₹?\s*(-?[\d,]+(?:\.\d+)?)", t)
    val = re.search(r"(?im)^\s*(?:Net\s+)?(?:Portfolio|Closing|Current|Market)\s+Value\s*(?:\([\d/.-]+\))?\s*:?\s*₹?\s*(-?[\d,]+(?:\.\d+)?)", t)
    if not (inv and val):
        raise ValueError("PMS factsheet: contribution or portfolio value not printed")
    wd = re.search(r"(?im)^\s*Withdrawals?\s*:?\s*₹?\s*(-?[\d,]+(?:\.\d+)?)", t)
    pl = re.search(r"(?im)^\s*Profit\s*/?\s*Loss\s*:?\s*₹?\s*(-?[\d,]+(?:\.\d+)?)", t)
    irr = re.search(r"(?im)^\s*Since\s+Inception\b.*?(?:IRR)?\s*:?\s*(-?[\d,]+\.\d+)\s*%", t)
    on = re.search(r"As\s+(?:of|on)\s*(\d{1,2}/\d{1,2}/\d{2,4}|\d{1,2}-[A-Za-z]{3}-\d{4})", t)
    contribution, value = num(inv[1]), num(val[1])
    withdrawal = num(wd[1]) if wd else 0.0
    profit = num(pl[1]) if pl else value + withdrawal - contribution
    return {"kind": "pms", "provider": "WealthSpectrum", "return_basis": "IRR",
            "contribution": contribution, "withdrawal": withdrawal,
            "profit": profit, "value": value,
            "irr_since_inception": float(irr[1].replace(",", "")) if irr else None,
            "as_on": on[1] if on else ""}


def route_statement(text):
    """Detect a statement and route it to its parser.

    Returns (format, result, routing) where routing is {"kind": ...,
    "return_basis": ...}. PMS factsheets route to kind "pms" with their
    printed basis (TWRR for Abakkus, IRR for WealthSpectrum) and never to
    the generic table path. Raises ValueError on an unknown format.
    """
    fmt = detect(text)
    if fmt == "abakkus_pms":
        return fmt, parse_abakkus(text), {"kind": "pms", "return_basis": "TWRR", "generic_table": False}
    if fmt == "pms_factsheet":
        return fmt, parse_pms_factsheet(text), {"kind": "pms", "return_basis": "IRR", "generic_table": False}
    if fmt == "prudent":
        return fmt, parse_prudent(text), {"kind": "mf", "return_basis": "XIRR", "generic_table": False}
    return fmt, PARSERS[fmt](text), {"kind": "mf", "return_basis": "XIRR", "generic_table": False}


def is_direct_equity(row):
    """True when the row is a listed share: an INE ISIN (mutual funds are INF)."""
    return str(row.get("isin") or "").upper().startswith("INE")


def direct_equity_guard(row, scheme_match=None):
    """Bug 1 guard: a direct-equity row stays Direct Equity and is never
    matched to an MF scheme code, even when its share name collides with a
    fund name (scheme_match returns True) or a provider registry matches.

    Returns a copy of the row with asset_class "Direct Equity" and code
    cleared when the ISIN starts with INE; otherwise returns the row
    unchanged. Mirrors the live engine's classify_row order (INE checked
    before any scheme match) and client_report's INE guard that clears
    the AMFI code.
    """
    out = dict(row)
    if is_direct_equity(out):
        out["asset_class"] = "Direct Equity"
        out["category"] = "Direct Equity"
        out["code"] = None
    return out

def parse_fundsindia(text):
    row = re.compile(r"^\s*(\d+)\s+(\S+)\s+([\d,]+\.\d\d)\s+(\d\d-\d\d-\d{4})\s+([\d,.]+)\s+([\d,.]+)\s+([\d,.]+)\s+(\d+)\s+([\d,.]+)\s+([\d,]+\.\d\d)\s")
    scheme, out, previous = None, [], {}
    for line in text.splitlines():
        m = re.match(r"^\s*(\S.*?)\s{2,}Unrealised Gain", line)
        if m: scheme = m[1].strip(); continue
        m = row.match(line)
        if not m: continue
        key, balance = (scheme, m[2]), num(m[7])
        units = round(balance - previous.get(key, 0), 4); previous[key] = balance
        bought = day(m[4])
        out.append(dict(serial=int(m[1]), scheme=scheme, folio=m[2], date=bought, amount=-num(m[3]), units=units,
                        value=num(m[10]), purchase_nav=num(m[6]), value_date=bought + timedelta(int(m[8]))))
    if [r["serial"] for r in out] != list(range(1, len(out) + 1)):
        raise ValueError("Rows missing: serial numbers are not continuous")
    return out

def parse_proaffluence_ledger(text):
    row = re.compile(r"^\s*(\d+)\s+(.+?)\s{2,}(\d\d-\d\d-\d{4})\s+₹([\d,]+)\s+([\d,.]+)\s+([\d,.]+)\s+([\d,.]+)")
    no_flow = ("pledg", "unpledg", "bonus", "reinvest", "split")
    money_in = ("purchase", "sip", "stp in", "switch in", "new fund")
    money_out = ("redemption", "swp", "stp out", "switch out", "payout")
    scheme, out, running = None, [], 0.0
    for line in text.splitlines():
        m = re.match(r"^\s*(\S.*?)\s*\|\s*(INF\w{9})", line)
        if m: scheme = m[1]; continue
        if m := re.match(r"^\s*Opening balance\s+\S+\s+₹[\d,.]+\s+[\d,.]+\s+([\d,.]+)", line):
            if num(m[1]): raise ValueError(f"Opening units not zero, statement starts too late: {scheme}")
            running = 0.0; continue
        m = row.match(line)
        if not m: continue
        kind = m[2].strip().lower()
        if any(k in kind for k in no_flow):                      # no cash, but units may move
            running = num(m[7]); continue
        base = re.sub(r"\s*(reversal|rejection)\s*", " ", kind).strip()
        if any(k in base for k in money_out): sign = 1
        elif any(k in base for k in money_in): sign = -1
        else: raise ValueError(f"Unknown transaction type: {m[2]}")
        if base != kind: sign = -sign                            # a reversal undoes the original entry
        units, balance = -sign * num(m[6]), num(m[7])
        running += units
        if abs(running - balance) > 0.002: raise ValueError(f"Unit balance break: {scheme} {m[3]}")
        out.append(dict(scheme=scheme, date=day(m[3]), type=m[2].strip(), amount=sign * num(m[4]),
                        units=units, balance_units=balance))
    dated = sum(bool(row.match(l)) for l in text.splitlines())
    skipped = sum(bool((m := row.match(l)) and any(k in m[2].lower() for k in no_flow)) for l in text.splitlines())
    if dated - skipped != len(out): raise ValueError("Rows missing")
    return out

def parse_prudent(text):
    row = re.compile(r"^\s*(\d\d \w{3} \d{4})\s+(\S+)\s+([\d,]+\.\d\d)\s+([\d,.]+)\s+([\d.]+)\s+([\d,.]+)\s+([\d.]+)\s+([\d,]+\.\d\d)")
    scheme, out = None, []
    for line in text.splitlines():
        m = re.match(r"^\s*(\S.*?)\s*# ISIN: (\w+) # Folio: (\S+)", line)
        if m: scheme, folio = m[1], m[3]; continue
        m = row.match(line)
        if m:
            out.append(dict(scheme=scheme, folio=folio, date=day(m[1], "%d %b %Y"), type=m[2],
                            amount=-num(m[3]), units=num(m[6]), value=num(m[8])))
    return out

def parse_fundsindia_ledger(text):
    """FundsIndia full transaction statement. Returns (rows, holdings). Raises if units do not tie.
    amount: investor sign. paid: the amount as printed, positive. cost basis keeps stamp duty."""
    n = r"-?[\d,]*\.?\d+"
    row = re.compile(rf"^\s*(\d\d/\d\d/\d{{4}})\s+(.+?)\s{{2,}}(-?[\d,]+\.\d\d)\s+({n})\s+({n})\s+({n})\s+({n})\s+({n})\s+({n})\s*$")
    sign = {"New Investment": -1, "Additional Investment": -1, "Switch In": -1,
            "Redemption": 1, "Switch Out": 1, "Dividend Payout": 1}
    account = folio = key = None
    rows, holdings, running = [], {}, {}
    for line in text.splitlines():
        if m := re.search(r"Account name\(s\)\s*:\s*(.+)", line): account = m[1].strip(); continue
        if m := re.search(r"Folio Number\s*:\s*(\S+)", line): folio = m[1]; continue
        if m := re.search(r"Scheme Name\s*:\s*(.+?)\s{2,}NAV as on\s*([\d/]+)\s*:\s*([\d,.]+)", line):
            key = (account, folio, m[1].strip())
            holdings[key] = dict(account=account, member=account.split("/")[0].strip(), folio=folio,
                                 scheme=key[2], nav_date=day(m[2], "%d/%m/%Y"), nav=num(m[3]))
            continue
        if m := row.match(line):
            kind = m[2].split(" - ")[0].strip()
            if kind not in sign: raise ValueError(f"Unknown transaction type: {m[2]}")
            amount, units, balance = abs(num(m[3])), num(m[8]), num(m[9])
            running[key] = running.get(key, 0) + units
            if abs(running[key] - balance) > 0.002: raise ValueError(f"Unit balance break: {key} {m[1]}")
            h = holdings[key]
            rows.append(dict(account=h["account"], member=h["member"], folio=h["folio"], scheme=h["scheme"],
                             date=day(m[1], "%d/%m/%Y"), type=kind, paid=amount, amount=sign[kind] * amount,
                             stamp=num(m[4]), price=num(m[7]), units=units, balance_units=balance))
            continue
        if m := re.search(r"Current Unit Balance\s*:\s*([\d,.]+)", line): holdings[key]["units"] = num(m[1])
        if m := re.search(r"Current Market Value as on.*?Rs\.\s*([\d,.]+)\s+Gain/Loss:\s*Rs\.\s*(-?[\d,.]+)", line):
            holdings[key].update(value=num(m[1]), gain=num(m[2]))
    dated = sum(bool(re.match(r"^\s*\d\d/\d\d/\d{4}\s", l)) for l in text.splitlines())
    if dated != len(rows): raise ValueError(f"{dated - len(rows)} dated lines not parsed")
    for k, h in holdings.items():
        if abs(running.get(k, 0) - h["units"]) > 0.002: raise ValueError(f"Closing units do not tie: {k}")
    return rows, list(holdings.values())

PARSERS = {"fundsindia_ledger": parse_fundsindia_ledger, "fundsindia": parse_fundsindia, "proaffluence_ledger": parse_proaffluence_ledger, "prudent": parse_prudent,
           "abakkus_pms": parse_abakkus, "pms_factsheet": parse_pms_factsheet}
