"""Synthetic paired model-version comparison and rollback review."""

from collections.abc import Mapping
from datetime import timedelta
from math import isfinite

from app.research_model_rolling_performance import (
    assess_rolling_model_performance,
    _validate_records,
    _fingerprint,
    _identity,
    _timestamp,
)

from app.research_model_retraining_policy import (
    AUTHORIZATION_FIELDS,
)


DEFAULT_POLICY = {
    "minimum_auc_improvement": 0.02,
    "maximum_f1_regression": 0.02,
    "maximum_accuracy_regression": 0.02,
    "maximum_brier_regression": 0.01,
}


def _validate_policy(policy):

    if policy is None:
        policy = DEFAULT_POLICY

    if not isinstance(policy, Mapping):
        raise ValueError("Comparison policy mapping required")

    if set(policy) != set(DEFAULT_POLICY):
        raise ValueError("Invalid comparison policy schema")

    result = {}

    for key, value in policy.items():

        if type(value) not in (int, float):
            raise ValueError("Numeric policy value required")

        if not isfinite(value) or not 0 <= value <= 1:
            raise ValueError("Invalid comparison threshold")

        result[key] = float(value)

    if result["minimum_auc_improvement"] <= 0:
        raise ValueError("Positive AUC improvement required")

    return result


def _paired_evidence(
    records,
    champion_id,
    alternative_id,
    start,
    cutoff,
):

    validated = _validate_records(records)

    selected = {
        champion_id: {},
        alternative_id: {},
    }

    for row in validated:

        model = row["model_id"]

        if model not in selected:
            raise ValueError("Unexpected model identity")

        if not start < row["predicted_at"] <= cutoff:
            continue

        selected[model][row["prediction_id"]] = row

    champion = selected[champion_id]
    alternative = selected[alternative_id]

    if set(champion) != set(alternative):
        raise ValueError("Unmatched evaluation observations")

    evidence = []

    for identity in sorted(champion):

        left = champion[identity]
        right = alternative[identity]

        if left["predicted_at"] != right["predicted_at"]:
            raise ValueError("Prediction timestamp mismatch")

        left_matured = (
            left["outcome_available_at"] is not None
            and left["outcome_available_at"] <= cutoff
        )

        right_matured = (
            right["outcome_available_at"] is not None
            and right["outcome_available_at"] <= cutoff
        )

        if left_matured != right_matured:
            raise ValueError("Outcome availability mismatch")

        if left_matured:

            if left["outcome"] != right["outcome"]:
                raise ValueError("Outcome label mismatch")

            if (
                left["outcome_available_at"]
                != right["outcome_available_at"]
            ):
                raise ValueError("Outcome timestamp mismatch")

        evidence.append({
            "prediction_id": identity,
            "predicted_at": left["predicted_at"].isoformat(),
            "champion_probability": left["probability"],
            "alternative_probability": right["probability"],
            "outcome": (
                left["outcome"] if left_matured else None
            ),
            "outcome_available_at": (
                left["outcome_available_at"].isoformat()
                if left_matured else None
            ),
        })

    return evidence


def compare_model_versions(
    *,
    records,
    champion_id,
    alternative_id,
    as_of,
    comparison_mode="CHALLENGER",
    window_days=90,
    minimum_samples=100,
    minimum_class_samples=10,
    minimum_outcome_coverage=0.80,
    classification_threshold=0.50,
    comparison_policy=None,
    fixture_mode=False,
):
    """Compare paired synthetic predictions without changing models."""

    if fixture_mode is not True:
        raise PermissionError("Synthetic fixture mode required")

    champion_id = _identity(champion_id)
    alternative_id = _identity(alternative_id)

    if champion_id == alternative_id:
        raise ValueError("Distinct model identities required")

    if comparison_mode not in (
        "CHALLENGER",
        "ROLLBACK_CANDIDATE",
    ):
        raise ValueError("Invalid comparison mode")

    if (
        type(window_days) is not int
        or not 1 <= window_days <= 3650
    ):
        raise ValueError("Invalid comparison window")

    cutoff = _timestamp(as_of)
    start = cutoff - timedelta(days=window_days)

    policy = _validate_policy(comparison_policy)

    evidence = _paired_evidence(
        records,
        champion_id,
        alternative_id,
        start,
        cutoff,
    )

    # Both models are evaluated on the same paired observations.
    # Unavailable future labels are not copied into evaluation inputs.

    paired_records = []

    for row in evidence:

        for model_id, probability_key in (
            (champion_id, "champion_probability"),
            (alternative_id, "alternative_probability"),
        ):

            paired_records.append({
                "prediction_id": row["prediction_id"],
                "model_id": model_id,
                "predicted_at": row["predicted_at"],
                "probability": row[probability_key],
                "outcome": row["outcome"],
                "outcome_available_at": (
                    row["outcome_available_at"]
                ),
            })

    performance_args = {
        "records": paired_records,
        "as_of": cutoff.isoformat(),
        "windows": (window_days,),
        "minimum_samples": minimum_samples,
        "minimum_class_samples": minimum_class_samples,
        "minimum_outcome_coverage": minimum_outcome_coverage,
        "classification_threshold": classification_threshold,
        "fixture_mode": True,
    }

    champion = assess_rolling_model_performance(
        **performance_args,
        model_id=champion_id,
    )

    alternative = assess_rolling_model_performance(
        **performance_args,
        model_id=alternative_id,
    )

    champion_metrics = (
        champion["windows"][str(window_days)]["metrics"]
    )

    alternative_metrics = (
        alternative["windows"][str(window_days)]["metrics"]
    )

    required_metrics = (
        "roc_auc",
        "f1",
        "accuracy",
        "brier_score",
    )

    evidence_complete = (
        champion["evidence_complete"]
        and alternative["evidence_complete"]
        and all(
            champion_metrics[name] is not None
            and alternative_metrics[name] is not None
            for name in required_metrics
        )
    )

    differences = {}
    checks = {}
    blockers = []

    if not evidence_complete:

        blockers.append("INSUFFICIENT_PAIRED_EVIDENCE")

        recommendation = "COLLECT_VALID_EVIDENCE"

    else:

        for name in required_metrics:

            differences[name] = round(
                alternative_metrics[name]
                - champion_metrics[name],
                12,
            )

        checks = {
            "auc_improvement": (
                differences["roc_auc"]
                >= policy["minimum_auc_improvement"]
            ),
            "f1_non_regression": (
                differences["f1"]
                >= -policy["maximum_f1_regression"]
            ),
            "accuracy_non_regression": (
                differences["accuracy"]
                >= -policy["maximum_accuracy_regression"]
            ),
            "brier_non_regression": (
                differences["brier_score"]
                <= policy["maximum_brier_regression"]
            ),
        }

        blockers.extend(
            name.upper() + "_FAILED"
            for name, passed in checks.items()
            if not passed
        )

        if blockers:

            recommendation = "RETAIN_CHAMPION"

        elif comparison_mode == "ROLLBACK_CANDIDATE":

            recommendation = "MANUAL_ROLLBACK_REVIEW"

        else:

            recommendation = "MANUAL_CHALLENGER_REVIEW"

    result = {
        "status": "SYNTHETIC_MODEL_VERSION_COMPARISON_COMPLETE",
        "schema_version": "1.0",
        "comparison_mode": comparison_mode,
        "champion_id": champion_id,
        "alternative_id": alternative_id,
        "as_of": cutoff.isoformat(),
        "window_days": window_days,
        "window_start_exclusive": start.isoformat(),
        "paired_prediction_count": len(evidence),
        "paired_matured_count": sum(
            row["outcome"] is not None
            for row in evidence
        ),
        "paired_evidence_fingerprint": _fingerprint(evidence),
        "evidence_complete": evidence_complete,
        "comparison_policy": policy,
        "champion_performance": champion,
        "alternative_performance": alternative,
        "metric_differences": differences,
        "checks": checks,
        "blockers": blockers,
        "recommendation": recommendation,
        "manual_review_recommended": recommendation in (
            "MANUAL_CHALLENGER_REVIEW",
            "MANUAL_ROLLBACK_REVIEW",
        ),
        "research_only": True,
        "fixture_mode": True,
        "model_binaries_loaded": False,
        "training_executed": False,
        "champion_replaced": False,
        "rollback_executed": False,
        "registry_modified": False,
        "independent_evaluation_verified": False,
        "artifact_identity_verified": False,
        "rollback_target_verified": False,
        "statistical_superiority_established": False,
        "limitations": [
            "SYNTHETIC_PAIRED_PREDICTIONS_ONLY",
            "CALLER_SUPPLIED_MODEL_IDENTITIES",
            "MODEL_ARTIFACT_HASHES_NOT_VERIFIED",
            "ROLLBACK_HISTORY_NOT_VERIFIED",
            "NO_INDEPENDENT_EVALUATION_CERTIFICATION",
            "NO_STATISTICAL_SUPERIORITY_ESTABLISHED",
            "UNAPPROVED_COMPARISON_THRESHOLDS",
            "NO_ECONOMIC_ACCEPTANCE",
            "MANUAL_REVIEW_IS_NOT_EXECUTION_AUTHORIZATION",
        ],
    }

    result.update({
        field: False
        for field in AUTHORIZATION_FIELDS
    })

    result["report_fingerprint"] = _fingerprint(result)

    return result
