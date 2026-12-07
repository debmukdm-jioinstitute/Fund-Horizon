"""XIRR maths for the Client XIRR Summary Report (methodology steps 7-9).

Pure functions, no I/O. Money is Decimal; the rate solver works in float
internally (rates are not money) and returns a Decimal fraction, e.g.
Decimal("0.1322") means 13.22%.

ACT/365 XIRR: NPV(r) = sum(cf / (1 + r) ** ((date - first_date) / 365)) = 0,
solved by Newton-Raphson with a bisection fallback. A closing value is a
positive flow on the valuation date.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Iterable, Sequence

__all__ = [
    "to_decimal",
    "xirr",
    "modified_dietz",
    "absolute_return",
    "xirr_from_cashflows",
    "xirr_from_ledger",
    "xirr_from_prudent_lots",
]

_CENT = Decimal("0.01")


def to_decimal(value) -> Decimal:
    """Convert a float / int / str / Decimal to Decimal without float noise.

    Floats go through str() so 0.1 stays Decimal("0.1"), not its binary
    expansion. Raises ValueError on anything unparseable.
    """
    if isinstance(value, Decimal):
        return value
    if isinstance(value, bool):
        raise ValueError(f"not a money amount: {value!r}")
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, float):
        return Decimal(str(value))
    if isinstance(value, str):
        try:
            return Decimal(value.replace(",", "").replace("\u20b9", "").strip())
        except InvalidOperation:
            raise ValueError(f"not a money amount: {value!r}") from None
    raise ValueError(f"not a money amount: {value!r}")


def _npv(rate: float, days: Sequence[float], amounts: Sequence[float]) -> float:
    return sum(a / (1.0 + rate) ** (d / 365.0) for a, d in zip(amounts, days))


def _dnpv(rate: float, days: Sequence[float], amounts: Sequence[float]) -> float:
    return sum(-a * (d / 365.0) / (1.0 + rate) ** (d / 365.0 + 1.0) for a, d in zip(amounts, days))


def xirr(
    flows: Iterable[tuple[date, object]],
    closing_value: object | None = None,
    valuation_date: date | None = None,
    guess: float = 0.10,
) -> Decimal:
    """ACT/365 XIRR as a Decimal fraction.

    flows: (date, amount) with invested amounts negative and money received
    positive. If closing_value is given, valuation_date is required and the
    closing value is added as a positive flow on that date. Raises
    ValueError when the flows cannot define an XIRR (all one sign, fewer
    than two dated flows, or no sign change in NPV).
    """
    pairs = [(d, to_decimal(a)) for d, a in flows]
    if closing_value is not None:
        if valuation_date is None:
            raise ValueError("valuation_date is required with a closing_value")
        pairs.append((valuation_date, to_decimal(closing_value)))
    if len(pairs) < 2:
        raise ValueError("XIRR needs at least two dated flows")
    if not any(a > 0 for _, a in pairs) or not any(a < 0 for _, a in pairs):
        raise ValueError("XIRR needs both invested (negative) and received (positive) flows")
    pairs.sort(key=lambda p: p[0])
    d0 = pairs[0][0]
    days = [(d - d0).days for d, _ in pairs]
    amounts = [float(a) for _, a in pairs]
    scale = max(abs(a) for a in amounts) or 1.0

    def npv(r: float) -> float:
        return _npv(r, days, amounts)

    # Newton-Raphson from the guess.
    r = guess
    for _ in range(100):
        try:
            f = npv(r)
            if abs(f) <= 1e-7 * scale:
                return Decimal(repr(r))
            deriv = _dnpv(r, days, amounts)
            if deriv == 0.0:
                break
            step = f / deriv
            r_new = r - step
            if not (-0.999999 < r_new < 1e6):
                break
            if abs(r_new - r) < 1e-12:
                r = r_new
                return Decimal(repr(r))
            r = r_new
        except (OverflowError, ZeroDivisionError):
            break

    # Bisection fallback: NPV is decreasing in r, so bracket a sign change.
    lo, hi = -0.999999, 10.0
    flo, fhi = npv(lo), npv(hi)
    while flo * fhi > 0 and hi < 1e6:
        hi *= 10.0
        fhi = npv(hi)
    if flo * fhi > 0:
        raise ValueError("XIRR has no solution: NPV does not change sign")
    for _ in range(200):
        mid = (lo + hi) / 2.0
        fm = npv(mid)
        if abs(fm) <= 1e-7 * scale or (hi - lo) < 1e-12:
            return Decimal(repr(mid))
        if flo * fm <= 0:
            hi, fhi = mid, fm
        else:
            lo, flo = mid, fm
    return Decimal(repr((lo + hi) / 2.0))


def xirr_from_cashflows(
    flows: Iterable[tuple[date, object]],
    closing_value: object,
    valuation_date: date,
) -> Decimal:
    """XIRR on dated cash flows plus a closing value on valuation_date."""
    return xirr(flows, closing_value=closing_value, valuation_date=valuation_date)


def xirr_from_ledger(rows, holdings) -> Decimal:
    """XIRR on FundsIndia ledger rows plus holdings closing values.

    rows: dicts with date / amount (investor sign). holdings: dicts with
    nav_date / value. Valuation date is the latest holding NAV date and
    the closing value is the sum of holding values. Raises ValueError
    when there are no holdings or no closing value.
    """
    if not holdings:
        raise ValueError("XIRR needs holdings with a closing value")
    valuation_date = max(h["nav_date"] for h in holdings)
    closing = sum((to_decimal(h["value"]) for h in holdings), Decimal("0"))
    return xirr(
        [(r["date"], r["amount"]) for r in rows],
        closing_value=closing,
        valuation_date=valuation_date,
    )


def xirr_from_prudent_lots(lots, closing_value: object, valuation_date: date) -> Decimal:
    """XIRR on Prudent held lots: each lot is a negative flow on its date,
    plus the pooled closing value on valuation_date (methodology step 1)."""
    return xirr(
        [(lot["date"], lot["amount"]) for lot in lots],
        closing_value=closing_value,
        valuation_date=valuation_date,
    )


def modified_dietz(
    beginning_value: object,
    ending_value: object,
    flows: Iterable[tuple[date, object]],
    start_date: date,
    end_date: date,
) -> Decimal:
    """Modified Dietz return for a part year (methodology step 8), marked ^.

    flows use investor sign (invested amounts negative, money received
    positive), the same sign as xirr(). Each flow is weighted by the
    fraction of the period remaining after its date. Inside, flows are
    converted to portfolio sign (money in positive), as the Dietz
    formula requires: gain = ending - beginning - money_in, and the
    denominator is beginning + weighted money_in.
    """
    if end_date <= start_date:
        raise ValueError("Modified Dietz needs end_date after start_date")
    total_days = (end_date - start_date).days
    beginning = to_decimal(beginning_value)
    ending = to_decimal(ending_value)
    weighted_in = Decimal("0")
    net_in = Decimal("0")
    for d, a in flows:
        amount = to_decimal(a)
        if not (start_date < d <= end_date):
            raise ValueError(f"flow date {d} is outside the Dietz period")
        weight = Decimal((end_date - d).days) / Decimal(total_days)
        money_in = -amount  # investor sign -> portfolio sign
        weighted_in += money_in * weight
        net_in += money_in
    denominator = beginning + weighted_in
    if denominator == 0:
        raise ValueError("Modified Dietz denominator is zero")
    return (ending - beginning - net_in) / denominator


def absolute_return(
    purchases: object,
    value: object,
    received: object = Decimal("0"),
) -> Decimal:
    """Absolute return for money under one year old (methodology step 8):
    (value + money received - purchases) / purchases. Marked ^."""
    p = to_decimal(purchases)
    if p == 0:
        raise ValueError("absolute return needs purchases greater than zero")
    return (to_decimal(value) + to_decimal(received) - p) / p
