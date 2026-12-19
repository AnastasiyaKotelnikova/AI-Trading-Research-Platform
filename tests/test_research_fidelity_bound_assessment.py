"""O6-E fee-aware adapter tests. Replay and benchmark preparation are stubbed.

The real bound result producer, fixed scheduler, cost scenarios, market
references, random ensemble, anchors and economic adapter remain in use.
No persistent capture or provider access.
"""

from copy import deepcopy

import pytest

from app import research_fidelity_bound_execution as producer
from app.research_fidelity_bound_economic_assessment import assess_bound_execution
from app.research_fidelity_execution_costs import sell_assessment
from app.research_fidelity_configuration import verify_fee_configuration
from app.research_fidelity_fixed_evaluation import market_reference as fee_market_reference
from app.research_benchmark_sensitivity import market_reference as legacy_market_reference, scenario_costs as legacy_costs
from app.research_fidelity_execution_costs import scenario_costs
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
FEE_ANCHOR = "afc8c36b7c8c56ecfe035b3d638cd6fd28cb1e02129f9179d30f45493afad76d"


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
            expected_fee_configuration_fingerprint=FEE_ANCHOR,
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
        expected_fee_configuration_fingerprint=FEE_ANCHOR,
        expected_fixture_input_fingerprint=inputs,
        fixture_mode=fixture,
    )


@pytest.fixture(scope="module")
def report(execution):
    return assess(execution)


def resign(record, field):
    record.pop(field, None)
    record[field] = protocol_fingerprint(record)


def test_fee_configuration_bound():
    record = verify_fee_configuration(FEE_ANCHOR, fixture_mode=True)
    assert record["parent_binding_fingerprint"] == producer.EXPECTED_BINDING
    assert record["fee_policy"]["separate_sec_or_finra_fees"] is False
    with pytest.raises(ValueError):
        verify_fee_configuration("f" * 64, fixture_mode=True)
    with pytest.raises(PermissionError):
        verify_fee_configuration(FEE_ANCHOR)


@pytest.mark.parametrize("bps", [5, 10, 25, 50])
@pytest.mark.parametrize("symbol", ["SPY", "QQQ"])
def test_passive_fee_against_accepted_zero_fee(bps, symbol):
    sessions = ("2027-01-04", "2027-01-05")
    kw = dict(symbol=symbol, sessions=sessions,
              prices=dict(zip(sessions, (100, 110))), starting_capital=7000,
              price_basis=PRICE_BASIS, action_status=ACTION_STATUS, fixture_mode=True)
    old = legacy_market_reference(costs=legacy_costs(bps), **kw)
    new = fee_market_reference(costs=scenario_costs(bps), **kw)
    fee = float(sell_assessment(new["exit_executed_notional"]))
    assert fee > 0
    assert new["equity_curve"][0] == old["equity_curve"][0]
    assert new["entry_fill"]["shares"] == old["entry_fill"]["shares"]
    assert new["final_equity"] == pytest.approx(old["final_equity"] - fee)
    assert new["transaction_costs"] == pytest.approx(old["transaction_costs"] + fee)


@pytest.mark.parametrize("bps", ["5", "10", "25", "50"])
def test_integrated_scenario(execution, report, bps):
    source, _ = execution
    scenario = source["scenarios"][bps]
    assessed = report["scenarios"][bps]
    assert len(assessed["daily_returns"]["MOMENTUM"]) == 120
    assert assessed["uncertainty"]["replications_requested"] == 10000
    assert assessed["random_ensemble"]["seed_count"] == 20
    assert all(member["sell_side_assessment_usd"] > 0
               for member in scenario["random_ensemble"]["members"])
    for name, engine in scenario["executions"].items():
        trades = engine["completed"]
        assert trades and not engine["open_positions"]
        expected_fee = sum(float(sell_assessment(t["exit_executed_notional"])) for t in trades)
        for trade in trades:
            assert trade["entry_sell_side_assessment"] == trade["entry_commission"] == trade["exit_commission"] == 0
            assert trade["total_sell_side_assessment"] > 0
            assert trade["sale_cash_flow"] == pytest.approx(float(trade["exit_executed_notional"]) - trade["exit_sell_side_assessment"])
            assert trade["profit_loss"] == pytest.approx(trade["sale_cash_flow"] - trade["invested_cash"])
            assert trade["total_cost"] == pytest.approx(trade["total_slippage"] + trade["exit_sell_side_assessment"])
        assert assessed["portfolios"][name]["sell_side_assessment_usd"] == pytest.approx(expected_fee)
        decisions = [d for d in engine["capital_protection_decisions"]
                     if "actual_modeled_stop_risk" in d]
        assert decisions
        for decision in decisions:
            fee = float(sell_assessment(decision["modeled_stop_executed_notional"]))
            assert fee > 0
            assert decision["modeled_stop_sell_side_assessment"] == pytest.approx(fee)
            assert decision["modeled_stop_sale_cash_flow"] == pytest.approx(float(decision["modeled_stop_executed_notional"]) - fee)
            assert decision["actual_modeled_stop_risk"] == pytest.approx(decision["actual_entry_cash_debit"] - decision["modeled_stop_sale_cash_flow"])
            assert decision["actual_modeled_stop_risk"] <= decision["modeled_stop_risk"] + 1e-7
    for name in ("SPY", "QQQ"):
        assert assessed["portfolios"][name]["sell_side_assessment_usd"] > 0
    cash = assessed["portfolios"]["CASH"]
    assert cash["sell_side_assessment_usd"] == cash["transaction_costs_usd"] == cash["net_return_pct"] == 0


def test_binding_and_report_stay_synthetic(execution, report):
    source, _ = execution
    assert source["manifest"]["fee_configuration_fingerprint"] == FEE_ANCHOR
    assert report["fee_configuration_fingerprint"] == FEE_ANCHOR
    assert source["manifest"]["binding_fingerprint"] == producer.EXPECTED_BINDING
    assert report["status"] == "SYNTHETIC_FIDELITY_BOUND_ECONOMIC_ASSESSMENT_COMPLETE"
    assert len(report["execution_sessions"]) == 120
    assert report["primary_scenario"] == "10"
    assert all(report[field] is False for field in AUTHORIZATION_FIELDS)
    assert not report["regulatory_fee_schedule_resolved"]
    assert not report["empirical_execution_costs_verified"]
    assert not report["economic_assessment_complete"]
    assert not report["observation_clock_started"]
    capital = report["scenarios"]["10"]["portfolios"]["MOMENTUM"]
    assert capital["dividend_entitlement_usd"] > 0
    assert report["capture_coverage"]["final_captured"] == 114
    unsigned = deepcopy(report)
    assert unsigned.pop("report_fingerprint") == protocol_fingerprint(unsigned)
    print("\nFee configuration:", FEE_ANCHOR)
    print("Fee-aware synthetic report:", report["report_fingerprint"])
    print("Synthetic rule decision:", report["synthetic_rule_decision"])


@pytest.mark.parametrize("mutation", ["fee", "purchase", "proceeds", "stop", "policy", "legacy_status"])
def test_rehashed_fee_tampering_rejected(execution, mutation):
    source, _ = execution
    result = deepcopy(source)
    scenario = result["scenarios"]["10"]
    trade = scenario["executions"]["MOMENTUM"]["completed"][0]
    if mutation == "fee":
        trade["exit_sell_side_assessment"] += 0.01
    elif mutation == "purchase":
        trade["entry_sell_side_assessment"] = 0.01
    elif mutation == "proceeds":
        trade["sale_cash_flow"] += 0.01
    elif mutation == "stop":
        decision = next(d for d in scenario["executions"]["MOMENTUM"]["capital_protection_decisions"]
                        if "actual_modeled_stop_risk" in d)
        decision["modeled_stop_sell_side_assessment"] += 0.01
    elif mutation == "policy":
        result["manifest"]["fee_policy"]["separate_sec_or_finra_fees"] = True
        result["manifest_fingerprint"] = protocol_fingerprint(result["manifest"])
    else:
        result["status"] = "SYNTHETIC_BOUND_EXECUTION_COMPLETE"
    resign(scenario, "scenario_fingerprint")
    resign(result, "result_fingerprint")
    with pytest.raises(ValueError):
        assess(execution, result=result, expected=result["result_fingerprint"])


@pytest.mark.parametrize("high,low,expected", [
    (101, 99, "FORCED_FINAL_EXIT"),
    (101, 94, "STOP"),
    (111, 99, "TARGET"),
    (111, 94, "AMBIGUOUS_STOP_FIRST"),
])
def test_fee_on_every_fixed_exit_branch(high, low, expected):
    from app.research_configuration_binding import load_configuration_records, EXPECTED_CALENDAR
    from app.research_fidelity_fixed_evaluation import run_fixed_evaluation_portfolio
    records = load_configuration_records(fixture_mode=True)
    plan = records["O6-D"]["verified_synthetic_calendar"]
    sessions = plan["sessions"]
    item = Candidate("A", sessions[-3], 1)
    bars = {("A", session): Bar(session, 100, 100, 100, 100) for session in sessions}
    bars["A", sessions[-1]] = Bar(sessions[-1], 100, high, low, 100)
    result = run_fixed_evaluation_portfolio(
        plan=plan, expected_calendar_fingerprint=EXPECTED_CALENDAR,
        candidates=[item], bars=bars, captured_sessions=sessions,
        missing_reasons={}, candidate_sectors={"A": "Technology"},
        approved_candidates={("A", item.signal_date): True},
        price_basis=PRICE_BASIS, corporate_action_status=ACTION_STATUS,
        slippage_bps=10, fixture_mode=True,
    )
    engine = result["engine_result"]
    assert engine["status"] == "COMPLETE"
    assert not engine["open_positions"]
    trade, = engine["completed"]
    assert trade["outcome"] == expected
    assert trade["exit_date"] == sessions[-1]
    assert trade["exit_sell_side_assessment"] == float(sell_assessment(trade["exit_executed_notional"]))
    assert trade["exit_sell_side_assessment"] > 0
    assert trade["entry_sell_side_assessment"] == 0
    if expected == "TARGET":
        assert trade["exit_price"] >= 110
    assert trade["profit_loss"] == pytest.approx(engine["final_equity"] - 7000)
