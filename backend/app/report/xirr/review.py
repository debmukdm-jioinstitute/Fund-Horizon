"""Step 11 review screen data (methodology step 11) for the Client XIRR Summary Report.

Pure functions over a stored audit run and its report data: no I/O here, so the
review data can be recomputed and tested without a database. The API layer
(backend/app/api/xirr_review.py) loads the run from app.report.audit and calls
build_review_data; the audited manual override is recorded by app.report.audit.
"""
from __future__ import annotations

from typing import Any

from app.report import audit
from app.report.design_pdf import GROUPS, XIRR_SECTION_ORDER

MONEY_TOLERANCE_RS = 1.0  # methodology test values reproduce within Rs 1
XIRR_TOLERANCE_POINTS = 0.02  # methodology test values reproduce within 0.02 points
VARIANCE_WARNING_POINTS = 0.05  # provider XIRR warning level (0.02 for units-held rows)


def _num(value: Any) -> float | None:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def checks_summary(data: dict[str, Any]) -> dict[str, Any]:
    """Reconciliation checks (methodology step 4). All zero means the run may issue."""
    raw = data.get("checks") or []
    checks = [{"name": str(c.get("name") or "check"),
               "failures": int(c.get("failures") or 0)} for c in raw if isinstance(c, dict)]
    return {"checks": checks, "recorded": bool(checks),
            "all_zero": bool(checks) and all(c["failures"] == 0 for c in checks)}


def _totals(rows: list[dict[str, Any]]) -> dict[str, float]:
    invested = sum(_num(r.get("invested")) or 0.0 for r in rows)
    value = sum(_num(r.get("value")) or 0.0 for r in rows)
    paid_out = sum(_num(r.get("div_payout")) or 0.0 for r in rows)
    return {"invested": round(invested, 2), "value": round(value, 2),
            "gain": round(value + paid_out - invested, 2)}


def independent_recomputation(data: dict[str, Any]) -> dict[str, Any]:
    """Recompute the totals from the rows and compare with the stored summary.

    This is the independent recomputation of step 11: it adds the rows again
    instead of trusting the stored figures.
    """
    recomputed = _totals(data.get("rows") or [])
    stored = data.get("summary") or {}
    differences: dict[str, dict[str, float | None]] = {}
    for key in ("invested", "value", "gain"):
        want = _num(stored.get(key))
        if want is None:
            differences[key] = {"stored": None, "recomputed": recomputed[key]}
        elif abs(want - recomputed[key]) > MONEY_TOLERANCE_RS:
            differences[key] = {"stored": want, "recomputed": recomputed[key]}
    xirr_stored = _num(stored.get("xirr"))
    xirr_now = _num(data.get("xirr"))
    if xirr_stored is not None and xirr_now is not None and abs(xirr_stored - xirr_now) > XIRR_TOLERANCE_POINTS:
        differences["xirr"] = {"stored": xirr_stored, "recomputed": xirr_now}
    return {"recomputed": recomputed, "stored": stored or None,
            "differences": differences, "matches": not differences}


def as_on_dates(data: dict[str, Any]) -> dict[str, Any]:
    """Every as-on date the review screen must state (step 11)."""
    client = data.get("client") or {}
    rows = data.get("rows") or []
    return {
        "report_date": client.get("date"),
        "nav_dates": sorted({r["nav_date"] for r in rows if r.get("nav_date")}),
        "pms_value_dates": sorted({r["to_date"] for r in rows
                                   if r.get("asset_class") == "PMS" and r.get("to_date")}),
        "inception": client.get("inception"),
    }


def xirr_pages(data: dict[str, Any]) -> list[dict[str, Any]]:
    """The step 10 pages of this report, one entry per printed section, in print order."""
    titles = {gk: title for gk, title, _ks in GROUPS}
    seen: list[str] = []
    for key in XIRR_SECTION_ORDER:
        group = next(gk for gk, _t, ks in GROUPS if key in ks)
        if group not in seen:
            seen.append(group)
    spans = (data.get("_spans") or {})
    return [{"key": group, "title": titles[group], "pages": spans.get(group)}
            for group in seen]


def open_items(data: dict[str, Any], checks: dict[str, Any], recomputation: dict[str, Any]) -> list[str]:
    """What is still open (step 11): anything the reviewer must clear before issue."""
    items: list[str] = []
    if not checks["recorded"]:
        items.append("No reconciliation checks were recorded for this run.")
    for check in checks["checks"]:
        if check["failures"]:
            items.append(f"Check {check['name']}: {check['failures']} failure(s).")
    if not recomputation["matches"]:
        items.append("Independent recomputation does not match the stored figures: "
                     + ", ".join(sorted(recomputation["differences"])) + ".")
    dates = as_on_dates(data)
    if not dates["report_date"]:
        items.append("Report date is not stated.")
    for row in data.get("rows") or []:
        if row.get("asset_class") == "PMS" and not row.get("to_date"):
            items.append(f"PMS account {row.get('name')}: value date is not stated.")
        provider = _num(row.get("provider_xirr"))
        ours = _num(row.get("ann_ret"))
        if provider is not None and ours is not None:
            limit = 0.02 if row.get("basis") == "units_held" else VARIANCE_WARNING_POINTS
            if abs(provider - ours) > limit:
                items.append(f"{row.get('name')}: provider XIRR {provider:.2f} differs from "
                             f"recomputed {ours:.2f} by more than {limit:.2f} points.")
    return items


def build_review_data(run: dict[str, Any], data: dict[str, Any],
                      overrides: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """The full review screen payload for one audit run."""
    checks = checks_summary(data)
    if not data.get("summary") and run.get("summary"):
        # The stored audit blob never carries a summary: parse_files() discards
        # summarize() and only the audit table's summary column holds the totals.
        # Without this fallback the recomputation compares against nothing and
        # every stored run flags a false mismatch.
        data = {**data, "summary": run.get("summary")}
    recomputation = independent_recomputation(data)
    return {
        "run_id": run.get("id"),
        "client_name": run.get("client_name") or (data.get("client") or {}).get("name"),
        "report_date": run.get("report_date") or (data.get("client") or {}).get("date"),
        "verdict": run.get("verdict"),
        "checks": checks["checks"],
        "checks_all_zero": checks["all_zero"],
        "recomputation": recomputation,
        "pages": xirr_pages(data),
        "as_on_dates": as_on_dates(data),
        "open_items": open_items(data, checks, recomputation),
        "overrides": list(overrides or []),
    }


def apply_override(run_id: str, field: str, old_value: Any, new_value: Any,
                   reason: str, me: dict[str, Any]) -> dict[str, Any] | None:
    """Record an audited manual override. Returns the entry, or None when the run is unknown.

    Raises ValueError for a missing field, a missing reason, or an override that
    changes nothing.
    """
    if not (field or "").strip():
        raise ValueError("Field is required.")
    if not (reason or "").strip():
        raise ValueError("Reason is required.")
    if old_value == new_value:
        raise ValueError("Old and new values are the same; nothing to override.")
    return audit.record_override(run_id, field.strip(), old_value, new_value, reason.strip(), me)
