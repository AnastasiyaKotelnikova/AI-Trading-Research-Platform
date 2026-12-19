"""O5-H: synthetic statistical and economic research integration.

No empirical profitability evaluation or operational authorization.
"""

from copy import deepcopy
from math import ceil, isclose, isfinite

import numpy as np
import pandas as pd

from app.backtest_performance_report import (
    calculate_performance,
)

from app.research_benchmark_integration import (
    run_research_benchmark_comparison,
)

from app.research_evidence_integration import (
    replay_research_evidence,
)

from app.research_prospective_workflow import (
    prepare_prospective_evaluation,
)

from app.research_prospective_evaluation_report import (
    _portfolio_metrics,
    _normalized_metrics,
)

from app.research_prospective_economic_assessment import (
    assess_economic_thresholds,
)

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)


SCOPE = "SYNTHETIC_FIXTURE_ONLY"

PORTFOLIOS = (
    "MOMENTUM",
    "SPY",
    "QQQ",
    "CASH",
    "LIQUIDITY_RANKING",
    "RANDOM_SELECTION",
)

EXECUTED_PORTFOLIOS = (
    "MOMENTUM",
    "LIQUIDITY_RANKING",
    "RANDOM_SELECTION",
)

PRIMARY_BLOCK_LENGTH = 10
BLOCK_LENGTHS = (5, 10, 20)
REPLICATIONS = 10_000
CONFIDENCE_LEVEL = 0.95
RANDOM_SEED = 42

RESEARCH_POLICY_THRESHOLDS = {
    "minimum_net_return": 0.0,
    "maximum_drawdown": 0.15,
    "minimum_profit_factor": 1.20,
    "minimum_trade_count": 30,
    "minimum_spy_excess_return": 0.0,
    "minimum_qqq_excess_return": 0.0,
    "maximum_profit_concentration": 0.30,
    "minimum_data_coverage": 0.95,
}


def _require_fixture(fixture_mode):

    if fixture_mode is not True:
        raise PermissionError(
            "Synthetic economic assessment only"
        )


def _number(value):

    if type(value) not in (int, float):
        raise ValueError("Numeric value required")

    if not isfinite(value):
        raise ValueError("Nonfinite numeric value")

    return float(value)


def _flags():

    return {
        **{
            name: False
            for name in AUTHORIZATION_FIELDS
        },
        "authorization_gates": {
            gate: False for gate in "ABCDEFG"
        },
        "fixture_mode": True,
        "research_only": True,
        "evaluation_complete": False,
        "operationally_ready": False,
        "execution_authorized": False,
        "operational_execution_authorized": False,
        "external_anchor_trust_established": False,
        "trusted_timestamp_established": False,
        "statistical_policy_frozen": False,
        "economic_acceptance": False,
    }


def _daily_returns(curve, sessions, capital):

    capital = _number(capital)

    if capital <= 0:
        raise ValueError("Invalid starting capital")

    if not sessions:
        raise ValueError("Empty evaluation calendar")

    if len(set(sessions)) != len(sessions):
        raise ValueError("Duplicate evaluation sessions")

    if list(sessions) != sorted(sessions):
        raise ValueError("Nonchronological sessions")

    if [row["Date"] for row in curve] != list(sessions):
        raise ValueError("Equity calendar mismatch")

    equity = np.asarray([
        _number(row["Equity"])
        for row in curve
    ], dtype=float)

    if np.any(equity <= 0):
        raise ValueError("Nonpositive equity")

    baseline = np.concatenate(
        ([capital], equity)
    )

    returns = baseline[1:] / baseline[:-1] - 1.0

    if not np.isfinite(returns).all():
        raise ValueError("Invalid session returns")

    return returns.tolist()


def _return_matrix(daily_returns):

    if set(daily_returns) != set(PORTFOLIOS):
        raise ValueError("Incomplete portfolio inventory")

    columns = []

    for name in PORTFOLIOS:

        series = daily_returns[name]

        if not isinstance(series, (list, tuple)):
            raise ValueError("Return sequence required")

        values = [
            _number(value)
            for value in series
        ]

        if not values:
            raise ValueError("Empty return sequence")

        if any(value <= -1.0 for value in values):
            raise ValueError("Invalid fractional return")

        columns.append(values)

    if len({len(column) for column in columns}) != 1:
        raise ValueError("Unaligned portfolio returns")

    return np.asarray(columns, dtype=float).T


def moving_block_uncertainty(
    daily_returns,
    *,
    fixture_mode=False,
):
    """Paired, non-circular moving-block percentile bootstrap.

    All portfolio returns and confidence bounds use fractions.

    Two full blocks are required as a provisional synthetic
    engineering minimum, not an approved final sample rule.
    """

    _require_fixture(fixture_mode)

    matrix = _return_matrix(daily_returns)

    n = len(matrix)

    names = (
        list(PORTFOLIOS)
        + [
            "MOMENTUM_MINUS_" + name
            for name in PORTFOLIOS
            if name != "MOMENTUM"
        ]
    )

    paired = np.column_stack([
        matrix[:, 0] - matrix[:, index]
        for index in range(1, len(PORTFOLIOS))
    ])

    observations = np.column_stack(
        (matrix, paired)
    )

    estimates = observations.mean(axis=0)

    results = {}

    for block_length in BLOCK_LENGTHS:

        intervals = {}

        if n < 2 * block_length:

            for index, name in enumerate(names):

                intervals[name] = {
                    "mean_daily_return":
                        float(estimates[index]),
                    "lower_bound": None,
                    "upper_bound": None,
                }

            results[str(block_length)] = {
                "status": "INSUFFICIENT_SAMPLE",
                "session_count": n,
                "block_length": block_length,
                "minimum_sessions": 2 * block_length,
                "replications_completed": 0,
                "intervals": intervals,
            }

            continue

        rng = np.random.default_rng(RANDOM_SEED)

        block_count = ceil(n / block_length)

        sample_means = np.empty(
            (REPLICATIONS, observations.shape[1]),
            dtype=float,
        )

        # Shared sampled indices preserve pairing and
        # dependence between portfolio returns.
        for start in range(0, REPLICATIONS, 256):

            end = min(start + 256, REPLICATIONS)

            starts = rng.integers(
                0,
                n - block_length + 1,
                size=(end - start, block_count),
            )

            indices = (
                starts[:, :, None]
                + np.arange(block_length)
            )

            indices = indices.reshape(
                end - start, -1
            )[:, :n]

            sample_means[start:end] = (
                observations[indices].mean(axis=1)
            )

        if not np.isfinite(sample_means).all():
            raise ValueError("Nonfinite bootstrap results")

        alpha = (1.0 - CONFIDENCE_LEVEL) / 2.0

        bounds = np.quantile(
            sample_means,
            [alpha, 1.0 - alpha],
            axis=0,
        )

        for index, name in enumerate(names):

            intervals[name] = {
                "mean_daily_return":
                    float(estimates[index]),
                "lower_bound":
                    float(bounds[0, index]),
                "upper_bound":
                    float(bounds[1, index]),
            }

        results[str(block_length)] = {
            "status": "COMPLETE",
            "session_count": n,
            "block_length": block_length,
            "minimum_sessions": 2 * block_length,
            "replications_completed": REPLICATIONS,
            "intervals": intervals,
        }

    primary = results[str(PRIMARY_BLOCK_LENGTH)]

    checks = {}

    for name in (
        "MOMENTUM",
        "MOMENTUM_MINUS_SPY",
        "MOMENTUM_MINUS_QQQ",
    ):

        lower = primary["intervals"][name]["lower_bound"]

        checks[name] = {
            "lower_bound": lower,
            "operator": ">",
            "threshold": 0.0,
            "status": (
                "UNAVAILABLE"
                if lower is None
                else "PASS" if lower > 0
                else "FAIL"
            ),
        }

    return {
        "status": (
            "SYNTHETIC_BOOTSTRAP_COMPLETE"
            if primary["status"] == "COMPLETE"
            else "INSUFFICIENT_SAMPLE"
        ),
        "method": "NONCIRCULAR_MOVING_BLOCK_PERCENTILE",
        "return_units": "FRACTION_PER_SESSION",
        "confidence_level": CONFIDENCE_LEVEL,
        "primary_block_length": PRIMARY_BLOCK_LENGTH,
        "sensitivity_block_lengths": [5, 20],
        "replications_requested": REPLICATIONS,
        "random_seed": RANDOM_SEED,
        "session_count": n,
        "paired_benchmark_resampling": True,
        "multiple_comparison_adjustment_applied": False,
        "minimum_sample_rule":
            "PROVISIONAL_TWO_COMPLETE_BLOCKS",
        "results": results,
        "primary_positive_lower_bound_checks": checks,
        "primary_positive_lower_bounds_met": all(
            check["status"] == "PASS"
            for check in checks.values()
        ),
        "operational_statistical_acceptance": False,
    }


def _strict_positive_checks(metrics):

    checks = {}

    for name in (
        "net_return",
        "spy_excess_return",
        "qqq_excess_return",
    ):

        value = metrics[name]

        checks[name] = {
            "value": value,
            "operator": ">",
            "threshold": 0.0,
            "status": (
                "UNAVAILABLE"
                if value is None
                else "PASS" if _number(value) > 0
                else "FAIL"
            ),
        }

    return checks


def _numerical_policy_assessment(metrics, thresholds):

    assessment = assess_economic_thresholds(
        metrics=metrics,
        thresholds=thresholds,
        fixture_mode=True,
    )

    strict_checks = _strict_positive_checks(metrics)

    statuses = [
        row["status"]
        for row in assessment["checks"].values()
    ] + [
        row["status"]
        for row in strict_checks.values()
    ]

    if "FAIL" in statuses:
        status = "FAIL"

    elif "UNAVAILABLE" in statuses:
        status = "INSUFFICIENT_EVIDENCE"

    else:
        status = "NUMERICAL_THRESHOLDS_MET"

    return {
        "status": status,
        "existing_threshold_assessment": assessment,
        "strict_positive_checks": strict_checks,
        "economic_acceptance": False,
    }


def run_research_economic_assessment(
    *,
    capture_path,
    report_path,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    expected_report_sha256,
    bars,
    market_prices,
    price_basis,
    market_price_basis,
    corporate_actions=(),
    fixture_mode=False,
):
    """Consolidate anchored O5-G synthetic research results."""

    _require_fixture(fixture_mode)

    comparison = run_research_benchmark_comparison(
        capture_path=capture_path,
        report_path=report_path,
        expected_snapshot_fingerprint=
            expected_snapshot_fingerprint,
        expected_head_fingerprint=
            expected_head_fingerprint,
        expected_report_sha256=
            expected_report_sha256,
        bars=bars,
        market_prices=market_prices,
        price_basis=price_basis,
        market_price_basis=market_price_basis,
        corporate_actions=corporate_actions,
        fixture_mode=True,
    )

    if comparison["status"] != (
        "SYNTHETIC_BENCHMARK_COMPARISON_COMPLETE"
    ):
        raise ValueError("Incomplete benchmark comparison")

    if comparison["scope"] != SCOPE:
        raise ValueError("Invalid benchmark scope")

    for field in AUTHORIZATION_FIELDS:

        if comparison.get(field) is not False:
            raise ValueError(
                "Unexpected authorization: " + field
            )

    fingerprint = comparison["comparison_fingerprint"]

    unsigned = deepcopy(comparison)
    unsigned.pop("comparison_fingerprint")

    if protocol_fingerprint(unsigned) != fingerprint:
        raise ValueError("Comparison fingerprint mismatch")

    manifest = comparison["manifest"]

    if protocol_fingerprint(manifest) != (
        comparison["comparison_input_fingerprint"]
    ):
        raise ValueError("Comparison manifest mismatch")

    replay = replay_research_evidence(
        path=capture_path,
        expected_snapshot_fingerprint=
            expected_snapshot_fingerprint,
        expected_head_fingerprint=
            expected_head_fingerprint,
        fixture_mode=True,
    )

    if replay["replay_fingerprint"] != (
        manifest["capture_replay_fingerprint"]
    ):
        raise ValueError("Evidence replay mismatch")

    observation = prepare_prospective_evaluation(
        snapshot=replay["snapshot"],
        records=replay["records"],
        expected_snapshot_fingerprint=
            expected_snapshot_fingerprint,
        expected_head_fingerprint=
            expected_head_fingerprint,
        fixture_mode=True,
    )

    snapshot_thresholds = deepcopy(
        replay["snapshot"]["payload"]["protocol"][
            "economic_thresholds"
        ]
    )

    sessions = list(manifest["execution_sessions"])

    capital = _number(
        manifest["execution_configuration"][
            "starting_capital"
        ]
    )

    curves = deepcopy(comparison["equity_curves"])

    if set(curves) != set(PORTFOLIOS):
        raise ValueError("Incomplete benchmark equity curves")

    daily = {}
    portfolios = {}

    for name in PORTFOLIOS:

        curve = curves[name]

        daily[name] = _daily_returns(
            curve, sessions, capital
        )

        performance = calculate_performance(
            pd.DataFrame(curve),
            capital,
        )

        reported_return = _number(
            comparison["portfolio_returns_pct"][name]
        )

        if not isclose(
            performance["Total_Return_Pct"],
            reported_return,
            abs_tol=1e-8,
        ):
            raise ValueError("Portfolio return mismatch")

        if name in EXECUTED_PORTFOLIOS:

            engine = comparison["executions"][name]

            metrics = _portfolio_metrics({
                "status":
                    "RESEARCH_WORKFLOW_REPORT_COMPLETE",
                "performance": performance,
                "engine_result": engine,
            })

        else:

            reference = comparison["market_references"][name]

            metrics = {
                "initial_capital_usd": capital,
                "final_equity_usd":
                    performance["Final_Equity"],
                "net_profit_loss_usd":
                    performance["Final_Equity"] - capital,
                "net_return_pct": reported_return,
                "maximum_drawdown_pct":
                    abs(performance["Max_Drawdown_Pct"]),
                "transaction_costs_usd":
                    _number(reference["transaction_costs"]),
                "execution_session_count": len(sessions),
            }

        portfolios[name] = metrics

    benchmarks = {}

    momentum = portfolios["MOMENTUM"]["net_return_pct"]

    for name in PORTFOLIOS:

        if name == "MOMENTUM":
            continue

        net_return = portfolios[name]["net_return_pct"]

        excess = momentum - net_return

        if not isclose(
            excess,
            comparison["benchmark_excess_return_pp"][name],
            abs_tol=1e-8,
        ):
            raise ValueError("Benchmark excess mismatch")

        benchmarks[name] = {
            "return_pct": net_return,
            "momentum_excess_return_pp": excess,
        }

    coverage = _number(
        observation["planned_coverage"]
    )

    normalized = _normalized_metrics(
        portfolios["MOMENTUM"],
        benchmarks,
        coverage,
    )

    snapshot_assessment = _numerical_policy_assessment(
        normalized,
        snapshot_thresholds,
    )

    research_policy_assessment = (
        _numerical_policy_assessment(
            normalized,
            RESEARCH_POLICY_THRESHOLDS,
        )
    )

    uncertainty = moving_block_uncertainty(
        daily,
        fixture_mode=True,
    )

    observation_summary = {
        key: deepcopy(observation[key])
        for key in (
            "planned_session_count",
            "recorded_session_count",
            "captured_session_count",
            "missing_session_count",
            "unrecorded_session_count",
            "recorded_coverage",
            "planned_coverage",
            "minimum_capture_count_reached",
            "extended_capture_count_reached",
            "all_sessions_recorded",
            "structural_observation_checks_passed",
            "structural_blockers",
        )
    }

    result = {
        "status":
            "SYNTHETIC_ECONOMIC_ASSESSMENT_COMPLETE",
        "schema_version": "1.0",
        "scope": SCOPE,
        "comparison_fingerprint": fingerprint,
        "comparison_input_fingerprint":
            comparison["comparison_input_fingerprint"],
        "observation_manifest_fingerprint":
            observation["manifest_fingerprint"],
        "snapshot_fingerprint":
            expected_snapshot_fingerprint,
        "evidence_head_fingerprint":
            expected_head_fingerprint,
        "strategy_report_sha256":
            expected_report_sha256,
        "starting_capital_usd": capital,
        "execution_sessions": sessions,
        "equity_curves": curves,
        "daily_returns": daily,
        "portfolios": portfolios,
        "benchmarks": benchmarks,
        "observation": observation_summary,
        "normalized_metrics": normalized,
        "snapshot_thresholds": snapshot_thresholds,
        "research_policy_thresholds":
            deepcopy(RESEARCH_POLICY_THRESHOLDS),
        "snapshot_numerical_assessment":
            snapshot_assessment,
        "research_policy_numerical_assessment":
            research_policy_assessment,
        "uncertainty": uncertainty,
        "uncertainty_assessed": (
            uncertainty["status"]
            == "SYNTHETIC_BOOTSTRAP_COMPLETE"
        ),
        "economic_decision": "NOT_EVALUABLE",
        "operational_blockers": list(
            observation["operational_blockers"]
        ) + [
            "INDEPENDENT_EXTERNAL_TRUST_NOT_ESTABLISHED",
            "STATISTICAL_POLICY_NOT_FROZEN",
            "MULTIPLE_COMPARISON_POLICY_NOT_APPROVED",
            "FINAL_SAMPLE_POLICY_NOT_APPROVED",
        ],
        "limitations": list(
            comparison["limitations"]
        ) + [
            "SYNTHETIC_CONFIDENCE_INTERVALS_ONLY",
            "PERCENTILE_INTERVALS_NOT_MULTIPLICITY_ADJUSTED",
            "PROVISIONAL_BOOTSTRAP_MINIMUM_SAMPLE_RULE",
            "EXECUTION_WINDOW_NOT_FINAL_EVALUATION_WINDOW",
            "SINGLE_BENCHMARK_SELECTION_RANDOM_SEED",
            "EXISTING_SYNTHETIC_TRADE_ACCOUNTING_CONTRACT",
            "NO_EMPIRICAL_PROFITABILITY_CLAIM",
        ],
        **_flags(),
    }

    result["report_fingerprint"] = (
        protocol_fingerprint(result)
    )

    return result
