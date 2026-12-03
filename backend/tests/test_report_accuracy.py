"""Report-engine accuracy rules: ACT/365, exact transaction classification, recomputed (never copied) XIRR, blocking gates."""
from datetime import date

import pytest

from app.backoffice.analytics.pms_math import DAY_COUNT, calculate_xirr
from app.engine import analytics as an
from app.engine.cas import tx_cashflow
from app.report.client_report import build_client_report, enrich_and_compute_matrices, summarize
from app.report.gates import GateFailure, check_gates


def test_day_count_is_act_365_everywhere():
    assert DAY_COUNT == 365
    # outflow and inflow exactly 365 days apart doubling = exactly 100% under ACT/365 (365.25 would give 99.9%)
    assert calculate_xirr([("2023-01-01", -100.0), ("2024-01-01", 200.0)])["xirr"] == pytest.approx(1.0, abs=1e-5)
    assert an.xirr([(date(2023, 1, 1), -100.0), (date(2024, 1, 1), 200.0)]) == pytest.approx(1.0, abs=1e-6)


@pytest.mark.parametrize("t, sign", [
    ("SIP REVERSAL", 1), ("REVERSAL", 1), ("SIP", -1), ("PURCHASE_SIP", -1), ("Purchase", -1),
    ("Redemption", 1), ("Switch Out", 1), ("SWITCH_IN", -1), ("DIVIDEND_REINVEST", 0), ("STAMP_DUTY", 0),
])
def test_tx_classifier_exact_match_reversal_first(t, sign):
    f = tx_cashflow(t, 12500)
    assert (f > 0) - (f < 0) == sign


def test_unclassified_transaction_blocks():
    with pytest.raises(ValueError, match="unclassified"):
        tx_cashflow("MYSTERY", 10)


def test_reversal_nets_a_sip():
    cf = [(date(2018, 6, 4), tx_cashflow(t, 12500)) for t in ("SIP", "SIP REVERSAL", "SIP")] + [(date(2026, 12, 2), 25000.0)]
    # net one 12,500 purchase doubling over 3103 days; booking the reversal as a purchase would give ~0%
    assert an.xirr(cf) == pytest.approx(2 ** (365 / 3103) - 1, abs=1e-4)


def test_provider_xirr_is_recomputed_not_copied():
    row = {"name": "F", "folio": "1", "asset_class": "Mutual Fund", "invested": 24000.0, "value": 30000.0, "ann_ret": 50.0,
           "flows": [["2020-01-01", 12000.0], ["2021-01-01", 12000.0]]}
    d = {"client": {"name": "T", "date": "01 Jan 2024"}, "rows": [row]}
    enrich_and_compute_matrices(d)
    r = d["rows"][0]
    assert r["provider_xirr"] == 50.0 and abs(r["ann_ret"] - 50.0) > 1 and any("provider XIRR" in w for w in d["warnings"])


def test_totals_come_from_rows_only():
    d = {"client": {"date": "01 Jan 2024"}, "total_adj": {"invested": 999.0}, "rows": [
        {"name": "F", "folio": "1", "invested": 100.0, "value": 150.0, "investments": 100.0, "div_reinv": 0.0, "div_payout": 0.0}]}
    s = summarize(d)
    assert s["invested"] == 100.0 and s["value"] == 150.0


def _row(**k):
    return {"name": "F", "folio": "1", "asset_class": "Mutual Fund", "invested": 1000.0, "investments": 1000.0, "div_reinv": 0.0, "div_payout": 0.0, "value": 1200.0, "flows": [["2024-01-10", 1000.0]], **k}


def test_gates_block_truncated_ids_and_unreconciled_invested():
    d = {"client": {"date": "11 Nov 2026"}, "rows": [_row(name="Parag Parikh Flexi…", invested=999.0)]}
    assert {f["gate"] for f in check_gates(d)} == {"G13", "G2"}
    with pytest.raises(GateFailure):
        build_client_report({**d, "matrices": {}})
    assert check_gates({"client": {"date": "11 Nov 2026"}, "rows": [_row()]}) == []


# ---- Case 2 ----

def test_duration_formatter_keeps_zero_months():
    from app.report.client_report import _dur
    from app.report.design_pdf import ymd

    assert _dur(date(2019, 11, 4), date(2026, 12, 2), True) == "7y 0m 28d" and _dur(date(2018, 6, 4), date(2026, 12, 2), True) == "8y 5m 28d"
    assert ymd(date(2019, 11, 4), date(2026, 12, 2), False) == "7 years, 0 months, 28 days"  # the cover used to print "7 years, 28 days"


def test_ancient_live_nav_date_is_never_printed(monkeypatch):
    from app.api import portfolio_review as pr_api

    monkeypatch.setattr(pr_api, "build_analysis", lambda *a, **k: (None, {"nav_date": "2017-04-25", "live": {}}))
    row = _row(code="1", flows=[["2019-11-04", 1000.0]])
    d = {"client": {"name": "T", "date": "02 Dec 2026"}, "rows": [row]}
    enrich_and_compute_matrices(d)
    assert d["matrices"]["timeframe"]["live_nav_date"] is None
    assert [(f["gate"], f["actual"]) for f in check_gates(d)] == [("G5", "2017-04-25")]  # blocks the PDF, never printed


def test_under_one_year_holding_shows_absolute_only_but_stays_in_portfolio_xirr():
    young = _row(name="Y", invested=100000.0, investments=100000.0, value=106270.0, flows=[["2026-07-15", 100000.0]])
    old = _row(name="O", invested=100000.0, investments=100000.0, value=140000.0, flows=[["2022-01-03", 100000.0]])
    d = {"client": {"name": "T", "date": "02 Dec 2026"}, "rows": [young, old]}
    enrich_and_compute_matrices(d)
    y = d["rows"][0]
    assert y["ann_ret"] == pytest.approx(6.27, abs=0.01) and y["flag"] == "†"  # absolute, never annualised
    solo = {"client": {"name": "T", "date": "02 Dec 2026"}, "rows": [dict(old)]}
    enrich_and_compute_matrices(solo)
    assert d["xirr"] != solo["xirr"]  # the young holding's cash flow is in the portfolio XIRR


def _txt(rows):
    return "\n".join([
        "ProAffluence Associates Private Limited", "Report as on: 02-Dec-2026",
        "Nippon India Multi Cap Fund | INF204K01HY3      Avg NAV: 50.00 | Curt NAV: 60.00 | NAV as on 01-12-2026",
        "      Amt inv: ₹30,000.00 | Curt val: ₹36,000.00", "   TEST CLIENT(PAN:ABCDE1234F)|123",
        "   Opening balance   01-01-2016   ₹0   0   0", *rows]).encode()


def test_same_date_duplicate_lots_are_kept_and_zero_row_is_not_a_cashflow(monkeypatch):
    from app.api import portfolio_review as pr_api
    from app.report.client_report import parse_files

    monkeypatch.setattr(pr_api, "build_analysis", lambda *a, **k: (None, None))
    rows = [" 1   SIP   19-08-2024   ₹10,000   50.00   200.000   200.000   500", " 2   SIP   19-08-2024   ₹10,000   50.00   200.000   400.000   500",
            " 3   SIP   26-08-2024   ₹10,000   50.00   200.000   600.000   493", " 4   SIP   14-05-2025   ₹0   50.00   0.000   600.000   200"]
    d = parse_files([("a.txt", _txt(rows))])
    r = d["rows"][0]
    assert r["invested"] == 30000.0 and len(r["flows"]) == 3  # two same-day lots kept; the Rs 0 row adds no flow


# ---- section contract, FY gates, annex, footer, row integrity ----

def _pdf_pages(pdf: bytes) -> list[str]:
    import io

    from pypdf import PdfReader

    return [p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf)).pages]


def _small(**k):
    return {"client": {"name": "T", "date": "02 Dec 2026"}, "rows": [_row(units=10.0, nav=120.0, weight=100.0, category="Mid Cap")], "matrices": {}, **k}


def test_g18_missing_sections_print_a_named_reason_and_footer_equals_physical_pages():
    import re

    pages = _pdf_pages(build_client_report(_small(sections=["holdings", "risk", "stress"])))
    txt = "\n".join(pages)
    assert "Live fund risk metrics were not available" in txt and "Fund NAV history for the stress windows" in txt
    labels = [(i, re.findall(r"(\d\d) / (\d\d)", pg)) for i, pg in enumerate(pages, 1)]
    assert all(f == [(f"{i:02d}", f"{len(pages):02d}")] for i, f in labels if f) and sum(bool(f) for _, f in labels) >= len(pages) - 2


def test_g15b_part_year_with_annualised_xirr_is_blocked():
    fy = lambda x: {"matrices": {"fy": {"years": [{"fy": "2026-27", "period": {"days": 100}, "xirr": {"PORTFOLIO": x}}]}}}  # noqa: E731
    assert [f["gate"] for f in check_gates({**_small(), **fy(5.0)})] == ["G15b"]
    assert check_gates({**_small(), **fy(None)}) == []


def test_g20_category_mismatch_is_warned():
    def fy(cat):
        return {"matrices": {"fy": {"years": [{"fy": "2025-26", "alloc_sub": {cat: 1200.0}}]}}}
    ok, bad = {**_small(), **fy("Mid Cap")}, {**_small(), **fy("Large Cap")}
    assert check_gates(ok) == [] and not ok.get("warnings")
    assert check_gates(bad) == [] and any("name categories differently" in w for w in bad["warnings"])  # warning until a scheme master exists


def test_g21_partial_annex_blocks(monkeypatch):
    from app.report import client_report as cr

    monkeypatch.setattr(cr, "load_statement_blob", lambda fid: ("a.pdf", b"%PDF", ""))
    monkeypatch.setattr(cr, "_annex_jpegs", lambda *a: (((b"x", 10, 10),) * 2, 3))
    with pytest.raises(GateFailure) as e:
        build_client_report(_small(sections=["annex"], source_files=[{"id": "x", "name": "a.pdf", "sha256": "0" * 64}]))
    assert e.value.failures[0]["gate"] == "G21"


def test_g13_detached_row_is_caught_in_the_rendered_pdf():
    from app.report.gates import pdf_row_failures

    d = _small(sections=["holdings"])
    pdf = build_client_report(d)
    span = (1, len(_pdf_pages(pdf)) - 1)
    assert pdf_row_failures(pdf, span, d["rows"]) == []
    assert pdf_row_failures(pdf, span, [{**d["rows"][0], "value": 987654.32}])[0]["gate"] == "G13"


def _stmt(folio, units):
    return "\n".join(["ProAffluence Associates Private Limited", "Report as on: 02-Dec-2026",
                      "Parag Parikh Flexi Cap Fund | INF879O01019      Avg NAV: 50.00 | Curt NAV: 60.00 | NAV as on 01-12-2026",
                      f"      Amt inv: ₹{units * 50:,.2f} | Curt val: ₹{units * 60:,.2f}", f"   TEST CLIENT(PAN:ABCDE1234F)|{folio}",
                      "   Opening balance   01-01-2016   ₹0   0   0",
                      f" 1   SIP   19-08-2024   ₹{units * 50:,.0f}   50.00   {units:.3f}   {units:.3f}   500"]).encode()


def test_g19_upload_order_never_changes_the_report_and_same_scheme_folios_stay_apart(monkeypatch):
    from app.api import portfolio_review as pr_api
    from app.report.client_report import parse_files

    monkeypatch.setattr(pr_api, "build_analysis", lambda *a, **k: (None, None))
    a, b = ("a.txt", _stmt("111", 200)), ("b.txt", _stmt("222", 300))
    ab, ba = parse_files([a, b]), parse_files([b, a])
    key = lambda d: sorted((r["name"], r["folio"], r["invested"], r["value"]) for r in d["rows"])  # noqa: E731
    assert key(ab) == key(ba) and len(ab["rows"]) == 2 and ab["xirr"] == ba["xirr"]
    assert summarize(ab)["invested"] == summarize(ba)["invested"] == 25000.0


# ---- boss statement rules: ledger tie-outs, unknown types stop the run ----

_LEDGER = """Wealth India   Transaction Details
Account name(s) : Anil Kumar / Sunita Kumar
Folio Number : 1234567/89
Scheme Name : Test Flexi Cap Fund - Growth        NAV as on 01/12/2026 : 60.00
01/01/2024  New Investment - Online   10,000.00   0.00   0.00   0.00   50.00   200.000   200.000
01/06/2024  Redemption - Online   -3,000.00   0.00   0.00   0.00   60.00   -50.000   150.000
Current Unit Balance : 150.000
Current Market Value as on 01/12/2026 Rs. 9,000.00   Gain/Loss: Rs. 1,500.00
"""


def test_fundsindia_ledger_parses_signs_and_ties():
    from app.report import fi_ledger

    (h,) = fi_ledger.parse(_LEDGER)
    assert h["flows"] == [("2024-01-01", 10000.0), ("2024-06-01", -3000.0)] and h["units"] == 150.0 and h["value"] == 9000.0


@pytest.mark.parametrize("bad, msg", [
    (("150.000\n", "149.000\n"), "Closing units"), (("Redemption", "Mystery Fee"), "unclassified"), (("-50.000   150.000", "-50.000   140.000"), "Unit balance break")])
def test_fundsindia_ledger_breaks_stop_the_run(bad, msg):
    from app.report import fi_ledger

    with pytest.raises(ValueError, match=msg):
        fi_ledger.parse(_LEDGER.replace(*bad) if bad[0] != "150.000\n" else _LEDGER.replace("Balance : 150.000", "Balance : 149.000"))


def test_proaffluence_unknown_type_unit_break_and_late_start_stop_the_run(monkeypatch):
    from app.api import portfolio_review as pr_api
    from app.report.client_report import parse_files

    monkeypatch.setattr(pr_api, "build_analysis", lambda *a, **k: (None, None))
    ok = " 1   SIP   19-08-2024   ₹10,000   50.00   200.000   200.000   500"
    late = _txt([ok]).replace("₹0   0   0".encode(), "₹0   0   5".encode())
    for raw, msg in ((_txt([ok.replace("SIP ", "Mystery")]), "unclassified"), (_txt([ok.replace("200.000   500", "100.000   500")]), "Unit balance break"), (late, "starts too late")):
        d = parse_files([("a.txt", raw)])  # a failed file is rejected with its error and contributes no rows
        assert d["rows"] == [] and msg in d["file_results"][0]["error"]


def test_g2_allows_paise_rounding_across_many_flows_but_not_a_real_gap():
    many = [["2024-01-%02d" % (i + 1), 333.33] for i in range(30)]  # 30 flows printed to paise, header total rounded differently
    assert check_gates({**_small(), "rows": [_row(flows=many, invested=9999.9 + 0.1 - 0.12)]}) == []
    assert [f["gate"] for f in check_gates({**_small(), "rows": [_row(flows=many, invested=9999.9 + 5)]})] == ["G2"]


def test_live_nav_date_is_the_latest_date_not_the_text_maximum():
    from app.report.portfolio_review import summarize_review

    h = lambda c: {"code": c, "name": c, "value": 100.0, "invested": 90.0, "flows": [], "typ": ""}  # noqa: E731
    live = {"1": {"nav_date": "25-Apr-2017", "cat": "large_cap"}, "2": {"nav_date": "04-Nov-2026", "cat": "large_cap"}}
    s = summarize_review({"client": {"name": "T", "date": "02 Dec 2026"}, "holdings": [h("1"), h("2")], "compare": {}}, live)
    assert s["nav_date"] == "04-Nov-2026"  # text max would pick 25-Apr-2017


def test_real_fundsindia_ledger_sample_if_present():
    """Methodology test value: 846 rows, 78 holdings, since-inception XIRR 8.11%. Needs the real file in XIRR_SAMPLES (git-ignored)."""
    import os
    from pathlib import Path

    from app.report.client_report import parse_files

    f = next(iter(Path(os.environ.get("XIRR_SAMPLES", "/nonexistent")).glob("*All-Investors*.pdf")), None)
    if not f:
        pytest.skip("set XIRR_SAMPLES to a folder with the FundsIndia ledger sample")
    d = parse_files([(f.name, f.read_bytes())])
    from app.api.client_report import Report

    Report(**{k: d[k] for k in d if k in Report.model_fields})  # the preview/PDF API round-trip rejected net-negative invested rows
    assert d["file_results"][0]["flows"] == 846 and len(d["rows"]) == 78 and d["xirr"] == pytest.approx(8.11, abs=0.02) and check_gates(d) == []


def test_api_accepts_negative_net_invested_for_a_redeemed_profit_row():
    from app.api.client_report import Report

    r = Report(client={"name": "A", "date": "1 Jan 2026"}, rows=[{"name": "X", "invested": -126737.25, "value": 0}]).model_dump()
    assert r["rows"][0]["invested"] == -126737.25  # redemptions above cost make net investment negative


def test_fundsindia_ledger_checks_switch_legs_and_grand_total():
    from app.report import fi_ledger

    sw = _LEDGER.replace("Redemption - Online   -3,000.00", "Switch Out - Online   -3,000.00")
    with pytest.raises(ValueError, match="Switch in"):
        fi_ledger.parse(sw.replace("New Investment - Online", "Switch In - Online").replace("10,000.00", "9,000.00"))
    with pytest.raises(ValueError, match="Grand Total"):
        fi_ledger.parse(_LEDGER + "Grand Total : 9,500.00\n")
    assert fi_ledger.parse(_LEDGER + "Grand Total : 9,000.50\n")


def test_g17_two_files_disagreeing_on_one_scheme_block_the_report(monkeypatch):
    from app.api import portfolio_review as pr_api
    from app.report.client_report import parse_files

    monkeypatch.setattr(pr_api, "build_analysis", lambda *a, **k: (None, None))
    a = ("a.txt", _stmt("111", 200))
    b = ("b.txt", _stmt("111", 200).replace(b"Curt val: \xe2\x82\xb912,000.00", b"Curt val: \xe2\x82\xb913,000.00"))
    same, clash = parse_files([a, a]), parse_files([a, b])
    assert check_gates(same) == [] and len(same["rows"]) == 1
    assert [f["gate"] for f in check_gates(clash)] == ["G17"] and len(clash["rows"]) == 1


def test_prudent_rows_are_units_held_and_the_footnote_prints_on_holdings():
    d = {**_small(sections=["holdings"])}
    d["rows"] = [dict(d["rows"][0], basis="units_held")]
    txt = "\n".join(_pdf_pages(build_client_report(d))).replace("\n", " ")
    assert "Includes Prudent holdings calculated on units currently held" in txt
    assert "Includes Prudent" not in "\n".join(_pdf_pages(build_client_report(_small(sections=["holdings"]))))


def test_share_isin_is_direct_equity_and_never_gets_a_scheme_code(monkeypatch):
    stock = _row(name="Reliance Industries", isin="INE002A01018", code="122640", flows=[["2024-01-10", 1000.0]])
    d = {"client": {"name": "T", "date": "02 Dec 2026"}, "rows": [stock]}
    enrich_and_compute_matrices(d)
    r = d["rows"][0]
    assert r["asset_class"] == "Direct Equity" and not r.get("code") and r["category"] == "Direct Equity"


@pytest.mark.parametrize("name, cat, label", [
    ("Mirae Asset Large Cap Fund - Regular Plan - Growth", "large_cap", "Nifty 100 TRI"),
    ("Aditya Birla Sun Life Banking and Financial Services Fund - Growth", "sectoral_thematic", "Nifty Financial Services TRI"),
    ("ICICI Prudential Banking & Financial Services Fund - Growth", "sectoral_thematic", "Nifty Financial Services TRI"),
    ("UTI Nifty 50 Index Fund - Growth", "index_equity", "Nifty 50"),
])
def test_official_benchmark_labels(name, cat, label):
    from app.api.portfolio_review import _infer_benchmark

    assert _infer_benchmark(cat, name)[1] == label


@pytest.mark.parametrize("name", ["HDFC Liquid Fund - Growth", "Kotak Banking and PSU Debt Fund - Growth"])
def test_debt_and_liquid_funds_have_no_equity_benchmark(name):
    from app.api.portfolio_review import _infer_benchmark

    assert _infer_benchmark("debt", name) is None  # shown as n/a, never "0 of 4"


def test_fully_redeemed_scheme_table():
    from app.report.design_pdf import exited_rows

    rows = [{"name": "Old Fund", "folio": "1", "value": 0, "flows": [("2022-01-01", 1000.0), ("2023-01-01", -1210.0)]},
            {"name": "Held Fund", "folio": "2", "value": 500, "flows": [("2022-01-01", 400.0)]},
            {"name": "Undated", "folio": "3", "value": 0, "flows": []}]
    ex = exited_rows(rows, "2026-12-01")
    assert [e["name"] for e in ex] == ["Old Fund"] and ex[0]["gain"] == 210.0 and abs(ex[0]["xirr"] - 0.21) < 0.001


def test_pms_strategy_factsheet_is_not_a_holding(monkeypatch):
    """A manager's TWRR factsheet has no client account: it must become a factsheet, never a junk mutual-fund row."""
    from app.report.client_report import parse_files

    text = "\n".join([
        "Sample Growth Approach (PMS Strategy)   Details as of October 31, 2026",
        "Benchmark   BSE 500 TRI",
        "Strategy Performance",
        "Period  1 Month 3 Months 6 Months 1 Year 2 Years 3 Years 4 Years 5 Years SI",
        "Sample Growth    -8.62%   -7.47%   -4.00%   -6.61%   -4.62%   9.31%   17.04%   11.98%   23.43%",
        "BSE 500 TRI    -0.87%   -6.49%   -2.95%   -7.15%   -1.11%   9.94%   9.87%   8.65%   15.50%",
        "The performance is based on TWRR as on October 31, 2026. Inception Date is August 26, 2020.",
    ])
    monkeypatch.setattr("app.report.client_report.extract_text", lambda n, b: text)
    d = parse_files([("f.pdf", b"")])
    items = {i["label"]: i["value"] for i in d["factsheets"][0]["items"]}
    assert d["rows"] == [] and "Since inception 23.43%" in items["Strategy returns (TWRR)"] and items["Benchmark"] == "BSE 500 TRI"


def test_xirr_scope_survives_report_round_trip():
    from app.api.client_report import Report

    assert "xirr_scope" in Report.model_fields


def test_fundsindia_ledger_fifo_cost_must_match_printed_gain():
    from app.report import fi_ledger

    with pytest.raises(ValueError, match="FIFO cost"):
        fi_ledger.parse(_LEDGER.replace("Rs. 1,500.00", "Rs. 2,000.00"))  # 9,000 less FIFO cost 7,500 is 1,500
    idcw = _LEDGER.replace("Growth", "IDCW").replace("Rs. 1,500.00", "Rs. 2,000.00")
    assert fi_ledger.parse(idcw)  # an IDCW gain includes payouts: not tied by FIFO


def test_scheme_master_gives_official_benchmark_by_amfi_code():
    from app.backoffice import mf_reference

    mf_reference.ensure_loaded()
    conn = mf_reference._conn()
    try:
        code, bm = conn.execute(f'SELECT amfi_scheme_code, benchmark_index_tri FROM "{mf_reference._tname("scheme_master")}" WHERE benchmark_index_tri != \'\' LIMIT 1').fetchone()
    finally:
        conn.close()
    assert mf_reference.scheme_master(code)["benchmark_index_tri"] == bm and mf_reference.scheme_master("0") is None
