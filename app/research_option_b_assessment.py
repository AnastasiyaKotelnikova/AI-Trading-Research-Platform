"""Option B assessment using the approved synthetic Fidelity scenario checks."""
from copy import deepcopy
from app.research_option_b_execution import (
    EXPECTED_BINDING, EXPECTED_CALENDAR, EXPECTED_SNAPSHOT, FEE,
    VERSION, _require_anchors, build, calendar,
)
from app.research_configuration_binding import _flags, load_configuration_records
from app.research_fidelity_bound_economic_assessment import (
    _scenario, _check, _digest, _decision, SCOPE, PRIMARY_ENDPOINTS,
    DECISION_POLICY, RESEARCH_POLICY_THRESHOLDS, COST_SCENARIOS,
    RANDOM_SEEDS, PRIMARY_COST_BPS, _number, capture_coverage,
    protocol_fingerprint, verify_fee_configuration,
)


def assess_bound_execution(
    *, expected_history_fingerprint, execution_result, expected_result_fingerprint,
    expected_head_fingerprint, expected_fixture_input_fingerprint,
    expected_fee_configuration_fingerprint,
    fixture_mode=False,
):
    """Assess an already completed synthetic result; never execute or replay."""
    if fixture_mode is not True:
        raise PermissionError("Synthetic bound economic assessment required")
    _check(expected_fee_configuration_fingerprint == FEE, "Fee policy mismatch")
    _check(type(expected_history_fingerprint) is str and len(expected_history_fingerprint) == 64
           and all(c in "0123456789abcdef" for c in expected_history_fingerprint),
           "History anchor required")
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
    _check(result["status"] == "SYNTHETIC_OPTION_B_FIDELITY_EXECUTION_COMPLETE"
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
    _check(manifest["version"] == VERSION
           and manifest["history_fingerprint"] == expected_history_fingerprint
           and manifest["independent_evidence_verified"] is False
           and manifest["scope"] == SCOPE
           and manifest["binding_fingerprint"] == EXPECTED_BINDING
           and manifest["snapshot_fingerprint"] == EXPECTED_SNAPSHOT
           and manifest["head_fingerprint"] == expected_head_fingerprint
           and manifest["fixture_input_fingerprint"] == expected_fixture_input_fingerprint
           and manifest["calendar_fingerprint"] == EXPECTED_CALENDAR,
           "Execution provenance mismatch")

    binding = build(fixture_mode=True)
    _check(binding["binding_fingerprint"] == EXPECTED_BINDING
           and binding["manifest"]["snapshot"] == EXPECTED_SNAPSHOT,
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
        calendar(fixture_mode=True), EXPECTED_CALENDAR,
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
        "version": VERSION,
        "history_fingerprint": expected_history_fingerprint,
        "replay_fingerprint": manifest["replay_fingerprint"],
        "independent_evidence_verified": False,
        "economic_acceptance": False,
        "status": "SYNTHETIC_OPTION_B_FIDELITY_ECONOMIC_ASSESSMENT_COMPLETE",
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
