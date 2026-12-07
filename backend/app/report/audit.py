"""Audit trail for the client report: every upload run keeps its input files (deduplicated by SHA-256), the parse result per file,
warnings, the computed totals, the engine version (a hash of the parsing/report source) and the full result, so any figure can
be traced, reviewed and replayed against newer code. Staff can mark a run correct/incorrect: that verdict is the ground truth
the replay check compares against, so a fixed mistake cannot silently come back."""
from __future__ import annotations

import hashlib
import json
import logging
import re
import uuid
import zlib
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.db import sqlite

log = logging.getLogger(__name__)
_SCHEMA = (
    """CREATE TABLE IF NOT EXISTS report_audit_files (
        sha256 TEXT PRIMARY KEY, name TEXT NOT NULL, size INTEGER NOT NULL, data BLOB NOT NULL, first_seen TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS report_audit_runs (
        id TEXT PRIMARY KEY, created_at TEXT NOT NULL, created_by TEXT, customer_id TEXT, client_name TEXT, report_date TEXT,
        engine TEXT NOT NULL, files TEXT NOT NULL, warnings TEXT NOT NULL, summary TEXT NOT NULL, result BLOB NOT NULL,
        verdict TEXT, review_note TEXT, reviewed_by TEXT, reviewed_at TEXT, report_id TEXT, device TEXT)""",
    """CREATE TABLE IF NOT EXISTS report_audit_overrides (
        id TEXT PRIMARY KEY, run_id TEXT NOT NULL, field TEXT NOT NULL, old_value TEXT NOT NULL, new_value TEXT NOT NULL,
        reason TEXT NOT NULL, changed_by TEXT, changed_at TEXT NOT NULL)""",
)
_SRC = ("app/report/client_report.py", "app/report/fy_matrix.py", "app/report/statements.py", "app/backoffice/valuation/layouts.py",
        "app/backoffice/valuation/ingestion.py", "app/api/portfolio_review.py")


@lru_cache(maxsize=1)
def engine_version() -> str:
    """Hash of the code that reads statements and builds the report: identifies exactly which 'model' produced a result."""
    root, h = Path(__file__).resolve().parents[2], hashlib.sha256()
    for rel in _SRC:
        try:
            h.update((root / rel).read_bytes())
        except OSError:
            h.update(rel.encode())
    return h.hexdigest()[:12]


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _conn():
    conn = sqlite.get_default_connection()
    for ddl in _SCHEMA:
        conn.execute(ddl)
    if "device" not in {c[1] for c in conn.execute("PRAGMA table_info(report_audit_runs)")}:
        conn.execute("ALTER TABLE report_audit_runs ADD COLUMN device TEXT")  # runs made before device capture
    return conn


def describe_device(ua: str, ip: str = "") -> dict[str, str]:
    """Readable device facts from the User-Agent. shortcut: browsers send no model for desktops and (unless Client Hints are requested) only Android phones
    reveal one, so a Mac or Windows PC shows make and system but no model."""
    m = re.search(r"Android [\d.]+; ([^;)]+)", ua)
    if "iPhone" in ua or "iPad" in ua:
        make, model, os_ = "Apple", "iPhone" if "iPhone" in ua else "iPad", "iOS"
    elif m:
        model = m.group(1).replace("Build/", "").strip()
        make = next((b for p, b in (("SM-", "Samsung"), ("Pixel", "Google"), ("CPH", "Oppo"), ("RMX", "Realme"), ("Redmi", "Xiaomi"), ("M2", "Xiaomi"),
                                    ("Mi ", "Xiaomi"), ("moto", "Motorola"), ("OnePlus", "OnePlus"), ("IN20", "Micromax"), ("V2", "Vivo")) if model.startswith(p)), "")
        os_ = "Android"
    elif "Macintosh" in ua:
        make, model, os_ = "Apple", "Mac", "macOS"
    elif "Windows" in ua:
        make, model, os_ = "", "PC", "Windows"
    elif "CrOS" in ua:
        make, model, os_ = "Google", "Chromebook", "ChromeOS"
    elif "Linux" in ua:
        make, model, os_ = "", "PC", "Linux"
    else:
        make, model, os_ = "", "", ""
    b = next(((n, re.search(rx, ua)) for n, rx in (("Edge", r"Edg\w*/(\d+)"), ("Opera", r"OPR/(\d+)"), ("Firefox", r"(?:Firefox|FxiOS)/(\d+)"),
                                                   ("Chrome", r"(?:Chrome|CriOS)/(\d+)"), ("Safari", r"Version/(\d+)")) if re.search(rx, ua)), None)
    browser = f"{b[0]} {b[1].group(1)}" if b else ""
    return {"make": make, "model": model, "os": os_, "browser": browser, "ip": ip[:45]}


def _summary(data: dict[str, Any]) -> dict[str, Any]:
    from app.report.client_report import summarize

    t = summarize(data)
    return {"holdings": len(data.get("rows") or []), "invested": round(t["invested"], 2), "value": round(t["value"], 2), "gain": round(t["gain"], 2),
            "abs_ret": round(t["abs_ret"], 2), "xirr": data.get("xirr")}


def record_run(me: dict[str, Any], blobs: list[tuple[str, bytes]], data: dict[str, Any], password: str = "", customer_id: str | None = None,
               device: dict[str, str] | None = None) -> str:
    """Store one upload run. Never raises: an audit failure must not block the report."""
    try:
        from app.report.client_report import _decrypted

        files, rid, now = [], uuid.uuid4().hex[:16], _now()
        results = {f["name"]: f for f in data.get("file_results") or []}
        conn = _conn()
        try:
            with conn:
                for name, raw in blobs:
                    plain = _decrypted(name, raw, password)  # the password is never stored; the PDF is kept readable for replay
                    sha = hashlib.sha256(plain).hexdigest()
                    conn.execute("INSERT OR IGNORE INTO report_audit_files VALUES (?,?,?,?,?)", (sha, name[:200], len(plain), zlib.compress(plain, 6), now))
                    r = results.get(name) or {}
                    files.append({"name": name, "sha256": sha, "size": len(plain), "kind": r.get("kind"), "method": r.get("method"),
                                  "rows": r.get("rows"), "flows": r.get("flows"), "error": r.get("error")})
                conn.execute("INSERT INTO report_audit_runs (id, created_at, created_by, customer_id, client_name, report_date, engine, files, warnings, summary, result, device)"
                             " VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                             (rid, now, me.get("id"), customer_id, (data.get("client") or {}).get("name"), (data.get("client") or {}).get("date"), engine_version(),
                              json.dumps(files), json.dumps(data.get("warnings") or []), json.dumps(_summary(data)),
                              zlib.compress(json.dumps(data, default=str).encode(), 6), json.dumps(device or {})))
        finally:
            conn.close()
        return rid
    except Exception:  # noqa: BLE001
        log.exception("report audit record failed")
        return ""


def attach_report(run_id: str, report_id: str) -> None:
    if not run_id:
        return
    try:
        conn = _conn()
        try:
            with conn:
                conn.execute("UPDATE report_audit_runs SET report_id=? WHERE id=?", (report_id, run_id))
        finally:
            conn.close()
    except Exception:  # noqa: BLE001
        log.exception("report audit attach failed")


def _who(user_id: str | None) -> str | None:
    c = sqlite.get_customer_by_id(user_id) if user_id else None
    return (c.get("name") or c.get("email")) if c else None


def list_runs(limit: int = 100, q: str = "") -> list[dict[str, Any]]:
    conn = _conn()
    try:
        like = f"%{q.strip()}%"
        rows = conn.execute("SELECT id, created_at, created_by, customer_id, client_name, report_date, engine, files, warnings, summary, verdict, report_id, device FROM report_audit_runs"
                            " WHERE (? = '%%' OR client_name LIKE ? OR files LIKE ?) ORDER BY created_at DESC LIMIT ?", (like, like, like, max(1, min(limit, 500)))).fetchall()
        since = dict(conn.execute("SELECT engine, MIN(created_at) FROM report_audit_runs GROUP BY engine").fetchall())  # when each engine version first ran
    finally:
        conn.close()
    names: dict[str | None, str | None] = {}
    return [{**dict(r), "files": json.loads(r["files"]), "warnings": json.loads(r["warnings"]), "summary": json.loads(r["summary"]), "current_engine": engine_version(),
             "device": json.loads(r["device"] or "{}"), "engine_since": since.get(r["engine"]),
             "created_by_name": names.setdefault(r["created_by"], _who(r["created_by"]))} for r in rows]


def get_run(run_id: str, with_result: bool = False) -> dict[str, Any] | None:
    conn = _conn()
    try:
        r = conn.execute("SELECT * FROM report_audit_runs WHERE id=?", (run_id,)).fetchone()
    finally:
        conn.close()
    if not r:
        return None
    out = {k: r[k] for k in r.keys() if k != "result"}
    out.update(files=json.loads(r["files"]), warnings=json.loads(r["warnings"]), summary=json.loads(r["summary"]), current_engine=engine_version())
    if with_result:
        out["result"] = json.loads(zlib.decompress(r["result"]))
    return out


def get_file(sha: str) -> tuple[str, bytes] | None:
    conn = _conn()
    try:
        r = conn.execute("SELECT name, data FROM report_audit_files WHERE sha256=?", (sha,)).fetchone()
    finally:
        conn.close()
    return (r["name"], zlib.decompress(r["data"])) if r else None


def review(run_id: str, verdict: str, note: str, me: dict[str, Any]) -> bool:
    conn = _conn()
    try:
        with conn:
            cur = conn.execute("UPDATE report_audit_runs SET verdict=?, review_note=?, reviewed_by=?, reviewed_at=? WHERE id=?", (verdict, note[:2000], me.get("id"), _now(), run_id))
        return cur.rowcount > 0
    finally:
        conn.close()


def record_override(run_id: str, field: str, old_value: Any, new_value: Any, reason: str, me: dict[str, Any]) -> dict[str, Any] | None:
    """Audited manual override (methodology step 11): who changed what, old and new values, and why.

    Returns the stored entry, or None when the run does not exist or the write fails. Never raises:
    an audit failure must not block the report.
    """
    try:
        if not get_run(run_id):
            return None
        entry = {"id": uuid.uuid4().hex[:16], "run_id": run_id, "field": field,
                 "old_value": old_value, "new_value": new_value, "reason": reason,
                 "changed_by": me.get("id"), "changed_at": _now()}
        conn = _conn()
        try:
            with conn:
                conn.execute("INSERT INTO report_audit_overrides (id, run_id, field, old_value, new_value, reason, changed_by, changed_at)"
                             " VALUES (?,?,?,?,?,?,?,?)",
                             (entry["id"], run_id, field, json.dumps(old_value, default=str), json.dumps(new_value, default=str),
                              reason[:2000], me.get("id"), entry["changed_at"]))
        finally:
            conn.close()
        return entry
    except Exception:  # noqa: BLE001
        log.exception("report audit override failed")
        return None


def list_overrides(run_id: str) -> list[dict[str, Any]]:
    """Every audited manual override on a run, oldest first."""
    conn = _conn()
    try:
        rows = conn.execute("SELECT id, run_id, field, old_value, new_value, reason, changed_by, changed_at FROM report_audit_overrides"
                            " WHERE run_id=? ORDER BY changed_at, id", (run_id,)).fetchall()
    finally:
        conn.close()
    return [{**dict(r), "old_value": json.loads(r["old_value"]), "new_value": json.loads(r["new_value"])} for r in rows]


def replay(run_id: str) -> dict[str, Any] | None:
    """Re-run the stored input files through the CURRENT code and compare with what the run produced at the time."""
    from app.report.client_report import parse_files

    run = get_run(run_id)
    if not run:
        return None
    blobs = []
    for f in run["files"]:
        got = get_file(f["sha256"])
        if got:
            blobs.append((f["name"], got[1]))
    fresh = parse_files(blobs)
    now, then = _summary(fresh), run["summary"]
    diff = {k: {"then": then.get(k), "now": now.get(k)} for k in now if then.get(k) != now.get(k)}
    return {"run_id": run_id, "engine_then": run["engine"], "engine_now": engine_version(), "same_result": not diff, "differences": diff, "verdict": run["verdict"],
            "warnings_now": fresh.get("warnings") or []}
