"""Restricted personal research. Pure fixture review, no clock or network I/O."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from app import research_clock_evidence as clock
from app import research_restricted_level_1 as l1
from app import research_timestamp_binding as binding

SCHEMA = "Q1_OPERATIONAL_TIMING_POLICY_V1"
SHA = "7241e49a9b5fc441cf5dee877d4e76d5eccfc400693be158674dae213fe14f91"
fp = clock.fp


def policy():
    raw = (l1.DOCS / (SCHEMA + ".json")).read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != SHA:
        raise ValueError("Q1 policy mismatch")
    p = json.loads(raw)
    if p["restricted_level_1_sha256"] != l1.POLICY_SHA:
        raise ValueError("Restricted policy mismatch")
    return p


def _ns(value):
    d = binding._trust_utc(value) - datetime(1970, 1, 1, tzinfo=timezone.utc)
    return (d.days * 86400 + d.seconds) * 10**9 + d.microseconds * 1000


def _integer(value, minimum=0):
    if type(value) is not int or not minimum <= value < 2**63:
        raise ValueError("Invalid timing measurement")
    return value


def _evaluate(c, extra, expected_extra, out):
    limits = policy()["limits"]
    if type(c) is not dict or c.get("fixture_mode") is not True:
        raise ValueError("Invalid fixture")
    a = c["assurance_inputs"]
    if type(a) is not dict or a.get("fixture_mode") is not True:
        raise ValueError("Invalid assurance mode")
    links = dict(schema=SCHEMA, policy_sha256=SHA, clock_fingerprint=c["expected_clock"],
                 request_fingerprint=c["expected_request"], binding_sha256=a["expected_binding_sha256"],
                 timing_fingerprint=a["expected_timing"], revocation_fingerprint=a["expected_revocation"])
    if (type(extra) is not dict or set(extra) != set(links) | {"phase_offset_ns", "root_dispersion_ns"}
            or any(extra[k] != v for k, v in links.items())
            or type(expected_extra) is not str or fp(extra) != expected_extra):
        raise ValueError("Unbound measurements")
    phase = _integer(extra["phase_offset_ns"], -(2**63))
    dispersion = _integer(extra["root_dispersion_ns"])
    for k in ("timing", "revocation_evidence", "revocation_bytes"):
        if not a.get(k):
            raise ValueError("Missing trust inputs")
    parent = clock.review(**c)
    if (parent["report_fingerprint"] != fp({k:v for k,v in parent.items() if k != "report_fingerprint"})
            or parent["operational_authorization"] is not False
            or parent["observation_clock_started"] is not False):
        raise ValueError("Invalid parent")
    out.update(parent_fingerprint=parent["report_fingerprint"], evidence_fingerprint=expected_extra)
    # The clock adapter exposes only a digest. Reopen the same synthetic review
    # and require identical results before using its internal V2 metadata.
    review = binding.review_evidence_assurance_v1(**a)
    if (review["report_fingerprint"] != parent["assurance_fingerprint"]
            or fp({k:v for k,v in review.items() if k != "report_fingerprint"}) != review["report_fingerprint"]):
        raise ValueError("Assurance replay mismatch")
    trust = review["trust_review"]
    if trust["fixture_decision"] != "SYNTHETIC_ELIGIBLE":
        raise ValueError("Invalid trust evidence")
    b = trust["binding_report"]
    t = a["timing"]
    window = binding._synthetic_timing_window(b, t, a["expected_timing"])
    if (window != trust["timing"] or trust["timing_evidence"] != a["expected_timing"]
            or trust["revocation_evidence"] != a["expected_revocation"]):
        raise ValueError("Trust anchors changed")
    e = c["evidence"]
    capture = _ns(b["manifest"]["captured_at"])
    if not e["start_utc_ns"] <= capture <= e["end_utc_ns"]:
        raise ValueError("Clock sample does not span capture")
    reports = trust["revocation_reports"]
    if not reports or [r["reference_utc"] for r in reports] != window["reference_instants"]:
        raise ValueError("Missing OCSP endpoint")
    age = max(_integer(r[k]) for r in reports for k in ("status_age_seconds", "produced_age_seconds"))
    metrics = dict(sync_age_ns=_integer(parent["sync_age_ns"]),
                   absolute_phase_offset_ns=abs(phase), root_dispersion_ns=dispersion,
                   elapsed_difference_ns=abs(e["end_utc_ns"] - e["start_utc_ns"] - parent["elapsed_ns"]),
                   conservative_uncertainty_ms=_integer(b["external_timestamp"]["conservative_uncertainty_ms"]),
                   capture_to_signed_upper_ns=_integer(_ns(window["signed_upper_utc"]) - capture),
                   capture_to_receipt_upper_ns=_integer(_ns(t["receipt_upper_utc"]) - capture),
                   ocsp_age_seconds=age)
    reasons = list(parent["reasons"])
    if parent["fixture_decision"] != "SYNTHETIC_CHECKS_PASSED":
        reasons.append("CLOCK_OR_LEVEL_1_BLOCKED")
    reasons.extend(k for k, limit in limits.items() if metrics[k] > limit)
    out.update(metrics=metrics, reasons=reasons,
               fixture_decision="QUARANTINE" if reasons else "SYNTHETIC_TIMING_PASS")


def review(*, clock_inputs=None, evidence=None, expected_evidence=None, fixture_mode=False):
    if fixture_mode is not True:
        raise PermissionError("Q1 synthetic fixtures only")
    out = dict.fromkeys(l1.AUTHORIZATION_FIELDS, False)
    out.update(schema=SCHEMA, policy_sha256=SHA, scope="OFFLINE_SYNTHETIC_ONLY",
               fixture_decision="REJECT", reasons=["INVALID_OR_MISSING_EVIDENCE"],
               actual_assurance_level=None, independent_receipt_time_verified=False,
               actual_clock_verified=False, operational_authorization=False,
               observation_clock_started=False, eligible=False, ranking_credit=False,
               late_auto_acceptance=False, budget_usd=0)
    try:
        _evaluate(clock_inputs, evidence, expected_evidence, out)
    except (ValueError, KeyError, TypeError, OSError, OverflowError, AttributeError, RuntimeError):
        pass
    out["report_fingerprint"] = fp(out)
    return out
