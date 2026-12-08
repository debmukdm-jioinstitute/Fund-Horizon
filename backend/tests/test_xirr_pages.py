"""Client XIRR Summary Report, commit 7: step 10 report pages and the step 11 review screen.

Synthetic data only. No client files, names, PAN or account numbers.
"""
import io

import pytest
from pypdf import PdfReader

from app.report import audit
from app.report.design_pdf import PRUDENT_NOTE, XIRR_SECTION_ORDER, build, xirr_order
from app.report.xirr.review import apply_override, build_review_data

REMOVED_TITLES = ("Benchmark comparison", "Stress tests & observations",
                  "Quality & risk metrics", "Portfolio analytics",
                  "Category valuation & gains", "Investment & cash-flow activity")

STEP_10_TITLES = ("Portfolio overview", "Financial-year summary", "Asset allocation",
                  "Consolidated holdings", "Schemes fully redeemed or switched out",
                  "PMS strategy & disclosures")


def _mf(name, folio, invested, value, basis=None, ann_ret=9.5):
    row = {"name": name, "folio": folio, "invested": invested, "value": value,
           "units": 1000.0, "nav": value / 1000.0, "nav_date": "2026-12-01",
           "from_date": "2023-04-10", "to_date": "2026-12-01",
           "asset_class": "Mutual Fund", "category": "Flexi Cap",
           "investments": invested, "div_payout": 0.0, "div_reinv": 0.0,
           "ann_ret": ann_ret, "provider_xirr": ann_ret,
           "period": "2023-04-10 to 2026-12-01",
           "flows": [["2023-04-10", float(invested)]]}
    if basis:
        row["basis"] = basis
    return row


def _data(prudent=True):
    mf1 = _mf("Synthetic Flexi Cap Fund - Growth", "12345/01", 100000.0, 130000.0,
              basis="units_held" if prudent else None)
    mf2 = _mf("Synthetic Large Cap Fund - Growth", "12345/02", 50000.0, 55000.0, ann_ret=6.0)
    pms = {"name": "Synthetic PMS - Growth", "folio": "PMS-1", "invested": 200000.0,
           "value": 240000.0, "units": 0.0, "nav": 0.0, "nav_date": "2026-11-30",
           "from_date": "2022-01-01", "to_date": "2026-11-30", "asset_class": "PMS",
           "provider": "Synthetic PMS", "category": "PMS", "investments": 200000.0,
           "div_payout": 0.0, "div_reinv": 0.0, "ann_ret": 12.0, "period": "2022-01-01 to 2026-11-30",
           "flows": []}
    exited = {"name": "Synthetic Exited Debt Fund - Growth", "folio": "999/01",
              "invested": 40000.0, "value": 0.0, "units": 0.0, "nav": 0.0,
              "nav_date": "2022-06-01", "from_date": "2021-01-05", "to_date": "2022-06-01",
              "asset_class": "Mutual Fund", "category": "Liquid",
              "investments": 40000.0, "div_payout": 0.0, "div_reinv": 0.0, "ann_ret": 5.0,
              "period": "2021-01-05 to 2022-06-01",
              "flows": [["2021-01-05", 40000.0], ["2022-06-01", -45000.0]]}
    years = [
        {"fy": "FY 2023-24", "value": 120000.0, "new": 100000.0, "bought": 100000.0, "sold": 0.0,
         "period": None, "xirr": {"PORTFOLIO": 9.0, "MF": 9.0}, "rep": [], "part": [], "abs": False,
         "alloc": {"EQUITY": 80.0, "DEBT": 20.0}, "alloc_sub": {"Flexi Cap": 80.0, "Liquid": 20.0}},
        {"fy": "FY 2024-25", "value": 185000.0, "new": 50000.0, "bought": 50000.0, "sold": 0.0,
         "period": None, "xirr": {"PORTFOLIO": 8.5, "MF": 8.5}, "rep": [], "part": [], "abs": False,
         "alloc": {"EQUITY": 85.0, "DEBT": 15.0}, "alloc_sub": {"Flexi Cap": 85.0, "Liquid": 15.0}},
    ]
    return {
        "client": {"name": "Synthetic Client", "date": "01 Dec 2026",
                   "inception": "10 Apr 2023", "arn": "345439"},
        "xirr": 8.11, "xirr_scope": "MF only",
        "net_investment": 150000.0,
        "rows": [mf1, mf2, pms, exited],
        "factsheets": [],
        "matrices": {
            "fy": {"years": years, "header": {}, "since": {"PORTFOLIO": 8.11, "MF": 8.11},
                   "net_new": 150000.0, "inception": "10 Apr 2023", "to": "01 Dec 2026"},
            "asset_allocation": [
                {"name": "Equity", "count": 2, "invested": 150000.0, "value": 185000.0,
                 "gain": 35000.0, "weight": 46.25, "abs_ret": 23.33},
                {"name": "Debt", "count": 1, "invested": 40000.0, "value": 0.0,
                 "gain": -40000.0, "weight": 0.0, "abs_ret": 0.0},
                {"name": "PMS", "count": 1, "invested": 200000.0, "value": 240000.0,
                 "gain": 40000.0, "weight": 60.0, "abs_ret": 20.0}],
            "category_allocation": [
                {"name": "Flexi Cap", "count": 1, "invested": 100000.0, "value": 130000.0,
                 "gain": 30000.0, "weight": 32.5, "abs_ret": 30.0},
                {"name": "Large Cap", "count": 1, "invested": 50000.0, "value": 55000.0,
                 "gain": 5000.0, "weight": 13.75, "abs_ret": 10.0}],
        },
    }


def _pdf_text(data, order=None):
    pdf = build(data, list(order or XIRR_SECTION_ORDER))
    assert pdf.startswith(b"%PDF")
    return "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf)).pages)


def test_xirr_section_order_is_methodology_step_10():
    assert list(XIRR_SECTION_ORDER) == ["kpi", "summary", "pms", "fy", "alloc",
                                        "holdings", "exited", "factsheets", "notes"]
    assert not (set(XIRR_SECTION_ORDER) & {"benchmark", "stress", "risk", "charts",
                                           "heatmap", "cashflow", "transactions"})


def test_xirr_order_reorders_and_drops_removed_sections():
    mixed = ["stress", "holdings", "benchmark", "kpi", "fy", "charts", "alloc",
             "summary", "pms", "risk", "exited", "factsheets", "notes"]
    assert xirr_order(mixed) == list(XIRR_SECTION_ORDER)


def test_xirr_pdf_has_step_10_sections_in_order_and_no_removed_pages():
    txt = _pdf_text(_data())
    positions = [txt.index(t) for t in STEP_10_TITLES]
    assert positions == sorted(positions), "step 10 sections out of order"
    for title in REMOVED_TITLES:
        assert title not in txt


def test_xirr_pdf_carries_prudent_footnote_and_exited_schemes():
    txt = _pdf_text(_data())
    assert PRUDENT_NOTE in txt
    assert "Synthetic Exited Debt Fund" in txt
    assert "Schemes fully redeemed or switched out" in txt


def test_pdf_without_prudent_rows_has_no_prudent_footnote():
    txt = _pdf_text(_data(prudent=False))
    assert PRUDENT_NOTE not in txt


def test_review_data_shape():
    data = _data()
    data["checks"] = [{"name": "units", "failures": 0}, {"name": "totals", "failures": 0}]
    data["summary"] = {"holdings": 4, "invested": 390000.0, "value": 425000.0,
                       "gain": 35000.0, "abs_ret": 8.97, "xirr": 8.11}
    run = {"id": "synthetic-run", "client_name": "Synthetic Client",
           "report_date": "01 Dec 2026", "verdict": None}
    review = build_review_data(run, data, overrides=[])
    assert review["run_id"] == "synthetic-run"
    assert review["checks_all_zero"] is True
    assert review["recomputation"]["matches"] is True
    assert review["as_on_dates"]["report_date"] == "01 Dec 2026"
    assert [p["key"] for p in review["pages"]] == ["overview", "fy", "alloc",
                                                  "holdings", "exited", "notes"]
    assert isinstance(review["open_items"], list)
    assert review["overrides"] == []


def test_review_data_flags_failing_checks_and_recomputation_gap():
    data = _data()
    data["checks"] = [{"name": "units", "failures": 2}]
    data["summary"] = {"holdings": 4, "invested": 390000.0, "value": 999999.0,
                       "gain": 35000.0, "abs_ret": 8.97, "xirr": 8.11}
    review = build_review_data({"id": "synthetic-run"}, data, overrides=[])
    assert review["checks_all_zero"] is False
    assert review["recomputation"]["matches"] is False
    assert review["open_items"], "a failing check or a gap must be listed as open"


def test_review_data_uses_run_summary_when_blob_has_none():
    # Stored audit blobs carry no "summary" key (parse_files() discards
    # summarize()); the totals live in the audit table's summary column, which
    # get_run() returns on the run. The recomputation must compare against
    # that, not against nothing.
    data = _data()
    data["checks"] = [{"name": "units", "failures": 0}, {"name": "totals", "failures": 0}]
    assert "summary" not in data
    run = {"id": "synthetic-run",
           "summary": {"holdings": 4, "invested": 390000.0, "value": 425000.0,
                       "gain": 35000.0, "abs_ret": 8.97, "xirr": 8.11}}
    review = build_review_data(run, data, overrides=[])
    assert review["recomputation"]["matches"] is True
    assert review["recomputation"]["stored"] == run["summary"]
    assert not any("recomputation" in item for item in review["open_items"])


def test_review_data_still_flags_a_real_gap_from_run_summary():
    data = _data()
    data["checks"] = [{"name": "units", "failures": 0}, {"name": "totals", "failures": 0}]
    run = {"id": "synthetic-run",
           "summary": {"holdings": 4, "invested": 390000.0, "value": 999999.0,
                       "gain": 35000.0, "abs_ret": 8.97, "xirr": 8.11}}
    review = build_review_data(run, data, overrides=[])
    assert review["recomputation"]["matches"] is False
    assert any("recomputation" in item for item in review["open_items"])


def test_manual_override_is_audited(monkeypatch, tmp_path):
    monkeypatch.setenv("FH_DB_PATH", str(tmp_path / "test.db"))
    entry = apply_override("missing-run", "value", 100.0, 101.0, "test", {"id": "staff-1"})
    assert entry is None, "an override on an unknown run must not be recorded"
    run_id = audit.record_run({"id": "staff-1"}, [], _data())
    assert run_id
    entry = apply_override(run_id, "value", 425000.0, 425001.0,
                           "Correcting a typed value", {"id": "staff-1"})
    assert entry is not None
    assert entry["field"] == "value"
    assert entry["old_value"] == 425000.0 and entry["new_value"] == 425001.0
    assert entry["changed_by"] == "staff-1"
    assert entry["reason"] == "Correcting a typed value"
    listed = audit.list_overrides(run_id)
    assert len(listed) == 1 and listed[0]["id"] == entry["id"]
    with pytest.raises(ValueError):
        apply_override(run_id, "value", 1.0, 1.0, "no change", {"id": "staff-1"})
    with pytest.raises(ValueError):
        apply_override(run_id, "value", 1.0, 2.0, "", {"id": "staff-1"})
