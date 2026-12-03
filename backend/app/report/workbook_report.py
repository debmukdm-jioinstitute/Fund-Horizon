"""Client report 2.0: the Summary Report workbook (Dashboard / Holdings / Transactions / Year End / PMS / Checks) is the
single source of truth. It is turned into the same Report payload the 1.0 builder, preview and PDF already use, and the
workbook's own FY table replaces the engine's recomputed one, so the report can never disagree with the Excel."""
from __future__ import annotations

import io
from datetime import date, datetime
from typing import Any

from openpyxl import load_workbook

SHEETS = ("Dashboard", "Holdings", "Transactions", "PMS", "Checks")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _iso(v: Any) -> str:
    if isinstance(v, datetime):
        return v.date().isoformat()
    if isinstance(v, date):
        return v.isoformat()
    s = str(v or "").strip()
    if len(s) == 10 and s[2] == "-" and s[5] == "-":  # dd-mm-yyyy
        return f"{s[6:]}-{s[3:5]}-{s[:2]}"
    return s[:10]


def _long(iso: str) -> str:  # 2026-12-02 -> 02 Dec 2026 (the format the rest of the report uses)
    return f"{iso[8:10]} {MONTHS[int(iso[5:7]) - 1]} {iso[:4]}" if len(iso) == 10 else iso


def _f(v: Any) -> float | None:
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _table(ws, header_row: int, last_col: int) -> list[dict[str, Any]]:
    heads = [str(c.value or "").strip() for c in ws[header_row][:last_col]]
    out = []
    for r in ws.iter_rows(min_row=header_row + 1, max_col=last_col, values_only=True):
        if r[0] in (None, "") or str(r[0]).strip().lower() == "total":
            if r[0] is None:
                break
            continue
        out.append(dict(zip(heads, r)))
    return out


def _block(ws, title: str) -> int:
    """Row of the cell whose text starts with `title` in column A (the Dashboard has titled blocks)."""
    for i, (v,) in enumerate(ws.iter_rows(max_col=1, values_only=True), 1):
        if isinstance(v, str) and v.strip().upper().startswith(title.upper()):
            return i
    raise ValueError(f"Dashboard block not found: {title}")


def is_summary_workbook(data: bytes) -> bool:
    if not data.startswith(b"PK"):
        return False
    try:
        return set(SHEETS) <= set(load_workbook(io.BytesIO(data), read_only=True).sheetnames)
    except Exception:  # a docx/pptx/other zip is simply not one
        return False


def parse_workbook(data: bytes) -> dict[str, Any]:
    wb = load_workbook(io.BytesIO(data), data_only=True, read_only=False)
    missing = [s for s in SHEETS if s not in wb.sheetnames]
    if missing:
        raise ValueError("Not a Summary Report workbook, missing sheet(s): " + ", ".join(missing))
    d, hold, tx, pms_ws, chk = (wb[s] for s in SHEETS)
    g = lambda a: d[a].value  # noqa: E731

    # ---- Dashboard blocks -------------------------------------------------------------------------------------------
    inception, valuation = _iso(g("B6")), None
    glance = [{"portfolio": r[0], "net": _f(r[1]), "value": _f(r[2]), "gain": _f(r[3]), "xirr": _f(r[4])}
              for r in d.iter_rows(min_row=_block(d, "PORTFOLIO AT A GLANCE") + 2, max_row=_block(d, "PORTFOLIO AT A GLANCE") + 4, max_col=5, values_only=True)]
    r0 = _block(d, "MUTUAL FUNDS - YEAR WISE")
    since_xirr = _f(d.cell(r0 + 2, 5).value)
    fy = []
    for i, r in enumerate(d.iter_rows(min_row=r0 + 3, max_row=r0 + 9, max_col=5, values_only=True)):
        if not str(r[0]).startswith("FY "):
            break
        # the sheet marks an absolute (under one year) return with a ^ in the cell's number format
        fy.append({"fy": r[0], "value": _f(r[1]), "new": _f(r[2]), "out": _f(r[3]), "xirr": _f(r[4]), "abs": "^" in d.cell(r0 + 3 + i, 5).number_format})
    alloc_r = _block(d, "ASSET ALLOCATION")
    alloc = {r[0]: {"debt": r[1], "equity": r[2], "hybrid": r[3], "pms": r[4]}
             for r in d.iter_rows(min_row=alloc_r + 2, max_row=alloc_r + 8, max_col=5, values_only=True) if str(r[0]).startswith("FY ")}
    m_r = _block(d, "MUTUAL FUNDS - MEMBER WISE")
    members = [{"member": r[0], "net": _f(r[1]), "value": _f(r[2]), "gain": _f(r[3]), "ret": _f(r[4]), "abs": "^" in d.cell(m_r + 2 + i, 5).number_format}
               for i, r in enumerate(d.iter_rows(min_row=m_r + 2, max_col=5, values_only=True)) if r[0] and _f(r[1]) is not None]
    notes = [r[0] for r in d.iter_rows(min_row=m_r + 2 + len(members), max_col=1, values_only=True) if r[0]]
    pms = _table(pms_ws, 1, 15)

    # ---- Holdings + dated flows -> the 1.0 Report rows ----------------------------------------------------------------
    flows: dict[str, list[list[Any]]] = {}
    for r in tx.iter_rows(min_row=2, max_col=14, values_only=True):
        if r[0] and r[12] is not None:  # G date, M investor flow (negative = money out of the client), N holding key
            flows.setdefault(r[13], []).append([_iso(r[6]), round(-float(r[12]), 2)])
    rows, val_dates = [], set()
    for h in _table(hold, 1, 23):
        val_dates.add(_iso(h["NAV date"]))
        ret = _f(h["Return"])
        rows.append({
            "name": h["Scheme"], "folio": str(h["Folio"]), "invested": round(h["Purchases + switch in"] or 0, 2),
            "investments": round(h["Purchases + switch in"] or 0, 2), "div_reinv": 0.0,
            "div_payout": round(h["Received: redeem + switch out + dividend"] or 0, 2),
            "units": _f(h["Units (statement)"]) or 0.0, "nav": _f(h["NAV"]) or 0.0, "value": round(h["Current value"] or 0, 2),
            "ann_ret": round(ret * 100, 2) if ret is not None else 0.0, "asset_class": "Mutual Fund",
            "category": h["Sub category"] or "", "from_date": _iso(h["First date"]), "to_date": _iso(h["NAV date"]),
            "flows": sorted(flows.get(h["Holding key"], [])), "provider": h["Member"],
            "flag": "†" if h["Basis"] == "Absolute" else "",
        })
    for p in pms:
        rows.append({
            "name": p["Strategy"], "folio": p["Account"], "invested": p["Contribution"], "investments": p["Contribution"],
            "div_reinv": 0.0, "div_payout": p["Withdrawal"] or 0, "units": 1.0, "nav": p["Portfolio value"], "value": p["Portfolio value"],
            "ann_ret": round((_f(p["Since inception (as printed)"]) or 0) * 100, 2), "asset_class": "PMS", "category": "PMS Strategy",
            "from_date": _iso(p["Inception"]), "to_date": _iso(p["Statement date"]), "provider": p["Strategy"].split()[0],
            "fy_values": {_iso(p["Statement date"]): p["Portfolio value"]},
        })
    if not rows:
        raise ValueError("The Holdings sheet is empty.")
    valuation = max(val_dates) if val_dates else date.today().isoformat()
    fy_end = lambda label: f"{2000 + int(label[8:10])}-03-31"  # noqa: E731  "FY 2023-24" -> 2024-03-31

    years = []
    for y in fy:
        a, last = alloc.get(y["fy"], {}), y is fy[-1]
        years.append({
            "fy": y["fy"], "end": valuation if last else fy_end(y["fy"]), "value": y["value"], "new": y["new"], "cum_new": None,
            "xirr": {"PORTFOLIO": None if y["xirr"] is None else round(y["xirr"] * 100, 2)},
            "alloc": {"DEBT": round((a.get("debt") or 0) * 100 + (a.get("hybrid") or 0) * 100, 4),
                      "EQUITY": round((a.get("equity") or 0) * 100 + (a.get("pms") or 0) * 100, 4), "OTHER": 0.0} if a else None,
            "rep": [], "part": [], "partial": None, "gaps": [], "abs": y["abs"],
        })
    fy_block = {
        "inception": inception, "from": inception, "to": valuation, "years": years, "exact": True,
        "since": {"PORTFOLIO": None if since_xirr is None else round(since_xirr * 100, 2)}, "since_rep": [],
        "net_new": next((_f(r[2]) for r in d.iter_rows(min_row=r0 + 3, max_row=r0 + 14, max_col=3, values_only=True)
                         if str(r[0]).startswith("Net investment")), None),
        "classes": [], "header": {"group_head": g("B3"), "family_member": g("B4"), "category": g("B5")}, "schemes": [], "reported": False, "partial": [],
    }
    checks = [{"check": r[0], "statement": _f(r[1]), "ours": _f(r[2]), "diff": _f(r[3])}
              for r in chk.iter_rows(min_row=2, max_row=9, max_col=4, values_only=True) if r[0]]
    return {
        "report": {
            "client": {"name": g("B3"), "date": _long(valuation), "arn": "345439", "phone": "", "inception": _long(inception), "timeframe": ""},
            "xirr": None if since_xirr is None else round(since_xirr * 100, 2), "rows": rows, "factsheets": [], "dashboard": None,
            "net_investment": next((g_["net"] for g_ in glance if g_["portfolio"] == "Total"), None),
        },
        "fy": fy_block,
        "wb": {
            "title": g("A1"), "group_head": g("B3"), "family": g("B4"), "category": g("B5"), "inception": g("B6"), "report_date": g("B7"),
            "glance": glance, "fy": fy, "since_xirr": since_xirr, "alloc": alloc, "members": members, "pms": pms,
            "notes": notes, "checks": checks, "valuation": valuation,
        },
    }


def apply_workbook_fy(report: dict[str, Any], fy_block: dict[str, Any]) -> None:
    """After the 1.0 engine has built its matrices, the workbook's FY table replaces the recomputed one."""
    (report.setdefault("matrices", {}) or {})["fy"] = fy_block
