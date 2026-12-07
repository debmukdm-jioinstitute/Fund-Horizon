"""Platform comparison (methodology step 12) for the Client XIRR Summary Report.

Stores the XIRR each platform printed per holding, and builds the four-line
reconciliation table shown on the review screen. The platform figure is a
cross-check only: the report figure is standard XIRR, on all transactions
except for Prudent money (units held only), with the closing value dated at
the NAV date.
"""
from __future__ import annotations

from typing import Any

FUNDSINDIA_NOTE = ("8 of 27 FundsIndia schemes differed by more than 0.10 points and could not be "
                   "reproduced. Ask FundsIndia for its formula before explaining those gaps.")
FUNDSINDIA_THRESHOLD_POINTS = 0.10
VARIANCE_WARNING_POINTS = 0.05  # provider XIRR warning level, reused from the report engine

RECONCILIATION_LABELS = (
    "Platform printed figure",
    "Our XIRR on the same units and same date",
    "All transactions, same date",
    "Report figure at the report date",
)


def _num(value: Any) -> float | None:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def platform_gap(printed: float | None, ours: float | None) -> float | None:
    """Gap between the printed XIRR and ours, in points. None when either figure is missing."""
    if printed is None or ours is None:
        return None
    return round(printed - ours, 2)


def record_printed_xirr(data: dict[str, Any], holding: str, platform: str,
                        printed_xirr: float | None, as_on: str | None) -> dict[str, Any]:
    """Store one platform's printed XIRR for one holding, on the report data.

    The printed figure is kept as printed (never recalculated) next to the
    holding it belongs to, so the review screen can compare it with ours.
    """
    record = {"holding": holding, "platform": platform,
              "printed_xirr": printed_xirr, "as_on": as_on}
    data.setdefault("printed_xirr", []).append(record)
    return record


def printed_xirr_for(data: dict[str, Any], holding: str,
                     platform: str | None = None) -> dict[str, Any] | None:
    """The stored printed XIRR for a holding (and platform, when given)."""
    for record in data.get("printed_xirr") or []:
        if record.get("holding") == holding and (platform is None or record.get("platform") == platform):
            return record
    return None


def reconciliation_lines(printed: float | None, same_units: float | None,
                         all_transactions: float | None,
                         report_figure: float | None) -> list[dict[str, Any]]:
    """The four-line reconciliation table of step 12, in order.

    Reconcile in this order, per member: (1) platform printed figure; (2) our
    XIRR on the same units and same date, where a gap is the platform's method;
    (3) all transactions, same date, where the change from line 2 is
    redemptions, switches and dividends; (4) report figure at the report date,
    where the change from line 3 is the date (and absolute return instead of
    XIRR below one year). A missing figure stays None ("N/A" on screen).
    """
    values = [printed, same_units, all_transactions, report_figure]
    lines: list[dict[str, Any]] = []
    previous: float | None = None
    for step, (label, value) in enumerate(zip(RECONCILIATION_LABELS, values), 1):
        change = None
        if value is not None and previous is not None:
            change = round(value - previous, 2)
        lines.append({"step": step, "label": label, "xirr": value,
                      "change_from_previous": change})
        if value is not None:
            previous = value
    return lines


def fundsindia_note(differed: int, compared: int) -> str:
    """The FundsIndia follow-up note. It is a follow-up, not a blocker."""
    if compared <= 0 or differed <= 0:
        return ""
    return FUNDSINDIA_NOTE


def build_comparison(data: dict[str, Any],
                     rows: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Per-holding printed-vs-ours comparison plus the FundsIndia summary.

    Rows carry provider_xirr (the platform's printed figure, kept as printed)
    and ann_ret (our recomputed XIRR). A gap over 0.10 points is flagged, the
    same threshold the methodology found for FundsIndia.
    """
    holdings: list[dict[str, Any]] = []
    differed = 0
    for row in rows if rows is not None else (data.get("rows") or []):
        stored = printed_xirr_for(data, str(row.get("name") or ""))
        printed = _num((stored or {}).get("printed_xirr"))
        if printed is None:
            printed = _num(row.get("provider_xirr"))
        ours = _num(row.get("ann_ret"))
        gap = platform_gap(printed, ours)
        over = gap is not None and abs(gap) > FUNDSINDIA_THRESHOLD_POINTS
        if over:
            differed += 1
        holdings.append({"name": row.get("name"), "platform": (stored or {}).get("platform"),
                         "printed_xirr": printed, "our_xirr": ours, "gap": gap,
                         "over_threshold": over,
                         "variance_warning": gap is not None and abs(gap) > VARIANCE_WARNING_POINTS})
    compared = len(holdings)
    return {
        "holdings": holdings,
        "fundsindia": {"compared": compared, "differed": differed,
                       "note": fundsindia_note(differed, compared)},
        "reconciliation": reconciliation_lines(
            printed=_num((data.get("comparison") or {}).get("printed")),
            same_units=_num((data.get("comparison") or {}).get("same_units")),
            all_transactions=_num((data.get("comparison") or {}).get("all_transactions")),
            report_figure=_num((data.get("comparison") or {}).get("report_figure"))),
    }
