"""Client XIRR Summary Report: statement parsers and XIRR maths.

Extends the existing client-report engine (backend/app/report/); it does
not rewire the live parse path yet. See docs/xirr/XIRR_METHODOLOGY.md.
"""
from .statement_parsers import (
    PARSERS,
    classify,
    detect,
    direct_equity_guard,
    is_direct_equity,
    parse_abakkus,
    parse_fundsindia,
    parse_fundsindia_ledger,
    parse_pms_factsheet,
    parse_proaffluence_ledger,
    parse_prudent,
    prudent_printed_xirr,
    route_statement,
)
from .xirr_core import (
    absolute_return,
    modified_dietz,
    to_decimal,
    xirr,
    xirr_from_cashflows,
    xirr_from_ledger,
    xirr_from_prudent_lots,
)

__all__ = [
    "PARSERS",
    "absolute_return",
    "classify",
    "detect",
    "direct_equity_guard",
    "is_direct_equity",
    "modified_dietz",
    "parse_abakkus",
    "parse_fundsindia",
    "parse_fundsindia_ledger",
    "parse_pms_factsheet",
    "parse_proaffluence_ledger",
    "parse_prudent",
    "prudent_printed_xirr",
    "route_statement",
    "to_decimal",
    "xirr",
    "xirr_from_cashflows",
    "xirr_from_ledger",
    "xirr_from_prudent_lots",
]
