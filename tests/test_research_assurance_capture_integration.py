import pytest
from app import research_prospective_capture_workflow as workflow
from app import research_timestamp_binding as binding

@pytest.fixture
def setup(monkeypatch):
    anchors = dict(path="fixture", expected_snapshot_fingerprint="a"*64,
                   expected_head_fingerprint="b"*64, fixture_mode=True)
    manifest = dict(snapshot_fingerprint="a"*64, head_fingerprint="b"*64)
    report = dict(trust_review=dict(binding_report=dict(manifest=manifest)),
                  fixture_decision="SYNTHETIC_LEVEL_1")
    def replay(**kw):
        assert kw == anchors
        return dict(**manifest, replay_fingerprint="c"*64)
    def review(**kw):
        assert kw == dict(**anchors, requested_level="LEVEL_1")
        return report
    monkeypatch.setattr(workflow, "replay_capture_workflow", replay)
    monkeypatch.setattr(binding, "review_evidence_assurance_v1", review)
    return dict(**anchors, assurance_inputs=dict(requested_level="LEVEL_1")), report

def test_bound_report(setup):
    args, _ = setup
    result = workflow.replay_capture_with_assurance_v1(**args)
    assert result["fixture_decision"] == "SYNTHETIC_LEVEL_1"
    assert result["actual_assurance_level"] is None
    assert result["operational_authorization"] is False
    assert result["observation_clock_started"] is False
    assert result["independent_receipt_time_verified"] is False
    assert result["provider_authenticity_verified"] is False
    assert workflow.protocol_fingerprint({k:v for k,v in result.items() if k != "report_fingerprint"}) == result["report_fingerprint"]

def test_blocked(setup):
    args, report = setup
    report["fixture_decision"] = "BLOCKED"
    assert workflow.replay_capture_with_assurance_v1(**args)["fixture_decision"] == "BLOCKED"

@pytest.mark.parametrize("key", ["snapshot_fingerprint", "head_fingerprint"])
def test_mismatch(setup, key):
    args, report = setup
    report["trust_review"]["binding_report"]["manifest"][key] = "d"*64
    with pytest.raises(ValueError):
        workflow.replay_capture_with_assurance_v1(**args)

@pytest.mark.parametrize("key", ["path", "expected_snapshot_fingerprint", "expected_head_fingerprint", "fixture_mode"])
def test_override(setup, key):
    args, _ = setup
    args["assurance_inputs"][key] = None
    with pytest.raises(ValueError):
        workflow.replay_capture_with_assurance_v1(**args)

def test_nonfixture(setup):
    args, _ = setup
    args["fixture_mode"] = False
    with pytest.raises(PermissionError):
        workflow.replay_capture_with_assurance_v1(**args)
