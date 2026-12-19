"""Synthetic fixed-calendar and final-boundary acceptance."""

from copy import deepcopy

import pytest

from app.research_benchmark_sensitivity import (
    market_reference,
    scenario_costs,
)

from app.research_fixed_evaluation import (
    ACTION_STATUS,
    PRICE_BASIS,
    approved_fixture_portfolio_configuration,
    build_fixed_evaluation_calendar,
    capture_coverage,
    run_fixed_evaluation_portfolio,
    verify_fixed_evaluation_calendar,
)

from app.research_portfolio_scheduler import (
    Candidate,
    PortfolioConfig,
    run_portfolio,
)

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)

from app.research_trade_execution import Bar


@pytest.fixture
def plan():

    return build_fixed_evaluation_calendar(
        "2027-01-04",
        fixture_mode=True,
    )


def arguments(plan, candidates=()):

    sessions = plan["sessions"]

    return {
        "plan": deepcopy(plan),
        "expected_calendar_fingerprint": (
            plan["calendar_fingerprint"]
        ),
        "candidates": tuple(candidates),
        "bars": {
            (symbol, session): Bar(
                session, 100, 100, 100, 100
            )
            for symbol in ("A", "B")
            for session in sessions
        },
        "captured_sessions": list(sessions),
        "missing_reasons": {},
        "candidate_sectors": {
            "A": "Technology",
            "B": "Healthcare",
        },
        "approved_candidates": {
            (item.symbol, item.signal_date): True
            for item in candidates
        },
        "price_basis": PRICE_BASIS,
        "corporate_action_status": ACTION_STATUS,
        "fixture_mode": True,
    }


def test_exact_calendar_length(plan):

    assert len(plan["sessions"]) == 120
    assert len(plan["warmup_sessions"]) == 50

    assert plan["interim_session"] == (
        plan["sessions"][59]
    )

    assert plan["final_session"] == (
        plan["sessions"][119]
    )

    assert (
        plan["warmup_sessions"][-1]
        < plan["start_session"]
    )

    assert plan["post_evaluation_tail_allowed"] is False


def test_calendar_schedule_inventory(plan):

    assert [
        row["ordinal"]
        for row in plan["schedule"]
    ] == list(range(1, 121))

    assert [
        row["session"]
        for row in plan["schedule"]
    ] == plan["sessions"]


def test_calendar_reproducibility(plan):

    assert plan == build_fixed_evaluation_calendar(
        "2027-01-04",
        fixture_mode=True,
    )


def test_calendar_fingerprint(plan):

    assert verify_fixed_evaluation_calendar(
        plan,
        plan["calendar_fingerprint"],
        fixture_mode=True,
    ) == tuple(plan["sessions"])


def test_wrong_calendar_fingerprint_rejected(plan):

    with pytest.raises(ValueError):

        verify_fixed_evaluation_calendar(
            plan,
            "0" * 64,
            fixture_mode=True,
        )


def test_rehashed_calendar_forgery_rejected(plan):

    altered = deepcopy(plan)

    altered["sessions"].pop()

    altered.pop("calendar_fingerprint")

    altered["calendar_fingerprint"] = (
        protocol_fingerprint(altered)
    )

    with pytest.raises(
        ValueError,
        match="reconstruction mismatch",
    ):

        verify_fixed_evaluation_calendar(
            altered,
            altered["calendar_fingerprint"],
            fixture_mode=True,
        )


def test_calendar_fixture_mode_required():

    with pytest.raises(PermissionError):

        build_fixed_evaluation_calendar(
            "2027-01-04",
        )


def test_weekend_start_rejected():

    with pytest.raises(ValueError):

        build_fixed_evaluation_calendar(
            "2027-01-02",
            fixture_mode=True,
        )


@pytest.mark.parametrize(
    "missing_first,missing_second,interim_ok,final_ok",
    [
        (0, 0, True, True),
        (3, 3, True, True),
        (4, 2, False, True),
        (3, 4, True, False),
    ],
)
def test_coverage_boundaries(
    plan,
    missing_first,
    missing_second,
    interim_ok,
    final_ok,
):

    sessions = plan["sessions"]

    missing = (
        sessions[:missing_first]
        + sessions[60:60 + missing_second]
    )

    coverage = capture_coverage(
        plan,
        plan["calendar_fingerprint"],
        [
            item
            for item in sessions
            if item not in missing
        ],
        {
            item: "SYNTHETIC_MISSING"
            for item in missing
        },
        fixture_mode=True,
    )

    assert coverage["interim_coverage_met"] is interim_ok
    assert coverage["final_coverage_met"] is final_ok
    assert coverage["economic_acceptance"] is False


def test_unreported_missing_session_rejected(plan):

    with pytest.raises(ValueError):

        capture_coverage(
            plan,
            plan["calendar_fingerprint"],
            plan["sessions"][1:],
            {},
            fixture_mode=True,
        )


def test_duplicate_capture_rejected(plan):

    with pytest.raises(ValueError):

        capture_coverage(
            plan,
            plan["calendar_fingerprint"],
            plan["sessions"] + plan["sessions"][:1],
            {},
            fixture_mode=True,
        )


def test_approved_portfolio_parameters():

    config, limits = (
        approved_fixture_portfolio_configuration()
    )

    assert config.starting_capital == 7000
    assert config.max_positions == 5
    assert config.allocation_pct == 20
    assert config.hold_sessions == 10
    assert config.stop_pct == 5
    assert config.target_pct == 10

    assert float(limits.max_trade_risk_pct) == 1
    assert float(limits.max_portfolio_risk_pct) == 5
    assert float(limits.max_exposure_pct) == 90
    assert float(limits.max_sector_pct) == 40

    assert config.execution_costs.buy_slippage_bps == 10


def test_forced_final_close_liquidation(plan):

    sessions = plan["sessions"]

    params = arguments(
        plan,
        [Candidate("A", sessions[-3], 1)],
    )

    params["bars"][("A", sessions[-1])] = Bar(
        sessions[-1],
        100,
        102,
        99,
        101,
    )

    result = run_fixed_evaluation_portfolio(
        **params
    )

    engine = result["engine_result"]

    assert result["execution_complete"] is True
    assert engine["forced_exit_count"] == 1

    trade = engine["completed"][0]

    assert trade["outcome"] == "FORCED_FINAL_EXIT"
    assert trade["exit_date"] == sessions[-1]

    assert trade["exit_reference_price"] == 101

    assert trade["exit_price"] == pytest.approx(
        101 * 0.999
    )

    assert trade["holding_session"] == 2
    assert engine["open_positions"] == {}

    assert len(engine["equity_curve"]) == 120

    assert engine["final_equity"] == pytest.approx(
        engine["ending_cash"]
    )


def test_final_session_new_entry_rejected(plan):

    sessions = plan["sessions"]

    result = run_fixed_evaluation_portfolio(
        **arguments(
            plan,
            [Candidate("A", sessions[-2], 1)],
        )
    )

    engine = result["engine_result"]

    assert engine["completed"] == []

    assert engine["rejected"][0]["reason"] == (
        "FINAL_SESSION_ENTRY_PROHIBITED"
    )

    assert engine["processed_candidates"] == 1


def test_final_signal_retained_as_rejected(plan):

    sessions = plan["sessions"]

    result = run_fixed_evaluation_portfolio(
        **arguments(
            plan,
            [Candidate("A", sessions[-1], 1)],
        )
    )

    engine = result["engine_result"]

    assert engine["completed"] == []

    assert engine["rejected"][0]["reason"] == (
        "SIGNAL_NO_ENTRY_WITHIN_EVALUATION_WINDOW"
    )

    assert engine["rejected"][0]["entry_date"] is None


@pytest.mark.parametrize(
    "high,low,expected",
    [
        (101, 94, "STOP"),
        (111, 99, "TARGET"),
        (111, 94, "AMBIGUOUS_STOP_FIRST"),
    ],
)
def test_normal_exit_precedes_forced_exit(
    plan,
    high,
    low,
    expected,
):

    sessions = plan["sessions"]

    params = arguments(
        plan,
        [Candidate("A", sessions[-3], 1)],
    )

    params["bars"][("A", sessions[-1])] = Bar(
        sessions[-1],
        100,
        high,
        low,
        100,
    )

    result = run_fixed_evaluation_portfolio(
        **params
    )

    engine = result["engine_result"]

    assert engine["completed"][0]["outcome"] == expected

    assert engine["forced_exit_count"] == 0


def test_natural_time_exit_not_forced(plan):

    sessions = plan["sessions"]

    result = run_fixed_evaluation_portfolio(
        **arguments(
            plan,
            [Candidate("A", sessions[-11], 1)],
        )
    )

    engine = result["engine_result"]

    assert engine["completed"][0][
        "holding_session"
    ] == 10

    assert engine["completed"][0]["outcome"] == (
        "TIME_EXIT"
    )

    assert engine["forced_exit_count"] == 0


def test_missing_final_position_bar_blocks(plan):

    sessions = plan["sessions"]

    params = arguments(
        plan,
        [Candidate("A", sessions[-3], 1)],
    )

    del params["bars"][("A", sessions[-1])]

    result = run_fixed_evaluation_portfolio(
        **params
    )

    assert result["execution_complete"] is False

    assert result["engine_result"]["status"] == (
        "BLOCKED_DATA_GAP"
    )


def test_post_window_bar_rejected(plan):

    params = arguments(plan)

    params["bars"][("A", "2028-01-03")] = Bar(
        "2028-01-03",
        100, 100, 100, 100,
    )

    with pytest.raises(
        ValueError,
        match="outside fixed calendar",
    ):

        run_fixed_evaluation_portfolio(
            **params
        )


def test_signal_on_missing_session_rejected(plan):

    session = plan["sessions"][0]

    params = arguments(
        plan,
        [Candidate("A", session, 1)],
    )

    params["captured_sessions"].remove(session)

    params["missing_reasons"][session] = (
        "SYNTHETIC_MISSING"
    )

    with pytest.raises(
        ValueError,
        match="lacks contemporaneous",
    ):

        run_fixed_evaluation_portfolio(
            **params
        )


def test_market_reference_calendar_alignment(plan):

    sessions = plan["sessions"]

    result = run_fixed_evaluation_portfolio(
        **arguments(plan)
    )

    reference = market_reference(
        symbol="SPY",
        sessions=sessions,
        prices={
            session: 100.0
            for session in sessions
        },
        starting_capital=7000,
        costs=scenario_costs(10),
        price_basis=PRICE_BASIS,
        action_status=ACTION_STATUS,
        fixture_mode=True,
    )

    assert [
        row["Date"]
        for row in reference["equity_curve"]
    ] == result["execution_sessions"]

    assert result["execution_sessions"] == sessions


def test_adjusted_prices_rejected(plan):

    params = arguments(plan)

    params["price_basis"] = "ADJUSTED_CLOSE"

    with pytest.raises(ValueError):

        run_fixed_evaluation_portfolio(
            **params
        )


def test_unknown_actions_rejected(plan):

    params = arguments(plan)

    params["corporate_action_status"] = "UNKNOWN"

    with pytest.raises(ValueError):

        run_fixed_evaluation_portfolio(
            **params
        )


def test_integrated_fixture_mode_required(plan):

    params = arguments(plan)

    params["fixture_mode"] = False

    with pytest.raises(PermissionError):

        run_fixed_evaluation_portfolio(
            **params
        )


def test_scheduler_boundary_fixture_gate():

    with pytest.raises(PermissionError):

        run_portfolio(
            [],
            [],
            {},
            fixed_evaluation_boundary=True,
        )


def test_legacy_incomplete_horizon_preserved():

    sessions = [
        "2027-01-04",
        "2027-01-05",
    ]

    result = run_portfolio(
        sessions,
        [Candidate("A", sessions[0], 1)],
        {
            ("A", session): Bar(
                session, 100, 100, 100, 100
            )
            for session in sessions
        },
        PortfolioConfig(
            hold_sessions=10,
        ),
    )

    assert result["status"] == (
        "BLOCKED_INCOMPLETE_HORIZON"
    )

    assert "forced_exit_count" not in result


def test_closed_authorization_gates(plan):

    result = run_fixed_evaluation_portfolio(
        **arguments(plan)
    )

    for field in AUTHORIZATION_FIELDS:
        assert result[field] is False

    assert all(
        value is False
        for value in result[
            "authorization_gates"
        ].values()
    )

    assert result["observation_clock_started"] is False

    assert result[
        "regulatory_fee_schedule_resolved"
    ] is False
