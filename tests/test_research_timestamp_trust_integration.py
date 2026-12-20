"""Offline capture-bound timestamp trust integration."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

import pytest

from app import research_timestamp_binding as binding
from app import research_timestamp_verification as verifier

fp = binding.protocol_fingerprint

POLICY = json.loads(
    Path("docs/O7_FREETSA_TRUST_POLICY_V1.json")
    .read_text(encoding="utf-8")
)


@pytest.fixture(scope="module")
def archived_args():
    from tests.test_research_timestamp_binding import (
        QualifiedExternalBindingTests
    )

    fixture = QualifiedExternalBindingTests()
    fixture.setUp()

    try:
        fixture.prepare_store()
        yield dict(fixture.args, policy=POLICY)
    finally:
        fixture.doCleanups()


def test_actual_archived_binding(archived_args):
    before = Path(archived_args["path"]).read_bytes()

    result = binding.verify_qualified_binding_metadata(**archived_args)

    assert result["synthetic_binding_verified"] is True
    assert result["external_timestamp"]["signed_accuracy_ms"] == 500
    assert result["capture_timing_verified"] is False
    assert result["operational_authorization"] is False

    assert Path(archived_args["path"]).read_bytes() == before


def test_wrong_binding_anchor(archived_args):
    args = dict(archived_args)
    args["expected_binding_sha256"] = "0" * 64

    with pytest.raises(ValueError):
        binding.verify_qualified_binding_metadata(**args)


def test_altered_timestamp_proof(archived_args):
    args = deepcopy(archived_args)
    args["qualified_freetsa_proof"]["reply.tsr"] = (
        args["qualified_freetsa_proof"]["reply.tsr"][:-1]
    )

    with pytest.raises(ValueError):
        binding.verify_qualified_binding_metadata(**args)


def test_nonfixture_rejected(archived_args):
    args = dict(archived_args)
    args["fixture_mode"] = False

    with pytest.raises(PermissionError):
        binding.review_trust_bound_capture(**args)


def test_missing_evidence_blocks(archived_args):
    result = binding.review_trust_bound_capture(**archived_args)

    assert result["fixture_decision"] == "BLOCKED"
    assert set(result["reasons"]) == {
        "MISSING_TIMING_EVIDENCE",
        "MISSING_REVOCATION_EVIDENCE"
    }
    assert result["operational_authorization"] is False


@pytest.fixture
def sample():
    manifest = {
        "captured_at": "2026-12-20T00:35:00Z"
    }
    digest = fp(manifest)

    metadata = {
        "query_sha256": "b" * 64,
        "reply_sha256": "c" * 64,
        "signed_timestamp_utc": "2026-12-20T00:36:06.882Z",
        "conservative_uncertainty_ms": 501
    }

    report = {
        "manifest": manifest,
        "binding_sha256": digest,
        "external_timestamp": metadata,
        "synthetic_binding_verified": True,
        "operational_authorization": False
    }

    timing = {
        "scope": "SYNTHETIC_TIMING_DECLARATION_ONLY",
        "binding_sha256": digest,
        "query_sha256": metadata["query_sha256"],
        "reply_sha256": metadata["reply_sha256"],
        "capture_upper_utc": "2026-12-20T00:35:01Z",
        "receipt_lower_utc": "2026-12-20T00:36:08.100Z",
        "receipt_upper_utc": "2026-12-20T00:36:08.900Z",
        "deadline_utc": "2026-12-20T00:36:10Z"
    }

    return report, timing


def test_conservative_receipt_references(sample):
    report, timing = sample

    window = binding._synthetic_timing_window(
        report, timing, fp(timing)
    )

    assert window["reference_instants"] == [
        "2026-12-20T00:36:08Z",
        "2026-12-20T00:36:09Z"
    ]
    assert window["independent_receipt_timing_verified"] is False


@pytest.mark.parametrize("defect", [
    "anchor", "reply", "late_capture", "late_signature",
    "late_receipt", "reversed_receipt", "impossible_receipt"
])
def test_invalid_timing(sample, defect):
    report, timing = sample

    if defect == "reply":
        timing["reply_sha256"] = "0" * 64
    elif defect == "late_capture":
        timing["capture_upper_utc"] = "2026-12-20T00:36:07Z"
    elif defect == "late_signature":
        timing["deadline_utc"] = "2026-12-20T00:36:07Z"
    elif defect == "late_receipt":
        timing["receipt_upper_utc"] = "2026-12-20T00:36:11Z"
    elif defect == "reversed_receipt":
        timing["receipt_lower_utc"] = "2026-12-20T00:36:09Z"
    elif defect == "impossible_receipt":
        timing["receipt_lower_utc"] = "2026-12-20T00:36:05Z"
        timing["receipt_upper_utc"] = "2026-12-20T00:36:06Z"

    expected = "0" * 64 if defect == "anchor" else fp(timing)

    with pytest.raises(ValueError):
        binding._synthetic_timing_window(report, timing, expected)


def orchestration_args(sample, monkeypatch, maximum_age):
    report, timing = sample

    # Synthetic substitution limited to the upstream binding report.
    # Actual pinned-certificate CRL verification is still performed.
    monkeypatch.setattr(
        binding,
        "verify_qualified_binding_metadata",
        lambda **kwargs: deepcopy(report)
    )

    with ZipFile(verifier.PROOF) as archive:
        crl = archive.read("crl.pem")

    rule = {
        "scope": "SYNTHETIC_ONLY",
        "maximum_age_seconds": maximum_age
    }

    evidence = {
        "method": "CRL",
        "binding_sha256": report["binding_sha256"],
        "reply_sha256": report["external_timestamp"]["reply_sha256"],
        "proof_sha256": sha256(crl).hexdigest(),
        "freshness_rule": rule,
        "expected_freshness_rule": fp(rule)
    }

    return dict(
        policy=POLICY,
        path="synthetic-orchestration-only",
        expected_snapshot_fingerprint="a" * 64,
        expected_head_fingerprint="b" * 64,
        expected_binding_sha256=report["binding_sha256"],
        qualified_freetsa_proof={},
        timing=timing,
        expected_timing=fp(timing),
        revocation_evidence=evidence,
        expected_revocation=fp(evidence),
        revocation_bytes=crl,
        fixture_mode=True
    )


def test_archived_crl_stale_in_review(sample, monkeypatch):
    args = orchestration_args(sample, monkeypatch, 3600)

    with pytest.raises(ValueError, match="freshness"):
        binding.review_trust_bound_capture(**args)


def test_synthetic_orchestration_no_authority(sample, monkeypatch):
    args = orchestration_args(
        sample, monkeypatch, 365 * 86400
    )

    result = binding.review_trust_bound_capture(**args)

    assert result["fixture_decision"] == "SYNTHETIC_ELIGIBLE"
    assert len(result["revocation_reports"]) == 2
    assert result["capture_timing_verified"] is False
    assert result["current_revocation_certified"] is False
    assert result["operational_trust_accepted"] is False
    assert result["operational_authorization"] is False

    expected = result.pop("report_fingerprint")
    assert fp(result) == expected


def test_wrong_revocation_anchor(sample, monkeypatch):
    args = orchestration_args(
        sample, monkeypatch, 365 * 86400
    )

    args["expected_revocation"] = "0" * 64

    with pytest.raises(ValueError):
        binding.review_trust_bound_capture(**args)
