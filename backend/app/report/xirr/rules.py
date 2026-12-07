"""XIRR report, methodology step 5: confirmed scheme-classification rules.

A scheme name the ordered table cannot classify stops the run. Staff confirm it
against AMFI on the ClassificationConfirm screen and the confirmed classification
is stored here as a rule, not a one-off: rules are an ordered list, first match
wins, and they are tried before the table in ``classify.classify_scheme_name``.

Storage is one JSON file, ``{"rules": [...]}``. The default path is
``backend/app/report/xirr/rules.json`` (next to this module); the parse/confirm
API passes its own path. No client data lives here, only scheme names and
categories.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

ASSET_CLASSES = ("Debt", "Equity", "Hybrid", "Commodity", "PMS")


@dataclass(frozen=True)
class ClassificationRule:
    """One staff-confirmed classification. ``pattern`` is a case-insensitive regex on the scheme name."""
    pattern: str
    subcategory: str
    asset_class: str
    source: str = "staff"
    confirmed_by: str = ""
    confirmed_at: str = ""

    def __post_init__(self) -> None:
        if not self.pattern or not self.subcategory:
            raise ValueError("a classification rule needs a pattern and a sub-category")
        if self.asset_class not in ASSET_CLASSES:
            raise ValueError(f"unknown asset class: {self.asset_class!r} (expected one of {', '.join(ASSET_CLASSES)})")
        re.compile(self.pattern, re.I)  # fail fast on a bad pattern, not at report time


def default_rules_path() -> Path:
    return Path(__file__).resolve().parent / "rules.json"


def load_rules(path: str | Path | None = None) -> list[ClassificationRule]:
    """Rules in file order. A missing file means no confirmed rules yet, not an error."""
    p = Path(path) if path is not None else default_rules_path()
    if not p.exists():
        return []
    raw = json.loads(p.read_text())
    rules = raw.get("rules", []) if isinstance(raw, dict) else raw
    return [ClassificationRule(**r) if isinstance(r, dict) else r for r in rules]


def save_rules(path: str | Path, rules: list[ClassificationRule]) -> Path:
    """Write the rules back in order. Creates the parent directory when needed."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"rules": [asdict(r) for r in rules]}, indent=2) + "\n")
    return p


def add_rule(rules: list[ClassificationRule], pattern: str, subcategory: str, asset_class: str,
             source: str = "staff", confirmed_by: str = "", confirmed_at: str = "") -> list[ClassificationRule]:
    """Append one confirmed rule and return the new ordered list (the input list is not changed)."""
    return [*rules, ClassificationRule(pattern=pattern, subcategory=subcategory, asset_class=asset_class,
                                       source=source, confirmed_by=confirmed_by, confirmed_at=confirmed_at)]


def match_rule(name: str, rules: list[ClassificationRule]) -> ClassificationRule | None:
    """First rule whose pattern matches the scheme name, else None. Order matters."""
    for rule in rules:
        if re.search(rule.pattern, name or "", re.I):
            return rule
    return None


def rule_for_scheme(name: str, subcategory: str, asset_class: str, confirmed_by: str = "") -> ClassificationRule:
    """Build the rule a confirm screen saves for one scheme name: an exact-name pattern."""
    return ClassificationRule(pattern="^" + re.escape(name) + "$", subcategory=subcategory,
                              asset_class=asset_class, confirmed_by=confirmed_by)


def as_dicts(rules: list[ClassificationRule]) -> list[dict[str, Any]]:
    return [asdict(r) for r in rules]
