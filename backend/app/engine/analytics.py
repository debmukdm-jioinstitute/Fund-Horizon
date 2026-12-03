from __future__ import annotations
"""Pure analytics engine functions on NAV series. Money in rupees.

All calculations take clean NAV series and/or parameters and return plain Python dicts/floats.
Numbers are deterministic; no LLM and no network calls.
"""

import math
from datetime import date
from typing import Any

import numpy as np
import pandas as pd

from app.backoffice.analytics.pms_math import DAY_COUNT
from app.db.d1 import on_workers

if not on_workers():
    import scipy.cluster.hierarchy as sch
    from scipy.optimize import brentq

    if not hasattr(sch, "_LINKAGE_METHODS"):
        sch._LINKAGE_METHODS = ["single", "complete", "average", "weighted", "centroid", "median", "ward"]

    from pypfopt import EfficientFrontier, HRPOpt, expected_returns, risk_models


def nav_at(s: pd.Series, ts: pd.Timestamp) -> float:
    """NAV on or immediately before timestamp ts. Returns NaN if before first date."""
    if s.empty:
        return float("nan")
    i = s.index.searchsorted(ts, side="right") - 1
    return float(s.iloc[i]) if i >= 0 else float("nan")


def trailing_return(s: pd.Series, years: float | None = None, months: int | None = None) -> float | None:
    """Trailing return over specified years or months.

    For periods > 1 year, returns annualised CAGR: (v1/v0)^(1/years) - 1.
    For periods <= 1 year, returns absolute return: v1/v0 - 1.
    """
    if len(s) < 2:
        return None
    end = s.index[-1]
    if years is not None:
        start = end - pd.DateOffset(years=years)
    elif months is not None:
        start = end - pd.DateOffset(months=months)
    else:
        return None

    if start < s.index[0]:
        return None
    v0 = nav_at(s, start)
    v1 = float(s.iloc[-1])
    if math.isnan(v0) or v0 <= 0 or v1 <= 0:
        return None
    if years is not None and years > 1:
        return float((v1 / v0) ** (1.0 / years) - 1.0)
    return float(v1 / v0 - 1.0)


def cagr(s: pd.Series, years: float | None = None) -> float | None:
    """Annualised CAGR over years (or full series length if years is None)."""
    if len(s) < 2:
        return None
    if years is None:
        span_years = (s.index[-1] - s.index[0]).days / DAY_COUNT
        if span_years < 1.0:
            return None
        v0, v1 = float(s.iloc[0]), float(s.iloc[-1])
        if v0 <= 0 or v1 <= 0:
            return None
        return float((v1 / v0) ** (1.0 / span_years) - 1.0)
    return trailing_return(s, years=years)


def rolling_returns(s: pd.Series, window_years: int = 1) -> pd.Series:
    """Monthly-sampled rolling CAGR series for a given window in years."""
    if s.empty:
        return pd.Series(dtype=float)
    m = s.resample("ME").last().dropna()
    k = window_years * 12
    if len(m) <= k:
        return pd.Series(dtype=float)
    r = (m / m.shift(k)) ** (1.0 / window_years) - 1.0
    return r.dropna()


def rolling_return_stats(s: pd.Series, window_years: int = 1) -> dict[str, float | None]:
    """Summary statistics of rolling CAGR: min, median, max, pct_positive, and dispersion."""
    r = rolling_returns(s, window_years)
    if r.empty:
        return {
            "min": None,
            "median": None,
            "max": None,
            "pct_positive": None,
            "dispersion": None,
            "n": 0,
        }
    r_min = float(r.min())
    r_max = float(r.max())
    r_med = float(r.median())
    pct_pos = float((r > 0).mean())
    disp = float(r_max - r_min)
    return {
        "min": r_min,
        "median": r_med,
        "max": r_max,
        "pct_positive": pct_pos,
        "dispersion": disp,
        "n": len(r),
    }


def annualized_volatility(s: pd.Series, periods_per_year: int = 12) -> float:
    """Annualised volatility of percentage changes in NAV."""
    ret = s.pct_change().dropna()
    if len(ret) < 2:
        return 0.0
    return float(ret.std() * math.sqrt(periods_per_year))


def sharpe_ratio(cagr_val: float | None, ann_vol: float, rf: float = 0.065) -> float | None:
    """Annualised Sharpe ratio: (CAGR - rf) / volatility. Returns None if vol is negligible."""
    if cagr_val is None or ann_vol < 1e-4:
        return None
    return float((cagr_val - rf) / ann_vol)


def sortino_ratio(
    s: pd.Series, cagr_val: float | None, rf: float = 0.065, periods_per_year: int = 12
) -> float | None:
    """Annualised Sortino ratio using downside standard deviation."""
    if cagr_val is None:
        return None
    ret = s.pct_change().dropna()
    downside = ret[ret < 0]
    if len(downside) < 2:
        return None
    down_vol = float(downside.std() * math.sqrt(periods_per_year))
    if down_vol < 1e-4:
        return None
    return float((cagr_val - rf) / down_vol)


def _monthly_excess(s: pd.Series, rf: float) -> pd.Series:
    """Monthly NAV returns minus the monthly risk-free rate (rf is an annual rate)."""
    return s.pct_change().dropna() - ((1.0 + rf) ** (1.0 / 12.0) - 1.0)


def sharpe_monthly(s: pd.Series, rf: float = 0.065) -> float | None:
    """Annualised Sharpe: mean monthly excess return / its std, scaled by sqrt(12). Needs a month-end NAV series."""
    ex = _monthly_excess(s, rf)
    if len(ex) < 12 or ex.std() < 1e-6:
        return None
    return float(ex.mean() / ex.std() * math.sqrt(12))


def sortino_monthly(s: pd.Series, rf: float = 0.065) -> float | None:
    """Annualised Sortino: mean monthly excess / downside deviation (below rf), scaled by sqrt(12)."""
    ex = _monthly_excess(s, rf)
    dd = math.sqrt(float((ex.clip(upper=0.0) ** 2).mean())) if len(ex) else 0.0
    if len(ex) < 12 or dd < 1e-6:
        return None
    return float(ex.mean() / dd * math.sqrt(12))


def max_drawdown(s: pd.Series) -> float:
    """Maximum peak-to-trough decline (negative or 0.0)."""
    if len(s) < 2:
        return 0.0
    cum_max = s.cummax()
    dd = s / cum_max - 1.0
    return float(dd.min())


def max_drawdown_duration(s: pd.Series) -> dict[str, Any]:
    """Find the longest underwater period and the duration of the deepest drawdown.

    Returns max duration in months, dates/NAVs for peak, trough, and recovery,
    and detailed episode history.
    """
    if len(s) < 2:
        return {
            "longest_underwater_months": 0,
            "max_drawdown": 0.0,
            "peak_date": None,
            "peak_nav": None,
            "trough_date": None,
            "trough_nav": None,
            "recovery_date": None,
            "recovery_nav": None,
            "longest_underwater": None,
            "episodes": [],
        }
    cum_max = s.cummax()
    dd = s / cum_max - 1.0
    worst_dd = float(dd.min())
    worst_idx = dd.idxmin()

    # Find the peak date preceding the worst trough
    peak_date = s.loc[:worst_idx].idxmax()
    rec_slice = s.loc[worst_idx:][s.loc[worst_idx:] >= s.loc[peak_date]]
    recovery_date = rec_slice.index[0] if len(rec_slice) > 0 else None

    # Track consecutive underwater periods in months
    underwater = dd < 0
    episodes: list[dict[str, Any]] = []
    cur_streak = 0
    cur_start = None
    cur_peak = None
    cur_trough = None
    cur_min_dd = 0.0

    for d, is_under in underwater.items():
        if is_under:
            if cur_streak == 0:
                cur_start = d
                cur_peak = s.loc[:d].idxmax()
                cur_trough = d
                cur_min_dd = float(dd.loc[d])
            else:
                if float(dd.loc[d]) < cur_min_dd:
                    cur_min_dd = float(dd.loc[d])
                    cur_trough = d
            cur_streak += 1
        else:
            if cur_streak > 0 and cur_peak is not None and cur_start is not None and cur_trough is not None:
                episodes.append({
                    "peak_date": str(cur_peak.date()),
                    "peak_nav": round(float(s.loc[cur_peak]), 4),
                    "start_date": str(cur_start.date()),
                    "trough_date": str(cur_trough.date()),
                    "trough_nav": round(float(s.loc[cur_trough]), 4),
                    "recovery_date": str(d.date()),
                    "recovery_nav": round(float(s.loc[d]), 4),
                    "max_drop": round(cur_min_dd, 4),
                    "months": cur_streak,
                    "recovered": True,
                })
                cur_streak = 0
                cur_start = None
                cur_peak = None
                cur_trough = None

    if cur_streak > 0 and cur_peak is not None and cur_start is not None and cur_trough is not None:
        episodes.append({
            "peak_date": str(cur_peak.date()),
            "peak_nav": round(float(s.loc[cur_peak]), 4),
            "start_date": str(cur_start.date()),
            "trough_date": str(cur_trough.date()),
            "trough_nav": round(float(s.loc[cur_trough]), 4),
            "recovery_date": None,
            "recovery_nav": None,
            "max_drop": round(cur_min_dd, 4),
            "months": cur_streak,
            "recovered": False,
        })

    longest_ep = max(episodes, key=lambda x: x["months"]) if episodes else None
    top_episodes = sorted(episodes, key=lambda x: (x["max_drop"], -x["months"]))[:5]

    return {
        "longest_underwater_months": int(longest_ep["months"]) if longest_ep else 0,
        "max_drawdown": worst_dd,
        "peak_date": str(peak_date.date()) if peak_date is not None else None,
        "peak_nav": round(float(s.loc[peak_date]), 4) if peak_date is not None else None,
        "trough_date": str(worst_idx.date()) if worst_idx is not None else None,
        "trough_nav": round(float(s.loc[worst_idx]), 4) if worst_idx is not None else None,
        "recovery_date": str(recovery_date.date()) if recovery_date is not None else None,
        "recovery_nav": round(float(s.loc[recovery_date]), 4) if recovery_date is not None else None,
        "longest_underwater": longest_ep,
        "episodes": top_episodes,
    }


def sip_xirr(
    s: pd.Series,
    pmt: float = 1000.0,
    cash_flows: list[tuple[date | pd.Timestamp, float]] | None = None,
    years: float | None = None,
) -> float | None:
    """Calculate annualised XIRR for a regular monthly SIP (or arbitrary cash flows).

    If cash_flows is provided, solves for the internal rate of return of those dated flows.
    Otherwise, simulates investing `pmt` at each date in `s`, redeeming at final NAV.
    `years` restricts the SIP window to the trailing period ending at the last NAV.
    """
    if cash_flows is not None:
        if len(cash_flows) < 2:
            return None
        d0 = pd.Timestamp(cash_flows[0][0])
        t_years = np.array([(pd.Timestamp(d) - d0).days / DAY_COUNT for d, _ in cash_flows])
        amounts = np.array([amt for _, amt in cash_flows])

        def npv_custom(r: float) -> float:
            df = (1.0 + r) ** (-t_years)
            return float(np.sum(amounts * df))

        try:
            return float(brentq(npv_custom, -0.95, 10.0))
        except Exception:
            return None

    if years is not None and len(s) >= 2:
        start = s.index[-1] - pd.DateOffset(years=years)
        s = s.loc[s.index >= start]
    if len(s) < 3:
        return None
    dates = s.index
    navs = s.to_numpy(dtype=float)
    if (navs <= 0).any():
        return None
    units = pmt / navs
    total_units = float(units[:-1].sum())
    final_val = float(total_units * navs[-1])

    d0 = dates[0]
    t_years = np.array([(d - d0).days / DAY_COUNT for d in dates])

    def npv_sip(r: float) -> float:
        df = (1.0 + r) ** (-t_years)
        return float(-pmt * np.sum(df[:-1]) + final_val * df[-1])

    try:
        return float(brentq(npv_sip, -0.90, 5.0))
    except Exception:
        return None


def xirr(cash_flows: list[tuple[date | pd.Timestamp, float]]) -> float | None:
    """Calculate annualised internal rate of return for arbitrary dated cash flows.

    Cash flows must be a list of (date, amount). Outflows (investments) should be negative,
    inflows (redemptions, terminal value) should be positive. Returns None if unable to solve.
    """
    return sip_xirr(pd.Series(dtype=float), cash_flows=cash_flows)


_RETURN_LIKE_ABS = 1.0
_RETURN_LIKE_SHARE = 0.90
_MIN_BENCH_MOVE = 1e-4


def _as_periodic_returns(s: pd.Series) -> pd.Series:
    """NAV levels -> pct_change; already-return series (category medians) left as-is.

    `stress.category_median_series` is a monthly return series. Passing it through
    `pct_change` again (the live fund-page bug) produced ~0 upside and negative
    downside capture on debt funds.
    """
    sample = s.dropna()
    if sample.empty:
        return sample
    share_small = float((sample.abs() < _RETURN_LIKE_ABS).mean())
    if share_small >= _RETURN_LIKE_SHARE and float(sample.max()) < 2.0:
        return sample
    return sample.pct_change().dropna()


def _compounded_capture(fund_rets: pd.Series, bench_rets: pd.Series) -> float | None:
    """Geometric capture in percent, or None when the ratio is not meaningful."""
    f_c = float(np.prod(1.0 + fund_rets) - 1.0)
    b_c = float(np.prod(1.0 + bench_rets) - 1.0)
    if abs(b_c) < _MIN_BENCH_MOVE:
        return None
    # Opposite signs (fund up while the benchmark is down, or vice versa) on a
    # low-vol debt/category-median series are noise, not a useful capture ratio.
    if f_c * b_c < 0:
        return None
    return float((f_c / b_c) * 100.0)


def capture_ratios(fund_series: pd.Series, benchmark_series: pd.Series) -> dict[str, float | None]:
    """Compute upside and downside capture ratio of fund vs benchmark over common dates.

    Accepts NAV levels or already-computed periodic returns for either series.
    Ratios are in percent (100 = in line with the benchmark). Negative or
    opposite-sign compounded moves are returned as None rather than a
    nonsensical figure.
    """
    common_idx = fund_series.index.intersection(benchmark_series.index)
    if len(common_idx) < 12:
        return {"upside_capture": None, "downside_capture": None, "common_periods": len(common_idx)}

    f_ret = _as_periodic_returns(fund_series.loc[common_idx])
    b_ret = _as_periodic_returns(benchmark_series.loc[common_idx])
    aligned_idx = f_ret.index.intersection(b_ret.index)
    if len(aligned_idx) < 6:
        return {"upside_capture": None, "downside_capture": None, "common_periods": len(aligned_idx)}

    f = f_ret.loc[aligned_idx]
    b = b_ret.loc[aligned_idx]

    up_mask = b > 0
    up_count = int(up_mask.sum())
    upside_ratio: float | None = None
    if up_count >= 3:
        upside_ratio = _compounded_capture(f[up_mask], b[up_mask])

    down_mask = b < 0
    down_count = int(down_mask.sum())
    downside_ratio: float | None = None
    if down_count >= 3:
        downside_ratio = _compounded_capture(f[down_mask], b[down_mask])

    return {
        "upside_capture": upside_ratio,
        "downside_capture": downside_ratio,
        "up_periods": up_count,
        "down_periods": down_count,
        "common_periods": len(aligned_idx),
    }


def return_correlation_matrix(
    schemes_navs: dict[str, pd.Series], threshold: float = 0.80
) -> dict[str, Any]:
    """Correlation matrix of monthly NAV returns and high-overlap pairs.

    Labelled clearly as 'return-correlation overlap, not holdings overlap'.
    """
    if len(schemes_navs) < 2:
        codes = list(schemes_navs.keys())
        return {
            "codes": codes,
            "matrix": [[1.0]] if codes else [],
            "flagged_pairs": [],
            "label": "return-correlation overlap, not holdings overlap",
        }

    # Extract percentage changes for each fund
    rets_dict = {code: s.pct_change().dropna() for code, s in schemes_navs.items() if len(s) >= 6}
    if len(rets_dict) < 2:
        return {
            "codes": list(schemes_navs.keys()),
            "matrix": [],
            "flagged_pairs": [],
            "label": "return-correlation overlap, not holdings overlap",
        }

    df_rets = pd.DataFrame(rets_dict).dropna(how="all")
    corr = df_rets.corr()
    codes = list(corr.columns)
    matrix = [[round(float(corr.iloc[i, j]), 4) if pd.notna(corr.iloc[i, j]) else 0.0
               for j in range(len(codes))] for i in range(len(codes))]

    flagged_pairs = []
    for i in range(len(codes)):
        for j in range(i + 1, len(codes)):
            val = float(corr.iloc[i, j])
            if pd.notna(val) and val >= threshold:
                flagged_pairs.append({
                    "scheme_1": codes[i],
                    "scheme_2": codes[j],
                    "correlation": round(val, 4),
                    "note": f"High return correlation ({val:.2f} >= {threshold:.2f}); return-correlation overlap, not holdings overlap",
                })

    return {
        "codes": codes,
        "matrix": matrix,
        "flagged_pairs": flagged_pairs,
        "label": "return-correlation overlap, not holdings overlap",
    }


def optimize_portfolio_weights(
    schemes_navs: dict[str, pd.Series],
    min_weight: float = 0.02,
    max_weight: float = 0.40,
    rf: float = 0.065,
) -> dict[str, Any]:
    """Illustrative alternative weights view via PyPortfolioOpt (Max Sharpe, Min Volatility, HRP).

    Does NOT replace risk-band asset allocation tables; labelled as illustrative.
    """
    codes = [c for c, s in schemes_navs.items() if len(s) >= 12]
    if len(codes) < 2:
        return {
            "max_sharpe": None,
            "min_volatility": None,
            "hrp": None,
            "disclaimer": "Illustrative alternative weights; does not replace risk-band allocation.",
        }

    # Align prices
    price_df = pd.DataFrame({c: schemes_navs[c] for c in codes}).dropna(how="any")
    if len(price_df) < 12:
        return {
            "max_sharpe": None,
            "min_volatility": None,
            "hrp": None,
            "disclaimer": "Insufficient common price history for portfolio optimization.",
        }

    out: dict[str, Any] = {
        "disclaimer": "Illustrative alternative weights; does not replace risk-band allocation.",
    }

    try:
        mu = expected_returns.mean_historical_return(price_df, frequency=12)
        S = risk_models.sample_cov(price_df, frequency=12)

        # Max Sharpe
        bounds = (min_weight, max_weight)
        ef_sharpe = EfficientFrontier(mu, S, weight_bounds=bounds)
        effective_rf = rf
        max_mu = float(mu.max())
        if max_mu <= rf:
            effective_rf = max(0.0, max_mu - 0.01)
        try:
            ef_sharpe.max_sharpe(risk_free_rate=effective_rf)
            out["max_sharpe"] = {k: round(float(v), 4) for k, v in ef_sharpe.clean_weights().items()}
        except Exception:
            ef_sharpe = EfficientFrontier(mu, S, weight_bounds=bounds)
            ef_sharpe.min_volatility()
            out["max_sharpe"] = {k: round(float(v), 4) for k, v in ef_sharpe.clean_weights().items()}

        # Min Volatility
        ef_vol = EfficientFrontier(mu, S, weight_bounds=bounds)
        ef_vol.min_volatility()
        out["min_volatility"] = {k: round(float(v), 4) for k, v in ef_vol.clean_weights().items()}

        # HRP
        rets = price_df.pct_change().dropna()
        hrp = HRPOpt(rets)
        out["hrp"] = {k: round(float(v), 4) for k, v in hrp.optimize().items()}
    except Exception as e:
        out["error"] = str(e)
        out["max_sharpe"] = None
        out["min_volatility"] = None
        out["hrp"] = None

    return out


def beta(fund_series: pd.Series, benchmark_series: pd.Series) -> float | None:
    """Compute Beta of fund vs benchmark: cov(R_p, R_b) / var(R_b)."""
    f_ret = _as_periodic_returns(fund_series)
    b_ret = _as_periodic_returns(benchmark_series)
    common_idx = f_ret.index.intersection(b_ret.index)
    if len(common_idx) < 12:
        return None
    f = f_ret.loc[common_idx]
    b = b_ret.loc[common_idx]
    var_b = float(b.var())
    if math.isnan(var_b) or var_b < 1e-12:
        return None
    cov_fb = float(f.cov(b))
    if math.isnan(cov_fb):
        return None
    return float(cov_fb / var_b)


def jensen_alpha(
    cagr_p: float | None,
    cagr_b: float | None,
    beta_val: float | None,
    rf: float = 0.065,
) -> float | None:
    """Jensen's Alpha: CAGR_p - [rf + beta * (CAGR_b - rf)]."""
    if cagr_p is None or cagr_b is None or beta_val is None:
        return None
    return float(cagr_p - (rf + beta_val * (cagr_b - rf)))


def r_squared(fund_series: pd.Series, benchmark_series: pd.Series) -> float | None:
    """R-squared (coefficient of determination): corr(R_p, R_b)^2."""
    f_ret = _as_periodic_returns(fund_series)
    b_ret = _as_periodic_returns(benchmark_series)
    common_idx = f_ret.index.intersection(b_ret.index)
    if len(common_idx) < 12:
        return None
    f = f_ret.loc[common_idx]
    b = b_ret.loc[common_idx]
    std_f = float(f.std())
    std_b = float(b.std())
    if math.isnan(std_f) or math.isnan(std_b) or std_f < 1e-6 or std_b < 1e-6:
        return None
    corr = float(f.corr(b))
    if math.isnan(corr):
        return None
    return float(corr ** 2)


def tracking_error(
    fund_series: pd.Series,
    benchmark_series: pd.Series,
    periods_per_year: int = 12,
) -> float | None:
    """Annualized tracking error: std(R_p - R_b) * sqrt(periods_per_year)."""
    f_ret = _as_periodic_returns(fund_series)
    b_ret = _as_periodic_returns(benchmark_series)
    common_idx = f_ret.index.intersection(b_ret.index)
    if len(common_idx) < 12:
        return None
    diff = f_ret.loc[common_idx] - b_ret.loc[common_idx]
    std_diff = float(diff.std())
    if math.isnan(std_diff):
        return None
    return float(std_diff * math.sqrt(periods_per_year))


def information_ratio(
    cagr_p: float | None,
    cagr_b: float | None,
    te: float | None,
) -> float | None:
    """Information ratio: (CAGR_p - CAGR_b) / tracking_error."""
    if cagr_p is None or cagr_b is None or te is None or te < 1e-4:
        return None
    return float((cagr_p - cagr_b) / te)


def treynor_ratio(
    cagr_val: float | None,
    beta_val: float | None,
    rf: float = 0.065,
) -> float | None:
    """Treynor ratio: (CAGR_p - rf) / beta."""
    if cagr_val is None or beta_val is None or abs(beta_val) < 1e-6:
        return None
    return float((cagr_val - rf) / beta_val)


treynor = treynor_ratio


def tenure_ratio(
    manager_start: str | date | None,
    as_of: str | date,
    window_years: float = 3.0,
    fund_first_date: str | date | None = None,
) -> float | None:
    """Ratio of manager tenure over measurement window (default 3Y or fund age if younger)."""
    if manager_start is None:
        return None
    try:
        d_start = pd.Timestamp(manager_start).date()
        d_asof = pd.Timestamp(as_of).date()
    except Exception:
        return None
    if d_start > d_asof:
        return 0.0
    manager_days = (d_asof - d_start).days
    window_days = window_years * 365.25
    if fund_first_date is not None:
        try:
            d_fund = pd.Timestamp(fund_first_date).date()
            fund_days = (d_asof - d_fund).days
            if fund_days < window_days:
                window_days = max(1.0, float(fund_days))
        except Exception:
            pass
    if window_days <= 0:
        return None
    return float(manager_days / window_days)
