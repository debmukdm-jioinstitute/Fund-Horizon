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


def fetch_nav_monthly(code: str):
    """Full history since inception from mfapi.in as month-ends (each month's last NAV, labelled with the calendar month end)."""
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
    return payload.get("meta") or {}, s.sort_index().resample("ME").last().dropna()


def _read_nav(p: Path):
    return pd.read_csv(p, parse_dates=["date"]).set_index("date")["nav"].astype(float).sort_index()


@lru_cache(maxsize=512)
def load_nav(scheme_code: str) -> pd.Series:
    """Month-end NAV series (index = Timestamp) for a scheme.

    A missing or stale file (Direct/IDCW/new/renamed scheme, or a build older than the report) is topped up from mfapi
    with the full history and written back. Fetched months win; months only the file has (a chained predecessor's
    history) are kept. shortcut: mfapi is the only live source, add AMFI if it ever has gaps."""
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
