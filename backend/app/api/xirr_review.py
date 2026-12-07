"""Backoffice > Operations > Client report: step 11 review screen for the Client XIRR Summary Report.

WIRING POINTS (owned by other builders, not done here):
- backend/app/main.py: `from app.api.xirr_review import router as xirr_review_router`
  then `app.include_router(xirr_review_router)` next to the client_report router.
- frontend/components/operations/ClientReport2.tsx: render
  `<XirrReview runId={audit_id} />` in the review/audit view.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException

from app.api._clip import ClipModel as BaseModel
from app.api.crm_core import Me
from app.report import audit
from app.report.xirr.comparison import build_comparison
from app.report.xirr.review import apply_override, build_review_data

router = APIRouter(prefix="/api/backoffice/client-report/xirr", tags=["xirr-review"])


class OverrideIn(BaseModel):
    field: str = ""
    old_value: Any = None
    new_value: Any = None
    reason: str = ""


@router.get("/review/{run_id}")
def get_review(run_id: str, me: Me):
    run = audit.get_run(run_id, with_result=True)
    if not run:
        raise HTTPException(404, "Run not found")
    data = run.get("result") or {}
    return build_review_data(run, data, audit.list_overrides(run_id))


@router.post("/review/{run_id}/override")
def post_override(run_id: str, body: OverrideIn, me: Me):
    if not audit.get_run(run_id):
        raise HTTPException(404, "Run not found")
    try:
        entry = apply_override(run_id, body.field, body.old_value, body.new_value, body.reason, me)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    if entry is None:
        raise HTTPException(404, "Run not found")
    return {"ok": True, "override": entry}


@router.get("/review/{run_id}/comparison")
def get_comparison(run_id: str, me: Me):
    """Step 12 platform comparison: printed XIRR per holding and the four-line reconciliation table."""
    run = audit.get_run(run_id, with_result=True)
    if not run:
        raise HTTPException(404, "Run not found")
    return build_comparison(run.get("result") or {})
