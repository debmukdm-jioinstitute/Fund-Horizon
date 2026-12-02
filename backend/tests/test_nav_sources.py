"""NAV history sources: mfapi first, then the local historical-mf-data archive of AMFI's own exports.

The archive is a ~380 MB download, so these tests build a three-row SQLite with the same schema instead.
"""
import sqlite3

import pandas as pd
import pytest

from app.data import loader


def _db(path, rows, *, view=True, table="nav"):
    c = sqlite3.connect(path)
    c.executescript(f"""
        CREATE TABLE schemes (scheme_code INTEGER PRIMARY KEY, scheme_name TEXT);
        CREATE TABLE {table} (date TEXT, scheme_code INTEGER, nav TEXT);
        CREATE TABLE securities (isin TEXT UNIQUE, type INTEGER, scheme_code INTEGER);
    """)
    c.execute("INSERT INTO schemes VALUES (129223, 'L&T Emerging Businesses Fund - Regular Plan - Growth')")
    c.execute("INSERT INTO securities VALUES ('INF917K01QC7', 0, 129223)")
    c.executemany(f"INSERT INTO {table} VALUES (?, ?, ?)", rows)
    if view:
        c.execute(f"CREATE VIEW nav_by_isin AS SELECT s.isin, n.date, n.nav FROM {table} n JOIN securities s ON s.scheme_code = n.scheme_code")
    c.commit()
    c.close()
    return str(path)


ROWS = [
    ("2018-06-04", 129223, "26.49200"),
    ("2018-06-29", 129223, "27.10000"),   # month end for June
    ("2021-11-08", 129223, "45.56700"),
    ("2021-11-30", 129223, "#N/A"),       # AMFI's own bad cells must be dropped, not trusted
    ("not-a-date", 129223, "30.0"),
    ("2021-12-31", 129223, "0"),          # a zero NAV is not a price
]


def test_archive_gives_month_ends_and_drops_amfis_bad_cells(tmp_path, monkeypatch):
    monkeypatch.setenv("FH_HMF_DB", _db(tmp_path / "funds.db", ROWS))
    meta, nav = loader.fetch_nav_monthly_hmf("129223")
    assert meta["source"] == "historical-mf-data" and "L&T Emerging" in meta["scheme_name"]
    assert [f"{d:%Y-%m-%d}" for d in nav.index] == ["2018-06-30", "2021-11-30"]   # labelled month end, last NAV of the month
    assert nav.iloc[0] == 27.1 and nav.iloc[1] == 45.567                          # the #N/A row is gone, not read as 0


def test_archive_answers_by_isin_when_the_code_is_not_in_it(tmp_path, monkeypatch):
    monkeypatch.setenv("FH_HMF_DB", _db(tmp_path / "funds.db", ROWS))
    _, nav = loader.fetch_nav_monthly_hmf("999999", isin="INF917K01QC7")
    assert len(nav) == 2 and nav.iloc[-1] == 45.567


def test_a_renamed_nav_table_is_looked_up_not_assumed(tmp_path, monkeypatch):
    """The archive states no schema stability, so the NAV table is found rather than hard-coded."""
    monkeypatch.setenv("FH_HMF_DB", _db(tmp_path / "funds.db", ROWS, table="funds"))
    assert len(loader.fetch_nav_monthly_hmf("129223")[1]) == 2


def test_the_archive_takes_over_when_mfapi_has_nothing(tmp_path, monkeypatch):
    monkeypatch.setenv("FH_HMF_DB", _db(tmp_path / "funds.db", ROWS))
    monkeypatch.setattr(loader, "fetch_nav_monthly_mfapi", lambda c: (_ for _ in ()).throw(ValueError("mfapi: no NAV history")))
    meta, nav = loader.fetch_nav_monthly("129223")
    assert meta["source"] == "historical-mf-data" and len(nav) == 2


def test_mfapi_still_wins_when_it_answers(tmp_path, monkeypatch):
    monkeypatch.setenv("FH_HMF_DB", _db(tmp_path / "funds.db", ROWS))
    want = pd.Series([1.0], index=[pd.Timestamp("2026-01-31")])
    monkeypatch.setattr(loader, "fetch_nav_monthly_mfapi", lambda c: ({"scheme_name": "from mfapi"}, want))
    meta, nav = loader.fetch_nav_monthly("129223")
    assert meta["scheme_name"] == "from mfapi" and nav.equals(want)


def test_no_archive_installed_leaves_the_old_behaviour(tmp_path, monkeypatch):
    monkeypatch.setenv("FH_HMF_DB", str(tmp_path / "absent.db"))
    assert loader.hmf_db() is None
    monkeypatch.setattr(loader, "fetch_nav_monthly_mfapi", lambda c: (_ for _ in ()).throw(ValueError("mfapi down")))
    with pytest.raises(ValueError, match="mfapi down"):           # the mfapi error, not a fallback error
        loader.fetch_nav_monthly("129223")


def _script():
    """add_nav_history lives in scripts/, not a package: load it by path."""
    import importlib.util
    from pathlib import Path
    p = Path(__file__).resolve().parents[1] / "scripts" / "add_nav_history.py"
    spec = importlib.util.spec_from_file_location("add_nav_history", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_fill_gaps_writes_every_scheme_with_no_nav_file(tmp_path, monkeypatch):
    """What the daily refresh runs: a scheme in the metrics file with no NAV history file gets one, from the
    archive when mfapi has nothing. The archive is only installed if gaps remain, so a clean run downloads nothing."""
    (tmp_path / "nav_monthly").mkdir()
    (tmp_path / "all_schemes_metrics.csv").write_text("scheme_code,name\n129223,L&T Emerging Businesses\n")
    monkeypatch.setenv("FH_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("FH_HMF_DB", _db(tmp_path / "funds.db", ROWS))
    monkeypatch.setattr(loader, "fetch_nav_monthly_mfapi", lambda c: (_ for _ in ()).throw(ValueError("mfapi: no NAV history")))
    loader.load_nav.cache_clear()

    mod = _script()
    mod.install_hmf = lambda: pytest.fail("the archive is already installed: must not download")
    mod.fill_gaps()

    out = tmp_path / "nav_monthly" / "129223.csv"
    assert out.exists(), "the gap was not filled"
    s = loader._read_nav(out)
    assert [f"{d:%Y-%m-%d}" for d in s.index] == ["2018-06-30", "2021-11-30"] and s.iloc[-1] == 45.567
    mod.fill_gaps()  # second run: no gaps left, nothing to do and still no download
