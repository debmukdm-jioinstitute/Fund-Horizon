"""Point-in-time backtest: FH Next Wave vs a replica of the traditional FH score vs plain return chasing.

At each past date T only data known at T is used. Forward results are 12 and 36 months after T, measured against the
median fund in the same category. Writes docs/FH_BACKTEST.md.   Usage: .venv/bin/python scripts/fh_backtest.py

Limits (also written into the report): monthly NAV only; benchmark = category median (no index series); cost is dropped
(no point-in-time expense ratio); the traditional score is an approximate replica built from NAV alone (manager tenure
assumed met, capture ratios recomputed from monthly returns); funds that left the dataset before T+h are dropped.
"""
import sys, warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.backoffice import fh_next_wave  # noqa: E402
from app.data.loader import load_metrics, load_nav  # noqa: E402

CATS = ["large_cap", "mid_cap", "small_cap", "multi_cap", "flexi_cap", "value", "large_mid_cap"]
m = load_metrics()
m = m[(m["plan"] == "Regular") & (m["option"] == "Growth") & m["data_quality"].isin(["ok", "split_adjusted"]) & m["cat"].isin(CATS)]
cat = dict(zip(m["scheme_code"], m["cat"]))
cols = {}
for c in cat:
    try:
        s = load_nav(c)
    except (OSError, ValueError, KeyError):
        continue
    s.index = pd.to_datetime(s.index).to_period("M").to_timestamp("M")
    cols[c] = s[~s.index.duplicated(keep="last")]
NAV = pd.DataFrame(cols).sort_index()
NAV = NAV.reindex(pd.date_range(NAV.index.min(), NAV.index.max(), freq="ME"))
R = NAV.pct_change(fill_method=None)
R12 = NAV / NAV.shift(12) - 1
codes = list(NAV.columns)
catser = pd.Series({c: cat[c] for c in codes})
first = NAV.notna().values.argmax(axis=0)  # first valid row per fund


def cat_median(frame: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({k: frame[catser.index[catser == k]].median(axis=1) for k in CATS})


CM12 = cat_median(R12)
CMR = cat_median(R)
Dec = NAV[NAV.index.month == 12]
AR = Dec / Dec.shift(1) - 1
CMA = cat_median(AR)


def pct(s: pd.Series, k: pd.Series) -> pd.Series:
    return s.groupby(k).rank(pct=True)


def feats(i: int) -> pd.DataFrame:
    """Everything known at row i (month end T)."""
    f = pd.DataFrame(index=codes)
    f["cat"] = catser
    f["age"] = (i - pd.Series(first, index=codes)) / 12
    f["ok"] = NAV.iloc[i].notna() & (f["age"] >= 3)
    for y in (1, 3, 5):
        if i - 12 * y >= 0:
            r = NAV.iloc[i] / NAV.iloc[i - 12 * y] - 1
            f[f"r{y}"] = r if y == 1 else (1 + r) ** (1 / y) - 1
        else:
            f[f"r{y}"] = np.nan
    w = (R12.iloc[max(i - 23, 0): i + 1]).copy()
    win = w.gt(CM12.reindex(w.index).T.reindex(catser.values).T.set_axis(codes, axis=1)).where(w.notna())
    f["roll_win"] = win.mean().where(w.notna().sum() >= 12) * 100
    ad = AR[AR.index <= NAV.index[i]].tail(5)
    awin = ad.gt(CMA.reindex(ad.index).T.reindex(catser.values).T.set_axis(codes, axis=1)).where(ad.notna())
    f["cal_win"] = awin.mean().where(ad.notna().sum() >= 3) * 100
    for y in (1, 3, 5):
        n = 12 * y
        if i - n < 0:
            for k in ("sharpe", "sortino", "cap"):
                f[f"{k}{y}"] = np.nan
            continue
        rm = R.iloc[i - n + 1: i + 1]
        ix = CMR.reindex(rm.index)
        idx = ix.T.reindex(catser.values).T.set_axis(codes, axis=1)
        mu, sd = rm.mean() * 12, rm.std() * np.sqrt(12)
        dd = np.sqrt((rm.clip(upper=0) ** 2).mean()) * np.sqrt(12)
        full = rm.notna().sum() >= n - 2
        f[f"sharpe{y}"] = (mu / sd).where(full)
        f[f"sortino{y}"] = (mu / dd).where(full)
        up, dn = idx > 0, idx < 0
        upc = rm.where(up).mean() / idx.where(up).mean()
        dnc = rm.where(dn).mean() / idx.where(dn).mean()
        f[f"cap{y}"] = (upc / dnc).where(full & (dnc > 0))
        if y == 3:
            f["alpha_3y"] = ((rm - idx).mean() * 12 * 100).where(full)
            win_nav = NAV.iloc[i - n: i + 1]
            f["max_dd_3y"] = ((win_nav / win_nav.cummax() - 1).min() * 100).where(full)
            f["sortino_3y"] = f["sortino3"]
    # calendar quartiles (year to date, last year, year before) for the traditional replica
    yr = NAV.index[i].year
    decs = {y: NAV.index.get_indexer([pd.Timestamp(f"{y}-12-31")])[0] for y in (yr - 3, yr - 2, yr - 1)}
    if NAV.index[i].month == 12:
        decs = {y: NAV.index.get_indexer([pd.Timestamp(f"{y}-12-31")])[0] for y in (yr - 2, yr - 1, yr)}
    ds = sorted(decs.values())
    if all(d >= 0 for d in ds):
        d0, d1, d2 = ds
        per = {"ytd": NAV.iloc[i] / NAV.iloc[d2] - 1, "py1": NAV.iloc[d2] / NAV.iloc[d1] - 1, "py2": NAV.iloc[d1] / NAV.iloc[d0] - 1}
        for k, v in per.items():
            rk = v.where(f["ok"]).groupby(catser).rank(pct=True, ascending=False)
            n = v.where(f["ok"]).groupby(catser).transform("count")
            f[f"q_{k}"] = np.select([rk <= .25, rk <= .5, rk <= .75], [1, 2, 3], 4).astype(float)
            f.loc[n < 8, f"q_{k}"] = np.nan
    return f


def traditional(f: pd.DataFrame) -> pd.Series:
    """Approximate replica of the five FH filters (no drawdown), missing windows count as zero as on the live site."""
    k = f["cat"]
    pw = {1: .2, 3: .4, 5: .4}
    hist = .5 * (f["age"] / 5).clip(upper=1) + .5
    pts = pd.DataFrame({p: f[f"q_{p}"].map({1: .6, 2: 1, 3: 1, 4: 0}) for p in ("ytd", "py1", "py2")})
    qual = f[["q_ytd", "q_py1", "q_py2"]].isin([2, 3]).sum(axis=1)
    quart = (pts.mul([.25, .375, .375]).sum(axis=1, skipna=False)).where(qual < 2, 1.0)
    ratios = out = exc = pd.Series(0.0, index=f.index)
    ratios = sum(pw[y] * (.5 * pct(f[f"cap{y}"], k) + .3 * pct(f[f"sortino{y}"], k) + .2 * pct(f[f"sharpe{y}"], k)).fillna(0) for y in pw)
    med = {y: f[f"r{y}"].groupby(k).transform("median") for y in pw}
    out = sum(pw[y] * (f[f"r{y}"] > med[y]).where(f[f"r{y}"].notna()).fillna(0) for y in pw)
    exc = sum(pw[y] * pct(f[f"r{y}"] - med[y], k).fillna(0) for y in pw)
    return {"hist": hist, "quart": quart.fillna(0), "ratios": ratios, "out": out, "exc": exc}


def parts(f: pd.DataFrame, T_: dict) -> dict:
    """Each Next Wave part and input on its own, plus each traditional pillar on its own (higher is better)."""
    k = f["cat"]
    mean = lambda *a: pd.concat(a, axis=1).mean(axis=1)  # noqa: E731
    pc = lambda c: pct(f[c], k)  # noqa: E731
    return {
        "Next Wave part: momentum": mean(pc("r1"), pc("r3")), "Next Wave part: acceleration": pct(f["r3"] - f["r5"], k),
        "Next Wave part: consistency": mean(pc("roll_win"), pc("cal_win")), "Next Wave part: risk skill": mean(pc("alpha_3y"), pc("sortino_3y"), pc("max_dd_3y")),
        "Input: 1 year return": pc("r1"), "Input: 3 year return": pc("r3"), "Input: rolling wins": pc("roll_win"), "Input: calendar year wins": pc("cal_win"),
        "Input: 3 year alpha": pc("alpha_3y"), "Input: 3 year Sortino": pc("sortino_3y"), "Input: 3 year drawdown": pc("max_dd_3y"),
        "Traditional pillar: history": T_["hist"], "Traditional pillar: quartile": T_["quart"], "Traditional pillar: risk ratios": T_["ratios"],
        "Traditional pillar: outperformance": T_["out"], "Traditional pillar: excess return": T_["exc"],
    }


def nextwave(f: pd.DataFrame) -> pd.Series:
    d = pd.DataFrame({"cat": f["cat"], "plan": "Regular", "history_years": f["age"], "ret_1y": f["r1"] * 100, "cagr_3y": f["r3"] * 100,
                      "cagr_5y": f["r5"] * 100, "roll_win_pct": f["roll_win"], "cal_win_pct": f["cal_win"], "alpha_3y": f["alpha_3y"],
                      "sortino_3y": f["sortino_3y"], "max_dd_3y": f["max_dd_3y"], "ter": np.nan})
    return fh_next_wave.add(d[f["ok"]])["nw_score"].reindex(f.index)


rows, ics = [], []
dates = [d for d in NAV.index if d.month in (5, 11) and pd.Timestamp("2018-11-30") <= d <= NAV.index[-13]]
for T in dates:
    i = NAV.index.get_loc(T)
    f = feats(i)
    T_ = traditional(f)
    f["trad"] = (20 * T_["hist"] + 20 * T_["quart"] + 25 * T_["ratios"] + 20 * T_["out"] + 15 * T_["exc"]).where(f["ok"])
    f["nw"] = nextwave(f)
    f["mom"] = pct(f["r1"].where(f["ok"]), f["cat"])
    SIG = {"Next Wave": "nw", "Traditional replica": "trad", "Last year return": "mom"}
    for name, v in parts(f, T_).items():
        f["x_" + name] = v.where(f["ok"])
        SIG[name] = "x_" + name
    for h in (12, 36):
        if i + h >= len(NAV):
            continue
        fw = NAV.iloc[i + h] / NAV.iloc[i] - 1
        fw = fw if h == 12 else (1 + fw) ** (1 / 3) - 1
        f["fwd"] = fw
        base = f[f["ok"]]
        for c in CATS:
            g = base[base["cat"] == c]
            n_all = len(g)
            g = g[g["fwd"].notna()]
            if len(g) < 8 or n_all == 0:
                continue
            g = g.assign(fwd=pd.to_numeric(g["fwd"], errors="coerce"))
            ex = g["fwd"] - g["fwd"].median()
            for name, col in SIG.items():
                s = pd.to_numeric(g[col], errors="coerce").dropna()
                if len(s) < 8:
                    continue
                k = max(3, int(round(.2 * len(s))))
                top = s.nlargest(k).index
                rows.append(dict(T=T, h=h, cat=c, method=name, n=k, excess=ex[top].mean() * 100, beat=(ex[top] > 0).mean(), dropped=1 - len(g) / n_all))
                ics.append(dict(h=h, method=name, ic=s.rank().corr(ex[s.index].rank())))
res = pd.DataFrame(rows)
ic = pd.DataFrame(ics).groupby(["h", "method"])["ic"].mean()
L = ["# FH Next Wave backtest", "", "Point in time: each row uses only data known at the test date. Top 20 percent of each category by each score,",
     "forward return measured against the median fund of the same category. Regular plan Growth, equity categories.", "",
     "| Horizon | Method | Tests | Avg excess return (points per year) | Share beating median | Rank correlation |", "|---|---|---|---|---|---|"]
for h in (12, 36):
    for name in ("Next Wave", "Traditional replica", "Last year return"):
        r = res[(res.h == h) & (res.method == name)]
        if len(r):
            L.append(f"| {h} months | {name} | {len(r)} | {r.excess.mean():+.2f} | {r.beat.mean():.0%} | {ic[(h, name)]:+.3f} |")
L += ["", "## Every part and input on its own (top 20 percent by that signal only)", "| Signal | Horizon | Tests | Avg excess | Standard error | Share beating median | Rank correlation |", "|---|---|---|---|---|---|---|"]
for name in res["method"].unique():
    for h in (12, 36):
        r = res[(res.h == h) & (res.method == name)]
        if len(r) and (h, name) in ic.index:
            L.append(f"| {name} | {h} months | {len(r)} | {r.excess.mean():+.2f} | {r.excess.std() / np.sqrt(len(r)):.2f} | {r.beat.mean():.0%} | {ic[(h, name)]:+.3f} |")

SPLIT = pd.Timestamp("2022-01-01")  # train: tests before this date, test: on or after
tr, te = res[res["T"] < SPLIT], res[res["T"] >= SPLIT]
L += ["", f"## Train and test split (train: before {SPLIT:%d-%m-%Y}, test: after)", "| Signal | Horizon | Train tests | Train excess | Test tests | Test excess | Test share beating median |", "|---|---|---|---|---|---|---|"]
for name in res["method"].unique():
    for h in (12, 36):
        a, b = tr[(tr.h == h) & (tr.method == name)], te[(te.h == h) & (te.method == name)]
        if len(a) and len(b):
            L.append(f"| {name} | {h} months | {len(a)} | {a.excess.mean():+.2f} | {len(b)} | {b.excess.mean():+.2f} | {b.beat.mean():.0%} |")
L += ["", "## Pick on train, judge on test (best 3 signals on train, excluding the combined scores)"]
for h in (12, 36):
    a = tr[(tr.h == h) & ~tr.method.isin(["Next Wave", "Traditional replica"])].groupby("method").excess.mean().nlargest(3)
    for name, v in a.items():
        b = te[(te.h == h) & (te.method == name)]
        L.append(f"- {h} months: {name}: train {v:+.2f}, test {b.excess.mean():+.2f} ({len(b)} tests)")
dates_used = f"{dates[0]:%d-%m-%Y} to {dates[-1]:%d-%m-%Y}"
L += ["", f"Test dates: every May and November, {dates_used} (overlapping windows, so tests are not independent).",
      f"Funds dropped because they had no forward NAV: {res.dropped.mean():.1%} on average (survivor bias is likely understated).", "",
      "## By category (36 months where available, otherwise 12)", "| Category | Method | Avg excess | Share beating median |", "|---|---|---|---|"]
hh = res[res.h == 36] if len(res[res.h == 36]) else res[res.h == 12]
for c in CATS:
    for name in ("Next Wave", "Traditional replica"):
        r = hh[(hh.cat == c) & (hh.method == name)]
        if len(r):
            L.append(f"| {c} | {name} | {r.excess.mean():+.2f} | {r.beat.mean():.0%} |")
(ROOT / "docs" / "FH_BACKTEST.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
print("NAV shape", NAV.shape, "dates", len(dates))
