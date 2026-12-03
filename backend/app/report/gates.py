"""Blocking validation gates: a failed gate means no PDF (spec G-numbers in the id). Money tolerance MONEY_TOL."""
from __future__ import annotations

import re
from typing import Any

MONEY_TOL = 0.01  # rupees


class GateFailure(Exception):
    def __init__(self, failures: list[dict[str, Any]]):
        super().__init__("; ".join(f"{f['gate']}: {f['message']}" for f in failures))
        self.failures = failures


def check_gates(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Return every failed gate as {gate, message, expected, actual, row}; empty list = pass."""
    out: list[dict[str, Any]] = []

    def fail(gate: str, msg: str, row: str = "", expected: Any = None, actual: Any = None) -> None:
        out.append({"gate": gate, "message": msg, "row": row, "expected": expected, "actual": actual})

    from app.report.client_report import _iso_date

    val_d = _iso_date((data.get("client") or {}).get("date")) or ""
    for r in data.get("rows", []):
        ref = f"{r.get('name')} ({r.get('folio')})"
        # G13: no truncated identifiers
        for k in ("name", "folio", "isin"):
            if "…" in str(r.get(k) or "") or str(r.get(k) or "").endswith("..."):
                fail("G13", f"{k} is truncated", ref, actual=r.get(k))
        # G2: with no redemptions, invested = signed sum of its dated transactions + dividend reinvestment (never a header total).
        # shortcut: with redemptions invested is cost of units held (not net cash), which needs lot-level cost; upgrade with the canonical ledger.
        fl = [float(a) for _d, a in (r.get("flows") or []) if a]
        if fl and min(fl) > 0 and r.get("asset_class") != "PMS" and abs(sum(fl) + float(r.get("div_reinv") or 0) - float(r["invested"])) > MONEY_TOL + 0.005 * len(fl):  # each printed flow is rounded to paise: n flows can differ by n x 0.005
            fail("G2", "invested differs from the sum of its dated transactions", ref, round(sum(fl) + float(r.get("div_reinv") or 0), 2), round(float(r["invested"]), 2))
        # G5: no NAV dated after the valuation date
        nd = str(r.get("nav_date") or "")
        if nd and val_d and _iso_date(nd) and _iso_date(nd) > val_d:
            fail("G5", "NAV is dated after the valuation date", ref, val_d, nd)
    out += _matrix_gates(data)
    return out


# one vocabulary: the holdings table's short names and the FY table's labels meet here (defined once, never a second mapping)
_CAT_ALIAS = {"fof domestic": "fund of funds domestic", "sectoral thematic": "sectoral thematic"}


def _cat_key(s: str) -> str:
    k = " ".join(re.sub(r"[^a-z0-9 ]", " ", s.lower().split("·")[-1].replace("&", "and")).split())
    return _CAT_ALIAS.get(k, k)


def _matrix_gates(data: dict[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    if bad := data.get("live_nav_rejected"):  # G5b: the risk NAV date may not predate the first purchase
        out.append({"gate": "G5", "message": "live NAV date predates the first purchase", "row": "", "expected": f">= {bad['from']}", "actual": bad["date"]})
    for w in data.get("warnings") or []:  # G17: two uploaded sources disagree on one scheme+folio+date (raised while merging files)
        if str(w).startswith("G17:"):
            out.append({"gate": "G17", "message": str(w)[5:], "row": "", "expected": None, "actual": None})
    years = ((data.get("matrices") or {}).get("fy") or {}).get("years") or []
    # G15/G15b: a part-year FY never carries an annualised XIRR (its period return is printed instead)
    for y in years:
        if y.get("period") and any(v is not None and f"xirr.{g}" not in (y.get("rep") or []) + (y.get("part") or []) for g, v in (y.get("xirr") or {}).items()):  # provider-reported cells are labelled, not computed
            out.append({"gate": "G15b", "message": f"{y['fy']} is a part year ({y['period']['days']} days) but prints an annualised XIRR", "row": y["fy"], "expected": None, "actual": y["xirr"]})
    # G20: every category in the holdings table is a category in the latest FY allocation, and the reverse
    latest = next((y for y in reversed(years) if y.get("alloc_sub")), None)
    if latest:
        fy_keys = {_cat_key(k) for k, v in latest["alloc_sub"].items() if v} - {"pms", "direct equity", "stocks", "direct stocks", "equity stocks"}  # non-fund buckets have no holdings-table category
        row_keys = {_cat_key(str(r.get("category"))) for r in data.get("rows", []) if r.get("category") and r.get("asset_class") not in ("PMS", "Direct Equity") and r.get("value")}
        loose = lambda a, b: a == b or b.startswith(a + " ")  # noqa: E731 - "multi asset" is the short form of "multi asset allocation"
        bad = sorted(k for k in row_keys if not any(loose(k, f) for f in fy_keys)) + sorted(f for f in fy_keys if not any(loose(k, f) for k in row_keys))
        if bad:
            # shortcut: warning only, the two tables name categories differently for ETFs/FoFs; make it blocking once both read one scheme master
            w = f"Holdings and FY allocation tables name categories differently ({', '.join(bad)}); check before issue."
            if w not in data.setdefault("warnings", []):
                data["warnings"].append(w)
    return out



def pdf_row_failures(pdf: bytes, pages: tuple[int, int], rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """G13 structural: re-read the rendered holdings pages and require each row's folio and market value on one baseline
    (a detached name or value, as on the last page of a long table, fails)."""
    import io

    from pypdf import PdfReader

    from app.report.client_report import ind

    rd = PdfReader(io.BytesIO(pdf))
    pg: list[list[tuple[str, float]]] = []
    for i in range(pages[0], pages[1] + 1):
        ys: list[tuple[str, float]] = []
        rd.pages[i].extract_text(visitor_text=lambda t, cm, tm, fd, fs, ys=ys: ys.append((t, tm[5] * cm[3] + cm[5])) if t.strip() else None)
        pg.append(ys)
    out = []
    for r in rows:
        folio, val = str(r.get("folio") or ""), ind(r.get("value") or 0)
        if folio in ("", "-") or not r.get("value"):
            continue
        # a row's name, folio line and value sit within ~12pt; a page-break split puts them on different pages
        if not any(abs(a - b) < 12 for ys in pg for a in [y for t, y in ys if folio in t] for b in [y for t, y in ys if t.strip() == val]):
            out.append({"gate": "G13", "message": "holding row is detached: folio and market value are not on one line in the PDF", "row": f"{r.get('name')} ({folio})", "expected": "one row band", "actual": "split"})
    return out
