"""XIRR step 7: NAV store and 31-March valuation. Tests first.

Covers the closest-earlier NAV rule (never a later NAV), the 7-day staleness
stop, and scheme-to-AMFI-code matching by transaction-NAV agreement (purchase
NAVs must agree, redemptions may differ by exit load, same growth or IDCW
option). All NAV series here are synthetic.
"""
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import pandas as pd
import pytest

# loader.py imports app.config at module level; stub it so these tests never
# touch the real app config or the network.
_config = types.ModuleType("app.config")
_config.load_assumptions = lambda: {}
sys.modules.setdefault("app.config", _config)

from app.data.loader import SchemeMatchError, match_scheme_code, option_of_scheme_name  # noqa: E402


def _stub_heavy_modules():
    """fy_matrix imports pms_math and (lazily) client_report; stub both before importing it."""
    pms = types.ModuleType("app.backoffice.analytics.pms_math")
    pms.DAY_COUNT = 365
    pms.calculate_xirr = lambda flows, terminal_value=None, terminal_date=None: {"xirr": 0.1}
    for name in ("app.backoffice", "app.backoffice.analytics"):
        sys.modules.setdefault(name, types.ModuleType(name))
    sys.modules["app.backoffice.analytics.pms_math"] = pms
    cr = types.ModuleType("app.report.client_report")
    cr._iso_date = lambda v: str(v)[:10] if v else None
    sys.modules["app.report.client_report"] = cr


_stub_heavy_modules()

from app.report.fy_matrix import MAX_NAV_STALENESS_DAYS, NAVStaleError, _nav_at_strict  # noqa: E402


def series(points):
    """Daily NAV series from (date, nav) pairs."""
    return pd.Series({pd.Timestamp(d): float(n) for d, n in points}).sort_index()


def test_closest_earlier_nav_never_a_later_one():
    nav = series([("2026-03-27", 100.0), ("2026-03-30", 101.0), ("2026-04-01", 102.0)])
    value, nav_date = _nav_at_strict(nav, "2026-03-31", scheme="Test Fund")
    assert value == 101.0
    assert nav_date == "2026-03-30"


def test_nav_dated_31_march_is_used_when_published():
    nav = series([("2026-03-30", 101.0), ("2026-03-31", 101.5)])
    value, nav_date = _nav_at_strict(nav, "2026-03-31", scheme="Test Fund")
    assert (value, nav_date) == (101.5, "2026-03-31")


def test_seven_day_gap_is_allowed():
    assert MAX_NAV_STALENESS_DAYS == 7
    nav = series([("2026-03-24", 99.0)])
    value, nav_date = _nav_at_strict(nav, "2026-03-31", scheme="Test Fund")
    assert (value, nav_date) == (99.0, "2026-03-24")


def test_eight_day_gap_stops_the_run():
    nav = series([("2026-03-23", 99.0)])
    with pytest.raises(NAVStaleError) as exc:
        _nav_at_strict(nav, "2026-03-31", scheme="Test Fund")
    assert "Test Fund" in str(exc.value)
    assert "2026-03-23" in str(exc.value)
    assert exc.value.gap_days == 8


def test_no_earlier_nav_stops_the_run():
    nav = series([("2026-04-01", 102.0)])
    with pytest.raises(NAVStaleError):
        _nav_at_strict(nav, "2026-03-31", scheme="Test Fund")


def test_option_of_scheme_name():
    assert option_of_scheme_name("HDFC Liquid Fund - Growth") == "growth"
    assert option_of_scheme_name("HDFC Liquid Fund - IDCW Payout") == "idcw"
    assert option_of_scheme_name("HDFC Liquid Fund - Dividend Payout") == "idcw"
    assert option_of_scheme_name("HDFC Liquid Fund - Reg(G)") == "growth"
    assert option_of_scheme_name("HDFC Liquid Fund") is None


def _txns():
    return [
        {"date": "2025-06-02", "nav": 100.0, "type": "purchase"},
        {"date": "2025-07-01", "nav": 102.5, "type": "purchase"},
        {"date": "2025-08-01", "nav": 100.0, "type": "redemption"},  # exit load: lower than NAV
    ]


def test_match_by_transaction_nav_agreement():
    def fetch(code, isin=None):
        s = {"120503": series([("2025-06-02", 100.0), ("2025-07-01", 102.5), ("2025-08-01", 103.0)]),
             "999999": series([("2025-06-02", 55.0), ("2025-07-01", 56.0)])}[code]
        return {"scheme_name": "HDFC Liquid Fund - Growth", "source": "test"}, s
    assert match_scheme_code("HDFC Liquid Fund - Growth", _txns(), ["999999", "120503"], fetch_daily=fetch) == "120503"


def test_redemption_nav_may_differ_by_exit_load():
    def fetch(code, isin=None):
        return {"scheme_name": "HDFC Liquid Fund - Growth", "source": "test"}, series(
            [("2025-06-02", 100.0), ("2025-07-01", 102.5), ("2025-08-01", 103.0)])
    # Redemption printed NAV 100.0 vs fund NAV 103.0: ignored, match still holds.
    assert match_scheme_code("HDFC Liquid Fund - Growth", _txns(), ["120503"], fetch_daily=fetch) == "120503"


def test_growth_idcw_option_mismatch_rejects_candidate():
    def fetch(code, isin=None):
        return {"scheme_name": "HDFC Liquid Fund - IDCW Payout", "source": "test"}, series(
            [("2025-06-02", 100.0), ("2025-07-01", 102.5)])
    with pytest.raises(SchemeMatchError):
        match_scheme_code("HDFC Liquid Fund - Growth", _txns()[:2], ["120503"], fetch_daily=fetch)


def test_no_candidate_agreeing_stops_the_run():
    def fetch(code, isin=None):
        return {"scheme_name": "HDFC Liquid Fund - Growth", "source": "test"}, series(
            [("2025-06-02", 55.0), ("2025-07-01", 56.0)])
    with pytest.raises(SchemeMatchError):
        match_scheme_code("HDFC Liquid Fund - Growth", _txns()[:2], ["120503"], fetch_daily=fetch)


# --- fy_matrix strict mode: the 7-day stop inside the real valuation path ---

def _data():
    return {
        "client": {"date": "2026-12-02"},
        "rows": [{
            "name": "HDFC Liquid Fund - Growth", "folio": "123", "code": "120503",
            "value": 115000.0, "invested": 100000.0, "units": 1000.0,
            "flows": [("2025-06-02", 100000.0)],
            "lots": [("2025-06-02", 1000.0)],
            "from_date": "2025-06-02",
        }],
    }


def _daily(points):
    return lambda code: series(points)


def test_fy_matrix_strict_values_31_march_from_daily_nav():
    _stub_heavy_modules()
    from app.report.fy_matrix import fy_matrix
    daily = _daily([("2025-06-02", 100.0), ("2026-03-30", 110.0), ("2026-12-01", 115.0)])
    out = fy_matrix(_data(), nav_loader=lambda code: None, strict_nav=True, daily_nav_loader=daily)
    fy26 = next(y for y in out["years"] if y["fy"] == "FY 2025-26")
    assert fy26["value"] == 110000  # 1000 units x 110.0, the closest earlier NAV to 31 Mar 2026


def test_fy_matrix_strict_stale_nav_stops_the_run():
    _stub_heavy_modules()
    from app.report.fy_matrix import fy_matrix
    daily = _daily([("2025-06-02", 100.0), ("2026-03-20", 109.0), ("2026-12-01", 115.0)])
    with pytest.raises(NAVStaleError):
        fy_matrix(_data(), nav_loader=lambda code: None, strict_nav=True, daily_nav_loader=daily)


def test_fy_matrix_strict_needs_a_daily_loader():
    _stub_heavy_modules()
    from app.report.fy_matrix import fy_matrix
    with pytest.raises(ValueError, match="daily NAV loader"):
        fy_matrix(_data(), nav_loader=lambda code: None, strict_nav=True)
