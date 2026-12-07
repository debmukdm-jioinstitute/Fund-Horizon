"""Abakkus PMS routing in the live dispatch (item 1) and the PMS since-inception pooling limit (item 10d).

The synthetic Abakkus fixture lives in tests/fixtures/xirr/pms_abakkus.txt (invented figures only,
no real client data). The WealthSpectrum text below is the same shape as the existing PMS test
fixture, with an invented client name.
"""
from __future__ import annotations

from pathlib import Path

from app.report.monthly_report import parse_monthly_files
from app.report.statements import parse_abakkus, parse_pms, parse_provider_statement, pms_factsheet

FIX = Path(__file__).parent / "fixtures" / "xirr"


def _abakkus() -> str:
    return (FIX / "pms_abakkus.txt").read_text()


WS = """WealthSpectrum PMS
As of 11/10/2026
Strategy:  CORE
Account:  100537 - JANE Q SAMPLE
Inception Date:  09/11/2021
Portfolio Summary
Contribution   11,033,696
Withdrawal   2,353
Profit/Loss   11,240,392
Portfolio Value(11/10/2026)   22,271,735
Performance(IRR)
   1m   3m   1y   Since
Portfolio   -2.38%   7.25%   15.74%   27.14%
BSE 500 TRI   -4.41%   -6.10%   -7.11%   7.77%
"""


def test_abakkus_factsheet_parses_as_pms_with_twrr():
    st = parse_abakkus(_abakkus())
    assert st is not None
    assert st["kind"] == "pms" and st["provider"].startswith("Abakkus")
    assert st["pms"]["return_basis"] == "TWRR"
    assert st["pms"]["contribution"] == 10000000.0 and st["pms"]["value"] == 12500000.0
    assert st["pms"]["withdrawal"] == 0.0 and st["pms"]["profit"] == 2500000.0
    assert st["pms"]["twrr_since_inception"] == 18.45
    assert st["grand_total"]["xirr"] == 18.45
    assert st["as_on"] == "01-12-2026"
    assert st["pms"]["strategy"] == "Abakkus Emerging Opportunities Fund - PMS"
    assert st["client"]["name"] == ""  # no Account line on the factsheet: a name is never guessed


def test_abakkus_without_printed_value_is_not_guessed():
    assert parse_abakkus("Abakkus Asset Manager LLP\nContribution: 10,000,000.00\n") is None
    assert parse_provider_statement("a.pdf", b"", "Abakkus Asset Manager LLP\nContribution: 10,000,000.00\n") is None
    assert parse_abakkus(WS) is None  # a WealthSpectrum factsheet is not Abakkus


def test_live_dispatch_routes_abakkus_to_pms_not_generic_table():
    """parse_provider_statement (the live dispatch) routes Abakkus to the PMS account path with TWRR."""
    st = parse_provider_statement("abakkus.pdf", b"", _abakkus())
    assert st is not None and st["kind"] == "pms"
    assert st["pms"]["return_basis"] == "TWRR"
    assert st["grand_total"]["invested"] == 10000000.0 and st["grand_total"]["current"] == 12500000.0


def test_parse_pms_delegates_abakkus_so_the_client_report_flow_routes_it():
    """client_report.py calls parse_pms directly: it must hand Abakkus to parse_abakkus, not return
    None (None is what sent the factsheet down the generic table path)."""
    st = parse_pms(_abakkus())
    assert st is not None and st["kind"] == "pms" and st["pms"]["return_basis"] == "TWRR"


def test_abakkus_factsheet_labels_returns_twrr_not_irr():
    st = parse_abakkus(_abakkus())
    items = pms_factsheet(st)["items"]
    assert any(i["label"] == "Strategy Performance returns (TWRR)" and "Since Inception 18.45%" in i["value"] for i in items)
    assert not any("(IRR)" in i["label"] for i in items)


def test_non_abakkus_pms_still_reports_irr():
    """The WealthSpectrum path is unchanged: its returns are still labelled IRR."""
    st = parse_pms(WS)
    assert st is not None and st["pms"]["return_basis"] == "IRR"
    assert st["grand_total"]["xirr"] == 27.14
    assert any(i["label"] == "Portfolio returns (IRR)" for i in pms_factsheet(st)["items"])


def test_monthly_flow_reads_abakkus_as_one_pms_row(monkeypatch):
    monkeypatch.setattr("app.report.monthly_report.extract_text", lambda n, d: _abakkus())
    out = parse_monthly_files([("abakkus.pdf", b"")])
    assert out["pms"] == {"invested": 10000000.0, "current": 12500000.0, "xirr": 18.45}
    assert out["file_results"][0]["kind"] == "pms" and out["buckets"] == []
    assert any(i["label"] == "Strategy Performance returns (TWRR)" for i in out["factsheets"][0]["items"])


def _pms_row(name, inv, val, start, end, ann=None):
    return {"name": name, "folio": "PMS", "asset_class": "PMS", "category": "PMS Strategy",
            "invested": inv, "value": val, "from_date": start, "to_date": end, "ann_ret": ann, "flows": []}


def test_fy_matrix_does_not_pool_several_pms_accounts_into_one_xirr():
    """Item 10d: several PMS accounts, no dated ledger, no dashboard figure: the since-inception
    PMS cell stays missing (with a warning) instead of a pooled XIRR built by placing each
    contribution on its inception date."""
    from app.report.fy_matrix import fy_matrix

    rows = [_pms_row("Abakkus A", 10000000.0, 12500000.0, "2022-04-01", "2026-12-01"),
            _pms_row("Stallion B", 5000000.0, 6000000.0, "2023-01-01", "2026-12-01")]
    data = {"client": {"date": "01 Dec 2026"}, "rows": rows, "xirr": None, "warnings": []}
    fy = fy_matrix(data, lambda c: None)
    assert fy["since"]["PMS"] is None
    assert any("several PMS accounts" in w for w in data["warnings"])


def test_fy_matrix_single_pms_account_keeps_its_since_inception_xirr():
    """Item 10d, single-account case: one PMS account with no printed figure still gets its own
    since-inception XIRR from its inception date and as-on value (10,000,000 on 2022-04-01 to
    12,500,000 on 2026-12-01 is about 4.9% a year)."""
    from app.report.fy_matrix import fy_matrix

    rows = [_pms_row("Abakkus A", 10000000.0, 12500000.0, "2022-04-01", "2026-12-01", ann=0.0)]
    fy = fy_matrix({"client": {"date": "01 Dec 2026"}, "rows": rows, "xirr": None}, lambda c: None)
    assert fy["since"]["PMS"] is not None and 4.0 < fy["since"]["PMS"] < 6.0
