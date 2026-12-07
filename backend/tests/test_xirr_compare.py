"""Client XIRR Summary Report, commit 8: platform comparison (methodology step 12).

Synthetic data only. No client files, names, PAN or account numbers.
"""
from app.report.xirr.comparison import (
    FUNDSINDIA_NOTE,
    build_comparison,
    fundsindia_note,
    platform_gap,
    reconciliation_lines,
    record_printed_xirr,
)


def test_reconciliation_table_has_four_lines_in_step_12_order():
    lines = reconciliation_lines(printed=13.22, same_units=13.22,
                                 all_transactions=12.90, report_figure=12.85)
    assert [line["step"] for line in lines] == [1, 2, 3, 4]
    assert [line["label"] for line in lines] == [
        "Platform printed figure",
        "Our XIRR on the same units and same date",
        "All transactions, same date",
        "Report figure at the report date",
    ]
    assert [line["xirr"] for line in lines] == [13.22, 13.22, 12.90, 12.85]
    assert lines[0]["change_from_previous"] is None
    assert lines[1]["change_from_previous"] == 0.0
    assert lines[2]["change_from_previous"] == -0.32
    assert lines[3]["change_from_previous"] == -0.05


def test_reconciliation_lines_keep_missing_figures_as_not_available():
    lines = reconciliation_lines(printed=10.09, same_units=None,
                                 all_transactions=None, report_figure=10.09)
    assert lines[0]["xirr"] == 10.09
    assert lines[1]["xirr"] is None
    assert lines[1]["change_from_previous"] is None
    assert lines[3]["xirr"] == 10.09


def test_printed_xirr_is_stored_per_holding_and_platform():
    data = {}
    rec = record_printed_xirr(data, "Synthetic Flexi Cap Fund", "FundsIndia",
                              9.60, "2026-12-01")
    assert rec["holding"] == "Synthetic Flexi Cap Fund"
    assert rec["platform"] == "FundsIndia"
    assert rec["printed_xirr"] == 9.60
    record_printed_xirr(data, "Synthetic Flexi Cap Fund", "ProAffluence",
                        9.55, "2026-12-01")
    assert len(data["printed_xirr"]) == 2
    ours = build_comparison(data, rows=[
        {"name": "Synthetic Flexi Cap Fund", "provider_xirr": 9.60, "ann_ret": 9.50}])
    holding = ours["holdings"][0]
    assert holding["printed_xirr"] == 9.60
    assert holding["our_xirr"] == 9.50
    assert holding["gap"] == 0.10


def test_platform_gap_uses_the_variance_warning_threshold():
    assert platform_gap(10.09, 10.09) == 0.0
    assert platform_gap(10.20, 10.09) == 0.11
    assert platform_gap(10.20, 10.09) > 0.05, "above the 0.05 point warning level"


def test_fundsindia_note_names_the_gap_as_a_follow_up_not_a_blocker():
    note = fundsindia_note(differed=8, compared=27)
    assert "8 of 27" in note
    assert "Ask FundsIndia for its formula" in note
    assert note == FUNDSINDIA_NOTE
    assert fundsindia_note(differed=0, compared=27) == ""
    assert fundsindia_note(differed=0, compared=0) == ""


def test_build_comparison_flags_schemes_over_the_variance_threshold():
    data = {}
    record_printed_xirr(data, "Synthetic Flexi Cap Fund", "FundsIndia",
                        9.61, "2026-12-01")
    record_printed_xirr(data, "Synthetic Large Cap Fund", "FundsIndia",
                        6.02, "2026-12-01")
    out = build_comparison(data, rows=[
        {"name": "Synthetic Flexi Cap Fund", "provider_xirr": 9.61, "ann_ret": 9.50},
        {"name": "Synthetic Large Cap Fund", "provider_xirr": 6.02, "ann_ret": 6.00},
    ])
    assert out["fundsindia"]["compared"] == 2
    assert out["fundsindia"]["differed"] == 1, "only the 0.11 point gap is over 0.10"
    assert out["holdings"][0]["over_threshold"] is True
    assert out["holdings"][1]["over_threshold"] is False
    assert out["reconciliation"][0]["xirr"] is None or isinstance(
        out["reconciliation"][0]["xirr"], (int, float, type(None)))
