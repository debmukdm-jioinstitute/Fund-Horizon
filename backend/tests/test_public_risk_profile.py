import pytest


@pytest.fixture(autouse=True)
def _fresh_rate_limit():
    from app.api.auth import _AUTH_ATTEMPTS
    _AUTH_ATTEMPTS.clear()  # these tests make many anonymous calls from one IP


def _body(token, **over):
    b = {
        "token": token, "name": "Asha Rao", "email": "asha@example.com", "phone": "9876543210", "consent": True,
        "age": 35, "employment_type": "salaried_private", "monthly_income": 120000, "monthly_expenses": 50000,
        "answers": {f"q{i}": 2 for i in range(1, 11)},
    }
    return {**b, **over}


def _staff_link(client, monkeypatch, **over):
    """Sign in as an RM and make a client link; returns (token, lead_id, rm_id)."""
    import hashlib, secrets
    from datetime import UTC, datetime, timedelta
    from app.db import sqlite
    monkeypatch.setenv("EMAIL_UNSUB_SECRET", "test-secret")
    rm = sqlite.create_customer(name="RM", email="rm@example.com", mobile="9810000001", password_hash="x", role="rm")
    tok = secrets.token_urlsafe(32)
    sqlite.create_auth_session(rm["id"], hashlib.sha256(tok.encode()).hexdigest(), (datetime.now(UTC) + timedelta(days=1)).isoformat())
    client.cookies.set("fh_session", tok)
    r = client.post("/api/crm/risk-links", json={"name": "Asha Rao", **over})
    assert r.status_code == 201, r.text
    client.cookies.clear()  # from here on the caller is the anonymous client
    return r.json()["path"].split("t=")[1], r.json()["lead_id"], rm["id"]


def test_risk_link_flow_fills_crm_and_is_single_use(client, monkeypatch):
    from app.repo_crm_core import get_crm_repository
    token, lead_id, rm_id = _staff_link(client, monkeypatch, mobile="9876543210")
    assert client.get(f"/api/crm/public/risk-link/{token}").json()["name"] == "Asha Rao"
    r = client.post("/api/crm/public/risk-profile", json=_body(token))
    assert r.status_code == 200, r.text
    assert r.headers["content-type"] == "application/pdf" and r.content.startswith(b"%PDF")
    repo = get_crm_repository()
    lead = repo.get_lead(lead_id)
    assert lead["status"] == "converted" and lead["assigned_rm_id"] == rm_id and lead["email"] == "asha@example.com"
    kinds = [a["kind"] for a in repo.list_activities(lead_id=lead_id)] if hasattr(repo, "list_activities") else []
    assert "review" in kinds
    assert client.post("/api/crm/public/risk-profile", json=_body(token)).status_code == 410  # link is single use
    assert client.get(f"/api/crm/public/risk-link/{token}").status_code == 410


def test_risk_link_rejects_forged_expired_and_bad_input(client, monkeypatch):
    token, lead_id, _ = _staff_link(client, monkeypatch)
    assert client.post("/api/crm/public/risk-profile", json=_body(token[:-1] + ("0" if token[-1] != "0" else "1"))).status_code == 410
    assert client.post("/api/crm/public/risk-profile", json=_body("junk")).status_code == 410
    assert client.post("/api/crm/public/risk-profile", json=_body(token, consent=False)).status_code == 422
    assert client.post("/api/crm/public/risk-profile", json=_body(token, answers={"q1": 1})).status_code == 422
    exp = 1  # long past; sign it properly so only expiry is at fault
    from app.api.crm_core import _risk_link_sig
    assert client.get(f"/api/crm/public/risk-link/{lead_id}.{exp}.{_risk_link_sig(lead_id, exp)}").status_code == 410


def test_risk_links_need_staff_session_and_a_secret(client, monkeypatch):
    monkeypatch.setenv("EMAIL_UNSUB_SECRET", "test-secret")
    assert client.post("/api/crm/risk-links", json={"name": "Asha Rao"}).status_code == 401


def test_public_plan_lead_saves_once_and_emails(client, monkeypatch):
    import base64
    from app.api import crm_core
    sent = []
    monkeypatch.setattr(crm_core, "send_email", lambda to, subject, text, attachments=None, **kw: sent.append((to, attachments)))
    b = {"name": "Ravi Kumar", "email": "ravi@example.com", "phone": "9876543299", "consent": True, "plan": {"Style": "Moderate"}}
    pdf = base64.b64encode(b"%PDF-1.4 test").decode()
    assert client.post("/api/crm/public/plan-lead", json=b).json() == {"emailed": False, "error": None}
    r = client.post("/api/crm/public/plan-lead", json={**b, "recorded": True, "pdf_base64": pdf})
    assert r.json()["emailed"] is True and sent[0][0] == "ravi@example.com"
    assert client.post("/api/crm/public/plan-lead", json={**b, "pdf_base64": base64.b64encode(b"nope").decode()}).status_code == 422
    assert client.post("/api/crm/public/plan-lead", json={**b, "consent": False}).status_code == 422
