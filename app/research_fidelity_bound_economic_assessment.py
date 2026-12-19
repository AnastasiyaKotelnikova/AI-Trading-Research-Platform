"""O6-E: fee-aware economic assessment of anchored synthetic execution.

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
    RANDOM_SEEDS,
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

from app.research_bound_economic_assessment import (
    SCOPE, PRIMARY_ENDPOINTS, DECISION_POLICY,
    _check, _same_number, _digest, _trade_metrics, _decision,
)
from app.research_fidelity_execution_costs import scenario_costs, sell_assessment
from app.research_execution_costs import decimal_value
from app.research_fidelity_configuration import verify_fee_configuration

def _serialized_number(value):
    return float(decimal_value(value))


def _validate_engine_fees(engine):
    _check(engine["execution_cost_mode"] == "FIDELITY_PROVISIONAL_SELL_ASSESSMENT",
           "Unexpected execution cost mode")
    fees = []
    for trade in engine["completed"]:
        expected = sell_assessment(trade["exit_executed_notional"])
        _same_number(_serialized_number(trade["exit_executed_notional"]),
                     _number(trade["exit_price"]) * trade["shares"],
                     "Executed sale notional mismatch")
        _check(_number(trade["entry_sell_side_assessment"]) == 0
               and _number(trade["entry_commission"]) == 0
               and _number(trade["exit_commission"]) == 0
               and _number(trade["total_commission"]) == 0,
               "Unexpected purchase charge or commission")
        for field in ("exit_sell_side_assessment", "total_sell_side_assessment",
                      "exit_cost"):
            _same_number(trade[field], float(expected), "Sell assessment mismatch")
        _same_number(trade["sale_cash_flow"],
                     _serialized_number(trade["exit_executed_notional"]) - float(expected),
                     "Sale proceeds mismatch")
        _same_number(trade["profit_loss"],
                     _number(trade["sale_cash_flow"]) - _number(trade["invested_cash"]),
                     "Net trade profit mismatch")
        _same_number(trade["total_cost"], _number(trade["total_slippage"]) + float(expected),
                     "Transaction costs double counted or missing")
        fees.append(float(expected))
    checked = set()
    for decision in engine["capital_protection_decisions"]:
        if "actual_modeled_stop_risk" not in decision:
            continue
        checked.add((decision["symbol"], decision["signal_date"], decision["entry_date"]))
        fee = sell_assessment(decision["modeled_stop_executed_notional"])
        _same_number(decision["modeled_stop_sell_side_assessment"], float(fee),
                     "Modeled stop assessment mismatch")
        _same_number(decision["modeled_stop_sale_cash_flow"],
                     _serialized_number(decision["modeled_stop_executed_notional"]) - float(fee),
                     "Modeled stop proceeds mismatch")
        _same_number(decision["actual_modeled_stop_risk"],
                     _number(decision["actual_entry_cash_debit"]) -
                     _number(decision["modeled_stop_sale_cash_flow"]),
                     "Modeled stop risk mismatch")
        _check(decision["actual_modeled_stop_risk"] <= decision["modeled_stop_risk"] + 1e-7,
               "Modeled stop risk exceeds reservation")
    _check(all((trade["symbol"], trade["signal_date"], trade["entry_date"]) in checked
               for trade in engine["completed"]), "Missing fee-aware stop-risk decision")
    return fsum(fees)


def _validate_market_fees(reference):
    entry, exit = reference["entry_fill"], reference["exit_fill"]
    fee = sell_assessment(reference["exit_executed_notional"])
    _same_number(_serialized_number(exit["execution_notional"]),
                 _serialized_number(reference["exit_executed_notional"]),
                 "Market sell notional mismatch")
    _check(_serialized_number(entry["commission"]) == _serialized_number(exit["commission"]) == 0
           and _serialized_number(entry["sell_side_assessment"]) == 0,
           "Unexpected market commission or purchase fee")
    _same_number(_serialized_number(exit["sell_side_assessment"]), float(fee), "Market sell assessment mismatch")
    _same_number(reference["sell_side_assessment_usd"], float(fee), "Market fee total mismatch")
    _same_number(_serialized_number(exit["cash_flow"]), _serialized_number(exit["execution_notional"]) - float(fee),
                 "Market sale proceeds mismatch")
    _same_number(reference["final_equity"],
                 _number(reference["starting_capital"]) + _serialized_number(entry["cash_flow"])
                 + _serialized_number(exit["cash_flow"]) + _number(reference["dividend_cash_received"])
                 + _number(reference["dividend_receivable"]), "Market final cash reconciliation mismatch")
    _same_number(reference["transaction_costs"],
                 _serialized_number(entry["slippage_cost"]) + _serialized_number(exit["slippage_cost"]) + float(fee),
                 "Market transaction cost mismatch")
    return float(fee)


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
            assessment_total = _validate_engine_fees(engines[name])
            metrics[name] = _trade_metrics(
                engines[name], curve, performance, sessions, captured)
            metrics[name]["sell_side_assessment_usd"] = assessment_total
            costs = fsum(_number(t["total_cost"]) for t in engines[name]["completed"])
            if "transaction_costs_usd" in metrics[name]:
                _same_number(metrics[name]["transaction_costs_usd"], costs,
                             "Portfolio total cost mismatch")
            metrics[name]["transaction_costs_usd"] = costs
            _same_number(metrics[name]["net_profit_loss_usd"],
                         fsum(_number(t["profit_loss"]) for t in engines[name]["completed"])
                         + _number(metrics[name]["dividend_entitlement_usd"]),
                         "Portfolio net profit reconciliation mismatch")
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
            metrics[name]["sell_side_assessment_usd"] = (
                0.0 if name == "CASH" else _validate_market_fees(reference)
            )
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
    _check(all(_number(row["sell_side_assessment_usd"]) >= 0 for row in members),
           "Invalid ensemble fee total")
    _same_number(members[0]["sell_side_assessment_usd"],
                 metrics["RANDOM_SELECTION"]["sell_side_assessment_usd"],
                 "Primary random assessment mismatch")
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
    expected_fee_configuration_fingerprint,
    fixture_mode=False,
):
    """Assess an already completed synthetic result; never execute or replay."""
    if fixture_mode is not True:
        raise PermissionError("Synthetic bound economic assessment required")
    fee_configuration = verify_fee_configuration(
        expected_fee_configuration_fingerprint, fixture_mode=True
    )
    _require_anchors(EXPECTED_BINDING, EXPECTED_SNAPSHOT,
                     expected_head_fingerprint, expected_fixture_input_fingerprint)
    _check(type(expected_result_fingerprint) is str
           and len(expected_result_fingerprint) == 64
           and all(ch in "0123456789abcdef" for ch in expected_result_fingerprint),
           "Execution result anchor required")
    result = deepcopy(execution_result)
    _digest(result, "result_fingerprint", expected_result_fingerprint)
    _check(result["status"] == "SYNTHETIC_FIDELITY_BOUND_EXECUTION_COMPLETE"
           and result["provisional_sell_side_assessment_applied"] is True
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
    _check(manifest["fee_configuration_fingerprint"] == expected_fee_configuration_fingerprint
           and manifest["fee_policy"] == fee_configuration["fee_policy"],
           "Fee configuration provenance mismatch")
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
        "status": "SYNTHETIC_FIDELITY_BOUND_ECONOMIC_ASSESSMENT_COMPLETE",
        "scope": SCOPE,
        "fee_configuration_fingerprint": expected_fee_configuration_fingerprint,
        "fee_policy": fee_configuration["fee_policy"],
        "provisional_sell_side_assessment_applied": True,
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
            "FIDELITY_ASSESSMENT_PROXY_NOT_VERIFIED_ACTUAL_COSTS",
            "EMPIRICAL_SLIPPAGE_UNCALIBRATED",
            "INDEPENDENT_EXTERNAL_TRUST_NOT_ESTABLISHED",
            "NO_EMPIRICAL_PROFITABILITY_OR_OPERATIONAL_ACCEPTANCE",
        ],
        **_flags(),
    }
    report["report_fingerprint"] = protocol_fingerprint(report)
    return report
