"""O5-I targeted synthetic dashboard acceptance."""

from copy import deepcopy
from hashlib import sha256

import pytest

from app.research_dashboard_integration import (
    build_research_dashboard,
    _interval_chart,
    _uncertainty_panel,
)

from app.research_economic_integration import (
    PORTFOLIOS,
    moving_block_uncertainty,
)

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)

from tests.test_research_execution_integration import (
    scenario,
)

from tests.test_research_benchmark_integration import (
    comparison,
)

from tests.test_research_economic_integration import (
    assessed,
    sample,
)


def render(report, anchor=None):

    return build_research_dashboard(
        assessment=report,
        expected_report_fingerprint=(
            report["report_fingerprint"]
            if anchor is None
            else anchor
        ),
        fixture_mode=True,
    )


def rehash(report):

    report.pop("report_fingerprint", None)

    report["report_fingerprint"] = (
        protocol_fingerprint(report)
    )

    return report


@pytest.fixture
def dashboard(assessed):

    return render(assessed)


def test_complete_dashboard(dashboard):

    assert dashboard["status"] == (
        "SYNTHETIC_RESEARCH_DASHBOARD_COMPLETE"
    )

    assert dashboard["portfolio_count"] == 6

    assert dashboard["source_fingerprint_verified"]

    html = dashboard["html"]

    assert "SYNTHETIC RESEARCH ONLY" in html

    assert "Operational Research Dashboard" in html

    assert "Economic acceptance: NOT ESTABLISHED" in html

    assert "TRADING LOCKED" in html


def test_six_portfolio_equity_curves(dashboard):

    charts = dashboard["chart_data"]

    assert set(charts["equity_usd"]) == set(PORTFOLIOS)

    assert len(charts["session_labels"]) == (
        dashboard["execution_session_count"] + 1
    )

    assert charts["session_labels"][0] == "Initial capital"

    for name in PORTFOLIOS:

        equity = charts["equity_usd"][name]

        assert all(value > 0 for value in equity)

        assert len(equity) == len(charts["session_labels"])

        assert (
            f'data-portfolio="{name}"'
            in dashboard["html"]
        )


def test_initial_capital_baseline(assessed):

    result = render(assessed)

    charts = result["chart_data"]

    for name in PORTFOLIOS:

        assert charts["equity_usd"][name][0] == (
            assessed["starting_capital_usd"]
        )

    assert charts["equity_usd"]["SPY"][1] < (
        assessed["starting_capital_usd"]
    )


def test_drawdown_reconciliation(assessed):

    result = render(assessed)

    curves = result["chart_data"]["drawdown_pct"]

    for name in PORTFOLIOS:

        assert curves[name][0] == 0

        assert all(value <= 0 for value in curves[name])

        assert abs(min(curves[name])) == pytest.approx(
            assessed["portfolios"][name][
                "maximum_drawdown_pct"
            ]
        )

    assert "Comparative drawdowns" in result["html"]


def test_benchmark_and_trade_sections(dashboard):

    html = dashboard["html"]

    for text in (
        "Portfolio performance",
        "Benchmark comparisons",
        "Transaction costs",
        "Completed trades",
        "Profit factor",
        "Momentum excess return",
        "Liquidity Ranking",
        "Random Selection",
    ):

        assert text in html


def test_coverage_and_policy_sections(dashboard):

    html = dashboard["html"]

    for text in (
        "Observation coverage",
        "Planned Coverage",
        "Missing Session Count",
        "Snapshot economic thresholds",
        "Research policy economic thresholds",
        "Strict positivity requirements",
        "Structural blockers",
    ):

        assert text in html


def test_available_confidence_interval_chart():

    uncertainty = moving_block_uncertainty(
        sample(40),
        fixture_mode=True,
    )

    primary = uncertainty["results"]["10"]

    html = _interval_chart(primary)

    assert "<svg " in html

    assert 'data-confidence-series="MOMENTUM"' in html

    assert (
        'data-confidence-series="MOMENTUM_MINUS_SPY"'
        in html
    )

    assert (
        'data-confidence-series="MOMENTUM_MINUS_QQQ"'
        in html
    )


def test_unavailable_confidence_interval_chart():

    uncertainty = moving_block_uncertainty(
        sample(6),
        fixture_mode=True,
    )

    html = _interval_chart(
        uncertainty["results"]["10"]
    )

    assert "UNAVAILABLE" in html

    assert "INSUFFICIENT_SAMPLE" in html

    assert "<svg " not in html


def test_sensitivity_table():

    uncertainty = moving_block_uncertainty(
        sample(20),
        fixture_mode=True,
    )

    html = _uncertainty_panel(uncertainty)

    assert "Block availability" in html

    assert "Confidence intervals and sensitivity analysis" in html

    assert "INSUFFICIENT_SAMPLE" in html

    assert "Unavailable" in html

    assert "10000" in html


def test_wrong_source_anchor_rejected(assessed):

    with pytest.raises(ValueError, match="anchor mismatch"):

        render(assessed, anchor="0" * 64)


def test_missing_source_anchor_rejected(assessed):

    with pytest.raises(ValueError, match="anchor required"):

        build_research_dashboard(
            assessment=assessed,
            expected_report_fingerprint=None,
            fixture_mode=True,
        )


def test_source_mutation_rejected(assessed):

    report = deepcopy(assessed)

    report["portfolios"]["MOMENTUM"][
        "net_return_pct"
    ] += 1.0

    with pytest.raises(ValueError, match="fingerprint mismatch"):

        render(report)


def test_rehashed_authorization_rejected(assessed):

    report = deepcopy(assessed)

    report["live_trading_authorized"] = True

    rehash(report)

    with pytest.raises(ValueError, match="boundary violation"):

        render(report)


def test_rehashed_open_gate_rejected(assessed):

    report = deepcopy(assessed)

    report["authorization_gates"]["A"] = True

    rehash(report)

    with pytest.raises(ValueError, match="gates"):

        render(report)


def test_rehashed_return_mismatch_rejected(assessed):

    report = deepcopy(assessed)

    report["portfolios"]["MOMENTUM"][
        "net_return_pct"
    ] += 0.5

    rehash(report)

    with pytest.raises(ValueError, match="Portfolio return mismatch"):

        render(report)


def test_rehashed_coverage_mismatch_rejected(assessed):

    report = deepcopy(assessed)

    report["observation"]["planned_coverage"] = 1.0

    rehash(report)

    with pytest.raises(ValueError, match="coverage mismatch"):

        render(report)


def test_unaligned_daily_returns_rejected(assessed):

    report = deepcopy(assessed)

    report["daily_returns"]["SPY"].pop()

    rehash(report)

    with pytest.raises(ValueError, match="alignment mismatch"):

        render(report)


def test_unavailable_bounds_not_fabricated(assessed):

    report = deepcopy(assessed)

    unavailable = [
        block
        for block, result in report[
            "uncertainty"
        ]["results"].items()
        if result["status"] == "INSUFFICIENT_SAMPLE"
    ]

    assert unavailable

    report["uncertainty"]["results"][
        unavailable[0]
    ]["intervals"]["MOMENTUM"]["lower_bound"] = 0.0

    rehash(report)

    with pytest.raises(
        ValueError,
        match="Unavailable confidence bounds fabricated",
    ):

        render(report)


def test_fixture_mode_required():

    with pytest.raises(PermissionError):

        build_research_dashboard(
            assessment={},
            expected_report_fingerprint=None,
            fixture_mode=False,
        )


def test_html_content_escaped(assessed):

    report = deepcopy(assessed)

    report["limitations"].append(
        '<script>alert("synthetic")</script>'
    )

    rehash(report)

    html = render(report)["html"]

    assert "<script>" not in html

    assert "&lt;script&gt;" in html


def test_offline_html_boundary(dashboard):

    html = dashboard["html"].lower()

    assert "content-security-policy" in html

    assert "default-src 'none'" in html

    assert "<script" not in html

    assert "<iframe" not in html

    assert "<form" not in html

    assert "https://" not in html

    assert "http://" not in html

    assert dashboard["files_written"] is False

    assert dashboard["network_requests"] is False

    assert dashboard["research_execution_performed"] is False


def test_dashboard_fingerprint(dashboard):

    assert sha256(
        dashboard["html"].encode("utf-8")
    ).hexdigest() == dashboard["html_sha256"]

    unsigned = deepcopy(dashboard)

    fingerprint = unsigned.pop(
        "dashboard_fingerprint"
    )

    assert protocol_fingerprint(unsigned) == fingerprint


def test_rendering_reproducibility(assessed):

    first = render(assessed)

    second = render(assessed)

    assert first["html"] == second["html"]

    assert first["dashboard_fingerprint"] == (
        second["dashboard_fingerprint"]
    )


def test_source_input_preserved(assessed):

    before = deepcopy(assessed)

    render(assessed)

    assert assessed == before


def test_authorization_gates_closed(dashboard):

    for field in AUTHORIZATION_FIELDS:

        assert dashboard[field] is False

    assert dashboard["authorization_gates"] == {
        gate: False for gate in "ABCDEFG"
    }

    assert dashboard["economic_acceptance"] is False

    assert dashboard["operationally_ready"] is False

    assert dashboard["economic_decision"] == "NOT_EVALUABLE"

    assert dashboard[
        "external_anchor_trust_established"
    ] is False
