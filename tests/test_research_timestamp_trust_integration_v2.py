"""Version 2 synthetic trust integration acceptance."""

from copy import deepcopy
from datetime import datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path

import pytest

from tests.test_research_timestamp_ocsp import material
from tests.test_research_timestamp_trust_integration import archived_args

from app import research_timestamp_binding as binding
from app import research_timestamp_verification as verifier

fp = binding.protocol_fingerprint

PARENT = json.loads(
    Path("docs/O7_FREETSA_TRUST_POLICY_V1.json")
    .read_text(encoding="utf-8")
)

AMENDMENT = json.loads(
    Path("docs/O7_FREETSA_TRUST_POLICY_V2.json")
    .read_text(encoding="utf-8")
)


def test_real_archived_binding_missing_evidence(archived_args):
    args = dict(archived_args)
    parent = args.pop("policy")

    result = binding.review_trust_bound_capture_v2(
        parent_policy=parent,
        amendment=AMENDMENT,
        **args
    )

    assert result["fixture_decision"] == "BLOCKED"
    assert set(result["reasons"]) == {
        "MISSING_TIMING_EVIDENCE",
        "MISSING_REVOCATION_EVIDENCE"
    }
    assert result["operational_authorization"] is False


@pytest.fixture
def args(material, monkeypatch):
    local = material["args"]
    response = material["no_next"]

    reference = datetime.fromisoformat(
        local["reference_utc"].replace("Z", "+00:00")
    )

    manifest = {
        "captured_at": (
            reference - timedelta(seconds=4)
        ).isoformat()
    }

    digest = fp(manifest)

    proof = {
        "query.tsq": b"synthetic query",
        "reply.tsr": b"synthetic reply"
    }

    metadata = {
        "query_sha256": sha256(proof["query.tsq"]).hexdigest(),
        "reply_sha256": sha256(proof["reply.tsr"]).hexdigest(),
        "signed_timestamp_utc": (
            reference - timedelta(seconds=2)
        ).isoformat(),
        "conservative_uncertainty_ms": 501
    }

    report = {
        "manifest": manifest,
        "binding_sha256": digest,
        "external_timestamp": metadata,
        "synthetic_binding_verified": True
    }

    def local_binding(**kwargs):
        assert kwargs["fixture_mode"] is True
        return deepcopy(report)

    def local_ocsp(**kwargs):
        assert kwargs["fixture_mode"] is True

        raw = kwargs["response"]

        if sha256(raw).hexdigest() != kwargs["expected_response_sha256"]:
            raise ValueError("Response anchor mismatch")

        # Actual locally signed OCSP verification, not a success stub.
        verified = verifier._verify_ocsp_without_next_update_fixture(
            parent_policy=kwargs["parent_policy"],
            amendment=kwargs["amendment"],
            ca=local["ca"],
            certificate=local["certificate"],
            response=raw,
            reference_utc=kwargs["reference_utc"],
            fixture_mode=True
        )

        verified["trust_policy"] = verifier.TRUST_POLICY_V2
        return verified

    monkeypatch.setattr(
        binding, "verify_qualified_binding_metadata", local_binding
    )

    monkeypatch.setattr(
        verifier,
        "verify_qualified_ocsp_without_next_update_v2",
        local_ocsp
    )

    timing = {
        "scope": "SYNTHETIC_TIMING_DECLARATION_ONLY",
        "binding_sha256": digest,
        "query_sha256": metadata["query_sha256"],
        "reply_sha256": metadata["reply_sha256"],
        "capture_upper_utc": (
            reference - timedelta(seconds=3)
        ).isoformat(),
        "receipt_lower_utc": (
            reference + timedelta(milliseconds=100)
        ).isoformat(),
        "receipt_upper_utc": (
            reference + timedelta(milliseconds=900)
        ).isoformat(),
        "deadline_utc": (
            reference + timedelta(seconds=5)
        ).isoformat()
    }

    evidence = {
        "method": "OCSP_WITHOUT_NEXT_UPDATE_V2",
        "trust_policy": verifier.TRUST_POLICY_V2,
        "binding_sha256": digest,
        "reply_sha256": metadata["reply_sha256"],
        "proof_sha256": sha256(response).hexdigest()
    }

    return dict(
        parent_policy=deepcopy(PARENT),
        amendment=deepcopy(AMENDMENT),
        path="synthetic fixture",
        expected_snapshot_fingerprint="a" * 64,
        expected_head_fingerprint="b" * 64,
        expected_binding_sha256=digest,
        qualified_freetsa_proof=proof,
        timing=timing,
        expected_timing=fp(timing),
        revocation_evidence=evidence,
        expected_revocation=fp(evidence),
        revocation_bytes=response,
        fixture_mode=True
    )


def test_synthetic_integration(args):
    result = binding.review_trust_bound_capture_v2(**args)

    assert result["fixture_decision"] == "SYNTHETIC_ELIGIBLE"
    assert len(result["revocation_reports"]) == 2
    assert result["capture_timing_verified"] is False
    assert result["current_revocation_certified"] is False
    assert result["operational_authorization"] is False

    expected = result.pop("report_fingerprint")
    assert fp(result) == expected


def test_altered_amendment(args):
    args["amendment"]["maximum_status_age_seconds"] = 61

    with pytest.raises(ValueError):
        binding.review_trust_bound_capture_v2(**args)


def test_wrong_timing_anchor(args):
    args["expected_timing"] = "0" * 64

    with pytest.raises(ValueError):
        binding.review_trust_bound_capture_v2(**args)


def test_wrong_revocation_anchor(args):
    args["expected_revocation"] = "0" * 64

    with pytest.raises(ValueError):
        binding.review_trust_bound_capture_v2(**args)


@pytest.mark.parametrize("field", [
    "method", "trust_policy", "binding_sha256", "reply_sha256"
])
def test_reanchored_wrong_evidence(args, field):
    args["revocation_evidence"][field] = "INVALID"
    args["expected_revocation"] = fp(args["revocation_evidence"])

    with pytest.raises(ValueError):
        binding.review_trust_bound_capture_v2(**args)


def test_response_substitution(args):
    args["revocation_bytes"] += b"x"

    with pytest.raises(ValueError):
        binding.review_trust_bound_capture_v2(**args)


def test_stale_receipt(args):
    timing = args["timing"]

    for key in (
        "receipt_lower_utc", "receipt_upper_utc", "deadline_utc"
    ):
        timing[key] = (
            datetime.fromisoformat(timing[key])
            + timedelta(seconds=61)
        ).isoformat()

    args["expected_timing"] = fp(timing)

    with pytest.raises(ValueError):
        binding.review_trust_bound_capture_v2(**args)


def test_missing_revocation(args):
    args["revocation_bytes"] = None

    result = binding.review_trust_bound_capture_v2(**args)

    assert result["fixture_decision"] == "BLOCKED"
    assert result["operational_authorization"] is False


def test_unconfirmed_revocation_report(args, monkeypatch):
    monkeypatch.setattr(
        verifier,
        "verify_qualified_ocsp_without_next_update_v2",
        lambda **kwargs: {
            "certificate_status_at_reference_verified": False
        }
    )

    with pytest.raises(ValueError):
        binding.review_trust_bound_capture_v2(**args)


def test_nonfixture_rejected(args):
    args["fixture_mode"] = False

    with pytest.raises(PermissionError):
        binding.review_trust_bound_capture_v2(**args)
