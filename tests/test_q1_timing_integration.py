"""Run only against the project's existing offline synthetic V2 fixtures."""
from tests.test_clock_evidence import inputs, args, material, case
from app import research_q1_timing_v1 as q


def fixture(inputs):
    trust = q.binding.review_evidence_assurance_v1(**inputs)["trust_review"]
    assert trust["fixture_decision"] == "SYNTHETIC_ELIGIBLE"
    start = q._ns(trust["binding_report"]["manifest"]["captured_at"])
    c = case(inputs, start_utc_ns=start, end_utc_ns=start+10**9, last_sync_utc_ns=start-10**9)
    x = dict(schema=q.SCHEMA, policy_sha256=q.SHA, clock_fingerprint=c["expected_clock"],
             request_fingerprint=c["expected_request"], binding_sha256=inputs["expected_binding_sha256"],
             timing_fingerprint=inputs["expected_timing"], revocation_fingerprint=inputs["expected_revocation"],
             phase_offset_ns=0, root_dispersion_ns=1000000)
    return dict(clock_inputs=c, evidence=x, expected_evidence=q.fp(x), fixture_mode=True), trust, start


def test_existing_v2_window(inputs):
    kwargs, trust, start = fixture(inputs)
    result = q.review(**kwargs)
    upper = q._ns(trust["timing"]["signed_upper_utc"]) - start
    receipt = q._ns(inputs["timing"]["receipt_upper_utc"]) - start
    assert result["fixture_decision"] != "REJECT", result
    assert result["metrics"]["capture_to_signed_upper_ns"] == upper
    assert result["metrics"]["capture_to_receipt_upper_ns"] == receipt
    late = upper > 60*10**9 or receipt > 120*10**9
    uncertain = trust["binding_report"]["external_timestamp"]["conservative_uncertainty_ms"] > 1000
    assert result["fixture_decision"] == ("QUARANTINE" if late or uncertain else "SYNTHETIC_TIMING_PASS")
    assert result["eligible"] is result["independent_receipt_time_verified"] is False


def test_missing_v2_proof(inputs):
    kwargs, _, _ = fixture(inputs)
    inputs["revocation_bytes"] = None
    assert q.review(**kwargs)["fixture_decision"] == "REJECT"
