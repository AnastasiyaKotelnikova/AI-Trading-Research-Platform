"""Reuse existing synthetic V2 material and real V1 policy path on the owner PC."""
from tests.test_research_evidence_assurance_v1 import inputs, args, material
from tests.test_restricted_level_1 import request_for
from app import research_restricted_level_1 as gate


def test_v2_restricted_review(inputs):
    r = request_for(inputs)
    out = gate.review(request=r, expected_request=gate.fp(r), assurance_inputs=inputs, fixture_mode=True)
    assert out["fixture_decision"] == "SYNTHETIC_CHECKS_PASSED"
    assert out["operational_authorization"] is False
    assert out["actual_assurance_level"] is None


def test_missing_revocation_stays_blocked(inputs):
    r = request_for(inputs)
    inputs["revocation_bytes"] = None
    out = gate.review(request=r, expected_request=gate.fp(r), assurance_inputs=inputs, fixture_mode=True)
    assert out["fixture_decision"] == "BLOCKED"
    assert "TRUST_REVIEW_BLOCKED" in out["reasons"]
