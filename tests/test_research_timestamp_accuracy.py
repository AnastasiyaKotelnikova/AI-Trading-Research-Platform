"""Offline signed timestamp accuracy acceptance."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

import pytest

from app import research_timestamp_verification as verifier

POLICY = json.loads(
    Path("docs/O7_FREETSA_TRUST_POLICY_V1.json")
    .read_text(encoding="utf-8")
)

BASE = (
    "Time stamp: Dec 19 20:57:49.422 2026 GMT\n"
    "Accuracy: unspecified seconds, 0x01F4 millis, unspecified micros\n"
    "Ordering: no\n"
)


def test_accuracy_metadata():
    result = verifier._signed_accuracy_metadata(BASE)

    assert result["signed_accuracy_ms"] == 500
    assert result["signed_accuracy_us"] == 500000
    assert result["conservative_uncertainty_ms"] == 501
    assert result["ordering_asserted"] is False


def test_fractional_accuracy_rounds_up():
    text = BASE.replace(
        "0x01F4 millis, unspecified micros",
        "0x01F3 millis, 0x01 micros"
    )

    result = verifier._signed_accuracy_metadata(text)
    assert result["signed_accuracy_ms"] == 500


@pytest.mark.parametrize("defect", [
    "missing",
    "duplicate",
    "unspecified",
    "above_limit",
    "seconds",
    "microseconds",
    "ordering",
    "precision"
])
def test_invalid_metadata(defect):
    text = BASE

    if defect == "missing":
        text = text.replace("Accuracy:", "Absent:")

    elif defect == "duplicate":
        text += (
            "Accuracy: unspecified seconds, "
            "0x01F4 millis, unspecified micros\n"
        )

    elif defect == "unspecified":
        text = text.replace("0x01F4 millis", "unspecified millis")

    elif defect == "above_limit":
        text = text.replace("0x01F4", "0x01F5")

    elif defect == "seconds":
        text = text.replace("unspecified seconds", "0x01 seconds")

    elif defect == "microseconds":
        text = text.replace("unspecified micros", "0x03E8 micros")

    elif defect == "ordering":
        text = text.replace("Ordering: no", "Ordering: yes")

    elif defect == "precision":
        text = text.replace("49.422", "49.422123")

    with pytest.raises(ValueError):
        verifier._signed_accuracy_metadata(text)


@pytest.fixture(scope="module")
def proof():
    with ZipFile(verifier.PROOF) as archive:
        return {
            "policy": POLICY,
            "expected_sha256": sha256(
                archive.read("synthetic.bin")
            ).hexdigest(),
            "query": archive.read("request.tsq"),
            "reply": archive.read("response.tsr"),
            "fixture_mode": True
        }


def test_verified_archived_metadata(proof):
    result = verifier.verify_qualified_timestamp_metadata(**proof)

    assert result["signed_metadata_verified"] is True
    assert result["signed_accuracy_ms"] == 500
    assert result["conservative_uncertainty_ms"] == 501
    assert result["current_revocation_certified"] is False
    assert result["capture_timing_verified"] is False
    assert result["operational_trust_accepted"] is False
    assert result["operational_authorization"] is False


def test_wrong_imprint(proof):
    args = dict(proof)
    args["expected_sha256"] = "0" * 64

    with pytest.raises(ValueError):
        verifier.verify_qualified_timestamp_metadata(**args)


def test_altered_policy(proof):
    args = dict(proof)
    args["policy"] = deepcopy(POLICY)
    args["policy"]["operational_authorization"] = True

    with pytest.raises(ValueError):
        verifier.verify_qualified_timestamp_metadata(**args)


def test_nonfixture_rejected(proof):
    args = dict(proof)
    args["fixture_mode"] = False

    with pytest.raises(PermissionError):
        verifier.verify_qualified_timestamp_metadata(**args)
