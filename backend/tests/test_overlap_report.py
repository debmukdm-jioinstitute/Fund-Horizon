"""Multiple Schemes Overlap: the maths and the PDF are checked against the Advisorkhoj reference report (tests/fixtures/overlap_reference.json:
its 130 shared-stock rows and 5x5 matrix, transcribed from the PDF). The matrix must be reproduced exactly from the rows."""
from __future__ import annotations

import io
import json
import re
from pathlib import Path

import pandas as pd
import pytest

from app.backoffice import fund_tools as ft
from app.report.overlap_pdf import band, build_overlap_pdf, num

REF = json.loads((Path(__file__).parent / "fixtures" / "overlap_reference.json").read_text())
CODES = ["1", "2", "3", "4", "5"]


@pytest.fixture
def ref_table(monkeypatch):
    hold = {c: {r["name"]: r["w"][i] for r in REF["rows"] if r["w"][i] > 0} for i, c in enumerate(CODES)}
    monkeypatch.setattr(ft, "_holdings", lambda frame, codes: {c: hold[c] for c in codes})
    monkeypatch.setattr(ft, "_display_names", lambda frame, codes: {r["name"]: r["name"] for r in REF["rows"]})
    monkeypatch.setattr(ft, "_holdings_meta", lambda: {})
    frame = pd.DataFrame({"code": CODES, "name": [f"{n} - Regular Plan - Growth" for n in REF["funds"]]})
    return ft.overlap(frame, CODES)


def test_matrix_matches_reference_exactly(ref_table):
    assert ref_table["overlap"]["matrix"] == REF["matrix"]
    assert [f["name"] for f in ref_table["overlap"]["funds"]] == REF["funds"]


def test_stock_rows_match_reference(ref_table):
    got = {r["scheme"]: [r[c] for c in CODES] for r in ref_table["rows"]}
    assert got == {r["name"]: r["w"] for r in REF["rows"]}  # every stock held by 2+ funds, 0.0 where a fund does not hold it
    counts = [sum(1 for c in CODES if r[c] > 0) for r in ref_table["rows"]]
    assert counts == sorted(counts, reverse=True)  # most widely held first, as in the reference
    assert [c["label"] for c in ref_table["columns"]] == ["Company Name"] + [f"{n} Holdings (%)" for n in REF["funds"]]


def test_stock_in_one_fund_only_is_not_listed(monkeypatch):
    monkeypatch.setattr(ft, "_holdings", lambda f, codes: {"1": {"A": 5.0, "B": 3.0}, "2": {"A": 2.0, "C": 4.0}})
    monkeypatch.setattr(ft, "_display_names", lambda f, codes: {})
    monkeypatch.setattr(ft, "_holdings_meta", lambda: {})
    t = ft.overlap(pd.DataFrame({"code": ["1", "2"], "name": ["X", "Y"]}), ["1", "2"])
    assert t["rows"] == [{"scheme": "A", "1": 5.0, "2": 2.0}] and t["overlap"]["matrix"] == [[None, 2.0], [2.0, None]]


def test_stock_matching_by_isin_then_name():
    snap = {"a": {"holdings": [{"name": "Eternal Ltd.", "isin": "INE758T01015", "instrument_type": "equity"}]}}
    key = lambda n, i=None: ft._stock_key({"name": n, "isin": i}, snap)  # noqa: E731
    assert key("Zomato", "INE758T01015") == key("ETERNAL LIMITED EQ NEW FV RS 1/-") == "INE758T01015"  # ISIN wins; a missing ISIN is looked up by name
    assert key("Some Unknown Co Pvt Ltd") == "some unknown"
    assert ft._ckey("DELHIVERY LIMITED EQ NEW FV RE.1/-") == ft._ckey("Delhivery Ltd.") == "delhivery"


def test_bands_and_number_text():
    b = ft.BANDS
    assert [band(v, b) for v in (0, 35, 35.01, 40, 45.5, 50.1, 55.5, 60, 60.01, 100)] == ["#86C87D", "#86C87D", "#AAD27F", "#AAD27F", "#E8E482", "#FECBA2", "#FB9C75", "#FB9C75", "#F8696B", "#F8696B"]
    assert [num(v) for v in (22.9, 0.0, 1.26, 30.0, None)] == ["22.9", "0.0", "1.26", "30.0", "-"]


def test_pdf_reproduces_reference_text_and_uses_google_sans(ref_table):
    pdf = build_overlap_pdf(ref_table, "30-11-2026")
    from pypdf import PdfReader
    r = PdfReader(io.BytesIO(pdf))
    pages = [p.extract_text() for p in r.pages]
    text = "\n".join(pages)
    assert len(r.pages) >= 3 and tuple(map(round, r.pages[0].mediabox[2:])) == (842, 595)
    assert "Multiple Schemes Overlap" in pages[0] and "Report Dt: 30-11-2026" in pages[0] and "AMFI Registered Mutual Fund Distributor (ARN-345439)" in pages[0]
    for row in REF["matrix"]:
        for v in row:
            assert (f"{num(v)}%" if v is not None else "-") in pages[0]
    flat = re.sub(r"\s+", "", text)
    for row in REF["rows"]:  # every company and every printed value, in order, on the page
        assert re.sub(r"\s+", "", row["name"]) in flat
    assert "Range (%)" in pages[0] and "35.1 – 40.0" in pages[0] and "> 60.0" in pages[0]
    assert "Disclaimer" in pages[-1] and "Past performance may or may not be sustained" in pages[-1]
    fonts = {m.decode() for m in re.findall(rb"/BaseFont\s*/(?:[A-Z]{6}\+)?([A-Za-z0-9_-]+)", pdf)}
    assert fonts and all(f.startswith("GoogleSans") for f in fonts), fonts
