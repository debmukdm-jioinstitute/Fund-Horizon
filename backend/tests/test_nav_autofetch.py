import pandas as pd
import pytest

from app.data import loader


def _series(*pairs):
    return pd.Series(dict((pd.Timestamp(d), v) for d, v in pairs))


def test_missing_file_is_fetched_and_written(tmp_path, monkeypatch):
    monkeypatch.setenv("FH_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(loader, "fetch_nav_monthly", lambda c: ({}, _series(("2024-01-31", 10.0), ("2024-02-29", 11.0))))
    loader.load_nav.cache_clear()
    s = loader.load_nav("999")
    assert list(s) == [10.0, 11.0] and (tmp_path / "nav_monthly" / "999.csv").exists()


def test_stale_file_keeps_chained_history(tmp_path, monkeypatch):
    monkeypatch.setenv("FH_DATA_DIR", str(tmp_path))
    (tmp_path / "nav_monthly").mkdir()
    (tmp_path / "nav_monthly" / "1.csv").write_text("date,nav\n2020-01-31,5.0\n2024-01-31,9.0\n")
    old = 1.0
    import os
    os.utime(tmp_path / "nav_monthly" / "1.csv", (old, old))
    monkeypatch.setattr(loader, "fetch_nav_monthly", lambda c: ({}, _series(("2024-01-31", 10.0), ("2024-02-29", 11.0))))
    loader.load_nav.cache_clear()
    s = loader.load_nav("1")
    assert s.iloc[0] == 5.0 and s.loc["2024-01-31"] == 10.0 and len(s) == 3


def test_no_file_and_source_down_raises(tmp_path, monkeypatch):
    monkeypatch.setenv("FH_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(loader, "fetch_nav_monthly", lambda c: (_ for _ in ()).throw(OSError("down")))
    loader.load_nav.cache_clear()
    with pytest.raises(FileNotFoundError):
        loader.load_nav("2")
