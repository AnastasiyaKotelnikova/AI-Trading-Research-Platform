"""Exercise the existing anchored O7-B store through O7-C."""
import pytest

from app.research_interim_review import review_interim
from app.research_prospective_capture_workflow import capture_missing_session
from app.research_prospective_protocol import protocol_fingerprint
from tests.test_research_collection_monitor import empty, quarantined, context, acquisition


def review(options, **changes):
    args = dict(options)
    args.pop("through_session")
    args.update(changes)
    return review_interim(**args)


def test_frozen_cutoff_and_reproducibility(empty):
    result = review(empty)
    assert result == review(empty)
    report = result["report"]
    assert protocol_fingerprint(report) == result["report_fingerprint"]
    assert report["cutoff_session"] == "2027-03-31"
    q = report["quality"]
    assert q["scheduled"] == 60 and q["minimum_captures"] == 57
    assert len(q["unexplained_sessions"]) == 60
    assert q["longest_capture_gap_sessions"] == 60
    assert q["groups"]["UNRECORDED"][-1] == report["cutoff_session"]


def test_no_decision_or_imputed_risk(empty):
    report = review(empty)["report"]
    assert report["economic_decision"] == "NOT_EVALUABLE"
    for key in ("interim_acceptance", "early_stopping_allowed", "optimization_allowed",
                "extension_allowed", "observation_clock_started", "collection_authorized",
                "execution_authorized", "operational_authorization"):
        assert report[key] is False
    for key in ("maximum_drawdown_pct", "execution_costs_usd", "benchmark_comparisons"):
        assert report["portfolio_risk"][key] is None


def test_missed_capture_reason(empty):
    item = capture_missing_session(
        path=empty["path"], signal_session="2027-01-04",
        decision_at="2027-01-04T22:00:00+00:00",
        missing_reason="SYNTHETIC_MISSING_DATA",
        expected_snapshot_fingerprint=empty["expected_snapshot_fingerprint"],
        expected_head_fingerprint=None, fixture_mode=True,
    )
    q = review(empty, expected_head_fingerprint=item["head_fingerprint"])["report"]["quality"]
    assert q["missing_reasons"] == {"2027-01-04": "SYNTHETIC_MISSING_DATA"}
    assert q["recorded"] == 1 and q["raw_captures"] == 0
    assert len(q["unexplained_sessions"]) == 59


def test_anchored_quarantine_read_only(quarantined):
    before = quarantined["path"].read_bytes()
    q = review(quarantined)["report"]["quality"]
    assert q["groups"]["QUARANTINED"] == ["2027-01-04"]
    assert q["valid_economic_sessions"] == 0
    assert quarantined["path"].read_bytes() == before


def test_anchor_required(quarantined):
    with pytest.raises(ValueError):
        review(quarantined, expected_head_fingerprint=None)


def test_fixture_required(empty):
    with pytest.raises(PermissionError):
        review(empty, fixture_mode=False)


def test_amendment_required(empty):
    with pytest.raises(ValueError):
        review(empty, expected_amendment_fingerprint="0" * 64)
