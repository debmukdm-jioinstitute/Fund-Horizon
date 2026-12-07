"""Backoffice > Operations > Client report: parse any uploaded statements/factsheets, compute XIRR + investment matrices,
render the Fund Horizon consolidated PDF, and push to CRM + email."""
from __future__ import annotations

import hashlib
import json
import os
import re
import urllib.error
import urllib.request
import uuid
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response
from pydantic import Field

from app.api._clip import ClipModel as BaseModel
from app.api.crm_core import Me, _optouts, _visible_customer
from app.db import sqlite
from app.mailer import MailerError, send_email
from app.repo_crm_core import get_crm_repository
from app.report import audit
from app.report.client_report import (
    build_client_report,
    enrich_and_compute_matrices,
    parse_files,
    store_statement_blob,
    summarize,
)
from app.report.gates import GateFailure
from app.report.workbook_report import apply_workbook_fy, is_summary_workbook, parse_workbook
from app.report.xirr.belonging import (
    CROSSCHECK_SOURCES,
    check_belonging,
    summaries_from_parse_result,
)
from app.report.xirr.rules import (
    ASSET_CLASSES,
    ClassificationRule,
    as_dicts,
    default_rules_path,
    load_rules,
    match_rule,
    save_rules,
)

router = APIRouter(prefix="/api/backoffice/client-report", tags=["client-report"])
MAX_FILES, MAX_BYTES = 20, 15 * 1024 * 1024

# n8n runs in its own container on the same EC2, on the same fhnet network
# as this API container. 127.0.0.1 inside this container is this container
# itself, not the EC2 host, so localhost never reaches n8n; use the
# container name instead. The browser never talks to n8n directly; these
# endpoints are the only bridge.
N8N_BASE = "http://n8n:5678"
N8N_WORKFLOW_ID = "c2180832-97f5-49e1-945d-359bd92f0fa3"
N8N_WORKFLOW_NAME = "Monthly client report"


def _n8n_request(path: str, method: str = "GET", timeout: float = 5.0) -> tuple[int, str]:
    """One plain HTTP call to n8n. Returns (status, body); status 0 means n8n did not answer."""
    req = urllib.request.Request(N8N_BASE + path, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:  # connection refused, timeout, DNS: n8n is down
        return 0, str(e)
_SCHEMA = """CREATE TABLE IF NOT EXISTS client_reports (
    id TEXT PRIMARY KEY, customer_id TEXT NOT NULL, report_date TEXT, data TEXT NOT NULL, pdf BLOB NOT NULL,
    emailed_at TEXT, created_at TEXT NOT NULL, created_by TEXT)"""


class Row(BaseModel):
    name: str = Field(max_length=240)
    folio: str = Field(default="-", max_length=60)
    invested: float = Field(ge=-1e13, le=1e13, allow_inf_nan=False)
    investments: float = 0
    basis: str = ""  # "units_held": Prudent rows come from the valuation report (redemptions not included)
    div_reinv: float = 0
    div_payout: float = 0
    units: float = 0
    nav: float = 0
    value: float = Field(ge=0, le=1e13, allow_inf_nan=False)
    ann_ret: float = Field(default=0, ge=-100, le=1e5, allow_inf_nan=False)
    weight: float = 0
    abs_ret: float = 0
    isin: str | None = Field(default=None, max_length=20)
    code: str | None = Field(default=None, max_length=20)
    asset_class: str = Field(default="Mutual Fund", max_length=40)
    category: str = Field(default="", max_length=80)
    from_date: str = Field(default="", max_length=30)
    to_date: str = Field(default="", max_length=30)
    days: int | None = None
    inst: str = Field(default="", max_length=20)
    period: str = Field(default="", max_length=60)
    flag: str = Field(default="", max_length=5)
    flows: list[list[Any]] = Field(default_factory=list, max_length=5000)  # 30 years of weekly SIPs; a lower cap would reject old history
    source_file: str = Field(default="", max_length=200)
    nav_date: str = Field(default="", max_length=30)  # ISO date the value is struck on, when it differs from the report date
    provider: str = Field(default="", max_length=120)  # PMS provider as printed in the statement
    lots: list[list[Any]] = Field(default_factory=list, max_length=5000)
    fy_values: dict[str, float] = Field(default_factory=dict, max_length=60)  # dated values (31 Mar) for holdings without NAV history


class SourceFileRef(BaseModel):
    id: str = Field(default="", max_length=64)
    name: str = Field(default="", max_length=200)
    kind: str = Field(default="statement", max_length=40)
    size: int = 0
    holder: str = Field(default="", max_length=120)  # account holder read from the statement (text or OCR)


class Client(BaseModel):
    name: str = Field(default="", max_length=120)
    date: str = Field(default="", max_length=30)
    arn: str = Field(default="345439", max_length=20)
    phone: str = Field(default="", max_length=30)
    email: str = Field(default="", max_length=120)
    pan: str = Field(default="", max_length=20)
    inception: str = Field(default="", max_length=30)
    timeframe: str = Field(default="", max_length=100)


class FactItem(BaseModel):
    label: str = Field(max_length=100)
    value: str = Field(max_length=160)


class Factsheet(BaseModel):
    source: str = Field(max_length=140)
    items: list[FactItem] = Field(max_length=50)


class Margins(BaseModel):
    left: float = Field(default=10, ge=5, le=30)
    right: float = Field(default=10, ge=5, le=30)
    top: float = Field(default=10, ge=5, le=30)
    bottom: float = Field(default=13, ge=8, le=30)


class Layout(BaseModel):
    margins_mm: Margins = Field(default_factory=Margins)
    font_scale: float = Field(default=1, ge=0.8, le=1.3)
    indent_mm: float = Field(default=0, ge=0, le=20)  # left indent of section headings and notes
    hide_empty: bool = False  # drop FY rows whose every cell is "-"
    hidden_rows: list[str] = Field(default_factory=list, max_length=200)  # FY row labels the user removed ("FY 1998-99")
    edits: dict[str, str] = Field(default_factory=dict, max_length=100)  # find -> replace, applied to every generated text


class Report(BaseModel):
    client: Client
    xirr: float | None = None
    xirr_scope: str = ""
    rows: list[Row] = Field(min_length=1, max_length=400)
    factsheets: list[Factsheet] = Field(default_factory=list, max_length=30)
    matrices: dict[str, Any] | None = None
    source_files: list[SourceFileRef] = Field(default_factory=list, max_length=40)
    attach_statements: bool = True
    audit_id: str | None = Field(default=None, max_length=40)  # the upload run this report came from (audit trail)
    mf_labels: dict[str, str] = Field(default_factory=dict, max_length=80)  # uploaded file name -> label shown on its summary line
    mf_split: bool = False  # Portfolio Summary: also list mutual funds per uploaded statement file
    sections: list[str] | None = None  # None = default sections; else only these keys, rendered in this order (see build_client_report)
    txn_years: list[str] | None = Field(default=None, max_length=80)  # FY labels ("2024-25") shown in the transaction report; None = all years
    layout: Layout | None = None
    net_investment: float | None = None  # purchases less withdrawals, when the source states it (Client report 2.0 workbook)
    dashboard: dict[str, Any] | None = None  # provider FY dashboard read from an upload (PMS / stock / whole-portfolio history)


class PushIn(BaseModel):
    customer_id: str
    report: Report
    send_email: bool = True


class ClassifyRuleIn(BaseModel):
    """One staff-confirmed scheme classification from the ClassificationConfirm screen.

    The component sends exactly this shape: POST /v2/classify/confirm with
    {"rules": [{"schemeName", "pattern", "subcategory", "assetClass"}]}.
    The pattern is an exact-name regex built by the component; it must match
    the scheme name it was confirmed for, so a rule can never leak onto
    another scheme.
    """
    schemeName: str = Field(max_length=240)
    pattern: str = Field(max_length=500)
    subcategory: str = Field(max_length=80)
    assetClass: str = Field(max_length=40)


class ClassifyConfirmIn(BaseModel):
    rules: list[ClassifyRuleIn] = Field(min_length=1, max_length=200)


def _filename(r: Report) -> str:
    return re.sub(r"[^\w.\- ]", "_", f"Portfolio Valuation Report - {r.client.name or 'Client'} - {r.client.date or 'Report'}")[:100] + ".pdf"


def check_parse_belonging(data: dict[str, Any], slot_pairs: list[tuple[str, str]] | None = None) -> dict[str, Any]:
    """Methodology step 2 over a parse_files result, run by v2/parse after parsing.

    Raises 422 when the files name different investors, or when two transaction
    sources report the same holding (the same money twice). Either way no
    report is produced: investors are never merged and the report is never
    silently titled with the largest investor (bug 5). A FundsIndia valuation
    that cross-checks a holding already reported is flagged as a warning, not
    a block. Records the passing result on the data and returns it.
    """
    result = check_belonging(summaries_from_parse_result(data, slot_pairs))
    payload = result.to_dict()
    data["belonging"] = payload
    if result.multi_investor:
        parts = "; ".join(f"{f} names {inv}" for inv, files in result.investors for f in files)
        raise HTTPException(422, f"These files name different investors, so they cannot be combined into one report: {parts}. Upload statements for one investor only.")
    if result.blocking_duplicates:
        d = result.blocking_duplicates[0]
        raise HTTPException(422, f"The same holding appears on two platforms, so the same money would be counted twice: folio {d.folio}, {d.scheme}, in {d.files[0]} and {d.files[1]}. Remove one of the files and upload again.")
    for d in result.duplicates:
        if d.blocking:
            continue
        cross = next((f for f, s in zip(d.files, d.sources) if s in CROSSCHECK_SOURCES), d.files[-1])
        data.setdefault("warnings", []).append(
            f"{d.scheme} (folio {d.folio}) appears in {', '.join(d.files)}; {cross} is a cross-check, so the holding is counted once.")
    return payload


def _unmatched_schemes(data: dict[str, Any]) -> list[str]:
    """Methodology step 5 over a parse_files result, run by v2/parse after the belonging check.

    Classifies every holding's scheme (staff-confirmed rules first, then the ordered table).
    Returns the names nothing covers; an empty list means every scheme classified. A PMS
    row or a directly held share never lands here: the classifier decides those from the
    row first, so they are never counted as an equity fund."""
    from app.report.classify import UnmatchedSchemeError, classify_xirr_rows

    try:
        classify_xirr_rows(data.get("rows") or [], rules=load_rules())
    except UnmatchedSchemeError as e:
        return list(e.unmatched)
    return []


@router.post("/parse")
async def parse(me: Me, request: Request, files: Annotated[list[UploadFile], File()], password: Annotated[str, Form()] = ""):
    if not files or len(files) > MAX_FILES:
        raise HTTPException(422, f"Upload 1 to {MAX_FILES} files.")
    blobs = []
    for f in files:
        b = await f.read()
        if len(b) > MAX_BYTES:
            raise HTTPException(422, f"{f.filename}: larger than 15 MB.")
        blobs.append((f.filename or "file.pdf", b))
    data = await run_in_threadpool(parse_files, blobs, password=password)  # CPU-bound: keep the event loop free for other requests
    audit_id = await run_in_threadpool(audit.record_run, me, blobs, data, password, None,
                                      audit.describe_device(request.headers.get("user-agent", ""), (request.headers.get("x-forwarded-for") or (request.client.host if request.client else "")).split(",")[0].strip()))
    return {**data, "summary": summarize(data), "audit_id": audit_id}


def _attached_belonging_warnings(client_name: str, member_names: list[str],
                                 attached: list[tuple[str, bytes]], password: str = "") -> list[str]:
    """Workbook path (v2/parse): attached statements are stored, never parsed, so the belonging
    check in parse_files never sees their investors. Parse them here and run the same check
    over their investors: attached files that disagree with each other, and any attached
    investor who is not in the workbook family. Never blocks the report: when the attached
    files cannot be parsed, the warning says the check did not run instead of guessing.
    """
    try:
        parsed = parse_files(attached, password=password)
    except Exception as e:  # noqa: BLE001 - the report must still build; say the check did not run
        return [f"Attached statements could not be checked for belonging: {e}"]
    warnings = [w for w in (parsed.get("warnings") or [])
                if w.startswith("Statements belong to different investors")]
    allowed = {str(n).strip().lower() for n in [client_name, *member_names] if n and str(n).strip()}
    investors = {(r.get("investor") or "").strip() for r in (parsed.get("rows") or [])}
    investors = {n for n in investors if n}
    if not allowed:
        if investors:
            warnings.append("Workbook client name is not stated (N/A); the belonging of the attached statements could not be checked.")
        return warnings
    outsiders = sorted(n for n in investors if n.lower() not in allowed)
    if outsiders:
        who = (client_name or "").strip() or "N/A"
        warnings.append(
            f"Statements belong to different investors (workbook: {who}; attached: {', '.join(outsiders)}); "
            "the attached statements are not part of this workbook family. Split them per investor before sending.")
    return warnings


@router.post("/v2/parse")
async def parse_v2(me: Me, request: Request, files: Annotated[list[UploadFile], File()], password: Annotated[str, Form()] = "",
                   slots: Annotated[list[str] | None, Form()] = None):
    """Client report 2.0: any mix of files (PDF, Word, Excel, PowerPoint, Markdown, CSV, HTML, text, images).
    A Summary Report workbook among them is the truth and the rest are attached; otherwise the 1.0 universal reader builds the report.
    `slots` labels each file with its upload slot (fundsindia-ledger, proaffluence-ledger, prudent-valuation,
    fundsindia-valuation, pms-factsheet), in the same order as `files`; a mismatch falls back to the engine kind."""
    if slots is None:
        slots = []
    if not files or len(files) > MAX_FILES:
        raise HTTPException(422, f"Upload 1 to {MAX_FILES} files.")
    blobs = []
    for f in files:
        b = await f.read()
        if len(b) > MAX_BYTES:
            raise HTTPException(422, f"{f.filename}: larger than 15 MB.")
        blobs.append((f.filename or "file", b))
    wb_i = next((i for i, (_, b) in enumerate(blobs) if is_summary_workbook(b)), None)
    device = audit.describe_device(request.headers.get("user-agent", ""), (request.headers.get("x-forwarded-for") or (request.client.host if request.client else "")).split(",")[0].strip())
    if wb_i is None:
        data = parse_files(blobs, password=password)
        if not data.get("rows"):
            raise HTTPException(422, "No holdings found. Upload a Summary Report workbook, a CAS, a valuation or PMS statement, or a spreadsheet.")
        slot_pairs = list(zip([n for n, _ in blobs], slots)) if len(slots) == len(blobs) else []
        check_parse_belonging(data, slot_pairs)  # 422 here: no audit entry, no usable report
        # Methodology step 5: an unmatched scheme stops the run. The response carries
        # `unmatched` and the confirm screen is shown instead of the summary; the run is
        # still audited so staff can see the stopped attempt. Confirming the names stores
        # rules and the next Build report classifies them.
        unmatched = _unmatched_schemes(data)
        audit_id = await run_in_threadpool(audit.record_run, me, blobs, data, password, None, device)
        return {**data, "wb": None, "summary": summarize(data), "audit_id": audit_id, "unmatched": unmatched}
    try:
        parsed = parse_workbook(blobs[wb_i][1])
    except Exception as e:  # openpyxl raises many types on a corrupt file
        raise HTTPException(422, f"Could not read the workbook: {e}") from e
    report = parsed["report"]
    report["source_files"] = [{"id": fid, "name": n, "kind": "statement", "size": len(b)}
                              for i, (n, b) in enumerate(blobs) if i != wb_i and (fid := store_statement_blob(n, b, password))]
    report["attach_statements"] = bool(report["source_files"])
    enrich_and_compute_matrices(report)
    apply_workbook_fy(report, parsed["fy"])
    for r in report["rows"]:  # the workbook's NAV date is the truth: the live NAV can be newer than the valuation date, which gate G5 blocks
        r["nav_date"] = r["to_date"]
    report["warnings"] = []  # the engine's plan-guess notes do not apply: the workbook already fixed every holding
    attached = [(n, b) for i, (n, b) in enumerate(blobs) if i != wb_i]
    if attached:
        member_names = [str(m.get("member") or "") for m in (parsed["wb"].get("members") or [])]
        report["warnings"].extend(await run_in_threadpool(
            _attached_belonging_warnings, str(report["client"].get("name") or ""), member_names, attached, password))
    report["audit_id"] = await run_in_threadpool(audit.record_run, me, blobs, report, password, None, device)
    return {**report, "wb": parsed["wb"], "summary": summarize(report)}


@router.post("/v2/classify/confirm")
def classify_confirm(body: ClassifyConfirmIn, me: Me):
    """Confirm scheme classifications against AMFI (methodology step 5) and store them as rules.

    A scheme name the ordered table cannot classify stops the run; staff confirm it on the
    ClassificationConfirm screen and the confirmed classification is saved in
    backend/app/report/xirr/rules.json, not a one-off, so the next parse classifies it.
    A rule whose pattern does not match its own scheme name is rejected (422): a confirmed
    rule must never apply to a name it was not confirmed for. Re-confirming a pattern
    replaces the stored rule for it.
    """
    confirmed_by = me.get("id", "") if isinstance(me, dict) else ""
    confirmed_at = datetime.now(UTC).isoformat()
    saved = load_rules()
    for incoming in body.rules:
        name = (incoming.schemeName or "").strip()
        pattern = (incoming.pattern or "").strip()
        subcategory = (incoming.subcategory or "").strip()
        asset_class = (incoming.assetClass or "").strip()
        if not name or not pattern or not subcategory:
            raise HTTPException(422, "Each rule needs a scheme name, a pattern and a sub-category.")
        if asset_class not in ASSET_CLASSES:
            raise HTTPException(422, f"Unknown asset class: {asset_class!r} (expected one of {', '.join(ASSET_CLASSES)}).")
        try:
            rule = ClassificationRule(pattern=pattern, subcategory=subcategory, asset_class=asset_class,
                                      confirmed_by=confirmed_by, confirmed_at=confirmed_at)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        if match_rule(name, [rule]) is None:
            raise HTTPException(422, f"Pattern {pattern!r} does not match the scheme name it was confirmed for: {name!r}.")
        saved = [r for r in saved if r.pattern != pattern]
        saved.append(rule)
    save_rules(default_rules_path(), saved)
    return {"ok": True, "saved": len(saved), "rules": as_dicts(saved)}


@router.post("/analyze")
def analyze(report: Report, me: Me):
    data = report.model_dump()
    summarize(data)
    enrich_and_compute_matrices(data)
    return {**data, "summary": summarize(data)}


_PDF_CACHE: dict[str, bytes] = {}  # shortcut: per-process, FIFO 24 entries; upgrade if workers multiply


@router.post("/pdf")
def render(report: Report, me: Me):
    d = report.model_dump()
    key = hashlib.sha1(json.dumps(d, sort_keys=True, default=str).encode()).hexdigest()
    pdf = _PDF_CACHE.get(key)
    if pdf is None:  # preview re-ticks and the final download send the same body: build once
        try:
            pdf = _PDF_CACHE[key] = build_client_report(d)
        except GateFailure as e:
            raise HTTPException(422, {"gates": e.failures}) from e
        while len(_PDF_CACHE) > 24:
            _PDF_CACHE.pop(next(iter(_PDF_CACHE)))
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{_filename(report)}"'})


@router.post("/push")
def push(body: PushIn, me: Me):
    """Store the report on the client's CRM record and (optionally) email the PDF to the client."""
    _visible_customer(body.customer_id, me)
    customer = sqlite.get_customer_by_id(body.customer_id)
    rep_dict = body.report.model_dump()
    try:
        pdf = build_client_report(rep_dict)
    except GateFailure as e:
        raise HTTPException(422, {"gates": e.failures}) from e
    rid, now = uuid.uuid4().hex, datetime.now(UTC).isoformat()
    emailed = None
    if body.send_email:
        to = (customer.get("email") or body.report.client.email or "").strip()
        if not to or to.endswith("@placeholder.invalid"):
            raise HTTPException(422, "No email address on file for this client.")
        if _optouts().email_opted_out(body.customer_id):
            raise HTTPException(422, "This client has opted out of emails.")
        first = (customer["name"] or body.report.client.name or "").split(" ")[0] or "there"
        try:
            send_email(to, f"Your consolidated portfolio valuation report - {body.report.client.date}",
                       f"Dear {first},\n\nPlease find attached your consolidated portfolio valuation report as on {body.report.client.date}.\n\nRegards,\nFund Horizon",
                       [(_filename(body.report), pdf)])
        except MailerError as e:
            raise HTTPException(503 if not e.configured else 502, str(e)) from e
        emailed = now
    conn = sqlite.get_default_connection()
    try:
        with conn:
            conn.execute(_SCHEMA)
            conn.execute("INSERT INTO client_reports VALUES (?,?,?,?,?,?,?,?)",
                         (rid, body.customer_id, body.report.client.date, json.dumps(rep_dict), pdf, emailed, now, me["id"]))
    finally:
        conn.close()
    get_crm_repository().create_activity(
        kind="note", subject=f"Client report {body.report.client.date}" + (" (emailed)" if emailed else ""),
        body=f"Portfolio valuation report stored (id {rid}).", customer_id=body.customer_id, actor_id=me["id"])
    audit.attach_report(body.report.audit_id or "", rid)
    return {"id": rid, "emailed": bool(emailed)}


class ReviewIn(BaseModel):
    verdict: str = Field(pattern="^(correct|incorrect)$")
    note: str = Field(default="", max_length=2000)



@router.get("/resolve-customer")
def resolve_customer(name: str, me: Me):
    """Exact-name CRM lookup for n8n: statement file holder -> customer_id. Never guesses."""
    q = (name or "").strip()
    if not q:
        raise HTTPException(422, "name is required")
    matches = [c for c in sqlite.list_customers(limit=1000)
               if c.get("role") == "customer" and (c.get("name") or "").strip().lower() == q.lower()]
    if not matches:
        raise HTTPException(404, "No customer with that exact name")
    if len(matches) > 1:
        raise HTTPException(409, "More than one customer with that exact name")
    _visible_customer(matches[0]["id"], me)
    return {"customer_id": matches[0]["id"], "name": matches[0]["name"], "email": matches[0].get("email") or ""}



@router.get("/pending-statements")
def pending_statements(me: Me, limit: int = 100):
    """Files uploaded on the website that no report has been saved or emailed for yet.

    Rule: every upload run is stored in the audit trail (report_audit_runs, with its files
    in report_audit_files). A run is sent once its report is saved or emailed, which sets
    report_audit_runs.report_id. A file is pending when the newest run that contains it
    has no report_id. Uploads made before this endpoint existed were never recorded, so
    they do not appear here; upload them again on the website to include them.
    Returns an empty list, never an error, when there is nothing pending."""
    try:
        runs = audit.list_runs(500)
    except Exception:
        return {"files": []}
    latest: dict[str, dict[str, Any]] = {}
    for run in runs:
        for f in run.get("files") or []:
            sha = f.get("sha256") or ""
            if sha and sha not in latest:
                latest[sha] = {"sha": sha, "name": f.get("name") or "", "size": f.get("size") or 0,
                               "uploaded_at": run.get("created_at") or "", "client_name": run.get("client_name") or "",
                               "download_url": f"/api/backoffice/client-report/audit/files/{sha}",
                               "_sent": bool(run.get("report_id"))}
    files = [v for v in latest.values() if not v.pop("_sent")]
    files.sort(key=lambda v: v["uploaded_at"], reverse=True)
    return {"files": files[:max(1, min(limit, 100))]}


@router.get("/n8n-status")
async def n8n_status(me: Me):
    """Is n8n up, and which workflow is it running? The name, id and schedule are fixed facts. The monthly auto-run is paused, so runs are manual only."""
    status, _body = await run_in_threadpool(_n8n_request, "/healthz", "GET", 5.0)
    return {"healthy": status == 200,
            "workflow": {"name": N8N_WORKFLOW_NAME, "id": N8N_WORKFLOW_ID,
                         "schedule": "Paused, manual runs only", "cron": ""},
            "error": None if status == 200 else ("n8n did not answer" if status == 0 else f"n8n health check returned {status}")}


@router.post("/run-monthly-now")
async def run_monthly_now(me: Me):
    """Trigger the monthly report workflow right now through its n8n webhook. Returns whether n8n accepted the run."""
    status, _body = await run_in_threadpool(_n8n_request, "/webhook/monthly-client-report", "POST", 10.0)
    if status == 200:
        return {"started": True}
    if status == 404:
        return {"started": False, "error": "n8n did not accept the run. The workflow may not be active yet."}
    return {"started": False, "error": "n8n did not answer" if status == 0 else f"n8n returned {status}"}


class OwnerAlertIn(BaseModel):
    subject: str = Field(max_length=200)
    message: str = Field(max_length=5000)


class LogRunIn(BaseModel):
    file: str = Field(default="", max_length=200)
    gates_passed: bool = False
    emailed: bool = False


_N8N_RUN_LOG_SCHEMA = """CREATE TABLE IF NOT EXISTS n8n_run_log (
    id TEXT PRIMARY KEY, created_at TEXT NOT NULL, created_by TEXT,
    file TEXT NOT NULL, gates_passed INTEGER NOT NULL, emailed INTEGER NOT NULL)"""


def _owner_email() -> str:
    """Owner address for alerts: FH_OWNER_EMAIL when set, else the first admin account's email.

    The backend has no owner-email constant of its own; the first admin is the same
    account n8n's service token is minted for (deploy/n8n-deploy.sh).
    """
    env = os.environ.get("FH_OWNER_EMAIL", "").strip()
    if env:
        return env
    try:
        conn = sqlite.get_default_connection()
        try:
            row = conn.execute(
                "SELECT email FROM customers WHERE role='admin' AND email != '' "
                "ORDER BY created_at LIMIT 1").fetchone()
        finally:
            conn.close()
        return (row["email"] if row else "") or ""
    except Exception:
        return ""


@router.post("/owner-alert")
def owner_alert(body: OwnerAlertIn, me: Me):
    """n8n owner alert without Gmail: the website mailer emails the owner."""
    to = _owner_email()
    if not to:
        raise HTTPException(503, "Owner email is not configured.")
    try:
        send_email(to, body.subject, body.message)
    except MailerError as e:
        raise HTTPException(503 if not e.configured else 502, str(e)) from e
    return {"ok": True}


@router.post("/log-run")
def log_run(body: LogRunIn, me: Me):
    """n8n run log without Google Sheets: stored in the website's own database."""
    rid, now = uuid.uuid4().hex, datetime.now(UTC).isoformat()
    conn = sqlite.get_default_connection()
    try:
        with conn:
            conn.execute(_N8N_RUN_LOG_SCHEMA)
            conn.execute("INSERT INTO n8n_run_log VALUES (?,?,?,?,?,?)",
                         (rid, now, me["id"], body.file, int(body.gates_passed), int(body.emailed)))
    finally:
        conn.close()
    return {"ok": True, "id": rid}


@router.get("/n8n-runs")
def n8n_runs(me: Me, limit: int = 100):
    """Recent monthly-run log entries, newest first."""
    conn = sqlite.get_default_connection()
    try:
        conn.execute(_N8N_RUN_LOG_SCHEMA)
        rows = conn.execute("SELECT id, created_at, created_by, file, gates_passed, emailed "
                            "FROM n8n_run_log ORDER BY created_at DESC LIMIT ?",
                            (max(1, min(limit, 500)),)).fetchall()
    finally:
        conn.close()
    return [dict(r) for r in rows]


@router.post("/n8n-upload")
async def n8n_upload(me: Me, request: Request, files: Annotated[list[UploadFile], File()], password: Annotated[str, Form()] = ""):
    """Upload statements for n8n to process. The website only stores them and starts the workflow:
    n8n parses the files, resolves the client, runs the gates, renders the PDF and emails the report."""
    if not files or len(files) > MAX_FILES:
        raise HTTPException(422, f"Upload 1 to {MAX_FILES} files.")
    blobs = []
    for f in files:
        b = await f.read()
        if len(b) > MAX_BYTES:
            raise HTTPException(422, f"{f.filename}: larger than 15 MB.")
        blobs.append((f.filename or "file", b))
    device = audit.describe_device(request.headers.get("user-agent", ""), (request.headers.get("x-forwarded-for") or (request.client.host if request.client else "")).split(",")[0].strip())
    for n, b in blobs:
        store_statement_blob(n, b, password)
    data = {"rows": [], "file_results": [{"name": n} for n, _ in blobs]}
    audit_id = await run_in_threadpool(audit.record_run, me, blobs, data, password, None, device)
    if not audit_id:
        return {"uploaded": 0, "started": False, "error": "Could not store the files. Please try again."}
    status, _body = await run_in_threadpool(_n8n_request, "/webhook/monthly-client-report", "POST", 10.0)
    if status == 200:
        return {"uploaded": len(blobs), "started": True}
    if status == 404:
        return {"uploaded": len(blobs), "started": False, "error": "Files saved, but n8n did not accept the run. The workflow may not be active yet."}
    return {"uploaded": len(blobs), "started": False, "error": "Files saved, but n8n did not answer" if status == 0 else f"Files saved, but n8n returned {status}"}


@router.get("/audit")
def audit_list(me: Me, q: str = "", limit: int = 100):
    return audit.list_runs(limit, q)


@router.get("/audit/files/{sha}")
def audit_file(sha: str, me: Me):
    got = audit.get_file(sha) if re.fullmatch(r"[0-9a-f]{64}", sha) else None
    if not got:
        raise HTTPException(404, "File not found")
    name, data = got
    return Response(data, media_type="application/octet-stream", headers={"Content-Disposition": f'attachment; filename="{re.sub(r"[^A-Za-z0-9._ -]", "_", name)}"'})


@router.get("/audit/{run_id}")
def audit_get(run_id: str, me: Me):
    run = audit.get_run(run_id)
    if not run:
        raise HTTPException(404, "Run not found")
    return run


@router.post("/audit/{run_id}/review")
def audit_review(run_id: str, body: ReviewIn, me: Me):
    if not audit.review(run_id, body.verdict, body.note, me):
        raise HTTPException(404, "Run not found")
    return {"ok": True}


@router.post("/audit/{run_id}/replay")
async def audit_replay(run_id: str, me: Me):
    out = await run_in_threadpool(audit.replay, run_id)  # re-parses the stored files with the current code
    if out is None:
        raise HTTPException(404, "Run not found")
    return out


@router.get("/customers/{customer_id}")
def history(customer_id: str, me: Me):
    _visible_customer(customer_id, me)
    conn = sqlite.get_default_connection()
    try:
        conn.execute(_SCHEMA)
        rows = conn.execute("SELECT id, report_date, emailed_at, created_at FROM client_reports WHERE customer_id=? ORDER BY created_at DESC LIMIT 50", (customer_id,)).fetchall()
    finally:
        conn.close()
    return [dict(r) for r in rows]


@router.get("/{report_id}/pdf")
def stored_pdf(report_id: str, me: Me):
    conn = sqlite.get_default_connection()
    try:
        conn.execute(_SCHEMA)
        row = conn.execute("SELECT customer_id, pdf FROM client_reports WHERE id=?", (report_id,)).fetchone()
    finally:
        conn.close()
    if not row:
        raise HTTPException(404, "Report not found")
    _visible_customer(row["customer_id"], me)
    return Response(row["pdf"], media_type="application/pdf")

