"""v2/parse returns `unmatched` for schemes the classifier cannot place, so the
Client Report 2.0 confirm screen appears instead of the summary.

Regression test for the live 2026-12-07 failure: a synthetic FundsIndia ledger
PDF uploaded to the FundsIndia slot came back "No holdings found". Two causes:
1) the fixture's printed Gain/Loss (Rs. 448.20, the net-cash gain) did not tie
   under the old engine's reconciliation 5, which needs value less FIFO cost
   of the units still held (Rs. -980.39 here); the parse raised and produced
   zero rows. The fixture is corrected in place.
2) parse_v2 never classified rows at all, so `unmatched` was never returned
   and the confirm screen could never appear. parse_v2 now runs the step-5
   classifier over the parsed rows.

Synthetic scheme names only. No client files, names, PAN or account numbers.
"""
import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from app.api.crm_core import crm_user
from app.main import app

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "xirr" / "fundsindia_ledger.txt"

LEDGER_LINES = [
    "Wealth India Financial Services Private Limited",
    "Statement Date : 03/12/2026",
    "",
    "Transaction Details",
    "",
    "Account name(s) : Test Investor",
    "",
    "Folio Number : 123456789012",
    "Scheme Name : {scheme}  NAV as on 02/12/2026: 100.0000",
    "",
    "03/06/2024  New Investment  100,000.00  0.0000  0.0000  0.0000  100.0000  1,000.000  1,000.000",
    "05/08/2024  Additional Investment  50,000.00  0.0000  0.0000  0.0000  102.0000  490.196  1,490.196",
    "07/10/2024  Redemption  30,000.00  0.0000  0.0000  0.0000  105.0001  -285.714  1,204.482",
    "Current Unit Balance : 1,204.482",
    # Printed gain is value less FIFO cost of the units still held (reconciliation 5):
    # 714.286 units at 100.00 plus 490.196 at 102.00 is 121,428.59; 120,448.20 less
    # that is -980.39. The net-cash gain (448.20) does not tie and stops the run.
    "Current Market Value as on02/12/2026 : Rs. 120,448.20 Gain/Loss: Rs. -980.39",
    "",
]

UNMATCHED = "Test Quixotic Opportunities Fund - Growth"
MATCHED = "Test Flexi Cap Fund - Growth"


def _pdf(scheme: str) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setFont("Courier", 9)
    x, y = 36, 800
    for line in LEDGER_LINES:
        c.drawString(x, y, line.format(scheme=scheme))
        y -= 14
    c.save()
    return buf.getvalue()


def _parse(client, pdf: bytes):
    return client.post("/api/backoffice/client-report/v2/parse",
                       files={"files": ("synthetic.pdf", pdf)},
                       data={"slot": "fundsindia-ledger"})


@pytest.fixture()
def staff(monkeypatch, tmp_path):
    import app.api.client_report as api
    from app.report.xirr import rules as rules_mod

    monkeypatch.setattr(api, "default_rules_path", lambda: tmp_path / "rules.json")
    monkeypatch.setattr(api, "load_rules", lambda path=None: rules_mod.load_rules(tmp_path / "rules.json"))
    app.dependency_overrides[crm_user] = lambda: {"id": "staff-1", "role": "admin"}
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_corrected_fixture_ties_under_the_old_engine():
    """The fixture's first folio now parses through fi_ledger: its printed gain
    is value less FIFO cost, as a real FundsIndia statement prints it. (Only
    the first folio: the second folio's switch-in has no switch-out leg in the
    file, which the old engine's reconciliation 4 also requires. The new
    parser does not enforce that, so the fixture as a whole is still only
    valid for the new parser; the live check uses the first folio only.)"""
    from app.report import fi_ledger

    first_folio = FIXTURE.read_text().split("Folio Number : 987654321098")[0]
    (holding,) = fi_ledger.parse(first_folio)
    assert holding["units"] == 1_204.482 and holding["value"] == 120_448.20


def test_v2_parse_returns_unmatched_for_unknown_scheme(staff):
    r = _parse(staff, _pdf(UNMATCHED))
    assert r.status_code == 200, r.text
    d = r.json()
    assert len(d["rows"]) == 1
    assert d["unmatched"] == [UNMATCHED]
    assert d["audit_id"]  # the stopped run is still audited


def test_v2_parse_returns_no_unmatched_for_known_scheme(staff):
    r = _parse(staff, _pdf(MATCHED))
    assert r.status_code == 200, r.text
    d = r.json()
    assert len(d["rows"]) == 1
    assert d["unmatched"] == []


def test_confirm_then_reparse_classifies(staff):
    """The confirm screen's flow end to end: confirm the name, rebuild, no stop."""
    assert _parse(staff, _pdf(UNMATCHED)).json()["unmatched"] == [UNMATCHED]
    rule = {"rules": [{"schemeName": UNMATCHED, "pattern": f"^{UNMATCHED}$",
                       "subcategory": "Flexi Cap", "assetClass": "Equity"}]}
    r = staff.post("/api/backoffice/client-report/v2/classify/confirm", json=rule)
    assert r.status_code == 200, r.text
    d = _parse(staff, _pdf(UNMATCHED)).json()
    assert d["unmatched"] == [] and len(d["rows"]) == 1
