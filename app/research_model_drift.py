"""Research-only feature and prediction drift assessment."""

from collections.abc import Mapping
from bisect import bisect_right
from math import isfinite
from hashlib import sha256
import json


def _fingerprint(value):

    encoded = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")

    return sha256(encoded).hexdigest()


def _number(value, name):

    if type(value) not in (int, float):
        raise ValueError(f"{name}: numeric value required")

    if not isfinite(value):
        raise ValueError(f"{name}: nonfinite value")

    return float(value)


def _validate_policy(
    minimum_samples,
    warning_threshold,
    critical_threshold,
    maximum_missing_fraction,
):

    if type(minimum_samples) is not int:
        raise ValueError("Invalid minimum sample count")

    if minimum_samples < 2:
        raise ValueError("Minimum sample count below two")

    warning = _number(
        warning_threshold,
        "warning_threshold",
    )

    critical = _number(
        critical_threshold,
        "critical_threshold",
    )

    missing = _number(
        maximum_missing_fraction,
        "maximum_missing_fraction",
    )

    if not 0 < warning < critical <= 1:
        raise ValueError("Invalid drift thresholds")

    if not 0 <= missing < 1:
        raise ValueError("Invalid missing fraction")

    return {
        "minimum_samples": minimum_samples,
        "warning_threshold": warning,
        "critical_threshold": critical,
        "maximum_missing_fraction": missing,
    }


def _validate_schema(dataset, features, name):

    if not isinstance(dataset, Mapping):
        raise ValueError(f"{name}: mapping required")

    if set(dataset) != set(features):
        raise ValueError(f"{name}: incompatible feature schema")

    lengths = set()

    for feature in features:

        values = dataset[feature]

        if not isinstance(values, (list, tuple)):
            raise ValueError(f"{feature}: sequence required")

        lengths.add(len(values))

    if len(lengths) != 1:
        raise ValueError(f"{name}: inconsistent row counts")


def _clean(values, *, probability=False):

    valid = []
    missing = 0

    for value in values:

        if value is None:
            missing += 1
            continue

        value = _number(value, "observation")

        if probability and not 0 <= value <= 1:
            raise ValueError("Prediction outside [0, 1]")

        valid.append(value)

    fraction = (
        missing / len(values)
        if values
        else None
    )

    return sorted(valid), missing, fraction


def _ks_distance(reference, current):

    if not reference or not current:
        raise ValueError("Empty distribution")

    points = sorted(set(reference + current))

    return max(
        abs(
            bisect_right(reference, point) / len(reference)
            -
            bisect_right(current, point) / len(current)
        )
        for point in points
    )


def _compare(reference, current, policy, *, probability=False):

    ref, ref_missing, ref_fraction = _clean(
        reference,
        probability=probability,
    )

    cur, cur_missing, cur_fraction = _clean(
        current,
        probability=probability,
    )

    blockers = []

    minimum = policy["minimum_samples"]

    if len(ref) < minimum:
        blockers.append("INSUFFICIENT_REFERENCE_SAMPLES")

    if len(cur) < minimum:
        blockers.append("INSUFFICIENT_CURRENT_SAMPLES")

    maximum = policy["maximum_missing_fraction"]

    if ref_fraction is not None and ref_fraction > maximum:
        blockers.append("EXCESS_REFERENCE_MISSINGNESS")

    if cur_fraction is not None and cur_fraction > maximum:
        blockers.append("EXCESS_CURRENT_MISSINGNESS")

    distance = None

    if blockers:

        status = "INSUFFICIENT_EVIDENCE"

    else:

        distance = _ks_distance(ref, cur)

        if distance >= policy["critical_threshold"]:
            status = "CRITICAL"

        elif distance >= policy["warning_threshold"]:
            status = "WARNING"

        else:
            status = "NORMAL"

    return {
        "status": status,
        "ks_distance": distance,
        "reference_count": len(reference),
        "current_count": len(current),
        "reference_valid_count": len(ref),
        "current_valid_count": len(cur),
        "reference_missing_count": ref_missing,
        "current_missing_count": cur_missing,
        "reference_missing_fraction": ref_fraction,
        "current_missing_fraction": cur_fraction,
        "reference_fingerprint": _fingerprint(list(reference)),
        "current_fingerprint": _fingerprint(list(current)),
        "blockers": blockers,
    }


def assess_model_drift(
    *,
    reference_features,
    current_features,
    reference_predictions,
    current_predictions,
    expected_features,
    minimum_samples=100,
    warning_threshold=0.10,
    critical_threshold=0.25,
    maximum_missing_fraction=0.05,
    fixture_mode=False,
):
    """Assess supplied synthetic observations without model execution."""

    if fixture_mode is not True:
        raise PermissionError("Synthetic fixture mode required")

    if not isinstance(expected_features, (list, tuple)):
        raise ValueError("Explicit feature schema required")

    features = tuple(expected_features)

    if not features:
        raise ValueError("Empty feature schema")

    if any(
        type(feature) is not str
        or not feature
        or feature.strip() != feature
        for feature in features
    ):
        raise ValueError("Invalid feature name")

    if len(set(features)) != len(features):
        raise ValueError("Duplicate feature names")

    policy = _validate_policy(
        minimum_samples,
        warning_threshold,
        critical_threshold,
        maximum_missing_fraction,
    )

    _validate_schema(
        reference_features,
        features,
        "reference",
    )

    _validate_schema(
        current_features,
        features,
        "current",
    )

    for predictions, dataset in (
        (reference_predictions, reference_features),
        (current_predictions, current_features),
    ):

        if not isinstance(predictions, (list, tuple)):
            raise ValueError("Prediction sequence required")

        if len(predictions) != len(dataset[features[0]]):
            raise ValueError("Prediction row count mismatch")

    feature_results = {
        feature: _compare(
            reference_features[feature],
            current_features[feature],
            policy,
        )
        for feature in features
    }

    prediction_result = _compare(
        reference_predictions,
        current_predictions,
        policy,
        probability=True,
    )

    statuses = [
        item["status"]
        for item in feature_results.values()
    ]

    statuses.append(prediction_result["status"])

    evidence_complete = (
        "INSUFFICIENT_EVIDENCE" not in statuses
    )

    if "CRITICAL" in statuses:
        overall = "CRITICAL"

    elif not evidence_complete:
        overall = "INSUFFICIENT_EVIDENCE"

    elif "WARNING" in statuses:
        overall = "WARNING"

    else:
        overall = "NORMAL"

    recommendation = {
        "CRITICAL": "INVESTIGATE_DISTRIBUTION_CHANGE",
        "WARNING": "REVIEW_DISTRIBUTION_CHANGE",
        "INSUFFICIENT_EVIDENCE": "COLLECT_VALID_EVIDENCE",
        "NORMAL": "CONTINUE_RESEARCH_MONITORING",
    }[overall]

    result = {
        "status": "SYNTHETIC_DRIFT_ASSESSMENT_COMPLETE",
        "schema_version": "1.0",
        "method": "EMPIRICAL_KS_DISTANCE",
        "overall_status": overall,
        "evidence_complete": evidence_complete,
        "expected_features": list(features),
        "policy": policy,
        "feature_results": feature_results,
        "prediction_result": prediction_result,
        "recommendation": recommendation,
        "research_only": True,
        "fixture_mode": True,
        "source_evidence_verified": False,
        "thresholds_approved": False,
        "model_health_certified": False,
        "model_execution_authorized": False,
        "training_authorized": False,
        "retraining_authorized": False,
        "champion_promotion_authorized": False,
        "rollback_authorized": False,
        "production_pipeline_authorized": False,
        "paper_trading_authorized": False,
        "live_trading_authorized": False,
        "economic_acceptance": False,
        "limitations": [
            "SYNTHETIC_INPUTS_ONLY",
            "CALLER_SUPPLIED_OBSERVATIONS",
            "ROW_IDENTITY_NOT_VERIFIED",
            "NO_TEMPORAL_PROVENANCE_VERIFICATION",
            "UNAPPROVED_EFFECT_SIZE_THRESHOLDS",
            "NO_STATISTICAL_SIGNIFICANCE_CLAIM",
            "NO_CONCEPT_DRIFT_CERTIFICATION",
            "NO_AUTOMATIC_RETRAINING",
        ],
    }

    result["report_fingerprint"] = _fingerprint(result)

    return result
