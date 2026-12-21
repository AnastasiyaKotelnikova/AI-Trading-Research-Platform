"""Offline O7-A synthetic binding. No operational trust or timestamp submission."""
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from app.research_prospective_protocol import protocol_fingerprint, AUTHORIZATION_FIELDS
from app.research_timestamp_verification import (
    _openssl, _check, verify_fixture_timestamp, verify_qualified_timestamp,
)


def _digest(value):
    if type(value) is not str or not re.fullmatch("[0-9a-f]{64}", value):
        raise ValueError("Explicit SHA-256 anchor required")
    return value


def _store(**kwargs):
    from app.research_prospective_capture import verify_capture_store
    return verify_capture_store(**kwargs)


def _manifest(path, snapshot, head, fixture_mode):
    if fixture_mode is not True:
        raise PermissionError("Synthetic fixture mode required")
    store = _store(path=path, expected_snapshot_fingerprint=_digest(snapshot),
                   expected_head_fingerprint=_digest(head), fixture_mode=True)
    chain = store["evidence_verification"]
    records = store["records"]
    if (not records or store["status"] != "SYNTHETIC_CAPTURE_STORE_VERIFIED"
            or store["fixture_mode"] is not True
            or chain["chain_verified"] is not True
            or chain["external_snapshot_anchor_checked"] is not True
            or chain["external_head_anchor_checked"] is not True
            or store["snapshot_fingerprint"] != snapshot
            or not head == store["head_fingerprint"] == chain["head_fingerprint"]
            == records[-1]["record_fingerprint"]
            or not len(records) == store["record_count"] == chain["record_count"]):
        raise ValueError("Incomplete or inconsistent capture verification")
    last = records[-1]["payload"]
    return {
        "schema": "O7A_SYNTHETIC_CHAIN_V1",
        "snapshot_fingerprint": snapshot, "head_fingerprint": head,
        "sequence": len(records), "session": last["session"],
        "status": last["status"], "captured_at": last["captured_at"],
    }


def prepare_binding(*, path, expected_snapshot_fingerprint,
                    expected_head_fingerprint, fixture_mode=False):
    """Return the canonical bytes for an offline test signer."""
    manifest = _manifest(path, expected_snapshot_fingerprint,
                         expected_head_fingerprint, fixture_mode)
    return json.dumps(manifest, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def verify_binding(*, path, expected_snapshot_fingerprint, expected_head_fingerprint,
                   expected_binding_sha256, local_test_proof=None,
                   qualified_freetsa_proof=None, fixture_mode=False):
    """Reconstruct SQLite evidence. Both timestamp proof modes are synthetic only."""
    if local_test_proof is not None and qualified_freetsa_proof is not None:
        raise ValueError("Multiple timestamp proof modes")
    manifest = _manifest(path, expected_snapshot_fingerprint,
                         expected_head_fingerprint, fixture_mode)
    digest = protocol_fingerprint(manifest)
    if _digest(expected_binding_sha256) != digest:
        raise ValueError("Binding fingerprint mismatch")
    external = None
    if qualified_freetsa_proof is not None:
        if (type(qualified_freetsa_proof) is not dict
                or set(qualified_freetsa_proof) != {"query.tsq", "reply.tsr"}):
            raise ValueError("Invalid qualified timestamp proof inventory")
        external = verify_qualified_timestamp(
            expected_sha256=digest, query=qualified_freetsa_proof["query.tsq"],
            reply=qualified_freetsa_proof["reply.tsr"], fixture_mode=True)
        source = "QUALIFIED_FREETSA_SIGNER"
    elif local_test_proof is None:
        # The existing qualification fixture contains a different imprint.
        verify_fixture_timestamp(expected_sha256=digest, fixture_mode=True)
        source = "QUALIFICATION_FIXTURE"
    else:
        names = ("root.pem", "query.tsq", "reply.tsr")
        if type(local_test_proof) is not dict or set(local_test_proof) != set(names):
            raise ValueError("Invalid local proof inventory")
        exe = _openssl()
        with TemporaryDirectory() as folder:
            for name in names:
                blob = local_test_proof[name]
                if type(blob) is not bytes or not 0 < len(blob) <= 1048576:
                    raise ValueError("Invalid local proof bytes")
                (Path(folder) / name).write_bytes(blob)
            for option, value in (("-queryfile", "query.tsq"), ("-digest", digest)):
                output = _check(exe, folder, "ts", "-verify", option, value,
                                "-in", "reply.tsr", "-CAfile", "root.pem")
                if output.strip() != b"Verification: OK":
                    raise ValueError("Unconfirmed timestamp")
        source = "LOCAL_TEST_SIGNER"
    report = {
        **{key: False for key in AUTHORIZATION_FIELDS},
        "scope": "SYNTHETIC_FIXTURE_ONLY", "proof_source": source,
        "manifest": manifest, "binding_sha256": digest,
        "synthetic_binding_verified": True, "trusted_timestamp_established": False,
        "capture_timing_verified": False, "operational_trust_accepted": False,
        "operational_authorization": False, "collection_authorized": False,
        "execution_authorized": False, "observation_clock_started": False,
    }
    if external is not None:
        report["external_timestamp"] = external
    report["report_fingerprint"] = protocol_fingerprint(report)
    return report



def verify_qualified_binding_metadata(
    *, policy, path,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    expected_binding_sha256,
    qualified_freetsa_proof,
    fixture_mode=False
):
    """Reconstruct the capture chain and verify signed token metadata."""
    from app.research_timestamp_verification import (
        verify_qualified_timestamp_metadata
    )

    manifest = _manifest(
        path,
        expected_snapshot_fingerprint,
        expected_head_fingerprint,
        fixture_mode
    )

    digest = protocol_fingerprint(manifest)

    if _digest(expected_binding_sha256) != digest:
        raise ValueError("Binding fingerprint mismatch")

    if (
        type(qualified_freetsa_proof) is not dict
        or set(qualified_freetsa_proof) != {
            "query.tsq", "reply.tsr"
        }
    ):
        raise ValueError("Invalid timestamp proof inventory")

    metadata = verify_qualified_timestamp_metadata(
        policy=policy,
        expected_sha256=digest,
        query=qualified_freetsa_proof["query.tsq"],
        reply=qualified_freetsa_proof["reply.tsr"],
        fixture_mode=fixture_mode
    )

    result = {
        **{key: False for key in AUTHORIZATION_FIELDS},
        "scope": "SYNTHETIC_TRUST_BINDING_ONLY",
        "manifest": manifest,
        "binding_sha256": digest,
        "external_timestamp": metadata,
        "synthetic_binding_verified": True,
        "trusted_timestamp_established": False,
        "capture_timing_verified": False,
        "operational_trust_accepted": False,
        "operational_authorization": False,
        "observation_clock_started": False
    }

    result["report_fingerprint"] = protocol_fingerprint(result)
    return result


def _trust_utc(value):
    from datetime import datetime, timedelta

    if (
        type(value) is not str
        or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T"
            r"[0-9]{2}:[0-9]{2}:[0-9]{2}"
            r"(?:\.[0-9]{1,6})?(?:Z|\+00:00)",
            value
        )
    ):
        raise ValueError("Explicit UTC timing value required")

    parsed = datetime.fromisoformat(
        value.replace("Z", "+00:00")
    )

    if parsed.utcoffset() != timedelta(0):
        raise ValueError("UTC timing required")

    return parsed


def _synthetic_timing_window(binding_report, timing, expected_timing):
    from datetime import timedelta

    metadata = binding_report["external_timestamp"]

    if (
        type(timing) is not dict
        or set(timing) != {
            "scope", "binding_sha256",
            "query_sha256", "reply_sha256",
            "capture_upper_utc",
            "receipt_lower_utc", "receipt_upper_utc",
            "deadline_utc"
        }
        or timing["scope"] != "SYNTHETIC_TIMING_DECLARATION_ONLY"
        or protocol_fingerprint(timing) != expected_timing
    ):
        raise ValueError("Invalid timing evidence anchor")

    if (
        timing["binding_sha256"] != binding_report["binding_sha256"]
        or timing["query_sha256"] != metadata["query_sha256"]
        or timing["reply_sha256"] != metadata["reply_sha256"]
    ):
        raise ValueError("Timing proof binding mismatch")

    claimed_capture = _trust_utc(
        binding_report["manifest"]["captured_at"]
    )
    capture_upper = _trust_utc(timing["capture_upper_utc"])
    receipt_lower = _trust_utc(timing["receipt_lower_utc"])
    receipt_upper = _trust_utc(timing["receipt_upper_utc"])
    deadline = _trust_utc(timing["deadline_utc"])

    signed = _trust_utc(metadata["signed_timestamp_utc"])

    uncertainty = timedelta(
        milliseconds=metadata["conservative_uncertainty_ms"]
    )

    signed_lower = signed - uncertainty
    signed_upper = signed + uncertainty

    if not (
        claimed_capture <= capture_upper <= signed_lower
        and signed_upper <= deadline
        and receipt_lower <= receipt_upper
        and signed_lower <= receipt_upper <= deadline
    ):
        raise ValueError("Conservative timing window rejected")

    # Check revocation at conservative whole-second endpoints.
    lower = receipt_lower.replace(microsecond=0)
    upper = receipt_upper.replace(microsecond=0)

    if receipt_upper.microsecond:
        upper += timedelta(seconds=1)

    references = sorted({
        lower.strftime("%Y-%m-%dT%H:%M:%SZ"),
        upper.strftime("%Y-%m-%dT%H:%M:%SZ")
    })

    return {
        "signed_lower_utc": signed_lower.isoformat(),
        "signed_upper_utc": signed_upper.isoformat(),
        "reference_instants": references,
        "synthetic_timing_declarations_satisfied": True,
        "independent_receipt_timing_verified": False
    }


def review_trust_bound_capture(
    *, policy, path,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    expected_binding_sha256,
    qualified_freetsa_proof,
    timing=None, expected_timing=None,
    revocation_evidence=None, expected_revocation=None,
    revocation_bytes=None,
    fixture_mode=False
):
    """Fail-closed synthetic trust integration. No operational verdict."""
    from app.research_timestamp_verification import (
        verify_qualified_crl_freshness,
        verify_qualified_ocsp_freshness
    )

    bound = verify_qualified_binding_metadata(
        policy=policy,
        path=path,
        expected_snapshot_fingerprint=expected_snapshot_fingerprint,
        expected_head_fingerprint=expected_head_fingerprint,
        expected_binding_sha256=expected_binding_sha256,
        qualified_freetsa_proof=qualified_freetsa_proof,
        fixture_mode=fixture_mode
    )

    result = {
        **{key: False for key in AUTHORIZATION_FIELDS},
        "scope": "SYNTHETIC_TRUST_REVIEW_ONLY",
        "binding_report": bound,
        "fixture_decision": "BLOCKED",
        "reasons": [],
        "timing": None,
        "revocation_reports": [],
        "trusted_timestamp_established": False,
        "capture_timing_verified": False,
        "current_revocation_certified": False,
        "operational_trust_accepted": False,
        "operational_authorization": False,
        "observation_clock_started": False
    }

    if timing is None or expected_timing is None:
        result["reasons"].append("MISSING_TIMING_EVIDENCE")

    if (
        revocation_evidence is None
        or expected_revocation is None
        or revocation_bytes is None
    ):
        result["reasons"].append("MISSING_REVOCATION_EVIDENCE")

    if result["reasons"]:
        result["report_fingerprint"] = protocol_fingerprint(result)
        return result

    window = _synthetic_timing_window(
        bound, timing, expected_timing
    )

    metadata = bound["external_timestamp"]

    if (
        type(revocation_evidence) is not dict
        or set(revocation_evidence) != {
            "method", "binding_sha256", "reply_sha256",
            "proof_sha256", "freshness_rule",
            "expected_freshness_rule"
        }
        or protocol_fingerprint(revocation_evidence)
        != expected_revocation
        or revocation_evidence["binding_sha256"]
        != bound["binding_sha256"]
        or revocation_evidence["reply_sha256"]
        != metadata["reply_sha256"]
    ):
        raise ValueError("Revocation evidence binding mismatch")

    method = revocation_evidence["method"]

    if method not in ("CRL", "OCSP"):
        raise ValueError("Unsupported revocation method")

    reports = []

    for reference in window["reference_instants"]:
        common = dict(
            policy=policy,
            reference_utc=reference,
            freshness_rule=revocation_evidence["freshness_rule"],
            expected_freshness_rule=revocation_evidence[
                "expected_freshness_rule"
            ],
            fixture_mode=True
        )

        if method == "CRL":
            report = verify_qualified_crl_freshness(
                crl=revocation_bytes,
                expected_crl_sha256=revocation_evidence["proof_sha256"],
                **common
            )
        else:
            report = verify_qualified_ocsp_freshness(
                response=revocation_bytes,
                expected_response_sha256=revocation_evidence[
                    "proof_sha256"
                ],
                **common
            )

        if (
            report["certificate_status_at_reference_verified"] is not True
            or report["reference_utc"] != reference
        ):
            raise ValueError("Revocation reference not confirmed")

        reports.append(report)

    result["timing"] = window
    result["timing_evidence"] = expected_timing
    result["revocation_evidence"] = expected_revocation
    result["revocation_reports"] = reports
    result["fixture_decision"] = "SYNTHETIC_ELIGIBLE"
    result["report_fingerprint"] = protocol_fingerprint(result)

    return result



def review_trust_bound_capture_v2(
    *, parent_policy, amendment, path,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    expected_binding_sha256,
    qualified_freetsa_proof,
    timing=None, expected_timing=None,
    revocation_evidence=None, expected_revocation=None,
    revocation_bytes=None,
    fixture_mode=False
):
    """Synthetic capture-bound review using the explicit V2 OCSP profile."""
    from app.research_timestamp_verification import (
        _validate_trust_policy_v2,
        verify_qualified_ocsp_without_next_update_v2,
        TRUST_POLICY_V1, TRUST_POLICY_V2
    )

    if fixture_mode is not True:
        raise PermissionError("Synthetic fixture mode required")

    _validate_trust_policy_v2(parent_policy, amendment)

    bound = verify_qualified_binding_metadata(
        policy=parent_policy,
        path=path,
        expected_snapshot_fingerprint=expected_snapshot_fingerprint,
        expected_head_fingerprint=expected_head_fingerprint,
        expected_binding_sha256=expected_binding_sha256,
        qualified_freetsa_proof=qualified_freetsa_proof,
        fixture_mode=True
    )

    if (
        bound["synthetic_binding_verified"] is not True
        or bound["binding_sha256"] != expected_binding_sha256
    ):
        raise ValueError("Capture binding not verified")

    result = {
        **{key: False for key in AUTHORIZATION_FIELDS},
        "scope": "SYNTHETIC_TRUST_REVIEW_V2_ONLY",
        "trust_policy": TRUST_POLICY_V2,
        "parent_trust_policy": TRUST_POLICY_V1,
        "binding_report": bound,
        "fixture_decision": "BLOCKED",
        "reasons": [],
        "timing": None,
        "revocation_reports": [],
        "signed_expiry_established": False,
        "request_nonce_binding_established": False,
        "trusted_timestamp_established": False,
        "capture_timing_verified": False,
        "current_revocation_certified": False,
        "operational_trust_accepted": False,
        "operational_authorization": False,
        "observation_clock_started": False
    }

    if timing is None or expected_timing is None:
        result["reasons"].append("MISSING_TIMING_EVIDENCE")

    if (
        revocation_evidence is None
        or expected_revocation is None
        or revocation_bytes is None
    ):
        result["reasons"].append("MISSING_REVOCATION_EVIDENCE")

    if result["reasons"]:
        result["report_fingerprint"] = protocol_fingerprint(result)
        return result

    window = _synthetic_timing_window(bound, timing, expected_timing)
    metadata = bound["external_timestamp"]

    if (
        type(revocation_evidence) is not dict
        or set(revocation_evidence) != {
            "method", "trust_policy", "binding_sha256",
            "reply_sha256", "proof_sha256"
        }
        or protocol_fingerprint(revocation_evidence)
        != expected_revocation
        or revocation_evidence["method"]
        != "OCSP_WITHOUT_NEXT_UPDATE_V2"
        or revocation_evidence["trust_policy"] != TRUST_POLICY_V2
        or revocation_evidence["binding_sha256"]
        != bound["binding_sha256"]
        or revocation_evidence["reply_sha256"]
        != metadata["reply_sha256"]
    ):
        raise ValueError("Invalid Version 2 revocation evidence binding")

    reports = []

    for reference in window["reference_instants"]:
        report = verify_qualified_ocsp_without_next_update_v2(
            parent_policy=parent_policy,
            amendment=amendment,
            response=revocation_bytes,
            expected_response_sha256=revocation_evidence["proof_sha256"],
            reference_utc=reference,
            fixture_mode=True
        )

        if (
            report.get("certificate_status_at_reference_verified") is not True
            or report.get("trust_policy") != TRUST_POLICY_V2
            or report.get("reference_utc") != reference
            or report.get("response_sha256")
            != revocation_evidence["proof_sha256"]
            or report.get("signed_expiry_established") is not False
            or report.get("request_nonce_binding_established") is not False
            or type(report.get("status_age_seconds")) is not int
            or type(report.get("produced_age_seconds")) is not int
            or not 0 <= report["status_age_seconds"] <= 60
            or not 0 <= report["produced_age_seconds"] <= 60
            or report.get("operational_authorization") is not False
        ):
            raise ValueError("Version 2 revocation reference unconfirmed")

        reports.append(report)

    result["timing"] = window
    result["timing_evidence"] = expected_timing
    result["revocation_evidence"] = expected_revocation
    result["revocation_reports"] = reports
    result["fixture_decision"] = "SYNTHETIC_ELIGIBLE"
    result["report_fingerprint"] = protocol_fingerprint(result)

    return result

ASSURANCE_POLICY_V1_FINGERPRINT = '825248ba7328bbb9f4347f7d6026a9bc863eb646a962ba2d2daea5d1092bd5cb'


# O7-A versioned assurance classification. No operational authorization.
def review_evidence_assurance_v1(*, requested_level, declarations,
                                 expected_declarations, fixture_mode=False,
                                 **trust_args):
    """Classify synthetic preparation only; never certify actual evidence."""
    from hashlib import sha256
    if fixture_mode is not True:
        raise PermissionError("Synthetic fixture mode required")
    if requested_level not in ("LEVEL_1", "LEVEL_2"):
        raise ValueError("Explicit assurance level required")
    root = Path(__file__).resolve().parents[1]
    policy = json.loads((root / "docs/O7_A_EVIDENCE_ASSURANCE_V1.json").read_text(encoding="utf-8"))
    if protocol_fingerprint(policy) != ASSURANCE_POLICY_V1_FINGERPRINT:
        raise ValueError("Assurance policy fingerprint mismatch")
    if sha256((root / "docs/OPERATIONAL_RESEARCH_CONTRACT.md").read_bytes()).hexdigest() != policy["parent_contract_sha256"]:
        raise ValueError("Parent contract mismatch")
    common = policy["common_requirements"]
    strong = policy["level_2_additional_requirements"]
    if (type(declarations) is not dict
            or set(declarations) != {"scope", "requested_level", "binding_sha256", "policy_fingerprint", "checks"}
            or declarations["scope"] != "SYNTHETIC_ASSURANCE_DECLARATIONS_ONLY"
            or declarations["requested_level"] != requested_level
            or declarations["policy_fingerprint"] != ASSURANCE_POLICY_V1_FINGERPRINT
            or declarations["binding_sha256"] != trust_args.get("expected_binding_sha256")
            or protocol_fingerprint(declarations) != _digest(expected_declarations)):
        raise ValueError("Assurance declaration binding mismatch")
    checks = declarations["checks"]
    if (type(checks) is not dict or set(checks) != set(common + strong)
            or any(type(value) is not bool for value in checks.values())):
        raise ValueError("Invalid assurance declaration inventory")
    trust = review_trust_bound_capture_v2(fixture_mode=True, **trust_args)
    required = common + (strong if requested_level == "LEVEL_2" else [])
    reasons = [name for name in required if checks[name] is not True]
    if trust["fixture_decision"] != "SYNTHETIC_ELIGIBLE":
        reasons.append("TRUST_REVIEW_BLOCKED")
    result = {
        **{key: False for key in AUTHORIZATION_FIELDS},
        "scope": "SYNTHETIC_ASSURANCE_REVIEW_ONLY",
        "requested_level": requested_level,
        "fixture_decision": "BLOCKED" if reasons else "SYNTHETIC_" + requested_level,
        "reasons": reasons,
        "policy_fingerprint": ASSURANCE_POLICY_V1_FINGERPRINT,
        "declarations_fingerprint": expected_declarations,
        "trust_review": trust,
        "limitations": ["Declarations are synthetic, not independently verified", "Timestamp does not prove market-data receipt", "No actual assurance level certified"],
        "actual_assurance_level": None,
        "independent_receipt_time_verified": False,
        "provider_authenticity_verified": False,
        "capture_timing_verified": False,
        "operational_authorization": False,
        "observation_clock_started": False,
        "collection_authorized": False,
        "execution_authorized": False,
    }
    result["report_fingerprint"] = protocol_fingerprint(result)
    return result
