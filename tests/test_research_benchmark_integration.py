"""O5-G: targeted synthetic benchmark acceptance."""

from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from app.research_prospective_capture import (
    initialize_capture_store,
)

from app.research_evidence_integration import (
    capture_research_session,
    persist_research_execution,
)

from app.research_benchmark_integration import (
    run_research_benchmark_comparison,
)

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)

from app.research_trade_execution import Bar

from tests.test_research_execution_integration import (
    scenario,
)


PORTFOLIOS = {
    "MOMENTUM",
    "SPY",
    "QQQ",
    "CASH",
    "LIQUIDITY_RANKING",
    "RANDOM_SELECTION",
}


@pytest.fixture
def comparison(scenario):

    arguments, prepared = scenario

    request = deepcopy(
        next(iter(
            arguments["signal_requests"].values()
        ))
    )

    original = request["securities"][0]

    request["securities"].append(
        replace(
            original,
            security_id="SYNTHETIC-002",
            ticker="B",
            sector="Healthcare",
        )
    )

    request["observations_by_security"][
        "SYNTHETIC-002"
    ] = [
        replace(
            row,
            security_id="SYNTHETIC-002",
            raw_close=100.0,
            adjusted_close=100.0,
            volume=200_000,
        )
        for row in request[
            "observations_by_security"
        ]["SYNTHETIC-001"]
    ]

    request["securities"].append(
        replace(
            original,
            security_id="SYNTHETIC-003",
            ticker="C",
            membership_verified=False,
        )
    )

    request["observations_by_security"][
        "SYNTHETIC-003"
    ] = [
        replace(
            row,
            security_id="SYNTHETIC-003",
        )
        for row in request[
            "observations_by_security"
        ]["SYNTHETIC-001"]
    ]

    with TemporaryDirectory() as directory:

        directory = Path(directory)

        capture_path = (
            directory / "capture.synthetic.sqlite3"
        )

        report_path = (
            directory / "strategy.synthetic.json"
        )

        snapshot = arguments["snapshot"]

        anchor = arguments[
            "expected_snapshot_fingerprint"
        ]

        initialize_capture_store(
            path=capture_path,
            snapshot=snapshot,
            expected_snapshot_fingerprint=anchor,
            fixture_mode=True,
        )

        stored = capture_research_session(
            path=capture_path,
            request=request,
            corporate_action_status=
                "FIXTURE_NO_ACTIONS_DECLARED",
            expected_snapshot_fingerprint=anchor,
            expected_head_fingerprint=None,
            fixture_mode=True,
        )

        head = stored["head_fingerprint"]

        report = persist_research_execution(
            capture_path=capture_path,
            report_path=report_path,
            expected_snapshot_fingerprint=anchor,
            expected_head_fingerprint=head,
            bars=arguments["bars"],
            price_basis="AS_TRADED_UNADJUSTED",
            fixture_mode=True,
        )

        sessions = prepared["execution_sessions"]

        common_bars = deepcopy(arguments["bars"])

        common_bars.update({
            ("B", session): Bar(
                session, 100, 100, 100, 100
            )
            for session in sessions
        })

        yield {
            "capture_path": capture_path,
            "report_path": report_path,
            "expected_snapshot_fingerprint": anchor,
            "expected_head_fingerprint": head,
            "expected_report_sha256":
                report["report_sha256"],
            "bars": common_bars,
            "market_prices": {
                "SPY": {
                    session: 100.0 + index
                    for index, session
                    in enumerate(sessions)
                },
                "QQQ": {
                    session: 100.0 - index
                    for index, session
                    in enumerate(sessions)
                },
            },
            "price_basis": "AS_TRADED_UNADJUSTED",
            "market_price_basis":
                "SYNTHETIC_NO_ACTIONS_CLOSE",
            "fixture_mode": True,
        }


def run(comparison, **changes):

    arguments = deepcopy(comparison)
    arguments.update(changes)

    return run_research_benchmark_comparison(
        **arguments
    )


def test_six_portfolios(comparison):

    result = run(comparison)

    assert result["status"] == (
        "SYNTHETIC_BENCHMARK_COMPARISON_COMPLETE"
    )

    assert set(
        result["portfolio_returns_pct"]
    ) == PORTFOLIOS

    assert set(
        result["benchmark_excess_return_pp"]
    ) == PORTFOLIOS - {"MOMENTUM"}


def test_verified_common_universe(comparison):

    result = run(comparison)

    assert result["manifest"][
        "common_symbols"
    ] == ["A", "B"]

    session = result["manifest"][
        "session_manifests"
    ][0]

    assert [
        row["symbol"]
        for row in session["strategy_candidates"]
    ] == ["A"]

    assert [
        row["symbol"]
        for row in session["benchmark_candidates"][
            "LIQUIDITY_RANKING"
        ]
    ] == ["B", "A"]

    assert {
        row["symbol"]
        for row in session["benchmark_candidates"][
            "RANDOM_SELECTION"
        ]
    } == {"A", "B"}


def test_aligned_evaluation_windows(comparison):

    result = run(comparison)

    sessions = result["manifest"][
        "execution_sessions"
    ]

    for curve in result["equity_curves"].values():

        assert [
            row["Date"] for row in curve
        ] == sessions


def test_cash_reference(comparison):

    result = run(comparison)

    capital = result["manifest"][
        "execution_configuration"
    ]["starting_capital"]

    assert result["portfolio_returns_pct"][
        "CASH"
    ] == 0.0

    assert all(
        row["Equity"] == capital
        for row in result["equity_curves"]["CASH"]
    )


def test_market_reference_costs(comparison):

    result = run(comparison)

    for symbol in ("SPY", "QQQ"):

        reference = result[
            "market_references"
        ][symbol]

        assert reference["shares"] > 0
        assert reference["transaction_costs"] > 0

    spy = result["market_references"]["SPY"]

    assert spy["gross_return_pct"] > (
        spy["net_return_pct"]
    )


def test_portfolio_costs_and_capital_limits(comparison):

    result = run(comparison)

    for name in (
        "MOMENTUM",
        "LIQUIDITY_RANKING",
        "RANDOM_SELECTION",
    ):

        engine = result["executions"][name]

        assert engine["capital_protection_enabled"]
        assert engine["completed"]

        assert all(
            trade["total_cost"] > 0
            for trade in engine["completed"]
        )


def test_snapshot_random_seed(comparison):

    result = run(comparison)

    assert result["manifest"]["random_seed"] == 42


def test_reproducible_comparison(comparison):

    first = run(comparison)
    second = run(comparison)

    assert first == second

    unsigned = dict(first)

    expected = unsigned.pop(
        "comparison_fingerprint"
    )

    assert protocol_fingerprint(unsigned) == expected


def test_excess_return_calculation(comparison):

    result = run(comparison)

    values = result["portfolio_returns_pct"]

    for name, excess in result[
        "benchmark_excess_return_pp"
    ].items():

        assert excess == pytest.approx(
            values["MOMENTUM"] - values[name]
        )


def test_wrong_report_anchor_rejected(comparison):

    with pytest.raises(ValueError):

        run(
            comparison,
            expected_report_sha256="b" * 64,
        )


def test_strategy_prices_cannot_change(comparison):

    bars = deepcopy(comparison["bars"])

    key = next(iter(bars))
    symbol, session = key

    assert symbol == "A"

    bars[key] = Bar(
        session, 99, 99, 99, 99
    )

    with pytest.raises(
        ValueError,
        match="Strategy bar evidence mismatch",
    ):

        run(comparison, bars=bars)


def test_incomplete_common_panel_rejected(comparison):

    bars = deepcopy(comparison["bars"])

    key = next(
        key for key in bars if key[0] == "B"
    )

    del bars[key]

    with pytest.raises(
        ValueError,
        match="common bar panel",
    ):

        run(comparison, bars=bars)


def test_missing_market_session_rejected(comparison):

    prices = deepcopy(comparison["market_prices"])

    prices["SPY"].pop(
        next(iter(prices["SPY"]))
    )

    with pytest.raises(
        ValueError,
        match="Market benchmark calendar mismatch",
    ):

        run(comparison, market_prices=prices)


def test_corporate_action_mismatch(comparison):

    with pytest.raises(
        ValueError,
        match="Corporate-action evidence mismatch",
    ):

        run(
            comparison,
            corporate_actions=(
                {"symbol": "A"},
            ),
        )


def test_market_price_basis_required(comparison):

    with pytest.raises(ValueError):

        run(
            comparison,
            market_price_basis="UNVERIFIED",
        )


def test_fixture_mode_required(comparison):

    with pytest.raises(PermissionError):

        run(
            comparison,
            fixture_mode=False,
        )


def test_original_evidence_preserved(comparison):

    before = {
        field: comparison[field].read_bytes()
        for field in (
            "capture_path",
            "report_path",
        )
    }

    original = deepcopy(comparison)

    run(comparison)

    assert comparison == original

    for field, content in before.items():

        assert comparison[
            field
        ].read_bytes() == content


def test_authorization_gates_closed(comparison):

    result = run(comparison)

    for field in AUTHORIZATION_FIELDS:
        assert result[field] is False

    assert all(
        value is False
        for value in result["authorization_gates"].values()
    )

    assert result["execution_authorized"] is False

    assert result[
        "benchmark_policy_operationally_approved"
    ] is False

    assert result[
        "historical_backtest_executed"
    ] is False

    assert result["external_data_acquired"] is False
