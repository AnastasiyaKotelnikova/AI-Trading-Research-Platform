"""Only new tests run. Reuse the existing Level 1 synthetic trust fixtures."""
import pytest
from tests.test_research_evidence_assurance_v1 import inputs, args, material
from tests.test_restricted_level_1 import request_for
from app import research_clock_evidence as clock

S = 1_000_000_000
T = 1_800_000_000 * S


def case(inputs, **changes):
    r = request_for(inputs)
    e = dict(scope=clock.SCOPE, request_fingerprint=clock.fp(r),
             binding_sha256=r["binding_sha256"], source="time.windows.com,0x9",
             running=True, service_error=0, peer_error=0, stratum=5, leap=0,
             start_utc_ns=T, end_utc_ns=T+S, last_sync_utc_ns=T-10*S,
             start_monotonic_ns=S, end_monotonic_ns=2*S)
    e.update(changes)
    return dict(evidence=e, expected_clock=clock.fp(e), request=r,
                expected_request=clock.fp(r), assurance_inputs=inputs, fixture_mode=True)


def test_boundary_never_authorizes(inputs):
    result = clock.review(**case(inputs, last_sync_utc_ns=T-1799*S,
                                 end_monotonic_ns=2*S+50_000_000))
    assert result["fixture_decision"] == "SYNTHETIC_CHECKS_PASSED"
    assert result["actual_assurance_level"] is None
    for k in ("actual_clock_verified", "independent_receipt_time_verified",
              "observation_clock_started", "operational_authorization",
              *(k for k in result if k.endswith("_authorized"))):
        assert result[k] is False
    assert result.pop("report_fingerprint") == clock.fp(result)


@pytest.mark.parametrize("change,reason", [
    (dict(service_error=2, peer_error=0), "SERVICE_SYNC_ERROR"),
    (dict(peer_error=1), "PEER_SYNC_ERROR"),
    (dict(source="Local CMOS Clock"), "UNEXPECTED_SOURCE"),
    (dict(running=False), "SERVICE_STOPPED"),
    (dict(leap=3), "LEAP_WARNING"),
    (dict(stratum=0), "INVALID_STRATUM"),
    (dict(stratum=16), "INVALID_STRATUM"),
    (dict(last_sync_utc_ns=T+1), "INVALID_SYNC_TIME"),
    (dict(last_sync_utc_ns=T-1799*S-1), "STALE_SYNC"),
    (dict(end_utc_ns=T-1), "UTC_ORDER"),
    (dict(end_monotonic_ns=S), "MONOTONIC_ORDER"),
    (dict(end_monotonic_ns=S-1), "MONOTONIC_ORDER"),
    (dict(end_monotonic_ns=2*S+50_000_001), "ELAPSED_DISAGREEMENT"),
])
def test_block(inputs, change, reason):
    out = clock.review(**case(inputs, **change))
    assert out["fixture_decision"] == "BLOCKED" and reason in out["reasons"]


@pytest.mark.parametrize("change", [
    dict(service_error=False), dict(running=1), dict(stratum=5.0),
    dict(start_monotonic_ns=-1), dict(scope="LIVE"), dict(authorized=True),
    dict(binding_sha256="wrong"), dict(request_fingerprint="wrong"),
])
def test_invalid(inputs, change):
    with pytest.raises(ValueError, match="Invalid clock fixture"):
        clock.review(**case(inputs, **change))


def test_clock_anchor(inputs):
    c = case(inputs)
    c["evidence"]["stratum"] = 4
    with pytest.raises(ValueError, match="Invalid clock fixture"):
        clock.review(**c)


def test_mode(inputs):
    c = case(inputs)
    c["fixture_mode"] = 1
    with pytest.raises(PermissionError):
        clock.review(**c)


def test_parent_revocation_blocks(inputs):
    inputs["revocation_bytes"] = None
    out = clock.review(**case(inputs))
    assert out["fixture_decision"] == "BLOCKED"
    assert {"PARENT_BLOCKED", "TRUST_REVIEW_BLOCKED"} <= set(out["reasons"])
