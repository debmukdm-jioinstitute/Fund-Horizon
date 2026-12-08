"""Client XIRR Summary Report, commit 9: step 10 section order through build_client_report
and the ^ marker on part-year Modified Dietz period cells (methodology steps 8 and 10).

OPEN ITEM 1 fix: the preview page now POSTs the step 10 list as its default `chosen`
sections, so the PDF it builds must match the Review list. Synthetic data only.
No client files, names, PAN or account numbers.
"""
import io
import json

from pypdf import PdfReader

from app.report.client_report import SECTION_KEYS, build_client_report
from app.report.design_pdf import XIRR_SECTION_ORDER
from app.report.fy_matrix import fy_matrix
from app.report.gates import check_gates

STEP_10_TITLES = ("Portfolio overview", "Financial-year summary", "Asset allocation",
                  "Consolidated holdings", "Schemes fully redeemed or switched out",
                  "PMS strategy & disclosures")
REMOVED_TITLES = ("Benchmark comparison", "Stress tests & observations",
                  "Quality & risk metrics", "Portfolio analytics",
                  "Category valuation & gains", "Investment & cash-flow activity")
CARET_LEGEND = "^ Absolute return (period under one year; part years by Modified Dietz)"


def _mf(name, folio, invested, value, category="Flexi Cap", ann_ret=9.5):
    return {"name": name, "folio": folio, "invested": invested, "value": value,
            "units": 1000.0, "nav": value / 1000.0, "nav_date": "2026-12-01",
            "from_date": "2023-04-10", "to_date": "2026-12-01",
            "asset_class": "Mutual Fund", "category": category,
            "investments": invested, "div_payout": 0.0, "div_reinv": 0.0,
            "ann_ret": ann_ret, "provider_xirr": ann_ret,
            "period": "2023-04-10 to 2026-12-01",
            "flows": [["2023-04-10", float(invested)]]}


def _years(part_year=False):
    years = [
        {"fy": "FY 2023-24", "value": 120000.0, "new": 100000.0, "bought": 100000.0, "sold": 0.0,
         "period": None, "xirr": {"PORTFOLIO": 9.0, "MF": 9.0}, "rep": [], "part": [],
         "alloc": {"EQUITY": 80.0, "DEBT": 20.0}, "alloc_sub": {"Flexi Cap": 80.0, "Large Cap": 20.0}},
        {"fy": "FY 2024-25", "value": 185000.0, "new": 50000.0, "bought": 50000.0, "sold": 0.0,
         "period": None, "xirr": {"PORTFOLIO": 8.5, "MF": 8.5}, "rep": [], "part": [],
         "alloc": {"EQUITY": 85.0, "DEBT": 15.0}, "alloc_sub": {"Flexi Cap": 85.0, "Large Cap": 15.0}},
        {"fy": "FY 2025-26", "value": 300000.0, "new": 100000.0, "bought": 100000.0, "sold": 0.0,
         "period": None, "xirr": {"PORTFOLIO": 7.5, "MF": 7.5}, "rep": [], "part": [],
         "alloc": {"EQUITY": 85.0, "DEBT": 15.0}, "alloc_sub": {"Flexi Cap": 85.0, "Large Cap": 15.0}},
    ]
    if part_year:
        # Real fy_matrix shape: a part year carries "period" and all-None "xirr"; it never carries "abs".
        years.append(
            {"fy": "FY 2026-27", "value": 425000.0, "new": 0.0, "bought": 0.0, "sold": 0.0,
             "period": {"days": 244, "return": 12.34, "annualised": 18.90,
                        "from": "2026-04-01", "method": "Modified Dietz"},
             "xirr": {"PORTFOLIO": None, "MF": None}, "rep": [], "part": [],
             "alloc": {"EQUITY": 85.0, "DEBT": 15.0}, "alloc_sub": {"Flexi Cap": 85.0, "Large Cap": 15.0}})
    return years


def _data(part_year=False):
    mf1 = _mf("Synthetic Flexi Cap Fund - Growth", "12345/01", 100000.0, 130000.0)
    mf2 = _mf("Synthetic Large Cap Fund - Growth", "12345/02", 50000.0, 55000.0,
              "Large Cap", ann_ret=6.0)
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
    return {
        "client": {"name": "Synthetic Client", "date": "01 Dec 2026",
                   "inception": "10 Apr 2023", "arn": "345439"},
        "xirr": 8.11, "xirr_scope": "MF only",
        "net_investment": 150000.0,
        "rows": [mf1, mf2, pms, exited],
        "factsheets": [],
        "matrices": {
            "fy": {"years": _years(part_year), "header": {}, "since": {"PORTFOLIO": 8.11, "MF": 8.11},
                   "net_new": 150000.0, "inception": "10 Apr 2023", "to": "01 Dec 2026"},
            "asset_allocation": [
                {"name": "Equity", "count": 2, "invested": 150000.0, "value": 185000.0,
                 "gain": 35000.0, "weight": 46.25, "abs_ret": 23.33},
                {"name": "PMS", "count": 1, "invested": 200000.0, "value": 240000.0,
                 "gain": 40000.0, "weight": 60.0, "abs_ret": 20.0}],
            "category_allocation": [
                {"name": "Flexi Cap", "count": 1, "invested": 100000.0, "value": 130000.0,
                 "gain": 30000.0, "weight": 32.5, "abs_ret": 30.0},
                {"name": "Large Cap", "count": 1, "invested": 50000.0, "value": 55000.0,
                 "gain": 5000.0, "weight": 13.75, "abs_ret": 10.0}],
        },
    }


def _pdf_text(data):
    pdf = build_client_report(data)
    assert pdf.startswith(b"%PDF")
    txt = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf)).pages)
    return " ".join(txt.split())


def test_build_client_report_defaults_to_step_10_order():
    assert list(XIRR_SECTION_ORDER) == ["kpi", "summary", "pms", "fy", "alloc",
                                        "holdings", "exited", "factsheets", "notes"]
    assert "exited" in SECTION_KEYS  # the order filter must not drop the step 10 exited section
    txt = _pdf_text(_data())
    positions = [txt.index(t) for t in STEP_10_TITLES]
    assert positions == sorted(positions), "step 10 sections out of order"
    for title in REMOVED_TITLES:
        assert title not in txt


def test_build_client_report_explicit_sections_still_honored():
    txt = _pdf_text({**_data(), "sections": ["holdings"]})
    assert "Consolidated holdings" in txt
    assert "Portfolio overview" not in txt
    # No "exited" assertion here: holdings() inlines the exited table (same title) when
    # "exited" is not its own section, so the title legitimately appears in this PDF too.


def test_build_client_report_exited_section_survives_default_order():
    txt = _pdf_text(_data())
    assert "Schemes fully redeemed or switched out" in txt
    assert "Synthetic Exited Debt Fund" in txt


def test_part_year_period_cell_carries_caret():
    txt = _pdf_text(_data(part_year=True))
    assert "12.34% · 244d period ^" in txt  # Financial-year valuation: Modified Dietz, marked ^
    assert "12.34% ^" in txt  # Annualised returns table: portfolio column shows the same period return
    assert CARET_LEGEND in txt
    assert "18.90" not in txt  # the annualised XIRR of the part year is never printed


def test_full_year_cells_carry_no_caret():
    txt = _pdf_text(_data())
    assert " % ^" not in txt and "period ^" not in txt
    assert CARET_LEGEND not in txt


def test_frontend_default_chosen_list_builds_step_10_pdf():
    """OPEN ITEM 1: the preview page POSTs its default `chosen` list to POST /pdf, so that
    explicit list must build the step 10 PDF, not the legacy order. The payload goes
    through the Report model and render(), exactly as the live path receives it."""
    from app.api.client_report import Report, render

    # The preview page's default `chosen`: its SECTIONS list, all ticked, in step 10
    # order (frontend/app/backoffice/operations/report-preview/page.tsx).
    frontend_default_chosen = ["kpi", "summary", "pms", "fy", "alloc",
                               "holdings", "exited", "factsheets", "notes"]
    assert frontend_default_chosen == list(XIRR_SECTION_ORDER)
    payload = {**_data(), "sections": frontend_default_chosen, "attach_statements": True}
    resp = render(Report(**payload), {"id": "staff-test"})
    pdf = resp.body
    assert pdf.startswith(b"%PDF")
    reader = PdfReader(io.BytesIO(pdf))
    txt = " ".join(" ".join((p.extract_text() or "") for p in reader.pages).split())
    positions = [txt.index(t) for t in STEP_10_TITLES]
    assert positions == sorted(positions), "step 10 sections out of order"
    for title in REMOVED_TITLES:
        assert title not in txt
    spans = json.loads((reader.metadata or {}).get("/Keywords") or "{}")
    assert list(spans) == ["overview", "fy", "alloc", "holdings", "exited", "notes"]


# --- real fy_matrix cases: the caret must render for part years even when the
# full portfolio cannot be Dietz-valued, and since-inception must be the
# absolute return (marked ^) for a sub-one-year portfolio. ---

def _mf_real(name, folio, invested, value, units, flows, lots, fy_values, from_date,
            category="Flexi Cap", ann_ret=9.5):
    return {"name": name, "folio": folio, "invested": invested, "value": value,
            "units": units, "nav": value / units if units else 0.0,
            "nav_date": "2026-12-01", "from_date": from_date, "to_date": "2026-12-01",
            "asset_class": "Mutual Fund", "category": category,
            "investments": invested, "div_payout": 0.0, "div_reinv": 0.0,
            "ann_ret": ann_ret, "provider_xirr": ann_ret,
            "period": f"{from_date} to 2026-12-01",
            "flows": flows, "lots": lots, "fy_values": fy_values}


def _mf1_real():
    # 1000u @100 on 2023-04-10, 500u @100 on 2024-06-01, 1000u @100 on 2025-06-01
    return _mf_real("Synthetic Flexi Cap Fund - Growth", "12345/01", 250000.0, 425000.0,
                    2500.0,
                    [["2023-04-10", 100000.0], ["2024-06-01", 50000.0], ["2025-06-01", 100000.0]],
                    [["2023-04-10", 1000.0], ["2024-06-01", 500.0], ["2025-06-01", 1000.0]],
                    {"2024-03-31": 120000.0, "2025-03-31": 185000.0, "2026-03-31": 300000.0},
                    "2023-04-10")


def _pms_flowless_real():
    return {"name": "Synthetic PMS - Growth", "folio": "PMS-1", "invested": 200000.0,
            "value": 240000.0, "units": 0.0, "nav": 0.0, "nav_date": "2026-11-30",
            "from_date": "2022-01-01", "to_date": "2026-11-30", "asset_class": "PMS",
            "provider": "Synthetic PMS", "category": "PMS", "investments": 200000.0,
            "div_payout": 0.0, "div_reinv": 0.0, "ann_ret": 12.0,
            "period": "2022-01-01 to 2026-11-30", "flows": []}


def _mf2_unvaluable_real():
    # Dated flows but no lots, no AMFI code, no fy_values: value at every 31 Mar is None.
    return _mf_real("Synthetic Unvalued Debt Fund - Growth", "12345/02", 50000.0, 55000.0,
                    0.0, [["2023-05-01", 50000.0]], [], {}, "2023-05-01",
                    category="Liquid", ann_ret=6.0)


def _fy_data_real(rows, xirr, net_investment):
    return {
        "client": {"name": "Synthetic Client", "date": "01 Dec 2026",
                   "inception": "10 Apr 2023", "arn": "345439"},
        "xirr": xirr, "xirr_scope": "MF only",
        "net_investment": net_investment,
        "rows": rows, "factsheets": [],
        "matrices": {"fy": None,
                     "asset_allocation": [
                         {"name": "Equity", "count": 1, "invested": 250000.0, "value": 425000.0,
                          "gain": 175000.0, "weight": 100.0, "abs_ret": 70.0}],
                     "category_allocation": [
                         {"name": "Flexi Cap", "count": 1, "invested": 250000.0, "value": 425000.0,
                          "gain": 175000.0, "weight": 100.0, "abs_ret": 70.0}]},
    }


def _nav_loader_real(code):
    raise AssertionError(f"nav_loader should not be called for synthetic rows (code={code})")


def _fy_matrix_and_text(rows, xirr, net_investment):
    data = _fy_data_real(rows, xirr, net_investment)
    data["matrices"]["fy"] = fy_matrix(data, _nav_loader_real)
    return _pdf_text(data), data


def test_part_year_with_flowless_pms_shows_subset_dietz_with_both_marks():
    # A2: one flow-less PMS row used to blank every period, leaving a bare
    # covered-subset annualised XIRR (20.55 §) and an unmarked MF 68.02 in the
    # part years. The part years must now show the covered-subset Dietz § ^.
    txt, _data = _fy_matrix_and_text([_mf1_real(), _pms_flowless_real()], 8.11, 450000.0)
    assert "20.00% · 356d period § ^" in txt
    assert "20.00% § ^" in txt
    assert "41.67% · 245d period § ^" in txt
    assert "41.67% § ^" in txt
    assert CARET_LEGEND in txt
    assert "20.55" not in txt
    assert "68.02" not in txt


def test_part_year_with_unvaluable_holding_shows_subset_dietz():
    # C: an MF holding with flows but no 31 Mar value used to do the same.
    txt, _data = _fy_matrix_and_text([_mf1_real(), _mf2_unvaluable_real()], 8.11, 300000.0)
    assert "20.00% · 356d period § ^" in txt
    assert "20.00% § ^" in txt
    assert "41.67% · 245d period § ^" in txt
    assert CARET_LEGEND in txt
    assert "20.55" not in txt


def test_sub_one_year_since_inception_is_absolute_return_with_caret():
    # B: single purchase 2026-06-15, report 01 Dec 2026. Since inception must be
    # the recomputed absolute return 12.00% ^, never the provider's 27.63.
    bought = _mf_real("Synthetic Recent Flexi Cap Fund - Growth", "12345/09", 100000.0, 112000.0,
                      1000.0, [["2026-06-15", 100000.0]], [["2026-06-15", 1000.0]], {},
                      "2026-06-15")
    txt, _data = _fy_matrix_and_text([bought], 27.63, 100000.0)
    assert "12.00% · 169d period ^" in txt
    assert "12.00 ^" in txt
    assert CARET_LEGEND in txt
    assert "Since inception — — 12.00 ^" in txt  # Financial-year valuation since row
    # the page-1 KPI card must not show the provider's annualised XIRR either
    assert "27.63" not in txt
    assert "ANNUALISED RETURN" not in txt
    assert "ABSOLUTE RETURN" in txt
    assert "12.00% ^" in txt


def test_g15b_fails_part_year_printing_xirr_without_period():
    # A corrupted A2 matrix (period dropped, annualised XIRR restored) must fail G15b;
    # the uncorrupted A2/B/C matrices must not fail it.
    cases = [
        ([_mf1_real(), _pms_flowless_real()], 8.11, 450000.0),
        ([_mf1_real(), _mf2_unvaluable_real()], 8.11, 300000.0),
    ]
    for rows, xirr, net in cases:
        data = _fy_data_real(rows, xirr, net)
        data["matrices"]["fy"] = fy_matrix(data, _nav_loader_real)
        assert not [g for g in check_gates(data) if g["gate"] == "G15b"]
    data = _fy_data_real([_mf1_real(), _pms_flowless_real()], 8.11, 450000.0)
    data["matrices"]["fy"] = fy_matrix(data, _nav_loader_real)
    year = data["matrices"]["fy"]["years"][0]
    year["period"] = None
    year["xirr"]["PORTFOLIO"] = 20.55
    failures = [g for g in check_gates(data) if g["gate"] == "G15b"]
    assert failures, "a part year with no period return but a printed XIRR must fail G15b"
    assert "part year" in failures[0]["message"]
