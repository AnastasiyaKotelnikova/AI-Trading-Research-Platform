"""Unified synthetic prospective evaluation reporting."""

from math import isfinite, fsum, isclose
from copy import deepcopy

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)

from app.research_prospective_benchmark_execution import (
    run_comparable_benchmark_execution,
)

from app.research_prospective_workflow import (
    prepare_prospective_evaluation,
)

from app.research_prospective_economic_assessment import (
    assess_economic_thresholds,
)


def _number(value):
    if type(value) not in (int, float):
        raise ValueError("Numeric accounting value required")

    if not isfinite(value):
        raise ValueError("Nonfinite accounting value")

    return float(value)


def _portfolio_metrics(report):

    if report["status"] != "RESEARCH_WORKFLOW_REPORT_COMPLETE":
        raise ValueError("Incomplete workflow report")

    performance = report["performance"]
    engine = report["engine_result"]

    trades = engine["completed"]
    equity = engine["equity_curve"]

    if not isinstance(trades, list):
        raise ValueError("Completed trade records required")

    if not equity:
        raise ValueError("Equity records required")

    profits = [
        _number(trade["profit_loss"])
        for trade in trades
    ]

    costs = [
        _number(trade["total_cost"])
        for trade in trades
    ]

    if any(cost < 0 for cost in costs):
        raise ValueError("Negative transaction cost")

    exposures = [
        _number(row["Exposure_Pct"])
        for row in equity
    ]

    if any(not 0 <= value <= 100 for value in exposures):
        raise ValueError("Invalid portfolio exposure")

    initial = _number(performance["Initial_Capital"])
    final = _number(performance["Final_Equity"])
    net_return = _number(performance["Total_Return_Pct"])

    if initial <= 0 or final <= 0:
        raise ValueError("Invalid portfolio equity")

    if not isclose(
        net_return,
        (final / initial - 1) * 100,
        abs_tol=1e-8,
    ):
        raise ValueError("Portfolio return mismatch")

    if not isclose(
        final,
        _number(equity[-1]["Equity"]),
        abs_tol=1e-7,
    ):
        raise ValueError("Final equity mismatch")

    if not isclose(
        final - initial,
        fsum(profits),
        abs_tol=1e-7,
    ):
        raise ValueError("Synthetic trade P&L mismatch")

    winners = [value for value in profits if value > 0]
    losers = [value for value in profits if value < 0]

    gross_profit = fsum(winners)
    gross_loss = -fsum(losers)

    profit_factor = (
        gross_profit / gross_loss
        if gross_loss > 0
        else None
    )

    concentration = (
        max(winners) / gross_profit
        if gross_profit > 0
        else None
    )

    drawdown = abs(
        _number(performance["Max_Drawdown_Pct"])
    )

    if drawdown > 100:
        raise ValueError("Invalid maximum drawdown")

    return {
        "initial_capital_usd": initial,
        "final_equity_usd": final,
        "net_profit_loss_usd": final - initial,
        "net_return_pct": net_return,
        "maximum_drawdown_pct": drawdown,
        "completed_trade_count": len(trades),
        "winning_trade_count": len(winners),
        "losing_trade_count": len(losers),
        "breakeven_trade_count": (
            len(trades) - len(winners) - len(losers)
        ),
        "win_rate_pct": (
            len(winners) / len(trades) * 100
            if trades else None
        ),
        "gross_profit_usd": gross_profit,
        "gross_loss_usd": gross_loss,
        "dollar_profit_factor": profit_factor,
        "largest_winner_concentration": concentration,
        "completed_trade_costs_usd": fsum(costs),
        "average_session_end_exposure_pct": (
            fsum(exposures) / len(exposures)
        ),
        "maximum_session_end_exposure_pct": max(exposures),
        "execution_session_count": len(equity),
    }


def _benchmark_metrics(comparison, portfolios):

    momentum = portfolios["MOMENTUM"]["net_return_pct"]

    report = comparison["executions"][
        "MOMENTUM"
    ]["workflow_report"]

    returns = {
        "CASH": _number(
            report["cash_baseline"]["Return_Pct"]
        ),
        "SPY": _number(
            report["benchmarks"]["SPY"]["Benchmark_Return_Pct"]
        ),
        "QQQ": _number(
            report["benchmarks"]["QQQ"]["Benchmark_Return_Pct"]
        ),
        "LIQUIDITY_RANKING": portfolios[
            "LIQUIDITY_RANKING"
        ]["net_return_pct"],
        "RANDOM_SELECTION": portfolios[
            "RANDOM_SELECTION"
        ]["net_return_pct"],
    }

    return {
        name: {
            "return_pct": value,
            "momentum_excess_return_pp": momentum - value,
            "comparison_scope": (
                "DESCRIPTIVE_MARKET_REFERENCE"
                if name in ("CASH", "SPY", "QQQ")
                else "COMPARABLE_SYNTHETIC_PORTFOLIO"
            ),
            "cost_matched": (
                name in (
                    "LIQUIDITY_RANKING",
                    "RANDOM_SELECTION",
                )
            ),
        }
        for name, value in returns.items()
    }


def _normalized_metrics(portfolio, benchmarks, coverage):

    return {
        "net_return": portfolio["net_return_pct"] / 100,
        "drawdown": portfolio["maximum_drawdown_pct"] / 100,
        "profit_factor": portfolio["dollar_profit_factor"],
        "trade_count": portfolio["completed_trade_count"],
        "spy_excess_return": (
            benchmarks["SPY"]["momentum_excess_return_pp"] / 100
        ),
        "qqq_excess_return": (
            benchmarks["QQQ"]["momentum_excess_return_pp"] / 100
        ),
        "profit_concentration": (
            portfolio["largest_winner_concentration"]
        ),
        "data_coverage": coverage,
    }


def run_prospective_evaluation_report(
    *,
    path,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    candidate_sectors,
    fixture_mode=False,
):
    """Execute and consolidate verified synthetic research only."""

    if fixture_mode is not True:
        raise PermissionError("Synthetic reporting only")

    comparison = run_comparable_benchmark_execution(
        path=path,
        expected_snapshot_fingerprint=(
            expected_snapshot_fingerprint
        ),
        expected_head_fingerprint=(
            expected_head_fingerprint
        ),
        candidate_sectors=candidate_sectors,
        fixture_mode=True,
    )

    if comparison["status"] != (
        "SYNTHETIC_BENCHMARK_COMPARISON_COMPLETE"
    ):
        raise RuntimeError("Incomplete benchmark comparison")

    for field in AUTHORIZATION_FIELDS:
        if comparison.get(field) is not False:
            raise RuntimeError(
                "Unexpected authorization: " + field
            )

    prepared = comparison["preparation"]

    snapshot = prepared["snapshot"]

    observation = prepare_prospective_evaluation(
        snapshot=snapshot,
        records=prepared["chains"]["MOMENTUM"],
        expected_snapshot_fingerprint=(
            expected_snapshot_fingerprint
        ),
        expected_head_fingerprint=(
            expected_head_fingerprint
        ),
        fixture_mode=True,
    )

    portfolios = {
        name: _portfolio_metrics(
            comparison["executions"][name]["workflow_report"]
        )
        for name in (
            "MOMENTUM",
            "LIQUIDITY_RANKING",
            "RANDOM_SELECTION",
        )
    }

    benchmarks = _benchmark_metrics(
        comparison,
        portfolios,
    )

    thresholds = deepcopy(
        observation["manifest"]["economic_thresholds"]
    )

    metrics = _normalized_metrics(
        portfolios["MOMENTUM"],
        benchmarks,
        observation["planned_coverage"],
    )

    assessment = assess_economic_thresholds(
        metrics=metrics,
        thresholds=thresholds,
        fixture_mode=True,
    )

    coverage = {
        key: observation[key]
        for key in (
            "planned_session_count",
            "recorded_session_count",
            "captured_session_count",
            "missing_session_count",
            "unrecorded_session_count",
            "recorded_coverage",
            "planned_coverage",
            "required_coverage",
            "minimum_capture_count_reached",
            "extended_capture_count_reached",
            "all_sessions_recorded",
            "structural_observation_checks_passed",
            "structural_blockers",
        )
    }

    coverage["unknown_action_sessions"] = deepcopy(
        observation["manifest"]["unknown_action_sessions"]
    )

    result = {
        "status": "SYNTHETIC_EVALUATION_REPORT_COMPLETE",
        "schema_version": "1.0",
        "evidence_scope": "SYNTHETIC_FIXTURE_ONLY",
        "snapshot_fingerprint": expected_snapshot_fingerprint,
        "evidence_head_fingerprint": expected_head_fingerprint,
        "comparison_fingerprint": (
            comparison["comparison_fingerprint"]
        ),
        "observation_manifest_fingerprint": (
            observation["manifest_fingerprint"]
        ),
        "execution_sessions": list(
            comparison["manifest"]["execution_sessions"]
        ),
        "portfolios": portfolios,
        "benchmarks": benchmarks,
        "coverage": coverage,
        "snapshot_economic_thresholds": thresholds,
        "normalized_economic_metrics": metrics,
        "numerical_assessment": assessment,
        "economic_decision": "NOT_EVALUABLE",
        "uncertainty": {
            "status": "NOT_ESTABLISHED",
            "method_requested": thresholds["uncertainty_method"],
            "confidence_interval": None,
            "random_seed_count": 1,
        },
        "decision_rule": thresholds["decision_rule"],
        "decision_rule_interpreted": False,
        "operational_blockers": deepcopy(
            observation["operational_blockers"]
        ),
        "research_only": True,
        "fixture_mode": True,
        "synthetic_backtest_executed": True,
        "historical_backtest_executed": False,
        "external_data_acquired": False,
        "evaluation_complete": False,
        "operationally_ready": False,
        "execution_authorized": False,
        "authorization_gates": {
            gate: False for gate in "ABCDEFG"
        },
        **{
            field: False
            for field in AUTHORIZATION_FIELDS
        },
        "limitations": list(comparison["limitations"]) + [
            "INCLUSIVE_NUMERICAL_COMPARISONS_ONLY",
            "PLANNED_COVERAGE_USED_FOR_THRESHOLD",
            "EXPOSURE_MEASURED_AT_SESSION_END",
            "COSTS_FROM_COMPLETED_TRADES_ONLY",
            "SYNTHETIC_NO_DIVIDEND_ACCOUNTING_SCOPE",
            "UNDEFINED_PROFIT_FACTOR_REMAINS_UNAVAILABLE",
            "UNCERTAINTY_NOT_ESTABLISHED",
            "FREE_TEXT_DECISION_RULE_NOT_INTERPRETED",
            "NO_OPERATIONAL_ECONOMIC_DECISION",
        ],
    }

    result["report_fingerprint"] = protocol_fingerprint(result)

    return result
