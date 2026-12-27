"""Supplementary synthetic clock review. No host clock access or operational use."""
from app import research_restricted_level_1 as level1

fp = level1.fp
SCOPE = "O7_A_SYNTHETIC_CLOCK_V1"
# Test vectors only. These limits have no operational standing.
FIXTURE_LIMITS = {"age_ns": 1800_000_000_000, "elapsed_difference_ns": 50_000_000}


def review(*, evidence, expected_clock, request, expected_request,
           assurance_inputs, fixture_mode=False):
    if fixture_mode is not True:
        raise PermissionError("Synthetic clock fixtures only")
    fields = {"last_sync_utc_ns", "start_utc_ns", "end_utc_ns",
              "start_monotonic_ns", "end_monotonic_ns", "stratum",
              "leap", "service_error", "peer_error"}
    if (type(evidence) is not dict or set(evidence) != fields | {
            "scope", "request_fingerprint", "binding_sha256", "source", "running"}
            or any(type(evidence[k]) is not int or not 0 <= evidence[k] < 2**63
                   for k in fields)
            or type(evidence["running"]) is not bool
            or type(evidence["source"]) is not str
            or evidence["scope"] != SCOPE or type(request) is not dict
            or evidence["binding_sha256"] != request.get("binding_sha256")
            or evidence["request_fingerprint"] != expected_request
            or type(expected_clock) is not str or fp(evidence) != expected_clock):
        raise ValueError("Invalid clock fixture or anchor")
    parent = level1.review(request=request, expected_request=expected_request,
                           assurance_inputs=assurance_inputs, fixture_mode=True)
    e = evidence
    wall = e["end_utc_ns"] - e["start_utc_ns"]
    elapsed = e["end_monotonic_ns"] - e["start_monotonic_ns"]
    age = e["end_utc_ns"] - e["last_sync_utc_ns"]
    checks = {
        "PARENT_BLOCKED": parent["fixture_decision"] != "SYNTHETIC_CHECKS_PASSED",
        "SERVICE_STOPPED": not e["running"],
        "SERVICE_SYNC_ERROR": e["service_error"] != 0,
        "PEER_SYNC_ERROR": e["peer_error"] != 0,
        "UNEXPECTED_SOURCE": e["source"] != "time.windows.com,0x9",
        "INVALID_STRATUM": not 1 <= e["stratum"] <= 15,
        "LEAP_WARNING": e["leap"] != 0,
        "INVALID_SYNC_TIME": not 0 < e["last_sync_utc_ns"] <= e["start_utc_ns"],
        "STALE_SYNC": age > FIXTURE_LIMITS["age_ns"],
        "UTC_ORDER": wall <= 0,
        "MONOTONIC_ORDER": elapsed <= 0,
        "ELAPSED_DISAGREEMENT": abs(wall - elapsed) > FIXTURE_LIMITS["elapsed_difference_ns"],
    }
    reasons = list(parent["reasons"]) + [k for k, bad in checks.items() if bad]
    result = dict(parent)
    result.pop("report_fingerprint")
    result.update(scope=SCOPE, parent_report_fingerprint=parent["report_fingerprint"],
                  clock_fingerprint=expected_clock, fixture_limits=dict(FIXTURE_LIMITS),
                  sync_age_ns=age, elapsed_ns=elapsed, actual_clock_verified=False,
                  reasons=reasons, fixture_decision="BLOCKED" if reasons else "SYNTHETIC_CHECKS_PASSED")
    result["report_fingerprint"] = fp(result)
    return result
