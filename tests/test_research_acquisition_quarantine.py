"""Acquisition-bound quarantine integration acceptance."""

from copy import deepcopy
import inspect

import pytest

from tests import test_research_prospective_capture_workflow as fixtures

from app.research_acquisition_quarantine import (
    evaluate_acquisition_quarantine,
)

from app.research_prospective_capture_workflow import (
    protocol_fingerprint,
)


@pytest.fixture
def acquisition():
    classes = [
        cls
        for _, cls in inspect.getmembers(fixtures, inspect.isclass)
        if cls.__module__ == fixtures.__name__
        and hasattr(cls, "test_acquisition_02_complete_bytes_and_replay")
        and hasattr(cls, "execute")
    ]

    assert len(classes) == 1

    fixture = classes[0]()
    fixture.setUp()

    return fixture


def evaluate(bundle, **kwargs):
    options = {
        "expected_fingerprint": bundle["report_fingerprint"],
        "fixture_mode": True,
    }
    options.update(kwargs)

    return evaluate_acquisition_quarantine(bundle, **options)


def test_valid_acquisition_binding(acquisition):
    bundle = acquisition.execute()
    result = evaluate(bundle)

    assert result["report"]["acquisition_fingerprint"] == (
        bundle["report_fingerprint"]
    )


def test_quarantine_report_fingerprint(acquisition):
    result = evaluate(acquisition.execute())

    assert result["report_fingerprint"] == (
        protocol_fingerprint(result["report"])
    )


def test_incorrect_anchor_rejected(acquisition):
    bundle = acquisition.execute()

    with pytest.raises(ValueError, match="anchor mismatch"):
        evaluate(bundle, expected_fingerprint="0" * 64)


def test_original_bytes_tampering_rejected(acquisition):
    bundle = acquisition.execute()

    name = next(
        key for key in bundle["artifacts"]
        if key.startswith("acquisition_")
    )

    bundle["artifacts"][name] += b" "

    with pytest.raises(ValueError, match="original-byte inventory mismatch"):
        evaluate(bundle)


def test_normalized_event_tampering_rejected(acquisition):
    bundle = acquisition.execute()

    events = bundle["report"]["reports"][
        acquisition.action_id
    ]["events"]

    events[0]["candidate"]["verified"] = True

    with pytest.raises(ValueError, match="anchor mismatch"):
        evaluate(bundle)


def test_reanchored_event_tampering_rejected(acquisition):
    bundle = acquisition.execute()

    events = bundle["report"]["reports"][
        acquisition.action_id
    ]["events"]

    events[0]["candidate"]["verified"] = True

    bundle["report_fingerprint"] = protocol_fingerprint(
        bundle["report"]
    )

    with pytest.raises(ValueError, match="replay mismatch"):
        evaluate(bundle)


def test_unresolved_events_preserved(acquisition):
    events = {
        "cash_dividends": [
            acquisition.dividend(),
            acquisition.dividend(),
            acquisition.dividend(
                id="incomplete", ex_date=None
            ),
        ],
        "name_changes": [
            {"id": "rename", "symbol": "AAA"},
        ],
    }

    bundle = acquisition.execute(
        acquisition.responses(events=events)
    )

    result = evaluate(bundle)["report"]

    original = bundle["report"]["reports"][
        acquisition.action_id
    ]["events"]

    retained = [
        item["event"]
        for item in result["action_inventory"]
    ]

    assert retained == original
    assert result["action_event_count"] == 4
    assert sum(
        item["issue"] is not None
        for item in retained
    ) == 4


def test_unverified_coverage_blocks_all_symbols(acquisition):
    result = evaluate(acquisition.execute())["report"]

    assert result["decision"]["blocked_symbols"] == (
        "AAA", "CCC"
    )

    assert result["decision"]["blocked_batches"] == (
        acquisition.action_id,
    )

    assert result["eligible_symbols"] == []


def test_empty_actions_not_certified(acquisition):
    bundle = acquisition.execute(
        acquisition.responses(events={})
    )

    result = evaluate(bundle)["report"]

    assert result["action_event_count"] == 0
    assert result["action_inventory"] == []
    assert result["eligible_symbols"] == []
    assert result["corporate_action_completeness_verified"] is False
    assert result["decision"]["completeness_certified"] is False
    assert result["decision"]["blocked_symbols"] == (
        "AAA", "CCC"
    )


def test_unverified_supported_event_not_eligible(acquisition):
    result = evaluate(acquisition.execute())["report"]

    assert result["action_inventory"][0]["event"][
        "candidate"
    ]["verified"] is False

    assert result["identity_verified"] is False
    assert result["eligible_symbols"] == []


def test_deterministic_quarantine(acquisition):
    bundle = acquisition.execute()

    assert evaluate(bundle) == evaluate(deepcopy(bundle))


def test_original_bundle_unchanged(acquisition):
    bundle = acquisition.execute()
    original = deepcopy(bundle)

    evaluate(bundle)

    assert bundle == original


def test_operational_authorization_denied(acquisition):
    result = evaluate(acquisition.execute())["report"]

    assert result["operational_authorization"] is False
    assert result["observation_clock_started"] is False
    assert result["signal_eligibility_certified"] is False
    assert result["decision"]["operational_authorized"] is False


def test_fixture_mode_required(acquisition):
    bundle = acquisition.execute()

    with pytest.raises(PermissionError):
        evaluate(bundle, fixture_mode=False)


def test_acquired_benchmark_blocked(acquisition):
    result = evaluate(
        acquisition.execute(),
        benchmark_symbols=("AAA",),
    )["report"]

    assert result["decision"]["blocked_benchmarks"] == ("AAA",)
    assert result["comparative_evaluation_authorized"] is False


def test_unacquired_benchmark_blocked(acquisition):
    result = evaluate(
        acquisition.execute(),
        benchmark_symbols=("SPY",),
    )["report"]

    assert result["decision"]["blocked_benchmarks"] == ("SPY",)
    assert result["unacquired_restriction_symbols"] == ("SPY",)


def test_acquired_open_position_blocked(acquisition):
    result = evaluate(
        acquisition.execute(),
        open_positions={"P1": ("AAA",)},
    )["report"]

    assert result["decision"]["blocked_portfolios"] == ("P1",)
    assert result["portfolio_valuation_authorized"] is False
    assert result["portfolio_execution_authorized"] is False


def test_unacquired_open_position_blocked(acquisition):
    result = evaluate(
        acquisition.execute(),
        open_positions={"P1": ("XYZ",)},
    )["report"]

    assert result["decision"]["blocked_portfolios"] == ("P1",)
    assert result["unacquired_restriction_symbols"] == ("XYZ",)


def test_multiple_portfolio_restrictions(acquisition):
    result = evaluate(
        acquisition.execute(),
        open_positions={
            "P1": ("AAA",),
            "P2": ("XYZ",),
            "P3": (),
        },
    )["report"]

    assert result["decision"]["blocked_portfolios"] == ("P1", "P2")


def test_restriction_inputs_fingerprint_bound(acquisition):
    bundle = acquisition.execute()

    first = evaluate(bundle, benchmark_symbols=("AAA",))
    second = evaluate(bundle, benchmark_symbols=("CCC",))

    assert first["report_fingerprint"] != second["report_fingerprint"]


def test_restriction_order_deterministic(acquisition):
    bundle = acquisition.execute()

    first = evaluate(
        bundle,
        benchmark_symbols=("AAA", "CCC"),
        open_positions={"P1": ("CCC", "AAA")},
    )

    second = evaluate(
        bundle,
        benchmark_symbols=("CCC", "AAA"),
        open_positions={"P1": ("AAA", "CCC")},
    )

    assert first == second


def test_invalid_benchmark_inventory_rejected(acquisition):
    with pytest.raises(ValueError, match="Invalid symbol collection"):
        evaluate(acquisition.execute(), benchmark_symbols="SPY")


def test_invalid_position_inventory_rejected(acquisition):
    with pytest.raises(ValueError, match="Invalid open-position inventory"):
        evaluate(acquisition.execute(), open_positions=["AAA"])


def test_invalid_position_symbol_rejected(acquisition):
    with pytest.raises(ValueError, match="Invalid restriction symbol"):
        evaluate(
            acquisition.execute(),
            open_positions={"P1": ("",)},
        )


def test_restriction_inputs_preserved(acquisition):
    result = evaluate(
        acquisition.execute(),
        benchmark_symbols=("SPY",),
        open_positions={"P1": ("XYZ",)},
    )["report"]

    assert result["restriction_inputs"] == {
        "benchmark_symbols": ("SPY",),
        "open_positions": {"P1": ("XYZ",)},
    }


def test_combined_restrictions_never_authorize(acquisition):
    result = evaluate(
        acquisition.execute(),
        benchmark_symbols=("SPY",),
        open_positions={"P1": ("AAA", "XYZ")},
    )["report"]

    assert result["eligible_symbols"] == []
    assert result["comparative_evaluation_authorized"] is False
    assert result["portfolio_valuation_authorized"] is False
    assert result["portfolio_execution_authorized"] is False
    assert result["operational_authorization"] is False
    assert result["observation_clock_started"] is False
