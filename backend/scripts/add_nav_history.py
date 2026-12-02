"""Add a fund's month-end NAV history to data/fundhorizon_mf_rag_dataset/nav_monthly/<amfi_code>.csv.

For funds the shipped dataset does not carry (a renamed or taken-over scheme, e.g. HSBC Small Cap Fund after the
L&T acquisition). Without the file every "value as on 31 March" for that holding is blank, and one such holding
blanks the whole portfolio row of a client report.

Source: mfapi.in, the project's own NAV source (see app/config/disclosures.py). Each month keeps that month's last
published NAV, labelled with the calendar month end - the same convention as the shipped files.

A scheme that was taken over keeps its units but gets a NEW code, so its history starts at the handover
(151133 HSBC Small Cap begins Nov 2022). `--chain` prepends the predecessor's history so the holding can be valued
before that date; only chain codes whose NAVs you have checked against the client's own transaction NAVs, because
the file then holds two scheme codes' NAVs as one continuous series.

Usage:
    python backend/scripts/add_nav_history.py --all                       # missing/stale for every known scheme
    python backend/scripts/add_nav_history.py 151133 [more codes...]
    python backend/scripts/add_nav_history.py --check 151133              # report, write nothing
    python backend/scripts/add_nav_history.py 151133 --chain 129223       # HSBC Small Cap <- L&T Emerging Businesses
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.data.loader import data_dir, fetch_nav_monthly, load_nav  # noqa: E402


def fetch(code: str):
    try:
        return fetch_nav_monthly(code)
    except ValueError as e:
        raise SystemExit(str(e))


def backfill_all(workers: int = 4) -> None:
    """Fetch/refresh every scheme in the metrics file and the earlier fetch failures; load_nav writes each file."""
    from concurrent.futures import ThreadPoolExecutor
    d = Path(data_dir())
    codes = set(pd.read_csv(d / "all_schemes_metrics.csv", dtype={"scheme_code": str})["scheme_code"])
    codes |= set(pd.read_csv(d / "fetch_failures.csv", dtype={"scheme_code": str})["scheme_code"])
    codes |= {f.stem for f in (d / "nav_monthly").glob("*.csv")}

    def one(c):
        try:
            load_nav.__wrapped__(c)
            return None
        except FileNotFoundError as e:
            return str(e)
    with ThreadPoolExecutor(workers) as ex:
        bad = [m for m in ex.map(one, sorted(codes)) if m]
    print(f"{len(codes)} schemes, {len(bad)} still without NAV history")
    for m in bad:
        print("  ", m)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("codes", nargs="*")
    ap.add_argument("--all", action="store_true", help="backfill every known scheme (missing or stale files)")
    ap.add_argument("--check", action="store_true", help="print what would be written and exit")
    ap.add_argument("--chain", action="append", default=[], metavar="OLD_CODE",
                    help="predecessor scheme whose earlier history belongs to the same units (repeatable)")
    a = ap.parse_args()
    if a.all:
        return backfill_all()
    if not a.codes:
        ap.error("give scheme codes or --all")
    out_dir = Path(data_dir()) / "nav_monthly"
    older = pd.Series(dtype=float)
    for old in a.chain:
        o_meta, o_nav = fetch(old)
        print(f"  chain {old}: {o_meta.get('scheme_name')} - {o_nav.index[0]:%Y-%m-%d}..{o_nav.index[-1]:%Y-%m-%d}")
        older = pd.concat([older, o_nav])
    for code in a.codes:
        meta, nav = fetch(code)
        if len(older):  # the fund's own history wins wherever both have a month
            nav = pd.concat([older[~older.index.isin(nav.index)], nav]).sort_index()
        path = out_dir / f"{code}.csv"
        print(f"{code}: {meta.get('scheme_name')} ({meta.get('isin_growth')}) - {len(nav)} month-ends "
              f"{nav.index[0]:%Y-%m-%d}..{nav.index[-1]:%Y-%m-%d}, last {nav.iloc[-1]}"
              f"{' [exists, would overwrite]' if path.exists() else ''}")
        if a.check:
            continue
        nav.rename("nav").rename_axis("date").to_csv(path, float_format="%.4f")
        print(f"  wrote {path}")


if __name__ == "__main__":
    main()
