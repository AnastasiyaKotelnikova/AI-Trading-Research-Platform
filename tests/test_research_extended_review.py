"""O7-D integration with the anchored O7-B SQLite fixtures."""
import pytest

from app.research_extended_review import review_extended
from app.research_prospective_protocol import protocol_fingerprint
from app.research_prospective_capture_workflow import capture_missing_session
from tests.test_research_collection_monitor import empty, quarantined, context, acquisition


def run(options, **changes):
    args = dict(options)
    args.pop("through_session")
    return review_extended(**{**args, **changes})


def test_calendar_and_empty_inventory(empty):
    result = run(empty)
    assert result == run(empty)
    r = result["report"]
    assert protocol_fingerprint(r) == result["report_fingerprint"]
    assert r["cutoff_session"] == "2027-06-25"
    assert r["interim_session"] == "2027-03-31"
    assert r["quality"]["coverage_status"] == "INCOMPLETE_INVENTORY"
    assert r["quality"]["full_window"]["recorded"] == 0
    assert r["quality"]["full_window"]["scheduled"] == 120
    assert r["quality"]["interim_prefix"]["scheduled"] == 60


def test_preserve_explicit_absence(empty):
    item = capture_missing_session(
        path=empty["path"], signal_session="2027-01-04",
        decision_at="2027-01-04T22:00:00+00:00",
        missing_reason="SYNTHETIC_MISSING_DATA",
        expected_snapshot_fingerprint=empty["expected_snapshot_fingerprint"],
        expected_head_fingerprint=None, fixture_mode=True,
    )
    q = run(empty, expected_head_fingerprint=item["head_fingerprint"])["report"]["quality"]
    assert q["full_window"]["missing_reasons"] == {"2027-01-04": "SYNTHETIC_MISSING_DATA"}
    assert len(q["full_window"]["unexplained_sessions"]) == 119


def test_anchored_quarantine_and_permissions(quarantined):
    before = quarantined["path"].read_bytes()
    r = run(quarantined)["report"]
    assert quarantined["path"].read_bytes() == before
    for key in ("interim_prefix", "full_window"):
        q = r["quality"][key]
        assert q["groups"]["QUARANTINED"] == ["2027-01-04"]
        assert q["valid_economic_sessions"] == 0
    assert r["economic_decision"] == "NOT_EVALUABLE"
    for key in ("operational_authorization", "collection_authorized", "extension_allowed",
                "execution_authorized", "economic_evaluation_authorized",
                "evaluation_complete", "observation_clock_started"):
        assert r[key] is False


def test_head_required(quarantined):
    with pytest.raises(ValueError):
        run(quarantined, expected_head_fingerprint=None)


def test_reject_wrong_amendment(empty):
    with pytest.raises(ValueError):
        run(empty, expected_amendment_fingerprint="0" * 64)


def test_no_operational_mode(empty):
    with pytest.raises(PermissionError):
        run(empty, fixture_mode=False)
