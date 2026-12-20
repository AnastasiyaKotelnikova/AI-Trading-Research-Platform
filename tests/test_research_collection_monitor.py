"""Targeted O7-B collection monitoring acceptance."""

from datetime import date, timedelta

import pytest

from app.research_collection_monitor import monitor_collection

from app.research_configuration_binding import (
    build_configuration_binding,
)

from app.research_quarantine_configuration import (
    EXPECTED_AMENDMENT,
)

from app.research_prospective_capture import (
    initialize_capture_store,
    capture_session,
)

from app.research_prospective_capture_workflow import (
    capture_missing_session,
)

from tests.test_research_quarantine_capture import (
    context,
    capture,
)

from tests.test_research_acquisition_quarantine import (
    acquisition,
)


@pytest.fixture
def empty(tmp_path):

    snapshot = build_configuration_binding(
        fixture_mode=True
    )["snapshot"]

    path = tmp_path / "monitor.synthetic.sqlite3"

    anchor = snapshot["snapshot_fingerprint"]

    initialize_capture_store(
        path=path,
        snapshot=snapshot,
        expected_snapshot_fingerprint=anchor,
        fixture_mode=True,
    )

    return {
        "path": path,
        "expected_snapshot_fingerprint": anchor,
        "expected_amendment_fingerprint": EXPECTED_AMENDMENT,
        "expected_head_fingerprint": None,
        "through_session": "2027-01-04",
        "fixture_mode": True,
    }


def run(options, **changes):

    args = dict(options)
    args.update(changes)

    return monitor_collection(**args)


@pytest.fixture
def quarantined(context):

    captured = capture(context)

    return {
        "path": context["path"],
        "expected_snapshot_fingerprint":
            context["expected_snapshot_fingerprint"],
        "expected_amendment_fingerprint":
            EXPECTED_AMENDMENT,
        "expected_head_fingerprint":
            captured["head_fingerprint"],
        "through_session":
            context["signal_inputs"]["signal_session"],
        "fixture_mode": True,
    }


def test_01_empty_store(empty):

    report = run(empty)["report"]

    assert report["empty_store_confirmed"] is True
    assert report["recorded_session_count"] == 0
    assert report["planned_session_count"] == 120


def test_02_before_window(empty):

    report = run(
        empty,
        through_session="2027-01-03",
    )["report"]

    assert report["due_session_count"] == 0
    assert report["classification_counts"]["FUTURE"] == 120
    assert report["recording_coverage"] is None
    assert report["economic_coverage"] is None


def test_03_first_due_session(empty):

    report = run(empty)["report"]

    assert report["due_session_count"] == 1
    assert report["classification_counts"]["UNRECORDED"] == 1
    assert report["classification_counts"]["FUTURE"] == 119


def test_04_weekend_not_session(empty):

    report = run(
        empty,
        through_session="2027-01-10",
    )["report"]

    assert report["due_session_count"] == 5


def test_05_full_window(empty):

    report = run(
        empty,
        through_session="2027-06-25",
    )["report"]

    assert report["due_session_count"] == 120
    assert report["classification_counts"]["FUTURE"] == 0
    assert report["classification_counts"]["UNRECORDED"] == 120


def test_06_fixture_required(empty):

    with pytest.raises(PermissionError):
        run(empty, fixture_mode=False)


def test_07_invalid_cutoff(empty):

    with pytest.raises(ValueError):
        run(empty, through_session="2027-02-30")


def test_08_wrong_amendment(empty):

    with pytest.raises(ValueError):
        run(
            empty,
            expected_amendment_fingerprint="0" * 64,
        )


def test_09_wrong_snapshot(empty):

    with pytest.raises(ValueError):
        run(
            empty,
            expected_snapshot_fingerprint="0" * 64,
        )


def test_10_deterministic_empty_report(empty):

    assert run(empty) == run(empty)


def test_11_read_only_empty_store(empty):

    before = empty["path"].read_bytes()

    run(empty)

    assert empty["path"].read_bytes() == before


def test_12_explicit_missing_session(empty):

    captured = capture_missing_session(
        path=empty["path"],
        signal_session="2027-01-04",
        decision_at="2027-01-04T22:00:00+00:00",
        missing_reason="SYNTHETIC_MISSING_DATA",
        expected_snapshot_fingerprint=
            empty["expected_snapshot_fingerprint"],
        expected_head_fingerprint=None,
        fixture_mode=True,
    )

    report = run(
        empty,
        expected_head_fingerprint=captured["head_fingerprint"],
    )["report"]

    assert report["classification_counts"]["MISSING"] == 1
    assert report["recording_coverage"] == 1.0
    assert report["capture_coverage"] == 0.0
    assert report["economic_coverage"] == 0.0


def test_13_quarantine_classification(quarantined):

    report = run(quarantined)["report"]

    assert report["classification_counts"]["QUARANTINED"] == 1
    assert report["recorded_session_count"] == 1
    assert report["captured_session_count"] == 1
    assert report["replay_mode"] == "QUARANTINE"


def test_14_quarantine_not_economic(quarantined):

    report = run(quarantined)["report"]

    assert report["economically_valid_session_count"] == 0
    assert report["economic_coverage"] == 0.0
    assert report["economic_acceptance"] is False


def test_15_nonempty_requires_anchor(quarantined):

    with pytest.raises(ValueError):
        run(
            quarantined,
            expected_head_fingerprint=None,
        )


def test_16_wrong_head(quarantined):

    with pytest.raises(ValueError):
        run(
            quarantined,
            expected_head_fingerprint="0" * 64,
        )


def test_17_future_evidence_rejected(quarantined):

    cutoff = (
        date.fromisoformat(quarantined["through_session"])
        - timedelta(days=1)
    ).isoformat()

    with pytest.raises(ValueError):
        run(quarantined, through_session=cutoff)


def test_18_read_only_quarantine(quarantined):

    before = quarantined["path"].read_bytes()

    run(quarantined)

    assert quarantined["path"].read_bytes() == before


def test_19_quarantine_determinism(quarantined):

    assert run(quarantined) == run(quarantined)


def test_20_authorizations_closed(empty):

    report = run(empty)["report"]

    for field in (
        "operationally_ready",
        "economic_acceptance",
        "economic_evaluation_authorized",
        "collection_authorized",
        "execution_authorized",
        "operational_authorization",
        "observation_clock_started",
        "minimum_economic_observation_reached",
        "extended_economic_observation_reached",
    ):
        assert report[field] is False


def test_21_counts_reconcile(quarantined):

    report = run(quarantined)["report"]

    assert sum(
        report["classification_counts"].values()
    ) == report["planned_session_count"]

    assert report["due_session_count"] == (
        report["planned_session_count"]
        - report["classification_counts"]["FUTURE"]
    )


def test_22_unknown_provenance_rejected(empty):

    record = {
        "session": "2027-01-04",
        "captured_at": "2027-01-04T22:00:00+00:00",
        "status": "MISSING",
        "source_artifacts": {},
        "provider_provenance": "UNSUPPORTED_FIXTURE",
        "candidates": [],
        "corporate_action_status": "UNKNOWN",
        "missing_reason": "SYNTHETIC_MISSING_DATA",
    }

    with pytest.raises(ValueError):

        captured = capture_session(
            path=empty["path"],
            record=record,
            artifacts={},
            expected_snapshot_fingerprint=
                empty["expected_snapshot_fingerprint"],
            expected_head_fingerprint=None,
            fixture_mode=True,
        )

        run(
            empty,
            expected_head_fingerprint=
                captured["head_fingerprint"],
        )
