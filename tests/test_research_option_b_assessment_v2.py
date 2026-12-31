"""Economic adapter acceptance. Synthetic upstream inputs, native assessment."""
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import pytest

from app import research_option_b_execution_v2 as producer
from app import research_option_b_assessment_v2 as assessment
from app.research_independent_calendar_v1 import build_candidate, fingerprint
from app.research_independent_calendar_binding_v1 import build_binding
from app.research_independent_calendar_consumers_v1 import build_consumers
from app.research_option_b_binding_v2 import build
from app.research_fidelity_fixed_evaluation import run_fixed_evaluation_portfolio
from app.research_trade_execution import Bar

ROOT = Path(__file__).resolve().parents[1]
fp = assessment.protocol_fingerprint


def chain():
    c = build_candidate(start="2027-01-04", end="2029-11-29",
                        o8_start="2028-01-04", fixture_mode=True)
    cp = fingerprint(c)
    b = build_binding(c, cp, root=ROOT, fixture_mode=True)
    bp = fingerprint(b)
    r = build_consumers(c, cp, b, bp, root=ROOT, fixture_mode=True)
    rp = fingerprint(r)
    result = build(c, cp, b, bp, r, rp, root=ROOT, fixture_mode=True)
    return dict(binding_result=result, candidate=c, candidate_pin=cp, binding=b,
                binding_pin=bp, consumers=r, consumers_pin=rp, root=ROOT,
                expected_binding_fingerprint=result["binding_fingerprint"],
                expected_snapshot_fingerprint=result["snapshot"]["snapshot_fingerprint"],
                expected_calendar_fingerprint=r["option_b_candidate_calendar"]["calendar_fingerprint"])


def fixed(**kw):
    """Use the actual fixed engine without repeated upstream history reconstruction."""
    ctx = kw["context"]
    return run_fixed_evaluation_portfolio(
        plan=ctx["consumers"]["option_b_candidate_calendar"],
        expected_calendar_fingerprint=ctx["expected_calendar_fingerprint"],
        candidates=kw["candidates"], bars=kw["bars"], captured_sessions=kw["captured"],
        missing_reasons=kw["missing"], candidate_sectors=kw["sectors"],
        approved_candidates={(c.symbol, c.signal_date): True for c in kw["candidates"]},
        corporate_actions=kw["actions"], corporate_action_status=producer.ACTION_STATUS,
        price_basis=producer.PRICE_BASIS, slippage_bps=kw["bps"], fixture_mode=True)


@pytest.fixture(scope="module")
def inputs():
    args = chain()
    sessions = args["candidate"]["o7_evaluation"]
    captured = [sessions[0], sessions[-3]]
    missing = {d: "FIXTURE_GAP" for d in sessions if d not in captured}
    records = []
    manifests = []
    bars = {}
    for i, d in enumerate(sessions):
        price = round(55 + 0.1*i, 2)
        bars["A", d] = Bar(d, price, price, price, price)
        status = "CAPTURED" if d in captured else "MISSING"
        records.append(dict(payload=dict(session=d, status=status, missing_reason=missing.get(d),
            corporate_action_status="FIXTURE_NO_ACTIONS_DECLARED" if d in captured else "UNKNOWN",
            candidates=[dict(symbol="A", rank=1, approved=True)] if d in captured else [])))
        manifests.append(dict(session=d, status=status, common_pool=[dict(symbol="A", raw_close=price)]))
    prepared = dict(random_seed=42, common_symbols={"A"}, sectors={"A": "TECHNOLOGY"},
                    session_manifests=manifests, heads={},
                    chains=dict(LIQUIDITY_RANKING=records, RANDOM_SELECTION=records))
    params = dict(bars=bars, market_prices={s: {d: 100.0 for d in sessions} for s in ("SPY", "QQQ")},
                  market_actions=(), market_action_status=producer.ACTION_STATUS,
                  price_basis=producer.PRICE_BASIS, market_price_basis=producer.PRICE_BASIS)
    args.update(expected_head_fingerprint="a"*64, expected_history_fingerprint=fp({}),
                expected_fee_configuration_fingerprint=producer.FEE, fixture_mode=True,
                expected_fixture_input_fingerprint=producer.fixture_input_fingerprint(**params, fixture_mode=True))
    replay = dict(records=records, replay_fingerprint="b"*64)
    ev = dict(version="Q2_OPTION_B_EVIDENCE_V2", binding=args["expected_binding_fingerprint"],
              calendar=args["expected_calendar_fingerprint"], snapshot=args["expected_snapshot_fingerprint"],
              head=args["expected_head_fingerprint"], replay=replay["replay_fingerprint"],
              captured=captured, missing=missing, synthetic_only=True,
              historical_eligibility_verified=False, execution_integrated=False,
              operational_authorization=False, observation_clock_started=False, trading_authorized=False)
    with (patch.object(producer, "bind_evidence", return_value=dict(replay=replay, evidence_fingerprint=fp(ev))),
          patch.object(producer, "review_security_history", return_value=dict(history_fingerprint="c"*64)),
          patch.object(producer, "_project", return_value=({}, {})),
          patch.object(producer, "_prepare_benchmarks", return_value=prepared),
          patch.object(producer, "_execute", new=fixed)):
        result = producer.run_bound_execution(**args, **params, declarations={}, capture_path=None)
    return dict(**args, execution_result=result, expected_result_fingerprint=result["result_fingerprint"],
                expected_evidence_fingerprint=fp(ev), expected_security_history_fingerprint="c"*64,
                expected_projected_history_fingerprint=fp({}))


def test_assessment(inputs):
    report = assessment.assess_bound_execution(**inputs)
    assert report["synthetic_rule_decision"] == "FAIL"
    assert report["economic_decision"] == "NOT_EVALUABLE_OPERATIONALLY"
    assert report["capture_coverage"]["final_captured"] == 2
    assert report["source_execution_fingerprint"] == inputs["expected_result_fingerprint"]
    assert report["execution_sessions"] == inputs["candidate"]["o7_evaluation"]
    for field in ("economic_acceptance", "operational_authorization", "observation_clock_started",
                  "shared_warmup_qualified", "actual_historical_eligibility_verified"):
        assert report[field] is False
    assert set(report["scenarios"]) == {"5", "10", "25", "50"}
    for key, item in report["scenarios"].items():
        assert item["decision_role"] == ("PRIMARY" if key == "10" else "DESCRIPTIVE")
        assert item["uncertainty"]["replications_requested"] == 10000
        assert len(item["portfolios"]) == 6
    assert report.pop("report_fingerprint") == fp(report)


@pytest.mark.parametrize("key", ["binding", "snapshot", "calendar", "head", "history", "result",
                                 "fixture_input", "security_history", "projected_history", "evidence",
                                 "fee_configuration"])
def test_anchor(inputs, key):
    with pytest.raises(ValueError):
        assessment.assess_bound_execution(**(inputs | {"expected_"+key+"_fingerprint": "0"*64}))


@pytest.mark.parametrize("field,message", [
    ("operational_authorization", "Authorization mismatch"),
    ("coverage_requirements_met", "Capture coverage mismatch"),
    ("shared_warmup_qualified", "history or evidence mismatch"),
    ("replay_fingerprint", "Evidence reconstruction mismatch"),
    ("scenario", "scenario_fingerprint mismatch")])
def test_rehashed(inputs, field, message):
    result = deepcopy(inputs["execution_result"])
    if field == "scenario":
        result["scenarios"]["5"]["portfolio_returns_pct"]["CASH"] = 1
    elif field in result:
        result[field] = True
    else:
        result["manifest"][field] = "0"*64 if field == "replay_fingerprint" else True
        result["manifest_fingerprint"] = fp(result["manifest"])
    del result["result_fingerprint"]
    result["result_fingerprint"] = fp(result)
    with pytest.raises(ValueError, match=message):
        assessment.assess_bound_execution(**(inputs | dict(execution_result=result,
            expected_result_fingerprint=result["result_fingerprint"])))


def test_fixture_gate(inputs):
    with pytest.raises(PermissionError):
        assessment.assess_bound_execution(**(inputs | dict(fixture_mode=False)))


def test_coverage_veto():
    uncertainty = dict(primary_positive_lower_bound_checks={
        key: dict(status="PASS") for key in assessment.PRIMARY_ENDPOINTS},
        status="SYNTHETIC_BOOTSTRAP_COMPLETE", session_count=120)
    for interim, final in [(False, True), (True, False)]:
        assert assessment._decision(dict(status="NUMERICAL_THRESHOLDS_MET"), uncertainty,
            dict(interim_coverage_met=interim, final_coverage_met=final)) == "FAIL"
