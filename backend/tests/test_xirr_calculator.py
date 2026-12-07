"""Tests for the Client XIRR Summary Report calculator (methodology steps 8 and 9).

Covers part-year Modified Dietz, absolute return under one year, Prudent lots
pooled with ledger flows and solved once, PMS rows kept exactly as printed,
no-date holdings excluded from the portfolio XIRR with N/A shown, the G15b
replacement (part years show Modified Dietz, never an annualised XIRR) and
the FY "new investments" column meaning gross purchases.

Run from backend/ with: python -m pytest tests/test_xirr_calculator.py --noconftest -q
using a venv with the full app dependencies. Money is Decimal; returns are
fractions (0.1322 means 13.22%). Fixtures are synthetic only.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal

from app.report.gates import check_gates
from app.report.xirr import xirr as core_xirr
from app.report.xirr.calculator import (
    display,
    fy_return,
    holding_return,
    pms_row,
    portfolio_xirr,
    prudent_pooled_xirr,
)

D = Decimal


# ---------- absolute return under one year, marked with a caret ----------

def test_absolute_return_under_one_year_marked():
    flows = [(date(2026, 6, 1), D("-100000"))]
    res = holding_return(flows, D("105000"), date(2026, 12, 1))
    assert res["kind"] == "absolute" and res["marked"] is True
    assert res["value"] == D("0.05")
    assert display(res) == "5.00%^"


def test_absolute_return_counts_money_received():
    flows = [(date(2026, 1, 10), D("-100000")), (date(2026, 6, 10), D("20000"))]
    res = holding_return(flows, D("90000"), date(2026, 12, 1))
    assert res["kind"] == "absolute"
    assert res["value"] == D("0.10")  # (90000 + 20000 - 100000) / 100000


# ---------- XIRR at one year plus ----------

def test_xirr_at_one_year_plus():
    flows = [(date(2025, 12, 1), D("-100000"))]
    res = holding_return(flows, D("113220"), date(2026, 12, 1))
    assert res["kind"] == "xirr" and res["marked"] is False
    assert abs(float(res["value"]) - 0.1322) < 0.001


# ---------- part-year Modified Dietz, marked with a caret ----------

def test_part_year_modified_dietz_value():
    # Opening 100,000, 50,000 in halfway through a 182-day period, closing 160,000.
    # Gain 10,000 over 100,000 + 50,000 x 1/2 = 125,000, so 8%.
    res = fy_return(D("100000"), D("160000"),
                    [(date(2026, 7, 1), D("-50000"))],
                    date(2026, 4, 1), date(2026, 9, 30), is_full_year=False)
    assert res["kind"] == "modified_dietz" and res["marked"] is True
    assert res["value"] == D("0.08")
    assert display(res) == "8.00%^"


def test_part_year_flow_on_start_date_counts_fully_invested():
    res = fy_return(D("0"), D("110000"),
                    [(date(2026, 4, 1), D("-100000"))],
                    date(2026, 4, 1), date(2026, 9, 30), is_full_year=False)
    assert res["value"] == D("0.10")


def test_full_year_uses_xirr_not_dietz():
    res = fy_return(D("100000"), D("113220"), [], date(2025, 4, 1), date(2026, 3, 31), is_full_year=True)
    assert res["kind"] == "xirr" and res["marked"] is False
    assert abs(float(res["value"]) - 0.1322) < 0.001


# ---------- Prudent lots pooled with ledger flows, solved once ----------

def test_prudent_pooled_with_ledger_solved_once():
    lots = [(date(2025, 3, 5), D("25000")), (date(2025, 5, 15), D("25000"))]
    ledger = [(date(2025, 6, 1), D("-100000"))]
    val_date = date(2026, 12, 1)
    got = prudent_pooled_xirr(lots, ledger, D("200000"), val_date)
    pooled = [(date(2025, 3, 5), D("-25000")), (date(2025, 5, 15), D("-25000")),
              (date(2025, 6, 1), D("-100000"))]
    assert got == core_xirr(pooled, closing_value=D("200000"), valuation_date=val_date)
    lots_only = core_xirr([(d, -a) for d, a in lots], closing_value=D("200000"), valuation_date=val_date)
    assert got != lots_only  # the pool, not the lots alone and not an average of two XIRRs


# ---------- PMS rows exactly as printed ----------

def test_pms_row_keeps_provider_figure_untouched():
    row = pms_row(contribution=D("1000000"), value=D("1200000"), withdrawal=D("50000"),
                  profit_or_loss=D("250000"), provider="WealthSpectrum",
                  returns={"1m": D("1.5"), "3m": D("4.0"), "since_inception": D("18.5")},
                  return_basis="IRR", benchmark="Nifty 50 TRI")
    assert row["returns"]["since_inception"] == D("18.5")
    assert row["return_basis"] == "IRR"
    assert row["absolute_pct"] == D("0.25")  # (1200000 + 50000 - 1000000) / 1000000
    assert row["contribution"] == D("1000000") and row["value"] == D("1200000")
    assert row["profit_or_loss"] == D("250000")


def test_pms_row_never_recomputes_a_return():
    # Even when the printed figures imply a different return, the printed one stands.
    row = pms_row(contribution=D("1000000"), value=D("1100000"),
                  returns={"since_inception": D("7.5")}, return_basis="TWRR")
    assert row["returns"]["since_inception"] == D("7.5")
    assert row["return_basis"] == "TWRR"


# ---------- no-date holdings: N/A, left out of the portfolio XIRR ----------

def test_no_date_holding_excluded_with_na_shown():
    holdings = [
        {"name": "Dated Fund", "flows": [(date(2025, 12, 1), D("-100000"))], "value": D("113220")},
        {"name": "Undated Fund", "flows": [], "value": D("50000")},
    ]
    res = portfolio_xirr(holdings, date(2026, 12, 1))
    assert res["included"] == ["Dated Fund"]
    assert res["excluded"] == [{"name": "Undated Fund", "needs": "transaction dates"}]
    assert abs(float(res["xirr"]) - 0.1322) < 0.001  # the dated holding alone
    assert display({"kind": "missing", "value": None, "marked": False,
                    "needs": "transaction dates"}) == "N/A (transaction dates needed)"


def test_holding_return_without_dates_is_missing():
    res = holding_return([], D("50000"), date(2026, 12, 1))
    assert res["kind"] == "missing" and res["value"] is None
    assert res["needs"] == "transaction dates"


def test_portfolio_xirr_with_no_dated_holdings_is_none():
    res = portfolio_xirr([{"name": "Undated Fund", "flows": [], "value": D("50000")}], date(2026, 12, 1))
    assert res["xirr"] is None
    assert res["included"] == []


# ---------- G15b replacement: part years show Modified Dietz, never annualised XIRR ----------

def _fy_year(**kw):
    year = {"fy": "FY 2026-27", "period": {"days": 100, "return": 5.0, "method": "Modified Dietz"},
            "xirr": {"PORTFOLIO": None}}
    year.update(kw)
    return {"client": {"name": "T", "date": "02 Dec 2026"}, "rows": [],
            "matrices": {"fy": {"years": [year]}}}


def test_g15b_part_year_with_modified_dietz_passes():
    assert check_gates(_fy_year()) == []


def test_g15b_part_year_with_annualised_xirr_fails():
    failures = check_gates(_fy_year(xirr={"PORTFOLIO": 5.0}))
    assert [f["gate"] for f in failures] == ["G15b"]
    assert "annualised" in failures[0]["message"]


def test_g15b_part_year_with_non_dietz_period_return_fails():
    failures = check_gates(_fy_year(period={"days": 100, "return": 5.0, "method": "XIRR"}))
    assert [f["gate"] for f in failures] == ["G15b"]
    assert "Modified Dietz" in failures[0]["message"]


# ---------- Bug 3 and Bug 4, at the enrich level ----------

def _enrich_row(**kw):
    from app.report.client_report import _make_row, enrich_and_compute_matrices

    row = _make_row(name="Test Fund", folio="123", invested=100000.0, value=120000.0, **kw)
    data = {"client": {"name": "T", "date": "02 Dec 2026"}, "rows": [row], "warnings": []}
    enrich_and_compute_matrices(data)
    return data, data["rows"][0]


def test_bug3_no_date_holding_gets_na_not_an_implied_date():
    data, r = _enrich_row(ann_ret=12.0)
    assert r["ann_ret"] is None
    assert r["needs"] == "transaction dates"
    assert r["from_date"] == ""  # no date was solved from the return
    assert data.get("xirr") is None  # left out of the portfolio XIRR
    assert any("no transaction dates" in w for w in data["warnings"])


def test_bug4_pms_row_keeps_provider_figure_and_gains_no_flow():
    from app.report.client_report import _make_row, enrich_and_compute_matrices

    row = _make_row(name="WealthSpectrum - Test PMS", folio="PMS1", invested=1000000.0, value=1500000.0,
                    ann_ret=15.0, asset_class="PMS", category="PMS Strategy",
                    from_date="2020-01-01", to_date="2026-12-01")
    data = {"client": {"name": "T", "date": "02 Dec 2026"}, "rows": [row], "warnings": []}
    enrich_and_compute_matrices(data)
    r = data["rows"][0]
    assert r["flows"] == []  # no single-contribution flow invented
    assert r["ann_ret"] == 15.0  # the provider figure stands
    assert data["xirr"] is None  # PMS is never pooled into the portfolio XIRR
    assert not any("assumes a single contribution" in w for w in data["warnings"])


# ---------- FY "new investments" means gross purchases ----------

def test_fy_new_investments_is_gross_purchases():
    from app.report.client_report import _fy_gross_new_investments

    data = {"matrices": {"fy": {
        "years": [
            {"fy": "FY 2024-25", "new": 80000.0, "bought": 100000.0, "sold": 20000.0, "cum_new": 80000.0},
            {"fy": "FY 2025-26", "new": 50000.0, "bought": 50000.0, "sold": 0.0, "cum_new": 130000.0},
        ],
        "net_new": 130000.0}}}
    _fy_gross_new_investments(data)
    years = data["matrices"]["fy"]["years"]
    assert [y["new"] for y in years] == [100000.0, 50000.0]  # gross purchases
    assert [y["new_net"] for y in years] == [80000.0, 50000.0]  # net kept apart
    assert [y["cum_new"] for y in years] == [100000.0, 150000.0]  # cumulative gross
    assert data["matrices"]["fy"]["net_new"] == 130000.0  # total row stays net investment
