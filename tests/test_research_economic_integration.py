"""O5-H targeted synthetic statistical acceptance."""

from copy import deepcopy

import numpy as np
import pytest

from app.research_economic_integration import (
    PORTFOLIOS,
    REPLICATIONS,
    RANDOM_SEED,
    _daily_returns,
    _numerical_policy_assessment,
    moving_block_uncertainty,
    run_research_economic_assessment,
    RESEARCH_POLICY_THRESHOLDS,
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


def sample(n=40):

    return {
        "MOMENTUM": [0.010] * n,
        "SPY": [0.005] * n,
        "QQQ": [0.020] * n,
        "CASH": [0.0] * n,
        "LIQUIDITY_RANKING": [0.004] * n,
        "RANDOM_SELECTION": [0.002] * n,
    }


def bootstrap(values):

    return moving_block_uncertainty(
        values,
        fixture_mode=True,
    )


def test_bootstrap_configuration():

    result = bootstrap(sample())

    assert result["confidence_level"] == 0.95
    assert result["primary_block_length"] == 10
    assert result["sensitivity_block_lengths"] == [5, 20]
    assert result["replications_requested"] == 10_000
    assert result["random_seed"] == 42
    assert result["paired_benchmark_resampling"] is True

    for block in ("5", "10", "20"):

        item = result["results"][block]

        assert item["status"] == "COMPLETE"
        assert item["replications_completed"] == REPLICATIONS
        assert len(item["intervals"]) == 11


def test_constant_return_confidence_interval():

    result = bootstrap(sample())

    interval = result["results"]["10"]["intervals"][
        "MOMENTUM"
    ]

    assert interval["mean_daily_return"] == pytest.approx(
        0.010
    )
    assert interval["lower_bound"] == pytest.approx(
        0.010
    )
    assert interval["upper_bound"] == pytest.approx(
        0.010
    )


def test_paired_excess_confidence_intervals():

    result = bootstrap(sample())

    intervals = result["results"]["10"]["intervals"]

    assert intervals["MOMENTUM_MINUS_SPY"][
        "lower_bound"
    ] == pytest.approx(0.005)

    assert intervals["MOMENTUM_MINUS_QQQ"][
        "upper_bound"
    ] == pytest.approx(-0.010)

    checks = result["primary_positive_lower_bound_checks"]

    assert checks["MOMENTUM"]["status"] == "PASS"

    assert checks["MOMENTUM_MINUS_SPY"][
        "status"
    ] == "PASS"

    assert checks["MOMENTUM_MINUS_QQQ"][
        "status"
    ] == "FAIL"

    assert not result["primary_positive_lower_bounds_met"]


def test_identical_paired_returns():

    values = sample()

    values["MOMENTUM"] = [
        (index - 20) / 1000
        for index in range(40)
    ]

    values["SPY"] = list(values["MOMENTUM"])

    result = bootstrap(values)

    interval = result["results"]["10"]["intervals"][
        "MOMENTUM_MINUS_SPY"
    ]

    assert interval["lower_bound"] == 0.0
    assert interval["upper_bound"] == 0.0

    assert result["primary_positive_lower_bound_checks"][
        "MOMENTUM_MINUS_SPY"
    ]["status"] == "FAIL"


def test_deterministic_bootstrap():

    values = sample()

    values["MOMENTUM"] = [
        index / 1000 - 0.01
        for index in range(40)
    ]

    assert bootstrap(values) == bootstrap(values)


def test_moving_block_reference_calculation():

    values = sample()

    values["MOMENTUM"] = [
        index / 1000 - 0.01
        for index in range(40)
    ]

    rng = np.random.default_rng(RANDOM_SEED)

    starts = rng.integers(
        0,
        31,
        size=(REPLICATIONS, 4),
    )

    indices = (
        starts[:, :, None]
        + np.arange(10)
    ).reshape(REPLICATIONS, 40)

    expected = np.quantile(
        np.asarray(values["MOMENTUM"])[indices].mean(axis=1),
        [0.025, 0.975],
    )

    actual = bootstrap(values)["results"]["10"][
        "intervals"
    ]["MOMENTUM"]

    assert actual["lower_bound"] == pytest.approx(
        expected[0]
    )

    assert actual["upper_bound"] == pytest.approx(
        expected[1]
    )


@pytest.mark.parametrize(
    "n, available",
    [
        (6, set()),
        (10, {"5"}),
        (20, {"5", "10"}),
        (40, {"5", "10", "20"}),
    ],
)
def test_insufficient_sample_handling(n, available):

    result = bootstrap(sample(n))

    completed = {
        block
        for block, item in result["results"].items()
        if item["status"] == "COMPLETE"
    }

    assert completed == available

    for block, item in result["results"].items():

        if block not in available:

            assert item["replications_completed"] == 0

            assert all(
                interval["lower_bound"] is None
                and interval["upper_bound"] is None
                for interval in item["intervals"].values()
            )


@pytest.mark.parametrize(
    "invalid",
    [
        float("nan"),
        float("inf"),
        True,
        -1.0,
    ],
)
def test_invalid_returns_rejected(invalid):

    values = sample()

    values["MOMENTUM"][0] = invalid

    with pytest.raises(ValueError):
        bootstrap(values)


def test_unaligned_returns_rejected():

    values = sample()

    values["SPY"].pop()

    with pytest.raises(ValueError, match="Unaligned"):
        bootstrap(values)


def test_missing_portfolio_rejected():

    values = sample()

    del values["CASH"]

    with pytest.raises(ValueError, match="inventory"):
        bootstrap(values)


def test_fixture_mode_required():

    with pytest.raises(PermissionError):

        moving_block_uncertainty(
            sample(),
            fixture_mode=False,
        )


def test_initial_capital_daily_return_baseline():

    curve = [
        {"Date": "2027-01-04", "Equity": 990.0},
        {"Date": "2027-01-05", "Equity": 999.9},
    ]

    returns = _daily_returns(
        curve,
        ["2027-01-04", "2027-01-05"],
        1000.0,
    )

    assert returns[0] == pytest.approx(-0.01)
    assert returns[1] == pytest.approx(0.01)


def test_strict_positive_economic_thresholds():

    metrics = {
        "net_return": 0.0,
        "drawdown": 0.10,
        "profit_factor": 2.0,
        "trade_count": 30,
        "spy_excess_return": 0.0,
        "qqq_excess_return": 0.0,
        "profit_concentration": 0.25,
        "data_coverage": 1.0,
    }

    assessment = _numerical_policy_assessment(
        metrics,
        RESEARCH_POLICY_THRESHOLDS,
    )

    assert assessment["status"] == "FAIL"

    assert all(
        row["status"] == "FAIL"
        for row in assessment[
            "strict_positive_checks"
        ].values()
    )

    assert assessment["economic_acceptance"] is False


@pytest.fixture
def assessed(comparison):

    return run_research_economic_assessment(
        **comparison
    )


def test_complete_integrated_assessment(assessed):

    assert assessed["status"] == (
        "SYNTHETIC_ECONOMIC_ASSESSMENT_COMPLETE"
    )

    assert set(assessed["portfolios"]) == set(PORTFOLIOS)

    assert set(assessed["benchmarks"]) == (
        set(PORTFOLIOS) - {"MOMENTUM"}
    )

    momentum = assessed["portfolios"]["MOMENTUM"]

    assert momentum["completed_trade_count"] == 1

    assert momentum["completed_trade_costs_usd"] > 0

    assert (
        assessed["research_policy_numerical_assessment"][
            "status"
        ] == "FAIL"
    )

    assert assessed["economic_decision"] == "NOT_EVALUABLE"


def test_planned_observation_coverage(assessed):

    observation = assessed["observation"]

    expected = (
        observation["captured_session_count"]
        / observation["planned_session_count"]
    )

    assert observation["planned_coverage"] == expected

    assert assessed["normalized_metrics"][
        "data_coverage"
    ] == expected

    assert not observation["all_sessions_recorded"]


def test_aligned_net_return_series(assessed):

    n = len(assessed["execution_sessions"])

    for name in PORTFOLIOS:

        daily = assessed["daily_returns"][name]

        assert len(daily) == n

        compounded = (
            np.prod(1 + np.asarray(daily)) - 1
        ) * 100

        assert compounded == pytest.approx(
            assessed["portfolios"][name]["net_return_pct"],
            abs=1e-8,
        )

    assert assessed["daily_returns"]["CASH"] == [0.0] * n

    assert assessed["daily_returns"]["SPY"][0] < 0

    assert assessed["uncertainty"]["session_count"] == n


def test_integrated_fingerprint(assessed):

    unsigned = deepcopy(assessed)

    fingerprint = unsigned.pop("report_fingerprint")

    assert protocol_fingerprint(unsigned) == fingerprint

    assert len(assessed["comparison_fingerprint"]) == 64

    assert len(
        assessed["observation_manifest_fingerprint"]
    ) == 64


def test_wrong_report_anchor_rejected(comparison):

    arguments = deepcopy(comparison)

    arguments["expected_report_sha256"] = "0" * 64

    with pytest.raises(ValueError):

        run_research_economic_assessment(
            **arguments
        )


def test_integrated_fixture_mode_required(comparison):

    arguments = deepcopy(comparison)

    arguments["fixture_mode"] = False

    with pytest.raises(PermissionError):

        run_research_economic_assessment(
            **arguments
        )


def test_integrated_authorization_gates_closed(assessed):

    for field in AUTHORIZATION_FIELDS:

        assert assessed[field] is False

    assert assessed["authorization_gates"] == {
        gate: False for gate in "ABCDEFG"
    }

    assert assessed["economic_acceptance"] is False
    assert assessed["economic_decision"] == "NOT_EVALUABLE"
    assert assessed["operationally_ready"] is False
    assert assessed["statistical_policy_frozen"] is False
    assert assessed["external_anchor_trust_established"] is False


def test_integrated_reproducibility(comparison):

    first = run_research_economic_assessment(
        **comparison
    )

    second = run_research_economic_assessment(
        **comparison
    )

    assert first["report_fingerprint"] == (
        second["report_fingerprint"]
    )
