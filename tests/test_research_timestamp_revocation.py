"""Pinned signer CRL freshness acceptance. Offline synthetic only."""

import base64
from copy import deepcopy
from datetime import timedelta
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pytest

from app import research_timestamp_verification as verifier
from app.research_prospective_protocol import protocol_fingerprint as fp

POLICY = json.loads(
    Path("docs/O7_FREETSA_TRUST_POLICY_V1.json")
    .read_text(encoding="utf-8")
)


def stamp(value):
    return value.strftime("%Y-%m-%dT%H:%M:%SZ")


@pytest.fixture(scope="module")
def material():
    with ZipFile(verifier.PROOF) as archive:
        crl = archive.read("crl.pem")

    with TemporaryDirectory() as folder:
        (Path(folder) / "fixture.crl").write_bytes(crl)

        details = verifier._check(
            verifier._openssl(), folder,
            "crl", "-in", "fixture.crl",
            "-noout", "-lastupdate", "-nextupdate"
        ).decode("ascii").replace("\r\n", "\n")

    issued, expires = verifier._crl_validity_window(details)

    rule = {
        "scope": "SYNTHETIC_ONLY",
        "maximum_age_seconds": 3600
    }

    return {
        "policy": POLICY,
        "crl": crl,
        "expected_crl_sha256": sha256(crl).hexdigest(),
        "reference_utc": stamp(issued + timedelta(minutes=30)),
        "freshness_rule": rule,
        "expected_freshness_rule": fp(rule),
        "fixture_mode": True
    }, issued, expires


@pytest.fixture
def args(material):
    return deepcopy(material[0])


def test_fresh_historical_reference(args):
    result = verifier.verify_qualified_crl_freshness(**args)

    assert result["crl_age_seconds"] == 1800
    assert result["certificate_status_at_reference_verified"] is True
    assert result["synthetic_freshness_rule_satisfied"] is True
    assert result["current_revocation_certified"] is False
    assert result["contemporaneous_revocation_verified"] is False
    assert result["operational_authorization"] is False


def test_archived_crl_stale_at_timestamp(args):
    args["reference_utc"] = "2026-12-19T20:57:49Z"

    with pytest.raises(ValueError, match="freshness"):
        verifier.verify_qualified_crl_freshness(**args)


def test_exact_freshness_boundary(args, material):
    args["reference_utc"] = stamp(
        material[1] + timedelta(seconds=3600)
    )

    result = verifier.verify_qualified_crl_freshness(**args)
    assert result["crl_age_seconds"] == 3600


def test_not_yet_effective(args, material):
    args["reference_utc"] = stamp(
        material[1] - timedelta(seconds=1)
    )

    with pytest.raises(ValueError, match="validity"):
        verifier.verify_qualified_crl_freshness(**args)


def test_expired_crl(args, material):
    args["reference_utc"] = stamp(material[2])

    with pytest.raises(ValueError, match="validity"):
        verifier.verify_qualified_crl_freshness(**args)


@pytest.mark.parametrize("age", [True, 0, -1])
def test_invalid_freshness_rule(args, age):
    args["freshness_rule"]["maximum_age_seconds"] = age
    args["expected_freshness_rule"] = fp(args["freshness_rule"])

    with pytest.raises(ValueError):
        verifier.verify_qualified_crl_freshness(**args)


def test_wrong_crl_anchor(args):
    args["expected_crl_sha256"] = "0" * 64

    with pytest.raises(ValueError):
        verifier.verify_qualified_crl_freshness(**args)


def test_tampered_crl_reanchored(args):
    lines = args["crl"].strip().splitlines()
    der = bytearray(base64.b64decode(b"".join(lines[1:-1])))
    der[-1] ^= 1

    encoded = base64.b64encode(der)

    args["crl"] = (
        lines[0] + b"\n"
        + b"\n".join(
            encoded[i:i + 64]
            for i in range(0, len(encoded), 64)
        )
        + b"\n" + lines[-1] + b"\n"
    )

    args["expected_crl_sha256"] = sha256(args["crl"]).hexdigest()

    with pytest.raises(ValueError):
        verifier.verify_qualified_crl_freshness(**args)


def test_modified_policy(args):
    args["policy"]["operational_authorization"] = True

    with pytest.raises(ValueError):
        verifier.verify_qualified_crl_freshness(**args)


def test_nonfixture_rejected(args):
    args["fixture_mode"] = False

    with pytest.raises(PermissionError):
        verifier.verify_qualified_crl_freshness(**args)


def test_invalid_reference(args):
    args["reference_utc"] = "2026-12-19"

    with pytest.raises(ValueError):
        verifier.verify_qualified_crl_freshness(**args)


def test_wrong_freshness_anchor(args):
    args["expected_freshness_rule"] = "0" * 64

    with pytest.raises(ValueError):
        verifier.verify_qualified_crl_freshness(**args)
