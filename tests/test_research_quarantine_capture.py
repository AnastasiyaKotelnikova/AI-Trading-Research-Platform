"""O7-A amendment-bound quarantine capture acceptance."""

from copy import deepcopy
from datetime import datetime, timedelta

import pytest

from app.research_quarantine_configuration import (
    EXPECTED_AMENDMENT,
    verify_quarantine_configuration,
)

from app.research_configuration_binding import (
    build_configuration_binding,
)

from app.research_prospective_capture import (
    initialize_capture_store,
    verify_capture_store,
    read_capture_artifact,
)

from app.research_prospective_capture_workflow import (
    replay_capture_workflow,
    prepare_captured_evaluation,
    run_captured_synthetic_evaluation,
)

from app.research_quarantine_capture import (
    capture_quarantined_session,
    replay_quarantine_capture,
)

from tests.test_research_acquisition_quarantine import acquisition

from tests.test_research_quarantined_signals import inputs


@pytest.fixture
def context(tmp_path, acquisition):
    binding = build_configuration_binding(fixture_mode=True)
    snapshot = binding["snapshot"]
    anchor = snapshot["snapshot_fingerprint"]

    path = tmp_path / "quarantine.synthetic.sqlite3"

    initialize_capture_store(
        path=path,
        snapshot=snapshot,
        expected_snapshot_fingerprint=anchor,
        fixture_mode=True,
    )

    bundle = acquisition.execute()

    signal_inputs = deepcopy(inputs(acquisition))

    roster = bundle["report"]["plan"]["roster"]

    signal_inputs["decision_at"] = roster["decision_at"]

    return {
        "path": path,
        "expected_snapshot_fingerprint": anchor,
        "expected_amendment_fingerprint": EXPECTED_AMENDMENT,
        "expected_head_fingerprint": None,
        "acquisition_bundle": bundle,
        "expected_acquisition_fingerprint": bundle["report_fingerprint"],
        "signal_inputs": signal_inputs,
        "benchmark_symbols": ("SPY", "QQQ"),
        "open_positions": {"P1": ("AAA",)},
        "fixture_mode": True,
    }


def capture(context, **changes):
    options = dict(context)
    options.update(changes)
    return capture_quarantined_session(**options)


def replay(context, head, **changes):
    options = {
        "path": context["path"],
        "expected_snapshot_fingerprint":
            context["expected_snapshot_fingerprint"],
        "expected_amendment_fingerprint": EXPECTED_AMENDMENT,
        "expected_head_fingerprint": head,
        "fixture_mode": True,
    }
    options.update(changes)
    return replay_quarantine_capture(**options)


def store(context, head=None):
    return verify_capture_store(
        path=context["path"],
        expected_snapshot_fingerprint=
            context["expected_snapshot_fingerprint"],
        expected_head_fingerprint=head,
        fixture_mode=True,
    )


def legacy_options(context, head):
    return {
        "path": context["path"],
        "expected_snapshot_fingerprint":
            context["expected_snapshot_fingerprint"],
        "expected_head_fingerprint": head,
        "fixture_mode": True,
    }


def test_approved_amendment():
    result = verify_quarantine_configuration(
        expected_amendment_fingerprint=EXPECTED_AMENDMENT,
        fixture_mode=True,
    )
    assert result["amendment_fingerprint"] == EXPECTED_AMENDMENT
    assert result["operational_authorization"] is False


def test_wrong_amendment_rejected():
    with pytest.raises(ValueError):
        verify_quarantine_configuration(
            expected_amendment_fingerprint="0" * 64,
            fixture_mode=True,
        )


def test_configuration_fixture_required():
    with pytest.raises(PermissionError):
        verify_quarantine_configuration(
            expected_amendment_fingerprint=EXPECTED_AMENDMENT,
        )


def test_transactional_capture(context):
    result = capture(context)
    assert result["record_count"] == 1
    assert result["head_fingerprint"]
    assert store(context, result["head_fingerprint"])["record_count"] == 1


def test_capture_has_no_eligible_candidates(context):
    result = capture(context)["quarantine_result"]["report"]
    assert result["candidates"] == []
    assert result["eligible_count"] == 0
    assert result["excluded_count"] == 2


def test_original_acquisition_bytes_retained(context):
    result = capture(context)

    for name, original in context["acquisition_bundle"]["artifacts"].items():
        actual = read_capture_artifact(
            path=context["path"],
            session=context["signal_inputs"]["signal_session"],
            name="acquisition_raw_" + name,
            expected_snapshot_fingerprint=
                context["expected_snapshot_fingerprint"],
            expected_head_fingerprint=result["head_fingerprint"],
            fixture_mode=True,
        )
        assert actual == original


def test_restrictions_retained(context):
    result = capture(context)["quarantine_result"]["report"]
    decision = result["quarantine"]["report"]["decision"]
    assert set(decision["blocked_benchmarks"]) == {"SPY", "QQQ"}
    assert "P1" in decision["blocked_portfolios"]


def test_deterministic_replay(context):
    head = capture(context)["head_fingerprint"]
    first = replay(context, head)
    second = replay(context, head)
    assert first == second
    assert first["replayed_session_count"] == 1


def test_replay_requires_head(context):
    capture(context)
    with pytest.raises(ValueError):
        replay(context, None)


def test_wrong_replay_head(context):
    capture(context)
    with pytest.raises(ValueError):
        replay(context, "0" * 64)


def test_wrong_capture_amendment_no_append(context):
    with pytest.raises(ValueError):
        capture(context, expected_amendment_fingerprint="0" * 64)
    assert store(context)["record_count"] == 0


def test_wrong_acquisition_anchor_no_append(context):
    with pytest.raises(ValueError):
        capture(context, expected_acquisition_fingerprint="0" * 64)
    assert store(context)["record_count"] == 0


def test_tampered_acquisition_no_append(context):
    bundle = deepcopy(context["acquisition_bundle"])
    name = next(iter(bundle["artifacts"]))
    bundle["artifacts"][name] += b" "

    with pytest.raises(ValueError):
        capture(context, acquisition_bundle=bundle)

    assert store(context)["record_count"] == 0


def test_session_mismatch_no_append(context):
    value = deepcopy(context["signal_inputs"])
    value["signal_session"] = "2027-01-05"

    with pytest.raises(ValueError, match="session binding"):
        capture(context, signal_inputs=value)

    assert store(context)["record_count"] == 0


def test_decision_mismatch_no_append(context):
    value = deepcopy(context["signal_inputs"])
    decision = datetime.fromisoformat(
        value["decision_at"].replace("Z", "+00:00")
    )

    value["decision_at"] = (
        decision + timedelta(minutes=1)
    ).isoformat()

    with pytest.raises(ValueError, match="timestamp mismatch"):
        capture(context, signal_inputs=value)

    assert store(context)["record_count"] == 0


def test_required_benchmarks(context):
    with pytest.raises(ValueError, match="benchmark inventory"):
        capture(context, benchmark_symbols=("SPY",))

    assert store(context)["record_count"] == 0


def test_capture_fixture_required(context):
    with pytest.raises(PermissionError):
        capture(context, fixture_mode=False)


def test_replay_fixture_required(context):
    head = capture(context)["head_fingerprint"]

    with pytest.raises(PermissionError):
        replay(context, head, fixture_mode=False)


def test_stale_head_no_duplicate_append(context):
    head = capture(context)["head_fingerprint"]

    with pytest.raises(ValueError):
        capture(context)

    assert store(context, head)["record_count"] == 1


def test_legacy_signal_replay_blocked(context):
    head = capture(context)["head_fingerprint"]

    with pytest.raises(ValueError, match="provenance"):
        replay_capture_workflow(**legacy_options(context, head))


def test_legacy_evaluation_preparation_blocked(context):
    head = capture(context)["head_fingerprint"]

    with pytest.raises(ValueError, match="provenance"):
        prepare_captured_evaluation(**legacy_options(context, head))


def test_legacy_synthetic_execution_blocked(context):
    head = capture(context)["head_fingerprint"]

    with pytest.raises(ValueError, match="provenance"):
        run_captured_synthetic_evaluation(
            **legacy_options(context, head),
            candidate_sectors={},
        )


def test_authorizations_remain_closed(context):
    result = capture(context)
    replayed = replay(context, result["head_fingerprint"])

    for item in (result, replayed):
        assert item["economic_evaluation_authorized"] is False
        assert item["operational_authorization"] is False
        assert item["observation_clock_started"] is False
