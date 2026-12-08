"""Financial-year summary for the client report: value at 31 Mar, net new investments, XIRR (portfolio / MF / PMS / stock)
and asset-class / sub-category allocation (equity, debt, hybrid, gold, international, PMS, direct equity), per Indian FY (Apr-Mar). Nothing is estimated: a cell is "-" (None) when a holding's
history is not in the uploaded statements."""
from __future__ import annotations

import re
from datetime import date
from typing import Any

from app.backoffice.analytics.pms_math import DAY_COUNT, calculate_xirr

CLASSES = ("MF", "PMS", "STOCK")
# Asset classes for the allocation tables, in display order. A mutual fund is placed by the first match, most specific first
# (SEBI category and scheme name together); no match means OTHER ("Other / Unclassified"), never a guess.
CLASS_ORDER = ("EQUITY", "DEBT", "HYBRID", "GOLD", "INTL", "PMS", "STOCK", "OTHER")
CLASS_LABEL = {"EQUITY": "Equity", "DEBT": "Debt", "HYBRID": "Hybrid", "GOLD": "Gold & Silver", "INTL": "International", "PMS": "PMS", "STOCK": "Direct equity", "OTHER": "Other / Unclassified"}
_RULES = (
    ("INTL", re.compile(r"\b(overseas|international|nasdaq|s&p|world|global|china|japan|europe|emerging market|hang seng|us (?:equity|opportunit|bluechip|blue chip)|feeder)\b", re.I)),
    ("GOLD", re.compile(r"\b(gold|silver)\b", re.I)),  # commodity-sector equity funds stay Equity
    ("HYBRID", re.compile(r"\b(hybrid|balanced|multi.?asset|arbitrage|equity savings|asset allocation|retirement|children\W?s|solution oriented)\b", re.I)),
    ("DEBT", re.compile(r"\b(liquid|overnight|money market|bond|gilt|g-?sec|sdl|debt|income|banking\s*(?:&|and)\s*psu|duration|corporate|credit risk|floater|floating|treasury|ultra short|short term|medium term|long term|dynamic term|fixed (?:maturity|term)|fmp|target maturity)\b", re.I)),
    ("EQUITY", re.compile(r"\b(equity|large|mid|small|flexi|multi.?cap|focused|value|contra|dividend yield|elss|tax saver|sectoral|thematic|index|nifty|sensex|etf|bluechip|blue chip|infrastructure|pharma|technology|consumption|momentum|quality|alpha)\b", re.I)),
)
_PREFIX = re.compile(r"^(?:exchange traded funds \(etfs\)|solution oriented schemes\s*\*+|equity|hybrid|debt|solution oriented|other|income/debt oriented|index|overseas fund of funds|fund of funds)(?:\s+(?:schemes?|funds?))?\s*-\s*", re.I)


def _bucket(r: dict[str, Any]) -> str:
    c = _cls(r)
    if c != "MF":
        return c
    cat = f"{r.get('category') or ''} {r.get('name') or ''}"
    return next((k for k, rx in _RULES if rx.search(cat)), "OTHER")


def _subcat(r: dict[str, Any]) -> str:
    """Sub-category label from the recorded SEBI category (prefix and trailing 'Fund' removed); 'Unclassified' when none is recorded."""
    c = _cls(r)
    if c != "MF":
        return CLASS_LABEL[c]
    s = re.sub(r"\s+", " ", str(r.get("category") or "").strip())
    for _ in range(2):
        s = _PREFIX.sub("", s)
    s = re.sub(r"\s*(?:funds?|schemes?)$", "", s, flags=re.I).strip(" -/")
    low = s.lower()
    if "elss" in low or "tax saver" in low:
        return "ELSS (tax saver)"
    if "balanced advantage" in low or "dynamic asset" in low:
        return "Balanced advantage"
    if "multi asset" in low or "multi-asset" in low:
        return "Multi asset allocation"
    if "sectoral" in low or "thematic" in low:
        return "Sectoral / thematic"
    if "fof" in low or "fund of funds" in low:
        return "Fund of funds (overseas)" if "overseas" in low else "Fund of funds (domestic)"
    if low.startswith("index") or low == "equity" and "index" in str(r.get("name") or "").lower():
        return "Index funds"
    return s or "Unclassified"


def fy_of(d: str) -> int:
    """FY start year of an ISO date (FY 2024-25 -> 2024)."""
    return int(d[:4]) - (1 if int(d[5:7]) < 4 else 0)


def _cls(r: dict[str, Any]) -> str:
    ac = str(r.get("asset_class") or "")
    return "PMS" if ac == "PMS" else "STOCK" if ac == "Direct Equity" else "MF"


def _nav_at(nav, d: str) -> float | None:
    import pandas as pd

    if nav is None or len(nav) == 0 or not isinstance(nav.index, pd.DatetimeIndex):
        return None  # an empty or unparsed NAV file must make the holding unavailable, not raise and drop the whole FY section
    s = nav[nav.index <= pd.Timestamp(d)]
    return float(s.iloc[-1]) if len(s) else None


# XIRR report, methodology step 7: the closest earlier NAV, never a later one, and when it is more than
# 7 days old the run stops so staff check the scheme mapping. Month-end series cannot be checked this
# way (a month-end label hides the true NAV date), so strict mode needs a daily NAV loader.
MAX_NAV_STALENESS_DAYS = 7


class NAVStaleError(ValueError):
    """The closest earlier NAV is more than 7 days before the valuation date. Check the scheme mapping."""

    def __init__(self, scheme: str, valuation_date: str, nav_date: str | None, gap_days: int | None = None):
        self.scheme = scheme
        self.valuation_date = valuation_date
        self.nav_date = nav_date
        self.gap_days = gap_days
        if nav_date is None:
            detail = f"{scheme}: no NAV on or before {valuation_date}; check the scheme mapping."
        else:
            detail = (f"{scheme}: closest earlier NAV is {nav_date}, {gap_days} days before {valuation_date} "
                      f"(limit {MAX_NAV_STALENESS_DAYS} days); check the scheme mapping.")
        super().__init__(detail)


def _nav_at_strict(nav, d: str, scheme: str = "") -> tuple[float, str]:
    """(NAV, NAV date) for the closest NAV on or before ``d``. Raises NAVStaleError when the closest
    earlier NAV is more than 7 days old, or when there is no NAV on or before ``d``. Never a later NAV."""
    import pandas as pd

    if nav is None or len(nav) == 0 or not isinstance(nav.index, pd.DatetimeIndex):
        raise NAVStaleError(scheme or "scheme", d, None)
    s = nav[nav.index <= pd.Timestamp(d)]
    if not len(s):
        raise NAVStaleError(scheme or "scheme", d, None)
    nav_date = s.index[-1].strftime("%Y-%m-%d")
    gap = (pd.Timestamp(d) - s.index[-1]).days
    if gap > MAX_NAV_STALENESS_DAYS:
        raise NAVStaleError(scheme or "scheme", d, nav_date, gap)
    return float(s.iloc[-1]), nav_date


def resolve_row_scheme_code(row: dict[str, Any], candidate_codes: list[str], fetch_daily=None) -> str:
    """Match one parsed row to its AMFI code by transaction-NAV agreement (step 7). The row carries its
    parsed transactions under ``transactions``: {date, nav, type} dicts. Raises SchemeMatchError when
    no candidate agrees, so the caller stops instead of valuing against the wrong scheme."""
    from app.data.loader import match_scheme_code

    return match_scheme_code(str(row.get("name") or ""), list(row.get("transactions") or []),
                             candidate_codes, fetch_daily=fetch_daily)


def _lots(r: dict[str, Any], nav, strict_nav: bool = False) -> tuple[list[tuple[str, float]], bool] | None:
    """(date, units) lots and whether they are exact. Exact = statement gave units per lot; else rebuilt from flows / NAV."""
    if r.get("lots"):
        return [(str(d), float(u)) for d, u in r["lots"]], True
    fl = [(str(d), float(a)) for d, a in (r.get("flows") or []) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(d))]
    if not fl or nav is None or len(nav) == 0:
        return None
    out = []
    for d, a in fl:
        if strict_nav:  # a flow-date NAV is a valuation date too: the same 7-day stop applies
            n, _ = _nav_at_strict(nav, d, scheme=str(r.get("name") or ""))
        else:
            n = _nav_at(nav, d) or float(nav.iloc[0])
        out.append((d, a / n))
    want = float(r.get("units") or 0)
    buys = sum(u for _, u in out if u > 0)
    sells = -sum(u for _, u in out if u < 0)
    if want > 0 and buys > 0:
        # calibrate the PURCHASE lots to the statement's closing units; a redemption's units are fixed by its own amount / NAV
        out = [(d, u * (want + sells) / buys if u > 0 else u) for d, u in out]
    return out, False


def _compute(data: dict[str, Any], nav_loader, strict_nav: bool = False, daily_nav_loader=None) -> dict[str, Any] | None:
    """strict_nav (XIRR report, step 7): value every 31 March from daily NAVs and stop the run (raise)
    when the closest earlier NAV is more than 7 days old, when a mutual-fund holding has no daily NAV
    history, or when it has no AMFI scheme code. A daily loader is required: month-end NAVs cannot
    prove how old a NAV is. strict_nav=False keeps the existing warn-and-blank behaviour."""
    if strict_nav and daily_nav_loader is None:
        raise ValueError("strict NAV valuation needs a daily NAV loader (app.data.loader.load_nav_daily); "
                         "month-end NAVs cannot prove how old a NAV is")
    # a holding redeemed in full before the report date reports value 0 and invested 0, but its units WERE in the portfolio
    # in earlier years: keep it whenever the statement gives its history, or every earlier 31 Mar total is understated
    rows = [r for r in (data.get("rows") or [])
            if float(r.get("value") or 0) > 0 or float(r.get("invested") or 0) > 0 or r.get("lots") or r.get("flows")]
    cl = data.get("client") or {}
    from app.report.client_report import _iso_date  # local: avoid an import cycle

    def warn(msg: str) -> None:
        if msg not in data.setdefault("warnings", []):
            data["warnings"].append(msg)

    val_iso = _iso_date(cl.get("date")) or date.today().isoformat()
    pos = []
    for r in rows:
        nav = None
        if _cls(r) == "MF" and r.get("code"):
            loader = daily_nav_loader if strict_nav else nav_loader
            try:
                nav = loader(str(r["code"]))
            except Exception:
                nav = None
            if strict_nav and (nav is None or not len(nav)):
                raise ValueError(f"{r.get('name')}: no daily NAV history for AMFI code {r['code']}; "
                                 f"check the scheme mapping before reporting.")
            # a taken-over or renamed scheme can be matched to a real code the shipped dataset has no NAV file for; without
            # this the holding is simply blank at every 31 Mar and one such holding blanks the whole portfolio row
            if (nav is None or not len(nav)) and str(r["code"]).isdigit() and int(r["code"]) < 990000:
                warn(f"{r.get('name')}: no NAV history in the dataset for AMFI code {r['code']}, so its value at each 31 March "
                     f"cannot be computed; add it with `python backend/scripts/add_nav_history.py {r['code']}`.")
        elif strict_nav and _cls(r) == "MF" and not r.get("fy_values"):
            raise ValueError(f"{r.get('name')}: no AMFI scheme code, so its value at each 31 March cannot be computed; "
                             f"match it to a scheme code (transaction-NAV agreement) before reporting.")
        fl = [(str(d), float(a)) for d, a in (r.get("flows") or []) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(d)) and str(d) <= val_iso]
        est = False
        f0 = str(r.get("from_date") or "")[:10]
        if not fl and _cls(r) == "MF" and float(r.get("invested") or 0) > 0 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", f0) and f0 <= val_iso:
            # No dated transactions (e.g. a folio-wise statement): model one purchase on the start date implied by the provider's XIRR. Marked as estimated.
            fl, est = [(f0, float(r["invested"]))], True
        lots = _lots({**r, "flows": fl} if est else r, nav, strict_nav=strict_nav)
        start = min([d for d, _ in fl] + ([str(r["from_date"])[:10]] if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(r.get("from_date") or "")[:10]) else []), default=None)
        rate = float(r.get("ann_ret") or 0) / 100
        pos.append({"est": est, "rate": rate if est and rate > -0.99 else None, "name": str(r.get("name") or "holding"), "folio": str(r.get("folio") or ""), "cls": _cls(r), "bkt": _bucket(r), "sub": _subcat(r), "fl": fl, "lots": lots, "nav": nav, "val": float(r.get("value") or 0), "start": start,
                    "fyv": {str(d)[:10]: float(v) for d, v in (r.get("fy_values") or {}).items() if v is not None}})
        # reconcile the lots against the statement's own balance units: a gap means a missing or double-counted transaction,
        # so the 31 Mar values rebuilt from these lots are reported WITH the discrepancy, never silently corrected
        rep_u = float(r.get("units") or 0)
        if lots and rep_u > 0 and not est:
            lot_u = sum(u for _, u in lots[0])
            if abs(lot_u - rep_u) > max(0.01, rep_u * 0.005):
                warn(f"{pos[-1]['name']} (folio {pos[-1]['folio'] or '-'}): transactions add up to {lot_u:,.3f} units but the statement's balance is "
                     f"{rep_u:,.3f} (difference {lot_u - rep_u:+,.3f}); 31 Mar values for this holding are computed from the transactions, so check the source.")
        if lots is None and not float(r.get("value") or 0) and not float(r.get("invested") or 0):
            if strict_nav:
                raise ValueError(f"{pos[-1]['name']} (folio {pos[-1]['folio'] or '-'}): fully exited and the statement gives "
                                 f"no lot units or NAV history, so it cannot be valued at any 31 March; check the source before reporting.")
            # an exited holding with no lot units and no NAV cannot be valued at any 31 Mar; keeping it would blank
            # every year instead of understating them, so drop it and say so
            warn(f"{pos[-1]['name']} (folio {pos[-1]['folio'] or '-'}): fully exited and the statement gives no lot units or NAV history, "
                 f"so it is left out of the earlier-year totals, which are understated by whatever it was worth then.")
            pos.pop()
    starts = [p["start"] for p in pos if p["start"]]
    if not pos or not starts:
        return None
    inc = min(starts)
    y0, y1 = fy_of(inc), fy_of(val_iso)
    exact = all(p["lots"][1] for p in pos if p["lots"])

    def value_at(p, d: str) -> float | None:
        if d >= val_iso:
            return p["val"]
        if p["start"] and p["start"] > d:
            return 0.0
        if d in p["fyv"]:  # a dated value supplied for this holding (PMS / stock statement, provider sheet)
            return p["fyv"][d]
        if strict_nav and p["lots"] and p["nav"] is None:
            raise ValueError(f"{p['name']}: no daily NAV history, so its value at {d} cannot be computed; "
                             f"check the scheme mapping before reporting.")
        if strict_nav and p["lots"] and p["nav"] is not None:
            n, _ = _nav_at_strict(p["nav"], d, scheme=p["name"])
            return sum(u for ld, u in p["lots"][0] if ld <= d) * n
        n = _nav_at(p["nav"], d) if p["lots"] and p["nav"] is not None else None
        if n is not None:
            return sum(u for ld, u in p["lots"][0] if ld <= d) * n
        if p["est"] and p["rate"] is not None and p["start"]:  # no NAV on that date: walk today's value back at the provider's own XIRR (estimate)
            return p["val"] / (1 + p["rate"]) ** ((date.fromisoformat(val_iso) - date.fromisoformat(d)).days / DAY_COUNT)
        return None

    def agg(ps: list[dict[str, Any]], d: str, key=lambda p: True) -> float | None:
        vals = [value_at(p, d) for p in ps if key(p)]
        return None if any(v is None for v in vals) else sum(vals)

    info: dict[str, Any] = {}  # the inputs of the XIRR just computed: shown on hover so every figure can be checked by hand

    def xirr(ps: list[dict[str, Any]], a: str | None, b: str) -> float | None:
        info.clear()
        cf = [(d, -x) for p in ps for d, x in p["fl"] if (a is None or d > a) and d <= b]
        op = agg(ps, a) if a else 0.0
        cl_v = agg(ps, b)
        if op is None or cl_v is None:
            return None
        info.update(open_d=a if op > 0 else None, open_v=round(op), close_d=b, close_v=round(cl_v), n=len(cf), invested=round(sum(-x for _, x in cf if x < 0)),
                    withdrawn=round(sum(x for _, x in cf if x > 0)), first=min((d for d, _ in cf), default=None), last=max((d for d, _ in cf), default=None))
        if op > 0:
            cf.append((a, -op))
        res = calculate_xirr(cf, terminal_value=cl_v, terminal_date=b)
        return None if res.get("xirr") is None else round(res["xirr"] * 100, 2)

    def units_at(p, d: str) -> float | None:
        """Closing units held on ``d``: every lot up to that date, carried forward from earlier years."""
        return None if not p["lots"] else round(sum(u for ld, u in p["lots"][0] if ld <= d), 4)

    def covered(ps: list[dict[str, Any]], d: str) -> bool:
        return all(p["fl"] or (p["start"] and p["start"] > d) for p in ps)  # a row with no dated flows cannot give new-investment/XIRR

    groups = {"PORTFOLIO": pos, **{c: [p for p in pos if p["cls"] == c] for c in CLASSES}}
    years = []
    cum_new = 0.0
    for y in range(y0, y1 + 1):
        end = val_iso if y == y1 else f"{y + 1}-03-31"
        beg = f"{y}-03-31"
        first = y == y0
        ok = covered(pos, end)
        v = agg(pos, end)
        new = round(sum(x for p in pos for d, x in p["fl"] if (first or d > beg) and d <= end), 2) if ok else None
        win = [x for p in pos for d, x in p["fl"] if (first or d > beg) and d <= end]
        bought, sold = (round(sum(x for x in win if x > 0), 2), round(-sum(x for x in win if x < 0), 2)) if ok else (None, None)
        x_by: dict[str, float | None] = {}
        wk: dict[str, Any] = {}
        for g, ps in groups.items():
            x_by[g] = xirr(ps, None if first else beg, end) if ps and covered(ps, end) and any(p["start"] and p["start"] <= end for p in ps) else None
            if x_by[g] is not None and info:
                wk[g] = {**info, "xirr": x_by[g]}
        period = None  # G15/G15b: a part-year FY shows its period return, never an annualised XIRR
        if first:
            fl_dates = [d for p in pos for d, _ in p["fl"]]
            ps_d = min(fl_dates) if fl_dates else None
        else:
            ps_d = beg
        if ps_d is None:
            ps_d = inc  # no dated flows at all: the window length is still known from inception
        days = (date.fromisoformat(end) - date.fromisoformat(ps_d)).days
        is_part = days < DAY_COUNT  # part-year-ness comes from the window length, before computability
        if ok and v is not None:
            opening = 0.0 if first else (agg(pos, beg) or 0.0)
            t0 = date.fromisoformat(ps_d)
            # Modified Dietz: gain / (opening + each flow weighted by the share of the period it was invested)
            base = opening + sum(x * (days - (date.fromisoformat(d) - t0).days) / days for p in pos for d, x in p["fl"] if (first or d > beg) and d <= end and days > 0)
            if days < DAY_COUNT and base > 0:
                period = {"days": days, "return": round((v - opening - (new or 0.0)) / base * 100, 2), "annualised": x_by.get("PORTFOLIO"), "from": ps_d, "method": "Modified Dietz"}
                x_by = {g: None for g in x_by}
        if is_part:
            x_by = {g: None for g in x_by}  # a part year never prints an annualised XIRR, even when no Dietz can be computed
        alloc = alloc_sub = None
        if v:
            tot = {b: agg(pos, end, lambda p, b=b: p["bkt"] == b) for b in CLASS_ORDER}
            if all(t is not None for t in tot.values()):
                alloc = {b: round(t / v * 100, 2) for b, t in tot.items()}
                subs = sorted({(p["bkt"], p["sub"]) for p in pos}, key=lambda k: (CLASS_ORDER.index(k[0]), k[1]))
                alloc_sub = {f"{CLASS_LABEL[b]} · {sc}" if sc != CLASS_LABEL[b] else sc: round((agg(pos, end, lambda p, k=(b, sc): (p["bkt"], p["sub"]) == k) or 0) / v * 100, 2) for b, sc in subs}
        gaps = []  # why a cell is empty: surfaced in the PDF for investigation, never filled in
        names = lambda ps: ", ".join(sorted({p["name"][:40] for p in ps})[:4]) + ("…" if len({p["name"] for p in ps}) > 4 else "")  # noqa: E731
        if v is None:
            miss = [p for p in pos if value_at(p, end) is None]
            gaps.append(f"value at 31 Mar: no NAV history, lots or provider value for {names(miss)}" + (" (a PMS statement gives only inception, contribution, withdrawal and today's value)" if any(p["cls"] == "PMS" for p in miss) else ""))
        if not ok:
            gaps.append(f"new investments / XIRR: no dated transactions for {names([p for p in pos if not (p['fl'] or (p['start'] and p['start'] > end))])}")
        elif x_by["PORTFOLIO"] is None and not first and agg(pos, beg) is None:
            gaps.append(f"XIRR: no value at the previous 31 Mar for {names([p for p in pos if value_at(p, beg) is None])}")
        # some schemes valuable, others not: keep the covered subset's own figures so the row is not simply empty.
        # Shown only where the full figure is missing, always marked and always naming what is left out - never as the total.
        partial = None
        cov = [p for p in pos if value_at(p, end) is not None]
        pv = sum(value_at(p, end) for p in cov)
        if v is None and pv > 0:  # a subtotal of zero means nothing was valued: leave the cell empty instead
            miss = [p for p in pos if value_at(p, end) is None]
            cov_x = {id(p) for p in cov if first or value_at(p, beg) is not None}
            pb = {b: sum(value_at(p, end) for p in cov if p["bkt"] == b) for b in CLASS_ORDER}
            partial = {
                "value": round(pv), "schemes": len(cov), "of": len(pos), "missing": names(miss),
                "missing_value_now": round(sum(p["val"] for p in miss)),
                "alloc": {b: round(t / pv * 100, 2) for b, t in pb.items()},
                "xirr": {g: (xirr(ps2, None if first else beg, end) if ps2 and covered(ps2, end) else None)
                         for g, ps in groups.items() if (ps2 := [p for p in ps if id(p) in cov_x])},
            }
        # part year, full-portfolio Dietz unavailable: Dietz over the holdings valuable at both ends of the window.
        # The subset's own window starts when its money starts: the earliest flow in the window, or the window
        # start when it was already invested. A year whose valuable holdings were first bought mid-year is a
        # part year for the subset even when the calendar year is full.
        win_days = days
        if period is None:
            if first:
                sub = [p for p in pos if p["fl"] and value_at(p, end) is not None]
            else:
                sub = [p for p in pos if value_at(p, beg) is not None and value_at(p, end) is not None]
            if sub:
                sub_ps_d = max(ps_d, min([d for p in sub for d, _ in p["fl"] if d <= end], default=ps_d))
                sub_days = (date.fromisoformat(end) - date.fromisoformat(sub_ps_d)).days
                if sub_days < DAY_COUNT:
                    sub_open = 0.0 if first else sum(value_at(p, beg) for p in sub)
                    sub_close = sum(value_at(p, end) for p in sub)
                    sub_new = round(sum(x for p in sub for d, x in p["fl"] if (first or d > beg) and d <= end), 2)
                    t0 = date.fromisoformat(sub_ps_d)
                    sub_base = sub_open + sum(x * (sub_days - (date.fromisoformat(d) - t0).days) / sub_days for p in sub for d, x in p["fl"] if (first or d > beg) and d <= end and sub_days > 0)
                    if sub_days > 0 and sub_base > 0:
                        sub_period = {"days": sub_days, "return": round((sub_close - sub_open - sub_new) / sub_base * 100, 2), "annualised": None, "from": sub_ps_d, "method": "Modified Dietz"}
                        if partial is None:
                            miss = [p for p in pos if p not in sub]
                            partial = {"value": None, "schemes": len(sub), "of": len(pos), "missing": names(miss),
                                       "missing_value_now": round(sum(p["val"] for p in miss)),
                                       "alloc": None, "xirr": {}}
                        partial["period"] = sub_period
                        win_days = sub_days  # the year's reported window is the subset's window
        if win_days < DAY_COUNT:  # the year's reported window is a part year: no annualised XIRR, even a subset one
            x_by = {g: None for g in x_by}
        cum_new = None if new is None or cum_new is None else round(cum_new + new, 2)
        years.append({"fy": f"FY {y}-{str(y + 1)[2:]}", "end": end, "value": None if v is None else round(v), "new": None if new is None else round(new), "cum_new": cum_new,
                      "bought": bought, "sold": sold, "xirr": x_by, "period": period, "alloc": alloc, "alloc_sub": alloc_sub, "gaps": gaps, "work": wk, "partial": partial,
                      "new_n": sum(1 for p in pos for d, _ in p["fl"] if (first or d > beg) and d <= end), "window_days": win_days})
    # scheme-wise ledger behind every portfolio total: units and cost carried forward, closing units x as-of NAV = closing value
    schemes = []
    for p in pos:
        ys, cum = [], 0.0
        for yr in years:
            e = yr["end"]
            if p["start"] and p["start"] > e:
                continue
            b = f"{fy_of(e)}-03-31"
            per = [x for d, x in p["fl"] if (b <= inc or d > b) and d <= e]
            cum = round(cum + sum(per), 2)
            cv = value_at(p, e)
            ys.append({"fy": yr["fy"], "end": e, "opening_units": units_at(p, b), "new_investment": round(sum(per), 2),
                       "cum_invested": cum, "closing_units": units_at(p, e), "closing_value": None if cv is None else round(cv, 2)})
        schemes.append({"name": p["name"], "folio": p["folio"], "cls": p["cls"], "sub": p["sub"], "start": p["start"], "est": p["est"], "years": ys})
    since_work: dict[str, Any] = {}
    since: dict[str, Any] = {"PORTFOLIO": data.get("xirr")}
    for g, ps in groups.items():
        v = xirr(ps, None, val_iso) if ps and covered(ps, val_iso) else None
        if v is not None and info:
            since_work[g] = {**info, "xirr": v}
        if g != "PORTFOLIO":
            since[g] = v
    # sub-one-year portfolio: since-inception is the recomputed absolute return, marked ^,
    # never the provider's annualised XIRR (methodology step 8; same formula as xirr_core.absolute_return)
    since_abs: dict[str, float] = {}
    if (date.fromisoformat(val_iso) - date.fromisoformat(inc)).days < DAY_COUNT:
        for g, ps in groups.items():
            if not covered(ps, val_iso):
                continue
            purchases = sum(x for p in ps for _, x in p["fl"] if x > 0)
            received = sum(-x for p in ps for _, x in p["fl"] if x < 0)
            closing = agg(ps, val_iso)
            if purchases > 0 and closing is not None:
                since_abs[g] = round((closing + received - purchases) / purchases * 100, 2)
    return {
        "inception": inc, "from": inc, "to": val_iso, "years": years, "exact": exact,
        "since": since, "since_work": since_work, "since_abs": since_abs,
        "net_new": None if any(y["new"] is None for y in years) else sum(y["new"] for y in years),
        "classes": [c for c in CLASSES if groups[c]],
        "est": [p["name"] for p in pos if p["est"]], "schemes": schemes,
    }


def _fy_key(y: int) -> str:
    return f"{y}-{(y + 1) % 100:02d}"


def fy_matrix(data: dict[str, Any], nav_loader, strict_nav: bool = False, daily_nav_loader=None) -> dict[str, Any] | None:
    from app.report.client_report import _iso_date  # local: avoid an import cycle

    """Computed FY table (exact, from statements) topped up with the provider's own FY dashboard where history is missing.
    Provider-filled cells are listed in year['rep'] so the PDF marks them; computed cells are never overwritten.
    strict_nav=True (XIRR report, step 7) values every 31 March from daily NAVs and raises NAVStaleError when the
    closest earlier NAV is more than 7 days old, instead of warning and omitting the FY section."""
    comp, dash = _compute(data, nav_loader, strict_nav=strict_nav, daily_nav_loader=daily_nav_loader), (data.get("dashboard") or {})
    table = dash.get("table") or {}
    if not comp and not table:
        return None
    cyears = {y["fy"][3:]: y for y in (comp or {}).get("years", [])}
    keys = sorted(set(cyears) | set(table))
    years = []
    for k in keys:
        c, d = cyears.get(k), table.get(k, {})
        end = (c or {}).get("end") or f"{int(k[:4]) + 1}-03-31"
        rep: list[str] = []
        by = d.get("by_class") or {}
        xr = {}
        for g in ("PORTFOLIO", *CLASSES):
            cv = ((c or {}).get("xirr") or {}).get(g)
            dv = by.get(g.lower())
            dv = None if g != "PORTFOLIO" and dv == 0 else dv  # a provider's 0.00 for a class not yet held is "no holding", not a 0% return
            if cv is None and g == "PORTFOLIO":
                dv = d.get("xirr", dv)
            xr[g] = cv if cv is not None else dv
            if cv is None and dv is not None:
                rep.append(f"xirr.{g}")
        al = (c or {}).get("alloc")
        if not al and d.get("alloc"):
            al = {"DEBT": d["alloc"]["debt"], "EQUITY": d["alloc"]["equity"], "OTHER": 0.0}
            rep.append("alloc")
        val = (c or {}).get("value")
        new = (c or {}).get("new")
        if val is None and d.get("value") is not None:
            val = d["value"]; rep.append("value")
        if new is None and d.get("new") is not None:
            new = d["new"]; rep.append("new")
        # last resort, after the provider's own figures: the covered schemes' subtotal, marked and with the rest named
        pt, part = (c or {}).get("partial"), []
        period = (c or {}).get("period")
        is_part = (c or {}).get("window_days") is not None and (c or {}).get("window_days") < DAY_COUNT
        if pt:
            if val is None and pt.get("value") is not None:
                val, _ = pt["value"], part.append("value")
            if not al and pt.get("alloc"):
                al, _ = pt["alloc"], part.append("alloc")
            if not is_part:  # a part year never takes the covered-subset annualised XIRR
                for g in ("PORTFOLIO", *CLASSES):
                    if xr.get(g) is None and (pt.get("xirr") or {}).get(g) is not None:
                        xr[g], _ = pt["xirr"][g], part.append(f"xirr.{g}")
            if pt.get("period"):
                # covered-subset Modified Dietz for a part year: shown with both § and ^
                period = pt["period"]
                part.append("xirr.PORTFOLIO")
        # a provider-reported cell closes its own gap; match the message's leading label, not any substring of it
        # ("XIRR: no value at the previous 31 Mar" was being closed by a reported value, leaving a blank XIRR unexplained).
        # A partial subtotal closes nothing: the gap is what explains the mark.
        full_x = xr.get("PORTFOLIO") is not None and "xirr.PORTFOLIO" not in part
        filled = {"value at": val is not None and "value" not in part, "new investments": new is not None and full_x, "XIRR": full_x}
        gaps = [g for g in (c or {}).get("gaps", []) if not any(g.startswith(k) and f for k, f in filled.items())]
        years.append({"fy": f"FY {k}", "end": end, "value": val, "new": new, "cum_new": (c or {}).get("cum_new"), "bought": (c or {}).get("bought"), "sold": (c or {}).get("sold"),
                      "xirr": xr, "period": period, "alloc": al, "alloc_sub": (c or {}).get("alloc_sub"), "rep": rep, "part": part, "partial": pt if part else None, "gaps": gaps,
                      "work": (c or {}).get("work", {}), "new_n": (c or {}).get("new_n"), "window_days": (c or {}).get("window_days")})
    since_d = dash.get("since") or {}
    since = {"PORTFOLIO": data.get("xirr") if data.get("xirr") is not None else since_d.get("portfolio")}
    srep = []
    for g in CLASSES:
        cv = ((comp or {}).get("since") or {}).get(g)
        dv = since_d.get(g.lower())
        dv = None if dv == 0 else dv
        own = [r.get("ann_ret") for r in data.get("rows") or [] if _cls(r) == g]  # a lone PMS / stock account: the provider's own IRR
        if cv is None and dv is None and len(own) == 1 and own[0]:
            dv = own[0]
        if g == "PMS" and cv is None and dv is None:
            # One PMS account, no dated ledger: its contribution sits on its inception date and its
            # value (+ withdrawals) on its as-on date, so the XIRR is that account's own since-inception
            # figure. Several PMS accounts are never pooled into one XIRR: the methodology reports PMS
            # returns exactly as printed per account and never averages or recalculates them, and a
            # pooled figure would misdate every interim contribution and withdrawal and mix accounts
            # with different as-on dates. The cell stays missing instead, with a warning.
            pms = [r for r in data.get("rows") or [] if _cls(r) == "PMS" and _iso_date(r.get("from_date")) and float(r.get("invested") or 0) > 0 and _iso_date(r.get("to_date"))]
            if len(pms) == 1:
                r = pms[0]
                x = calculate_xirr([(_iso_date(r["from_date"]), -float(r["invested"])),
                                    (_iso_date(r["to_date"]), float(r["value"]) + float(r.get("div_payout") or 0))]).get("xirr")
                dv = None if x is None else round(x * 100, 2)
            elif len(pms) > 1:
                msg = ("PMS since-inception return is not shown: several PMS accounts cannot be combined into one "
                       "XIRR (each account's return is reported exactly as printed by its provider).")
                if msg not in data.setdefault("warnings", []):
                    data["warnings"].append(msg)
        if (comp or {}).get("classes") == [g] and data.get("xirr") is not None:
            cv = data["xirr"]  # one asset class: its since-inception XIRR is the portfolio's, which the provider reports
        since[g] = cv if cv is not None else dv
        if cv is None and dv is not None:
            srep.append(g)
    for g, v in ((comp or {}).get("since_abs") or {}).items():
        since[g] = v  # sub-one-year: the recomputed absolute return wins over the provider's annualised XIRR
        if g in srep:
            srep.remove(g)
    hdr = dash.get("header") or {}
    inc = (comp or {}).get("inception") or (dash.get("from") or "")
    news = [y["new"] for y in years]
    return {
        "inception": inc, "from": (comp or {}).get("from") or dash.get("from") or inc, "to": (comp or {}).get("to") or dash.get("to") or "",
        "years": years, "exact": (comp or {}).get("exact", True), "since": since, "since_rep": srep, "since_work": (comp or {}).get("since_work", {}),
        "since_abs": sorted((comp or {}).get("since_abs") or {}),
        "net_new": sum(news) if news and all(n is not None for n in news) else dash.get("net_investment"),
        "classes": (comp or {}).get("classes", []), "header": hdr, "est": (comp or {}).get("est", []),
        "schemes": (comp or {}).get("schemes", []),  # scheme-wise units / cost / value behind every portfolio total
        "partial": sorted({y["partial"]["missing"] for y in years if y.get("partial")}),  # schemes left out of a marked subtotal
        "reported": any(y["rep"] for y in years) or bool(srep),
    }
