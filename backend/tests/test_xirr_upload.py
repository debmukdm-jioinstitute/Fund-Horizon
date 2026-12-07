"""Commit 2: per-source upload slots and belonging checks (methodology step 2).

Unit tests for app.report.xirr.belonging, plus the API-layer check the v2/parse
endpoint calls (check_parse_belonging): it must raise 422 for a multi-investor
parse and for the same holding on two transaction sources. All names, folios
and schemes below are synthetic.

The API test calls the check function directly with a synthetic parse_files
result instead of a full HTTP test client: v2/parse needs a signed-in staff
session and a real parse, and no existing test exercises that endpoint over
HTTP. The check function is the exact code the endpoint runs after parsing.
"""
from __future__ import annotations

import pytest
from fastapi import HTTPException

from app.api.client_report import check_parse_belonging
from app.report.xirr.belonging import (
    FileSummary,
    Holding,
    check_belonging,
    summaries_from_parse_result,
)


def _summary(filename, investor, source, holdings=()):
    return FileSummary(
        filename=filename, investor=investor, source=source,
        holdings=[Holding(folio=f, scheme=s, isin=i) for f, s, i in holdings])


def test_single_investor_passes():
    result = check_belonging([
        _summary("fundsindia.pdf", "Test Investor One", "fundsindia-ledger",
                 [("FOLIO123", "Test Flexi Cap Fund", "INF123456789")]),
        _summary("proaffluence.pdf", "TEST INVESTOR ONE", "proaffluence-ledger",
                 [("FOLIO456", "Test Liquid Fund", "INF987654321")]),
    ])
    assert result.ok
    assert not result.multi_investor
    assert result.investors == [("Test Investor One", ["fundsindia.pdf", "proaffluence.pdf"])]
    assert result.duplicates == []


def test_multi_investor_blocks():
    result = check_belonging([
        _summary("fundsindia.pdf", "Test Investor One", "fundsindia-ledger"),
        _summary("proaffluence.pdf", "Test Investor Two", "proaffluence-ledger"),
    ])
    assert not result.ok
    assert result.multi_investor
    assert result.investors == [
        ("Test Investor One", ["fundsindia.pdf"]),
        ("Test Investor Two", ["proaffluence.pdf"]),
    ]


def test_joint_account_shares_a_member_with_single_holder():
    result = check_belonging([
        _summary("fundsindia.pdf", "Test Investor One / Test Investor Two", "fundsindia-ledger"),
        _summary("proaffluence.pdf", "Test Investor One", "proaffluence-ledger"),
    ])
    assert result.ok
    assert not result.multi_investor


def test_joint_account_bridges_two_single_holder_files():
    result = check_belonging([
        _summary("a.pdf", "Test Investor One", "fundsindia-ledger"),
        _summary("b.pdf", "Test Investor Two", "proaffluence-ledger"),
        _summary("c.pdf", "Test Investor One / Test Investor Two", "prudent-valuation"),
    ])
    assert result.ok
    assert not result.multi_investor


def test_same_folio_plus_scheme_on_two_platforms_flagged():
    result = check_belonging([
        _summary("fundsindia.pdf", "Test Investor One", "fundsindia-ledger",
                 [("FOLIO123", "Test Flexi Cap Fund", "INF123456789")]),
        _summary("proaffluence.pdf", "Test Investor One", "proaffluence-ledger",
                 [("FOLIO123", "Test Flexi Cap Fund", "INF123456789")]),
    ])
    assert not result.ok
    assert len(result.duplicates) == 1
    dup = result.duplicates[0]
    assert dup.folio == "FOLIO123"
    assert dup.scheme == "Test Flexi Cap Fund"
    assert dup.files == ["fundsindia.pdf", "proaffluence.pdf"]
    assert dup.blocking
    assert result.blocking_duplicates == [dup]


def test_same_folio_plus_isin_flagged_despite_scheme_spelling():
    result = check_belonging([
        _summary("fundsindia.pdf", "Test Investor One", "fundsindia-ledger",
                 [("FOLIO123", "Test Flexi Cap Fund - Growth", "INF123456789")]),
        _summary("proaffluence.pdf", "Test Investor One", "proaffluence-ledger",
                 [("FOLIO123", "Test Flexi Cap Fund", "INF123456789")]),
    ])
    assert not result.ok
    assert len(result.blocking_duplicates) == 1


def test_same_scheme_on_one_platform_with_different_folios_passes():
    result = check_belonging([
        _summary("fundsindia.pdf", "Test Investor One", "fundsindia-ledger",
                 [("FOLIO123", "Test Flexi Cap Fund", "INF123456789"),
                  ("FOLIO456", "Test Flexi Cap Fund", "INF123456789")]),
    ])
    assert result.ok
    assert result.duplicates == []


def test_valuation_crosscheck_of_same_holding_flagged_not_blocking():
    result = check_belonging([
        _summary("fundsindia-ledger.pdf", "Test Investor One", "fundsindia-ledger",
                 [("FOLIO123", "Test Flexi Cap Fund", "INF123456789")]),
        _summary("fundsindia-valuation.pdf", "Test Investor One", "fundsindia-valuation",
                 [("FOLIO123", "Test Flexi Cap Fund", "INF123456789")]),
    ])
    assert result.ok
    assert len(result.duplicates) == 1
    assert not result.duplicates[0].blocking
    assert result.blocking_duplicates == []


def test_file_naming_no_investor_listed_not_blocking():
    result = check_belonging([
        _summary("fundsindia.pdf", "Test Investor One", "fundsindia-ledger"),
        _summary("unknown.pdf", "", "pms-factsheet"),
    ])
    assert result.ok
    assert result.unknown_investor_files == ["unknown.pdf"]


def _parse_result(holder_a="Test Investor One", holder_b="Test Investor Two"):
    """Synthetic parse_files result: two files, one holding each."""
    return {
        "rows": [
            {"name": "Test Flexi Cap Fund", "folio": "FOLIO123", "isin": "INF123456789",
             "source_file": "fundsindia.pdf", "investor": holder_a, "value": 1000.0},
            {"name": "Test Liquid Fund", "folio": "FOLIO456", "isin": "INF987654321",
             "source_file": "proaffluence.pdf", "investor": holder_b, "value": 500.0},
        ],
        "source_files": [
            {"id": "1", "name": "fundsindia.pdf", "kind": "fundsindia_ledger",
             "size": 10, "holder": holder_a},
            {"id": "2", "name": "proaffluence.pdf", "kind": "mf_txn",
             "size": 10, "holder": holder_b},
        ],
        "warnings": [],
    }


def test_api_check_raises_422_for_multi_investor_parse():
    data = _parse_result()
    with pytest.raises(HTTPException) as exc:
        check_parse_belonging(data)
    assert exc.value.status_code == 422
    assert "fundsindia.pdf" in exc.value.detail
    assert "proaffluence.pdf" in exc.value.detail
    assert "Test Investor One" in exc.value.detail
    assert "Test Investor Two" in exc.value.detail
    assert "belonging" not in data or data["belonging"]["ok"] is False


def test_api_check_raises_422_for_same_money_twice():
    data = _parse_result(holder_a="Test Investor One", holder_b="Test Investor One")
    data["rows"][1].update(name="Test Flexi Cap Fund", folio="FOLIO123",
                           isin="INF123456789")
    with pytest.raises(HTTPException) as exc:
        check_parse_belonging(data)
    assert exc.value.status_code == 422
    assert "FOLIO123" in exc.value.detail
    assert "Test Flexi Cap Fund" in exc.value.detail


def test_api_check_passes_single_investor_and_records_belonging():
    data = _parse_result(holder_a="Test Investor One", holder_b="Test Investor One")
    payload = check_parse_belonging(data)
    assert payload["ok"] is True
    assert data["belonging"] == payload
    assert payload["investors"] == [
        {"investor": "Test Investor One", "files": ["fundsindia.pdf", "proaffluence.pdf"]}]


def test_api_check_flags_valuation_duplicate_without_blocking():
    data = _parse_result(holder_a="Test Investor One", holder_b="Test Investor One")
    data["rows"][1].update(name="Test Flexi Cap Fund", folio="FOLIO123",
                           isin="INF123456789")
    data["source_files"][1].update(kind="folio_wise")
    payload = check_parse_belonging(
        data, slot_pairs=[("fundsindia.pdf", "fundsindia-ledger"),
                          ("proaffluence.pdf", "fundsindia-valuation")])
    assert payload["ok"] is True
    assert len(payload["duplicates"]) == 1
    assert payload["duplicates"][0]["blocking"] is False
    assert any("cross-check" in w for w in data["warnings"])


def test_summaries_from_parse_result_uses_slot_labels_first():
    data = _parse_result(holder_a="Test Investor One", holder_b="Test Investor One")
    summaries = summaries_from_parse_result(
        data, slot_pairs=[("fundsindia.pdf", "fundsindia-ledger"),
                          ("proaffluence.pdf", "fundsindia-valuation")])
    assert [s.source for s in summaries] == ["fundsindia-ledger", "fundsindia-valuation"]
    assert summaries[0].holdings[0].folio == "FOLIO123"
    assert summaries[1].investor == "Test Investor One"
