"""Offline provider-specific OCSP amendment acceptance."""

from copy import deepcopy
from datetime import datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path

import pytest

# Reuse the existing local certificate/response fixture.
from tests.test_research_timestamp_ocsp import material
from app import research_timestamp_verification as verifier

PARENT = json.loads(
    Path("docs/O7_FREETSA_TRUST_POLICY_V1.json")
    .read_text(encoding="utf-8")
)

AMENDMENT = json.loads(
    Path("docs/O7_FREETSA_TRUST_POLICY_V2.json")
    .read_text(encoding="utf-8")
)


@pytest.fixture
def args(material):
    old = material["args"]

    return dict(
        parent_policy=deepcopy(PARENT),
        amendment=deepcopy(AMENDMENT),
        ca=old["ca"],
        certificate=old["certificate"],
        response=material["no_next"],
        reference_utc=old["reference_utc"],
        fixture_mode=True
    )


def test_policy_integrity():
    verifier._validate_trust_policy_v2(PARENT, AMENDMENT)
    assert AMENDMENT["maximum_status_age_seconds"] == 60
    assert AMENDMENT["operational_authorization"] is False


def test_valid_without_next_update(args):
    result = verifier._verify_ocsp_without_next_update_fixture(**args)

    assert result["next_update"] is None
    assert result["certificate_status_at_reference_verified"] is True
    assert result["signed_expiry_established"] is False
    assert result["request_nonce_binding_established"] is False
    assert result["operational_authorization"] is False


def test_strict_response_separate_path(args, material):
    args["response"] = material["args"]["response"]

    with pytest.raises(ValueError, match="strict"):
        verifier._verify_ocsp_without_next_update_fixture(**args)


@pytest.mark.parametrize("defect", [
    "tampered", "revoked", "wrong_certificate"
])
def test_cryptographic_rejection(args, material, defect):
    if defect == "wrong_certificate":
        args["certificate"] = material["other"]
    else:
        args["response"] = material[defect]

    with pytest.raises(ValueError):
        verifier._verify_ocsp_without_next_update_fixture(**args)


@pytest.mark.parametrize("offset", [-1, 61])
def test_invalid_reference(args, offset):
    result = verifier._verify_ocsp_without_next_update_fixture(**args)

    issued = datetime.fromisoformat(result["this_update"])
    reference = issued + timedelta(seconds=offset)

    args["reference_utc"] = reference.strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )

    with pytest.raises(ValueError):
        verifier._verify_ocsp_without_next_update_fixture(**args)


def test_exact_sixty_second_boundary(args):
    result = verifier._verify_ocsp_without_next_update_fixture(**args)

    issued = datetime.fromisoformat(result["this_update"])

    args["reference_utc"] = (
        issued + timedelta(seconds=60)
    ).strftime("%Y-%m-%dT%H:%M:%SZ")

    verified = verifier._verify_ocsp_without_next_update_fixture(**args)
    assert verified["status_age_seconds"] == 60


def test_altered_amendment(args):
    args["amendment"]["maximum_status_age_seconds"] = 61

    with pytest.raises(ValueError):
        verifier._verify_ocsp_without_next_update_fixture(**args)


def test_altered_parent(args):
    args["parent_policy"]["operational_authorization"] = True

    with pytest.raises(ValueError):
        verifier._verify_ocsp_without_next_update_fixture(**args)


def test_nonfixture_rejected(args):
    args["fixture_mode"] = False

    with pytest.raises(PermissionError):
        verifier._verify_ocsp_without_next_update_fixture(**args)


def test_wrong_response_anchor(args):
    with pytest.raises(ValueError):
        verifier.verify_qualified_ocsp_without_next_update_v2(
            parent_policy=PARENT,
            amendment=AMENDMENT,
            response=args["response"],
            expected_response_sha256="0" * 64,
            reference_utc=args["reference_utc"],
            fixture_mode=True
        )


def test_local_signer_not_qualified(args):
    with pytest.raises(ValueError):
        verifier.verify_qualified_ocsp_without_next_update_v2(
            parent_policy=PARENT,
            amendment=AMENDMENT,
            response=args["response"],
            expected_response_sha256=sha256(
                args["response"]
            ).hexdigest(),
            reference_utc=args["reference_utc"],
            fixture_mode=True
        )
