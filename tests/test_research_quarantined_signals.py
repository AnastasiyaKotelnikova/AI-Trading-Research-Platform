"""Targeted pre-ranking quarantine acceptance."""

from copy import deepcopy

import pytest

from tests.test_research_acquisition_quarantine import acquisition

from app import research_quarantined_signals as gateway

from app.research_prospective_signals import (
    PRICE_BASIS,
    LIQUIDITY_BASIS,
)


def inputs(acquisition):
    return {
        "histories": {},
        "universe": {
            "as_of": "2027-01-04",
            "available_at": "2027-01-04T21:10:00+00:00",
            "symbols": ["AAA", "CCC"],
        },
        "signal_session": "2027-01-04",
        "decision_at": "2027-01-04T21:15:00+00:00",
        "price_basis": PRICE_BASIS,
        "liquidity_basis": LIQUIDITY_BASIS,
    }


def run(acquisition, bundle=None, signal_inputs=None, **kwargs):
    if bundle is None:
        bundle = acquisition.execute()

    options = {
        "acquisition_bundle": bundle,
        "expected_acquisition_fingerprint": bundle["report_fingerprint"],
        "signal_inputs": (
            inputs(acquisition)
            if signal_inputs is None
            else signal_inputs
        ),
        "fixture_mode": True,
    }

    options.update(kwargs)

    return gateway.generate_quarantined_signals(**options)


def test_quarantine_blocks_before_ranking(acquisition, monkeypatch):
    original = gateway._generate
    calls = []

    def inspected(value):
        calls.append(deepcopy(value))

        assert value["universe"]["symbols"] == []
        assert value["histories"] == {}

        return original(value)

    monkeypatch.setattr(gateway, "_generate", inspected)

    result = run(acquisition)["report"]

    assert len(calls) == 1
    assert result["candidates"] == []
    assert result["ranking_result"]["universe_count"] == 0
    assert result["eligible_count"] == 0


def test_original_universe_preserved(acquisition):
    result = run(acquisition)["report"]

    assert result["original_signal_inputs"]["universe"]["symbols"] == [
        "AAA", "CCC"
    ]

    assert result["universe_count"] == 2
    assert result["excluded_count"] == 2


def test_excluded_assessments_preserved(acquisition):
    result = run(acquisition)["report"]

    assert result["assessments"] == [
        {
            "symbol": symbol,
            "eligible": False,
            "reason": "CORPORATE_ACTION_QUARANTINE",
        }
        for symbol in ("AAA", "CCC")
    ]


def test_unacquired_security_excluded(acquisition):
    value = inputs(acquisition)
    value["universe"]["symbols"].append("XYZ")

    result = run(acquisition, signal_inputs=value)["report"]

    assert result["excluded_count"] == 3

    assert result["assessments"][-1] == {
        "symbol": "XYZ",
        "eligible": False,
        "reason": "NO_VERIFIED_ACQUISITION_ELIGIBILITY",
    }


def test_original_history_preserved(acquisition):
    value = inputs(acquisition)
    value["histories"]["AAA"] = [{"synthetic_evidence": "retained"}]

    result = run(acquisition, signal_inputs=value)["report"]

    assert result["original_signal_inputs"] == value
    assert result["ranking_result"]["candidates"] == []


def test_original_inputs_not_modified(acquisition):
    value = inputs(acquisition)
    original = deepcopy(value)

    run(acquisition, signal_inputs=value)

    assert value == original


def test_missing_acquisition_rejected(acquisition):
    with pytest.raises((ValueError, TypeError, KeyError)):
        run(acquisition, acquisition_bundle={})


def test_wrong_acquisition_anchor_rejected(acquisition):
    with pytest.raises(ValueError, match="anchor mismatch"):
        run(
            acquisition,
            expected_acquisition_fingerprint="0" * 64,
        )


def test_tampered_acquisition_rejected_before_ranking(
    acquisition, monkeypatch
):
    bundle = acquisition.execute()

    name = next(
        key for key in bundle["artifacts"]
        if key.startswith("acquisition_")
    )

    bundle["artifacts"][name] += b" "

    def forbidden(value):
        pytest.fail("Ranking reached with tampered evidence")

    monkeypatch.setattr(gateway, "_generate", forbidden)

    with pytest.raises(ValueError, match="original-byte inventory mismatch"):
        run(acquisition, bundle=bundle)


def test_empty_actions_still_blocked(acquisition):
    bundle = acquisition.execute(
        acquisition.responses(events={})
    )

    result = run(acquisition, bundle=bundle)["report"]

    assert result["eligible_count"] == 0
    assert result["excluded_count"] == 2


def test_deterministic_gateway(acquisition):
    bundle = acquisition.execute()

    assert run(acquisition, bundle=bundle) == run(
        acquisition, bundle=deepcopy(bundle)
    )


def test_original_input_fingerprint_bound(acquisition):
    bundle = acquisition.execute()
    value = inputs(acquisition)

    first = run(acquisition, bundle=bundle, signal_inputs=value)

    value["histories"]["AAA"] = [{"synthetic_evidence": "changed"}]

    second = run(acquisition, bundle=bundle, signal_inputs=value)

    assert first["report_fingerprint"] != second["report_fingerprint"]


def test_benchmark_portfolio_restrictions_preserved(acquisition):
    result = run(
        acquisition,
        benchmark_symbols=("SPY",),
        open_positions={"P1": ("AAA",)},
    )["report"]

    decision = result["quarantine"]["report"]["decision"]

    assert decision["blocked_benchmarks"] == ("SPY",)
    assert decision["blocked_portfolios"] == ("P1",)


def test_duplicate_universe_rejected(acquisition):
    value = inputs(acquisition)
    value["universe"]["symbols"].append("AAA")

    with pytest.raises(ValueError, match="Duplicate universe symbol"):
        run(acquisition, signal_inputs=value)


def test_outside_universe_history_rejected(acquisition):
    value = inputs(acquisition)
    value["histories"]["XYZ"] = []

    with pytest.raises(ValueError, match="History outside declared universe"):
        run(acquisition, signal_inputs=value)


def test_fixture_mode_required(acquisition):
    with pytest.raises(PermissionError):
        run(acquisition, fixture_mode=False)


def test_authorization_remains_closed(acquisition):
    result = run(acquisition)["report"]

    assert result["signal_eligibility_certified"] is False
    assert result["operational_authorization"] is False
    assert result["observation_clock_started"] is False
