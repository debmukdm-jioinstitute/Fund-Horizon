"""One place that decides whether a parsed row is a Mutual Fund, a PMS strategy or Direct Equity.

Order of evidence: (1) what the parser already knew (PMS / Direct Equity), (2) the instrument identifiers (an INF ISIN or an AMFI
code is a mutual fund, an INE ISIN is a listed share), (3) PMS wording, (4) the APMI registry of SEBI-registered portfolio
managers and their strategies (the same data as the PMS pages), (5) otherwise Mutual Fund. A mutual-fund wording ("Fund",
"Growth", "Reg", "IDCW", "ELSS"...) or an AMFI scheme match always beats a provider-name match, so "Motilal Oswal ELSS Tax
Saver Fund-Reg(G)" stays a mutual fund although Motilal Oswal also runs a PMS."""
from __future__ import annotations

import re
import time
from typing import Any, Callable

_GENERIC = {"asset", "assets", "management", "managers", "manager", "pms", "portfolio", "portfolios", "services", "pvt", "private", "ltd", "limited",
            "investment", "investments", "advisors", "advisers", "advisory", "wealth", "capital", "securities", "financial", "and", "the", "co", "india", "amc",
            "fund", "funds", "strategy", "service", "of", "llp", "company", "partners", "global"}
_PMS_WORDS = re.compile(r"\bpms\b|portfolio\s+management|\bpms\s+strategy\b", re.I)
_MF_WORDS = re.compile(r"\b(fund|scheme|growth|idcw|dividend|elss|reg|regular|direct|etf|fof|plan|nfo)\b|\((g|idcw|d)\)", re.I)
_ttl: list[Any] = [0.0, ()]


def _words(s: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", s.lower())


def _registry() -> tuple[tuple[str, tuple[str, ...]], ...]:
    """(provider display name, distinctive tokens) for every APMI portfolio manager, plus ("", strategy words) for strategies. Cached 6 h."""
    if time.time() - _ttl[0] < 21600 and _ttl[1]:
        return _ttl[1]
    out: list[tuple[str, tuple[str, ...]]] = []
    try:
        from app.db import get_repository

        repo = get_repository()
        for p in repo.list_pms_providers():
            w = tuple(x for x in _words(p["name"]) if x not in _GENERIC and len(x) > 2)
            if w:
                out.append((p["name"], w))
        for s in repo.list_pms_universe_strategies():
            w = tuple(x for x in _words(s.get("strategy_name") or "") if x not in _GENERIC and len(x) > 2)
            if len(w) >= 2:  # a one-word strategy name is too generic to trust on its own
                out.append((str(s.get("provider") or ""), w))
    except Exception:
        pass
    _ttl[:] = [time.time(), tuple(out)]
    return _ttl[1]


def pms_provider(text: str) -> str | None:
    """Provider name when every distinctive token of a registered provider / strategy appears in the text, else None."""
    have = set(_words(text))
    best: tuple[int, str] | None = None
    for prov, w in _registry():
        if w and all(x in have for x in w) and (best is None or len(w) > best[0]):
            best = (len(w), prov)
    return best[1] if best else None


def classify_row(r: dict[str, Any], scheme_match: Callable[[dict[str, Any]], bool] | None = None) -> tuple[str, str | None]:
    """(asset_class, pms_provider). scheme_match(row) -> True when the row matches an AMFI scheme."""
    ac = str(r.get("asset_class") or "")
    if ac in ("PMS", "Direct Equity"):
        return ac, r.get("provider")
    isin = str(r.get("isin") or "").upper()
    if isin.startswith("INF") or r.get("code"):
        return "Mutual Fund", None
    if isin.startswith("INE"):
        return "Direct Equity", None
    text = " ".join(str(r.get(k) or "") for k in ("name", "category", "provider", "folio"))
    if _PMS_WORDS.search(text):
        return "PMS", pms_provider(text) or r.get("provider")
    if _MF_WORDS.search(str(r.get("name") or "")):
        return "Mutual Fund", None
    prov = pms_provider(text)
    return ("PMS", prov) if prov and not (scheme_match and scheme_match(r)) else ("Mutual Fund", None)


# ---------------------------------------------------------------------------
# XIRR report, methodology step 5: scheme classification.
#
# Ported from the boss's statement_parsers.py SUBCATEGORY table: (pattern on
# the scheme name, sub-category, asset class). First match wins and the order
# matters, e.g. "Banking and PSU Debt" is tested before the sector words, so a
# banking-and-PSU debt fund is Debt, not Sectoral / Thematic (Equity).
# PMS is its own class and is never counted as equity. An unmatched scheme
# stops the run (UnmatchedSchemeError) instead of getting a silent inferred
# category; staff confirm it against AMFI and add a rule (app.report.xirr.rules).
# ---------------------------------------------------------------------------

try:  # the rule store ships with this module; tolerate its absence on old trees
    from app.report.xirr.rules import match_rule as _match_rule
except ImportError:  # pragma: no cover - rules.py is part of the same commit
    _match_rule = None  # type: ignore[assignment]

SUBCATEGORY_RULES: tuple[tuple[str, str, str], ...] = (
    (r"gold|silver", "Gold / Silver FoF", "Commodity"),
    (r"banking (and|&) psu", "Banking and PSU", "Debt"),
    (r"liquid", "Liquid", "Debt"),
    (r"money market", "Money Market", "Debt"),
    (r"gilt", "Gilt", "Debt"),
    (r"multi asset", "Multi Asset Allocation", "Hybrid"),
    (r"aggressive hybrid|equity ?& ?debt", "Aggressive Hybrid", "Hybrid"),
    (r"natural res|comma|commodit|pharma|health|technology|infra|bank|consum", "Sectoral / Thematic", "Equity"),
    (r"elss|tax saver", "ELSS (Tax Saver)", "Equity"),
    (r"large ?(&|and) ?mid", "Large & Mid Cap", "Equity"),
    (r"small ?cap", "Small Cap", "Equity"),
    (r"mid ?cap", "Mid Cap", "Equity"),
    (r"multi ?cap", "Multi Cap", "Equity"),
    (r"flexi ?cap", "Flexi Cap", "Equity"),
    (r"large ?cap", "Large Cap", "Equity"),
    (r"focused", "Focused", "Equity"),
    (r"value", "Value", "Equity"),
    (r"contra", "Contra", "Equity"),
)
_SUBCATEGORY_RX = tuple((re.compile(p, re.I), sub, asset) for p, sub, asset in SUBCATEGORY_RULES)


class UnmatchedSchemeError(ValueError):
    """A scheme name no rule and no table entry covers. Confirm against AMFI and add a rule.

    Carries the unmatched names so the API can return them for the confirm screen
    instead of parsing them back out of the message."""

    def __init__(self, message: str, unmatched: list[str] | None = None):
        super().__init__(message)
        self.unmatched = list(unmatched or [])


def classify_scheme_name(name: str, rules: Any = None) -> tuple[str, str]:
    """(sub-category, asset class) for a scheme name. Raises UnmatchedSchemeError when nothing matches.

    Confirmed rules (staff-checked against AMFI) are tried first, in order, then the ordered table."""
    if rules and _match_rule is not None:
        hit = _match_rule(name, rules)
        if hit is not None:
            return hit.subcategory, hit.asset_class
    for rx, sub, asset in _SUBCATEGORY_RX:
        if rx.search(name or ""):
            return sub, asset
    raise UnmatchedSchemeError(f"No category for scheme: {name}. Confirm against AMFI before reporting.")


def classify_xirr(name: str, row: dict[str, Any] | None = None, rules: Any = None,
                  scheme_match: Callable[[dict[str, Any]], bool] | None = None) -> tuple[str, str]:
    """(sub-category, asset class) for one XIRR-report scheme.

    PMS and Direct Equity are decided first, from the row (parser knowledge, ISIN, PMS wording,
    APMI registry) via classify_row, so a PMS strategy is never counted as equity and a listed
    share is never an equity fund. Anything else is a mutual fund and goes through the
    ordered name table, which raises instead of inferring when it has no match."""
    if row is not None:
        ac, _prov = classify_row(row, scheme_match=scheme_match)
        if ac == "PMS":
            return "PMS", "PMS"
        if ac == "Direct Equity":
            return "Direct Equity", "Direct Equity"
    return classify_scheme_name(name, rules=rules)


def classify_xirr_rows(rows: list[dict[str, Any]], rules: Any = None,
                       scheme_match: Callable[[dict[str, Any]], bool] | None = None) -> list[dict[str, str]]:
    """Classify every row for the XIRR report. One unmatched name stops the whole run,
    and the error lists every unmatched name so staff can confirm them in one pass."""
    out: list[dict[str, str]] = []
    unmatched: list[str] = []
    for r in rows:
        name = str(r.get("name") or "")
        try:
            sub, asset = classify_xirr(name, row=r, rules=rules, scheme_match=scheme_match)
        except UnmatchedSchemeError:
            unmatched.append(name)
            continue
        out.append({"name": name, "subcategory": sub, "asset_class": asset})
    if unmatched:
        raise UnmatchedSchemeError(
            "No category for scheme(s): " + "; ".join(unmatched) + ". Confirm against AMFI before reporting.",
            unmatched=unmatched)
    return out

