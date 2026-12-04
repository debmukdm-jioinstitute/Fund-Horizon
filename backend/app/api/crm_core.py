from __future__ import annotations
"""CRM core API (W1): households, leads, opportunities, activities, cases.

Every endpoint requires a signed-in session (401) and refuses the ``customer``
role (403); ``admin`` sees everything while ``rm`` is scoped to their own
households and assigned/linked records (see CONTRACT.md §1).

Money is integer paise; dates are ``YYYY-MM-DD``; timestamps are ISO-8601 UTC.
"""


import base64
import hashlib
import hmac
import json
import logging
import os
import re
import secrets
from html import escape as _html_escape
from html.parser import HTMLParser
from datetime import UTC, date, datetime, timedelta
from typing import Annotated, Any, NamedTuple
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, Response, UploadFile
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from app import repo_crm_phase3 as p3
from app.api.auth import _check_auth_rate_limit, _hash_password
from app.api.crm_auth import crm_user, unscoped
from app.api.crm_page import PageParams, guard, paginate_rows, send_total
from app.db import sqlite
from app.mailer import MailerError, send_email
from app.repo_crm_core import IST, CrmCoreError, Page, get_crm_repository, month_start_utc, today_ist
from app.repo_crm_extras import find_duplicates

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api/crm", tags=["crm"])

# 401 when not logged in, 403 for customers; compliance is read-only; RMs see their team (see crm_auth).
Me = Annotated[dict, Depends(crm_user)]

# ---------------------------------------------------------------------------
# Vocabularies
# ---------------------------------------------------------------------------
PRODUCT_LINES = ("mutual_fund", "life_insurance", "general_insurance", "corporate_fd", "pms")

# Each line ends in ``won``; ``lost`` is a separate terminal stage reachable from any open stage.
OPPORTUNITY_STAGES: dict[str, list[str]] = {
    "mutual_fund": ["illustration", "discussion", "invested", "sip_active", "won"],
    "life_insurance": ["need_analysis", "proposal", "issued", "active", "won"],
    "general_insurance": ["quote", "proposal", "issued", "renewal_due", "won"],
    "corporate_fd": ["proposed", "booked", "matured", "won"],
    "pms": ["prospect", "disclosure_given", "agreement_signed", "funded", "reporting", "won"],
}
WON_STAGE = "won"
LOST_STAGE = "lost"
CLOSED_STAGES = (WON_STAGE, LOST_STAGE)


def open_stages(line: str) -> list[str]:
    return OPPORTUNITY_STAGES[line][:-1]


def allowed_transitions(line: str) -> dict[str, set[str]]:
    """Open stages move freely among themselves and to lost; only the last open stage can win. Won/lost are final."""
    opened = open_stages(line)
    out = {st: (set(opened) - {st}) | {LOST_STAGE} for st in opened}
    out[opened[-1]].add(WON_STAGE)
    out[WON_STAGE] = set()
    out[LOST_STAGE] = set()
    return out


def default_probability(line: str, stage: str) -> int:
    if stage == WON_STAGE:
        return 100
    if stage == LOST_STAGE:
        return 0
    stages = OPPORTUNITY_STAGES[line]
    return round(100 * (stages.index(stage) + 1) / len(stages))


LEAD_STATUSES = ("new", "contacted", "qualified", "converted", "lost")
ACTIVE_LEAD_STATUSES = ("new", "contacted", "qualified")
LEAD_SOURCES = ("sip_calculator", "website", "blog", "referral", "plan_link", "qr_code", "crossword", "other")

ACTIVITY_KINDS = ("call", "meeting", "note", "followup", "email", "review", "whatsapp")

MEMBER_ROLES = ("primary", "spouse", "child", "dependent", "other")

CASE_CATEGORIES = (
    "onboarding",
    "kyc",
    "mandate",
    "transaction",
    "folio",
    "charges",
    "disclosure",
    "platform",
    "data_privacy",
    "other",
)
CASE_STATUSES = ("open", "in_progress", "resolved", "escalated_amc", "escalated_scores", "closed")
CASE_OPEN_STATUSES = ("open", "in_progress", "escalated_amc", "escalated_scores")
CASE_RESOLVED_STATUSES = ("resolved", "closed")

GENERATE_TASK_TYPES = ("policy", "fd")

_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
_MOBILE_RE = re.compile(r"^[6-9]\d{9}$")
_INTL_MOBILE_RE = re.compile(r"^\+[1-9]\d{6,14}$")  # NRIs: +<country code><number>




# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
class _Scope(NamedTuple):
    admin: bool
    household_ids: set[str]
    customer_ids: set[str]


def _scope(me: dict) -> _Scope:
    """Household/customer ids visible to an RM (two queries). Admins are unscoped."""
    if unscoped(me):
        return _Scope(True, set(), set())
    hids, cids = get_crm_repository().scope_ids(me["_team"])
    return _Scope(False, hids, cids)


def _owner(me: dict, value: str | None) -> str | None:
    """List filters accept the literal ``me`` for the signed-in user."""
    return me["id"] if value == "me" else value


def _viewer(me: dict) -> list[str] | None:
    """The RM team (just themselves for a plain RM) to filter list queries by; None when unscoped."""
    return me["_team"]


def _public_customer(row: dict) -> dict:
    return {k: v for k, v in row.items() if k != "password_hash"}


def _customer_or_404(customer_id: str) -> dict:
    customer = sqlite.get_customer_by_id(customer_id)
    if not customer:
        raise HTTPException(404, "Customer not found")
    return _public_customer(customer)


def _customer_name(customer_id: str | None) -> str | None:
    if not customer_id:
        return None
    customer = sqlite.get_customer_by_id(customer_id)
    return customer["name"] if customer else None


def _require_rm_account(rm_id: str | None) -> None:
    if rm_id is None:
        return
    person = sqlite.get_customer_by_id(rm_id)
    if not person or person.get("role") not in ("rm", "admin"):
        raise HTTPException(422, "assigned_rm_id must reference an existing RM or admin account.")


def _assignee(me: dict, value: str | None, *, create: bool) -> str | None:
    """Resolve ``assigned_rm_id``: RMs can only assign to themselves; admins to any RM/admin (or nobody)."""
    if me["role"] == "admin":
        _require_rm_account(value)
        return value
    if value is None:
        if create:
            return me["id"]  # RM-created records belong to the RM
        raise HTTPException(403, "You cannot unassign a record; ask an admin.")
    if value not in me["_team"]:  # a team lead may also assign to their reports
        raise HTTPException(403, "You can only assign records to yourself or your team.")
    return value


def _check_enum(value: str | None, allowed: tuple[str, ...], field: str) -> None:
    if value is not None and value not in allowed:
        raise HTTPException(422, f"{field} must be one of: {', '.join(allowed)}")


def lead_range_filters(source: str | None, created_from: str | None, created_to: str | None) -> dict:
    """Validated source list + IST date range for the leads list and its export."""
    sources = tuple(x for x in (source or "").split(",") if x)
    for src in sources:
        _check_enum(src, LEAD_SOURCES, "source")
    for name, day in (("created_from", created_from), ("created_to", created_to)):
        if day:
            try:
                date.fromisoformat(day)
            except ValueError:
                raise HTTPException(422, f"{name} must be YYYY-MM-DD") from None
    if created_from and created_to and created_from > created_to:
        raise HTTPException(422, "created_from must not be after created_to")
    return {"sources": sources, "created_from": created_from or None, "created_to": created_to or None}


def _clean_str(value: str | None, field: str, *, min_len: int = 1) -> str | None:
    if value is None:
        return None
    v = value.strip()
    if len(v) < min_len:
        raise HTTPException(422, f"{field} must be at least {min_len} characters")
    return v


def _check_email(value: str | None, field: str = "email") -> str | None:
    if value is None:
        return None
    v = value.strip().lower()
    if not v:
        return None
    if not _EMAIL_RE.match(v):
        raise HTTPException(422, f"Enter a valid {field} address")
    return v


def _check_mobile(value: str | None) -> str | None:
    """10-digit Indian mobile (optional +91/91/0 prefix), or ``+<cc><number>`` for NRIs."""
    if value is None:
        return None
    raw = value.strip()
    if not raw:
        return None
    compact = re.sub(r"[\s\-()]", "", raw)
    if compact.startswith("+") and not compact.startswith("+91"):
        if not _INTL_MOBILE_RE.match(compact):
            raise HTTPException(422, "Enter an international number as +<country code><number>")
        return compact
    digits = re.sub(r"\D", "", compact)
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if not _MOBILE_RE.match(digits):
        raise HTTPException(422, "Enter a valid 10-digit Indian mobile number (or +<country code> for NRIs)")
    return digits


def _check_date(value: str | None, field: str) -> str | None:
    """Accept YYYY-MM-DD or ISO-8601; return normalized ISO string."""
    if value is None:
        return None
    v = value.strip()
    try:
        dt = datetime.fromisoformat(v)
    except ValueError:
        raise HTTPException(422, f"{field} must be a valid date (YYYY-MM-DD) or ISO-8601 datetime") from None
    if dt.tzinfo is None and "T" not in v:
        return dt.date().isoformat()
    return dt.isoformat()


def _past_warnings(due_at: str | None) -> list[str]:
    """A due date before today (IST) is allowed but flagged."""
    if not due_at:
        return []
    try:
        dt = datetime.fromisoformat(due_at)
    except ValueError:
        return []
    if "T" in due_at:
        past = (dt if dt.tzinfo else dt.replace(tzinfo=UTC)) < datetime.now(UTC)
    else:
        past = dt.date().isoformat() < today_ist()
    return ["due_at is in the past"] if past else []


def _with_warnings(row: dict, warnings: list[str]) -> dict:
    return {**row, "warnings": warnings} if warnings else row


def _visible_household(h: dict, me: dict, scope: _Scope) -> bool:
    return scope.admin or h.get("rm_id") in me["_team"]


def _visible_lead(lead: dict, me: dict, scope: _Scope) -> bool:
    # RMs see their own leads; the unassigned pool is admin-only.
    return scope.admin or lead.get("assigned_rm_id") in me["_team"]


def _visible_opportunity(opp: dict, me: dict, scope: _Scope) -> bool:
    if scope.admin:
        return True
    return (
        opp.get("assigned_rm_id") in me["_team"]
        or (opp.get("household_id") in scope.household_ids)
        or (opp.get("customer_id") in scope.customer_ids)
    )


def _visible_case(case: dict, me: dict, scope: _Scope) -> bool:
    return scope.admin or case.get("customer_id") in scope.customer_ids


def _visible_activity(act: dict, me: dict, scope: _Scope) -> bool:
    if scope.admin:
        return True
    repo = get_crm_repository()
    if act.get("assigned_rm_id") in me["_team"]:
        return True
    if act.get("household_id") in scope.household_ids:
        return True
    if act.get("customer_id") in scope.customer_ids:
        return True
    if act.get("opportunity_id"):
        opp = repo.get_opportunity(act["opportunity_id"])
        if opp and _visible_opportunity(opp, me, scope):
            return True
    if act.get("case_id"):
        case = repo.get_case(act["case_id"])
        if case and _visible_case(case, me, scope):
            return True
    if act.get("lead_id"):
        lead = repo.get_lead(act["lead_id"])
        if lead and _visible_lead(lead, me, scope):
            return True
    return False


def _get_visible(getter, rec_id: str, me: dict, scope: _Scope, visible_fn, noun: str) -> dict:
    rec = getter(rec_id)
    if not rec:
        raise HTTPException(404, f"{noun} not found")
    if not visible_fn(rec, me, scope):
        raise HTTPException(403, "You do not have permission to access this resource.")
    return rec


def _utcnow() -> str:
    return datetime.now(UTC).isoformat()


# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------
class HouseholdCreate(BaseModel):
    name: str
    primary_customer_id: str | None = None
    rm_id: str | None = None
    notes: str | None = None


class HouseholdUpdate(BaseModel):
    name: str | None = None
    primary_customer_id: str | None = None
    rm_id: str | None = None
    notes: str | None = None


class MemberCreate(BaseModel):
    customer_id: str
    role: str = "other"
    override: bool = False  # admin only: allow a customer who already belongs to another household


class LeadCreate(BaseModel):
    name: str
    email: str | None = None
    mobile: str | None = None
    source: str = "other"
    notes: str | None = None
    assigned_rm_id: str | None = None
    allow_duplicates: bool = False  # continue even though a possible duplicate exists


class LeadUpdate(BaseModel):
    name: str | None = None
    email: str | None = None
    mobile: str | None = None
    status: str | None = None
    assigned_rm_id: str | None = None
    notes: str | None = None


class LeadConvert(BaseModel):
    household_name: str | None = None
    household_id: str | None = None  # convert into an existing household instead of creating one
    member_role: str | None = None
    invite_to_portal: bool = False  # only then does the new customer get a usable login
    password: str | None = Field(None, min_length=8)


class OpportunityCreate(BaseModel):
    household_id: str | None = None
    customer_id: str | None = None
    product_line: str
    title: str
    amount: int | None = Field(None, ge=0)
    stage: str | None = None
    probability: int | None = Field(None, ge=0, le=100)  # defaults from the stage
    expected_close: str | None = None
    assigned_rm_id: str | None = None
    notes: str | None = None
    scheme_code: str | None = None  # AMFI code: its category gives a default riskometer
    riskometer: int | None = Field(None, ge=1, le=6)  # 1 Low .. 6 Very High; overrides the category default
    suitability_override_reason: str | None = None  # admin only: proceed despite a blocking mismatch


class OpportunityUpdate(BaseModel):
    stage: str | None = None
    probability: int | None = Field(None, ge=0, le=100)
    amount: int | None = Field(None, ge=0)
    expected_close: str | None = None
    notes: str | None = None
    assigned_rm_id: str | None = None
    title: str | None = None
    lost_reason: str | None = None  # required when moving to lost
    won_amount: int | None = Field(None, ge=0)  # paise; defaults to amount when moving to won


class ActivityCreate(BaseModel):
    kind: str
    subject: str
    body: str | None = None
    household_id: str | None = None
    customer_id: str | None = None
    opportunity_id: str | None = None
    case_id: str | None = None
    lead_id: str | None = None
    policy_id: str | None = None
    fd_id: str | None = None
    due_at: str | None = None
    assigned_rm_id: str | None = None


class ActivityUpdate(BaseModel):
    done_at: str | None = None
    subject: str | None = None
    body: str | None = None
    due_at: str | None = None
    assigned_rm_id: str | None = None


class CaseCreate(BaseModel):
    customer_id: str
    category: str
    subject: str
    body: str | None = None
    sla_due_at: str | None = None


class CaseUpdate(BaseModel):
    status: str | None = None
    sla_due_at: str | None = None
    body: str | None = None


class GenerateTasksRequest(BaseModel):
    type: str


# ---------------------------------------------------------------------------
# Households
# ---------------------------------------------------------------------------
@router.get("/households")
def list_households(
    me: Me, response: Response, page: PageParams, rm_id: str | None = Query(None, description="RM id, or 'me'"),
    tier: str | None = Query(None, description="AUM tier: platinum, gold, silver or standard"),
):
    repo = get_crm_repository()
    owner = _owner(me, rm_id)
    if _viewer(me) is not None and owner is not None and owner not in me["_team"]:
        raise HTTPException(403, "You can only filter by yourself or your team.")
    scope_rm = [owner] if owner and _viewer(me) is not None else (_viewer(me) or owner)
    ids = guard(p3.households_in_tier, scope_rm, tier) if tier else None
    rows = guard(repo.list_households, rm_id=scope_rm, ids=ids, page=page)
    send_total(response, page)
    ids = [h["id"] for h in rows]
    members, open_opps = repo.member_counts(ids), repo.open_opp_counts(ids)
    aum = p3.household_aum(ids)
    return [
        {
            **h,
            "member_count": members.get(h["id"], 0),
            "open_opportunities": open_opps.get(h["id"], 0),
            "aum_paise": aum.get(h["id"], {}).get("aum_paise", 0),
            "tier": aum.get(h["id"], {}).get("tier", "standard"),
            "has_direct_plan": aum.get(h["id"], {}).get("has_direct_plan", False),
        }
        for h in rows
    ]


@router.post("/households", status_code=201)
def create_household(body: HouseholdCreate, me: Me):
    name = _clean_str(body.name, "name")
    assert name is not None
    if body.primary_customer_id:
        _customer_or_404(body.primary_customer_id)
    rm_id = body.rm_id
    if me["role"] != "admin":
        if rm_id is not None and rm_id != me["id"]:
            raise HTTPException(403, "You cannot assign a household to another RM.")
        rm_id = rm_id or me["id"]
    else:
        _require_rm_account(rm_id)
    repo = get_crm_repository()
    return repo.create_household(
        name=name, primary_customer_id=body.primary_customer_id, rm_id=rm_id, notes=body.notes, actor_id=me["id"]
    )


@router.get("/households/{household_id}")
def get_household(household_id: str, me: Me):
    repo = get_crm_repository()
    scope = _scope(me)
    h = _get_visible(repo.get_household, household_id, me, scope, _visible_household, "Household")
    customers = {}
    members = []
    for m in repo.list_household_members(household_id):
        customer = sqlite.get_customer_by_id(m["customer_id"])
        if not customer:
            continue
        customers[m["customer_id"]] = customer
        members.append(
            {
                "customer_id": m["customer_id"],
                "name": customer["name"],
                "email": customer["email"],
                "mobile": customer["mobile"],
                "role": m["role"],
            }
        )
    viewer = _viewer(me)
    opportunities = repo.list_opportunities(household_id=household_id, viewer_rm_id=viewer)
    activities = repo.list_activities(household_id=household_id, viewer_rm_id=viewer, page=Page(limit=20))
    member_ids = {m["customer_id"] for m in members}
    if h.get("primary_customer_id"):
        member_ids.add(h["primary_customer_id"])
    cases = repo.list_cases(statuses=CASE_OPEN_STATUSES, customer_ids=member_ids, viewer_rm_id=viewer)
    return {
        "household": h,
        "members": members,
        "opportunities": opportunities,
        "activities": activities,
        "cases": cases,
        "aum": p3.household_aum([household_id]).get(household_id),
    }


@router.patch("/households/{household_id}")
def update_household(household_id: str, body: HouseholdUpdate, me: Me):
    repo = get_crm_repository()
    _get_visible(repo.get_household, household_id, me, _scope(me), _visible_household, "Household")
    fields: dict[str, Any] = {}
    if "name" in body.model_fields_set:
        fields["name"] = _clean_str(body.name, "name")
    if "primary_customer_id" in body.model_fields_set:
        if body.primary_customer_id:
            _customer_or_404(body.primary_customer_id)
        fields["primary_customer_id"] = body.primary_customer_id
    if "rm_id" in body.model_fields_set:
        if me["role"] != "admin":
            if body.rm_id != me["id"]:
                raise HTTPException(403, "You cannot assign a household to another RM.")
        else:
            _require_rm_account(body.rm_id)
        fields["rm_id"] = body.rm_id
    if "notes" in body.model_fields_set:
        fields["notes"] = body.notes
    updated = repo.update_household(household_id, fields, actor_id=me["id"])
    if not updated:
        raise HTTPException(404, "Household not found")
    return updated


@router.post("/households/{household_id}/members", status_code=201)
def add_household_member(household_id: str, body: MemberCreate, me: Me):
    repo = get_crm_repository()
    scope = _scope(me)
    _get_visible(repo.get_household, household_id, me, scope, _visible_household, "Household")
    _check_enum(body.role, MEMBER_ROLES, "role")
    customer = _customer_or_404(body.customer_id)
    others = [m for m in repo.customer_memberships(body.customer_id) if m["household_id"] != household_id]
    if me["role"] != "admin":
        if body.override:
            raise HTTPException(403, "Only an admin can override the one-household-per-customer rule.")
        if others:
            if body.customer_id in scope.customer_ids:
                raise HTTPException(422, "This customer already belongs to another household. Ask an admin to override.")
            raise HTTPException(403, "You do not have permission to use this customer.")
        # A brand-new customer must not already be another RM's client.
        if customer.get("assigned_rm_id") not in (None, me["id"]) and body.customer_id not in scope.customer_ids:
            raise HTTPException(403, "You do not have permission to use this customer.")
    elif others and not body.override:
        names = repo.household_names([m["household_id"] for m in others])
        where = ", ".join(sorted(names.values())) or "another household"
        raise HTTPException(422, f"This customer already belongs to {where}. Pass override=true to add them anyway.")
    try:
        return repo.add_household_member(
            household_id=household_id, customer_id=body.customer_id, role=body.role, actor_id=me["id"]
        )
    except CrmCoreError as e:
        raise HTTPException(422, str(e)) from e


# ---------------------------------------------------------------------------
# Leads
# ---------------------------------------------------------------------------
@router.get("/leads")
def list_leads(
    me: Me,
    response: Response,
    page: PageParams,
    status: str | None = Query(None, description="One status or a comma-separated list"),
    assigned_rm_id: str | None = Query(None, description="RM id, or 'me'"),
    source: str | None = Query(None, description="One lead source or a comma-separated list"),
    created_from: str | None = Query(None, description="YYYY-MM-DD (IST), inclusive"),
    created_to: str | None = Query(None, description="YYYY-MM-DD (IST), inclusive"),
):
    statuses = tuple(x for x in (status or "").split(",") if x)
    for st in statuses:
        _check_enum(st, LEAD_STATUSES, "status")
    repo = get_crm_repository()
    rows = guard(
        repo.list_leads, statuses=statuses, assigned_rm_id=_owner(me, assigned_rm_id), viewer_rm_id=_viewer(me), page=page,
        **lead_range_filters(source, created_from, created_to),
    )
    send_total(response, page)
    return rows


@router.get("/leads/{lead_id}")
def get_lead(lead_id: str, me: Me):
    repo = get_crm_repository()
    return _get_visible(repo.get_lead, lead_id, me, _scope(me), _visible_lead, "Lead")



class PublicLeadCapture(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    phone: str = Field(min_length=8, max_length=20)
    email: str = Field(min_length=3, max_length=255)
    interest: str | None = None
    notes: str | None = None


@router.post("/public/lead", status_code=201)
def public_lead_capture(body: PublicLeadCapture):
    """Public client intake endpoint (QR code scan).
    Creates a new lead with source='qr_code', status='new'.
    No staff session required.
    """
    clean_name = body.name.strip()
    clean_email = body.email.strip().lower()
    clean_mobile = re.sub(r"[^\d+]", "", body.phone.strip())

    note_parts = []
    if body.interest:
        note_parts.append(f"Interest: {body.interest.strip()}")
    if body.notes and body.notes.strip():
        note_parts.append(body.notes.strip())
    combined_notes = " | ".join(note_parts) if note_parts else "Client scanned Fund Horizon QR intake form."

    repo = get_crm_repository()
    lead = repo.create_lead(
        name=clean_name,
        email=clean_email,
        mobile=clean_mobile,
        source="qr_code",
        status="new",
        notes=combined_notes,
        actor_id="qr_intake",
    )
    try:
        repo.create_activity(
            kind="note",
            subject=f"QR Intake: {clean_name}",
            body=f"Client scanned QR code and submitted contact details. Mobile: {clean_mobile}, Email: {clean_email}. {combined_notes}",
            lead_id=lead["id"],
            actor_id="qr_intake",
        )
    except Exception:
        pass
    return {"success": True, "lead_id": lead["id"], "sr_no": lead["sr_no"], "lead": lead}


RISK_LINK_DAYS = 14


def _risk_link_sig(lead_id: str, exp: int) -> str:
    key = os.environ.get("EMAIL_UNSUB_SECRET") or os.environ.get("RESEND_API_KEY")
    if not key:
        raise HTTPException(503, "Client links are not configured on this server.")  # never sign with a guessable key
    return hmac.new(key.encode(), f"risk:{lead_id}.{exp}".encode(), hashlib.sha256).hexdigest()[:32]


def _risk_link_lead(token: str) -> dict:
    """The lead a risk-profiling link was made for. 410 when the link is forged, expired or already used."""
    gone = HTTPException(410, "This link is invalid, expired or already used. Please ask your advisor for a new one.")
    try:
        lead_id, exp, sig = token.rsplit(".", 2)
        ok = int(exp) > datetime.now(UTC).timestamp() and hmac.compare_digest(sig, _risk_link_sig(lead_id, int(exp)))
    except ValueError:
        ok = False
    lead = get_crm_repository().get_lead(lead_id) if ok else None
    if not lead or lead["status"] == "converted":
        raise gone
    return lead


class RiskLinkIn(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    email: str | None = Field(None, max_length=255)
    mobile: str | None = Field(None, max_length=20)


@router.post("/risk-links", status_code=201)
def create_risk_link(body: RiskLinkIn, me: Me):
    """Staff: make a one-off risk-profiling link for a client. The client's CRM lead is created now (owned by the
    sender) so follow-up starts at once; the link only ever opens that client's questionnaire."""
    repo = get_crm_repository()
    lead = repo.create_lead(
        name=body.name.strip(), email=_check_email(body.email), mobile=_check_mobile(body.mobile), source="plan_link",
        status="new", assigned_rm_id=me["id"], notes="Risk profiling link sent; awaiting client.", actor_id=me["id"],
    )
    repo.create_activity(
        kind="followup", subject=f"Risk profiling link sent: {lead['name']}", body="Awaiting the client's questionnaire.",
        lead_id=lead["id"], assigned_rm_id=me["id"], actor_id=me["id"],
    )
    exp = int((datetime.now(UTC) + timedelta(days=RISK_LINK_DAYS)).timestamp())
    return {"lead_id": lead["id"], "path": f"/risk-profile?t={lead['id']}.{exp}.{_risk_link_sig(lead['id'], exp)}", "days": RISK_LINK_DAYS}


@router.get("/public/risk-link/{token}")
def public_risk_link(token: str, request: Request):
    """The client page calls this first: proves the link is live and prefills what the advisor already knows."""
    _check_auth_rate_limit(request)
    lead = _risk_link_lead(token)
    return {"name": lead["name"], "email": lead.get("email") or "", "mobile": lead.get("mobile") or ""}


class PublicRiskProfile(BaseModel):
    token: str = Field(max_length=200)
    name: str = Field(min_length=2, max_length=200)
    email: str = Field(min_length=3, max_length=255)
    phone: str = Field(min_length=8, max_length=20)
    consent: bool
    age: int = Field(ge=18, le=80)
    employment_type: str
    dependents: int = Field(0, ge=0, le=15)
    monthly_income: int = Field(gt=0)
    monthly_expenses: int = Field(0, ge=0)
    monthly_emi: int = Field(0, ge=0)
    liquid_assets: int = Field(0, ge=0)
    investments: int = Field(0, ge=0)
    liabilities: int = Field(0, ge=0)
    term_cover: int = Field(0, ge=0)
    health_cover: int = Field(0, ge=0)
    retirement_age: int = Field(60, ge=40, le=80)
    answers: dict[str, int]


@router.post("/public/risk-profile")
def public_risk_profile(body: PublicRiskProfile, request: Request):
    """Client-facing risk profiling, only through an advisor's one-off link: scores the client, fills in their CRM lead,
    records the suitability result and returns the PDF. Single use; no portal login is created for the client."""
    from app.api.backoffice import BackofficeRiskProfileRequest, risk_profile_report
    from app.api.crm_products import _ensure_schema, _store

    _check_auth_rate_limit(request)
    lead = _risk_link_lead(body.token)
    if not body.consent:
        raise HTTPException(422, "Consent is required.")
    if len(body.answers) != 10 or any(not 0 <= v <= 4 for v in body.answers.values()):
        raise HTTPException(422, "Answer all 10 questions.")
    name, email = body.name.strip(), _check_email(body.email)
    mobile = _check_mobile(re.sub(r"[^\d+]", "", body.phone.strip()))
    if sqlite.get_customer_by_email(email) or sqlite.get_customer_by_mobile(mobile):
        raise HTTPException(409, "These details are already registered with us. Please contact your advisor.")
    rm_id = lead["assigned_rm_id"]

    profile, pdf = risk_profile_report(BackofficeRiskProfileRequest(
        **body.model_dump(exclude={"name", "email", "phone", "consent", "token"}), first_name=name,
    ))
    repo = get_crm_repository()
    repo.update_lead(lead["id"], {"name": name, "email": email, "mobile": mobile}, actor_id="risk_profile_link")
    try:
        res = repo.convert_lead(
            lead["id"], actor_id="risk_profile_link", owner_rm_id=rm_id, password_hash=_hash_password(secrets.token_urlsafe(32)),
        )
    except CrmCoreError as e:
        raise HTTPException(409, str(e)) from e
    _ensure_schema()
    band = profile["band"]
    _store().create_suitability({
        "customer_id": res["customer_id"], "risk_band": band, "recorded_by_rm_id": rm_id, "objectives": "Client risk profiling via advisor link",
        "financial_status": f"Monthly income Rs {body.monthly_income:,}; capacity {profile['capacity']['score']}/100",
        "investment_experience": None, "score": profile["tolerance"], "answers": json.dumps(body.answers),
        "review_due": (datetime.now(IST).date() + timedelta(days=365)).isoformat(), "max_riskometer": p3.BAND_MAX_RISKOMETER[band],
    })
    repo.create_activity(
        kind="review", subject=f"Risk profile completed: {name} ({band})",
        body=f"Tolerance {profile['tolerance']}, capacity {profile['capacity']['score']}/100. Follow up with suitable products.",
        lead_id=lead["id"], assigned_rm_id=rm_id, actor_id="risk_profile_link",
    )
    return Response(
        content=pdf, media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="risk-profile.pdf"'},
    )


class PublicPlanLead(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    email: str = Field(min_length=3, max_length=255)
    phone: str = Field(min_length=8, max_length=20)
    consent: bool
    ref: str | None = Field(None, max_length=64)
    plan: dict[str, str] = Field(default_factory=dict, max_length=16)
    recorded: bool = Field(False, description="Lead and activity already saved by an earlier call; only email now")
    pdf_base64: str | None = Field(None, max_length=4_200_000)


@router.post("/public/plan-lead")
def public_plan_lead(body: PublicPlanLead, request: Request):
    """Goal-plan page: saves the visitor as a lead (once), logs a "Risk profiling" activity for Operations, and
    optionally emails them their plan PDF. No staff session; rate limited like signup."""
    _check_auth_rate_limit(request)
    if not body.consent:
        raise HTTPException(422, "Consent is required.")
    name, email = body.name.strip(), _check_email(body.email)
    mobile = _check_mobile(re.sub(r"[^\d+]", "", body.phone.strip()))
    plan = {k[:40]: v[:200] for k, v in body.plan.items()}
    summary = " · ".join(f"{k}: {v}" for k, v in plan.items())
    pdf = None
    if body.pdf_base64:
        try:
            pdf = base64.b64decode(body.pdf_base64, validate=True)
        except ValueError as e:
            raise HTTPException(422, "Invalid PDF.") from e
        if not pdf.startswith(b"%PDF") or len(pdf) > 3_000_000:
            raise HTTPException(422, "Invalid PDF.")
    if not body.recorded:
        rm_id = body.ref if body.ref and (sqlite.get_customer_by_id(body.ref) or {}).get("role") in ("rm", "admin") else None
        repo = get_crm_repository()
        sqlite.get_customer_by_email(email)  # opens the customers table that find_duplicates reads
        known = [d["id"] for d in find_duplicates(name=name, email=email, mobile=mobile, pan_last4=None, viewer_rm_id=None) if d["type"] == "lead" and d["id"]]
        lead_id = known[0] if known else repo.create_lead(
            name=name, email=email, mobile=mobile, source="website", status="new", assigned_rm_id=rm_id,
            notes=f"Goal plan via risk profiling page. {summary}", actor_id="risk_profile_link",
        )["id"]
        repo.create_activity(kind="review", subject=f"Risk profiling: {name}", body=summary, lead_id=lead_id, assigned_rm_id=rm_id, actor_id="risk_profile_link")
    error = None
    if pdf:
        text = (f"Hi {name.split()[0]},\n\nYour Fund Horizon plan summary is attached. One of our advisors will call you soon to understand your goals better.\n\n"
                "Illustration only: assumed returns are not guaranteed, and mutual fund investments are subject to market risks.\n"
                "Fund Horizon · AMFI Registered Mutual Fund Distributor · ARN 345439")
        try:
            send_email(email, "Your Fund Horizon plan", text, attachments=[("fund-horizon-plan.pdf", pdf)])
        except MailerError as e:
            error = str(e)
    return {"emailed": bool(pdf) and error is None, "error": error}


class CrosswordResult(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    phone: str = Field(min_length=8, max_length=20)
    puzzle_id: int = Field(ge=0, lt=1000)
    words_correct: int = Field(ge=0, le=30)
    words_total: int = Field(ge=1, le=30)
    seconds_used: int = Field(ge=0, le=600)


class CrosswordCheck(BaseModel):
    phone: str = Field(min_length=8, max_length=20)


def _crossword_played(phone: str) -> bool:
    digits = re.sub(r"\D", "", phone)[-10:]
    return len(digits) >= 8 and get_crm_repository().crossword_played(digits)


@router.post("/public/crossword/check")
def public_crossword_check(body: CrosswordCheck):
    """Lets the game refuse a mobile number that already played, before the timer starts."""
    return {"played": _crossword_played(body.phone)}


@router.post("/public/crossword", status_code=201)
def public_crossword_result(body: CrosswordResult):
    """Public crossword game result (QR scan). Saves a lead with source='crossword' and returns a random token."""
    if body.words_correct > body.words_total:
        raise HTTPException(422, "words_correct exceeds words_total")
    if _crossword_played(body.phone):
        raise HTTPException(409, "This mobile number has already played the game.")
    token = f"FH-{secrets.randbelow(900000) + 100000}"
    notes = (
        f"Crossword token {token} | Puzzle #{body.puzzle_id + 1} | "
        f"{body.words_correct}/{body.words_total} words correct | {body.seconds_used}s used"
    )
    lead = get_crm_repository().create_lead(
        name=body.name.strip(),
        mobile=re.sub(r"[^\d+]", "", body.phone.strip()),
        source="crossword",
        status="new",
        notes=notes,
        actor_id="crossword_game",
    )
    return {"success": True, "token": token, "lead_id": lead["id"]}


@router.post("/leads", status_code=201)
def create_lead(body: LeadCreate, me: Me):
    name = _clean_str(body.name, "name")
    assert name is not None
    _check_enum(body.source, LEAD_SOURCES, "source")
    assigned = _assignee(me, body.assigned_rm_id, create=True)
    email, mobile = _check_email(body.email), _check_mobile(body.mobile)
    if not body.allow_duplicates:
        strong = [
            m for m in find_duplicates(name=name, email=email, mobile=mobile, pan_last4=None, viewer_rm_id=_viewer(me))
            if set(m["reasons"]) - {"name"}
        ]
        if strong:
            raise HTTPException(
                409,
                detail={
                    "message": "Possible duplicate: a record with the same " + " / ".join(sorted({r for m in strong for r in m["reasons"] if r != "name"}))
                    + " already exists. Resubmit with allow_duplicates=true to continue.",
                    "matches": strong,
                },
            )
    repo = get_crm_repository()
    return repo.create_lead(
        name=name,
        email=email,
        mobile=mobile,
        source=body.source,
        status="new",
        assigned_rm_id=assigned,
        notes=body.notes,
        actor_id=me["id"],
    )


@router.patch("/leads/{lead_id}")
def update_lead(lead_id: str, body: LeadUpdate, me: Me):
    repo = get_crm_repository()
    lead = _get_visible(repo.get_lead, lead_id, me, _scope(me), _visible_lead, "Lead")
    fields: dict[str, Any] = {}
    if "status" in body.model_fields_set:
        _check_enum(body.status, LEAD_STATUSES, "status")
        if body.status == "converted" and lead["status"] != "converted":
            raise HTTPException(422, "Use the convert action to convert a lead.")
        if lead["status"] == "converted" and body.status != "converted":
            raise HTTPException(422, "A converted lead cannot be reopened.")
        fields["status"] = body.status
    if "assigned_rm_id" in body.model_fields_set:
        fields["assigned_rm_id"] = _assignee(me, body.assigned_rm_id, create=False)
    if "notes" in body.model_fields_set:
        fields["notes"] = body.notes
    if "name" in body.model_fields_set:
        if body.name is None:
            raise HTTPException(422, "name cannot be empty")
        fields["name"] = _clean_str(body.name, "name")
    if "email" in body.model_fields_set:
        fields["email"] = _check_email(body.email)
    if "mobile" in body.model_fields_set:
        fields["mobile"] = _check_mobile(body.mobile)
    updated = repo.update_lead(lead_id, fields, actor_id=me["id"])
    if not updated:
        raise HTTPException(404, "Lead not found")
    return updated


@router.post("/leads/{lead_id}/convert")
def convert_lead(lead_id: str, body: LeadConvert, me: Me):
    repo = get_crm_repository()
    scope = _scope(me)
    lead = _get_visible(repo.get_lead, lead_id, me, scope, _visible_lead, "Lead")
    if lead["status"] == "converted":
        raise HTTPException(422, "This lead has already been converted.")
    if body.member_role is not None:
        _check_enum(body.member_role, MEMBER_ROLES, "member_role")
    if lead.get("email"):
        _check_email(lead["email"])
    if lead.get("mobile"):
        _check_mobile(lead["mobile"])

    if body.household_id:
        h = repo.get_household(body.household_id)
        if not h:
            raise HTTPException(404, "Household not found")
        if not _visible_household(h, me, scope):
            raise HTTPException(403, "You do not have permission to use this household.")

    owner_rm_id = me["id"] if me["role"] == "rm" else lead.get("assigned_rm_id")
    _require_rm_account(owner_rm_id)

    # No usable login unless the RM explicitly invites the client to the portal.
    temp_password: str | None = None
    if body.invite_to_portal:
        password = body.password
        if not password:
            password = temp_password = secrets.token_urlsafe(24)
    else:
        password = secrets.token_urlsafe(32)  # unknowable; the client cannot sign in

    household_name = (body.household_name or "").strip() or None
    result = guard(
        repo.convert_lead,
        lead_id,
        actor_id=me["id"],
        owner_rm_id=owner_rm_id,
        password_hash=_hash_password(password),
        household_id=body.household_id,
        household_name=household_name,
        member_role=body.member_role or ("other" if body.household_id else "primary"),
    )
    result["invited"] = body.invite_to_portal
    if temp_password is not None:
        result["temp_password"] = temp_password  # returned once; never stored in plain text
    return result


# ---------------------------------------------------------------------------
# Opportunities
# ---------------------------------------------------------------------------
def _check_stage(product_line: str, stage: str | None, field: str = "stage") -> str:
    stages = OPPORTUNITY_STAGES[product_line]
    if stage is None:
        return stages[0]
    if stage not in stages and stage != LOST_STAGE:
        raise HTTPException(422, f"{field} must be one of: {', '.join(stages + [LOST_STAGE])}")
    return stage


@router.get("/opportunities")
def list_opportunities(
    me: Me,
    response: Response,
    page: PageParams,
    product_line: str | None = Query(None),
    stage: str | None = Query(None),
    household_id: str | None = Query(None),
    assigned_rm_id: str | None = Query(None),
    open: bool = Query(False, description="Exclude won and lost"),
    won_this_month: bool = Query(False, description="Won opportunities closed in the current IST month"),
):
    _check_enum(product_line, PRODUCT_LINES, "product_line")
    repo = get_crm_repository()
    opps = guard(
        repo.list_opportunities,
        product_line=product_line,
        stage=WON_STAGE if won_this_month else stage,
        exclude_stages=CLOSED_STAGES if open else (),
        closed_from=month_start_utc() if won_this_month else None,
        household_id=household_id,
        assigned_rm_id=_owner(me, assigned_rm_id),
        viewer_rm_id=_viewer(me),
        page=page,
    )
    send_total(response, page)
    hh = repo.household_names([o["household_id"] for o in opps if o.get("household_id")])
    cust = repo.customer_names([o["customer_id"] for o in opps if o.get("customer_id")])
    return [{**o, "household_name": hh.get(o.get("household_id")), "customer_name": cust.get(o.get("customer_id"))} for o in opps]


@router.get("/opportunities/{opportunity_id}")
def get_opportunity(opportunity_id: str, me: Me):
    repo = get_crm_repository()
    opp = _get_visible(repo.get_opportunity, opportunity_id, me, _scope(me), _visible_opportunity, "Opportunity")
    hh = repo.household_names([opp["household_id"]] if opp.get("household_id") else [])
    cust = repo.customer_names([opp["customer_id"]] if opp.get("customer_id") else [])
    return {**opp, "household_name": hh.get(opp.get("household_id")), "customer_name": cust.get(opp.get("customer_id"))}


@router.post("/opportunities", status_code=201)
def create_opportunity(body: OpportunityCreate, me: Me):
    _check_enum(body.product_line, PRODUCT_LINES, "product_line")
    stage = _check_stage(body.product_line, body.stage)
    if stage in CLOSED_STAGES:
        raise HTTPException(422, "New opportunities must start in an open stage.")
    title = _clean_str(body.title, "title")
    assert title is not None
    scope = _scope(me)
    repo = get_crm_repository()
    if body.household_id:
        h = repo.get_household(body.household_id)
        if not h:
            raise HTTPException(404, "Household not found")
        if not _visible_household(h, me, scope):
            raise HTTPException(403, "You do not have permission to use this household.")
    if body.customer_id:
        _customer_or_404(body.customer_id)
        if not scope.admin and body.customer_id not in scope.customer_ids:
            raise HTTPException(403, "You do not have permission to use this customer.")
    assigned = _assignee(me, body.assigned_rm_id, create=True)
    probability = body.probability if body.probability is not None else default_probability(body.product_line, stage)
    riskometer, suitability, note = _suitability_for(body, me, repo)
    opp = repo.create_opportunity(
        household_id=body.household_id,
        customer_id=body.customer_id,
        product_line=body.product_line,
        title=title,
        amount=body.amount,
        stage=stage,
        probability=probability,
        expected_close=_check_date(body.expected_close, "expected_close"),
        assigned_rm_id=assigned,
        notes=body.notes,
        scheme_code=body.scheme_code,
        riskometer=riskometer,
        suitability_note=note,
        actor_id=me["id"],
    )
    return _with_warnings(opp, [suitability["message"]] if suitability["level"] != "ok" and suitability["message"] else [])


def _suitability_for(body: OpportunityCreate, me: dict, repo) -> tuple[int | None, dict, str | None]:
    """Riskometer vs the client's assessed limit: warn one step over, block two or more (admin may override with a reason)."""
    riskometer = body.riskometer
    if riskometer is None and body.scheme_code:
        info = p3.latest_navs([body.scheme_code]).get(body.scheme_code)
        riskometer = p3.riskometer_for_category((info or {}).get("category"))
    if riskometer is None and body.product_line == "pms":
        riskometer = 6  # PMS carries no scheme riskometer; treat as the highest until an explicit value is given
    if body.product_line not in ("mutual_fund", "pms") or riskometer is None:
        return None, {"level": "ok", "message": None, "gap": None}, None
    client = body.customer_id
    if not client and body.household_id:
        h = repo.get_household(body.household_id)
        client = (h or {}).get("primary_customer_id")
        if not client:  # the household's primary member, else the earliest-added one
            members = repo.list_household_members(body.household_id)
            primary = next((m for m in members if m["role"] == "primary"), members[0] if members else None)
            client = primary["customer_id"] if primary else None
    check = p3.suitability_check(riskometer, client)
    note = check["message"]
    if check["level"] == "block":
        reason = (body.suitability_override_reason or "").strip()
        if me["role"] != "admin" or not reason:
            raise HTTPException(422, f"Suitability block: {check['message']} An admin can proceed only with a documented reason.")
        note = f"{check['message']} Override by {me['name']}: {reason}"
    return riskometer, check, note


def _stage_change_fields(opp: dict, body: OpportunityUpdate) -> dict[str, Any]:
    """Validate a stage move against the transitions map and derive close fields."""
    new = _check_stage(opp["product_line"], body.stage)
    if new == opp["stage"]:
        return {}
    if new not in allowed_transitions(opp["product_line"]).get(opp["stage"], set()):
        if opp["stage"] in CLOSED_STAGES:
            raise HTTPException(422, f"A {opp['stage']} opportunity is final and cannot change stage.")
        raise HTTPException(422, f"Cannot move from {opp['stage']} to {new}.")
    fields: dict[str, Any] = {"stage": new}
    if "probability" not in body.model_fields_set:
        fields["probability"] = default_probability(opp["product_line"], new)
    if new == WON_STAGE:
        won_amount = body.won_amount if body.won_amount is not None else (body.amount or opp.get("amount"))
        if won_amount is None:
            raise HTTPException(422, "won_amount is required to mark an opportunity won.")
        fields.update(won_amount=won_amount, closed_at=_utcnow(), lost_reason=None)
    elif new == LOST_STAGE:
        reason = (body.lost_reason or "").strip()
        if not reason:
            raise HTTPException(422, "lost_reason is required to mark an opportunity lost.")
        fields.update(lost_reason=reason, closed_at=_utcnow())
    return fields


@router.patch("/opportunities/{opportunity_id}")
def update_opportunity(opportunity_id: str, body: OpportunityUpdate, me: Me):
    repo = get_crm_repository()
    scope = _scope(me)
    opp = _get_visible(
        repo.get_opportunity,
        opportunity_id,
        me,
        scope,
        lambda o, m, s: _visible_opportunity(o, m, s),
        "Opportunity",
    )
    fields: dict[str, Any] = {}
    if "stage" in body.model_fields_set:
        fields.update(_stage_change_fields(opp, body))
    if "probability" in body.model_fields_set:
        fields["probability"] = body.probability
    if "amount" in body.model_fields_set:
        fields["amount"] = body.amount
    if "expected_close" in body.model_fields_set:
        fields["expected_close"] = _check_date(body.expected_close, "expected_close")
    if "notes" in body.model_fields_set:
        fields["notes"] = body.notes
    if "title" in body.model_fields_set:
        fields["title"] = _clean_str(body.title, "title")
    if "assigned_rm_id" in body.model_fields_set:
        fields["assigned_rm_id"] = _assignee(me, body.assigned_rm_id, create=False)
    updated = repo.update_opportunity(opportunity_id, fields, actor_id=me["id"])
    if not updated:
        raise HTTPException(404, "Opportunity not found")
    return updated


@router.get("/pipeline")
def pipeline_summary(me: Me, product_line: str | None = Query(None)):
    """Open pipeline by stage. Won and lost are excluded from the totals and reported under ``closed``."""
    _check_enum(product_line, PRODUCT_LINES, "product_line")
    repo = get_crm_repository()
    viewer = _viewer(me)
    opps = repo.list_opportunities(product_line=product_line, exclude_stages=CLOSED_STAGES, viewer_rm_id=viewer)
    if product_line:
        ordered = open_stages(product_line)
    else:
        ordered = []
        for line in PRODUCT_LINES:
            for st in open_stages(line):
                if st not in ordered:
                    ordered.append(st)
    stages = []
    total_value = 0
    for st in ordered:
        bucket = [o for o in opps if o["stage"] == st]
        value = sum(o["amount"] or 0 for o in bucket)
        stages.append({"stage": st, "count": len(bucket), "value": value})
        total_value += value
    closed = {}
    for st in CLOSED_STAGES:
        rows = repo.list_opportunities(product_line=product_line, stage=st, viewer_rm_id=viewer)
        key = "won_amount" if st == WON_STAGE else "amount"
        closed[st] = {"count": len(rows), "value": sum((o[key] if o.get(key) is not None else o["amount"]) or 0 for o in rows)}
    return {"stages": stages, "total_value": total_value, "total_count": len(opps), "closed": closed}


# ---------------------------------------------------------------------------
# Activities
# ---------------------------------------------------------------------------
@router.get("/activities")
def list_activities(
    me: Me,
    response: Response,
    page: PageParams,
    assigned_rm_id: str | None = Query(None),
    household_id: str | None = Query(None),
    customer_id: str | None = Query(None),
    opportunity_id: str | None = Query(None),
    case_id: str | None = Query(None),
    lead_id: str | None = Query(None),
    done: bool | None = Query(None),
    due_before: str | None = Query(None),
    overdue: bool = Query(False, description="Open tasks due before today (IST)"),
):
    repo = get_crm_repository()
    rows = guard(
        repo.list_activities,
        overdue_before=today_ist() if overdue else None,
        assigned_rm_id=_owner(me, assigned_rm_id),
        household_id=household_id,
        customer_id=customer_id,
        opportunity_id=opportunity_id,
        case_id=case_id,
        lead_id=lead_id,
        done=False if overdue else done,
        due_before=due_before,
        viewer_rm_id=_viewer(me),
        page=page,
    )
    send_total(response, page)
    return rows


@router.post("/activities", status_code=201)
def create_activity(body: ActivityCreate, me: Me):
    _check_enum(body.kind, ACTIVITY_KINDS, "kind")
    subject = _clean_str(body.subject, "subject")
    assert subject is not None
    scope = _scope(me)
    repo = get_crm_repository()
    if body.household_id:
        h = repo.get_household(body.household_id)
        if not h:
            raise HTTPException(404, "Household not found")
        if not _visible_household(h, me, scope):
            raise HTTPException(403, "You do not have permission to use this household.")
    if body.customer_id:
        _customer_or_404(body.customer_id)
        if not scope.admin and body.customer_id not in scope.customer_ids:
            raise HTTPException(403, "You do not have permission to use this customer.")
    if body.opportunity_id:
        opp = repo.get_opportunity(body.opportunity_id)
        if not opp:
            raise HTTPException(404, "Opportunity not found")
        if not _visible_opportunity(opp, me, scope):
            raise HTTPException(403, "You do not have permission to use this opportunity.")
    if body.case_id:
        case = repo.get_case(body.case_id)
        if not case:
            raise HTTPException(404, "Case not found")
        if not _visible_case(case, me, scope):
            raise HTTPException(403, "You do not have permission to use this case.")
    if body.lead_id:
        _get_visible(repo.get_lead, body.lead_id, me, scope, _visible_lead, "Lead")
    assigned = _assignee(me, body.assigned_rm_id, create=True)
    due_at = _check_date(body.due_at, "due_at")
    row = repo.create_activity(
        kind=body.kind,
        subject=subject,
        body=body.body,
        household_id=body.household_id,
        customer_id=body.customer_id,
        opportunity_id=body.opportunity_id,
        case_id=body.case_id,
        lead_id=body.lead_id,
        policy_id=body.policy_id,
        fd_id=body.fd_id,
        due_at=due_at,
        assigned_rm_id=assigned,
        actor_id=me["id"],
    )
    return _with_warnings(row, _past_warnings(due_at))


EMAIL_EXTS = {"pdf", "xlsx", "xls", "csv", "docx", "png", "jpg", "jpeg", "txt"}
# No file-count cap. Resend rejects a message over 40 MB after base64 (x4/3), so ~30 MB raw is the real ceiling.
EMAIL_MAX_BYTES, EMAIL_MAX_RECIPIENTS = 30 * 1024 * 1024, 50
EXTRACT_MAX_BYTES = 15 * 1024 * 1024  # OCR autofill only; sending is not limited by this
EMAIL_RE = re.compile(r"[^@\s<>,;]+@[^@\s<>,;]+\.[^@\s<>,;]+")
PUBLIC_API_URL = os.environ.get("PUBLIC_API_URL", "https://api.fundhorizon.website")


def _unsub_token(customer_id: str) -> str:
    key = os.environ.get("EMAIL_UNSUB_SECRET") or os.environ.get("RESEND_API_KEY") or "unset"
    return hmac.new(key.encode(), customer_id.encode(), hashlib.sha256).hexdigest()[:32]


def _optouts():
    from app.api.backoffice import _REPO  # lazy: backoffice imports heavy modules

    return _REPO


# ---------------------------------------------------------------------------
# Email HTML sanitiser (used by POST /api/crm/email)
# ---------------------------------------------------------------------------
# Allowlist ONLY: p, br, strong, b, em, i, u, ul, ol, li, a (http/https/mailto
# href only), span (font-family, font-size, colour only), div, img (https src
# only). Everything else — tags, event-handler attributes, script/style
# contents — is stripped. Text is re-escaped, so no markup survives in text
# nodes either.
_EMAIL_HTML_TAGS = {"p", "br", "strong", "b", "em", "i", "u", "ul", "ol", "li", "a", "span", "div", "img"}
_EMAIL_HTML_DROP_CONTENT = {"script", "style"}
_EMAIL_SPAN_STYLES = {"font-family", "font-size", "color"}


def _clean_span_style(style: str) -> str:
    kept = []
    for decl in style.split(";"):
        if ":" not in decl:
            continue
        prop, _, value = decl.partition(":")
        prop, value = prop.strip().lower(), value.strip()
        if prop not in _EMAIL_SPAN_STYLES or not value:
            continue
        low = value.lower()
        if any(bad in low for bad in ("url", "expression", "javascript", "<", ">", "/*", "\\")) or "(" in value or ")" in value:
            continue
        kept.append(f"{prop}: {value}")
    return "; ".join(kept)


def sanitize_email_html(value: str) -> str:
    """Return ``value`` reduced to the email HTML allowlist above."""
    out: list[str] = []
    drop_depth = 0

    class _Sanitizer(HTMLParser):
        def handle_starttag(self, tag, attrs):
            nonlocal drop_depth
            tag = tag.lower()
            if tag in _EMAIL_HTML_DROP_CONTENT:
                drop_depth += 1
                return
            if drop_depth:
                return
            if tag not in _EMAIL_HTML_TAGS:
                return
            kept: dict[str, str] = {}
            for name, val in attrs:
                name, val = name.lower(), (val or "")
                if tag == "a" and name == "href":
                    href = val.strip()
                    if href.lower().startswith(("http://", "https://", "mailto:")):
                        kept["href"] = href
                elif tag == "span" and name == "style":
                    if cleaned := _clean_span_style(val):
                        kept["style"] = cleaned
                elif tag == "img" and name == "src":
                    if val.strip().lower().startswith("https://"):
                        kept["src"] = val.strip()
                elif tag == "img" and name == "alt":
                    kept["alt"] = val
            attr_text = "".join(f' {k}="{_html_escape(v, quote=True)}"' for k, v in kept.items())
            out.append(f"<{tag}{attr_text}>" if tag != "br" else "<br>")

        def handle_startendtag(self, tag, attrs):
            self.handle_starttag(tag, attrs)

        def handle_endtag(self, tag):
            nonlocal drop_depth
            tag = tag.lower()
            if tag in _EMAIL_HTML_DROP_CONTENT:
                drop_depth = max(0, drop_depth - 1)
                return
            if drop_depth or tag not in _EMAIL_HTML_TAGS or tag in ("br", "img"):
                return
            out.append(f"</{tag}>")

        def handle_data(self, data):
            if not drop_depth:
                out.append(_html_escape(data))

    _Sanitizer().feed(value or "")
    return "".join(out)


def _parse_send_at(value: str | None) -> str | None:
    if not value:
        return None
    try:
        at = datetime.fromisoformat(value)
    except ValueError:
        raise HTTPException(422, "send_at must be an ISO date-time") from None
    at = at if at.tzinfo else at.replace(tzinfo=UTC)
    now = datetime.now(UTC)
    if not now + timedelta(minutes=1) <= at <= now + timedelta(days=30):
        raise HTTPException(422, "Schedule between a minute and 30 days from now.")
    return at.astimezone(UTC).isoformat()


@router.post("/email/extract")
async def email_extract(me: Me, file: Annotated[UploadFile, File()]):
    """Suggest client / document type / subject / message from an attachment (local OCR, nothing is stored or sent)."""
    from starlette.concurrency import run_in_threadpool

    from app.email_extract import extract_text, suggest

    name = re.sub(r"[^\w.\- ]", "_", (file.filename or "file").rsplit("/", 1)[-1])[:120]
    if name.rsplit(".", 1)[-1].lower() not in EMAIL_EXTS:
        raise HTTPException(422, "Unsupported file type.")
    data = await file.read(EXTRACT_MAX_BYTES + 1)
    if len(data) > EXTRACT_MAX_BYTES:
        raise HTTPException(422, "File is too large to read automatically.")
    return suggest(name, await run_in_threadpool(extract_text, name, data))


@router.post("/email")
async def email_customers(
    me: Me,
    subject: Annotated[str, Form(min_length=1, max_length=200)],
    message: Annotated[str, Form(min_length=1, max_length=10000)],
    message_html: Annotated[str, Form(max_length=50000, description="Sanitised rich-text body; plain message is the fallback")] = "",
    customer_ids: Annotated[str, Form(description="JSON list of customer ids")] = "[]",
    emails: Annotated[str, Form(description="JSON list of any other email addresses")] = "[]",
    files: Annotated[list[UploadFile], File()] = [],  # noqa: B006 - FastAPI reads, never mutates
    statement: Annotated[bool, Form(description="Attach each client's own holdings statement PDF")] = False,
    filing_id: Annotated[str | None, Form(max_length=64)] = None,
    send_at: Annotated[str | None, Form(max_length=40)] = None,
):
    """Email one or more customers via Resend: a contact, a household's members, anyone found by search.

    Optional attachments: uploaded files, each client's generated holdings statement, or a stored Operations filing.
    ``{name}`` in subject/message (and in message_html, after sanitising) becomes the first name.
    ``send_at`` schedules it (Resend holds it, max 30 days). When message_html is given it is
    sanitised (see sanitize_email_html) and sent as the HTML body, with the plain message as fallback.
    One email per recipient, logged on that client's timeline. Opted-out clients are skipped; every email carries a
    one-click unsubscribe. Same visibility rule as activities."""
    try:
        ids = list(dict.fromkeys(json.loads(customer_ids)))
        extra = list(dict.fromkeys(e.strip().lower() for e in json.loads(emails)))
        assert all(isinstance(i, str) for i in ids) and ids + extra
    except (ValueError, AssertionError, AttributeError, TypeError):
        raise HTTPException(422, "Provide at least one customer id or email address (as JSON lists).") from None
    if bad := [e for e in extra if not EMAIL_RE.fullmatch(e)]:
        raise HTTPException(422, f"Not a valid email address: {bad[0]}")
    ids += [f"email:{e}" for e in extra]  # a custom address is its own recipient key (also used for opt-out)
    if len(ids) > EMAIL_MAX_RECIPIENTS:
        raise HTTPException(422, f"At most {EMAIL_MAX_RECIPIENTS} recipients per send.")
    when = _parse_send_at(send_at)
    if when and (statement or filing_id or any(f.filename for f in files)):
        raise HTTPException(422, "Resend cannot schedule emails with attachments. Send now, or remove the attachments.")
    files = [f for f in files if f.filename]
    attach: list[tuple[str, bytes]] = []
    for f in files:
        name = re.sub(r"[^\w.\- ]", "_", f.filename.rsplit("/", 1)[-1])[:120]
        if name.rsplit(".", 1)[-1].lower() not in EMAIL_EXTS:
            raise HTTPException(422, f"“{name}”: attachments must be {', '.join(sorted(EMAIL_EXTS))}.")
        attach.append((name, await f.read()))
    if filing_id:
        pdf = _optouts().get_filing_pdf(filing_id)
        filing = _optouts().get_filing(filing_id)
        if pdf is None or filing is None:
            raise HTTPException(404, "Filing not found")
        attach.append((re.sub(r"[^\w.\- ]", "_", filing["form_title"])[:100] + ".pdf", pdf))
    if sum(len(b) for _, b in attach) > EMAIL_MAX_BYTES:
        raise HTTPException(422, f"Attachments total over {EMAIL_MAX_BYTES // 1024 // 1024} MB, the most an email can carry.")
    scope, repo = _scope(me), get_crm_repository()
    results = []
    for cid in ids:
        custom = cid.startswith("email:")
        customer = {"name": cid[6:], "email": cid[6:]} if custom else sqlite.get_customer_by_id(cid)
        if not customer:
            results.append({"customer_id": cid, "name": None, "ok": False, "error": "Customer not found"})
            continue
        entry = {"customer_id": cid, "name": customer["name"], "ok": False, "error": None}
        to = (customer.get("email") or "").strip()
        own: list[tuple[str, bytes]] = []
        if not custom and not scope.admin and cid not in scope.customer_ids:
            entry["error"] = "You do not have permission to use this customer."
        elif custom and statement:
            entry["error"] = "A holdings statement needs a client record; this is a custom address."
        elif not to or to.endswith("@placeholder.invalid"):
            entry["error"] = "No email address on file."
        elif _optouts().email_opted_out(cid):
            entry["error"] = "This address has opted out of emails."
        elif statement:
            contact = p3.contact_by_customer(cid)
            rows = p3.value_holdings(p3.list_holdings(contact_ids=[contact["id"]])) if contact else []
            if rows:
                from app.report.statement_doc import build_holdings_statement

                try:
                    own = [("Holdings statement.pdf", build_holdings_statement(customer["name"], rows))]
                except Exception:  # one bad statement must not abort the rest of the batch
                    log.exception("statement build failed for %s", cid)
                    entry["error"] = "Could not build the holdings statement."
            else:
                entry["error"] = "No holdings on file to build a statement."
        if entry["error"]:
            results.append(entry)
            continue
        first = "there" if custom else (customer["name"] or "").split(" ")[0] or "there"
        subj, text = subject.replace("{name}", first), message.replace("{name}", first)
        unsub = f"{PUBLIC_API_URL}/api/crm/public/unsubscribe?c={quote(cid, safe='')}&t={_unsub_token(cid)}"
        html_body = None
        if message_html.strip():
            html_body = sanitize_email_html(message_html).replace("{name}", _html_escape(first))
            html_body += f"<p>Don't want these emails? <a href=\"{_html_escape(unsub, quote=True)}\">Unsubscribe</a></p>"
        names = [n for n, _ in attach + own]
        try:
            email_id = send_email(
                to, subj, f"{text}\n\n--\nDon't want these emails? Unsubscribe: {unsub}", attach + own, scheduled_at=when,
                headers={"List-Unsubscribe": f"<{unsub}>", "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"},
                html=html_body,
            )
            entry["ok"] = True  # delivered; a logging failure below must not report it as failed or stop the batch
            note = ("\n\nAttachments: " + ", ".join(names) if names else "") + (f"\n\nScheduled for {when}" if when else "")
            try:
                repo.create_activity(kind="email", subject=subj, body=(f"To: {to}\n\n" if custom else "") + text + note,
                                     customer_id=None if custom else cid, assigned_rm_id=me["id"] if custom else None,
                                     source_ref=f"resend:{email_id}" if email_id else None, actor_id=me["id"])
            except Exception:
                log.exception("email sent to %s but timeline log failed", cid)
        except MailerError as e:
            entry["error"] = str(e)
            if not e.configured:  # same for every recipient: stop and say so
                raise HTTPException(503, str(e)) from e
        results.append(entry)
    return {"sent": sum(r["ok"] for r in results), "failed": sum(not r["ok"] for r in results), "scheduled": bool(when), "results": results}


@router.get("/email/outbox")
def email_outbox(me: Me, response: Response, page: PageParams):
    """Emails sent from the CRM (newest first), limited to the clients this user can see."""
    repo = get_crm_repository()
    rows = guard(repo.list_activities, kind="email", viewer_rm_id=_viewer(me), page=page)
    names = repo.customer_names([r["customer_id"] for r in rows])
    send_total(response, page)
    return [{**r, "customer_name": names.get(r["customer_id"]) or (m.group(1) if (m := re.match(r"To: (\S+)", r.get("body") or "")) else None)} for r in rows]


def _visible_customer(customer_id: str, me: Me) -> None:
    _customer_or_404(customer_id)
    scope = _scope(me)
    if not scope.admin and customer_id not in scope.customer_ids:
        raise HTTPException(403, "You do not have permission to use this customer.")


class OptOut(BaseModel):
    opted_out: bool


@router.get("/customers/{customer_id}/email-optout")
def get_email_optout(customer_id: str, me: Me):
    _visible_customer(customer_id, me)
    return {"opted_out": _optouts().email_opted_out(customer_id)}


@router.put("/customers/{customer_id}/email-optout")
def set_email_optout(customer_id: str, body: OptOut, me: Me):
    """Staff record a client's request not to be emailed (or reverse it)."""
    _visible_customer(customer_id, me)
    _optouts().set_email_optout(customer_id, body.opted_out, f"staff:{me['id']}")
    return {"opted_out": body.opted_out}


@router.api_route("/public/unsubscribe", methods=["GET", "POST"], response_class=HTMLResponse)
def public_unsubscribe(c: str, t: str):
    """One-click unsubscribe from the link in every email. The token is an HMAC of the customer id."""
    if not hmac.compare_digest(t, _unsub_token(c)):
        raise HTTPException(400, "This unsubscribe link is not valid.")
    _optouts().set_email_optout(c, True, "client-link")
    return "<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><title>Unsubscribed</title><p style='margin:3rem auto;max-width:28rem;padding:0 1rem'>You have been unsubscribed and will not receive further emails from us.</p>"


@router.patch("/activities/{activity_id}")
def update_activity(activity_id: str, body: ActivityUpdate, me: Me):
    repo = get_crm_repository()
    scope = _scope(me)
    _get_visible(
        repo.get_activity,
        activity_id,
        me,
        scope,
        lambda a, m, s: _visible_activity(a, m, s),
        "Activity",
    )
    fields: dict[str, Any] = {}
    warnings: list[str] = []
    if "done_at" in body.model_fields_set:
        # done_at=null reopens the activity.
        fields["done_at"] = _check_date(body.done_at, "done_at") if body.done_at else None
    if "subject" in body.model_fields_set:
        if body.subject is None:
            raise HTTPException(422, "subject cannot be empty")
        fields["subject"] = _clean_str(body.subject, "subject")
    if "body" in body.model_fields_set:
        fields["body"] = body.body
    if "due_at" in body.model_fields_set:
        fields["due_at"] = _check_date(body.due_at, "due_at") if body.due_at else None
        warnings = _past_warnings(fields["due_at"])
    if "assigned_rm_id" in body.model_fields_set:
        fields["assigned_rm_id"] = _assignee(me, body.assigned_rm_id, create=False)
    updated = repo.update_activity(activity_id, fields, actor_id=me["id"])
    if not updated:
        raise HTTPException(404, "Activity not found")
    return _with_warnings(updated, warnings)


# ---------------------------------------------------------------------------
# Cases
# ---------------------------------------------------------------------------
@router.get("/cases")
def list_cases(
    me: Me,
    response: Response,
    page: PageParams,
    status: str | None = Query(None),
    customer_id: str | None = Query(None),
    sla_breaching: bool = Query(False, description="Open cases whose SLA date is before today (IST)"),
):
    _check_enum(status, CASE_STATUSES, "status")
    repo = get_crm_repository()
    cases = guard(
        repo.list_cases,
        status=status,
        statuses=CASE_OPEN_STATUSES if sla_breaching else (),
        sla_before=today_ist() if sla_breaching else None,
        customer_id=customer_id,
        viewer_rm_id=_viewer(me),
        page=page,
    )
    send_total(response, page)
    names = repo.customer_names([c["customer_id"] for c in cases])
    return [{**c, "customer_name": names.get(c.get("customer_id"))} for c in cases]


@router.get("/cases/{case_id}")
def get_case(case_id: str, me: Me):
    repo = get_crm_repository()
    case = _get_visible(repo.get_case, case_id, me, _scope(me), _visible_case, "Case")
    return {**case, "customer_name": _customer_name(case.get("customer_id"))}


@router.post("/cases", status_code=201)
def create_case(body: CaseCreate, me: Me):
    _check_enum(body.category, CASE_CATEGORIES, "category")
    subject = _clean_str(body.subject, "subject")
    assert subject is not None
    _customer_or_404(body.customer_id)
    scope = _scope(me)
    if not scope.admin and body.customer_id not in scope.customer_ids:
        raise HTTPException(403, "You do not have permission to open a case for this customer.")
    repo = get_crm_repository()
    return repo.create_case(
        customer_id=body.customer_id,
        category=body.category,
        subject=subject,
        body=body.body,
        status="open",
        sla_due_at=_check_date(body.sla_due_at, "sla_due_at"),
        actor_id=me["id"],
    )


@router.patch("/cases/{case_id}")
def update_case(case_id: str, body: CaseUpdate, me: Me):
    repo = get_crm_repository()
    scope = _scope(me)
    case = _get_visible(
        repo.get_case,
        case_id,
        me,
        scope,
        lambda c, m, s: _visible_case(c, m, s),
        "Case",
    )
    fields: dict[str, Any] = {}
    if "status" in body.model_fields_set:
        _check_enum(body.status, CASE_STATUSES, "status")
        fields["status"] = body.status
        if body.status in CASE_RESOLVED_STATUSES and not case.get("resolved_at"):
            fields["resolved_at"] = _utcnow()
        elif body.status not in CASE_RESOLVED_STATUSES:
            fields["resolved_at"] = None
    if "sla_due_at" in body.model_fields_set:
        fields["sla_due_at"] = _check_date(body.sla_due_at, "sla_due_at") if body.sla_due_at else None
    if "body" in body.model_fields_set:
        fields["body"] = body.body
    updated = repo.update_case(case_id, fields, actor_id=me["id"])
    if not updated:
        raise HTTPException(404, "Case not found")
    return updated


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
@router.get("/dashboard")
def dashboard(me: Me):
    repo = get_crm_repository()
    scope = _scope(me)
    viewer = _viewer(me)

    households = repo.list_households(rm_id=viewer)
    leads = [lead for lead in repo.list_leads(viewer_rm_id=viewer) if lead["status"] in ACTIVE_LEAD_STATUSES]

    opps = repo.list_opportunities(exclude_stages=CLOSED_STAGES, viewer_rm_id=viewer)
    pipeline_value_by_line = {line: 0 for line in PRODUCT_LINES}
    for o in opps:
        pipeline_value_by_line[o["product_line"]] += o["amount"] or 0

    renewals = _scoped_product_rows(repo.list_policy_renewals(days=30), scope)
    maturities = _scoped_product_rows(repo.list_fd_maturities(days=60), scope)
    open_cases = repo.list_cases(statuses=CASE_OPEN_STATUSES, viewer_rm_id=viewer)

    horizon = (datetime.now(IST) + timedelta(days=7)).isoformat()
    tasks_due = repo.list_activities(done=False, due_before=horizon, viewer_rm_id=viewer)

    return {
        "households_count": len(households),
        "active_leads_count": len(leads),
        "pipeline_value_by_line": pipeline_value_by_line,
        "renewals_due_30d": len(renewals),
        "fd_maturities_60d": len(maturities),
        "open_cases_count": len(open_cases),
        "tasks_due_count": len(tasks_due),
    }


def _scoped_product_rows(rows: list[dict], scope: _Scope) -> list[dict]:
    if scope.admin:
        return rows
    return [r for r in rows if (r.get("household_id") in scope.household_ids) or (r.get("customer_id") in scope.customer_ids)]


# ---------------------------------------------------------------------------
# Renewals / maturities (W2 product tables; defensive when absent)
# ---------------------------------------------------------------------------
def _enrich_product_rows(rows: list[dict]) -> list[dict]:
    repo = get_crm_repository()
    hh = repo.household_names([r["household_id"] for r in rows if r.get("household_id")])
    cust = repo.customer_names([r["customer_id"] for r in rows if r.get("customer_id")])
    return [{**r, "household_name": hh.get(r.get("household_id")), "customer_name": cust.get(r.get("customer_id"))} for r in rows]


@router.get("/renewals")
def list_renewals(me: Me, response: Response, page: PageParams, days: int = Query(45, ge=1, le=365)):
    repo = get_crm_repository()
    rows = _scoped_product_rows(repo.list_policy_renewals(days=days), _scope(me))
    rows = paginate_rows(rows, page)
    send_total(response, page)
    return _enrich_product_rows(rows)


@router.get("/maturities")
def list_maturities(me: Me, response: Response, page: PageParams, days: int = Query(60, ge=1, le=365)):
    repo = get_crm_repository()
    rows = _scoped_product_rows(repo.list_fd_maturities(days=days), _scope(me))
    rows = paginate_rows(rows, page)
    send_total(response, page)
    return _enrich_product_rows(rows)


def _resolve_task_rm(item: dict, me: dict, repo) -> str | None:
    """RM for a renewal/maturity follow-up: household RM, else customer's RM, else me."""
    if item.get("household_id"):
        h = repo.get_household(item["household_id"])
        if h and h.get("rm_id"):
            return h["rm_id"]
    if item.get("customer_id"):
        customer = sqlite.get_customer_by_id(item["customer_id"])
        if customer and customer.get("assigned_rm_id"):
            return customer["assigned_rm_id"]
    return me["id"] if me["role"] == "rm" else None


@router.post("/renewals/generate-tasks")
def generate_renewal_tasks(body: GenerateTasksRequest, me: Me):
    _check_enum(body.type, GENERATE_TASK_TYPES, "type")
    repo = get_crm_repository()
    scope = _scope(me)

    created = 0
    if body.type == "policy":
        items = _scoped_product_rows(repo.list_policy_renewals(days=45), scope)
        for item in items:
            if repo.open_followup_exists(policy_id=item["id"]):
                continue  # idempotent: an open follow-up already covers this policy
            label = " ".join(p for p in (item.get("insurer"), item.get("policy_no")) if p) or item.get(
                "policy_type", ""
            )
            repo.create_activity(
                kind="followup",
                subject=f"Policy renewal due: {label}".strip(),
                body=f"Renewal date {item.get('renewal_date')}. Premium {(item.get('premium_amount') or 0) / 100:.2f}.",
                household_id=item.get("household_id"),
                customer_id=item.get("customer_id"),
                policy_id=item["id"],
                due_at=item.get("renewal_date"),
                assigned_rm_id=_resolve_task_rm(item, me, repo),
                actor_id=me["id"],
            )
            created += 1
    else:
        items = _scoped_product_rows(repo.list_fd_maturities(days=60), scope)
        for item in items:
            if repo.open_followup_exists(fd_id=item["id"]):
                continue  # idempotent
            label = item.get("company") or "FD"
            repo.create_activity(
                kind="followup",
                subject=f"FD maturity due: {label}".strip(),
                body=f"Maturity date {item.get('maturity_date')}. Amount {(item.get('amount') or 0) / 100:.2f}.",
                household_id=item.get("household_id"),
                customer_id=item.get("customer_id"),
                fd_id=item["id"],
                due_at=item.get("maturity_date"),
                assigned_rm_id=_resolve_task_rm(item, me, repo),
                actor_id=me["id"],
            )
            created += 1
    return {"created": created}
