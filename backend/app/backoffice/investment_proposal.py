from __future__ import annotations
"""Lumpsum investment proposal (reverse-engineered from the advisor tool 'Investment Presentation - Lumpsum').

Pure functions over the scored screener frame: risk x horizon -> category mix, scheme picks, rupee split, expected return
and future value, then the presentation tables (schemes, historical returns, cash flow, SIP top-up). Rules copied from the original's client
script: the 5x5 mix grid, the small-amount category collapse (amount <= 50,000), 1 scheme per category up to a 15% share
(2 above), amounts rounded to the nearest 1,000 with the last scheme taking the remainder, portfolio return rounded to
2 decimals. Future value is worked out per scheme at its own expected return, so the report's rows add up to its total.
Every option compounds so that twelve months equal the annual rate; historical returns run month-end to month-end.

Deliberate differences: scheme picks rank by the Fund Horizon score (the original uses Advisorkhoj ratings); historical
returns use month-end NAV.
"""

import csv
import gzip
import json
import math
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import pandas as pd

from app.backoffice.category_returns import nav_as_of
from app.report.fmt import inr, short_inr

RISKS = ["Conservative", "Moderately Conservative", "Moderate", "Moderately Aggressive", "Aggressive"]
MIN_AMOUNT = 5000  # the original's message says Rs.5000 although its check is 1000; the stated rule is the sensible one
# Order in which the original picks schemes and, reversed, merges small-amount categories.
ORDER = ["liquid", "short", "long", "hcons", "hagg", "large", "flexi", "mid", "small", "lmc"]
# Proposal bucket -> (FH category key, label shown in the tables)
BUCKET = {
    "liquid": ("liquid", "Debt: Liquid"), "short": ("short_duration", "Debt: Short Duration"),
    "long": ("medium_long_duration", "Debt: Long Duration"), "hcons": ("conservative_hybrid", "Hybrid: Conservative"),
    "hagg": ("aggressive_hybrid", "Hybrid: Aggressive"), "large": ("large_cap", "Equity: Large Cap"),
    "flexi": ("flexi_cap", "Equity: Flexi Cap"), "mid": ("mid_cap", "Equity: Mid Cap"),
    "small": ("small_cap", "Equity: Small Cap"), "lmc": ("large_mid_cap", "Equity: Large and Mid Cap"),
}
_MERGE_ORDER = ["small", "mid", "lmc", "flexi", "large", "hagg", "hcons", "long", "short", "liquid"]
_G2 = {"liquid": 20, "short": 80}
_GRID: dict[tuple[int, int], dict[str, float]] = {}
for _r in range(1, 6):
    _GRID[(1, _r)] = _G2
_GRID.update({
    (2, 1): {"short": 40, "hcons": 40, "large": 20}, (2, 2): {"short": 40, "hagg": 40, "large": 20},
    (2, 3): {"short": 30, "hagg": 30, "large": 10, "flexi": 15, "lmc": 15},
    (2, 4): {"short": 20, "hagg": 20, "large": 20, "flexi": 20, "lmc": 20},
    (2, 5): {"short": 20, "large": 20, "flexi": 30, "lmc": 30},
    (3, 1): {"short": 20, "long": 20, "hcons": 40, "large": 20}, (3, 2): {"short": 20, "long": 20, "hagg": 40, "large": 10, "flexi": 10},
    (3, 3): {"hagg": 30, "large": 30, "mid": 10, "flexi": 15, "lmc": 15},
    (3, 4): {"hagg": 20, "large": 20, "mid": 20, "flexi": 20, "lmc": 20}, (3, 5): {"mid": 20, "small": 20, "flexi": 30, "lmc": 30},
})
_EXPECTED = json.loads((Path(__file__).resolve().parent.parent / "data" / "proposal_expected_returns.json").read_text())


MODES = {"lumpsum": "Lumpsum", "lumpsum_custom": "Lumpsum Custom", "sip": "SIP", "sip_custom": "SIP Custom", "stp": "STP", "swp": "SWP", "lumpsum_sip": "Lumpsum + SIP"}
MIN_SIP = 500
_HAS_LUMP = {"lumpsum", "lumpsum_custom", "stp", "swp", "lumpsum_sip"}
_HAS_SIP = {"sip", "sip_custom", "lumpsum_sip"}


class ProposalError(ValueError):
    """Bad input; the message is safe to show to the user."""


def _band(years: float) -> int:
    return 1 if years <= 2 else 2 if years <= 4 else 3  # 3 covers 5-7y, 8-15y and 15y+ (identical rows in the original)


def validate(amount: float, years: float, risk: str | None = None) -> None:
    if not (amount >= MIN_AMOUNT):
        raise ProposalError(f"Lumpsum minimum investment amount is Rs.{MIN_AMOUNT}.")
    if not (0 < years <= 50):
        raise ProposalError("Period must be between 1 and 50 years.")
    if risk is not None and risk not in RISKS:
        raise ProposalError("Select a risk profile.")


def check(mode: str, amount: float, sip: float, withdraw: float, years: float) -> None:
    """Per-option input rules (the same messages the original tool shows for each option)."""
    if mode not in MODES:
        raise ProposalError("Select an investment option.")
    if not (0 < years <= 50):
        raise ProposalError("Period must be between 1 and 50 years.")
    if mode in _HAS_LUMP and not (amount >= MIN_AMOUNT):
        raise ProposalError(f"{'Lumpsum' if mode != 'swp' else 'Corpus'} minimum investment amount is Rs.{MIN_AMOUNT}.")
    if mode in _HAS_SIP and not (sip >= MIN_SIP):
        raise ProposalError(f"SIP minimum monthly amount is Rs.{MIN_SIP}.")
    if mode == "swp" and not (0 < withdraw <= amount):
        raise ProposalError("Enter a monthly withdrawal that is more than zero and not more than the corpus.")


def allocation(amount: float, years: float, risk: str) -> dict[str, float]:
    """Category mix in percent for the risk profile and horizon; small tickets are collapsed into fewer categories."""
    validate(amount, years, risk)
    mix = {k: float(v) for k, v in _GRID[(_band(years), RISKS.index(risk) + 1)].items()}
    keep = 1 if amount <= 10000 else 2 if amount <= 15000 else 3 if amount <= 25000 else 4 if amount <= 50000 else 99
    while len(mix) > keep:
        k = next(b for b in _MERGE_ORDER if b in mix)
        nxt = next(b for b in _MERGE_ORDER[_MERGE_ORDER.index(k) + 1:] if b in mix)
        mix[nxt] += mix.pop(k)
    return {b: mix[b] for b in ORDER if b in mix}


def expected_return(cat_key: str) -> float:
    return float(_EXPECTED.get(cat_key, 12.93))


def _spread(shares: list[float], total: float, unit: int) -> list[int]:
    """Split total by share (%), rounded to the nearest unit; the last scheme takes the remainder so rows always add up."""
    out: list[int] = []
    used = 0.0
    for i, pct in enumerate(shares):
        amt = total - used if i == len(shares) - 1 else min(math.floor(total * pct / 100 / unit + 0.5) * unit, total - used)
        used += amt
        out.append(int(round(amt)))
    return out


def source_fund(frame: pd.DataFrame, plan: str = "Regular") -> dict[str, Any]:
    """STP source: the top-scored liquid fund."""
    pool = frame[(frame["plan"] == plan) & (frame["quality"] == "ok") & (frame["cat"] == "liquid")]
    if pool.empty:
        raise ProposalError("No liquid scheme available as the STP source right now.")
    s = pool.sort_values(["fh_score", "aum_cr"], ascending=False, na_position="last").iloc[0]
    return {"code": s["code"], "name": s["name"], "category": BUCKET["liquid"][1], "exp_ret": expected_return("liquid")}


def suggest(frame: pd.DataFrame, amount: float, years: float, risk: str, plan: str = "Regular", mode: str = "lumpsum", sip: float = 0.0) -> list[dict[str, Any]]:
    """Scheme picks and the split of the lumpsum / monthly SIP. The last scheme takes the remainder so rows add up."""
    check(mode, amount, sip, 1 if mode == "swp" else 0, years)
    basis = amount if mode in _HAS_LUMP else sip * 12
    mix = allocation(basis, years, risk)
    if mode == "stp":  # liquid is the source, so the targets are the rest of the mix
        mix = {k: v for k, v in mix.items() if k != "liquid"} or {"short": 100.0}
        t = sum(mix.values())
        mix = {k: v * 100 / t for k, v in mix.items()}
    pool = frame[(frame["plan"] == plan) & (frame["quality"] == "ok")]
    picks: list[tuple[str, pd.Series, float]] = []
    for bucket, pct in mix.items():
        cat = BUCKET[bucket][0]
        top = pool[pool["cat"] == cat].sort_values(["fh_score", "aum_cr"], ascending=False, na_position="last").head(1 if pct <= 15 or basis <= 50000 else 2)
        picks += [(bucket, r, pct / len(top)) for _, r in top.iterrows()]
    if not picks:
        raise ProposalError("No schemes available for this profile right now.")
    shares = [p[2] for p in picks]
    lump = _spread(shares, amount, 1000) if mode in _HAS_LUMP else [0] * len(picks)
    sips = _spread(shares, sip, 100) if mode in _HAS_SIP else [0] * len(picks)
    return [{"code": r["code"], "name": r["name"], "category": BUCKET[b][1], "amount": lump[i], "sip": sips[i], "exp_ret": expected_return(r["cat"])} for i, (b, r, _) in enumerate(picks)]


def lookup(frame: pd.DataFrame, code: str) -> dict[str, Any]:
    """A scheme the adviser adds by hand: its name, category and the category's standard expected return."""
    hit = frame[frame["code"] == code]
    if hit.empty:
        raise ProposalError(f"Unknown scheme code {code}.")
    s = hit.iloc[0]
    return {"code": code, "name": s["name"], "category": _cat_label(s), "exp_ret": expected_return(s["cat"])}


def _cat_label(r: pd.Series) -> str:
    from app.backoffice.mf_screener import CATEGORY_GROUPS
    for g, items in CATEGORY_GROUPS.items():
        for k, lbl in items:
            if k == r["cat"]:
                return f"{g}: {lbl}"
    return str(r["cat"])


def _split(rows: list[dict[str, Any]], key: str, total: float) -> list[dict[str, Any]]:
    agg: dict[str, float] = {}
    for r in rows:
        agg[r[key]] = agg.get(r[key], 0) + r["inv"]
    return [{"name": k, "pct": round(v / total * 100, 2)} for k, v in sorted(agg.items())]


def _monthly(rate: float) -> float:
    return (1 + rate / 100) ** (1 / 12) - 1  # effective monthly rate, so a year of months compounds to exactly the annual rate


def _sip_fv(p: float, rate: float, n: int) -> float:
    i = _monthly(rate)  # instalment at the start of each month
    return p * n if i == 0 else p * ((1 + i) ** n - 1) / i * (1 + i)


def _project(mode: str, rows: list[dict[str, Any]], years: float, ret: float, withdraw: float, src_rate: float, upto: float | None = None) -> dict[str, Any]:
    """Value and the option-specific figures after `upto` years (default: the whole period). Lumpsum compounds yearly; SIP/STP/SWP monthly."""
    n = max(1, round(years * 12))  # the STP schedule always spreads over the full period
    yrs = years if upto is None else upto
    m = n if upto is None else round(upto * 12)
    lump, sip = sum(r["amount"] for r in rows), sum(r["sip"] for r in rows)
    x: dict[str, Any] = {"invested": int(lump + sip * m)}
    if mode == "stp":
        tv = [0.0] * len(rows)
        src = lump
        i_s = _monthly(src_rate)
        for _ in range(m):
            for k, r in enumerate(rows):
                tv[k] += r["amount"] / n
            src -= lump / n
            src *= 1 + i_s
            tv = [v * (1 + _monthly(r["exp_ret"])) for v, r in zip(tv, rows)]
        x.update(rows=[round(v) for v in tv], source=round(max(src, 0)))
        x["fv"] = sum(x["rows"]) + x["source"]
    elif mode == "swp":
        bal, out, months, i = lump, 0.0, 0, _monthly(ret)
        for _ in range(m):
            w = min(bal, withdraw)
            if w <= 0:
                break
            bal -= w
            out += w
            months += 1
            bal *= 1 + i
        x.update(fv=math.ceil(bal), withdrawn=int(round(out)), months=months, planned=n)
    else:  # lumpsum, SIP, or both: each scheme grows at its own rate
        x["rows"] = [round(r["amount"] * (1 + r["exp_ret"] / 100) ** yrs + _sip_fv(r["sip"], r["exp_ret"], m)) for r in rows]
        x["fv"] = sum(x["rows"])
    return x


@lru_cache(maxsize=1)
def _reference() -> dict[str, tuple[str, str]]:
    """Scheme code -> (riskometer wording, launch date) from the bundled AMFI/SEBI snapshot."""
    from app.backoffice.mf_reference import SNAPSHOT
    out: dict[str, tuple[str, str]] = {}
    if SNAPSHOT.exists():
        csv.field_size_limit(10**9)
        with gzip.open(SNAPSHOT, "rt", encoding="utf-8-sig", newline="") as fh:
            for r in csv.DictReader(fh):
                code = r.get("amfi_scheme_code")
                if code:
                    risk, launch = out.get(code, ("", ""))
                    out[code] = (risk or r.get("riskometer_level") or "", launch or r.get("launch_allotment_date") or "")
    return out


def _history(code: str, latest: pd.Timestamp, sip: bool, amount: float = 10_000) -> list[dict[str, Any] | None]:
    """Rs.10,000 (once, or monthly) over the last 1 / 3 / 5 / 10 years on month-end NAV; None where the fund is younger."""
    from app.backoffice.fund_performance import _nav
    from app.backoffice.fund_tools import xirr
    s = _nav(code)
    if s is not None and not pd.isna(latest):
        s = s[s.index <= latest]  # drop the running month (labelled with its future month end), or "1 year" would span 11 months
    out: list[dict[str, Any] | None] = []
    for y in (1, 3, 5, 10):
        if s is None or len(s) <= y * 12:
            out.append(None)
            continue
        pts = s.iloc[-(y * 12 + 1):]  # SIP: N instalments, valued one month after the last
        buys = pts.iloc[:-1] if sip else pts.iloc[:1]
        value = amount * float((pts.iloc[-1] / buys).sum())
        rate = xirr([(d, -amount) for d in buys.index] + [(pts.index[-1], value)])
        out.append({"invested": round(amount * len(buys)), "value": round(value), "rate": None if rate is None else round(rate, 2)})
    return out


def _n(v: float | None) -> str:
    return "-" if v is None else inr(v).replace("₹", "")


def _scheme_table(mode: str, clean: list[dict[str, Any]], years: float, x: dict[str, Any], source: dict[str, Any] | None) -> dict[str, Any]:
    from app.backoffice.fund_performance import _launch_dates, dmy
    n, ref, period = max(1, round(years * 12)), _reference(), f"{years:g} Years"
    lump_head = {"stp": "STP Amount (Rs.)", "swp": "Corpus (Rs.)"}.get(mode, "Lumpsum Amount (Rs.)")
    cols: list[tuple[str, Any]] = []  # (heading, value of one scheme)
    if mode in _HAS_LUMP:
        cols.append((lump_head, lambda i, c: c["amount"]))
    if mode in _HAS_SIP:
        cols += [("Monthly SIP Amount (Rs.)", lambda i, c: c["sip"]), ("Total Invested (Rs.)", lambda i, c: c["amount"] + c["sip"] * n)]
    if mode != "swp":
        cols.append(("Future Value", lambda i, c: x["rows"][i]))
    rows = []
    for i, c in enumerate(clean):
        risk, launch = ref.get(c["code"], ("", ""))
        launch = launch or _launch_dates().get(c["code"], "")
        launched = pd.to_datetime(launch, errors="coerce", format="mixed", dayfirst=not re.match(r"\d{4}-", launch))
        rows.append([c["name"], "-" if pd.isna(launched) else dmy(launched), c["category"],
                     re.sub(r"\s*risk$", "", risk.strip(), flags=re.I).title().replace(" To ", " to ") or "-",
                     period, f"{c['exp_ret']:g}%"] + [inr(f(i, c)) for _, f in cols])
    if source:
        rows.append([f"Source fund balance: {source['name']}", "-", source["category"], "-", period, f"{source['exp_ret']:g}%"]
                    + [inr(x["source"]) if h == "Future Value" else "-" for h, _ in cols])
    total = [inr(x["fv"] if h == "Future Value" else sum(f(i, c) for i, c in enumerate(clean))) for h, f in cols]
    return {"head": ["Scheme", "Inception Date", "Category", "Risk-O-Meter", "Period", "Expected Return (%)"] + [h for h, _ in cols], "rows": rows, "total": total}


# What each category invests in, in words a client reads easily.
_ABOUT = {
    "Small Cap": "Small companies (higher growth, more ups and downs)", "Mid Cap": "Medium-sized growing companies",
    "Large & Mid Cap": "Big and medium companies (balanced mix)", "Large and Mid Cap": "Big and medium companies (balanced mix)",
    "Large Cap": "Big, established companies (steadier)", "Flexi Cap": "All-size companies (flexible mix)",
    "Liquid": "Very short-term lending (low risk)", "Short Duration": "Short-term lending (low risk)", "Long Duration": "Longer-term lending",
    "Aggressive": "Mostly shares with some lending", "Conservative": "Mostly lending with some shares",
}


def _board(names: list[str], categories: list[str], hists: list[list[dict[str, Any] | None]], sip: bool) -> list[dict[str, Any]]:
    """Per period, the schemes ranked by yearly growth; funds too young for the period are listed apart."""
    out = []
    for p, period in enumerate(("1 Year", "3 Years", "5 Years", "10 Years")):
        have = sorted(((h[p]["rate"], n, c) for n, c, h in zip(names, categories, hists) if h[p] and h[p]["rate"] is not None), key=lambda t: -t[0])
        scale = max(5, math.ceil(max([r for r, _, _ in have] + [0]) / 5) * 5)
        rows = []
        for i, (rate, name, cat) in enumerate(have):
            rupees = math.floor(abs(rate) + 0.5)
            badge = "Fell" if rate < 0 else "Best growth" if i == 0 else "Very strong" if rate >= 20 else "Good" if rate >= 12 else "Modest"
            rows.append({"rank": i + 1, "name": name, "about": _ABOUT.get(cat.split(": ")[-1], cat), "rate": f"{rate:.1f}% a year",
                         "line": f"Every ₹100 {'fell' if rate < 0 else 'grew'} by", "rupees": f"{'-' if rate < 0 else '+'}₹{rupees} a year",
                         "badge": badge, "width": round(max(rate, 0) / scale * 100, 1)})
        young = [n for n, h in zip(names, hists) if not h[p] or h[p]["rate"] is None]
        out.append({"period": period, "rows": rows, "young": young,
                    "note": f"Longer bar = more money earned each year when you {'save monthly' if sip else 'invest once'}."})
    return out


def _history_tables(mode: str, clean: list[dict[str, Any]], latest: pd.Timestamp) -> list[dict[str, Any]]:
    from app.backoffice.fund_performance import _short
    out = []
    as_on = "" if pd.isna(latest) else f" as on {(latest if latest.is_month_end else latest - pd.offsets.MonthEnd(1)):%d-%m-%Y}"
    for sip in [False] * (mode in _HAS_LUMP) + [True] * (mode in _HAS_SIP):
        rate = "XIRR" if sip else "CAGR"
        rows, hists = [], []
        for c in clean:
            hist = _history(c["code"], latest, sip)
            hists.append(hist)
            name = _short(c["name"])
            rows.append([name] + [v for h in hist for v in (["-"] * 3 if h is None else [_n(h["invested"]), _n(h["value"]), "-" if h["rate"] is None else f"{h['rate']:.2f}"])])
        out.append({"title": f"Growth of Rs. 10,000 {'Monthly SIP' if sip else 'Lumpsum'} - (Historical Return{as_on})",
                    "head": ["Tot SIP Inv" if sip else "Invested", "Curr Value", f"{rate} (%)"], "rows": rows,
                    "board_title": f"How Much Your Money Grew (Yearly{', saving monthly' if sip else ', invested once'})",
                    "board": _board([c["name"].split(" - ")[0] for c in clean], [c["category"] for c in clean], hists, sip)})
    return out


def _cashflow(mode: str, clean: list[dict[str, Any]], years: float, ret: float, withdraw: float, src_rate: float) -> dict[str, Any]:
    """Month by month. For SIP-only, "Gain" includes that month's instalment, as the reference presentation shows it."""
    n, sip_only = max(1, round(years * 12)), mode in ("sip", "sip_custom")
    lump = sum(c["amount"] for c in clean)
    prev, put, taken, rows = lump if mode in ("stp", "swp") else 0, 0, 0, []
    for m in range(1, n + 1):
        q = _project(mode, clean, years, ret, withdraw, src_rate, None if m == n else m / 12)
        end = q["fv"]
        if mode == "swp":
            flow, taken = q["withdrawn"] - taken, q["withdrawn"]
            gain = end - prev + flow
        elif mode == "stp":
            flow, gain = round(lump / n), end - prev  # a transfer moves money inside the portfolio
        else:
            flow, put = q["invested"] - put, q["invested"]
            gain = end - prev - (0 if sip_only else flow)
        rows.append([str(m), _n(prev), _n(flow), _n(gain), _n(end)])
        prev = end
    flow_head = "SIP Amount" if sip_only else {"stp": "Amount Transferred", "swp": "Withdrawal"}.get(mode, "Amount Invested")
    return {"title": f"{MODES[mode].replace(' Custom', '')} Cash Flow", "head": ["Month", "Balance at Start", flow_head, "Gain", "Balance at End"], "rows": rows}


def _topup(clean: list[dict[str, Any]], years: float, base: int) -> dict[str, Any]:
    """What the SIP becomes if the instalment is raised every year; a lumpsum alongside it stays as it is."""
    n = max(1, round(years * 12))
    lump, sip = sum(c["amount"] for c in clean), sum(c["sip"] for c in clean)
    rows, chart = [], []
    for g in (0, 5, 10, 15):
        step = [(1 + g / 100) ** (m // 12) for m in range(n)]
        invested = round(lump + sip * sum(step))
        fv = base if g == 0 else round(sum(c["amount"] * (1 + c["exp_ret"] / 100) ** years
                                           + c["sip"] * sum(f * (1 + _monthly(c["exp_ret"])) ** (n - m) for m, f in enumerate(step)) for c in clean))
        rows.append([f"SIP Amount With {g}% Annual Top-up" if g else "SIP Amount Without Top-up", _n(sip), _n(invested), _n(fv - invested), _n(fv),
                     _n(fv - base) if g else "-", f"{(fv - base) / base * 100:.2f}" if g else "-"])
        chart.append({"name": f"{g}% top-up" if g else "No top-up", "invested": invested, "growth": fv - invested, "fv": fv})
    return {"title": f"SIP with Top-up - {years:g} Years", "subtitle": "(What if you do the SIP with Annual Top up)", "chart": chart, "rows": rows,
            "head": ["Top-up", "Initial SIP Amount", "Total Amount Invested", "Total Growth", "Total Future Value", "Enhanced Growth Amount", "Enhanced Growth (%)"]}


def _kpis(mode: str, lump: float, sip: float, years: float, ret: float, x: dict[str, Any], withdraw: float, src_rate: float) -> list[dict[str, Any]]:
    """The summary strip, in the presentation's order; `main` marks the headline figure."""
    k = lambda label, value, fmt="inr": {"label": label, "value": value, "fmt": fmt}  # noqa: E731
    growth = k("Total Growth", x["fv"] + x.get("withdrawn", 0) - x["invested"])
    end = {**k("Corpus Left" if mode == "swp" else "Total Future Value", x["fv"]), "main": True}
    rt = k("Target Return" if mode == "stp" else "Expected Return", ret, "pct")
    if mode == "swp":
        lasted = "Whole period" if x["months"] >= x["planned"] else f"{x['months'] / 12:.1f} years"
        return [k("Corpus", lump), k("Monthly Withdrawal", withdraw), k("SWP Period", years, "yrs"), rt, k("Total Withdrawn", x["withdrawn"]), growth, end,
                k("Withdrawals Last", lasted, "text")]
    if mode == "stp":
        return [k("STP Amount", lump), k("STP Period", years, "yrs"), rt, k("Source Return", src_rate, "pct"), growth, end]
    head = ([k("Lumpsum Amount", lump)] if mode in _HAS_LUMP else []) + ([k("SIP Amount", sip)] if mode in _HAS_SIP else [])
    return head + [k("SIP Period" if mode in ("sip", "sip_custom") else "Period", years, "yrs"), rt, k("Total Invested", x["invested"]), growth, end]


def _glance(mode: str, clean: list[dict[str, Any]], years: float, ret: float, x: dict[str, Any], path: list[dict[str, Any]],
            topup: dict[str, Any] | None, by_code: pd.DataFrame, inv_total: float) -> dict[str, Any]:
    """The one-page dashboard: headline figures, bar chart, year-by-year schedule, risk figures and scheme analytics."""
    last = path[-1]
    gain = lambda q: q["value"] + q["withdrawn"] - q["invested"]  # noqa: E731
    k = lambda label, value, badge="", main=False: {"label": label, "value": short_inr(value), "badge": badge, "main": main}  # noqa: E731
    sip_mode = mode in _HAS_SIP
    if mode == "swp":
        kpis = [k("Corpus", last["invested"]), k("Corpus left", last["value"], main=True), k("Total withdrawn", last["withdrawn"])]
    else:
        up = (last["value"] / last["invested"] - 1) * 100 if last["invested"] else 0
        kpis = [k("STP amount" if mode == "stp" else "Invested", last["invested"]), k(f"Projected ({years:g} Years)", last["value"], f"{up:+.1f}%", not sip_mode)]
        if topup:
            best = topup["chart"][-1]
            kpis.append(k("15% Top-up", best["fv"], f"+{short_inr(best['fv'] - topup['chart'][0]['fv'])}", True))
        else:
            kpis.append(k("Total growth", gain(last)))

    # at most about seven years, always ending on the last one
    later = path[1:]
    step = max(1, math.ceil(len(later) / 7))
    picked = later[::-1][::step][::-1]
    flow = {"swp": "Withdrawn so far", "sip": "Added since", "sip_custom": "Added since", "lumpsum_sip": "Added since"}.get(mode)
    rows, prev = [], path[0]
    for q in picked:
        row = [f"Year {q['year']:g}"]
        if mode == "swp":
            row.append(_n(q["withdrawn"]))
        elif flow:
            row.append(_n(q["invested"] - prev["invested"]))
        rows.append(row + [_n(q["invested"]), _n(q["value"]), _n(gain(q))])
        prev = q
    if flow == "Added since":
        flow = "Added in year" if step == 1 else "Added in period"
    schedule = {"head": ["Year"] + ([flow] if flow else []) + ["Invested", "Corpus left" if mode == "swp" else "Projected value", "Wealth gain"], "rows": rows}

    if topup:
        bars = {"title": "Future value with annual top-up", "labels": ["Invested", "Growth"],
                "rows": [{"name": c["name"], "a": c["invested"], "b": c["growth"]} for c in topup["chart"]]}
    elif mode == "swp":
        bars = {"title": "Money withdrawn and corpus left", "labels": ["Withdrawn", "Corpus left"],
                "rows": [{"name": f"Year {q['year']:g}", "a": q["withdrawn"], "b": q["value"]} for q in picked]}
    else:
        bars = {"title": "Value year by year", "labels": ["Invested", "Growth"],
                "rows": [{"name": f"Year {q['year']:g}", "a": q["invested"], "b": q["value"] - q["invested"]} for q in picked]}
    for b in bars["rows"]:
        b.update(total=b["a"] + b["b"], label=short_inr(b["a"] + b["b"]))

    def metric(c: dict[str, Any], col: str) -> float | None:
        v = by_code.at[c["code"], col] if col in by_code.columns else None
        return None if v is None or pd.isna(v) else float(v)

    def weighted(col: str, fmt: str) -> str:
        have = [(metric(c, col), c["inv"]) for c in clean]
        have = [(v, w) for v, w in have if v is not None]
        return fmt.format(sum(v * w for v, w in have) / sum(w for _, w in have)) if have else "-"

    risk = [["Expected return", f"{ret:g}% a year"], ["Sharpe ratio", weighted("sharpe_3y", "{:.2f}")],
            ["Beta against category", weighted("beta_3y", "{:.2f}")], ["Standard deviation", weighted("vol_3y", "{:.1f}%")],
            ["Expense ratio", weighted("ter", "{:.2f}%")], ["Maximum fall", weighted("max_dd_3y", "{:.1f}%")]]

    money = ([("Corpus" if mode == "swp" else "STP amount" if mode == "stp" else "Lumpsum", "amount")] if mode in _HAS_LUMP else []) + ([("Monthly SIP", "sip")] if sip_mode else [])
    fv = [] if mode == "swp" else ["Projected value"]
    table = {"head": ["Scheme Name", "Category", "Weight"] + [h for h, _ in money] + ["3 Years CAGR", "Expense ratio"] + fv, "rows": []}
    for i, c in enumerate(clean):
        cagr, ter = metric(c, "cagr_3y"), metric(c, "ter")
        table["rows"].append([c["name"], c["category"], f"{c['inv'] / inv_total * 100:.1f}%"] + [_n(c[key]) for _, key in money]
                             + ["-" if cagr is None else f"{cagr:.2f}%", "-" if ter is None else f"{ter:.2f}%"] + ([_n(x["rows"][i])] if fv else []))
    return {"kpis": kpis, "bars": bars, "schedule": schedule, "risk": risk, "table": table,
            "risk_note": "Sharpe, beta, standard deviation and maximum fall are over 3 Years. Risk figures are averages of the schemes, weighted by the money in each; schemes without data are left out. Past data, not a forecast."}


def build(frame: pd.DataFrame, years: float, rows: list[dict[str, Any]], amount: float | None = None,
          mode: str = "lumpsum", sip: float | None = None, withdraw: float = 0.0, source: str | None = None) -> dict[str, Any]:
    """Everything the proposal shows, for the scheme rows the adviser settled on (amounts, expected return editable)."""
    if mode not in MODES:
        raise ProposalError("Select an investment option.")
    if not rows:
        raise ProposalError("Add at least one scheme.")
    by_code = frame.drop_duplicates("code").set_index("code")
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)  # noqa: E731
    clean: list[dict[str, Any]] = []
    for r in rows:
        code = str(r.get("code", "")).strip()
        if code not in by_code.index:
            raise ProposalError(f"Unknown scheme code {code or '(blank)'}.")
        name = by_code.at[code, "name"]
        amt, sp, er = r.get("amount") or 0, r.get("sip") or 0, r.get("exp_ret")
        if mode in _HAS_LUMP and mode != "lumpsum_sip" and not (num(amt) and amt > 0):
            raise ProposalError(f"Enter the {'corpus' if mode == 'swp' else 'amount'} for {name}.")
        if mode in ("sip", "sip_custom") and not (num(sp) and sp > 0):
            raise ProposalError(f"Enter the monthly SIP for {name}.")
        if mode == "lumpsum_sip" and not (num(amt) and num(sp) and amt >= 0 and sp >= 0 and amt + sp > 0):
            raise ProposalError(f"Enter a lumpsum or a monthly SIP for {name}.")
        if not num(er) or not (-50 <= er <= 100):
            raise ProposalError(f"Enter the expected return (%) for {name}.")
        if any(c["code"] == code for c in clean):
            raise ProposalError(f"{name} is added twice.")
        s = by_code.loc[code]
        clean.append({"code": code, "name": name, "category": _cat_label(s),
                      "amount": round(float(amt)) if mode in _HAS_LUMP else 0, "sip": round(float(sp)) if mode in _HAS_SIP else 0, "exp_ret": float(er)})
    n = max(1, round(years * 12))
    for c in clean:  # weight of each scheme = the money it receives over the whole period
        c["inv"] = c["amount"] + c["sip"] * n
    total = float(sum(c["amount"] for c in clean))
    sip_total = float(sum(c["sip"] for c in clean))
    inv_total = float(sum(c["inv"] for c in clean))
    if amount is not None and mode in _HAS_LUMP and total > amount + 0.5:
        raise ProposalError("Total investment amount exceeds the proposal amount.")
    if sip is not None and mode in _HAS_SIP and sip_total > sip + 0.5:
        raise ProposalError("Total monthly SIP exceeds the proposal SIP amount.")
    check(mode, total, sip_total, withdraw, years)
    ret = round(sum(c["exp_ret"] * c["inv"] / inv_total for c in clean), 2)
    src = None
    src_rate = 0.0
    if mode == "stp":
        src = source_fund(frame) if not source else {**lookup(frame, source)}
        src_rate = src["exp_ret"]
    x = _project(mode, clean, years, ret, withdraw, src_rate)
    pts = sorted({*range(int(years) + 1), years})  # year-by-year path for the growth chart
    curve, path = [], []
    for y in pts:
        q = _project(mode, clean, years, ret, withdraw, src_rate, y)
        curve.append({"year": y, "invested": q["invested"] if mode in _HAS_SIP else int(total), "value": q["fv"]})
        path.append({**curve[-1], "withdrawn": q.get("withdrawn", 0)})
    latest = pd.to_datetime(frame["nav_date"], format="%d-%b-%Y", errors="coerce").max()
    report = {
        "schemes": _scheme_table(mode, clean, years, x, src),
        "history": _history_tables(mode, clean, latest),
        "cashflow": _cashflow(mode, clean, years, ret, withdraw, src_rate),
        "topup": _topup(clean, years, x["fv"]) if mode in _HAS_SIP else None,
        "curve_labels": {"stp": ["Value of STP portfolio", "Amount invested"], "swp": ["Corpus remaining", "Starting corpus"]}.get(mode, ["Projected value", "Amount invested"]),
    }
    report["glance"] = _glance(mode, clean, years, ret, x, path, report["topup"], by_code, inv_total)
    return {
        "mode": mode, "title": MODES[mode], "amount": int(total), "sip": int(sip_total), "invested": x["invested"], "years": years, "expected_return": ret,
        "future_value": x["fv"], "curve": curve, "kpis": _kpis(mode, total, sip_total, years, ret, x, withdraw, src_rate), "source": src, "report": report,
        "schemes": [{"code": c["code"], "name": c["name"], "category": c["category"], "amount": c["amount"], "sip": c["sip"], "exp_ret": c["exp_ret"],
                     "alloc_pct": round(c["inv"] / inv_total * 100, 2)} for c in clean],
        "category": _split(clean, "category", inv_total),
        "notes": {"nav_as_of": nav_as_of(frame)},
    }
