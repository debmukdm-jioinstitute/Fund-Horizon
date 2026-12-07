"""Lumpsum investment proposal: rules copied from the original tool, checked against its captured output."""
from __future__ import annotations

import pytest

from app.backoffice import investment_proposal as ip
from tests.test_backoffice_compare import _create_staff, _login_staff


def test_allocation_grid_matches_original():
    # Moderate, 10 years (captured from the original): hybrid-aggressive 30, large 30, flexi 15, mid 10, large&mid 15.
    assert ip.allocation(1_000_000, 10, "Moderate") == {"hagg": 30, "large": 30, "flexi": 15, "mid": 10, "lmc": 15}
    assert ip.allocation(1_000_000, 1, "Aggressive") == {"liquid": 20, "short": 80}
    assert ip.allocation(1_000_000, 3, "Conservative") == {"short": 40, "hcons": 40, "large": 20}
    assert ip.allocation(1_000_000, 20, "Aggressive") == {"mid": 20, "small": 20, "flexi": 30, "lmc": 30}
    for risk in ip.RISKS:
        for y in (1, 2, 3, 4, 5, 7, 8, 15, 16):
            assert sum(ip.allocation(1_000_000, y, risk).values()) == 100


def test_small_amounts_collapse_into_fewer_categories_and_still_total_100():
    for amt, n in ((8_000, 1), (12_000, 2), (20_000, 3), (50_000, 4), (50_001, 5)):
        mix = ip.allocation(amt, 10, "Moderate")
        assert len(mix) == n and sum(mix.values()) == 100
    assert ip.allocation(8_000, 10, "Moderate") == {"hagg": 100}  # mid -> large&mid -> flexi -> large -> hybrid, chained as in the original


def test_lumpsum_value_matches_original_capture():
    # Original: 12.50% on Rs.10,00,000 for 10 years -> 32,47,322; its server calc at 11.5% -> 29,69,947.
    for rate, want in ((12.5, 3_247_322), (11.5, 2_969_947)):
        row = [{"amount": 1_000_000, "sip": 0, "exp_ret": rate}]
        assert ip._project("lumpsum", row, 10, rate, 0, 0)["fv"] == pytest.approx(want, abs=1)


def test_validation():
    with pytest.raises(ip.ProposalError):
        ip.allocation(1000, 10, "Moderate")
    with pytest.raises(ip.ProposalError):
        ip.allocation(100_000, 0, "Moderate")
    with pytest.raises(ip.ProposalError):
        ip.allocation(100_000, 10, "Wild")


def _client():
    return None


def test_api_suggest_result_pdf(client):
    _login_staff(client, _create_staff())
    r = client.post("/api/backoffice/investment-proposal/suggest", json={"amount": 1_000_000, "years": 10, "risk": "Moderate"})
    assert r.status_code == 200, r.text
    rows = r.json()["rows"]
    assert sum(x["amount"] for x in rows) == 1_000_000 and len(rows) >= 5
    assert all(x["amount"] > 0 for x in rows)
    one = client.get(f"/api/backoffice/investment-proposal/scheme/{rows[0]['code']}").json()
    assert one["name"] == rows[0]["name"] and one["exp_ret"] == rows[0]["exp_ret"]
    assert client.get("/api/backoffice/investment-proposal/scheme/99999999").status_code == 422
    body = {"years": 10, "rows": [{"code": x["code"], "amount": x["amount"], "exp_ret": x["exp_ret"]} for x in rows], "client": "Test"}
    res = client.post("/api/backoffice/investment-proposal/result", json=body).json()
    assert res["amount"] == 1_000_000
    assert res["future_value"] == sum(round(x["amount"] * (1 + x["exp_ret"] / 100) ** 10) for x in res["schemes"])
    assert abs(sum(x["alloc_pct"] for x in res["schemes"]) - 100) < 0.1
    assert sum(x["pct"] for x in res["category"]) == pytest.approx(100, abs=0.1)
    pdf = client.post("/api/backoffice/investment-proposal/pdf", json={**body, "risk": "Moderate", "purpose": "Wealth"})
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF") and len(pdf.content) > 5000
    # exceeding the proposal amount and unknown / duplicate schemes are refused with a readable reason
    over = client.post("/api/backoffice/investment-proposal/result", json={**body, "amount": 500_000})
    assert over.status_code == 422 and "exceeds" in over.json()["detail"]
    bad = client.post("/api/backoffice/investment-proposal/result", json={"years": 5, "rows": [{"code": "99999999", "amount": 1000, "exp_ret": 8}]})
    assert bad.status_code == 422
    dup = client.post("/api/backoffice/investment-proposal/result", json={"years": 5, "rows": [body["rows"][0], body["rows"][0]]})
    assert dup.status_code == 422 and "twice" in dup.json()["detail"]
    small = client.post("/api/backoffice/investment-proposal/suggest", json={"amount": 8000, "years": 10, "risk": "Moderate"}).json()
    assert len(small["rows"]) == 1 and small["rows"][0]["amount"] == 8000


def test_mode_math():
    i = 1.12 ** (1 / 12) - 1
    assert ip._sip_fv(10_000, 12, 12) == pytest.approx(10_000 * 0.12 / i * (1 + i))
    assert ip._sip_fv(1000, 0, 12) == 12_000
    rows = [{"amount": 0, "sip": 10_000, "exp_ret": 12}]
    assert ip._project("sip", rows, 1, 12, 0, 0)["fv"] == round(ip._sip_fv(10_000, 12, 12))
    lump = [{"amount": 1_000_000, "sip": 0, "exp_ret": 12}]
    assert ip._project("swp", lump, 10, 12, 5_000, 0)["fv"] > 0
    r = ip._project("swp", lump, 10, 12, 20_000, 0)
    assert r["fv"] == 0 and r["months"] < r["planned"] and r["withdrawn"] > 1_000_000
    assert ip._project("stp", [{"amount": 120_000, "sip": 0, "exp_ret": 0}], 1, 0, 0, 0)["fv"] == 120_000
    with pytest.raises(ip.ProposalError):
        ip.check("swp", 100_000, 0, 200_000, 5)
    with pytest.raises(ip.ProposalError):
        ip.check("sip", 0, 100, 0, 5)
    with pytest.raises(ip.ProposalError):
        ip.check("nope", 100_000, 0, 0, 5)


def test_api_all_modes(client):
    _login_staff(client, _create_staff())
    u = "/api/backoffice/investment-proposal"
    cases = {"lumpsum": {"amount": 500_000}, "sip": {"sip": 10_000}, "stp": {"amount": 600_000}, "swp": {"amount": 2_000_000},
             "lumpsum_sip": {"amount": 500_000, "sip": 10_000}}
    money = lambda t: int(t.replace(",", "").replace("₹", ""))  # noqa: E731
    for mode, extra in cases.items():
        s = client.post(f"{u}/suggest", json={"mode": mode, "years": 10, "risk": "Moderate", **extra}).json()
        rows = s["rows"]
        assert sum(x["amount"] for x in rows) == extra.get("amount", 0) and sum(x["sip"] for x in rows) == extra.get("sip", 0), mode
        assert (s["source"] is not None) == (mode == "stp")
        body = {"mode": mode, "years": 10, "withdraw": 10_000 if mode == "swp" else 0, "source": (s["source"] or {}).get("code"),
                "rows": [{"code": x["code"], "amount": x["amount"], "sip": x["sip"], "exp_ret": x["exp_ret"]} for x in rows], **extra}
        res = client.post(f"{u}/result", json=body)
        assert res.status_code == 200, (mode, res.text)
        d = res.json()
        rep = d["report"]
        assert d["curve"][0]["year"] == 0 and d["curve"][-1]["value"] == d["future_value"], mode  # chart ends where the headline figure does
        flow = rep["cashflow"]["rows"]
        assert len(flow) == 120 and money(flow[-1][4]) == d["future_value"], mode  # cash flow ends there too
        table = rep["schemes"]
        assert len(table["head"]) == len(table["rows"][0]) == 6 + len(table["total"]), mode
        if mode != "swp":  # rows add up to the total
            assert sum(money(r[-1]) for r in table["rows"]) == money(table["total"][-1]) == d["future_value"], mode
        if mode == "swp":  # corpus + gain - withdrawals = what is left
            assert sum(money(r[3]) - money(r[2]) for r in flow) + extra["amount"] == d["future_value"]
        assert len(rep["history"]) == (2 if mode == "lumpsum_sip" else 1), mode
        assert (rep["topup"] is not None) == (mode in ("sip", "lumpsum_sip")), mode
        for risk in ("", "Moderately Aggressive"):
            pdf = client.post(f"{u}/pdf", json={**body, "client": "T <x>", "purpose": "HOME " * 60, "risk": risk})
            assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF"), (mode, pdf.text)
    assert client.post(f"{u}/result", json={**body, "mode": "swp", "withdraw": 0}).status_code == 422


def test_sip_report_matches_reference_presentation():
    # Reference: 4 x Rs.1,00,000 a month, 15 years, 12%.
    rows = [{"amount": 0, "sip": 100_000, "exp_ret": 12.0} for _ in range(4)]
    x = ip._project("sip", rows, 15, 12, 0, 0)
    assert x["rows"][0] == pytest.approx(47_593_140, abs=5) and x["fv"] == pytest.approx(190_372_560, abs=20)
    money = lambda t: int(t.replace(",", ""))  # noqa: E731
    flow = ip._cashflow("sip", rows, 15, 12, 0, 0)["rows"]
    assert money(flow[0][4]) == pytest.approx(403_795, abs=2) and money(flow[1][4]) == pytest.approx(811_422, abs=2) and len(flow) == 180
    top = ip._topup(rows, 15, x["fv"])
    c = top["chart"]
    assert c[1]["invested"] == pytest.approx(103_577_105, abs=2) and c[1]["fv"] == pytest.approx(247_643_620, abs=50)
    assert c[3]["fv"] == pytest.approx(453_380_192, abs=100) and top["rows"][3][-1] == "138.15"


def test_standard_conventions(monkeypatch):
    from app.backoffice import fund_performance as fp
    # SWP and STP compound like SIP and lumpsum: twelve months equal the annual rate.
    row = [{"amount": 1_000_000, "sip": 0, "exp_ret": 12.0}]
    assert ip._project("swp", row, 1, 12, 0.000001, 0)["fv"] == pytest.approx(1_120_000, abs=2)
    # Historical returns run month-end to month-end; the running month is ignored.
    idx = ip.pd.date_range("2024-01-31", periods=36, freq="ME")  # ends 31-12-2026, still running
    nav = ip.pd.Series([100 * 1.12 ** (i / 12) for i in range(35)] + [1.0], index=idx)
    monkeypatch.setattr(fp, "_nav", lambda code: nav)
    for sip in (False, True):
        one = ip._history("x", ip.pd.Timestamp("2026-12-06"), sip)[0]
        assert one["rate"] == pytest.approx(12, abs=0.05) and one["invested"] == (120_000 if sip else 10_000)
