"""Add a fund's month-end NAV history to data/fundhorizon_mf_rag_dataset/nav_monthly/<amfi_code>.csv.

For funds the shipped dataset does not carry (a renamed or taken-over scheme, e.g. HSBC Small Cap Fund after the
L&T acquisition). Without the file every "value as on 31 March" for that holding is blank, and one such holding
blanks the whole portfolio row of a client report.

Sources, in order: mfapi.in (the project's own NAV source, see app/config/disclosures.py), then the local
historical-mf-data archive of AMFI's own exports if mfapi has nothing or will not answer. Each month keeps that
month's last published NAV, labelled with the calendar month end - the same convention as the shipped files.

A scheme that was taken over keeps its units but gets a NEW code, so its history starts at the handover
(151133 HSBC Small Cap begins Nov 2022). `--chain` prepends the predecessor's history so the holding can be valued
before that date; only chain codes whose NAVs you have checked against the client's own transaction NAVs, because
the file then holds two scheme codes' NAVs as one continuous series.

Usage:
    python backend/scripts/add_nav_history.py --all                       # missing/stale for every known scheme
    python backend/scripts/add_nav_history.py 151133 [more codes...]
    python backend/scripts/add_nav_history.py --check 151133              # report, write nothing
    python backend/scripts/add_nav_history.py 151133 --chain 129223       # HSBC Small Cap <- L&T Emerging Businesses
    python backend/scripts/add_nav_history.py --fill-gaps                 # every scheme with no NAV file (daily refresh)
    python backend/scripts/add_nav_history.py --hmf                       # install the fallback archive (~380 MB), then exit
    python backend/scripts/add_nav_history.py --daily 120503              # daily NAVs for the XIRR 31 March valuation (nav_daily/<code>.csv)
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.data.loader import HMF_PATH, HMF_URL, data_dir, fetch_nav_monthly, hmf_db, load_nav, load_nav_daily  # noqa: E402


def _unzstd(src: Path, dst: Path) -> None:
    """compression.zstd is stdlib from 3.14 only, and the refresh workflow runs 3.12: fall back to the zstd command,
    which the GitHub runner image ships. No new dependency either way."""
    try:
        from compression.zstd import ZstdFile
    except ImportError:
        if not (exe := shutil.which("unzstd") or shutil.which("zstd")):
            raise SystemExit("unpacking needs Python 3.14+ (compression.zstd) or the zstd command; install zstd") from None
        subprocess.run([exe, "-dqf", str(src), "-o", str(dst)], check=True)  # noqa: S603 - fixed args, resolved path
        return
    with ZstdFile(src, "rb") as f, dst.open("wb") as o:
        shutil.copyfileobj(f, o, length=8 << 20)


def install_hmf() -> None:
    """Download and unpack the historical-mf-data archive next to the dataset. One file, read-only from then on."""
    import urllib.request
    dst = Path(data_dir()) / HMF_PATH
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(".db.zst.part")
    print(f"downloading {HMF_URL}")
    req = urllib.request.Request(HMF_URL, headers={"User-Agent": "fund-horizon-data-build/1.0"})
    with urllib.request.urlopen(req, timeout=1800) as r, tmp.open("wb") as o:  # noqa: S310 - fixed https host
        shutil.copyfileobj(r, o, length=8 << 20)
    print(f"  {tmp.stat().st_size / 1e6:.0f} MB, unpacking")
    _unzstd(tmp, dst)
    tmp.unlink()
    print(f"  wrote {dst} ({dst.stat().st_size / 1e6:.0f} MB)")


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


def fill_gaps() -> None:
    """Every scheme the metrics file lists but nav_monthly has no file for, fetched (mfapi, then the archive).

    Installs the archive only when gaps remain after mfapi, so the usual daily run downloads nothing."""
    d = Path(data_dir())
    codes = sorted(set(pd.read_csv(d / "all_schemes_metrics.csv", dtype={"scheme_code": str})["scheme_code"])
                   - {f.stem for f in (d / "nav_monthly").glob("*.csv")})
    print(f"{len(codes)} scheme(s) with no NAV history file")
    if not codes:
        return
    left = []
    for c in codes:
        try:
            load_nav.__wrapped__(c)
        except FileNotFoundError:
            left.append(c)
    print(f"  {len(codes) - len(left)} filled from mfapi, {len(left)} left")
    if left and hmf_db() is None:
        install_hmf()
    for c in left:
        try:
            meta, nav = fetch_nav_monthly(c)
        except Exception as e:  # noqa: BLE001 - report the ones no source has, never fail the refresh
            print(f"  {c}: no source has it ({e})")
            continue
        nav.rename("nav").rename_axis("date").to_csv(d / "nav_monthly" / f"{c}.csv", float_format="%.4f")
        print(f"  {c}: {meta.get('scheme_name')} from {meta.get('source', 'mfapi')}, {len(nav)} month-ends")


def daily(codes: list[str]) -> None:
    """Fetch and store daily NAVs for the given codes (XIRR step 7: the 31 March valuation needs true
    NAV dates, which the month-end files cannot give). load_nav_daily writes nav_daily/<code>.csv."""
    d = Path(data_dir()) / "nav_daily"
    for code in codes:
        try:
            nav = load_nav_daily(code)
        except Exception as e:  # noqa: BLE001 - report the ones no source has, never fail the batch
            print(f"  {code}: no daily NAV history ({e})")
            continue
        print(f"{code}: {len(nav)} daily NAVs {nav.index[0]:%Y-%m-%d}..{nav.index[-1]:%Y-%m-%d}, last {nav.iloc[-1]} "
              f"(wrote {d / f'{code}.csv'})")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("codes", nargs="*")
    ap.add_argument("--all", action="store_true", help="backfill every known scheme (missing or stale files)")
    ap.add_argument("--check", action="store_true", help="print what would be written and exit")
    ap.add_argument("--chain", action="append", default=[], metavar="OLD_CODE",
                    help="predecessor scheme whose earlier history belongs to the same units (repeatable)")
    ap.add_argument("--hmf", action="store_true", help="install the historical-mf-data fallback archive and exit")
    ap.add_argument("--fill-gaps", action="store_true", help="fetch every scheme in the metrics file that has no NAV history file")
    ap.add_argument("--daily", action="store_true", help="fetch daily NAVs for the given codes (XIRR 31 March valuation) and exit")
    a = ap.parse_args()
    if a.hmf:
        return install_hmf()
    if a.fill_gaps:
        return fill_gaps()
    if a.daily:
        if not a.codes:
            ap.error("--daily needs scheme codes")
        return daily(a.codes)
    print("fallback archive:", hmf_db() or "not installed (mfapi only; run --hmf to add it)")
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
        print(f"{code}: {meta.get('scheme_name')} ({meta.get('isin_growth') or meta.get('source') or ''}) - {len(nav)} month-ends "
              f"{nav.index[0]:%Y-%m-%d}..{nav.index[-1]:%Y-%m-%d}, last {nav.iloc[-1]}"
              f"{' [exists, would overwrite]' if path.exists() else ''}")
        if a.check:
            continue
        nav.rename("nav").rename_axis("date").to_csv(path, float_format="%.4f")
        print(f"  wrote {path}")


if __name__ == "__main__":
    main()
