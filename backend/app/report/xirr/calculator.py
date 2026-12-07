"""Calculator for the Client XIRR Summary Report (methodology steps 8 and 9).

Pure functions, no I/O. Money is Decimal; the rate maths comes from
xirr_core (xirr, modified_dietz, absolute_return). Nothing is estimated:
a holding without dated flows is left out and reported as missing, with
what is needed named. A caret (^) marks an absolute return and a Modified
Dietz part-year return.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Iterable, Mapping

from .xirr_core import absolute_return, modified_dietz, to_decimal, xirr

__all__ = [
    "display",
    "fy_return",
    "holding_return",
    "portfolio_xirr",
    "pms_row",
    "prudent_pooled_xirr",
]

CARET = "^"
_DAYS_IN_YEAR = 365


def _result(kind: str, value: Decimal | None, marked: bool, needs: str | None = None) -> dict:
    return {"kind": kind, "value": value, "marked": marked, "needs": needs}


def display(result: Mapping) -> str:
    """One-line display: a percent, with a caret for absolute / Dietz returns,
    or N/A plus what is needed when the return cannot be computed."""
    if result.get("kind") == "missing" or result.get("value") is None:
        needs = result.get("needs") or "input"
        return f"N/A ({needs} needed)"
    pct = (result["value"] * Decimal(100)).quantize(Decimal("0.01"))
    return f"{pct}%{CARET if result.get('marked') else ''}"


def holding_return(
    flows: Iterable[tuple[date, object]],
    closing_value: object,
    valuation_date: date,
) -> dict:
    """Return for one holding (methodology step 8).

    flows use investor sign (invested negative, money received positive).
    Under one year old: absolute return, marked ^. One year or more: XIRR
    on all dated flows plus the closing value. No dated flows: missing,
    naming transaction dates as what is needed.
    """
    dated = [(d, to_decimal(a)) for d, a in flows if d is not None]
    if not dated:
        return _result("missing", None, False, "transaction dates")
    first = min(d for d, _ in dated)
    span = (valuation_date - first).days
    purchases = sum((-a for _, a in dated if a < 0), Decimal("0"))
    received = sum((a for _, a in dated if a > 0), Decimal("0"))
    if purchases <= 0:
        return _result("missing", None, False, "purchase transactions")
    if span < _DAYS_IN_YEAR:
        return _result("absolute", absolute_return(purchases, closing_value, received), True)
    return _result("xirr", xirr(dated, closing_value=closing_value, valuation_date=valuation_date), False)


def fy_return(
    opening_value: object,
    closing_value: object,
    flows: Iterable[tuple[date, object]],
    period_start: date,
    period_end: date,
    is_full_year: bool,
) -> dict:
    """Return for one financial year (methodology step 8).

    A full financial year uses XIRR on the opening value (a negative flow on
    the period start), the flows in the year and the closing value. A part
    year (first year, current year) uses Modified Dietz, marked ^. Flows
    dated on the period start count as invested for the whole period, so
    they are folded into the opening value before the Dietz call (the core
    solver only weights flows strictly inside the period).
    """
    opening = to_decimal(opening_value)
    closing = to_decimal(closing_value)
    dated = [(d, to_decimal(a)) for d, a in flows]
    if is_full_year:
        if opening == 0 and not dated:
            return _result("missing", None, False, "opening value or transactions in the year")
        full_flows = [(period_start, -opening)] + dated if opening != 0 else list(dated)
        return _result("xirr", xirr(full_flows, closing_value=closing, valuation_date=period_end), False)
    on_start = sum((-a for d, a in dated if d == period_start), Decimal("0"))
    later = [(d, a) for d, a in dated if d != period_start]
    if opening + on_start == 0 and not later:
        return _result("missing", None, False, "opening value or transactions in the year")
    return _result(
        "modified_dietz",
        modified_dietz(opening + on_start, closing, later, period_start, period_end),
        True,
    )


def prudent_pooled_xirr(
    lots: Iterable[tuple[date, object]],
    ledger_flows: Iterable[tuple[date, object]],
    closing_value: object,
    valuation_date: date,
) -> Decimal:
    """Prudent lots pooled with the ledger platforms' flows and solved once
    (methodology steps 1 and 8). Lots carry purchase amounts (positive);
    ledger flows use investor sign. Never solve the two parts separately
    and never average two XIRRs."""
    pooled = [(d, -to_decimal(a)) for d, a in lots]
    pooled += [(d, to_decimal(a)) for d, a in ledger_flows]
    return xirr(pooled, closing_value=closing_value, valuation_date=valuation_date)


def pms_row(
    *,
    contribution: object,
    value: object,
    withdrawal: object = Decimal("0"),
    profit_or_loss: object | None = None,
    returns: Mapping[str, object | None] | None = None,
    return_basis: str | None = None,
    benchmark: str | None = None,
    provider: str = "",
) -> dict:
    """One PMS account row, exactly as printed (methodology step 9).

    Contribution, value, withdrawal, profit or loss, the printed returns and
    the benchmark pass through untouched; the provider's since-inception
    figure is never recalculated. Absolute % is the methodology's own
    arithmetic on the printed figures: (value + withdrawal - contribution)
    / contribution. A figure that was not printed stays None, never guessed.
    """
    contrib = to_decimal(contribution)
    val = to_decimal(value)
    wd = to_decimal(withdrawal)
    printed = {k: (None if v is None else to_decimal(v)) for k, v in (returns or {}).items()}
    return {
        "provider": provider,
        "contribution": contrib,
        "value": val,
        "withdrawal": wd,
        "profit_or_loss": None if profit_or_loss is None else to_decimal(profit_or_loss),
        "returns": printed,
        "return_basis": return_basis,
        "benchmark": benchmark,
        "absolute_pct": absolute_return(contrib, val, wd),
    }


def portfolio_xirr(
    holdings: Iterable[Mapping],
    valuation_date: date,
) -> dict:
    """Pooled portfolio XIRR over the holdings that have dated flows.

    A holding without dates is left out (never given an invented date) and
    listed in "excluded" with what is needed, so the report can show N/A
    for it. PMS holdings are never pooled here; the caller keeps them out.
    """
    included: list[str] = []
    excluded: list[dict] = []
    flows: list[tuple[date, Decimal]] = []
    closing = Decimal("0")
    for h in holdings:
        name = str(h.get("name") or "holding")
        dated = [(d, to_decimal(a)) for d, a in (h.get("flows") or []) if d is not None]
        if not dated:
            excluded.append({"name": name, "needs": "transaction dates"})
            continue
        included.append(name)
        flows.extend(dated)
        closing += to_decimal(h.get("value") or 0)
    if not included or closing <= 0:
        return {"xirr": None, "included": included, "excluded": excluded}
    try:
        solved = xirr(flows, closing_value=closing, valuation_date=valuation_date)
    except ValueError:
        return {"xirr": None, "included": included, "excluded": excluded}
    return {"xirr": solved, "included": included, "excluded": excluded}
