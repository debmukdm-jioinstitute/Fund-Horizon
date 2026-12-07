"""XIRR items 2, 9 and 10e (branch xirr-09-dedup).

Item 2: parse_files must not silently merge the same folio+scheme across two
files. Two statements of different investors sharing a folio+scheme keep both
rows so the API-layer belonging check sees the duplicate; a true re-upload of
the same file still dedups to one row. A valuation/summary cross-check still
merges into the transaction row.

Item 9: enrich_and_compute_matrices takes exactly one argument (the report
dict) on main; every call site uses that signature. Pinned here so a wrong or
assumed signature is caught.

Item 10e: the live ProAffluence path records an independent dated-line count
and reconciles it against parsed rows (methodology step 4 check 1, same
pattern as the FundsIndia ledger check).

Run from backend/ with: python -m pytest tests/test_xirr_dedup.py --noconftest -q
All names, folios and schemes below are synthetic.
"""
from __future__ import annotations

import inspect

import pandas as pd
import pytest
from fastapi import HTTPException

from app.api import portfolio_review as pr_api
from app.api.client_report import check_parse_belonging
from app.report.client_report import enrich_and_compute_matrices, parse_files
from app.report.xirr.belonging import check_belonging, summaries_from_parse_result

FRAME = pd.DataFrame([
    {"code": "122640", "name": "PPFAS Flexi Cap Fund - Regular Plan - Growth", "plan": "Regular", "cat": "flexi_cap", "cat_label": "Flexi Cap",
     "nav_date": "04-Nov-2026", "cagr_3y": 18.2, "cap_up_3y": 105.0, "cap_down_3y": 68.0, "cap_ratio_3y": 1.54,
     "max_dd_3y": -11.2, "max_dd_all": -31.3, "history_years": 13.4, "fh_score": 82.5, "fh_signal": "Buy",
     "fh_signal_reasons": ["Strong risk-adjusted return"], "is_fh_recommended": True, "quality": "ok"},
])


def _mock_fh(monkeypatch):
    idx_dates = pd.to_datetime(["2018-12-31", "2019-01-31", "2020-01-31", "2024-06-30", "2026-10-31", "2026-11-30"])
    idx_nav = pd.Series([100.0, 102.0, 115.0, 180.0, 230.0, 240.0], index=idx_dates)
    pr_api._LOOKUPS_CACHE = None
    monkeypatch.setattr(pr_api, "_frame", lambda: FRAME)
    monkeypatch.setattr(pr_api, "_nav", lambda c: idx_nav)


def _proaffluence_txn(holder: str, folio: str = "70414596465", extra_lines: tuple[str, ...] = (),
                     curt_val: str = "1,85,000.00") -> bytes:
    """One ProAffluence MF Transaction Report: two SIP rows in one scheme."""
    lines = [
        "ProAffluence Associates Private Limited",
        "Report as on: 04-Nov-2026",
        "PPFAS Flexi Cap Fund - Regular Plan - Growth | INF879O01019      Avg NAV: 50.00 | Curt NAV: 80.00 | NAV as on 04-11-2026",
        f"      Amt inv: \u20b91,00,000.00 | Curt val: \u20b9{curt_val}",
        f"   {holder}(PAN:ABCDE1234F)|{folio}",
        "   Opening balance   01-01-2016   \u20b90   0   0",
        " 1   SIP   10-01-2019   \u20b950,000   40.00   1250.000   1250.000   2855",
        " 2   SIP   10-01-2020   \u20b950,000   50.00   1000.000   2250.000   2490",
        *extra_lines,
    ]
    return "\n".join(lines).encode("utf-8")


# ---------- item 2: duplicate masking ----------

def test_two_investors_same_folio_scheme_reach_belonging(monkeypatch):
    _mock_fh(monkeypatch)
    d = parse_files([
        ("investor-one.txt", _proaffluence_txn("TEST INVESTOR ONE")),
        ("investor-two.txt", _proaffluence_txn("TEST INVESTOR TWO")),
    ])
    assert len(d["rows"]) == 2  # not silently merged into one row
    assert {r["source_file"] for r in d["rows"]} == {"investor-one.txt", "investor-two.txt"}
    assert {r["investor"] for r in d["rows"]} == {"Test Investor One", "Test Investor Two"}
    assert d["duplicate_holdings"] == [{
        "folio": "70414596465", "scheme": "PPFAS Flexi Cap Fund - Regular Plan - Growth",
        "files": ["investor-one.txt", "investor-two.txt"]}]
    assert any("investor-two.txt" in w and "70414596465" in w for w in d["warnings"])
    with pytest.raises(HTTPException) as exc:
        check_parse_belonging(d)
    assert exc.value.status_code == 422
    # Multi-investor blocks first; the duplicate is also visible to the check.
    assert "Test Investor One" in exc.value.detail
    assert "Test Investor Two" in exc.value.detail
    result = check_belonging(summaries_from_parse_result(d))
    assert result.multi_investor
    assert len(result.blocking_duplicates) == 1
    assert result.blocking_duplicates[0].folio == "70414596465"
    assert result.blocking_duplicates[0].scheme == "PPFAS Flexi Cap Fund - Regular Plan - Growth"
    assert result.blocking_duplicates[0].files == ["investor-one.txt", "investor-two.txt"]


def test_same_file_reupload_still_dedups(monkeypatch):
    _mock_fh(monkeypatch)
    blob = _proaffluence_txn("TEST INVESTOR ONE")
    d = parse_files([("txn.txt", blob), ("txn.txt", blob)])
    assert len(d["rows"]) == 1
    assert d["duplicate_holdings"] == []
    assert len(d["rows"][0]["flows"]) == 2


def test_same_bytes_under_another_name_still_dedups(monkeypatch):
    _mock_fh(monkeypatch)
    blob = _proaffluence_txn("TEST INVESTOR ONE")
    d = parse_files([("txn.txt", blob), ("txn-copy.txt", blob)])
    assert len(d["rows"]) == 1
    assert d["duplicate_holdings"] == []


def test_same_date_value_clash_still_merges_with_g17(monkeypatch):
    # G17, unchanged: the same scheme, folio and NAV date with different
    # values is a data conflict reported as a G17 warning that blocks the PDF.
    from app.report.gates import check_gates

    _mock_fh(monkeypatch)
    d = parse_files([
        ("a.txt", _proaffluence_txn("TEST INVESTOR ONE")),
        ("b.txt", _proaffluence_txn("TEST INVESTOR ONE", curt_val="1,86,000.00")),
    ])
    assert len(d["rows"]) == 1
    assert d["duplicate_holdings"] == []
    assert any(w.startswith("G17:") for w in d["warnings"])
    assert [f["gate"] for f in check_gates(d)] == ["G17"]


def _folio_wise_valuation() -> bytes:
    rows = ("PPFAS Flexi Cap Fund-  70414596465   3,52,103.35   3,52,103.35   0.00   0.00   16,250.46   49.07   7,97,440.90   1.94%   126.48%   14.31%\n"
            "  Reg(G)\n")
    return ("Portfolio Valuation Report - Folio Wise   Fund Horizon\nA B Test   ARN: 345439  |  Phone: 9920406408\n23 Oct 2026\n1   " + rows +
            "Grand Total   3,52,103.35   3,52,103.35   0.00   0.00   7,97,440.90   100.00%   126.48%   14.31%\n").encode("utf-8")


def test_valuation_plus_transaction_still_merges(monkeypatch):
    _mock_fh(monkeypatch)
    d = parse_files([
        ("valuation.txt", _folio_wise_valuation()),
        ("txn.txt", _proaffluence_txn("A B TEST")),
    ])
    assert [f["kind"] for f in d["file_results"]] == ["folio_wise", "mf_txn"]
    assert len(d["rows"]) == 1
    assert d["duplicate_holdings"] == []
    assert len(d["rows"][0]["flows"]) == 2  # transaction flows enriched into the valuation row
    assert d["rows"][0]["source_file"] == "valuation.txt"


# ---------- item 9: real signature ----------

def test_enrich_signature_is_single_data_arg():
    params = list(inspect.signature(enrich_and_compute_matrices).parameters.values())
    assert [p.name for p in params] == ["data"]
    assert params[0].kind is inspect.Parameter.POSITIONAL_OR_KEYWORD


# ---------- item 10e: ProAffluence dated-line count ----------

def test_proaffluence_dated_lines_match_parsed_rows(monkeypatch):
    _mock_fh(monkeypatch)
    d = parse_files([("txn.txt", _proaffluence_txn("TEST INVESTOR ONE"))])
    assert d["rows"][0]["flows"] and len(d["rows"][0]["flows"]) == 2
    meta = d["file_results"][0]
    assert meta["kind"] == "mf_txn"
    assert meta["dated_lines"] == 2
    assert meta["parsed_txn_rows"] == 2
    assert not any("dated transaction lines" in w for w in d["warnings"])


def test_proaffluence_unparsed_dated_line_warns(monkeypatch):
    _mock_fh(monkeypatch)
    # A dated SIP line in an unexpected shape (trailing days column missing):
    # the strict parser drops it, the independent count must not.
    bad_line = " 3   SIP   10-03-2020   \u20b925,000   55.00   454.545   2704.545"
    d = parse_files([("txn.txt", _proaffluence_txn("TEST INVESTOR ONE", extra_lines=(bad_line,)))])
    meta = d["file_results"][0]
    assert meta["dated_lines"] == 3
    assert meta["parsed_txn_rows"] == 2
    assert any("txn.txt" in w and "3 dated transaction lines" in w and "2 parsed" in w
               for w in d["warnings"])
