"""O6-E economic adapter tests. Replay and benchmark preparation are stubbed.

The real bound result producer, fixed scheduler, cost scenarios, market
references, random ensemble, anchors and economic adapter remain in use.
No persistent capture or provider access.
"""

from copy import deepcopy

import pytest

from app import research_bound_execution as producer
from app.research_bound_economic_assessment import (
    DECISION_POLICY, PRIMARY_ENDPOINTS, _decision, assess_bound_execution,
)
from app.research_benchmark_sensitivity import (
    fixture_input_fingerprint, rerank_random_candidates,
)
from app.research_configuration_binding import build_configuration_binding
from app.research_corporate_actions import CorporateAction
from app.research_fixed_evaluation import ACTION_STATUS, PRICE_BASIS
from app.research_portfolio_scheduler import Candidate
from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS, protocol_fingerprint,
)
from app.research_trade_execution import Bar

HEAD = "a" * 64


@pytest.fixture(scope="module")
def execution():
    binding = build_configuration_binding(fixture_mode=True)
    sessions = binding["manifest"]["evaluation_sessions"]
    missing = set(sessions[10:13]) | set(sessions[70:73])
    bars = {}
    records = []
    random_records = []
    manifests = []
    actions = (
        CorporateAction("SYNTH-DIV-1", "B", "CASH_DIVIDEND",
                        sessions[3], "0.50", sessions[5], True),
        CorporateAction("SYNTH-DIV-2", "B", "CASH_DIVIDEND",
                        sessions[4], "0.25", "2027-07-01", True),
    )
    for index, session in enumerate(sessions):
        low, high = (94, 101) if index % 4 == 0 else (99, 111)
        bars["A", session] = Bar(session, 100, high, low, 100)
        bars["B", session] = Bar(session, 100, 100, 100, 100)
        status = "MISSING" if session in missing else "CAPTURED"
        items = [] if session in missing else [
            {"symbol": "A", "rank": 1, "approved": True},
            {"symbol": "B", "rank": 2, "approved": True},
        ]
        record = {
            "session": session, "status": status,
            "missing_reason": "SYNTHETIC_MISSING" if session in missing else None,
            "candidates": items,
            "corporate_action_status": (
                "FIXTURE_ACTIONS_RECORDED"
                if session in {action.effective_date for action in actions}
                else "FIXTURE_NO_ACTIONS_DECLARED"
            ),
        }
        records.append({"payload": record})
        ranked = rerank_random_candidates(
            tuple(Candidate(i["symbol"], session, i["rank"]) for i in items), 42)
        random_records.append({"payload": {
            **record,
            "candidates": [
                {"symbol": i.symbol, "rank": i.rank, "approved": True}
                for i in ranked
            ],
        }})
        manifests.append({
            "session": session, "status": status,
            "common_pool": [{"symbol": symbol, "raw_close": 100}
                            for symbol in ("A", "B")],
        })
    prepared = {
        "random_seed": 42,
        "chains": {"LIQUIDITY_RANKING": records, "RANDOM_SELECTION": random_records},
        "common_symbols": {"A", "B"}, "session_manifests": manifests,
        "sectors": {"A": "TECHNOLOGY", "B": "HEALTHCARE"},
        "heads": {"LIQUIDITY_RANKING": "b" * 64, "RANDOM_SELECTION": "c" * 64},
    }
    replay = {"records": records, "replay_fingerprint": "d" * 64}
    params = {
        "bars": bars,
        "market_prices": {
            name: {session: 100.0 for session in sessions}
            for name in ("SPY", "QQQ")
        },
        "market_actions": (),
        "market_action_status": ACTION_STATUS,
        "price_basis": PRICE_BASIS,
        "market_price_basis": PRICE_BASIS,
        "corporate_actions": actions,
        "fixture_mode": True,
    }
    inputs = fixture_input_fingerprint(**params)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(producer, "replay_bound_evidence", lambda **kw: {
            "complete_session_inventory": True, "replay": replay, "binding": binding,
        })
        patch.setattr(producer, "_prepare_benchmarks", lambda value: prepared)
        result = producer.run_bound_execution(
            capture_path=None,
            expected_binding_fingerprint=producer.EXPECTED_BINDING,
            expected_snapshot_fingerprint=producer.EXPECTED_SNAPSHOT,
            expected_head_fingerprint=HEAD,
            expected_fixture_input_fingerprint=inputs,
            **params,
        )
    return result, inputs


def assess(execution, *, result=None, expected=None, head=HEAD, fixture=True):
    original, inputs = execution
    result = original if result is None else result
    return assess_bound_execution(
        execution_result=result,
        expected_result_fingerprint=(
            original["result_fingerprint"] if expected is None else expected
        ),
        expected_head_fingerprint=head,
        expected_fixture_input_fingerprint=inputs,
        fixture_mode=fixture,
    )


@pytest.fixture(scope="module")
def report(execution):
    return assess(execution)


def resign(record, field):
    record.pop(field, None)
    record[field] = protocol_fingerprint(record)


def test_integrated_report(execution, report):
    original, _ = execution
    assert report["source_execution_fingerprint"] == original["result_fingerprint"]
    assert report["status"] == "SYNTHETIC_BOUND_ECONOMIC_ASSESSMENT_COMPLETE"
    assert report["synthetic_economic_assessment_complete"] is True
    assert report["primary_scenario"] == "10"
    assert set(report["scenarios"]) == {"5", "10", "25", "50"}
    assert len(report["execution_sessions"]) == 120
    for key, scenario in report["scenarios"].items():
        assert scenario["decision_role"] == ("PRIMARY" if key == "10" else "DESCRIPTIVE")
        assert len(scenario["daily_returns"]) == 6
        assert all(len(values) == 120 for values in scenario["daily_returns"].values())
        assert scenario["uncertainty"]["replications_requested"] == 10000
        assert scenario["uncertainty"]["primary_block_length"] == 10
        assert scenario["random_ensemble"]["seed_count"] == 20
        assert scenario["random_ensemble"] == original["scenarios"][key]["random_ensemble"]
        assert scenario["interim_acceptance"] is False
        assert scenario["portfolios"]["CASH"]["net_return_pct"] == 0
    assert report["synthetic_rule_decision"] in (
        "FAIL", "INSUFFICIENT_EVIDENCE", "SYNTHETIC_DECISION_RULES_MET")
    print("\nFixed sessions: 120; cost scenarios: 4; random seeds: 20 each")
    print("Synthetic decision:", report["synthetic_rule_decision"])
    print("Report fingerprint:", report["report_fingerprint"])


def test_missing_capture_preserved(report):
    coverage = report["capture_coverage"]
    assert coverage["interim_captured"] == 57
    assert coverage["final_captured"] == 114
    assert len(coverage["missing_sessions"]) == 6
    assert coverage["interim_coverage_met"] and coverage["final_coverage_met"]
    assert report["scenarios"]["10"]["normalized_metrics"]["data_coverage"] == 0.95


def test_dividends_reconciled(execution, report):
    engine = execution[0]["scenarios"]["10"]["executions"]["MOMENTUM"]
    metrics = report["scenarios"]["10"]["portfolios"]["MOMENTUM"]
    assert engine["dividend_cash_received"] > 0
    assert engine["dividend_receivable"] > 0
    assert metrics["dividend_entitlement_usd"] == pytest.approx(
        engine["dividend_cash_received"] + engine["dividend_receivable"])
    assert metrics["net_profit_loss_usd"] == pytest.approx(
        sum(t["profit_loss"] for t in engine["completed"])
        + metrics["dividend_entitlement_usd"])
    assert metrics["gross_profit_usd"] - metrics["gross_loss_usd"] == pytest.approx(
        metrics["net_profit_loss_usd"])


def test_fingerprint_and_determinism(execution, report):
    unsigned = deepcopy(report)
    digest = unsigned.pop("report_fingerprint")
    assert protocol_fingerprint(unsigned) == digest
    assert protocol_fingerprint(DECISION_POLICY) == report["decision_policy_fingerprint"]
    before = deepcopy(execution)
    assert assess(execution) == report
    assert execution == before


def test_no_authorization(report):
    assert all(report[field] is False for field in AUTHORIZATION_FIELDS)
    assert all(value is False for value in report["authorization_gates"].values())
    assert report["observation_clock_started"] is False
    assert report["formal_experiment_approved"] is False
    assert report["economic_assessment_complete"] is False
    assert report["economic_decision"] == "NOT_EVALUABLE_OPERATIONALLY"


def test_fixture_required(execution):
    with pytest.raises(PermissionError):
        assess(execution, fixture=False)


@pytest.mark.parametrize("expected", ["", "f" * 64])
def test_wrong_result_anchor(execution, expected):
    with pytest.raises(ValueError):
        assess(execution, expected=expected)


def test_wrong_head(execution):
    with pytest.raises(ValueError, match="provenance"):
        assess(execution, head="e" * 64)


@pytest.mark.parametrize("mutation", [
    "scope", "authorization", "window", "coverage", "curve",
    "cost", "seed", "return", "missing_signal", "dividend",
])
def test_rehashed_invalid_result_rejected(execution, mutation):
    result = deepcopy(execution[0])
    scenario = result["scenarios"]["10"]
    engine = scenario["executions"]["MOMENTUM"]
    if mutation == "scope":
        result["scope"] = "OPERATIONAL"
    elif mutation == "authorization":
        result["economic_acceptance"] = True
    elif mutation == "window":
        result["manifest"]["execution_sessions"].pop()
        result["manifest_fingerprint"] = protocol_fingerprint(result["manifest"])
    elif mutation == "coverage":
        result["capture_coverage"]["final_captured"] = 120
    elif mutation == "curve":
        scenario["equity_curves"]["SPY"].pop()
    elif mutation == "cost":
        scenario["slippage_bps_per_side"] = 5
    elif mutation == "seed":
        scenario["random_ensemble"]["primary_seed"] = 43
    elif mutation == "return":
        scenario["portfolio_returns_pct"]["MOMENTUM"] += 1
    elif mutation == "missing_signal":
        engine["completed"][0]["signal_date"] = next(
            iter(result["manifest"]["missing_sessions"]))
    elif mutation == "dividend":
        engine["dividend_receivable"] += 1
    resign(scenario, "scenario_fingerprint")
    resign(result, "result_fingerprint")
    with pytest.raises(ValueError):
        assess(execution, result=result, expected=result["result_fingerprint"])


@pytest.mark.parametrize("numerical,statistical,interim,final,n,expected", [
    ("NUMERICAL_THRESHOLDS_MET", "PASS", True, True, 120, "SYNTHETIC_DECISION_RULES_MET"),
    ("FAIL", "PASS", True, True, 120, "FAIL"),
    ("NUMERICAL_THRESHOLDS_MET", "FAIL", True, True, 120, "FAIL"),
    ("NUMERICAL_THRESHOLDS_MET", "PASS", False, True, 120, "FAIL"),
    ("NUMERICAL_THRESHOLDS_MET", "PASS", True, False, 120, "FAIL"),
    ("INSUFFICIENT_EVIDENCE", "PASS", True, True, 120, "INSUFFICIENT_EVIDENCE"),
    ("NUMERICAL_THRESHOLDS_MET", "UNAVAILABLE", True, True, 120, "INSUFFICIENT_EVIDENCE"),
    ("NUMERICAL_THRESHOLDS_MET", "PASS", True, True, 60, "INSUFFICIENT_EVIDENCE"),
    ("FAIL", "UNAVAILABLE", True, True, 120, "FAIL"),
])
def test_decision_semantics(numerical, statistical, interim, final, n, expected):
    uncertainty = {
        "primary_positive_lower_bound_checks": {
            name: {"status": "PASS"} for name in PRIMARY_ENDPOINTS
        },
        "status": "SYNTHETIC_BOOTSTRAP_COMPLETE",
        "session_count": n,
    }
    uncertainty["primary_positive_lower_bound_checks"]["MOMENTUM_MINUS_QQQ"][
        "status"] = statistical
    assert _decision({"status": numerical}, uncertainty, {
        "interim_coverage_met": interim, "final_coverage_met": final,
    }) == expected


def test_actual_primary_bootstrap_thresholds():
    from app.research_economic_integration import PORTFOLIOS, moving_block_uncertainty
    daily = {name: [0.0] * 120 for name in PORTFOLIOS}
    daily["MOMENTUM"] = [0.001] * 120
    positive = moving_block_uncertainty(daily, fixture_mode=True)
    assert positive["primary_positive_lower_bounds_met"] is True
    daily["QQQ"] = [0.001] * 120
    equal = moving_block_uncertainty(daily, fixture_mode=True)
    checks = equal["primary_positive_lower_bound_checks"]
    assert checks["MOMENTUM_MINUS_QQQ"]["lower_bound"] == 0.0
    assert checks["MOMENTUM_MINUS_QQQ"]["status"] == "FAIL"
    assert equal["primary_positive_lower_bounds_met"] is False


def test_primary_scenario_is_only_decision_source(report):
    primary = report["scenarios"]["10"]
    assert report["synthetic_rule_decision"] == _decision(
        primary["numerical_assessment"],
        primary["uncertainty"],
        report["capture_coverage"],
    )
    assert all(report["scenarios"][name]["decision_role"] == "DESCRIPTIVE"
               for name in ("5", "25", "50"))
