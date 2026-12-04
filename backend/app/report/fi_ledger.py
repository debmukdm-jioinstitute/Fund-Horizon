"""FundsIndia full transaction statement ("Wealth India ... Transaction Details"): per account/folio/scheme dated rows, running unit
balance and the closing holding. Any break (unknown type, unit balance, closing units, unparsed dated line) raises: no report from a
ledger that does not tie."""
import re
from collections import deque
from datetime import datetime

from app.engine.cas import tx_cashflow

_N = r"-?[\d,]*\.?\d+"
_ROW = re.compile(rf"^\s*(\d\d/\d\d/\d{{4}})\s+(.+?)\s{{2,}}(-?[\d,]+\.\d\d)\s+({_N})\s+({_N})\s+({_N})\s+({_N})\s+({_N})\s+({_N})\s*$")
_num = lambda s: float(s.replace(",", ""))  # noqa: E731
_iso = lambda s: datetime.strptime(s, "%d/%m/%Y").date().isoformat()  # noqa: E731


def is_ledger(text: str) -> bool:
    return "Wealth India" in text and "Transaction Details" in text


def parse(text: str) -> list[dict]:
    """One dict per holding: account, member, folio, scheme, nav_date, nav, units, value, flows [(iso, signed amount)], lots [(iso, units)]."""
    account = folio = key = None
    held: dict[tuple, dict] = {}
    switch = {"IN": 0.0, "OUT": 0.0}
    n_switch = 0
    for line in text.splitlines():
        if m := re.search(r"Account name\(s\)\s*:\s*(.+)", line):
            account = m[1].strip()
        elif m := re.search(r"Folio Number\s*:\s*(\S+)", line):
            folio = m[1]
        elif m := re.search(r"Scheme Name\s*:\s*(.+?)\s{2,}NAV as on\s*([\d/]+)\s*:\s*([\d,.]+)", line):
            key = (account, folio, m[1].strip())
            held[key] = dict(account=account, member=(account or "").split("/")[0].strip(), folio=folio, scheme=key[2], nav_date=_iso(m[2]), nav=_num(m[3]), flows=[], lots=[], _run=0.0, _dated=0, _fifo=deque())
        elif m := _ROW.match(line):
            if key is None:
                raise ValueError(f"Ledger row before any scheme header: {m[1]}")
            h = held[key]
            kind = m[2].split(" - ")[0].strip()
            cash = tx_cashflow(kind, _num(m[3]))  # unknown type raises
            if kind.upper() in ("SWITCH IN", "SWITCH OUT"):
                switch[kind.upper().split()[1]] += abs(_num(m[3]))
                n_switch += 1
            units, bal = _num(m[8]), _num(m[9])
            h["_run"] = round(h["_run"] + units, 6)
            if abs(h["_run"] - bal) > 0.002:
                raise ValueError(f"Unit balance break: {key} {m[1]}")
            if cash:
                h["flows"].append((_iso(m[1]), round(-cash, 2)))  # report convention: money invested positive, money back negative
            if units:
                h["lots"].append((_iso(m[1]), units))
                if units > 0:
                    h["_fifo"].append([units, _num(m[7])])
                else:  # a sale uses the oldest units first
                    need = -units
                    while need > 1e-9 and h["_fifo"]:
                        take = min(need, h["_fifo"][0][0])
                        h["_fifo"][0][0] -= take
                        need -= take
                        if h["_fifo"][0][0] <= 1e-9:
                            h["_fifo"].popleft()
            h["_dated"] += 1
        elif key and (m := re.search(r"Current Unit Balance\s*:\s*([\d,.]+)", line)):
            held[key]["units"] = _num(m[1])
        elif key and (m := re.search(r"Current Market Value as on.*?Rs\.\s*([\d,.]+)", line)):
            held[key]["value"] = _num(m[1])
            if g := re.search(r"Gain/Loss:\s*Rs\.\s*(-?[\d,.]+)", line):
                held[key]["_gain"] = _num(g[1])
    dated = sum(bool(re.match(r"^\s*\d\d/\d\d/\d{4}\s", ln)) for ln in text.splitlines())
    if dated != sum(h["_dated"] for h in held.values()):
        raise ValueError(f"{dated - sum(h['_dated'] for h in held.values())} dated ledger lines were not parsed")
    for k, h in held.items():
        if "units" not in h or "value" not in h:
            raise ValueError(f"Closing units or value missing: {k}")
        if abs(h["_run"] - h["units"]) > 0.002:
            raise ValueError(f"Closing units do not tie: {k}")
        # reconciliation 5: value less first-in-first-out cost (units x purchase NAV) equals the printed gain; growth holdings only
        # (an IDCW holding's printed gain includes payouts, so it cannot be tied this way)
        if "_gain" in h and h["units"] > 0 and not re.search(r"(?i)idcw|dividend|payout|bonus", h["scheme"]):
            cost = sum(u * p for u, p in h["_fifo"])
            if abs(h["value"] - cost - h["_gain"]) > max(1.0, 0.0005 * cost):
                raise ValueError(f"Value less FIFO cost {h['value'] - cost:,.2f} does not equal the printed gain {h['_gain']:,.2f}: {k}")
        # cost of the units still held: for a holding with money out (redemption / switch out) this is the invested
        # figure the report shows, not net cash (net cash counts gains already switched out as if still in this fund).
        h["fifo_cost"] = round(sum(u * p for u, p in h["_fifo"]), 2)
    # reconciliation 4: both legs of a switch are in the statement. The tolerance scales with the number of
    # switch legs: each leg's amount is units rounded to 3 decimals times NAV, so one leg can differ by ~Rs 1
    # on high-NAV funds and the difference accumulates over hundreds of legs (observed Rs 1.21 over 763 legs
    # on a real statement). A genuinely missing switch leg is at least a few hundred rupees, so this still catches it.
    switch_diff = abs(switch["IN"] - switch["OUT"])
    if switch_diff > max(10.0, 0.05 * n_switch):
        raise ValueError(f"Switch in {switch['IN']:,.2f} does not equal switch out {switch['OUT']:,.2f}")
    if g := re.search(r"Grand Total\s*:\s*([\d,]+\.\d\d)", text):  # reconciliation 3: holding values add up to the printed grand total
        total = sum(h["value"] for h in held.values())
        if abs(total - _num(g[1])) > 1:
            raise ValueError(f"Holding values add to {total:,.2f} but the statement's Grand Total is {g[1]}")
    return [{k: v for k, v in h.items() if not k.startswith("_")} for h in held.values()]
