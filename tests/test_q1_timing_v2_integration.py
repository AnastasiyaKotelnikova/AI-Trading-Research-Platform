"""Existing local signed OCSP fixture with synthetic TSA binding metadata."""
from tests.test_q1_timing_integration import fixture, inputs, args, material
from tests.test_q1_timing_v2 import bundle
from app import research_q1_timing_v2 as q


def test_signed_ocsp_and_corruption(inputs):
    v, trust, capture = fixture(inputs)
    c = v["clock_inputs"]
    t = inputs["timing"]
    lo = q.parent._ns(t["receipt_lower_utc"])
    hi = q.parent._ns(t["receipt_upper_utc"])
    assert len(trust["revocation_reports"]) == 2
    sample = c["evidence"]
    sample.update(end_utc_ns=hi, end_monotonic_ns=sample["start_monotonic_ns"] + hi - capture)
    c["expected_clock"] = v["evidence"]["clock_fingerprint"] = q.parent.fp(sample)
    v["expected_evidence"] = q.parent.fp(v["evidence"])
    d = bundle(v, capture, lo, (lo+hi)//2, (hi-lo)//2)
    result = q.review(**d)
    assert result["fixture_decision"] == q.PASS, result
    assert result["independent_receipt_time_verified"] is False
    raw = inputs["revocation_bytes"]
    inputs["revocation_bytes"] = raw[:-1]
    try:
        assert q.review(**d)["fixture_decision"] == "REJECT"
    finally:
        inputs["revocation_bytes"] = raw
