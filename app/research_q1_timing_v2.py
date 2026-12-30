"""Explicit offline local receipt profile. No native or fallback entry point."""
import json
from hashlib import sha256
from app import research_local_receipt_v1 as local
from app import research_q1_timing_v1 as parent

SCHEMA = "Q1_OPERATIONAL_TIMING_POLICY_V2"
SHA = "55e2b711784576d52cae31a54f55c984c116256e38cc86285b2a7061ca1ae22e"
PROFILE = "RESTRICTED_LEVEL_1_LOCAL_RECEIPT"
PURPOSE = "PERSONAL_NONCOMMERCIAL"
PASS = "SYNTHETIC_LOCAL_TIMING_PASS"
SAMPLES = ("start_utc_ns", "end_utc_ns", "start_monotonic_ns", "end_monotonic_ns")


def policy():
    def read(name):
        return (parent.l1.DOCS / name).read_bytes().replace(b"\r\n", b"\n")

    raw = read(SCHEMA + ".json")
    if sha256(raw).hexdigest() != SHA or SHA != local.POLICY_SHA:
        raise ValueError("V2 integrity")
    p = json.loads(raw)
    proposal = read("Q1_RESTRICTED_RESEARCH_EVIDENCE_POLICY_V2_PROPOSAL.md")
    if not (sha256(proposal).hexdigest() == p["proposal_sha256_normalized"]
            and p["parent_q1_v1_sha256"] == parent.SHA
            and p["restricted_level_1_sha256"] == parent.l1.POLICY_SHA
            and p["limits"] == parent.policy()["limits"]
            and p["profile"] == PROFILE == local.PROFILE and p["purpose"] == PURPOSE):
        raise ValueError("Changed policy anchors")
    return p


def _check(report, decisions, digest):
    if (report["fixture_decision"] not in decisions
            or report["report_fingerprint"] != digest({
                k: v for k, v in report.items() if k != "report_fingerprint"})
            or report["actual_assurance_level"] is not None
            or any(report[k] is not False for k in (
                "operational_authorization", "observation_clock_started", "eligible",
                "ranking_credit", "independent_receipt_time_verified", "actual_clock_verified"))):
        raise ValueError("Invalid component review")


def _evaluate(out, v1_inputs, record, envelope, expected):
    limits = policy()["limits"]
    if type(v1_inputs) is not dict or v1_inputs["fixture_mode"] is not True:
        raise ValueError("Synthetic inputs required")
    c = v1_inputs["clock_inputs"]
    a = c["assurance_inputs"]
    t = a["timing"]
    proof = a["qualified_freetsa_proof"]
    if (type(proof) is not dict or set(proof) != {"query.tsq", "reply.tsr"}
            or c["request"]["level"] != "LEVEL_1" or a["requested_level"] != "LEVEL_1"
            or c["request"]["scope"] != PURPOSE or a["expected_binding_sha256"] != t["binding_sha256"]):
        raise ValueError("Invalid profile or proof")
    anchors = dict(profile=PROFILE, purpose=PURPOSE, policy_sha256=SHA,
                   evidence=parent.fp(v1_inputs["evidence"]), receipt=local.fp(record),
                   clock=local.fp(envelope))
    if type(expected) is not str or expected != local.fp(anchors):
        raise ValueError("Unbound receipt bundle")
    result = local.review(
        record=record, expected_receipt=anchors["receipt"], expected_capture=t["binding_sha256"],
        query_bytes=proof["query.tsq"], reply_bytes=proof["reply.tsr"],
        expected_query=t["query_sha256"], expected_reply=t["reply_sha256"],
        clock=envelope, expected_clock=anchors["clock"], fixture_mode=True,
        profile=PROFILE, purpose=PURPOSE)
    _check(result, ("SYNTHETIC_RECEIPT_CHECKS_PASSED", "QUARANTINE"), local.fp)
    if (any(envelope[k] != c["evidence"][k] for k in SAMPLES)
            or not record["continuity_id"].strip() or not record["uncertainty_ns"]
            or record["start_monotonic_ns"] >= record["end_monotonic_ns"]
            or record["start_utc_ns"] >= record["end_utc_ns"]
            or record["start_utc_ns"] < parent._ns(t["capture_upper_utc"])
            or record["lower_utc_ns"] // 1000 * 1000 != parent._ns(t["receipt_lower_utc"])
            or (record["upper_utc_ns"] + 999) // 1000 * 1000 != parent._ns(t["receipt_upper_utc"])):
        raise ValueError("Clock or timing mismatch")

    # V1 replays Level 1, capture, RFC3161 and both OCSP endpoints.
    base = parent.review(**v1_inputs)
    _check(base, ("SYNTHETIC_TIMING_PASS", "QUARANTINE"), parent.fp)
    m = base["metrics"]
    capture = parent._ns(t["receipt_upper_utc"]) - m["capture_to_receipt_upper_ns"]
    if capture != envelope["capture_utc_ns"] or set(m) != set(limits):
        raise ValueError("Different capture or missing metric")
    reasons = set(base["reasons"] + result["reasons"])
    reasons.update(k for k in limits if m[k] > limits[k])
    if "QUARANTINE" in (base["fixture_decision"], result["fixture_decision"]) and not reasons:
        reasons.add("PARENT_BLOCKED")
    out.update(fixture_decision="QUARANTINE" if reasons else PASS, reasons=sorted(reasons),
               metrics=dict(m), bundle_fingerprint=expected, binding_sha256=t["binding_sha256"],
               receipt_lower_utc_ns=record["lower_utc_ns"], receipt_upper_utc_ns=record["upper_utc_ns"],
               receipt_report=result["report_fingerprint"], parent_report=base["report_fingerprint"])


def review(*, profile=None, purpose=None, v1_inputs=None, record=None, envelope=None,
           expected_bundle=None, fixture_mode=False):
    if fixture_mode is not True:
        raise PermissionError("V2 synthetic fixtures only")
    out = dict.fromkeys(parent.l1.AUTHORIZATION_FIELDS, False)
    out.update(schema=SCHEMA, policy_sha256=SHA, profile=PROFILE, purpose=PURPOSE,
               scope="OFFLINE_SYNTHETIC_ONLY", receipt_evidence_type="LOCAL_COMPLETE_RESPONSE",
               fixture_decision="REJECT", reasons=["INVALID_OR_MISSING_EVIDENCE"],
               actual_assurance_level=None, independent_receipt_time_verified=False,
               actual_clock_verified=False, independent_utc_verified=False, external_audit_verified=False,
               provider_audit_verified=False, security_audit_verified=False, level_2_qualified=False,
               native_qualification=False, operational_authorization=False, observation_clock_started=False,
               separate_operational_approval_required=True, eligible=False, ranking_credit=False,
               automatic_downgrade=False, late_auto_acceptance=False, budget_usd=0)
    if type(profile) is str and profile == PROFILE and type(purpose) is str and purpose == PURPOSE:
        try:
            _evaluate(out, v1_inputs, record, envelope, expected_bundle)
        except (ValueError, LookupError, TypeError, OSError, OverflowError, AttributeError, RuntimeError):
            pass
    out["report_fingerprint"] = local.fp(out)
    return out
