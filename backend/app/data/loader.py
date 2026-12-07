from __future__ import annotations
"""Dataset loader: loads metrics once, normalises categories, serves NAV series on demand."""

import os
import time
from datetime import date
from functools import lru_cache
from pathlib import Path

try:
    import pandas as pd
except ImportError:
    pd = None

from app.config import load_assumptions
from app.data.categories import needs_demat, normalise_category

DEFAULT_DATA_DIR = Path(__file__).resolve().parents[3] / "data" / "fundhorizon_mf_rag_dataset"


def data_dir() -> Path:
    return Path(os.environ.get("FH_DATA_DIR", DEFAULT_DATA_DIR))


@lru_cache(maxsize=1)
def load_metrics():
    if pd is None:
        from app.db.d1 import on_workers
        if on_workers():
            from fastapi import HTTPException
            raise HTTPException(503, detail={"error": "runs_offline"})
        raise RuntimeError("pandas required")
    """All schemes with canonical `cat` and `needs_demat` columns. Cached for process life."""
    df = pd.read_csv(data_dir() / "all_schemes_metrics.csv", dtype={"scheme_code": str})
    df["cat"] = [normalise_category(c, n) for c, n in zip(df["category"], df["scheme_name"])]
    df["needs_demat"] = [
        needs_demat(c, n) if k == "gold" else False
        for c, n, k in zip(df["category"], df["scheme_name"], df["cat"])
    ]
    return df


def eligible_funds(df: pd.DataFrame | None = None, asof: str | None = None) -> pd.DataFrame:
    """Funds eligible for any shortlist.

    Regular + Growth, clean data, open-ended, not stale (last NAV within stale_days of asof).
    # EXTENSION: add AUM / TER filters here once those columns exist in the dataset.
    """
    a = load_assumptions()
    base = load_metrics() if df is None else df
    asof_d = pd.Timestamp(asof or a["data_asof"])
    last = pd.to_datetime(base["last_nav_date"])
    ok = (
        (base["plan"] == "Regular")
        & (base["option"] == "Growth")
        & base["data_quality"].isin(["ok", "split_adjusted"])
        & (base["structure"] == "Open Ended")
        & (last >= asof_d - pd.Timedelta(days=a["stale_days"]))
    )
    return base[ok].copy()


def asof_date() -> date:
    return date.fromisoformat(load_assumptions()["data_asof"])


MFAPI = "https://api.mfapi.in/mf/{}"
REFRESH_AFTER_S = 86400  # a file touched within a day is current enough; stops a retry on every report
# Fallback source: captn3m0/historical-mf-data, an MIT-licensed archive of AMFI's own daily NAV exports as one SQLite
# file. It covers schemes mfapi has dropped (wound-up, merged) and answers when mfapi is down or rate-limiting. The
# download is ~380 MB, so it is never fetched at report time: the file is optional and no file simply means no fallback
# (`python backend/scripts/add_nav_history.py --hmf` installs it).
HMF_URL = "https://github.com/captn3m0/historical-mf-data/releases/latest/download/funds.db.zst"
HMF_PATH = "historical-mf-data/funds.db"


def hmf_db() -> Path | None:
    p = Path(os.environ["FH_HMF_DB"]) if os.environ.get("FH_HMF_DB") else data_dir() / HMF_PATH
    return p if p.exists() else None


def _hmf_daily_series(code: str, isin: str | None = None):
    """Daily NAVs for one scheme from the local historical-mf-data archive, by scheme code or ISIN.

    The archive states no schema stability, so the NAV table is looked up rather than assumed, and AMFI's own bad
    cells ('#N/A', 'N.A.', invalid dates) are dropped instead of trusted. Returns (scheme_name, daily series)."""
    import sqlite3

    p = hmf_db()
    if p is None:
        raise ValueError(f"{code}: no historical-mf-data archive (set FH_HMF_DB or run add_nav_history.py --hmf)")
    with sqlite3.connect(f"file:{p}?mode=ro&immutable=1", uri=True) as c:
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type IN ('table','view')")}
        tbl = next((t for t in ("nav", "funds") if t in tables), None)
        if tbl is None:
            raise ValueError(f"{code}: historical-mf-data archive at {p} has no nav table (schema changed)")
        rows = c.execute(f"SELECT date, nav FROM {tbl} WHERE scheme_code = ?", (code,)).fetchall() if str(code).isdigit() else []
        if not rows and isin and "nav_by_isin" in tables:
            rows = c.execute("SELECT date, nav FROM nav_by_isin WHERE isin = ?", (isin,)).fetchall()
        name = next((r[0] for r in c.execute("SELECT scheme_name FROM schemes WHERE scheme_code = ?", (code,))), "") if "schemes" in tables else ""
    s = pd.Series({d: n for d, n in rows})
    # the archive stores ISO dates; never parse those day-first, or 2018-06-04 becomes 6 April. AMFI's own exports
    # elsewhere use DD-MMM-YYYY, so fall back to that only when nothing parses as ISO.
    iso = pd.to_datetime(s.index, errors="coerce", format="ISO8601")
    s.index = iso if iso.notna().any() else pd.to_datetime(s.index, errors="coerce", format="mixed", dayfirst=True)
    s = pd.to_numeric(s, errors="coerce")
    s = s[s.index.notna() & s.notna() & (s > 0)]
    if s.empty:
        raise ValueError(f"{code}: historical-mf-data has no usable NAV history")
    return name, s.sort_index()


def fetch_nav_monthly_hmf(code: str, isin: str | None = None):
    """Month-end NAVs for one scheme from the local historical-mf-data archive, by scheme code or ISIN."""
    name, s = _hmf_daily_series(code, isin)
    return {"scheme_name": name, "source": "historical-mf-data"}, s.resample("ME").last().dropna()


def fetch_nav_daily_hmf(code: str, isin: str | None = None):
    """Daily NAVs for one scheme from the local historical-mf-data archive. XIRR step 7: the 31 March
    valuation needs true NAV dates (closest earlier, 7-day staleness), which month-ends cannot give."""
    name, s = _hmf_daily_series(code, isin)
    return {"scheme_name": name, "source": "historical-mf-data"}, s


def fetch_nav_daily(code: str, isin: str | None = None):
    """Daily NAV history since inception. mfapi.in first; if it has nothing for this scheme or will not answer,
    the local historical-mf-data archive. XIRR step 7: daily dates are what the closest-earlier NAV rule
    and the 7-day staleness stop are checked against."""
    try:
        return fetch_nav_daily_mfapi(code)
    except Exception:  # noqa: BLE001 - any mfapi failure is what the fallback exists for
        if hmf_db() is None:
            raise
        return fetch_nav_daily_hmf(code, isin)


def fetch_nav_monthly(code: str, isin: str | None = None):
    """Full history since inception as month-ends (each month's last NAV, labelled with the calendar month end).

    mfapi.in first; if it has nothing for this scheme or will not answer, the local historical-mf-data archive."""
    try:
        return fetch_nav_monthly_mfapi(code)
    except Exception:  # noqa: BLE001 - any mfapi failure is what the fallback exists for
        if hmf_db() is None:
            raise
        return fetch_nav_monthly_hmf(code, isin)


def _mfapi_daily_series(code: str):
    """Daily NAV series from mfapi.in (its payload is daily). Shared by the daily and month-end fetches."""
    import json
    import urllib.error
    import urllib.request
    req = urllib.request.Request(MFAPI.format(code), headers={"User-Agent": "fund-horizon-data-build/1.0"})
    for wait in (2, 5, 15, 40, 0):  # mfapi answers 429 under load: back off, then give up
        try:
            with urllib.request.urlopen(req, timeout=60) as r:  # noqa: S310 - fixed https host
                payload = json.loads(r.read().decode())
            break
        except urllib.error.HTTPError as e:
            if e.code != 429 or not wait:
                raise
            time.sleep(wait)
    rows = payload.get("data") or []
    s = pd.Series({pd.to_datetime(d["date"], format="%d-%m-%Y"): float(d["nav"]) for d in rows if float(d["nav"]) > 0})
    if s.empty:
        raise ValueError(f"{code}: mfapi returned no NAV history")
    return payload.get("meta") or {}, s.sort_index()


def fetch_nav_daily_mfapi(code: str):
    """Full history since inception from mfapi.in as daily NAVs."""
    return _mfapi_daily_series(code)


def fetch_nav_monthly_mfapi(code: str):
    """Full history since inception from mfapi.in as month-ends."""
    meta, s = _mfapi_daily_series(code)
    return meta, s.resample("ME").last().dropna()


def _read_nav(p: Path):
    return pd.read_csv(p, parse_dates=["date"]).set_index("date")["nav"].astype(float).sort_index()


@lru_cache(maxsize=512)
def load_nav(scheme_code: str) -> pd.Series:
    """Month-end NAV series (index = Timestamp) for a scheme.

    A missing or stale file (Direct/IDCW/new/renamed scheme, or a build older than the report) is topped up from mfapi
    with the full history and written back. Fetched months win; months only the file has (a chained predecessor's
    history) are kept. Sources: mfapi.in, then the local historical-mf-data archive of AMFI's own exports when it is
    installed (see fetch_nav_monthly); nothing is downloaded here beyond the one scheme being read."""
    p = data_dir() / "nav_monthly" / f"{scheme_code}.csv"
    have = _read_nav(p) if p.exists() else None
    if have is not None and (time.time() - p.stat().st_mtime < REFRESH_AFTER_S or have.index[-1] >= pd.Timestamp.now().normalize() + pd.offsets.MonthEnd(0)):
        return have
    try:
        _, got = fetch_nav_monthly(scheme_code)
    except Exception as e:  # noqa: BLE001 - network/source failure must not break a report that has a file
        if have is None:
            raise FileNotFoundError(f"No NAV history for {scheme_code}: {e}") from e
        return have
    s = got if have is None else pd.concat([have[~have.index.isin(got.index)], got]).sort_index()
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        s.rename("nav").rename_axis("date").to_csv(p, float_format="%.4f")
    except OSError:
        pass  # read-only deploy: serve from memory
    return s


@lru_cache(maxsize=512)
def load_nav_daily(scheme_code: str, isin: str | None = None) -> pd.Series:
    """Daily NAV series (index = Timestamp) for a scheme. XIRR step 7: the 31 March valuation needs true
    NAV dates, so the month-end series from load_nav cannot serve it (a month-end label hides how old the
    NAV really is). Reads data/nav_daily/<code>.csv when present, else fetches (mfapi, then the local
    historical-mf-data archive) and writes the file back on a best-effort basis."""
    p = data_dir() / "nav_daily" / f"{scheme_code}.csv"
    if p.exists():
        return _read_nav(p)
    _, s = fetch_nav_daily(scheme_code, isin)
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        s.rename("nav").rename_axis("date").to_csv(p, float_format="%.4f")
    except OSError:
        pass  # read-only deploy: serve from memory
    return s


class SchemeMatchError(ValueError):
    """No candidate AMFI code agrees with the scheme's transaction NAVs. Check the scheme mapping."""


def option_of_scheme_name(name: str) -> str | None:
    """'growth' or 'idcw' when the scheme name states its option, else None."""
    low = (name or "").lower()
    if "idcw" in low or "dividend" in low or "(d)" in low or "payout" in low or "reinvest" in low:
        return "idcw"
    if "growth" in low or "(g)" in low:
        return "growth"
    return None


def match_scheme_code(name: str, transactions: list[dict], candidate_codes: list[str],
                      fetch_daily=None, tolerance: float = 0.001) -> str:
    """Match a scheme to its AMFI code by transaction-NAV agreement (methodology step 7).

    ``transactions`` are parsed rows with ``date`` (ISO), ``nav`` (the NAV printed on the statement)
    and ``type`` ("purchase", "redemption", ...). Every purchase NAV must agree with the candidate's
    daily NAV on that date (closest earlier NAV within 7 days when the date itself has none), within
    max(0.01, ``tolerance`` x NAV). Redemption NAVs are not checked: the realised NAV can differ by
    exit load. The candidate must also carry the same growth or IDCW option when both the scheme name
    and the candidate's name state one. Returns the matching code, else raises SchemeMatchError.
    A scheme with no purchase transaction carrying a NAV cannot be matched this way."""
    buys = [t for t in transactions if str(t.get("type") or "").lower() in
            ("purchase", "new investment", "additional investment", "sip", "switch in", "stp in", "new fund")]
    buys = [t for t in buys if t.get("nav") is not None and t.get("date")]
    if not buys:
        raise SchemeMatchError(f"{name}: no purchase transaction with a NAV to match a scheme code against")
    want_option = option_of_scheme_name(name)
    tried: list[str] = []
    for code in candidate_codes:
        try:
            meta, nav = (fetch_daily or fetch_nav_daily)(str(code))
        except Exception as e:  # noqa: BLE001 - an unfetchable candidate is simply not the match
            tried.append(f"{code} (no NAV history: {e})")
            continue
        got_option = option_of_scheme_name(str((meta or {}).get("scheme_name") or ""))
        if want_option and got_option and want_option != got_option:
            tried.append(f"{code} (option {got_option}, scheme is {want_option})")
            continue
        ok = True
        for t in buys:
            d = pd.Timestamp(str(t["date"])[:10])
            earlier = nav[nav.index <= d]
            if not len(earlier):
                ok = False
                break
            nav_date = earlier.index[-1]
            if (d - nav_date).days > 7:
                ok = False
                break
            fund_nav = float(earlier.iloc[-1])
            if abs(fund_nav - float(t["nav"])) > max(0.01, tolerance * float(t["nav"])):
                ok = False
                break
        if ok:
            return str(code)
        tried.append(f"{code} (transaction NAVs do not agree)")
    raise SchemeMatchError(
        f"{name}: no candidate AMFI code agrees with the transaction NAVs: " + "; ".join(tried) +
        ". Check the scheme mapping before reporting.")
