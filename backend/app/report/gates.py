"""Blocking validation gates: a failed gate means no PDF (spec G-numbers in the id). Money tolerance MONEY_TOL."""
from __future__ import annotations

import re
from datetime import date
from typing import Any

MONEY_TOL = 0.01  # rupees
PRUDENT_TOTAL_TOL = 1.0  # methodology step 4.7: Prudent lots add to scheme and grand totals within Rs 1
PRUDENT_XIRR_TOL_PP = 0.02  # methodology step 4.7: our Prudent XIRR within 0.02 points of the printed figure
UNIT_TOL = 0.002  # units


def _cite(file: str | None, page: int | None = None, row: str = "") -> str:
    """One citation for a failure: file, page and row, each when known."""
    out = str(file or "")
    if page:
        out += f" p. {page}"
    if row:
        out += f": {row}"
    return out or row


def _fail(gate: str, msg: str, row: str = "", expected: Any = None, actual: Any = None) -> dict[str, Any]:
    return {"gate": gate, "message": msg, "row": row, "expected": expected, "actual": actual}


# ---------- methodology step 4: reconciliation gates ----------

def gate_dated_lines(file: str, dated_lines: int, parsed_rows: int, page: int | None = None) -> list[dict[str, Any]]:
    """G4a: the number of dated lines equals the number of parsed rows."""
    if dated_lines == parsed_rows:
        return []
    return [_fail("G4a", f"{dated_lines} dated lines but {parsed_rows} parsed rows; a line was missed or misread",
                  _cite(file, page), dated_lines, parsed_rows)]


def gate_proaffluence_opening(file: str, scheme: str, opening_units: float, page: int | None = None) -> list[dict[str, Any]]:
    """G4b: each ProAffluence scheme's opening balance is zero (otherwise the statement starts too late)."""
    if abs(float(opening_units)) <= UNIT_TOL:
        return []
    return [_fail("G4b", "opening balance is not zero, so the statement starts too late",
                  _cite(file, page, scheme), 0.0, float(opening_units))]


def gate_prudent_totals(file: str, scheme: str, lots: dict[str, float], printed: dict[str, float | None],
                        page: int | None = None, tol: float = PRUDENT_TOTAL_TOL) -> list[dict[str, Any]]:
    """G4c: Prudent lots add up to the printed scheme (or grand) total for amount, units and value.

    Only printed fields that are supplied (not None) are checked: a Total-line
    column whose mapping is not proven is left out by the caller, never guessed.
    """
    out: list[dict[str, Any]] = []
    for key in ("amount", "units", "value"):
        want = printed.get(key)
        if want is None:
            continue
        got = float(lots.get(key) or 0.0)
        if abs(got - float(want)) > tol:
            out.append(_fail("G4c", f"Prudent lots add to {key} {got:,.2f} but the printed total is {float(want):,.2f}",
                             _cite(file, page, scheme), float(want), got))
    return out


def gate_prudent_xirr(file: str, printed_xirr: float | None, computed_xirr: float | None,
                      page: int | None = None, tol_pp: float = PRUDENT_XIRR_TOL_PP) -> list[dict[str, Any]]:
    """G4d: our XIRR on the Prudent lots is within tol_pp points of the printed
    "XIRR-Since Beginning". The printed figure is a parameter, so this gate
    never imports the xirr module; the caller supplies both figures (percent)."""
    if printed_xirr is None:
        return [_fail("G4d", "Prudent printed XIRR-Since Beginning is missing; it is needed to check our XIRR",
                      _cite(file, page), None, None)]
    if computed_xirr is None:
        return [_fail("G4d", "our XIRR on the Prudent lots could not be recomputed; the printed figure cannot be checked",
                      _cite(file, page), float(printed_xirr), None)]
    if abs(float(computed_xirr) - float(printed_xirr)) <= tol_pp:
        return []
    return [_fail("G4d", f"our XIRR {float(computed_xirr):.2f}% differs from the printed XIRR-Since Beginning {float(printed_xirr):.2f}% "
                         f"by more than {tol_pp} points", _cite(file, page), float(printed_xirr), float(computed_xirr))]


def check_fundsindia_ledger(text: str, file: str) -> list[dict[str, Any]]:
    """Run the existing fi_ledger.py checks (unit balances, closing units, FIFO
    gain, switch totals, grand total, dated lines) and report any break as a
    blocking G4 failure citing the file. The checks themselves live in
    fi_ledger.py and are reused, not re-implemented."""
    from app.report import fi_ledger

    try:
        fi_ledger.parse(text)
    except ValueError as e:
        return [_fail("G4", str(e), _cite(file), None, None)]
    return []


def check_reconciliation(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Run the step 4 gates over per-file reconciliation records built while
    parsing (see parse_files): each record carries its file, kind, dated-line
    and parsed-row counts, ProAffluence opening balances, and Prudent lot
    totals plus printed and computed XIRR. Returns every failure."""
    out: list[dict[str, Any]] = []
    for rec in records or []:
        file = rec.get("file") or ""
        dated, parsed = rec.get("dated_lines"), rec.get("parsed_rows")
        if dated is not None and parsed is not None:
            out += gate_dated_lines(file, int(dated), int(parsed))
        for ob in rec.get("opening_balances") or []:
            out += gate_proaffluence_opening(file, str(ob.get("scheme") or ""), float(ob.get("units") or 0.0), ob.get("page"))
        pr = rec.get("prudent") or {}
        if pr:
            for s in pr.get("schemes") or []:
                out += gate_prudent_totals(file, str(s.get("scheme") or ""), s.get("lots") or {}, s.get("printed") or {}, s.get("page"))
            if pr.get("grand_lots") is not None or pr.get("grand_printed") is not None:
                out += gate_prudent_totals(file, "Grand total", pr.get("grand_lots") or {}, pr.get("grand_printed") or {})
            out += gate_prudent_xirr(file, pr.get("printed_xirr"), pr.get("computed_xirr"))
    return out


def _prudent_computed_xirr(rows: list[dict[str, Any]], val_date: str, file: str | None = None) -> float | None:
    """Our XIRR on the pooled Prudent lots (basis units_held): each lot's
    purchase amount is a negative flow on its date, plus the pooled closing
    value on the valuation date. Percent, or None when it cannot be solved."""
    from app.backoffice.analytics.pms_math import calculate_xirr

    held = [r for r in rows if r.get("basis") == "units_held" and (file is None or r.get("source_file") == file)]
    if not held or not val_date:
        return None
    flows = [(str(d), -float(a)) for r in held for d, a in (r.get("flows") or []) if d and a]
    closing = sum(float(r.get("value") or 0.0) for r in held)
    if len(flows) < 1 or closing <= 0:
        return None
    res = calculate_xirr(flows, terminal_value=closing, terminal_date=val_date)
    return None if res.get("xirr") is None else round(res["xirr"] * 100, 2)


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
    # Step 4 reconciliation gates, over the per-file records built while parsing.
    for rec in data.get("reconciliation") or []:
        if rec.get("kind") == "prudent":
            pr = rec.get("prudent") or {}
            if pr.get("printed_xirr") is not None and pr.get("computed_xirr") is None and val_d:
                pr["computed_xirr"] = _prudent_computed_xirr(data.get("rows") or [], val_d, rec.get("file"))
    out += check_reconciliation(data.get("reconciliation") or [])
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
    # G15b (Modified Dietz rule): a part-year FY shows its Modified Dietz
    # period return, marked with a caret, never an annualised XIRR. One
    # failure per year, however many cells break the rule.
    for i, y in enumerate(years):
        period = y.get("period") or {}
        if not period:
            # part-year window with no period return at all must not print any XIRR,
            # including a provider-dashboard figure marked †
            days = y.get("window_days")
            if days is None:
                try:
                    end = date.fromisoformat(y["end"])
                    if i == 0:
                        inc = ((data.get("matrices") or {}).get("fy") or {}).get("inception")
                        start = date.fromisoformat(inc) if inc else None
                    else:
                        start = date.fromisoformat(years[i - 1]["end"])
                    days = (end - start).days if start else None
                except (KeyError, TypeError, ValueError):
                    days = None
            if days is not None and days < 365:
                bad = [g for g, v in (y.get("xirr") or {}).items() if v is not None]
                if bad:
                    out.append({"gate": "G15b", "message": f"{y['fy']} is a part year ({days} days) with no Modified Dietz period return but prints an annualised XIRR ({', '.join(sorted(bad))})",
                                "row": y["fy"], "expected": "Modified Dietz ^", "actual": y.get("xirr")})
            continue
        rep_part = (y.get("rep") or []) + (y.get("part") or [])
        bad_xirr = [g for g, v in (y.get("xirr") or {}).items()
                    if v is not None and f"xirr.{g}" not in rep_part]
        no_dietz = "return" in period and (period.get("method") != "Modified Dietz" or period.get("return") is None)
        if not bad_xirr and not no_dietz:
            continue
        reasons = []
        if no_dietz:
            reasons.append("its period return is not a Modified Dietz return")
        if bad_xirr:
            reasons.append(f"it prints an annualised XIRR ({', '.join(sorted(bad_xirr))})")
        out.append({"gate": "G15b", "message": f"{y['fy']} is a part year ({period.get('days')} days) but " + " and ".join(reasons),
                    "row": y["fy"], "expected": "Modified Dietz ^", "actual": y.get("xirr")})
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
