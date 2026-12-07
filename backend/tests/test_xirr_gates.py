"""Tests for the Client XIRR Summary Report reconciliation gates (methodology step 4).

Covers gates G4a (dated lines equal parsed rows), G4b (ProAffluence opening
balance zero), G4c (Prudent lot totals) and G4d (Prudent XIRR within 0.02
points of the printed figure), plus the fi_ledger reuse wrapper and the
check_gates wiring. Every failure cites file, page and row.

Run from backend/ with: python -m pytest tests/test_xirr_gates.py --noconftest -q
using a venv with the full app dependencies (the fi_ledger wrapper imports
app.engine.cas). Fixtures are synthetic only; no client data.
"""
from __future__ import annotations

import re

from app.report.gates import (
    check_fundsindia_ledger,
    check_gates,
    check_reconciliation,
    gate_dated_lines,
    gate_proaffluence_opening,
    gate_prudent_totals,
    gate_prudent_xirr,
)

FILE = "statement.pdf"


# ---------- G4a: dated lines equal parsed rows ----------

def test_g4a_matching_counts_pass():
    assert gate_dated_lines(FILE, 846, 846) == []


def test_g4a_mismatch_fails_citing_file_and_counts():
    failures = gate_dated_lines(FILE, 846, 844, page=3)
    assert len(failures) == 1
    f = failures[0]
    assert f["gate"] == "G4a"
    assert FILE in f["row"] and "p. 3" in f["row"]
    assert f["expected"] == 846 and f["actual"] == 844


# ---------- G4b: ProAffluence opening balance zero ----------

def test_g4b_zero_opening_passes():
    assert gate_proaffluence_opening(FILE, "Test Flexi Cap Fund", 0.0) == []


def test_g4b_nonzero_opening_fails_citing_scheme():
    failures = gate_proaffluence_opening(FILE, "Test Flexi Cap Fund", 135.4333, page=1)
    assert len(failures) == 1
    f = failures[0]
    assert f["gate"] == "G4b"
    assert "Test Flexi Cap Fund" in f["row"] and FILE in f["row"] and "p. 1" in f["row"]
    assert f["actual"] == 135.4333


# ---------- G4c: Prudent lot totals ----------

def _lots(amount=1500000.0, units=10000.0, value=1630571.90):
    return {"amount": amount, "units": units, "value": value}


def test_g4c_matching_totals_pass():
    printed = {"amount": 1500000.0, "units": 10000.0, "value": 1630571.90}
    assert gate_prudent_totals(FILE, "Test Flexi Cap Fund", _lots(), printed) == []


def test_g4c_amount_off_by_more_than_a_rupee_fails():
    printed = {"amount": 1500002.0, "units": 10000.0, "value": 1630571.90}
    failures = gate_prudent_totals(FILE, "Test Flexi Cap Fund", _lots(), printed, page=2)
    assert len(failures) == 1
    f = failures[0]
    assert f["gate"] == "G4c"
    assert "Test Flexi Cap Fund" in f["row"] and "p. 2" in f["row"]
    assert "amount" in f["message"]


def test_g4c_value_within_a_rupee_passes():
    printed = {"amount": 1500000.0, "units": 10000.0, "value": 1630572.50}
    assert gate_prudent_totals(FILE, "Test Flexi Cap Fund", _lots(), printed) == []


def test_g4c_units_off_fails():
    printed = {"amount": 1500000.0, "units": 10005.0, "value": 1630571.90}
    failures = gate_prudent_totals(FILE, "Test Flexi Cap Fund", _lots(), printed)
    assert len(failures) == 1
    assert "units" in failures[0]["message"]


# ---------- G4d: Prudent XIRR within 0.02 points of printed ----------

def test_g4d_matching_xirr_passes():
    assert gate_prudent_xirr(FILE, printed_xirr=13.22, computed_xirr=13.22) == []


def test_g4d_exactly_on_threshold_passes():
    assert gate_prudent_xirr(FILE, printed_xirr=13.22, computed_xirr=13.24) == []


def test_g4d_just_over_threshold_fails():
    failures = gate_prudent_xirr(FILE, printed_xirr=13.22, computed_xirr=13.25, page=1)
    assert len(failures) == 1
    f = failures[0]
    assert f["gate"] == "G4d"
    assert FILE in f["row"] and "p. 1" in f["row"]
    assert f["expected"] == 13.22 and f["actual"] == 13.25


def test_g4d_missing_printed_xirr_fails():
    failures = gate_prudent_xirr(FILE, printed_xirr=None, computed_xirr=13.22)
    assert len(failures) == 1
    assert "printed" in failures[0]["message"].lower()


def test_g4d_missing_computed_xirr_fails():
    failures = gate_prudent_xirr(FILE, printed_xirr=13.22, computed_xirr=None)
    assert len(failures) == 1
    assert "recomput" in failures[0]["message"].lower()


# ---------- orchestrator ----------

def _clean_records():
    return [
        {"file": "fundsindia.pdf", "kind": "fundsindia_ledger", "dated_lines": 10, "parsed_rows": 10},
        {"file": "proaffluence.pdf", "kind": "proaffluence_ledger",
         "dated_lines": 46, "parsed_rows": 46,
         "opening_balances": [{"scheme": "Test Flexi Cap Fund", "units": 0.0, "page": 1}]},
        {"file": "prudent.pdf", "kind": "prudent",
         "prudent": {
             "schemes": [{"scheme": "Test Flexi Cap Fund", "folio": "11111111", "page": 1,
                          "lots": _lots(), "printed": {"amount": 1500000.0, "units": 10000.0, "value": 1630571.90}}],
             "grand_lots": _lots(), "grand_printed": {"amount": 1500000.0, "value": 1630571.90},
             "printed_xirr": 13.22, "computed_xirr": 13.22}},
    ]


def test_check_reconciliation_clean_passes():
    assert check_reconciliation(_clean_records()) == []


def test_check_reconciliation_reports_each_bad_file():
    records = _clean_records()
    records[0]["parsed_rows"] = 9
    records[2]["prudent"]["computed_xirr"] = 13.30
    failures = check_reconciliation(records)
    gates = {f["gate"] for f in failures}
    assert gates == {"G4a", "G4d"}
    assert all("fundsindia.pdf" in f["row"] or "prudent.pdf" in f["row"] for f in failures)


def test_check_reconciliation_ignores_unknown_kind_fields():
    assert check_reconciliation([{"file": "other.pdf", "kind": "folio_wise"}]) == []


# ---------- fi_ledger reuse: a tying ledger passes, a broken one fails ----------

LEDGER = """Wealth India Financial Services Private Limited
Statement Date : 03/12/2026

Transaction Details

Account name(s) : Test Investor

Folio Number : 123456789012
Scheme Name : Test Flexi Cap Fund - Growth  NAV as on 02/12/2026: 120.0000

03/06/2024  New Investment  100,000.00  0.0000  0.0000  0.0000  100.0000  1,000.000  1,000.000
Current Unit Balance : 1,000.000
Current Market Value as on02/12/2026 : Rs. 120,000.00 Gain/Loss: Rs. 20,000.00
"""


def test_check_fundsindia_ledger_tying_passes():
    assert check_fundsindia_ledger(LEDGER, "fundsindia.pdf") == []


def test_check_fundsindia_ledger_unit_break_fails_citing_file():
    broken = LEDGER.replace("1,000.000  1,000.000", "1,000.000  999.000")
    failures = check_fundsindia_ledger(broken, "fundsindia.pdf")
    assert len(failures) == 1
    assert failures[0]["gate"] == "G4"
    assert "fundsindia.pdf" in failures[0]["row"]


def test_check_fundsindia_ledger_unparsed_dated_line_fails():
    broken = LEDGER + "04/06/2024  Mystery Type  5,000.00  0.0000  0.0000  0.0000  100.0000  50.000  1,050.000\n"
    failures = check_fundsindia_ledger(broken, "fundsindia.pdf")
    assert failures
    assert failures[0]["gate"] == "G4"


# ---------- check_gates wiring ----------

def test_check_gates_runs_reconciliation_records():
    data = {
        "client": {"date": "02 Dec 2026"},
        "rows": [],
        "reconciliation": [{"file": "fundsindia.pdf", "kind": "fundsindia_ledger",
                            "dated_lines": 5, "parsed_rows": 4}],
    }
    failures = check_gates(data)
    assert any(f["gate"] == "G4a" for f in failures)


def test_check_gates_passes_without_reconciliation_records():
    data = {"client": {"date": "02 Dec 2026"}, "rows": []}
    assert check_gates(data) == []


# ---------- parse_files surfacing: file, page and reconciliation record ----------

def test_scheme_page_map():
    from app.report.client_report import _scheme_page_map

    pages = ["cover\n", "Scheme Name : Alpha Fund  NAV as on 02/12/2026: 100.0\n",
             "Scheme Name : Beta Fund  NAV as on 02/12/2026: 50.0\n"]
    found = _scheme_page_map(pages, re.compile(r"Scheme Name\s*:\s*(?P<name>.+?)\s{2,}NAV as on"))
    assert found == {"Alpha Fund": 2, "Beta Fund": 3}
    assert _scheme_page_map([], re.compile(r"(?P<name>x)")) == {}


PRUDENT_TEXT = """Prudent Corporate Advisory Services Ltd
Client Wise Valuation Report
Client Wise Valuation Report of Test Investor as on 01 Dec 2026
Tran Date
Invested Amount 50,000.00
Current Amount 62,375.50
XIRR-Since Beginning: 13.22%

Test Flexi Cap Fund - Growth # ISIN: INF111111111 # Folio: 11111111 # NAV Date: 01 Dec 26
05 Mar 2025 Purchase 25,000.00 0.00 120.0000 208.3333 150.0000 31,250.00 0.00 100 0.00 0.00 25.00 10.00
15 May 2025 Purchase 25,000.00 0.00 120.4800 207.5033 150.0000 31,125.50 0.00 100 0.00 0.00 24.50 10.00
Total 50,000.00 0.00 120.0000 415.8366 150.0000 62,375.50 0.00 0.00 0.00 24.75 10.00
"""


def test_parse_client_wise_keeps_scheme_total_and_printed_xirr():
    from app.report.client_report import parse_client_wise

    cw = parse_client_wise(PRUDENT_TEXT)
    assert cw is not None
    assert cw["xirr"] == 13.22
    assert cw["reported_invested"] == 50000.00
    assert cw["reported_value"] == 62375.50
    assert cw["scheme_totals"][0]["total_amount"] == 50000.00
    assert cw["rows"][0]["invested"] == 50000.00


def test_extract_prudent_builds_reconciliation_record():
    import io

    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    from app.report.client_report import _extract_universal_file
    from app.report.gates import check_reconciliation

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setFont("Courier", 9)
    y = 800
    for ln in PRUDENT_TEXT.splitlines():
        c.drawString(40, y, ln)
        y -= 12
    c.save()

    res = _extract_universal_file("prudent.pdf", buf.getvalue())
    assert res["kind"] == "client_wise"
    assert res["rows"][0]["source_file"] == "prudent.pdf"
    assert res["rows"][0]["basis"] == "units_held"
    rec = res["reconciliation"]
    assert rec["kind"] == "prudent"
    assert rec["prudent"]["grand_lots"] == {"amount": 50000.0, "units": 415.8366, "value": 62375.5}
    assert rec["prudent"]["printed_xirr"] == 13.22
    # lots tie the printed totals, so the totals gate passes on this record
    assert check_reconciliation([dict(rec, prudent={**rec["prudent"], "computed_xirr": 13.22})]) == []


def test_extract_ledger_builds_reconciliation_record():
    import io

    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    from app.report.client_report import _extract_universal_file

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setFont("Courier", 9)
    y = 800
    for ln in LEDGER.splitlines():
        c.drawString(40, y, ln)
        y -= 12
    c.save()

    res = _extract_universal_file("fundsindia.pdf", buf.getvalue())
    assert res["kind"] == "fundsindia_ledger"
    assert res["rows"][0]["source_file"] == "fundsindia.pdf"
    assert res["rows"][0]["source_page"] == 1
    assert res["reconciliation"] == {"file": "fundsindia.pdf", "kind": "fundsindia_ledger",
                                     "dated_lines": 1, "parsed_rows": 1}
