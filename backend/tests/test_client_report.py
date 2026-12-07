import io
import re
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from app.api import portfolio_review as pr_api
from app.report.client_report import DEFAULT_SECTIONS, build_client_report, enrich_and_compute_matrices, ind, parse_files, summarize
from app.report.gates import GateFailure

ROWS = ("Bandhan Nifty 50 Index Fund-  2696308/03   3,52,103.35   3,52,103.35   0.00   0.00   16,250.46   49.07   7,97,440.90   1.94%   126.48%   14.31%\n"
        "  Reg(G)\n")

FRAME = pd.DataFrame([
    {"code": "122640", "name": "PPFAS Flexi Cap Fund - Regular Plan - Growth", "plan": "Regular", "cat": "flexi_cap", "cat_label": "Flexi Cap",
     "nav_date": "04-Nov-2026", "cagr_3y": 18.2, "cap_up_3y": 105.0, "cap_down_3y": 68.0, "cap_ratio_3y": 1.54,
     "max_dd_3y": -11.2, "max_dd_all": -31.3, "history_years": 13.4, "fh_score": 82.5, "fh_signal": "Buy",
     "fh_signal_reasons": ["Strong risk-adjusted return"], "is_fh_recommended": True, "quality": "ok"},
    {"code": "108466", "name": "Bandhan Nifty 50 Index Fund - Regular Plan - Growth", "plan": "Regular", "cat": "large_cap", "cat_label": "Large Cap",
     "nav_date": "04-Nov-2026", "cagr_3y": 14.3, "cap_up_3y": 99.0, "cap_down_3y": 100.0, "cap_ratio_3y": 0.99,
     "max_dd_3y": -13.5, "max_dd_all": -38.1, "history_years": 15.0, "fh_score": 68.0, "fh_signal": "Hold",
     "fh_signal_reasons": ["Tracks Nifty 50"], "is_fh_recommended": False, "quality": "ok"},
])


def _mock_fh(monkeypatch):
    idx_dates = pd.to_datetime(["2018-12-31", "2019-01-31", "2020-01-31", "2024-06-30", "2026-10-31", "2026-11-30"])
    idx_nav = pd.Series([100.0, 102.0, 115.0, 180.0, 230.0, 240.0], index=idx_dates)
    pr_api._LOOKUPS_CACHE = None
    monkeypatch.setattr(pr_api, "_frame", lambda: FRAME)
    monkeypatch.setattr(pr_api, "_nav", lambda c: idx_nav)


def test_ind_grouping():
    assert ind(32364866.08) == "3,23,64,866.08" and ind(-2.14) == "-2.14" and ind(999.5, 0) == "1,000"


def test_statement_text_parses_and_pdf_builds_with_matrices_and_google_sans(monkeypatch):
    _mock_fh(monkeypatch)
    text = "Portfolio Valuation Report - Folio Wise   Fund Horizon\nA B Test   ARN: 345439  |  Phone: 9920406408\n23 Oct 2026\n1   " + ROWS + \
        "Grand Total   3,52,103.35   3,52,103.35   0.00   0.00   7,97,440.90   100.00%   126.48%   14.31%\n"
    monkeypatch.setattr("app.report.client_report.extract_text", lambda n, b: text)
    d = parse_files([("s.pdf", b"")])
    r = d["rows"][0]
    assert (r["name"], r["folio"], r["value"], d["xirr"], d["client"]["name"]) == ("Bandhan Nifty 50 Index Fund- Reg(G)", "2696308/03", 797440.9, 14.31, "A B Test")
    assert r["period"] and d["client"]["timeframe"]
    assert d["matrices"]["asset_allocation"] and d["matrices"]["category_allocation"]
    assert d["matrices"]["compare"] and d["matrices"]["risk_matrix"]
    assert summarize(d)["gain"] == 797440.9 - 352103.35
    pdf = build_client_report(d)
    assert pdf.startswith(b"%PDF")
    fonts = {m.decode() for m in re.findall(rb"/BaseFont\s*/(?:[A-Z]{6}\+)?([A-Za-z0-9_-]+)", pdf)}
    assert fonts and all(f.startswith("GoogleSans") for f in fonts), fonts


def test_universal_client_report_parses_mf_txn_spreadsheet_pms_and_direct_equity(monkeypatch):
    from pypdf import PdfReader

    _mock_fh(monkeypatch)
    txn_txt = "\n".join([
        "ProAffluence Associates Private Limited",
        "Report as on: 04-Nov-2026",
        "PPFAS Flexi Cap Fund - Regular Plan - Growth | INF879O01019      Avg NAV: 50.00 | Curt NAV: 80.00 | NAV as on 04-11-2026",
        "      Amt inv: ₹1,00,000.00 | Curt val: ₹1,85,000.00",
        "   ADITYA PARCHURE(PAN:ABCDE1234F)|70414596465",
        "   Opening balance   01-01-2016   ₹0   0   0",
        " 1   SIP   10-01-2019   ₹50,000   40.00   1250.000   1250.000   2855",
        " 2   SIP   10-01-2020   ₹50,000   50.00   1000.000   2250.000   2490",
    ]).encode("utf-8")

    csv_bytes = (
        "Scheme Code,Folio,Invested Amount,Current Value,First Month,Last Month,Instalments\n"
        "108466,2696308/03,200000,310000,2022-01,2026-10,58\n"
    ).encode("utf-8")

    pms_txt = "\n".join([
        "Stallion Asset Private Limited",
        "As of 31/10/2026",
        "Account: 100381 - ADITYA PARCHURE",
        "Strategy: Stallion Core Fund",
        "Inception Date: 15/04/2021",
        "Contribution 25,00,000",
        "Withdrawals 0",
        "Profit/Loss 12,50,000",
        "Portfolio Value(31/10/2026) 37,50,000",
        "Performance",
        "1M 3M 1Y Since Inception",
        "Portfolio 2.1% 6.4% 24.5% 21.8%",
    ]).encode("utf-8")

    d = parse_files([("txn.txt", txn_txt), ("extra.csv", csv_bytes), ("stallion_pms.txt", pms_txt)])
    assert d["client"]["name"] == "Aditya Parchure"
    assert d["client"]["date"] == "04 Nov 2026"
    assert d["client"]["inception"] == "10 Jan 2019"
    assert "10 Jan 2019 to 04 Nov 2026" in d["client"]["timeframe"]
    assert d["xirr"] is not None and d["xirr_scope"] == "excluding PMS"  # MF and PMS are never pooled in one XIRR
    assert len(d["rows"]) == 3
    classes = {r["asset_class"] for r in d["rows"]}
    assert classes == {"Mutual Fund", "PMS"}
    assert len(d["matrices"]["asset_allocation"]) == 2
    assert d["matrices"]["compare"] is not None
    assert len(d["matrices"]["compare"]["matrix_rows"]) == 2
    assert len(d["factsheets"]) == 1

    pdf = build_client_report({**d, "sections": list(DEFAULT_SECTIONS)})  # legacy full order: the default is now the step 10 order
    txt = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf)).pages)
    for expected in (
        "valuation report",
        "Aditya Parchure",
        "Portfolio overview",
        "Consolidated holdings",
        "Asset allocation",
        "Benchmark comparison",
        "Quality & risk metrics",
        "Stress tests & observations",
        "Stallion Core Fund",
    ):
        assert expected in txt
    fonts = {m.decode() for m in re.findall(rb"/BaseFont\s*/(?:[A-Z]{6}\+)?([A-Za-z0-9_-]+)", pdf)}
    assert fonts and all(f.startswith("GoogleSans") for f in fonts), fonts


def test_edit_and_recompute_matrices(monkeypatch):
    _mock_fh(monkeypatch)
    d = {
        "client": {"name": "Rohan Sharma", "date": "12 Nov 2026", "arn": "345439", "phone": "9876543210"},
        "xirr": None,
        "rows": [{
            "name": "PPFAS Flexi Cap Fund", "folio": "12345/01", "invested": 100000.0, "investments": 100000.0,
            "div_reinv": 0.0, "div_payout": 0.0, "units": 1000.0, "nav": 165.0, "value": 165000.0,
            "ann_ret": 0.0, "weight": 100.0, "abs_ret": 65.0, "from_date": "2023-05-10",
        }],
        "factsheets": [],
    }
    summarize(d)
    enrich_and_compute_matrices(d)
    assert d["xirr"] is not None and d["xirr"] > 14.0
    assert d["rows"][0]["ann_ret"] > 14.0
    assert "May-23" in d["rows"][0]["period"]


def test_sample_pdf_if_present(monkeypatch):
    _mock_fh(monkeypatch)
    f = Path("/Users/debabrata/Downloads/portfolio-valuation_1078116_FOLIO_WISE_20261023.pdf")
    if f.exists():
        assert len(parse_files([(f.name, f.read_bytes())])["rows"]) == 22


def test_transaction_wise_totals_follow_provider_banner(monkeypatch):
    """FundsIndia banner (Invested, XIRR) is the source of truth even when its scheme Sub Totals sum differently."""
    _mock_fh(monkeypatch)
    f = Path("/Users/debabrata/Downloads/portfolio-valuation_1160870_TRANSACTION_WISE_20261127.pdf")
    if f.exists():
        d = parse_files([(f.name, f.read_bytes())])
        t = summarize(d)
        assert (round(t["invested"], 2), round(t["value"], 2), round(t["gain"], 2)) == (13074806.89, 16896566.76, 3821759.87)
        d["rows"][0]["invested"] += 100  # a row edit still flows into the total
        assert round(summarize(d)["invested"], 2) == 13074906.89
        d["rows"][0]["invested"] -= 100
        assert d["matrices"]["fy"]["since"]["MF"] == d["xirr"] == 10.5


def test_prudent_client_wise_pdf_reads_without_ocr(monkeypatch):
    """Prudent CAS 'Client Wise Valuation Report' (text PDF) parses to scheme rows with flows and the family headline."""
    _mock_fh(monkeypatch)
    f = Path("/Users/debabrata/Downloads/Prudent.pdf")
    if f.exists():
        d = parse_files([(f.name, f.read_bytes())])
        assert d["file_results"][0]["error"] is None and len(d["rows"]) == 35 and d["xirr"] == 10.73
        t = summarize(d)
        assert (round(t["invested"], 2), round(t["value"], 2)) == (9420001.0, 9991945.52)
        assert sum(len(r["flows"]) for r in d["rows"]) == 222
        assert {"2026-11-27", "2026-11-30"} <= {r["nav_date"] for r in d["rows"]}  # per-scheme NAV date kept (2-digit year in the source)
        from app.report import client_report as cr
        monkeypatch.setattr(cr, "extract_text", lambda *_: "")  # server without a usable text_direct and without OCR installed
        monkeypatch.setattr(cr, "render_pages", lambda *_a, **_k: (_ for _ in ()).throw(ValueError("OCR engine not installed")))
        assert len(parse_files([(f.name, f.read_bytes())])["rows"]) == 35


PMS_TXT = ("Stallion Asset Private Limited\nAs of 15/11/2026\nStrategy:  CORE\nAccount:  1 - NITHYA KARTHIK - X\nInception Date:  01/07/2026\n"
           "Portfolio Summary\nSince 01/07/2026 Amount(INR)\nContribution\nWithdrawal\nProfit/Loss\nPortfolio Value(15/11/2026)\n"
           "18,851,630\n0\n1,356,878\n20,208,508\nPerformance(IRR)\n 1m 3m 1y Since\n 01/07/26\n Portfolio 4.31% 8.84% - 12.29%\n BSE 500 TRI 9.49% 6.67% - 9.54%\n")


def test_pms_provider_irr_survives_dash_placeholder_columns():
    """'-' for a period not yet run must not drop the row: Stallion's IRR is 12.29%, not profit / contribution (7.20%)."""
    from app.report.statements import parse_pms

    assert parse_pms(PMS_TXT)["grand_total"]["xirr"] == 12.29


def test_proaffluence_scheme_line_with_two_isins_is_not_dropped():
    from app.api.portfolio_review import _TX_SCHEME

    ln = "Edelweiss Focused Fund - Regular Plan - Growth | INF754K01OL0, INF754K01OL0    Avg NAV: 16.8438 | Curt NAV: 17.4930 | NAV as on 30-11-2026"
    m = _TX_SCHEME.match(ln)
    assert m and m["name"].startswith("Edelweiss") and m["ndate"] == "30-11-2026"


def test_partial_dated_flows_leave_undated_holdings_out_of_portfolio_xirr(monkeypatch):
    """One dated holding next to an undated one: XIRR covers the dated one only and the warning says so (no guessed purchase date)."""
    _mock_fh(monkeypatch)
    d = parse_files([("a.csv", b"Scheme Code,Folio,Invested Amount,Current Value\n108466,1/1,100000,130000\n122640,2/2,100000,120000\n")])
    d["rows"][0]["flows"] = [["2023-01-10", 50000.0], ["2024-01-10", 50000.0]]
    d["xirr"] = None
    summarize(d); enrich_and_compute_matrices(d)
    assert d["xirr"] is not None and any("left out rather than" in w for w in d["warnings"])


def test_pms_accounts_table_has_a_total_row(monkeypatch):
    from pypdf import PdfReader

    _mock_fh(monkeypatch)
    other = PMS_TXT.replace("Stallion Asset Private Limited", "Buoyant Capital Private Limited").replace("1 - NITHYA", "2 - NITHYA")
    d = parse_files([("a.txt", PMS_TXT.encode()), ("b.txt", other.encode())])
    pdf = build_client_report(d)
    txt = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf)).pages)
    assert "Total PMS" in txt and "2 account(s)" in txt


def test_year_values_filled_for_holding_without_transactions_or_nav_history():
    """Folio-wise holding (no dated transactions, no NAV history): FY cells are estimated from the provider XIRR, not left empty."""
    from app.report.fy_matrix import fy_matrix

    def no_nav(_code):
        raise KeyError

    rows = [{"name": "Some Fund", "folio": "1", "invested": 100000.0, "value": 150000.0, "ann_ret": 12.0, "from_date": "2021-04-15", "asset_class": "Mutual Fund",
             "flows": [], "units": 100.0}]
    import pandas as pd

    late = pd.Series([10.0, 11.0], index=pd.to_datetime(["2024-01-01", "2026-01-01"]))  # NAV history that starts after the early year-ends
    rows[0]["code"] = "1"
    m = fy_matrix({"client": {"date": "30 Nov 2026"}, "rows": rows, "xirr": None}, lambda _c: late)
    assert m["years"][0]["value"], "year-end before the NAV history starts must still be estimated"
    m = fy_matrix({"client": {"date": "30 Nov 2026"}, "rows": rows, "xirr": None}, no_nav)
    vals = {y["fy"]: y["value"] for y in m["years"]}
    assert vals["FY 2021-22"] and vals["FY 2025-26"] and vals["FY 2021-22"] < vals["FY 2025-26"] and m["est"] == ["Some Fund"]


def test_net_investment_is_reconciled_to_invested_amount(monkeypatch):
    """Net Investment (purchases - redemptions) differs from Invested (cost of units held): the report must show purchases, withdrawals and the gap."""
    from pypdf import PdfReader

    _mock_fh(monkeypatch)
    txt = "\n".join([
        "ProAffluence Associates Private Limited", "Report as on: 04-Nov-2026",
        "PPFAS Flexi Cap Fund - Regular Plan - Growth | INF879O01019      Avg NAV: 50.00 | Curt NAV: 80.00 | NAV as on 04-11-2026",
        "      Amt inv: ₹80,000.00 | Curt val: ₹1,85,000.00", "   ADITYA PARCHURE(PAN:ABCDE1234F)|70414596465",
        "   Opening balance   01-01-2016   ₹0   0   0",
        " 1   SIP   10-01-2019   ₹50,000   40.00   1250.000   1250.000   2855",
        " 2   SIP   10-01-2020   ₹50,000   50.00   1000.000   2250.000   2490",
        " 3   Redemption   10-01-2021   ₹20,000   60.00   333.333   1916.667   1760",
    ]).encode("utf-8")
    d = parse_files([("txn.txt", txt)])
    summarize(d); enrich_and_compute_matrices(d)
    fy = d["matrices"]["fy"]
    assert round(fy["net_new"]) == 80000 and sum(y["sold"] or 0 for y in fy["years"]) == 20000 and sum(y["bought"] or 0 for y in fy["years"]) == 100000
    d["rows"][0]["invested"] = 100000.0  # cost of units still held differs from cash in - cash out
    summarize(d)
    out = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(build_client_report(d))).pages)
    assert "Net Investment vs Invested Amount" in out and "Withdrawals / redemptions" in out


def test_stress_many_files_rows_flows_and_attachments(monkeypatch):
    """20 mixed statements, 150 holdings with 5 years of monthly flows: parses, attaches every copy, stays Google Sans only."""
    import time

    from pypdf import PdfReader
    from reportlab.pdfgen import canvas

    _mock_fh(monkeypatch)
    files = []
    for i in range(18):
        csv = "Scheme Code,Folio,Invested Amount,Current Value,First Month,Last Month,Instalments\n" + "".join(
            f"{c},{i}{n}/0{n},{100000 + n * 1000},{150000 + n * 1700},2021-0{1 + n % 9},2026-10,{40 + n}\n" for n, c in enumerate(("108466", "122640") * 4))
        files.append((f"stmt{i}.csv", csv.encode()))
    buf = io.BytesIO(); c = canvas.Canvas(buf); c.drawString(72, 700, "Portfolio Valuation Report"); c.showPage(); c.showPage(); c.save()
    files += [("scan.pdf", buf.getvalue()), ("odd.png", b"not-an-image")]  # unreadable image must not break the build
    t0 = time.time()
    d = parse_files(files)
    assert len(d["rows"]) >= 100 and len(d["source_files"]) >= 18
    d["rows"] = d["rows"][:150]
    for r in d["rows"]:  # 5 years of monthly SIPs per holding
        r["flows"] = [[f"{2021 + m // 12}-{m % 12 + 1:02d}-10", 5000.0] for m in range(60)]
        r["invested"] = 300000.0  # invested must equal its dated flows (gate G2)
    summarize(d); enrich_and_compute_matrices(d)
    assert len(d["matrices"]["monthly_trend"]) <= 18 and d["matrices"]["charts"]
    pdf = build_client_report(d)
    pages = PdfReader(io.BytesIO(pdf)).pages
    txt = "\n".join(p.extract_text() or "" for p in pages)
    assert "Source statement" in txt and "Monthly category inflows" in txt and len(pages) > 20
    fonts = {m.decode() for m in re.findall(rb"/BaseFont\s*/(?:[A-Z]{6}\+)?([A-Za-z0-9_-]+)", pdf)}
    assert fonts and all(f.startswith("GoogleSans") for f in fonts), fonts
    d["attach_statements"] = False
    assert "Source statement" not in "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(build_client_report(d))).pages)
    assert time.time() - t0 < 120


def _nav_series(start="2018-01-31", end="2026-11-30"):
    idx = pd.date_range(start, end, freq="ME")
    return pd.Series([100 + 1.5 * i for i in range(len(idx))], index=idx), idx


def test_fy_summary_from_transaction_wise_statement_is_exact(monkeypatch):
    """Lots come from the running 'Balance Units'; FY value = units x month-end NAV at 31 Mar; XIRR checked against closed form."""
    _mock_fh(monkeypatch)
    nav, idx = _nav_series("2024-01-31")
    monkeypatch.setattr(pr_api, "_nav", lambda c: nav)
    text = "\n".join([
        "Portfolio Valuation Report - Transaction Wise", "Nithya Karthik", "11 Nov 2026", "Fund Horizon",
        "ARN: 345439  |  Phone: 9920406408", "AMFI Registered Mutual Fund Distributor",
        "INVESTED AMOUNT ₹1,50,000.00 CURRENT VALUE ₹2,68,600.00 UNREALISED GAIN / (LOSS) ₹1 ABSOLUTE RETURN 1.30% ANNUALISED RETURN (XIRR) 8.62%",
        "PPFAS Flexi Cap Fund-Reg(G) Unrealised Gain / (Loss): ₹1  |  Absolute Return: 15.77%  |  Annualised Return (XIRR): 6.19%",
        "1 F1 1,00,000.00 10-06-2024 0.00 100.00 1000.000 889 170.00 1,70,000.00 15.77% 6.19%",
        "2 F1 50,000.00 10-04-2025 0.00 125.00 1400.000 500 170.00 2,38,000.00 15.77% 6.19%",
        "3 F1 25,000.00 10-05-2026 0.00 138.89 1580.000 100 170.00 2,68,600.00 15.77% 6.19%",
        "Sub Total 1,75,000.00 1,580.00 2,68,600.00 53.49% 8.62%",
    ])
    monkeypatch.setattr("app.report.client_report.extract_text", lambda n, b: text)
    d = parse_files([("tx.pdf", b"")])
    fy = d["matrices"]["fy"]
    assert [y["fy"] for y in fy["years"]] == ["FY 2024-25", "FY 2025-26", "FY 2026-27"]
    assert [y["value"] for y in fy["years"]] == [121000, 194600, 268600]  # 1000 x 121, 1400 x 139, closing = statement value
    assert [y["new"] for y in fy["years"]] == [100000, 50000, 25000] and fy["net_new"] == 175000
    first = fy["years"][0]  # 294 days since the first purchase: a period return, never an annualised XIRR
    assert first["xirr"]["MF"] is None and first["period"]["days"] == 294 and first["period"]["return"] == 21.0 and first["xirr"]["PMS"] is None
    assert fy["years"][2]["alloc"]["EQUITY"] == 100.0 and sum(fy["years"][2]["alloc"].values()) == 100.0 and fy["exact"] is True
    last = fy["years"][2]["period"]  # Modified Dietz: the 25,000 bought on day 40 counts only for the rest of the period
    n = last["days"]
    assert last["method"] == "Modified Dietz" and last["return"] == round((268600 - 194600 - 25000) / (194600 + 25000 * (n - 40) / n) * 100, 2)
    from pypdf import PdfReader
    txt = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(build_client_report(d))).pages)
    for s in ("GROUP HEAD", "FAMILY / CATEGORY", "Financial-year valuation", "Value as on 31/03", "Net investment", "Annualised returns", "Asset Allocation Movement", "FY 2025-26", "1,94,600"):
        assert s in txt, s


def test_fy_summary_never_estimates_holdings_without_history():
    from app.report.fy_matrix import fy_matrix

    nav, _ = _nav_series()
    mf = {"asset_class": "Mutual Fund", "category": "Liquid Fund", "code": "1", "value": 120.0, "invested": 100.0, "units": 1.0,
          "flows": [["2023-06-10", 100.0], ["2024-05-10", -20.0]]}
    pms = {"asset_class": "PMS", "category": "PMS Strategy", "value": 500.0, "invested": 400.0, "from_date": "2022-04-05", "flows": []}
    fy = fy_matrix({"client": {"date": "11 Nov 2026"}, "xirr": 9.0, "rows": [mf, pms]}, lambda c: nav)
    assert fy["inception"] == "2022-04-05" and fy["years"][0]["fy"] == "FY 2022-23"
    assert all(y["xirr"]["PMS"] is None and y["xirr"]["STOCK"] is None for y in fy["years"])
    assert all(y["new"] is None for y in fy["years"][:-1])  # PMS has no dated flows, so new investments stay unavailable
    # the PMS holding cannot be valued at 31 Mar, so any portfolio figure for those years is the MF subtotal: marked §, never silent
    assert all(y["xirr"]["PORTFOLIO"] is None or "xirr.PORTFOLIO" in y["part"] for y in fy["years"][:-1])
    assert fy["years"][0]["value"] is None and fy["years"][-1]["value"] == 620  # last FY = statement values, earlier FYs not guessed
    assert fy["years"][2]["value"] is not None and "value" in fy["years"][2]["part"] and fy["years"][2]["gaps"]
    assert fy["years"][-1]["alloc"] is not None and (fy["years"][1]["alloc"] is None or "alloc" in fy["years"][1]["part"])
    assert fy["years"][2]["xirr"]["MF"] is not None  # MF-only column still computed; redemption counted as a negative new investment
    assert fy["years"][2]["xirr"]["MF"] == fy["years"][2]["xirr"]["MF"]


def test_fy_summary_stress_many_years_rows_and_pdf_layout(monkeypatch):
    from pypdf import PdfReader

    _mock_fh(monkeypatch)
    nav, _ = _nav_series("2010-01-31")
    monkeypatch.setattr(pr_api, "_nav", lambda c: nav)
    rows = []
    for i in range(150):
        fl = [[f"{2012 + m // 12}-{m % 12 + 1:02d}-10", 5000.0 + i] for m in range(0, 170, 3)]
        units = [[d, a / 100] for d, a in fl]
        rows.append({"name": f"Fund {i} Flexi Cap", "folio": str(i), "asset_class": "Mutual Fund", "category": "Debt" if i % 5 == 0 else "Flexi Cap", "code": "122640",
                     "invested": sum(a for _, a in fl), "investments": 0, "div_reinv": 0, "div_payout": 0, "units": sum(u for _, u in units), "nav": 170.0, "value": sum(u for _, u in units) * 200,
                     "weight": 0, "abs_ret": 0, "ann_ret": 0, "flows": fl, "lots": units})
    d = {"client": {"name": "Stress Client", "date": "11 Nov 2026", "arn": "345439", "phone": "9"}, "xirr": 12.3, "rows": rows, "factsheets": []}
    enrich_and_compute_matrices(d)
    fy = d["matrices"]["fy"]
    assert len(fy["years"]) == 16 and all(y["value"] is not None and y["alloc"] for y in fy["years"])
    assert all(abs(sum(y["alloc"].values()) - 100) < 0.05 for y in fy["years"])
    assert fy["years"][-1]["value"] == round(sum(r["value"] for r in rows))
    pdf = build_client_report(d)
    pages = PdfReader(io.BytesIO(pdf)).pages
    assert "FY 2011-12" in "\n".join(p.extract_text() or "" for p in pages)
    fonts = {m.decode() for m in re.findall(rb"/BaseFont\s*/(?:[A-Z]{6}\+)?([A-Za-z0-9_-]+)", pdf)}
    assert fonts and all(f.startswith("GoogleSans") for f in fonts), fonts


DASH = """Group Head Name : Shivanand Narsing Gulvady
Family Member Name : All
Category : All
Inception Date : 01-04-2018
From Period : 01-04-2018
To Period : 31-10-2026
SUMMARY :
Financial Year Value As on 31/03 New Investments XIRR
Since Inception 14.13
FY 2017-18 42855418 - -
FY 2018-19 30808399 -13562648 3.94
FY 2019-20 78088669 58415267 -24.22
Net Investment: 44852619
XIRR :
FINANCIAL YEAR Portfolio MF PMS STOCK
Since Inception 14.13 13.24 15.03 17.77
FY 2018-19 3.94 5.65 0.00 -100.00
FY 2019-20 -24.22 -23.82 0.00 -27.72
Asset Allocation Movement :
FINANCIAL YEAR DEBT EQUITY
FY 2018-19 36.33% 63.67%
FY 2019-20 54.87% 45.13%
"""


def test_provider_dashboard_is_parsed_exactly_flat_or_lined():
    from app.backoffice.valuation.layouts import dashboard

    a, b = dashboard([DASH]), dashboard([DASH.replace("\n", " ")])
    assert a["table"] == b["table"] and a["header"]["group_head"] == "Shivanand Narsing Gulvady"
    t = a["table"]
    assert t["2017-18"] == {"value": 42855418, "new": None, "xirr": None}
    assert t["2018-19"]["new"] == -13562648 and t["2019-20"]["by_class"] == {"portfolio": -24.22, "mf": -23.82, "pms": 0.0, "stock": -27.72}
    assert t["2019-20"]["alloc"] == {"debt": 54.87, "equity": 45.13} and a["since"] == {"portfolio": 14.13, "mf": 13.24, "pms": 15.03, "stock": 17.77}
    assert a["net_investment"] == 44852619


def test_dashboard_upload_fills_pms_and_stock_history_and_never_overrides_computed(monkeypatch):
    from pypdf import PdfReader

    _mock_fh(monkeypatch)
    nav, _ = _nav_series("2018-01-31")
    monkeypatch.setattr(pr_api, "_nav", lambda c: nav)
    only = parse_files([("fy.txt", DASH.encode())])
    assert only["rows"] == [] and only["dashboard"]["table"] and only["matrices"]["fy"]["years"][0]["fy"] == "FY 2017-18"
    assert only["client"]["name"] == "Shivanand Narsing Gulvady" and only["file_results"][0]["kind"] == "fy_dashboard"

    mf = {"name": "PPFAS Flexi Cap", "folio": "1", "asset_class": "Mutual Fund", "category": "Flexi Cap", "code": "122640", "invested": 100000, "investments": 0, "div_reinv": 0, "div_payout": 0,
          "units": 1000.0, "nav": 200.0, "value": 200000.0, "weight": 0, "abs_ret": 0, "ann_ret": 0, "flows": [["2018-06-10", 100000.0]], "lots": [["2018-06-10", 1000.0]]}
    d = {"client": {"name": "S", "date": "31 Oct 2026", "arn": "1", "phone": "9"}, "xirr": 14.13, "rows": [mf], "factsheets": [], "dashboard": only["dashboard"]}
    enrich_and_compute_matrices(d)
    fy = d["matrices"]["fy"]
    y = {x["fy"]: x for x in fy["years"]}
    assert "FY 2017-18" in y and y["FY 2017-18"]["value"] == 42855418 and "value" in y["FY 2017-18"]["rep"]  # provider-only year kept
    assert y["FY 2019-20"]["xirr"]["PMS"] is None and y["FY 2019-20"]["xirr"]["STOCK"] == -27.72 and "xirr.STOCK" in y["FY 2019-20"]["rep"]  # PMS 0.00 = not held
    assert y["FY 2018-19"]["period"] and "xirr.MF" in y["FY 2018-19"]["rep"]  # part year: nothing is annualised, the provider's labelled figure is shown
    assert y["FY 2019-20"]["alloc"] == {"DEBT": 54.87, "EQUITY": 45.13, "OTHER": 0.0} or y["FY 2019-20"]["alloc"]["DEBT"] == 0.0
    assert fy["since"]["PMS"] == 15.03 and fy["since"]["STOCK"] == 17.77 and "PMS" in fy["since_rep"] and fy["reported"]
    txt = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(build_client_report(d))).pages)
    assert "†" in txt and "provider FY dashboard" in txt and "4,28,55,418" in txt


def test_pms_and_stock_rows_with_dated_history_are_computed_not_reported():
    from app.report.fy_matrix import fy_matrix

    nav, _ = _nav_series()
    pms = {"asset_class": "PMS", "category": "PMS Strategy", "value": 1500.0, "invested": 1000.0, "from_date": "2023-04-10",
           "flows": [["2023-04-10", 1000.0], ["2030-01-01", 500.0]], "fy_values": {"2024-03-31": 1100.0, "2025-03-31": 1300.0}}
    stock = {"asset_class": "Direct Equity", "category": "Direct Equity", "value": 700.0, "invested": 500.0, "flows": [["2024-05-01", 500.0]], "fy_values": {"2025-03-31": 600.0}}
    fy = fy_matrix({"client": {"date": "11 Nov 2026"}, "xirr": 11.0, "rows": [pms, stock]}, lambda c: nav)
    y = {x["fy"]: x for x in fy["years"]}
    assert [x["fy"] for x in fy["years"]][0] == "FY 2023-24" and y["FY 2023-24"]["value"] == 1100 and y["FY 2024-25"]["value"] == 1900
    assert y["FY 2023-24"]["xirr"]["PMS"] is None and y["FY 2023-24"]["period"]["return"] == 10.0  # 356 days: part year
    assert y["FY 2025-26"]["value"] is None and y["FY 2025-26"]["new"] == 0  # no 31 Mar 2026 value supplied: never guessed; the 2030 flow is ignored
    assert y["FY 2026-27"]["value"] == 2200 and y["FY 2024-25"]["xirr"]["STOCK"] is not None and not any(x["rep"] for x in fy["years"])


def test_statement_store_survives_restart_prunes_old_and_keeps_no_password(monkeypatch, tmp_path):
    import io
    import time

    from pypdf import PdfReader, PdfWriter

    from app.report import client_report as cr

    monkeypatch.setenv("FH_DB_PATH", str(tmp_path / "t.db"))
    w = PdfWriter(); w.add_blank_page(100, 100); w.encrypt("hunter2"); buf = io.BytesIO(); w.write(buf)
    fid = cr.store_statement_blob("pw.pdf", buf.getvalue(), "hunter2")
    name, data, pw = cr.load_statement_blob(fid)  # a fresh call = what a restarted worker sees
    assert name == "pw.pdf" and pw == "" and not PdfReader(io.BytesIO(data)).is_encrypted and b"hunter2" not in data
    old = cr.store_statement_blob("old.csv", b"old")
    later = time.time() + 7 * 3600
    monkeypatch.setattr(cr.time, "time", lambda: later)
    assert cr.load_statement_blob(old) is None and cr.load_statement_blob("zz") is None
    cr.store_statement_blob("new.csv", b"new")  # storing prunes the expired rows
    import sqlite3
    assert sqlite3.connect(tmp_path / "t.db").execute("SELECT COUNT(*) FROM client_report_files").fetchone()[0] == 1



def test_dashboard_xlsx_and_30_year_stress_pdf(monkeypatch):
    from pypdf import PdfReader

    _mock_fh(monkeypatch)
    nav, _ = _nav_series("1996-01-31")
    monkeypatch.setattr(pr_api, "_nav", lambda c: nav)
    yrs = range(1996, 2026)  # 30 FYs
    summ = "\n".join(f"FY {y}-{(y + 1) % 100:02d} {1000000 + 37 * i} {50000 - i} {10 + i % 7}.{i % 100:02d}" for i, y in enumerate(yrs))
    xirr = "\n".join(f"FY {y}-{(y + 1) % 100:02d} {10 + i % 7}.00 {9 + i % 5}.50 {'0.00' if i < 8 else '12.25'} {'-' if i % 9 == 0 else '-3.10'}" for i, y in enumerate(yrs))
    alloc = "\n".join(f"FY {y}-{(y + 1) % 100:02d} {i % 40}.00% {100 - i % 40}.00%" for i, y in enumerate(yrs))
    dash = f"Group Head Name : Big Family\nFamily Member Name : All\nCategory : All\nSUMMARY :\nSince Inception 12.00\n{summ}\nNet Investment: 5\nXIRR :\nSince Inception 12.00 11.00 15.00 17.00\n{xirr}\nAsset Allocation Movement :\n{alloc}\n"
    d0 = parse_files([("fy.csv", dash.encode())])
    assert len(d0["dashboard"]["table"]) == 30 and d0["dashboard"]["table"]["2025-26"]["by_class"]["pms"] == 12.25
    mf = {"name": "PPFAS Flexi Cap", "folio": "1", "asset_class": "Mutual Fund", "category": "Flexi Cap", "code": "122640", "invested": 100000, "investments": 0, "div_reinv": 0, "div_payout": 0,
          "units": 1000.0, "nav": 200.0, "value": 200000.0, "weight": 0, "abs_ret": 0, "ann_ret": 0, "flows": [["2020-06-10", 100000.0]], "lots": [["2020-06-10", 1000.0]]}
    d = {"client": {"name": "Big Family", "date": "31 Oct 2026", "arn": "1", "phone": "9"}, "xirr": 12.0, "rows": [mf], "factsheets": [], "dashboard": d0["dashboard"]}
    enrich_and_compute_matrices(d)
    assert len(d["matrices"]["fy"]["years"]) == 31
    pdf = build_client_report(d)
    txt = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf)).pages)
    assert "FY 1996-97" in txt and "FY 2025-26" in txt and "FY 2026-27" in txt and "†" in txt
    fonts = {m.decode() for m in re.findall(rb"/BaseFont\s*/(?:[A-Z]{6}\+)?([A-Za-z0-9_-]+)", pdf)}
    assert fonts and all(f.startswith("GoogleSans") for f in fonts), fonts


def test_api_report_model_round_trips_history_fields():
    from app.api.client_report import Report

    row = {"name": "X", "invested": 1, "value": 2, "lots": [["2020-01-01", 5.0]], "fy_values": {"2024-03-31": 3.0}}
    r = Report(client={"name": "A", "date": "1 Jan 2026"}, rows=[row], dashboard={"table": {"2024-25": {"value": 1}}}).model_dump()
    assert r["rows"][0]["lots"] == [["2020-01-01", 5.0]] and r["rows"][0]["fy_values"] == {"2024-03-31": 3.0} and r["dashboard"]["table"]


def test_sections_filter_drops_unticked_sections(monkeypatch):
    _mock_fh(monkeypatch)
    text = "Portfolio Valuation Report - Folio Wise   Fund Horizon\nA B Test   ARN: 345439  |  Phone: 9920406408\n23 Oct 2026\n1   " + ROWS + \
        "Grand Total   3,52,103.35   3,52,103.35   0.00   0.00   7,97,440.90   100.00%   126.48%   14.31%\n"
    monkeypatch.setattr("app.report.client_report.extract_text", lambda n, b: text)
    d = parse_files([("s.pdf", b"")])
    pages = lambda pdf: len(re.findall(rb"/Type\s*/Page\b", pdf))  # noqa: E731
    full, none, one = build_client_report(dict(d)), build_client_report({**d, "sections": []}), build_client_report({**d, "sections": ["holdings"]})
    assert all(p.startswith(b"%PDF") for p in (full, none, one))
    assert len(full) > len(one) > len(none) and pages(full) >= pages(one) >= pages(none) >= 1
    keys = ["kpi", "holdings", "alloc", "charts", "fy", "heatmap", "cashflow", "benchmark", "risk", "stress", "factsheets", "notes", "annex"]
    for k in keys:  # every section alone builds; two at once too (stress: rapid tick/untick)
        assert build_client_report({**d, "sections": [k]}).startswith(b"%PDF")
    assert build_client_report({**d, "sections": keys[::2]}).startswith(b"%PDF") and build_client_report({**d, "sections": ["bogus"]}).startswith(b"%PDF")


def test_no_forced_page_breaks_and_repeat_builds_are_fast(monkeypatch):
    import inspect
    import time

    import app.report.client_report as cr

    assert "PageBreak()" not in inspect.getsource(cr.build_client_report)  # content flows; no forced breaks
    _mock_fh(monkeypatch)
    text = "Portfolio Valuation Report - Folio Wise   Fund Horizon\nA B Test   ARN: 345439  |  Phone: 9920406408\n23 Oct 2026\n1   " + ROWS + \
        "Grand Total   3,52,103.35   3,52,103.35   0.00   0.00   7,97,440.90   100.00%   126.48%   14.31%\n"
    monkeypatch.setattr("app.report.client_report.extract_text", lambda n, b: text)
    d = parse_files([("s.pdf", b"")])
    build_client_report(dict(d))
    t = time.perf_counter()
    for _ in range(20):
        build_client_report(dict(d))
    assert (time.perf_counter() - t) / 20 < 0.5  # warm rebuild: well under half a second


# ---------- sections order / years / PMS provider / withdrawals / gaps / blank pages ----------

STALLION = """Stallion Asset Private Limited
As of 11/10/2026
Strategy: STALLION CORE FUND
Account: 100537 - BATUL ABBAS DALAL - SACF573
Inception Date: 09/11/2021
Portfolio Summary
Since 09/11/2021 Amount(INR)
Contribution
Withdrawal
Profit/Loss
Portfolio Value(11/10/2026)
11,033,696
2,353
11,240,392
22,271,735
Performance(IRR)
1m 3m 1y Since
09/11/21
Portfolio -2.38% 7.25% 15.74% 27.14%
BSE 500 TRI -4.41% -6.10% -7.11% 7.77%
"""


def _pdf_text(pdf: bytes) -> list[str]:
    from pypdf import PdfReader

    return [p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf)).pages]


def _pms_report(monkeypatch, text=STALLION):
    _mock_fh(monkeypatch)
    monkeypatch.setattr("app.report.client_report.extract_text", lambda n, b: text)
    return parse_files([("pms.pdf", b"")])


def test_stacked_pms_pdf_maps_contribution_withdrawal_value_and_provider_from_input(monkeypatch):
    d = _pms_report(monkeypatch)
    r = d["rows"][0]
    assert (r["invested"], r["div_payout"], r["value"], r["to_date"], r["from_date"]) == (11033696.0, 2353.0, 22271735.0, "2026-10-11", "2021-11-09")
    assert r["provider"] == "Stallion Asset Private Limited" and r["fy_values"] == {"2026-10-11": 22271735.0} and r["ann_ret"] == 27.14
    txt = "\n".join(_pdf_text(build_client_report({**d, "sections": ["pms"]})))
    assert "Stallion Asset Private Limited" in txt and "1,10,33,696" in txt and "2,22,71,735" in txt and "11 OCT 2026" in txt
    other = _pms_report(monkeypatch, STALLION.replace("Stallion Asset Private Limited", "Boiant Capital Pvt Ltd"))
    t2 = "\n".join(_pdf_text(build_client_report({**other, "sections": ["pms"]})))
    assert "Boiant Capital Pvt Ltd" in t2 and "Stallion" not in t2


def test_sections_render_in_the_chosen_order_and_only_those(monkeypatch):
    d = _pms_report(monkeypatch)
    pos = lambda secs, s: "\n".join(_pdf_text(build_client_report({**d, "sections": secs}))).find(s)  # noqa: E731
    a = "\n".join(_pdf_text(build_client_report({**d, "sections": ["notes", "holdings", "summary"]})))
    assert 0 <= a.find("Important reporting context") and a.find("PMS strategy & disclosures") < a.find("Consolidated holdings") < a.find("Portfolio overview")
    assert pos(["holdings"], "PMS strategy & disclosures") == -1 and pos(["holdings"], "Important reporting context") == -1 and pos(["summary"], "Consolidated holdings") == -1
    assert pos(["holdings"], "PROVIDER IRR") == -1


def test_transaction_report_shows_only_chosen_years_with_context_and_keeps_1994(monkeypatch):
    _mock_fh(monkeypatch)
    fl = [["1994-06-10", 50000.0], ["2021-04-05", 10000.0], ["2025-05-05", 20000.0], ["2026-05-05", -5000.0]]
    row = {"name": "Old Fund", "folio": "9", "asset_class": "Mutual Fund", "category": "Flexi Cap", "code": "122640", "invested": 80000.0, "value": 150000.0,
           "units": 10.0, "nav": 15000.0, "flows": fl}
    d = {"client": {"name": "T", "date": "11 Nov 2026", "arn": "345439"}, "xirr": None, "rows": [row], "factsheets": []}
    from app.api.client_report import Report

    assert Report(**d).model_dump()["rows"][0]["flows"][0] == ["1994-06-10", 50000.0]  # old history survives the API model
    big = {**row, "flows": [["1994-01-10", 1.0]] * 3000}
    assert len(Report(**{**d, "rows": [big]}).rows[0].flows) == 3000  # not rejected by the old 1200 cap
    d = Report(**d).model_dump()
    enrich_and_compute_matrices(d)
    assert d["matrices"]["fy"]["years"][0]["fy"] == "FY 1994-95"
    txt = "\n".join(_pdf_text(build_client_report({**d, "sections": ["transactions"], "txn_years": ["2025-26"]})))
    assert "FY 2025-26" in txt and "05-05-2025" in txt and "10-06-1994" not in txt and "05-05-2026" not in txt
    assert "Not shown (outside the selected years): 3 transactions" in txt and "FY 1994-95 to 2026-27" in txt
    allv = "\n".join(_pdf_text(build_client_report({**d, "sections": ["transactions"]})))
    assert "10-06-1994" in allv and "All years" in allv
    assert "cost of units still held" in allv and "DOES NOT RECONCILE" not in allv


def test_transaction_report_flags_a_folio_that_does_not_reconcile(monkeypatch):
    _mock_fh(monkeypatch)
    row = {"name": "F", "folio": "1", "asset_class": "Mutual Fund", "invested": 99999.0, "value": 1.0, "flows": [["2024-01-10", 1000.0]]}
    from app.api.client_report import Report

    d = Report(client={"name": "T", "date": "11 Nov 2026"}, rows=[row]).model_dump()
    enrich_and_compute_matrices(d)
    with pytest.raises(GateFailure, match="G2"):  # invested 99,999 vs dated flows 1,000: no PDF
        build_client_report({**d, "sections": ["transactions"]})


def test_withdrawals_are_in_row_xirr(monkeypatch):
    _mock_fh(monkeypatch)
    row = {"name": "W", "folio": "1", "asset_class": "Mutual Fund", "invested": 100.0, "value": 80.0, "flows": [["2020-01-01", 100.0], ["2022-01-01", -50.0]]}
    d = {"client": {"name": "T", "date": "01 Jan 2024"}, "rows": [row]}
    enrich_and_compute_matrices(d)
    cfs = [(date(2020, 1, 1), -100.0), (date(2022, 1, 1), 50.0), (date(2024, 1, 1), 80.0)]
    f = lambda r: sum(a / (1 + r) ** ((dt - cfs[0][0]).days / 365) for dt, a in cfs)  # noqa: E731
    lo, hi = -0.9, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) > 0 else (lo, mid)
    assert abs(d["rows"][0]["ann_ret"] - mid * 100) < 0.05


def test_missing_fy_cells_are_listed_as_gaps_not_filled(monkeypatch):
    from app.report.fy_matrix import fy_matrix

    nav, _ = _nav_series()
    mf = {"name": "MF One", "asset_class": "Mutual Fund", "code": "1", "value": 120.0, "invested": 100.0, "units": 1.0, "flows": [["2023-06-10", 100.0]]}
    pms = {"name": "Boiant PMS", "asset_class": "PMS", "value": 500.0, "invested": 400.0, "from_date": "2022-04-05", "flows": []}
    fy = fy_matrix({"client": {"date": "11 Nov 2026"}, "xirr": 9.0, "rows": [mf, pms]}, lambda c: nav)
    g = [x for y in fy["years"] for x in y["gaps"]]
    assert any("Boiant PMS" in x and "no dated transactions" in x for x in g) and any("no NAV history" in x for x in g)
    from app.api.client_report import Report

    rep = Report(client={"name": "T", "date": "11 Nov 2026"}, xirr=9.0, rows=[mf, pms]).model_dump()
    enrich_and_compute_matrices(rep)
    txt = "\n".join(_pdf_text(build_client_report({**rep, "sections": ["notes"]})))
    assert "Data gaps requiring investigation" in txt


def test_no_blank_page_for_any_section_or_order(monkeypatch):
    from app.report.client_report import SECTION_KEYS

    d = _pms_report(monkeypatch)
    d["rows"][0]["flows"] = [["2021-11-09", 5000000.0], ["2024-03-05", 6033696.0]]
    combos = [None, list(SECTION_KEYS), list(SECTION_KEYS)[::-1], *([k] for k in SECTION_KEYS), ["notes", "kpi", "summary", "pms", "fy", "transactions"]]
    from pypdf import PdfReader

    for secs in combos:
        for i, p in enumerate(PdfReader(io.BytesIO(build_client_report({**d, "sections": secs}))).pages, 1):
            body = [ln for ln in (p.extract_text() or "").splitlines() if "Confidential Consolidated Client Report" not in ln and "| Page " not in ln]
            assert "".join(body).strip() or len(p.images), f"blank page {i} for sections {secs}"


def test_layout_edits_margins_and_hidden_fy_rows(monkeypatch):
    from pypdf import PdfReader

    _mock_fh(monkeypatch)
    text = "Portfolio Valuation Report - Folio Wise   Fund Horizon\nA B Test   ARN: 345439  |  Phone: 9920406408\n23 Oct 2026\n1   " + ROWS + \
        "Grand Total   3,52,103.35   3,52,103.35   0.00   0.00   7,97,440.90   100.00%   126.48%   14.31%\n"
    monkeypatch.setattr("app.report.client_report.extract_text", lambda n, b: text)
    d = parse_files([("s.pdf", b"")])
    txt = lambda: "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(build_client_report(d))).pages)  # noqa: E731
    base = txt()
    d["layout"] = {"edits": {"Grand total": "Portfolio Total"}, "margins_mm": {"left": 25, "right": 25}, "font_scale": 1.2, "indent_mm": 5, "hide_empty": True}
    out = txt()  # 25 mm margins: wide tables must shrink to fit, not raise
    assert "Portfolio Total" in out and "Grand total" not in out and base
    yrs = [y["fy"] for y in ((d["matrices"].get("fy") or {}).get("years") or [])]
    if yrs:
        d["layout"] = {"hidden_rows": [yrs[0]]}
        assert txt().count(yrs[0]) < base.count(yrs[0])


REG = (("Stallion Asset Pvt Ltd", ("stallion",)), ("Stallion Asset Pvt Ltd", ("stallion", "core")), ("Motilal Oswal Asset Management", ("motilal", "oswal")), ("ASK Investment Managers", ("ask",)))


def test_classify_row_pms_vs_mutual_fund_vs_equity(monkeypatch):
    from app.report import classify

    monkeypatch.setattr(classify, "_registry", lambda: REG)
    cl = lambda **k: classify.classify_row(k)[0]  # noqa: E731
    assert cl(name="Stallion Asset Core Portfolio") == "PMS"
    assert cl(name="Motilal Oswal Midcap Strategy PMS") == "PMS"
    assert cl(name="Motilal Oswal ELSS Tax Saver Fund-Reg(G)") == "Mutual Fund"  # MF wording beats a provider-name match
    assert cl(name="Whatever", isin="INF846K01DP8") == "Mutual Fund" and cl(name="Infosys Ltd", isin="INE009A01021") == "Direct Equity"
    assert cl(name="Some Fund", asset_class="PMS") == "PMS"


def test_pms_row_gets_class_irr_and_fy_cells(monkeypatch):
    from app.report import classify
    from app.report.client_report import _make_row

    _mock_fh(monkeypatch)
    monkeypatch.setattr(classify, "_registry", lambda: REG)
    d = {"client": {"name": "T", "date": "27 Nov 2026"}, "rows": [
        _make_row(name="Stallion Asset Core Portfolio", folio="PMS1", invested=1_000_000.0, units=1.0, nav=1_800_000.0, value=1_800_000.0, from_date="2021-03-31"),
        _make_row(name="Motilal Oswal ELSS Tax Saver Fund-Reg(G)", folio="9", invested=100000.0, units=10.0, nav=15000.0, value=150000.0, from_date="2020-03-31"),
    ]}
    enrich_and_compute_matrices(d)
    pms, mf = d["rows"]
    assert (pms["asset_class"], mf["asset_class"]) == ("PMS", "Mutual Fund")
    assert 10.9 < pms["ann_ret"] < 11.0, pms["ann_ret"]  # 1.8x over 5.66 years = 10.95% a year
    assert d["matrices"]["fy"]["since"]["PMS"] is not None
    w = d["matrices"]["fy"]["since_work"]["PMS"]  # the inputs behind the hover workings
    assert (w["invested"], w["n"], w["first"], w["close_v"]) == (1_000_000, 1, "2021-03-31", 1_800_000) and abs(w["xirr"] - pms["ann_ret"]) < 0.05
    assert any("Stallion" in w for w in d["warnings"])
    from pypdf import PdfReader

    assert "Stallion" in "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(build_client_report(d))).pages)


def test_duration_is_calendar_years_months_days():
    from app.report.client_report import _dur

    d = date
    assert _dur(d(1998, 11, 16), d(2026, 11, 27)) == "28 years, 0 months, 11 days"
    assert _dur(d(2020, 1, 31), d(2020, 3, 1), True) == "0y 1m 1d"  # 31 Jan -> 1 Mar: one month and one day
    assert _dur(d(2023, 12, 31), d(2024, 1, 15), True) == "0y 0m 15d" and _dur(d(2024, 3, 5), d(2024, 3, 5), True) == "0y 0m 0d"
    assert _dur(d(2025, 1, 15), d(2026, 1, 14), True) == "0y 11m 30d" and _dur(d(2024, 2, 29), d(2025, 2, 28), True) == "1y 0m 0d"


def test_fy_tables_drop_all_blank_or_zero_columns(monkeypatch):
    from pypdf import PdfReader

    _mock_fh(monkeypatch)
    nav, _ = _nav_series("2018-01-31")
    monkeypatch.setattr(pr_api, "_nav", lambda c: nav)
    mf = {"name": "PPFAS Flexi Cap", "folio": "1", "asset_class": "Mutual Fund", "category": "Flexi Cap", "code": "122640", "invested": 100000, "investments": 0, "div_reinv": 0, "div_payout": 0,
          "units": 1000.0, "nav": 200.0, "value": 200000.0, "weight": 0, "abs_ret": 0, "ann_ret": 0, "flows": [["2020-06-10", 100000.0]], "lots": [["2020-06-10", 1000.0]]}
    d = {"client": {"name": "Equity Only", "date": "31 Oct 2026", "arn": "1", "phone": "9"}, "xirr": 12.0, "rows": [mf], "factsheets": [], "sections": ["fy"]}
    enrich_and_compute_matrices(d)
    txt = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(build_client_report(d))).pages)
    assert "Asset Allocation Movement" in txt and "EQUITY" in txt and "100.00%" in txt
    assert "DEBT" not in txt and "OTHER" not in txt and "STOCK" not in txt  # all-zero / all-"-" columns are hidden


def test_transaction_wise_na_xirr_rows_are_read_and_dividend_column_is_not_double_counted():
    from app.report.client_report import parse_statement

    text = (
        "Portfolio Valuation Report - Transaction Wise\nA B Test\n27 Nov 2026\n"
        "UTI Large Cap Fund-Reg(IDCW)   Unrealised Gain / (Loss): ₹2,31,152.16  |  Absolute Return: 770.51%  |  Annualised Return (XIRR): 13.53\n"
        "537  51417011819  0.00  12-12-1986  0.00  0.00  1000  14594  54.41  54,406.70  0.00%  N/A\n"
        "540  51417011819  30,000.00  01-07-1994  30,000.00  0.00  4000  11836  54.41  1,08,813.40  262.71%  4.05%\n"
        "541  51417011819  0.00  06-10-1995  0.00  0.00  4800  11374  54.41  43,525.36  0.00%\n"
        "Sub Total  30,000.00  4,800.00  2,61,152.16  770.51%  13.53\n"
        "HDFC Multi Cap Fund-Reg(G)   Unrealised Gain / (Loss): ₹10  |  Absolute Return: 1.00%  |  Annualised Return (XIRR): -\n"
        "173  20022954/37  15,000.00  26-11-2026  0.00  19.21  48653.434  0  19.21  14,999.25  -0.01%\n"
        "Sub Total  15,000.00  48,653.43  14,999.25  -0.01%  -\n"
    )
    uti, hdfc = parse_statement(text)["rows"]
    assert (uti["units"], uti["invested"], uti["investments"], uti["div_reinv"], uti["flows"]) == (4800.0, 30000.0, 30000.0, 0.0, [["1994-07-01", 30000.0]])
    assert uti["lots"][-1][1] and sum(u for _, u in uti["lots"]) == 4800.0
    assert (hdfc["invested"], hdfc["value"]) == (15000.0, 14999.25)


def test_stress_parametric_shocks_only_equity_schemes_and_states_scope():
    from app.report.portfolio_review import summarize_review

    h = lambda c, v: {"code": c, "name": c, "invested": v, "value": v, "typ": "", "ret": None, "flag": ""}  # noqa: E731
    d = {"holdings": [h("eq", 600000.0), h("liq", 300000.0), h("gold", 100000.0)], "compare": None}
    live = {"eq": {"cat": "large_cap", "falls": {}}, "liq": {"cat": "liquid", "falls": {}}, "gold": {"cat": "gold", "falls": {}}}
    rows = {r[0].split(" (")[0]: r for r in summarize_review(d, live)["stress_rows"] if r[0].startswith("All equity")}
    r10 = rows["All equity funds fall 10%"]
    assert r10[1] == "60%" and "60,000" in r10[2] and r10[3].endswith("6.0%")  # 10% of the equity 6 L only, 6% of the portfolio


def test_bad_dates_and_post_valuation_flows_are_dropped_not_crashes(monkeypatch):
    _mock_fh(monkeypatch)
    row = {"name": "Parag Parikh Flexi Cap Fund-Reg(G)", "folio": "F", "invested": 100000.0, "investments": 100000.0, "div_reinv": 0.0, "div_payout": 0.0, "value": 150000.0, "units": 1.0, "nav": 1.0,
           "asset_class": "Mutual Fund", "flows": [["2022-13-45", 1.0], ["2022-01-10", 100000.0], ["2030-01-01", 5.0]]}
    d = {"client": {"name": "T", "date": "garbage", "arn": "1", "phone": "9"}, "xirr": None, "rows": [row], "factsheets": []}
    enrich_and_compute_matrices(d)
    assert d["rows"][0]["flows"] == [["2022-01-10", 100000.0]] and any("post-valuation" in w for w in d["warnings"]) and any("not a valid past date" in w for w in d["warnings"])
    assert build_client_report(d).startswith(b"%PDF")


def test_audit_trail_stores_inputs_results_review_and_replay(tmp_path, monkeypatch):
    """Every upload run keeps its input file, result and engine version; a review sticks; replay re-parses the stored file with current code."""
    from app.db import sqlite
    from app.report import audit

    _mock_fh(monkeypatch)
    monkeypatch.setattr(sqlite, "get_default_db_path", lambda: tmp_path / "audit.db")
    csv = b"Scheme Code,Folio,Invested Amount,Current Value\n108466,1/1,100000,130000\n"
    d = parse_files([("a.csv", csv)])
    rid = audit.record_run({"id": "u1"}, [("a.csv", csv)], d)
    assert rid
    run = audit.get_run(rid, with_result=True)
    assert run["files"][0]["sha256"] and run["engine"] == audit.engine_version() and run["result"]["rows"]
    assert audit.get_file(run["files"][0]["sha256"])[1] == csv
    assert audit.review(rid, "correct", "checked against provider", {"id": "u1"}) and audit.get_run(rid)["verdict"] == "correct"
    assert audit.replay(rid)["same_result"] is True
    mac = audit.describe_device("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Chrome/131.0.0.0 Safari/537.36", "1.2.3.4")
    assert (mac["make"], mac["model"], mac["os"], mac["browser"]) == ("Apple", "Mac", "macOS", "Chrome 131")
    ph = audit.describe_device("Mozilla/5.0 (Linux; Android 14; SM-S918B) Chrome/120.0 Mobile Safari/537.36")
    assert (ph["make"], ph["model"], ph["os"]) == ("Samsung", "SM-S918B", "Android")
    rid2 = audit.record_run({"id": "u1"}, [("a.csv", csv)], d, device=mac)
    row = next(r for r in audit.list_runs() if r["id"] == rid2)
    assert row["device"]["os"] == "macOS" and row["engine_since"]
def test_mf_split_lists_each_uploaded_file_above_total(monkeypatch):
    _mock_fh(monkeypatch)
    nav, _ = _nav_series("2024-01-31")
    monkeypatch.setattr(pr_api, "_nav", lambda c: nav)
    text = "\n".join([
        "Portfolio Valuation Report - Transaction Wise", "Nithya Karthik", "11 Nov 2026", "Fund Horizon",
        "PPFAS Flexi Cap Fund-Reg(G) Unrealised Gain / (Loss): ₹1  |  Absolute Return: 15.77%  |  Annualised Return (XIRR): 6.19%",
        "1 F1 1,00,000.00 10-06-2024 0.00 100.00 1000.000 889 170.00 1,70,000.00 15.77% 6.19%",
        "Sub Total 1,00,000.00 1,000.00 1,70,000.00 70.00% 6.19%",
    ])
    monkeypatch.setattr("app.report.client_report.extract_text", lambda n, b: text)
    d = parse_files([("one.pdf", b"")])
    r2 = dict(d["rows"][0], source_file="two.pdf")
    d["rows"][0]["source_file"] = "one.pdf"
    d["rows"].append(r2)
    from pypdf import PdfReader
    def txt(split):
        d["mf_split"] = split
        return "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(build_client_report(d))).pages)
    d["mf_labels"] = {"one.pdf": "Asha Rao", "two.pdf": "Ravi Rao"}
    t = txt(True)
    assert "Asha Rao" in t and "Ravi Rao" in t and "Mutual Fund Summary" in t and "PMS Summary" not in t
    assert "Asha Rao" not in txt(False)


def test_mf_split_stress_odd_labels_many_files_blank_names(monkeypatch):
    _mock_fh(monkeypatch)
    nav, _ = _nav_series("2024-01-31")
    monkeypatch.setattr(pr_api, "_nav", lambda c: nav)
    text = "\n".join([
        "Portfolio Valuation Report - Transaction Wise", "Nithya Karthik", "11 Nov 2026", "Fund Horizon",
        "PPFAS Flexi Cap Fund-Reg(G) Unrealised Gain / (Loss): ₹1  |  Absolute Return: 15.77%  |  Annualised Return (XIRR): 6.19%",
        "1 F1 1,00,000.00 10-06-2024 0.00 100.00 1000.000 889 170.00 1,70,000.00 15.77% 6.19%",
        "Sub Total 1,00,000.00 1,000.00 1,70,000.00 70.00% 6.19%",
    ])
    monkeypatch.setattr("app.report.client_report.extract_text", lambda n, b: text)
    d = parse_files([("a.pdf", b"")])
    base = d["rows"][0]
    d["rows"] = [dict(base, source_file=("" if i == 0 else f"f{i}.pdf")) for i in range(40)]  # blank + 39 files
    d["mf_split"] = True
    d["mf_labels"] = {"f1.pdf": "A & B <Rao> \"x\" 'y'", "f2.pdf": "L" * 5000, "f3.pdf": ""}
    from pypdf import PdfReader
    txt = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(build_client_report(d))).pages)
    assert "A & B <Rao>" in txt and "Unnamed file" in txt and "L" * 200 not in txt
    d["rows"] = [dict(base, source_file="only.pdf")]  # a single file: no split lines
    d["mf_labels"] = {"only.pdf": "Solo Holder"}
    assert "Solo Holder" not in "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(build_client_report(d))).pages)


def _summary_text(d):
    from pypdf import PdfReader
    return "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(build_client_report({**d, "sections": ["summary"]}))).pages)


MF_TXT = "\n".join([
    "Portfolio Valuation Report - Transaction Wise", "Test Holder", "11 Nov 2026", "Fund Horizon",
    "PPFAS Flexi Cap Fund-Reg(G) Unrealised Gain / (Loss): ₹1  |  Absolute Return: 15.77%  |  Annualised Return (XIRR): 6.19%",
    "1 F1 1,00,000.00 10-06-2024 0.00 100.00 1000.000 889 170.00 1,70,000.00 15.77% 6.19%",
    "Sub Total 1,00,000.00 1,000.00 1,70,000.00 70.00% 6.19%",
])


def test_pms_and_mf_summaries_are_separate_and_dated(monkeypatch):
    _mock_fh(monkeypatch)
    nav, _ = _nav_series("2024-01-31")
    monkeypatch.setattr(pr_api, "_nav", lambda c: nav)
    monkeypatch.setattr("app.report.client_report.extract_text", lambda n, b: PMS_TXT if n.startswith("p") else MF_TXT)
    d = parse_files([("p.txt", PMS_TXT.encode()), ("m.pdf", b"")])
    txt = _summary_text(d)
    pms, mf = txt.split("Mutual Fund Summary")[0], txt.split("Mutual Fund Summary")[1]
    assert "PMS Summary" in pms and "PMS Summary" not in mf
    assert "1,88,51,630" in pms and "1,88,51,630" not in mf  # PMS contribution only in the PMS table
    assert "1,00,000" in mf and "Total PMS" in pms and "Total mutual funds" in mf
    flat = pms.replace("\n", " ")
    assert "15-11-2026" in pms and "As-on-date" not in flat and "Since inception: Since 01/07/26 · as on 15-11-2026" in flat  # period + date kept
    assert "12.29%" in pms and "4.31%" not in pms  # only the printed Since column, not recalculated
    assert "Fact sheet" not in pms
    assert "never relabelled as current or as 31 March" in pms.replace("\n", " ")


def test_pms_missing_date_and_return_are_flagged_and_mixed_dates_not_totalled_as_one(monkeypatch):
    _mock_fh(monkeypatch)
    nav, _ = _nav_series("2024-01-31")
    monkeypatch.setattr(pr_api, "_nav", lambda c: nav)
    other = PMS_TXT.replace("Stallion Asset Private Limited", "Buoyant Capital Private Limited").replace("1 - NITHYA", "2 - NITHYA")
    d = parse_files([("a.txt", PMS_TXT.encode()), ("b.txt", other.encode())])
    d["factsheets"] = []
    d["rows"][1].update(ann_ret=0, to_date="")  # no return, no value date
    txt = _summary_text(d).replace("\n", " ")
    assert "Date not stated" in txt and "As-on-date" not in txt and "Since inception: not available" in txt and "accounts have different value dates" in txt
    assert "PMS Summary — as on" not in txt  # no single as-on date claimed
    d["rows"][1]["to_date"] = "2026-03-31"  # a 31 March value keeps its own date, never shown as the 15 Nov one
    t2 = _summary_text(d).replace("\n", " ")
    assert "31-03-2026" in t2 and "accounts have different value dates" in t2


def _pms_pair(monkeypatch, first, second):
    _mock_fh(monkeypatch)
    old = PMS_TXT.replace("As of 15/11/2026", "As of 31/03/2026").replace("20,208,508", "19,000,000").replace("Portfolio Value(15/11/2026)", "Portfolio Value(31/03/2026)")
    files = {"new": PMS_TXT, "old": old}
    return parse_files([("a.txt", files[first].encode()), ("b.txt", files[second].encode())])


def test_conflicting_pms_statements_latest_as_on_date_wins_in_either_upload_order(monkeypatch):
    for order in (("new", "old"), ("old", "new")):
        d = _pms_pair(monkeypatch, *order)
        pms = [r for r in d["rows"] if r["asset_class"] == "PMS"]
        assert len(pms) == 1 and pms[0]["to_date"] == "2026-11-15" and pms[0]["value"] == 20208508  # never the 31 March value as current
        assert any("disagree" in w for w in d["warnings"])
        assert len([f for f in d["factsheets"] if f["source"].startswith("Stallion")]) == 1


def test_conflicting_pms_statements_with_same_date_keep_first_and_say_so(monkeypatch):
    _mock_fh(monkeypatch)
    other = PMS_TXT.replace("20,208,508", "21,000,000")
    d = parse_files([("a.txt", PMS_TXT.encode()), ("b.txt", other.encode())])
    assert [r["value"] for r in d["rows"] if r["asset_class"] == "PMS"] == [20208508]
    assert any("kept" in w or "cannot be compared" in w for w in d["warnings"])


def test_two_accounts_of_one_strategy_never_share_a_performance_table(monkeypatch):
    _mock_fh(monkeypatch)
    nav, _ = _nav_series("2024-01-31")
    monkeypatch.setattr(pr_api, "_nav", lambda c: nav)
    d = parse_files([("a.txt", PMS_TXT.encode()), ("b.txt", PMS_TXT.replace("1 - NITHYA", "2 - NITHYA").replace("18,851,630", "5,000,000").encode())])
    assert len([r for r in d["rows"] if r["asset_class"] == "PMS"]) == 2
    txt = _summary_text(d)
    assert "4.31%" not in txt  # neither account is given the other's returns


CLASSIFY = [
    ("Equity Scheme - Large Cap Fund", "HDFC Top 100 Fund", "EQUITY", "Large Cap"),
    ("Debt Scheme - Liquid Fund", "ICICI Prudential Liquid Fund", "DEBT", "Liquid"),
    ("Hybrid Scheme - Arbitrage Fund", "Kotak Equity Arbitrage Fund", "HYBRID", "Arbitrage"),
    ("Hybrid Schemes - Aggressive Hybrid Fund", "SBI Equity Hybrid Fund", "HYBRID", "Aggressive Hybrid"),
    ("Other Scheme - Other  ETFs", "Nippon India ETF Gold BeES", "GOLD", "Other ETFs"),
    ("Equity Scheme - Sectoral/ Thematic", "ICICI Prudential Commodities Fund", "EQUITY", "Sectoral / thematic"),
    ("Equity Scheme - Sectoral/ Thematic", "ICICI Prudential US Bluechip Equity Fund", "INTL", "Sectoral / thematic"),
    ("Other Scheme - Index Funds", "UTI Nifty 50 Index Fund", "EQUITY", "Index funds"),
    ("Other Scheme - Index Funds", "Bandhan Gilt 2028 Index Fund", "DEBT", "Index funds"),
    ("Other Scheme - FoF Overseas", "Franklin India Feeder US Opportunities", "INTL", "Fund of funds (overseas)"),
    ("Equity Schemes - ELSS- Tax Saver Fund", "Axis ELSS Tax Saver", "EQUITY", "ELSS (tax saver)"),
    ("Solution Oriented Scheme - Retirement Fund", "HDFC Retirement Savings Fund", "HYBRID", "Retirement"),
    ("Fund of Funds Scheme (Domestic) - Fund of Funds Scheme (Domestic)", "Axis Multi Factor Passive FoF", "OTHER", "Fund of funds (domestic)"),
    ("", "Some Unknown Scheme", "OTHER", "Unclassified"),
]


def test_mf_classes_follow_category_and_name_never_guess():
    from app.report.fy_matrix import _bucket, _subcat

    for cat, name, cls, sub in CLASSIFY:
        r = {"asset_class": "Mutual Fund", "category": cat, "name": name}
        assert (_bucket(r), _subcat(r)) == (cls, sub), (cat, name)
    assert _bucket({"asset_class": "PMS", "name": "x"}) == "PMS" and _bucket({"asset_class": "Direct Equity", "name": "x"}) == "STOCK"


def test_classifier_handles_the_whole_scheme_universe():
    import csv

    from app.report.fy_matrix import _bucket, _subcat

    f = Path(__file__).resolve().parents[2] / "data" / "fundhorizon_mf_rag_dataset" / "all_schemes_metrics.csv"
    if not f.exists():
        return
    n = other = 0
    for row in csv.DictReader(f.open(newline="", encoding="utf-8")):
        r = {"asset_class": "Mutual Fund", "category": row["category"], "name": row["scheme_name"]}
        n += 1
        other += _bucket(r) == "OTHER"
        assert _subcat(r)
    assert n > 1000 and other / n < 0.02  # a handful of multi-factor / life-cycle funds stay unclassified, on purpose


def test_detailed_allocation_sums_to_100_and_renders_both_tables(monkeypatch):
    _mock_fh(monkeypatch)
    nav, _ = _nav_series("2018-01-31")
    monkeypatch.setattr(pr_api, "_nav", lambda c: nav)
    base = {"folio": "1", "invested": 100000.0, "investments": 100000.0, "div_reinv": 0.0, "div_payout": 0.0, "units": 1000.0, "nav": 100.0, "value": 100000.0, "ann_ret": 10.0, "weight": 20.0,
            "abs_ret": 0.0, "from_date": "2024-06-10", "flows": [["2024-06-10", 100000.0]]}
    mix = [("Flexi Cap Fund", "Equity Scheme - Flexi Cap Fund", "Mutual Fund"), ("Liquid Fund", "Debt Scheme - Liquid Fund", "Mutual Fund"), ("Arbitrage Fund", "Hybrid Scheme - Arbitrage Fund", "Mutual Fund"),
           ("Gold ETF", "Other Scheme - Other ETFs", "Mutual Fund"), ("Global Equity FoF", "Other Scheme - FoF Overseas", "Mutual Fund"),
           ("Stallion - CORE", "PMS Strategy", "PMS"), ("Reliance Industries", "Direct Equity", "Direct Equity")]
    d = {"client": {"name": "T", "date": "30 Nov 2026", "arn": "1", "phone": "1"}, "xirr": None, "factsheets": [],
         "rows": [dict(base, name=n, category=c, asset_class=a, folio=str(i)) for i, (n, c, a) in enumerate(mix)]}
    summarize(d)
    enrich_and_compute_matrices(d)
    last = [y for y in d["matrices"]["fy"]["years"] if y["alloc"]][-1]
    assert abs(sum(last["alloc"].values()) - 100) < 0.05
    assert all(last["alloc"][k] > 0 for k in ("EQUITY", "DEBT", "HYBRID", "GOLD", "INTL", "PMS", "STOCK"))
    assert abs(sum(last["alloc_sub"].values()) - 100) < 0.1
    from pypdf import PdfReader

    txt = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(build_client_report({**d, "sections": ["fy"]}))).pages).replace("\n", " ")
    assert "Asset Allocation Movement" in txt and "Allocation by Category" in txt
    for s in ("GOLD & SILVER", "INTERNATIONAL", "HYBRID", "Equity · Flexi Cap", "Debt · Liquid", "Hybrid · Arbitrage"):
        assert s in txt, s


# ---------- date-aware carry-forward: lots from the running balance, reversals, missing NAV history ----------

MF_TXN = "\n".join([
    "Proaffluence Associates Private Limited",
    "From:01-Jan-2015 To:02-Dec-2026",
    "A B Test (ABCDE1234F)",
    "MF Transaction Report - Sub Category wise",
    "Sr no.  Transaction type  Transaction/Nav date  Transaction amount  Transaction NAV  Transaction units  Balance units  Days",
    "HDFC Small Cap Fund - Regular Plan - Growth | INF179KA1RZ8    Avg NAV: 45.1790 | Curt NAV: 135.8900 | NAV as on 01-12-2026",
    "Amt inv: ₹12,500 | Curt val: ₹37,597.64",
    "A B Test(PAN:ABCDE1234F)|14306776/38",
    "   Opening balance   01-01-2015   ₹0   0   0",
    " 1   SIP            04-06-2018   ₹12,500   45.179   276.677   276.677   3103",
    " 2   SIP            26-07-2018   ₹12,500   44.147   283.145   559.822   3051",
    " 3   SIP Reversal   26-07-2018   ₹12,500   44.147   283.145   276.677   3051",
])


def test_mf_transaction_report_gives_exact_lots_and_nets_a_reversal(monkeypatch):
    """The real ProAffluence per-transaction report: units come from the running Balance units, and a SIP Reversal
    takes the money and the units back out instead of counting as a second SIP."""
    from app.api import portfolio_review as pr

    h = pr._parse_mf_txn_report([MF_TXN])["holdings"][0]
    assert h["invested"] == 12500.0 and h["units"] == 276.677 and h["folio"] == "14306776/38"
    assert h["flows"] == [("2018-06-04", 12500.0), ("2018-07-26", 12500.0), ("2018-07-26", -12500.0)]
    assert sum(a for _, a in h["flows"]) == h["invested"]              # flows must tie to the provider's Amt inv
    assert h["lots"] == [("2018-06-04", 276.677), ("2018-07-26", 283.145), ("2018-07-26", -283.145)]
    assert sum(u for _, u in h["lots"]) == h["units"]                  # lots must tie to the closing balance

    _mock_fh(monkeypatch)
    nav, _ = _nav_series("2018-01-31")
    monkeypatch.setattr(pr, "_nav", lambda c: nav)
    d = parse_files([("txn.txt", MF_TXN.encode())])
    r = d["rows"][0]
    assert len(r["lots"]) == 3                                         # lots must survive into the row, or every FY value is blank
    fy = d["matrices"]["fy"]
    assert fy["years"][0]["fy"] == "FY 2018-19" and fy["years"][0]["new"] == 12500
    assert fy["years"][0]["value"] == round(276.677 * 121.0)           # units held x the 31 Mar 2019 NAV
    assert all(y["value"] is not None for y in fy["years"])


def test_rebuilt_units_keep_the_statements_closing_balance_through_a_redemption():
    from app.report.fy_matrix import _lots

    nav, _ = _nav_series("2019-01-31")
    r = {"units": 500.0, "flows": [["2020-06-10", 100000.0], ["2021-08-10", -45000.0]]}
    lots, exact = _lots(r, nav)
    assert exact is False and abs(sum(u for _, u in lots) - 500.0) < 1e-6   # redemption priced at its own NAV, purchases calibrated
    assert lots[1][1] < 0 and lots[0][1] > 0


def test_a_scheme_with_no_nav_history_is_named_with_the_command_that_fixes_it():
    from app.report.fy_matrix import fy_matrix

    nav, _ = _nav_series("2019-01-31")
    load = lambda c: (_ for _ in ()).throw(FileNotFoundError(c)) if c == "151133" else nav  # noqa: E731
    row = {"name": "HSBC Small Cap Fund", "folio": "1", "asset_class": "Mutual Fund", "category": "Small Cap", "code": "151133",
           "invested": 50000.0, "units": 500.0, "value": 90000.0, "flows": [["2020-06-10", 50000.0]], "lots": [["2020-06-10", 500.0]]}
    data = {"client": {"date": "31 Mar 2023"}, "xirr": None, "rows": [row]}
    fy = fy_matrix(data, load)
    assert fy["years"][0]["value"] is None and fy["years"][0]["gaps"]
    assert any("add it with" in w and "151133" in w for w in data["warnings"]), data["warnings"]
    import pandas as pd
    assert fy_matrix({**data, "warnings": []}, lambda c: pd.Series([1.0], index=["a"]))["years"][0]["value"] is None  # unusable index, no crash


def test_a_fully_exited_holding_still_counts_in_the_earlier_years():
    from app.report.fy_matrix import fy_matrix

    nav, _ = _nav_series("2019-01-31")
    live = {"name": "Live", "folio": "1", "asset_class": "Mutual Fund", "category": "Flexi Cap", "code": "1", "invested": 100000.0,
            "units": 800.0, "value": 800 * 175.0, "flows": [["2020-06-10", 100000.0]], "lots": [["2020-06-10", 800.0]]}
    gone = {"name": "Exited", "folio": "2", "asset_class": "Mutual Fund", "category": "Flexi Cap", "code": "1", "invested": 0.0,
            "units": 0.0, "value": 0.0, "flows": [["2020-06-10", 60000.0], ["2021-09-10", -80000.0]],
            "lots": [["2020-06-10", 500.0], ["2021-09-10", -500.0]]}
    fy = fy_matrix({"client": {"date": "31 Mar 2023"}, "xirr": None, "rows": [live, gone]}, lambda c: nav)
    assert fy["years"][0]["value"] == round(1300 * 139.0)              # 2021 holds both; was the live one only
    assert fy["years"][1]["value"] == round(800 * 157.0)


def test_statements_as_on_different_dates_are_reported_not_pooled_silently(monkeypatch):
    _mock_fh(monkeypatch)
    mf = "\n".join(["Portfolio Valuation Report - Folio Wise   Fund Horizon", "A B Test   ARN: 345439  |  Phone: 9920406408",
                    "23 Oct 2026", "1   " + ROWS,
                    "Grand Total   3,52,103.35   3,52,103.35   0.00   0.00   7,97,440.90   100.00%   126.48%   14.31%"])
    pms = "\n".join(["Stallion Asset Private Limited", "As of 30/11/2026", "Account: 100381 - A B TEST",
                     "Strategy: Stallion Core Fund", "Inception Date: 15/04/2021", "Contribution 25,00,000",
                     "Withdrawals 0", "Profit/Loss 12,50,000", "Portfolio Value(30/11/2026) 37,50,000"])
    d = parse_files([("mf.txt", mf.encode()), ("pms.txt", pms.encode())])
    assert any("different dates" in w and "23 Oct 2026" in w and "30 Nov 2026" in w for w in d["warnings"]), d["warnings"]


def test_an_ambiguous_scheme_match_and_an_unstated_plan_reach_the_report(monkeypatch):
    _mock_fh(monkeypatch)
    rows = [{"name": "Bandhan Nifty 50 Index Fund", "folio": "1", "asset_class": "Mutual Fund", "invested": 100000.0,
             "units": 100.0, "nav": 200.0, "value": 200000.0, "flows": [["2024-06-10", 100000.0]]},
            {"name": "Totally Unlisted Scheme Growth", "folio": "2", "asset_class": "Mutual Fund", "invested": 5000.0,
             "units": 10.0, "nav": 500.0, "value": 5000.0, "flows": []}]
    d = {"client": {"name": "T", "date": "11 Nov 2026"}, "xirr": None, "rows": rows, "factsheets": []}
    enrich_and_compute_matrices(d)
    assert rows[0]["code"] == "108466"
    assert any("Regular plan's NAV history" in w for w in d["warnings"]), d["warnings"]
    assert any("could not be matched" in w for w in d["warnings"]), d["warnings"]


def test_scheme_ledger_carries_units_and_cost_forward_behind_every_total(monkeypatch):
    """The worked example: FY 2021-22 closing units = the 2020 units PLUS the 2021 purchases, valued at the
    31 Mar 2022 NAV (157) and not at the 2,00,000 invested."""
    nav, _ = _nav_series("2019-01-31")
    assert [float(nav[nav.index <= pd.Timestamp(d)].iloc[-1]) for d in ("2021-03-31", "2022-03-31")] == [139.0, 157.0]
    from app.report.fy_matrix import fy_matrix

    a = {"name": "Scheme A", "folio": "1", "asset_class": "Mutual Fund", "category": "Flexi Cap", "code": "1", "invested": 200000.0,
         "units": 1500.0, "value": 1500 * 175.0, "flows": [["2020-06-10", 100000.0], ["2021-06-10", 70000.0], ["2021-11-10", 30000.0]],
         "lots": [["2020-06-10", 800.0], ["2021-06-10", 500.0], ["2021-11-10", 200.0]]}
    b = {"name": "Scheme B", "folio": "2", "asset_class": "Mutual Fund", "category": "Flexi Cap", "code": "1", "invested": 45000.0,
         "units": 300.0, "value": 300 * 175.0, "flows": [["2021-09-10", 45000.0]], "lots": [["2021-09-10", 300.0]]}
    fy = fy_matrix({"client": {"date": "31 Mar 2023"}, "xirr": None, "rows": [a, b]}, lambda c: nav)
    assert [y["cum_new"] for y in fy["years"]] == [100000.0, 245000.0, 245000.0]
    led = {s["name"]: s["years"] for s in fy["schemes"]}
    y21 = next(y for y in led["Scheme A"] if y["fy"] == "FY 2021-22")
    assert y21 == {"fy": "FY 2021-22", "end": "2022-03-31", "opening_units": 800.0, "new_investment": 100000.0,
                   "cum_invested": 200000.0, "closing_units": 1500.0, "closing_value": 1500 * 157.0}
    assert [y["fy"] for y in led["Scheme B"]] == ["FY 2021-22", "FY 2022-23"]   # no row before its first transaction
    assert led["Scheme A"][1]["closing_value"] + led["Scheme B"][0]["closing_value"] == fy["years"][1]["value"]


def test_a_scheme_with_no_nav_history_gives_a_marked_subtotal_naming_what_is_missing(monkeypatch):
    from app.report.fy_matrix import fy_matrix

    nav, _ = _nav_series("2019-01-31")
    mk = lambda n, code, units, val, lots, flows: {  # noqa: E731
        "name": n, "folio": n[-1], "asset_class": "Mutual Fund", "category": "Flexi Cap", "code": code,
        "invested": sum(a for _, a in flows), "investments": sum(a for _, a in flows), "div_reinv": 0.0, "div_payout": 0.0,
        "units": units, "nav": 175.0, "value": val, "weight": 0.0, "abs_ret": 0.0, "ann_ret": 0.0, "flows": flows, "lots": lots}
    a = mk("Scheme A", "1", 800.0, 800 * 175.0, [["2020-06-10", 800.0]], [["2020-06-10", 100000.0]])
    b = mk("Scheme B", "1", 300.0, 300 * 175.0, [["2020-06-10", 300.0]], [["2020-06-10", 40000.0]])
    gone = mk("Scheme Z No Nav", "151133", 500.0, 90000.0, [["2020-06-10", 500.0]], [["2020-06-10", 50000.0]])
    load = lambda c: (_ for _ in ()).throw(FileNotFoundError(c)) if c == "151133" else nav  # noqa: E731
    data = {"client": {"date": "31 Mar 2023"}, "xirr": None, "rows": [a, b, gone]}
    fy = fy_matrix(data, load)
    y = fy["years"][0]
    assert y["value"] == round(1100 * 139.0) and "value" in y["part"]          # A + B only, marked
    assert y["partial"]["schemes"] == 2 and y["partial"]["of"] == 3 and "Scheme Z No Nav" in y["partial"]["missing"]
    assert "xirr.PORTFOLIO" in y["part"] and y["xirr"]["PORTFOLIO"] is not None
    assert abs(sum(y["alloc"].values()) - 100) < 0.05 and "alloc" in y["part"]
    assert y["gaps"], "a marked subtotal must not close the gap that explains it"
    assert fy["partial"] == ["Scheme Z No Nav"]

    _mock_fh(monkeypatch)
    monkeypatch.setattr(pr_api, "_nav", load)
    rep = {"client": {"name": "T", "date": "31 Mar 2023"}, "xirr": None, "rows": [a, b, gone], "factsheets": []}
    enrich_and_compute_matrices(rep)
    txt = "\n".join(_pdf_text(build_client_report({**rep, "sections": ["fy"]})))
    assert "§" in txt and "Partial portfolio only" in txt and "Scheme Z No Nav" in txt


def test_workbook_v2_ties_to_dashboard():
    """Client report 2.0: totals built from the workbook rows equal its own Dashboard (skipped when the sample file is absent)."""
    import pytest

    from app.report.workbook_report import parse_workbook
    f = Path("/Users/debabrata/Downloads/Project X/Nithya Karthik Summary Report as on 02-12-2026.xlsx")
    if not f.exists():
        pytest.skip("sample workbook not present")
    p = parse_workbook(f.read_bytes())
    rows = p["report"]["rows"]
    tot = next(g for g in p["wb"]["glance"] if g["portfolio"] == "Total")
    assert round(sum(r["value"] for r in rows), 0) == round(tot["value"], 0)
    assert round(sum(r["invested"] - r["div_payout"] for r in rows), 0) == round(tot["net"], 0)
    assert p["fy"]["years"][-1]["fy"].startswith("FY 2026-27")


def test_workbook_v2_endpoint(tmp_path):
    import pytest
    from fastapi.testclient import TestClient

    from app.api.crm_core import crm_user
    from app.main import app
    f = Path("/Users/debabrata/Downloads/Project X/Nithya Karthik Summary Report as on 02-12-2026.xlsx")
    if not f.exists():
        pytest.skip("sample workbook not present")
    app.dependency_overrides[crm_user] = lambda: {"id": "t", "role": "admin"}
    try:
        c = TestClient(app)
        r = c.post("/api/backoffice/client-report/v2/parse", files={"files": ("w.xlsx", f.read_bytes())})
        assert r.status_code == 200, r.text
        d = r.json()
        assert [y["abs"] for y in d["matrices"]["fy"]["years"]] == [True, False, False, False, False, False, True]  # the sheet's ^ cells
        assert all(r["nav_date"] <= "2026-12-02" for r in d["rows"])  # G5: live NAV never dated after the workbook's valuation date
        assert d["net_investment"] == pytest.approx(85676766.74, abs=1)
        assert d["matrices"]["fy"]["years"][-1]["value"] == pytest.approx(81263214.66, abs=1)
        pdf = c.post("/api/backoffice/client-report/pdf", json={k: v for k, v in d.items() if k not in ("wb", "summary")}).content
        assert pdf.startswith(b"%PDF")
        import json, re
        sp = json.loads(re.search(rb"/Keywords \((.*?)\)", pdf).group(1))  # section -> printed pages, drives the preview's tick/cross chips
        assert sp["holdings"]["k"] == ["holdings"] and any(sp[a]["p"][1] == sp[b]["p"][0] for a, b in zip(sp, list(sp)[1:]))  # continuous flow: a section starts on the page the last one ended on
        mix = c.post("/api/backoffice/client-report/v2/parse", files=[("files", ("w.xlsx", f.read_bytes())), ("files", ("notes.md", b"# note\nsupporting text"))])
        assert mix.status_code == 200 and [x["name"] for x in mix.json()["source_files"]] == ["notes.md"]
        assert c.post("/api/backoffice/client-report/pdf", json={k: v for k, v in mix.json().items() if k not in ("wb", "summary")}).content.startswith(b"%PDF")
        assert c.post("/api/backoffice/client-report/v2/parse", files={"files": ("w.md", b"# just notes, no holdings")}).status_code == 422
    finally:
        app.dependency_overrides.clear()
