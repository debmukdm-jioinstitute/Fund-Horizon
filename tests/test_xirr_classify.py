"""XIRR step 5: scheme classification. Tests first.

Covers the ordered SUBCATEGORY table ported from the boss's statement_parsers.py
(first match wins, order matters), PMS as its own class (never equity), and the
rule that an unmatched scheme stops the run instead of getting a silent
inferred category. Synthetic scheme names only.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import pytest

from app.report.classify import (
    UnmatchedSchemeError,
    classify_scheme_name,
    classify_xirr,
    classify_xirr_rows,
)
from app.report.xirr.rules import (
    ClassificationRule,
    add_rule,
    load_rules,
    match_rule,
    save_rules,
)


def test_banking_psu_tested_before_sector_words():
    # "Banking and PSU Debt" contains "bank", which alone would be Sectoral / Thematic (Equity).
    sub, asset = classify_scheme_name("HDFC Banking and PSU Debt Fund - Growth")
    assert (sub, asset) == ("Banking and PSU", "Debt")


def test_sector_bank_name_is_equity():
    sub, asset = classify_scheme_name("ICICI Prudential Banking and Financial Services Fund - Growth")
    assert (sub, asset) == ("Sectoral / Thematic", "Equity")


def test_gold_and_silver_go_to_commodity():
    assert classify_scheme_name("SBI Gold Fund - Growth") == ("Gold / Silver FoF", "Commodity")
    assert classify_scheme_name("Nippon India Silver ETF FoF - Growth") == ("Gold / Silver FoF", "Commodity")


def test_multi_asset_goes_to_hybrid():
    assert classify_scheme_name("Quant Multi Asset Fund - Growth") == ("Multi Asset Allocation", "Hybrid")


def test_aggressive_hybrid_before_sector_words():
    sub, asset = classify_scheme_name("Mirae Asset Aggressive Hybrid Fund - Growth")
    assert (sub, asset) == ("Aggressive Hybrid", "Hybrid")


def test_ordering_across_classes():
    assert classify_scheme_name("Axis Liquid Fund - Growth") == ("Liquid", "Debt")
    assert classify_scheme_name("SBI Magnum Gilt Fund - Growth") == ("Gilt", "Debt")
    assert classify_scheme_name("Parag Parikh ELSS Tax Saver Fund - Growth") == ("ELSS (Tax Saver)", "Equity")
    assert classify_scheme_name("HDFC Small Cap Fund - Growth") == ("Small Cap", "Equity")
    assert classify_scheme_name("Kotak Flexicap Fund - Growth") == ("Flexi Cap", "Equity")


def test_unmatched_name_raises_instead_of_inferring():
    with pytest.raises(UnmatchedSchemeError) as exc:
        classify_scheme_name("Acme Brand New Theme Fund - Growth")
    assert "Acme Brand New Theme Fund" in str(exc.value)


def test_pms_row_is_never_equity():
    row = {"name": "Motilal Oswal Value Strategy PMS", "asset_class": "PMS", "provider": "Motilal Oswal"}
    assert classify_xirr("Motilal Oswal Value Strategy PMS", row=row) == ("PMS", "PMS")


def test_pms_wording_without_asset_class_is_pms():
    row = {"name": "Abakkus Emerging Opportunities PMS Strategy"}
    assert classify_xirr("Abakkus Emerging Opportunities PMS Strategy", row=row) == ("PMS", "PMS")


def test_mutual_fund_wording_beats_pms_provider_name():
    # Motilal Oswal also runs a PMS; the ELSS fund wording still makes it a mutual fund.
    row = {"name": "Motilal Oswal ELSS Tax Saver Fund-Reg(G)", "provider": "Motilal Oswal"}
    assert classify_xirr("Motilal Oswal ELSS Tax Saver Fund-Reg(G)", row=row) == ("ELSS (Tax Saver)", "Equity")


def test_direct_equity_row_is_never_equity_class():
    row = {"name": "INFY", "isin": "INE009A01021", "asset_class": "Direct Equity"}
    assert classify_xirr("INFY", row=row) == ("Direct Equity", "Direct Equity")


def test_classify_rows_reports_every_unmatched_name():
    rows = [
        {"name": "HDFC Liquid Fund - Growth"},
        {"name": "Mystery Theme Fund - Growth"},
        {"name": "Another Unknown Fund - Growth"},
    ]
    with pytest.raises(UnmatchedSchemeError) as exc:
        classify_xirr_rows(rows)
    assert "Mystery Theme Fund" in str(exc.value)
    assert "Another Unknown Fund" in str(exc.value)


def test_classify_rows_returns_subcategory_per_row():
    rows = [{"name": "HDFC Liquid Fund - Growth"}, {"name": "SBI Gold Fund - Growth"}]
    got = classify_xirr_rows(rows)
    assert got == [
        {"name": "HDFC Liquid Fund - Growth", "subcategory": "Liquid", "asset_class": "Debt"},
        {"name": "SBI Gold Fund - Growth", "subcategory": "Gold / Silver FoF", "asset_class": "Commodity"},
    ]


def test_confirmed_rule_wins_over_the_table():
    rules = [ClassificationRule(pattern="acme.*theme", subcategory="Thematic Special", asset_class="Equity")]
    assert classify_scheme_name("Acme Theme Fund - Growth", rules=rules) == ("Thematic Special", "Equity")


def test_first_matching_rule_wins():
    rules = [
        ClassificationRule(pattern="acme", subcategory="First Rule", asset_class="Debt"),
        ClassificationRule(pattern="acme.*theme", subcategory="Second Rule", asset_class="Equity"),
    ]
    assert match_rule("Acme Theme Fund", rules) == rules[0]


def test_add_rule_rejects_unknown_asset_class():
    with pytest.raises(ValueError):
        add_rule([], pattern="acme", subcategory="Something", asset_class="Crypto")


def test_rules_round_trip_through_json(tmp_path):
    path = tmp_path / "rules.json"
    rules = add_rule([], pattern="acme.*theme", subcategory="Thematic Special",
                     asset_class="Equity", confirmed_by="staff")
    save_rules(path, rules)
    loaded = load_rules(path)
    assert loaded == rules
    assert match_rule("Acme Theme Fund", loaded) == rules[0]


def test_load_rules_missing_file_is_empty():
    assert load_rules(Path("/nonexistent-dir/rules.json")) == []
