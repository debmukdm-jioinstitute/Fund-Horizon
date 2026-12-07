"""Test harness for the Client XIRR Summary Report methodology.

Encodes the test-values table in docs/xirr/XIRR_METHODOLOGY.md. Tolerance:
0.02 points on a return, Rs 1 on a money total. All cases run on the
committed synthetic fixtures under tests/fixtures/xirr/ (invented names
only, no real client data), except the FundsIndia full-ledger case, which
runs against the real ledger ONLY as a local-only test gated on the
XIRR_SAMPLES env var (skip when unset). Nothing in this file reads a
client file from the repo.

Run from backend/ with: python -m pytest tests/test_xirr_methodology.py --noconftest -q
(--noconftest skips the suite-wide conftest, which boots the whole app;
this module only needs app.report.xirr.)
"""
from __future__ import annotations

import os
import subprocess
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from app.report.xirr import (
    PARSERS,
    absolute_return,
    classify,
    detect,
    direct_equity_guard,
    modified_dietz,
    parse_abakkus,
    parse_fundsindia,
    parse_fundsindia_ledger,
    parse_proaffluence_ledger,
    parse_prudent,
    prudent_printed_xirr,
    route_statement,
    xirr,
    xirr_from_ledger,
    xirr_from_prudent_lots,
)

FIX = Path(__file__).parent / "fixtures" / "xirr"
VAL_DATE = date(2026, 12, 1)
POINTS = 0.02  # methodology tolerance, in percentage points
RUPEE = Decimal("1")


def _pct(rate) -> float:
    return float(rate) * 100.0


def _text(name: str) -> str:
    return (FIX / name).read_text()


# ---------- methodology test-values table ----------

def test_fundsindia_full_ledger_local_only():
    """846 rows, 78 holdings, since-inception XIRR 8.11%.

    Local-only: needs XIRR_SAMPLES pointing at a folder holding the real
    FundsIndia full ledger PDF. Skipped everywhere else.
    """
    samples = os.environ.get("XIRR_SAMPLES")
    if not samples:
        pytest.skip("XIRR_SAMPLES not set; real-ledger case is local-only")
    pdfs = sorted(Path(samples).glob("*.pdf"))
    assert pdfs, f"no PDFs in XIRR_SAMPLES={samples}"
    for pdf in pdfs:
        out = subprocess.run(
            ["pdftotext", "-layout", str(pdf), "-"],
            capture_output=True, text=True, timeout=120,
        )
        if out.returncode != 0:
            continue
        text = out.stdout
        try:
            fmt = detect(text)
        except ValueError:
            continue
        if fmt != "fundsindia_ledger":
            continue
        rows, holdings = parse_fundsindia_ledger(text)
        assert len(rows) == 846, f"rows: {len(rows)}"
        assert len(holdings) == 78, f"holdings: {len(holdings)}"
        total = sum((Decimal(str(h["value"])) for h in holdings), Decimal("0"))
        assert abs(total - Decimal("81263214.67")) <= RUPEE, f"value: {total}"
        assert abs(_pct(xirr_from_ledger(rows, holdings)) - 8.11) <= POINTS
        return
    pytest.fail("no FundsIndia full ledger found in XIRR_SAMPLES")


def test_prudent_valuation_sample():
    """4 schemes, 60 lots, invested 1,500,000, value 1,630,571.90, XIRR 13.22% as printed."""
    text = _text("prudent_valuation.txt")
    assert detect(text) == "prudent"
    lots = parse_prudent(text)
    assert len(lots) == 60, f"lots: {len(lots)}"
    assert len({lot["scheme"] for lot in lots}) == 4
    invested = -sum((Decimal(str(lot["amount"])) for lot in lots), Decimal("0"))
    assert abs(invested - Decimal("1500000")) <= RUPEE, f"invested: {invested}"
    value = sum((Decimal(str(lot["value"])) for lot in lots), Decimal("0"))
    assert abs(value - Decimal("1630571.90")) <= RUPEE, f"value: {value}"
    ours = _pct(xirr_from_prudent_lots(lots, Decimal("1630571.90"), VAL_DATE))
    assert abs(ours - 13.22) <= POINTS, f"XIRR: {ours}"
    printed = prudent_printed_xirr(text)
    assert abs(printed - 13.22) <= POINTS, f"printed: {printed}"
    assert abs(ours - printed) <= POINTS, f"ours {ours} vs printed {printed}"


def test_fundsindia_valuation_sample():
    """304 lots, value 18,948,822.79, XIRR 10.09%."""
    text = _text("fundsindia_valuation.txt")
    assert detect(text) == "fundsindia"
    rows = parse_fundsindia(text)
    assert len(rows) == 304, f"lots: {len(rows)}"
    value = sum((Decimal(str(r["value"])) for r in rows), Decimal("0"))
    assert abs(value - Decimal("18948822.79")) <= RUPEE, f"value: {value}"
    got = _pct(xirr([(r["date"], r["amount"]) for r in rows],
                    closing_value=value, valuation_date=VAL_DATE))
    assert abs(got - 10.09) <= POINTS, f"XIRR: {got}"


def test_proaffluence_ledger_sample():
    """46 cash flows, value 1,339,787.23 on 01-12-2026, XIRR 16.33%."""
    text = _text("proaffluence_ledger.txt")
    assert detect(text) == "proaffluence_ledger"
    rows = parse_proaffluence_ledger(text)
    assert len(rows) == 46, f"rows: {len(rows)}"
    got = _pct(xirr([(r["date"], r["amount"]) for r in rows],
                    closing_value=Decimal("1339787.23"), valuation_date=VAL_DATE))
    assert abs(got - 16.33) <= POINTS, f"XIRR: {got}"


def test_proaffluence_sips_with_reversals_sample():
    """272 rows, net invested 3,300,000, XIRR 19.48% as printed by the platform."""
    text = _text("proaffluence_sips_reversals.txt")
    assert detect(text) == "proaffluence_ledger"
    rows = parse_proaffluence_ledger(text)
    assert len(rows) == 272, f"rows: {len(rows)}"
    reversals = [r for r in rows if "reversal" in r["type"].lower()]
    assert len(reversals) == 4, f"reversals: {len(reversals)}"
    assert all(r["amount"] > 0 for r in reversals), "a reversal must be a positive flow"
    net = -sum((Decimal(str(r["amount"])) for r in rows), Decimal("0"))
    assert abs(net - Decimal("3300000")) <= RUPEE, f"net invested: {net}"
    got = _pct(xirr([(r["date"], r["amount"]) for r in rows],
                    closing_value=Decimal("8353428.87"), valuation_date=VAL_DATE))
    assert abs(got - 19.48) <= POINTS, f"XIRR: {got}"


def test_fundsindia_ledger_fixture_parses():
    """Small synthetic full ledger: rows tie to holdings, XIRR computable."""
    text = _text("fundsindia_ledger.txt")
    assert detect(text) == "fundsindia_ledger"
    rows, holdings = parse_fundsindia_ledger(text)
    assert len(rows) == 5 and len(holdings) == 2
    assert abs(sum(float(h["value"]) for h in holdings) - 349859.95) <= 1
    assert xirr_from_ledger(rows, holdings) is not None


# ---------- xirr_core unit checks ----------

def test_xirr_exact_one_year():
    """-100,000 on 01-01-2021, +121,000 on 01-01-2022 is exactly 21%."""
    got = _pct(xirr([(date(2021, 1, 1), Decimal("-100000")),
                     (date(2022, 1, 1), Decimal("121000"))]))
    assert abs(got - 21.0) < 0.001


def test_xirr_needs_both_signs():
    with pytest.raises(ValueError):
        xirr([(date(2021, 1, 1), Decimal("-100000")),
              (date(2022, 1, 1), Decimal("-50000"))])


def test_modified_dietz_known_case():
    """100,000 at start, 100,000 added on 02-07-2021 (183 of 365 days
    remain, weight 183/365), 231,000 at end: gain 31,000 on a
    150,136.99 base is 20.6478%."""
    got = _pct(modified_dietz(Decimal("100000"), Decimal("231000"),
                              [(date(2021, 7, 2), Decimal("-100000"))],
                              date(2021, 1, 1), date(2022, 1, 1)))
    assert abs(got - 20.6478) < 0.01


def test_modified_dietz_no_flows():
    got = _pct(modified_dietz(Decimal("100000"), Decimal("121000"), [],
                              date(2021, 1, 1), date(2022, 1, 1)))
    assert abs(got - 21.0) < 0.001


def test_absolute_return_under_one_year():
    got = _pct(absolute_return(Decimal("100000"), Decimal("121000")))
    assert abs(got - 21.0) < 0.001


def test_decimal_money_not_float():
    """to_decimal keeps paise exact: 0.1 + 0.2 is 0.3, not float noise."""
    from app.report.xirr import to_decimal
    assert to_decimal(0.1) + to_decimal(0.2) == Decimal("0.3")


# ---------- classify order (methodology step 5) ----------

def test_classify_order_banking_psu_before_sector():
    sub, asset = classify("Test Banking and PSU Debt Fund - Growth")
    assert (sub, asset) == ("Banking and PSU", "Debt")


def test_classify_unknown_stops():
    with pytest.raises(ValueError):
        classify("Test Unclassifiable Mystery Scheme XYZ")


# ---------- unknown format stops the run (methodology step 3) ----------

def test_unknown_format_raises():
    with pytest.raises(ValueError):
        detect("This is not a statement at all, just some text.")


def test_unknown_format_routing_raises():
    with pytest.raises(ValueError):
        route_statement("Random bank statement text with no known markers.")


def test_prudent_printed_xirr_missing_raises():
    with pytest.raises(ValueError):
        prudent_printed_xirr("Client Wise Valuation Report\nno XIRR line here\n")


# ---------- PMS factsheets ----------

def test_wealthspectrum_pms_factsheet():
    fmt, result, routing = route_statement(_text("pms_wealthspectrum.txt"))
    assert fmt == "pms_factsheet"
    assert routing == {"kind": "pms", "return_basis": "IRR", "generic_table": False}
    assert result["contribution"] == 5000000.0
    assert result["withdrawal"] == 500000.0
    assert result["value"] == 5250000.0
    assert result["profit"] == 750000.0
    assert result["irr_since_inception"] == 12.34
    # absolute return, methodology step 9
    got = _pct(absolute_return(Decimal(str(result["contribution"])),
                               Decimal(str(result["value"])),
                               Decimal(str(result["withdrawal"]))))
    assert abs(got - 15.0) < 0.001


def test_abakkus_routes_to_pms_twrr_not_generic_table():
    """Bug 2: an Abakkus factsheet is a PMS account reporting TWRR."""
    fmt, result, routing = route_statement(_text("pms_abakkus.txt"))
    assert fmt == "abakkus_pms"
    assert detect(_text("pms_abakkus.txt")) == "abakkus_pms"
    assert routing["kind"] == "pms"
    assert routing["return_basis"] == "TWRR"
    assert routing["generic_table"] is False
    assert result["provider"] == "Abakkus"
    assert result["contribution"] == 10000000.0
    assert result["value"] == 12500000.0
    assert result["twrr_since_inception"] == 18.45
    # the same text must also parse through the PARSERS entry directly
    assert parse_abakkus(_text("pms_abakkus.txt"))["return_basis"] == "TWRR"
    assert PARSERS["abakkus_pms"] is parse_abakkus


# ---------- Bug 1: direct equity never matched to an MF scheme ----------

def test_direct_equity_row_never_matches_mf_scheme():
    """An INE ISIN is a listed share. Even when its name collides with a
    fund name (scheme_match says True), it stays Direct Equity and its
    AMFI scheme code is cleared."""
    row = {"name": "Test Flexi Cap Fund", "isin": "INE123A01001",
           "code": "123456", "asset_class": "Mutual Fund"}
    guarded = direct_equity_guard(row, scheme_match=lambda r: True)
    assert guarded["asset_class"] == "Direct Equity"
    assert guarded["category"] == "Direct Equity"
    assert guarded["code"] is None
    # the original row is untouched
    assert row["code"] == "123456"
    # a genuine MF row (INF ISIN) is not touched by the guard
    mf = {"name": "Test Flexi Cap Fund", "isin": "INF123456789",
          "code": "123456", "asset_class": "Mutual Fund"}
    assert direct_equity_guard(mf, scheme_match=lambda r: True)["code"] == "123456"
