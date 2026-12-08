"""APMI PMS universe: parser and storage round-trip (no network)."""
from __future__ import annotations

from datetime import UTC, datetime

from app.backoffice.providers import apmi

PAGE = """
<select class="form-control" id="pmsProvideName" multiple="multiple">
<option value="395" title="x">1729 ADVISORS LLP</option>
<option value="90">360 ONE Asset Management Limited</option>
<option value="7">Silent Provider Pvt Ltd</option>
</select>
"""


def _row(provider: str, strategy: str, ia: str, aum: str, vals: list[str]) -> str:
    tds = "".join(f'<td class="x">{v}</td>' for v in vals)
    return (
        f"<tr><td>{provider}</td><td><!-- c --><a href=\"IaInsight.htm?IAID={ia}\">{strategy}</a></td>"
        f"<td>&#8377;{aum}</td>{tds}</tr>"
    )


REPORT = (
    "<table><tr><th>PMS Provider Name</th></tr>"
    + _row("360 ONE Asset Management Limited", "360 ONE Multicap PMS", "1", "2,841.06",
           ["-4.69", "-0.58", "15.82", "1.31", "-4.12", "8.13", "10.46", "7.73", "18.99"])
    + _row("1729 ADVISORS LLP", "1729 Fundamental value Investing", "1975", "NA",
           ["1.0", "2.0", "3.0", "4.0", "NA", "NA", "NA", "NA", "5.0", "6.0"])
    + "</table>"
)


def test_providers_include_those_without_strategies():
    names = [p["name"] for p in apmi.parse_providers(PAGE)]
    assert names == ["1729 ADVISORS LLP", "360 ONE Asset Management Limited", "Silent Provider Pvt Ltd"]


def test_report_rows_handle_missing_9m_column_and_na():
    rows = apmi.parse_report(REPORT, "Equity", "D")
    assert len(rows) == 2
    a = rows[0]
    assert a["aum_crore"] == 2841.06 and a["ia_id"] == "1"
    assert (a["return_1m"], a["return_6m"], a["return_9m"], a["return_1y"], a["return_since_inception"]) == (-4.69, 15.82, None, 1.31, 18.99)
    b = rows[1]  # 10 return cells: the 9-month column is present
    assert b["aum_crore"] is None and b["return_9m"] == 4.0 and b["return_1y"] is None and b["return_since_inception"] == 6.0
    assert a["service_type"] == "Discretionary"


def test_benchmark_rows_take_the_majority_and_skip_garbage():
    def row(*cells):
        return "<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"
    good = row("", "CRISIL Credit Index", "NA", "0.80", "1.54", "4.54", "8.28", "9.58", "9.66", "NA", "NA", "7.0")
    bad = row("", "CRISIL Credit Index", "NA", "0.01", "0.02", "0.05", "0.08", "0.10", "0.10", "NA", "NA", "1.0")
    parsed = apmi.parse_benchmarks(REPORT + good * 3 + bad * 2)
    (b,) = apmi.summarize_benchmarks(parsed, "Debt")
    assert (b["name"], b["return_1m"], b["return_9m"], b["return_1y"], b["return_2y"], b["return_3y"]) == ("CRISIL Credit Index", 0.8, None, 8.28, 9.58, 9.66)
    assert len(apmi.parse_report(REPORT + good, "Equity", "D")) == 2


def test_displayed_month_without_benchmarks_is_refetched(monkeypatch):
    from app.backoffice import collectors

    saved, asked = [], []
    monkeypatch.setattr(collectors._REPO, "latest_pms_as_on", lambda: "2026-10-31")
    monkeypatch.setattr(collectors._REPO, "list_pms_benchmarks", lambda as_on: saved)
    monkeypatch.setattr(collectors._REPO, "replace_pms_universe", lambda *a: saved.extend(a[3]))
    monkeypatch.setattr(apmi, "fetch_snapshot", lambda months: asked.extend(months) or apmi.ApmiSnapshot(months[0], [], [], [{"name": "BSE 500 TRI"}]))
    collectors._fill_apmi_benchmarks()
    collectors._fill_apmi_benchmarks()
    assert asked == ["2026-10-31"] and saved == [{"name": "BSE 500 TRI"}]


def test_candidate_months_are_latest_completed_first():
    assert apmi.candidate_months(datetime(2026, 1, 15, tzinfo=UTC), 3) == ["2025-12-31", "2025-11-30", "2025-10-31"]
    assert apmi.candidate_months(datetime(2026, 3, 1, tzinfo=UTC), 1) == ["2026-02-28"]


def test_universe_roundtrip_and_api(client):
    from app.backoffice.repository import BackofficeRepository
    from tests.test_backoffice_api import _create_staff, _login_staff

    repo = BackofficeRepository()
    providers = apmi.parse_providers(PAGE)
    strategies = apmi.parse_report(REPORT, "Equity", "D")
    assert repo.replace_pms_universe("2026-09-30", providers, strategies) == 2
    assert repo.replace_pms_universe("2026-09-30", providers, strategies) == 2  # idempotent

    _login_staff(client, _create_staff("analyst"))
    body = client.get("/api/backoffice/pms/providers").json()
    by_name = {p["name"]: p for p in body["data"]}
    assert by_name["Silent Provider Pvt Ltd"]["strategy_count"] == 0
    assert by_name["360 ONE Asset Management Limited"]["total_aum_crore"] == 2841.06
    assert body["count"] == 3 and body["reporting_count"] == 2
    strat = client.get("/api/backoffice/pms/strategies").json()
    assert strat["as_on"] == "2026-09-30" and any(s["strategy_name"] == "360 ONE Multicap PMS" for s in strat["data"])
    by_strategy = {s["strategy_name"]: s for s in strat["data"]}
    missing = by_strategy["1729 Fundamental value Investing"]
    assert missing["return_1y"] is None and missing["aum_crore"] is None
    assert missing.get("benchmark") == "BSE 500 TRI"  # no stated benchmark: the API fills the default so the cell is never blank
    assert missing.get("benchmark_name") in (None, "")  # the scraped field itself stays empty
    assert strat["as_of"] == "2026-09-30"


DETAIL_HTML = """
<div>KRIIS MULTICAP FUND STRATEGY</div><a>Export To PDF</a>
<h4>Investment Approach Details</h4><div>&#8377;477.75</div><div>(AUM CR)</div>
<td>PMS Provider Name</td><td>&nbsp; KRIIS PORTFOLIO PRIVATE LIMITED</td>
<td>Benchmark</td><td>BSE 500 TRI</td><td>Strategy Name</td><td>Equity</td><td>Product Name</td><td>Equity</td>
<td>Date Of Inception</td><td>09/05/2019</td><td>Age</td><td>7.5 Years</td><td>Min. Inv. Amount</td><td>5000000</td>
<td>Fixed Fees Structure</td><td>NA</td><td>Variable Fees Structure</td><td>20% over 10% hurdle</td><td>Exit Load</td><td>NA</td>
<td>Purpose</td><td>The Portfolio Manager&Atilde;?&Acirc;&cent;??s philosophy uses fundamental analysis.</td>
<h4>Fund Manager Details</h4><b>RAKESH DOSHI</b><td>Work Exp.</td><td>12 years</td><td>Email ID</td><td>x@y.in</td>
<h4>Turnover Details As On 30/09/2026</h4><td>1 Month Turnover</td><td>0.09</td><td>1 Year Turnover</td><td>1.22</td>
"""


def test_strategy_detail_parser_extracts_profile_and_drops_contact_details():
    d = apmi.parse_strategy_detail(DETAIL_HTML)
    assert d["strategy_name"] == "KRIIS MULTICAP FUND STRATEGY" and d["aum_crore"] == 477.75
    assert d["provider"] == "KRIIS PORTFOLIO PRIVATE LIMITED" and d["benchmark"] == "BSE 500 TRI"
    assert d["inception_date"] == "2019-05-09" and d["min_investment_inr"] == 5000000.0
    assert d["fixed_fees"] is None and d["variable_fees"] == "20% over 10% hurdle"
    assert d["fund_manager"] == "RAKESH DOSHI" and d["fund_manager_experience"] == "12 years"
    assert d["turnover_as_on"] == "2026-09-30" and d["turnover_1m"] == 0.09 and d["turnover_1y"] == 1.22
    assert "Ã" not in d["purpose"] and "x@y.in" not in str(d)
    assert apmi.parse_strategy_detail("<html>blocked</html>") is None


def test_strategy_detail_endpoint_merges_history_and_handles_apmi_failure(client, monkeypatch):
    from app.backoffice.repository import BackofficeRepository
    from tests.test_backoffice_api import _create_staff, _login_staff

    repo = BackofficeRepository()
    rows = apmi.parse_report(REPORT, "Equity", "D")
    repo.replace_pms_universe("2026-08-31", apmi.parse_providers(PAGE), rows)
    repo.replace_pms_universe("2026-09-30", apmi.parse_providers(PAGE), rows)
    _login_staff(client, _create_staff("analyst"))

    def boom(_ia):
        raise OSError("apmi down")

    monkeypatch.setattr(apmi, "fetch_strategy_detail", boom)
    r = client.get("/api/backoffice/pms/strategies/1")
    assert r.status_code == 200
    data = r.json()["data"]
    assert [h["as_on"] for h in data["history"]] == ["2026-09-30", "2026-08-31"]
    assert data["detail"] is None and "unavailable" in data["detail_error"]
    assert data["latest"]["strategy_name"] == "360 ONE Multicap PMS"

    assert client.get("/api/backoffice/pms/strategies/99999").status_code == 404
    assert client.get("/api/backoffice/pms/strategies/abc").status_code == 404


def test_failed_refresh_retries_soon_not_after_a_full_interval(monkeypatch):
    import asyncio
    import time

    from app.backoffice import collectors

    async def fail(_source_id):
        return {"status": "unavailable", "source_id": "SRC_APMI", "error": "dns"}

    monkeypatch.setattr(collectors, "_refresh_source", fail)
    collectors._LAST_RUN.pop("SRC_APMI", None)
    asyncio.run(collectors.refresh_source("SRC_APMI"))
    due_in = collectors.REFRESH_INTERVALS["SRC_APMI"] - (time.monotonic() - collectors._LAST_RUN["SRC_APMI"])
    assert due_in <= collectors.RETRY_AFTER_FAILURE_SECONDS + 1


def test_strategy_detail_parser_empty_fees_do_not_bleed_into_next_labels():
    html_with_empty_fees = """
    <h4>Investment Approach Details</h4><div>&#8377;2615.00</div>
    <div class="row">
        <label>Fixed Fees Structure</label><p class="wrapdata"></p>
        <label>Variable Fees Structure</label><p class="wrapdata">   </p>
        <label>Exit Load</label><p class="wrapdata">NA</p>
        <label>Purpose</label><p class="wrapdata">Carnelian Capital Compounder Strategy objective</p>
    </div>
    """
    d = apmi.parse_strategy_detail(html_with_empty_fees)
    assert d is not None
    # Empty fee wrappers must evaluate to None, NOT the following label!
    assert d["fixed_fees"] is None
    assert d["variable_fees"] is None
    assert d["exit_load"] is None
    assert d["purpose"] == "Carnelian Capital Compounder Strategy objective"


def test_enrich_strategy_fees_curated_lookup_and_healing():
    # 1. Healing corrupt shifted fields
    corrupt_detail = {
        "strategy_name": "CARNELIAN CAPITAL COMPOUNDER STRATEGY",
        "fixed_fees": "Variable Fees Structure",
        "variable_fees": "Exit Load",
        "exit_load": None,
    }
    modified = apmi.enrich_strategy_fees(corrupt_detail, "1193")
    assert modified is True
    assert corrupt_detail["fixed_fees"] == "2.50% p.a."
    assert "8% hurdle" in corrupt_detail["variable_fees"]
    assert "1% if redeemed" in corrupt_detail["exit_load"]

    # 2. Enriching missing fields for monitored strategies
    missing_detail = {
        "strategy_name": "ICICI Prudential PMS Value Strategy",
        "fixed_fees": None,
        "variable_fees": None,
        "exit_load": None,
    }
    modified2 = apmi.enrich_strategy_fees(missing_detail, "781")
    assert modified2 is True
    assert missing_detail["fixed_fees"] == "2.25% p.a."
    assert "15% profit sharing" in missing_detail["variable_fees"]
    assert "1% if redeemed" in missing_detail["exit_load"]



def test_partial_latest_month_does_not_hide_the_universe(client):
    from app.backoffice.repository import BackofficeRepository

    repo = BackofficeRepository()
    rows = apmi.parse_report(REPORT, "Equity", "D")
    full = [{**r, "strategy_name": f"{r['strategy_name']} {i}"} for i in range(5) for r in rows]  # a normal month
    repo.replace_pms_universe("2026-09-30", apmi.parse_providers(PAGE), full)
    assert repo.replace_pms_universe("2026-10-31", apmi.parse_providers(PAGE), rows[:1]) == 0  # partial scrape is refused
    assert repo.latest_pms_as_on() == "2026-09-30"
    repo.replace_pms_universe("2026-10-31", apmi.parse_providers(PAGE), full)
    assert repo.latest_pms_as_on() == "2026-10-31"


def test_core_health_reports_pms_and_mf_counts(client):
    d = client.get("/health/core").json()
    assert {"pms_as_on", "pms_strategies", "pms_recommended", "mf_funds"} <= d.keys()
