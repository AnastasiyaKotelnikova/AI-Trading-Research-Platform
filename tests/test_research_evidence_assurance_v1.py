from copy import deepcopy
import json
from pathlib import Path
import pytest
from app import research_timestamp_binding as binding
from tests.test_research_timestamp_trust_integration_v2 import args, material

@pytest.fixture
def inputs(args):
    policy = json.loads(Path("docs/O7_A_EVIDENCE_ASSURANCE_V1.json").read_text(encoding="utf-8"))
    trust = dict(args)
    trust.pop("fixture_mode")
    checks = dict.fromkeys(policy["common_requirements"], True)
    checks.update(dict.fromkeys(policy["level_2_additional_requirements"], False))
    d = dict(scope="SYNTHETIC_ASSURANCE_DECLARATIONS_ONLY", requested_level="LEVEL_1", binding_sha256=trust["expected_binding_sha256"], policy_fingerprint=binding.ASSURANCE_POLICY_V1_FINGERPRINT, checks=checks)
    return dict(requested_level="LEVEL_1", declarations=d, expected_declarations=binding.protocol_fingerprint(d), fixture_mode=True, **trust)

def run(inputs):
    inputs["expected_declarations"] = binding.protocol_fingerprint(inputs["declarations"])
    return binding.review_evidence_assurance_v1(**inputs)

def test_level_one(inputs):
    r = run(inputs)
    assert r["fixture_decision"] == "SYNTHETIC_LEVEL_1"
    assert r["actual_assurance_level"] is None
    for k in ("operational_authorization", "observation_clock_started", "independent_receipt_time_verified", "capture_timing_verified", "provider_authenticity_verified"):
        assert r[k] is False
    assert r["limitations"]
    assert binding.protocol_fingerprint({k:v for k,v in r.items() if k != "report_fingerprint"}) == r["report_fingerprint"]

@pytest.mark.parametrize("key", ['local_utc_synchronized', 'monotonic_timing_recorded', 'original_bytes_preserved', 'source_fingerprints_verified', 'corporate_action_quarantine_enforced', 'provider_permission_confirmed'])
def test_missing_common(inputs, key):
    inputs["declarations"]["checks"][key] = False
    assert run(inputs)["fixture_decision"] == "BLOCKED"

@pytest.mark.parametrize("key", ['independent_receipt_witness_verified', 'provider_audit_verified', 'independent_security_audit_verified'])
def test_no_downgrade(inputs, key):
    inputs["requested_level"] = inputs["declarations"]["requested_level"] = "LEVEL_2"
    for k in ['independent_receipt_witness_verified', 'provider_audit_verified', 'independent_security_audit_verified']:
        inputs["declarations"]["checks"][k] = k != key
    assert run(inputs)["fixture_decision"] == "BLOCKED"

def test_level_two_fixture_only(inputs):
    inputs["requested_level"] = inputs["declarations"]["requested_level"] = "LEVEL_2"
    for k in ['independent_receipt_witness_verified', 'provider_audit_verified', 'independent_security_audit_verified']:
        inputs["declarations"]["checks"][k] = True
    r = run(inputs)
    assert r["fixture_decision"] == "SYNTHETIC_LEVEL_2"
    assert r["actual_assurance_level"] is None
    assert r["operational_authorization"] is False

def test_missing_revocation(inputs):
    inputs["revocation_bytes"] = None
    assert run(inputs)["fixture_decision"] == "BLOCKED"

def test_missing_timing(inputs):
    inputs["timing"] = None
    assert run(inputs)["fixture_decision"] == "BLOCKED"

def test_nonfixture(inputs):
    inputs["fixture_mode"] = False
    with pytest.raises(PermissionError):
        run(inputs)

@pytest.mark.parametrize("field", ["requested_level", "binding_sha256", "policy_fingerprint", "scope"])
def test_wrong_binding(inputs, field):
    inputs["declarations"][field] = "INVALID"
    with pytest.raises(ValueError):
        run(inputs)

def test_wrong_anchor(inputs):
    inputs["expected_declarations"] = "0" * 64
    with pytest.raises(ValueError):
        binding.review_evidence_assurance_v1(**inputs)

def test_nonboolean(inputs):
    inputs["declarations"]["checks"]["local_utc_synchronized"] = 1
    with pytest.raises(ValueError):
        run(inputs)
