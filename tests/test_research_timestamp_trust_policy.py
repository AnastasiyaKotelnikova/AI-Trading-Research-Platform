"""Synthetic specification acceptance. No operational verifier."""

from copy import deepcopy
import json
from pathlib import Path

import pytest

from app.research_prospective_protocol import (
    protocol_fingerprint as fp
)

POLICY = json.loads(
    Path("docs/O7_FREETSA_TRUST_POLICY_V1.json")
    .read_text(encoding="utf-8")
)

REQUIRED = POLICY["required_proofs"]


def reference_decision(case):
    """Test-only rule evaluator for synthetic declarations."""
    timing = POLICY["timing"]

    if any(
        case.get(key) is not True
        for key in REQUIRED
    ):
        return "BLOCKED"

    accuracy = case.get("signed_accuracy_ms")

    if (
        type(accuracy) is not int
        or not 0 < accuracy <= timing["maximum_signed_accuracy_ms"]
    ):
        return "BLOCKED"

    if case.get("ordering") is not False:
        return "BLOCKED"

    names = (
        "signed_at_ms",
        "capture_upper_ms",
        "receipt_lower_ms",
        "receipt_upper_ms",
        "deadline_ms"
    )

    if any(type(case.get(key)) is not int for key in names):
        return "BLOCKED"

    uncertainty = accuracy + timing["truncation_allowance_ms"]

    lower = case["signed_at_ms"] - uncertainty
    upper = case["signed_at_ms"] + uncertainty

    if not (
        case["capture_upper_ms"] <= lower
        and upper <= case["deadline_ms"]
        and case["receipt_lower_ms"] <= case["receipt_upper_ms"]
        and lower <= case["receipt_upper_ms"]
        and case["receipt_upper_ms"] <= case["deadline_ms"]
    ):
        return "BLOCKED"

    return "SYNTHETIC_ELIGIBLE"


@pytest.fixture
def case():
    return {
        **{key: True for key in REQUIRED},
        "signed_accuracy_ms": 500,
        "ordering": False,
        "signed_at_ms": 10000,
        "capture_upper_ms": 9000,
        "receipt_lower_ms": 10600,
        "receipt_upper_ms": 10700,
        "deadline_ms": 12000
    }


def test_policy_integrity():
    original = deepcopy(POLICY)
    expected = original.pop("policy_fingerprint")

    assert fp(original) == expected
    assert POLICY["conditional_provider_acceptance"] is True
    assert POLICY["independent_provider_audit"] is False
    assert POLICY["operational_trust_accepted"] is False
    assert POLICY["operational_authorization"] is False
    assert POLICY["timestamp_submission_authorized"] is False
    assert POLICY["observation_clock_started"] is False


def test_reference_eligible(case):
    assert reference_decision(case) == "SYNTHETIC_ELIGIBLE"


@pytest.mark.parametrize("proof", REQUIRED)
def test_each_required_proof(case, proof):
    missing = deepcopy(case)
    missing.pop(proof)

    assert reference_decision(missing) == "BLOCKED"

    case[proof] = False

    assert reference_decision(case) == "BLOCKED"


def test_missing_accuracy(case):
    case.pop("signed_accuracy_ms")
    assert reference_decision(case) == "BLOCKED"


@pytest.mark.parametrize("accuracy", [True, 0, 501])
def test_invalid_accuracy(case, accuracy):
    case["signed_accuracy_ms"] = accuracy
    assert reference_decision(case) == "BLOCKED"


@pytest.mark.parametrize("defect", [
    "uncertain_capture",
    "late_signature",
    "late_receipt",
    "impossible_receipt"
])
def test_temporal_rejection(case, defect):
    if defect == "uncertain_capture":
        case["capture_upper_ms"] = 9500

    elif defect == "late_signature":
        case["deadline_ms"] = 10500

    elif defect == "late_receipt":
        case["receipt_upper_ms"] = 12001

    elif defect == "impossible_receipt":
        case["receipt_lower_ms"] = 9300
        case["receipt_upper_ms"] = 9400

    assert reference_decision(case) == "BLOCKED"


def test_exact_conservative_boundary(case):
    case["capture_upper_ms"] = 9499
    case["receipt_lower_ms"] = 10501
    case["receipt_upper_ms"] = 10501
    case["deadline_ms"] = 10501

    assert reference_decision(case) == "SYNTHETIC_ELIGIBLE"


def test_ordering_not_assumed(case):
    case["ordering"] = True
    assert reference_decision(case) == "BLOCKED"


def test_historical_crl_alone_insufficient(case):
    case["revocation_at_signing_verified"] = True
    case["contemporaneous_revocation_verified"] = False

    assert reference_decision(case) == "BLOCKED"
