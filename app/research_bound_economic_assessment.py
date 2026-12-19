"""O6-E: economic assessment of caller-anchored synthetic bound execution.

No capture, replay, network access, model fitting or trading.
"""

from copy import deepcopy
from math import fsum, isclose
from statistics import median

import pandas as pd

from app.backtest_performance_report import calculate_performance
from app.research_bound_execution import (
    EXPECTED_BINDING, EXPECTED_SNAPSHOT, _require_anchors,
)
from app.research_configuration_binding import (
    EXPECTED_CALENDAR, _flags, build_configuration_binding,
    load_configuration_records,
)
from app.research_benchmark_sensitivity import (
    COST_SCENARIOS, PRIMARY_COST_BPS, PRIMARY_RANDOM_SEED,
    RANDOM_SEEDS, scenario_costs,
)
from app.research_economic_integration import (
    PORTFOLIOS, EXECUTED_PORTFOLIOS, RESEARCH_POLICY_THRESHOLDS,
    _daily_returns, _number, _numerical_policy_assessment,
    moving_block_uncertainty,
)
from app.research_execution_integration import _serialize
from app.research_fixed_evaluation import capture_coverage
from app.research_prospective_evaluation_report import (
    _normalized_metrics, _portfolio_metrics,
)
from app.research_prospective_protocol import protocol_fingerprint

SCOPE = "SYNTHETIC_FIXTURE_ONLY"
PRIMARY_ENDPOINTS = (
    "MOMENTUM", "MOMENTUM_MINUS_SPY", "MOMENTUM_MINUS_QQQ",
)

DECISION_POLICY = {
    "approval_date": "2026-12-19",
    "decision_rule": "ALL_NUMERICAL_AND_ALL_THREE_PRIMARY_LOWER_BOUNDS",
    "multiple_comparison_treatment": "CONJUNCTIVE_INTERSECTION_UNION",
    "simultaneous_interval_coverage_claimed": False,
    "confidence_level": 0.95,
    "primary_block_length": 10,
    "sensitivity_block_lengths": [5, 20],
    "replications": 10000,
    "random_seed": 42,
    "required_positive_lower_bounds": list(PRIMARY_ENDPOINTS),
    "primary_cost_bps_per_side": 10,
    "primary_random_seed": 42,
    "supplementary_results_descriptive_only": True,
    "final_scheduled_sessions": 120,
    "interim_scheduled_sessions": 60,
    "minimum_interim_captures": 57,
    "minimum_final_captures": 114,
    "required_aligned_daily_return_count": 120,
    "missing_signal_policy": "KEEP_EXPLICIT_MISSING_NO_RECONSTRUCTION",
    "missing_execution_policy": "NO_IMPUTATION_REQUIRE_COMPLETE_VALUATION",
    "insufficient_sample_policy": "NO_ACCEPTANCE_NO_EXTENSION",
    "interim_policy": "DESCRIPTIVE_ONLY_NO_EARLY_STOP",
    "known_failure_precedes_unavailable_metrics": True,
}


def _check(condition, message):
    if not condition:
        raise ValueError(message)


def _same_number(actual, expected, message):
    _check(isclose(_number(actual), _number(expected),
                   rel_tol=1e-12, abs_tol=1e-7), message)


def _digest(record, key, expected=None):
    unsigned = deepcopy(record)
    claimed = unsigned.pop(key, None)
    calculated = protocol_fingerprint(unsigned)
    _check(claimed == calculated, key + " mismatch")
    if expected is not None:
        _check(expected == calculated, key + " anchor mismatch")
    return calculated


def _dividend_trade_adjustment(engine, sessions, captured):
    """Attribute verified entitlements to the owning completed trade.

    Scheduler trade profits exclude dividends. The daily equity already
    includes paid cash and unpaid receivables; do not add dividends to it.
    """
    trades = deepcopy(engine["completed"])
    events = engine["corporate_action_records"]
    payments = engine["dividend_payment_records"]
    event_ids = set()
    by_date = {day: [] for day in sessions}
    paid_by_date = {day: [] for day in sessions}
    for event in events:
        day = event["date"]
        _check(day in by_date and event["event_id"] not in event_ids,
               "Invalid corporate action inventory")
        event_ids.add(event["event_id"])
        by_date[day].append(event)
    for payment in payments:
        day = payment["date"]
        credit = _number(payment["cash_credit"])
        _check(day in paid_by_date and credit > 0, "Invalid dividend payment")
        paid_by_date[day].append(credit)

    for trade in trades:
        _check(trade["signal_date"] in captured
               and trade["entry_date"] in sessions
               and trade["exit_date"] in sessions
               and trade["signal_date"] < trade["entry_date"]
               <= trade["exit_date"]
               and trade["entry_date"] < sessions[-1],
               "Trade outside captured fixed-window signals")

    for rejected in engine["rejected"]:
        _check(rejected["signal_date"] in captured,
               "Rejected candidate lacks captured signal")

    allocation = [0.0] * len(trades)
    receivable = 0.0
    paid = 0.0
    for row in engine["equity_curve"]:
        day = row["Date"]
        for event in by_date[day]:
            after = _number(event["receivable_after_event"])
            delta = after - receivable
            if isclose(delta, 0.0, rel_tol=0.0, abs_tol=1e-9):
                delta = 0.0
            _check(after >= 0 and delta >= 0,
                   "Invalid dividend entitlement")
            _check(event["kind"] in ("CASH_DIVIDEND", "STOCK_SPLIT"),
                   "Unsupported corporate action")
            if event["kind"] == "CASH_DIVIDEND" and event["prior_shares"] > 0:
                owners = [
                    i for i, trade in enumerate(trades)
                    if trade["symbol"] == event["symbol"]
                    and trade["entry_date"] < day <= trade["exit_date"]
                ]
                _check(len(owners) == 1 and delta > 0,
                       "Unreconciled dividend ownership")
                allocation[owners[0]] += delta
            else:
                _check(delta == 0, "Unexpected dividend entitlement")
            receivable = after
        credit = fsum(paid_by_date[day])
        paid += credit
        receivable -= credit
        _same_number(row["Dividend_Receivable"], receivable,
                     "Daily dividend receivable mismatch")
        _same_number(row["Dividend_Cash_Received"], paid,
                     "Daily dividend cash mismatch")
        receivable = _number(row["Dividend_Receivable"])
        _check(receivable >= 0, "Negative dividend receivable")
        _same_number(row["Equity"],
                     fsum(_number(row[key]) for key in
                          ("Cash", "Market_Value", "Dividend_Receivable")),
                     "Daily portfolio equity mismatch")
    _same_number(paid, engine["dividend_cash_received"],
                 "Final dividend cash mismatch")
    _same_number(receivable, engine["dividend_receivable"],
                 "Final dividend receivable mismatch")
    _same_number(fsum(allocation), paid + receivable,
                 "Dividend attribution mismatch")

    for trade, amount in zip(trades, allocation):
        trade["profit_loss"] = _number(trade["profit_loss"]) + amount
    adjusted = dict(engine, completed=trades)
    return adjusted, fsum(allocation)


def _trade_metrics(engine, curve, performance, sessions, captured):
    _check(engine["status"] == "COMPLETE" and engine["open_positions"] == {}
           and engine["fixed_evaluation_boundary"] is True
           and engine["capital_protection_enabled"] is True,
           "Incomplete fixed-boundary execution")
    _check(engine["equity_curve"] == curve, "Execution curve mismatch")
    _check(curve[-1]["Open_Positions"] == 0
           and curve[-1]["Market_Value"] == 0, "Final positions retained")
    _same_number(engine["final_equity"], performance["Final_Equity"],
                 "Engine final equity mismatch")
    _same_number(engine["ending_cash"], curve[-1]["Cash"],
                 "Engine final cash mismatch")
    forced = engine["forced_exit_trades"]
    _check(engine["forced_exit_count"] == len(forced)
           and all(t["exit_date"] == sessions[-1] for t in forced),
           "Forced exit inventory mismatch")
    adjusted, dividends = _dividend_trade_adjustment(engine, sessions, captured)
    metrics = _portfolio_metrics({
        "status": "RESEARCH_WORKFLOW_REPORT_COMPLETE",
        "performance": performance,
        "engine_result": adjusted,
    })
    metrics.update({
        "dividend_entitlement_usd": dividends,
        "dividend_cash_received_usd": engine["dividend_cash_received"],
        "dividend_receivable_usd": engine["dividend_receivable"],
        "forced_exit_count": len(forced),
        "trade_profit_definition": "NET_EXECUTION_PNL_PLUS_OWNED_DIVIDENDS",
    })
    return metrics


def _decision(numerical, uncertainty, coverage):
    checks = uncertainty["primary_positive_lower_bound_checks"]
    _check(set(checks) == set(PRIMARY_ENDPOINTS), "Statistical endpoint mismatch")
    statuses = {name: item["status"] for name, item in checks.items()}
    if (numerical["status"] == "FAIL"
        or not coverage["interim_coverage_met"]
        or not coverage["final_coverage_met"]
        or "FAIL" in statuses.values()):
        return "FAIL"
    if (numerical["status"] == "INSUFFICIENT_EVIDENCE"
        or uncertainty["session_count"] != 120
        or uncertainty["status"] != "SYNTHETIC_BOOTSTRAP_COMPLETE"
        or any(value != "PASS" for value in statuses.values())):
        return "INSUFFICIENT_EVIDENCE"
    _check(numerical["status"] == "NUMERICAL_THRESHOLDS_MET",
           "Unknown numerical status")
    return "SYNTHETIC_DECISION_RULES_MET"


def _scenario(item, bps, sessions, capital, captured, coverage, thresholds):
    _digest(item, "scenario_fingerprint")
    _check(item["slippage_bps_per_side"] == bps
           and item["execution_cost_configuration"] == _serialize(scenario_costs(bps)),
           "Cost configuration mismatch")
    curves = item["equity_curves"]
    returns = item["portfolio_returns_pct"]
    references = item["market_references"]
    engines = item["executions"]
    _check(set(curves) == set(returns) == set(PORTFOLIOS)
           and set(engines) == set(EXECUTED_PORTFOLIOS)
           and set(references) == {"SPY", "QQQ", "CASH"},
           "Portfolio inventory mismatch")
    daily = {}
    metrics = {}
    for name in PORTFOLIOS:
        curve = curves[name]
        daily[name] = _daily_returns(curve, sessions, capital)
        performance = calculate_performance(pd.DataFrame(curve), capital)
        _same_number(returns[name], performance["Total_Return_Pct"],
                     "Portfolio return mismatch")
        if name in engines:
            metrics[name] = _trade_metrics(
                engines[name], curve, performance, sessions, captured)
        else:
            reference = references[name]
            _check(reference["equity_curve"] == curve, "Market curve mismatch")
            _same_number(reference["starting_capital"], capital, "Capital mismatch")
            _same_number(reference["final_equity"], performance["Final_Equity"],
                         "Market final equity mismatch")
            _same_number(reference["net_return_pct"], returns[name],
                         "Market return mismatch")
            costs = _number(reference["transaction_costs"])
            _check(costs >= 0, "Negative reference costs")
            metrics[name] = {
                "initial_capital_usd": capital,
                "final_equity_usd": performance["Final_Equity"],
                "net_profit_loss_usd": performance["Final_Equity"] - capital,
                "net_return_pct": returns[name],
                "maximum_drawdown_pct": abs(performance["Max_Drawdown_Pct"]),
                "transaction_costs_usd": costs,
                "execution_session_count": len(sessions),
            }
            if name == "CASH":
                _check(all(row["Equity"] == capital for row in curve)
                       and costs == 0, "Cash reference mismatch")
            else:
                _check(curve[-1]["Shares"] == 0, "Unliquidated market reference")
    others = set(PORTFOLIOS) - {"MOMENTUM"}
    _check(set(item["benchmark_excess_return_pp"]) == others,
           "Benchmark excess inventory mismatch")
    comparisons = {}
    for name in sorted(others):
        excess = returns["MOMENTUM"] - returns[name]
        _same_number(item["benchmark_excess_return_pp"][name], excess,
                     "Benchmark excess mismatch")
        comparisons[name] = {
            "return_pct": returns[name],
            "momentum_excess_return_pp": excess,
        }
    ensemble = item["random_ensemble"]
    members = ensemble["members"]
    _check(ensemble["primary_seed"] == PRIMARY_RANDOM_SEED
           and ensemble["seed_count"] == len(RANDOM_SEEDS)
           and [row["seed"] for row in members] == list(RANDOM_SEEDS)
           and ensemble["descriptive_only"] is True
           and ensemble["favorable_seed_selection_allowed"] is False,
           "Random seed policy mismatch")
    values = [_number(row["net_return_pct"]) for row in members]
    _same_number(values[0], returns["RANDOM_SELECTION"], "Primary seed mismatch")
    _check(members[0]["equity_fingerprint"] ==
           protocol_fingerprint(curves["RANDOM_SELECTION"])
           and members[0]["completed_trades"] ==
           len(engines["RANDOM_SELECTION"]["completed"])
           and members[0]["forced_exit_count"] ==
           engines["RANDOM_SELECTION"]["forced_exit_count"],
           "Primary random portfolio mismatch")
    for key, value in (("median", median(values)), ("minimum", min(values)),
                       ("maximum", max(values))):
        _same_number(ensemble[key + "_net_return_pct"], value,
                     "Random ensemble summary mismatch")

    normalized = _normalized_metrics(
        metrics["MOMENTUM"], comparisons, coverage["final_coverage"])
    numerical = _numerical_policy_assessment(normalized, thresholds)
    uncertainty = moving_block_uncertainty(daily, fixture_mode=True)
    _check(uncertainty["session_count"] == 120
           and uncertainty["confidence_level"] == 0.95
           and uncertainty["primary_block_length"] == 10
           and uncertainty["sensitivity_block_lengths"] == [5, 20]
           and uncertainty["replications_requested"] == 10000
           and uncertainty["random_seed"] == 42
           and uncertainty["paired_benchmark_resampling"] is True,
           "Bootstrap configuration mismatch")
    return {
        "cost_bps_per_side": bps,
        "decision_role": "PRIMARY" if bps == PRIMARY_COST_BPS else "DESCRIPTIVE",
        "source_scenario_fingerprint": item["scenario_fingerprint"],
        "portfolios": metrics,
        "benchmarks": comparisons,
        "daily_returns": daily,
        "normalized_metrics": normalized,
        "numerical_assessment": numerical,
        "uncertainty": uncertainty,
        "final_sample_requirement": "EXACTLY_120_ALIGNED_VALUATIONS",
        "random_ensemble": deepcopy(ensemble),
        "interim_descriptive_return_pct": {
            name: (curves[name][59]["Equity"] / capital - 1) * 100
            for name in PORTFOLIOS
        },
        "interim_acceptance": False,
    }


def assess_bound_execution(
    *, execution_result, expected_result_fingerprint,
    expected_head_fingerprint, expected_fixture_input_fingerprint,
    fixture_mode=False,
):
    """Assess an already completed synthetic result; never execute or replay."""
    if fixture_mode is not True:
        raise PermissionError("Synthetic bound economic assessment required")
    _require_anchors(EXPECTED_BINDING, EXPECTED_SNAPSHOT,
                     expected_head_fingerprint, expected_fixture_input_fingerprint)
    _check(type(expected_result_fingerprint) is str
           and len(expected_result_fingerprint) == 64
           and all(ch in "0123456789abcdef" for ch in expected_result_fingerprint),
           "Execution result anchor required")
    result = deepcopy(execution_result)
    _digest(result, "result_fingerprint", expected_result_fingerprint)
    _check(result["status"] == "SYNTHETIC_BOUND_EXECUTION_COMPLETE"
           and result["scope"] == SCOPE
           and result["synthetic_execution_complete"] is True
           and result["economic_assessment_complete"] is False
           and result["regulatory_fee_schedule_resolved"] is False
           and result["empirical_execution_costs_verified"] is False,
           "Invalid synthetic execution scope")
    for field, value in _flags().items():
        actual = result.get(field)
        if type(value) is bool:
            _check(actual is value, "Authorization mismatch: " + field)
        elif field == "authorization_gates":
            _check(isinstance(actual, dict) and set(actual) == set(value)
                   and all(v is False for v in actual.values()),
                   "Authorization gate mismatch")
        else:
            _check(actual == value, "Authorization mismatch: " + field)
    manifest = result["manifest"]
    _check(protocol_fingerprint(manifest) == result["manifest_fingerprint"],
           "Execution manifest mismatch")
    _check(manifest["scope"] == SCOPE
           and manifest["binding_fingerprint"] == EXPECTED_BINDING
           and manifest["snapshot_fingerprint"] == EXPECTED_SNAPSHOT
           and manifest["head_fingerprint"] == expected_head_fingerprint
           and manifest["fixture_input_fingerprint"] == expected_fixture_input_fingerprint
           and manifest["calendar_fingerprint"] == EXPECTED_CALENDAR,
           "Execution provenance mismatch")

    binding = build_configuration_binding(fixture_mode=True)
    _check(binding["binding_fingerprint"] == EXPECTED_BINDING
           and binding["manifest"]["snapshot_fingerprint"] == EXPECTED_SNAPSHOT,
           "Approved configuration mismatch")
    records = load_configuration_records(fixture_mode=True)
    thresholds = records["O6-B"]["protocol_threshold_values"]
    _check(thresholds == RESEARCH_POLICY_THRESHOLDS, "Threshold mismatch")
    bootstrap = records["O6-B"]["uncertainty_requirements"]
    _check(bootstrap == binding["manifest"]["uncertainty_requirements"]
           and bootstrap["confidence_level"] == 0.95
           and bootstrap["primary_block_length"] == 10
           and bootstrap["sensitivity_block_lengths"] == [5, 20]
           and bootstrap["replications"] == 10000
           and bootstrap["random_seed"] == 42
           and bootstrap["required_positive_lower_bounds"] == list(PRIMARY_ENDPOINTS)
           and bootstrap["lower_bound_operator"] == ">"
           and bootstrap["lower_bound_threshold"] == 0.0
           and bootstrap["paired_daily_benchmark_excess_returns"] is True,
           "Approved uncertainty mismatch")

    sessions = binding["manifest"]["evaluation_sessions"]
    capital = _number(records["O6-A"]["portfolio"]["starting_capital"])
    _check(len(sessions) == 120 and manifest["execution_sessions"] == sessions
           and manifest["post_evaluation_tail_sessions"] == 0
           and manifest["fixed_evaluation_boundary"] is True
           and manifest["starting_capital"] == capital
           and manifest["cost_scenarios"] == list(COST_SCENARIOS)
           and manifest["random_seeds"] == list(RANDOM_SEEDS)
           and manifest["primary_cost_bps"] == PRIMARY_COST_BPS
           and result["primary_scenario"] == str(PRIMARY_COST_BPS)
           and set(result["scenarios"]) == {str(bps) for bps in COST_SCENARIOS},
           "Fixed evaluation or scenario configuration mismatch")

    captured = manifest["captured_sessions"]
    coverage = capture_coverage(
        records["O6-D"]["verified_synthetic_calendar"], EXPECTED_CALENDAR,
        captured, manifest["missing_sessions"], fixture_mode=True,
    )
    _check(coverage == result["capture_coverage"]
           and result["coverage_requirements_met"] is
           (coverage["interim_coverage_met"] and coverage["final_coverage_met"]),
           "Capture coverage mismatch")

    scenarios = {
        str(bps): _scenario(result["scenarios"][str(bps)], bps, sessions,
                            capital, set(captured), coverage, thresholds)
        for bps in COST_SCENARIOS
    }
    primary = scenarios[str(PRIMARY_COST_BPS)]
    decision = _decision(primary["numerical_assessment"],
                         primary["uncertainty"], coverage)
    report = {
        "status": "SYNTHETIC_BOUND_ECONOMIC_ASSESSMENT_COMPLETE",
        "scope": SCOPE,
        "source_execution_fingerprint": expected_result_fingerprint,
        "source_manifest_fingerprint": result["manifest_fingerprint"],
        "binding_fingerprint": EXPECTED_BINDING,
        "snapshot_fingerprint": EXPECTED_SNAPSHOT,
        "head_fingerprint": expected_head_fingerprint,
        "fixture_input_fingerprint": expected_fixture_input_fingerprint,
        "calendar_fingerprint": EXPECTED_CALENDAR,
        "execution_sessions": list(sessions),
        "thresholds": deepcopy(thresholds),
        "decision_policy": deepcopy(DECISION_POLICY),
        "decision_policy_fingerprint": protocol_fingerprint(DECISION_POLICY),
        "capture_coverage": coverage,
        "primary_scenario": str(PRIMARY_COST_BPS),
        "scenarios": scenarios,
        "synthetic_rule_decision": decision,
        "synthetic_economic_assessment_complete": True,
        "economic_decision": "NOT_EVALUABLE_OPERATIONALLY",
        "economic_assessment_complete": False,
        "regulatory_fee_schedule_resolved": False,
        "empirical_execution_costs_verified": False,
        "limitations": [
            "SYNTHETIC_FIXTURE_ONLY",
            "NO_SIMULTANEOUS_CONFIDENCE_INTERVAL_COVERAGE_CLAIM",
            "BOOTSTRAP_CONDITIONAL_ON_COMPLETE_SYNTHETIC_VALUATIONS",
            "REGULATORY_FEES_UNRESOLVED",
            "EMPIRICAL_SLIPPAGE_UNCALIBRATED",
            "INDEPENDENT_EXTERNAL_TRUST_NOT_ESTABLISHED",
            "NO_EMPIRICAL_PROFITABILITY_OR_OPERATIONAL_ACCEPTANCE",
        ],
        **_flags(),
    }
    report["report_fingerprint"] = protocol_fingerprint(report)
    return report
