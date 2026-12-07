"""Client XIRR Summary Report, wiring (items 5, 7, 10a): the review router is
included in the app, the classify-confirm endpoint stores rules, and the
workbook path runs the belonging check over attached statements.

Synthetic scheme names only. No client files, names, PAN or account numbers.
"""
from fastapi.testclient import TestClient

from app.api.crm_core import crm_user
from app.main import app, create_app
from app.report.xirr.rules import load_rules

RULES_BODY = {"rules": [
    {"schemeName": "Synthetic New Theme Fund - Growth",
     "pattern": "^Synthetic New Theme Fund - Growth$",
     "subcategory": "Sectoral / Thematic", "assetClass": "Equity"},
]}


def _iter_routes(routes, prefix=""):
    for r in routes:
        if hasattr(r, "methods"):
            yield prefix + r.path, tuple(sorted(r.methods or []))
        elif hasattr(r, "original_router"):
            # Included routers already carry their full prefixed paths.
            yield from _iter_routes(r.original_router.routes)
        elif hasattr(r, "routes"):
            yield from _iter_routes(r.routes, prefix + r.path)


def _routes(a):
    return set(_iter_routes(a.routes))


def test_app_includes_xirr_review_router():
    paths = {p for p, _ in _routes(create_app())}
    assert "/api/backoffice/client-report/xirr/review/{run_id}" in paths
    assert "/api/backoffice/client-report/xirr/review/{run_id}/override" in paths


def test_app_includes_classify_confirm_route():
    assert ("/api/backoffice/client-report/v2/classify/confirm", ("POST",)) in _routes(create_app())


def _post_confirm(body):
    return TestClient(app).post("/api/backoffice/client-report/v2/classify/confirm", json=body)


def test_classify_confirm_stores_rule(monkeypatch, tmp_path):
    monkeypatch.setattr("app.api.client_report.default_rules_path", lambda: tmp_path / "rules.json")
    app.dependency_overrides[crm_user] = lambda: {"id": "staff-1", "role": "admin"}
    try:
        r = _post_confirm(RULES_BODY)
        assert r.status_code == 200, r.text
        assert r.json()["ok"] is True
        stored = load_rules(tmp_path / "rules.json")
        assert len(stored) == 1
        assert stored[0].pattern == "^Synthetic New Theme Fund - Growth$"
        assert (stored[0].subcategory, stored[0].asset_class) == ("Sectoral / Thematic", "Equity")
        assert stored[0].confirmed_by == "staff-1"
    finally:
        app.dependency_overrides.clear()


def test_classify_confirm_reconfirm_replaces_same_pattern(monkeypatch, tmp_path):
    monkeypatch.setattr("app.api.client_report.default_rules_path", lambda: tmp_path / "rules.json")
    app.dependency_overrides[crm_user] = lambda: {"id": "staff-1", "role": "admin"}
    try:
        assert _post_confirm(RULES_BODY).status_code == 200
        again = {"rules": [{**RULES_BODY["rules"][0], "subcategory": "Flexi Cap"}]}
        r = _post_confirm(again)
        assert r.status_code == 200, r.text
        stored = load_rules(tmp_path / "rules.json")
        assert len(stored) == 1 and stored[0].subcategory == "Flexi Cap"
    finally:
        app.dependency_overrides.clear()


def test_classify_confirm_rejects_pattern_that_misses_its_scheme(monkeypatch, tmp_path):
    monkeypatch.setattr("app.api.client_report.default_rules_path", lambda: tmp_path / "rules.json")
    app.dependency_overrides[crm_user] = lambda: {"id": "staff-1", "role": "admin"}
    body = {"rules": [{"schemeName": "Synthetic New Theme Fund - Growth",
                       "pattern": "^Some Other Fund$",
                       "subcategory": "Flexi Cap", "assetClass": "Equity"}]}
    try:
        r = _post_confirm(body)
        assert r.status_code == 422, r.text
        assert not (tmp_path / "rules.json").exists(), "a rejected rule must not be stored"
    finally:
        app.dependency_overrides.clear()


def test_classify_confirm_rejects_unknown_asset_class(monkeypatch, tmp_path):
    monkeypatch.setattr("app.api.client_report.default_rules_path", lambda: tmp_path / "rules.json")
    app.dependency_overrides[crm_user] = lambda: {"id": "staff-1", "role": "admin"}
    body = {"rules": [{**RULES_BODY["rules"][0], "assetClass": "Crypto"}]}
    try:
        r = _post_confirm(body)
        assert r.status_code == 422, r.text
        assert not (tmp_path / "rules.json").exists()
    finally:
        app.dependency_overrides.clear()


def test_attached_belonging_flags_outsider(monkeypatch):
    from app.api.client_report import _attached_belonging_warnings

    def fake_parse(blobs, password=""):
        return {"warnings": [], "rows": [{"investor": "Synthetic Outsider", "value": 100.0}]}

    monkeypatch.setattr("app.api.client_report.parse_files", fake_parse)
    warnings = _attached_belonging_warnings("Synthetic Client", ["Synthetic Client"], [("s.pdf", b"x")])
    assert len(warnings) == 1
    assert "Synthetic Outsider" in warnings[0] and "Synthetic Client" in warnings[0]


def test_attached_belonging_quiet_for_family_member(monkeypatch):
    from app.api.client_report import _attached_belonging_warnings

    def fake_parse(blobs, password=""):
        return {"warnings": [], "rows": [{"investor": "Synthetic Client", "value": 100.0}]}

    monkeypatch.setattr("app.api.client_report.parse_files", fake_parse)
    assert _attached_belonging_warnings("Synthetic Client", ["Synthetic Client"], [("s.pdf", b"x")]) == []


def test_attached_belonging_carries_attached_vs_attached_warning(monkeypatch):
    from app.api.client_report import _attached_belonging_warnings

    def fake_parse(blobs, password=""):
        return {"warnings": ["Statements belong to different investors (Synthetic A, Synthetic B); the report is titled with the largest investor (Synthetic A) and holds all of them."],
                "rows": [{"investor": "Synthetic A", "value": 100.0}, {"investor": "Synthetic B", "value": 50.0}]}

    monkeypatch.setattr("app.api.client_report.parse_files", fake_parse)
    warnings = _attached_belonging_warnings("Synthetic A", ["Synthetic A", "Synthetic B"], [("a.pdf", b"x"), ("b.pdf", b"y")])
    assert any(w.startswith("Statements belong to different investors (Synthetic A, Synthetic B)") for w in warnings)


def test_attached_belonging_says_when_check_did_not_run(monkeypatch):
    from app.api.client_report import _attached_belonging_warnings

    def fake_parse(blobs, password=""):
        raise RuntimeError("synthetic parse failure")

    monkeypatch.setattr("app.api.client_report.parse_files", fake_parse)
    warnings = _attached_belonging_warnings("Synthetic Client", ["Synthetic Client"], [("s.pdf", b"x")])
    assert len(warnings) == 1 and "could not be checked for belonging" in warnings[0]
