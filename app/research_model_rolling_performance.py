"""Chronological synthetic rolling model performance assessment."""

from collections.abc import Mapping
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from math import isfinite, fsum
import json


FIELDS = {
    "prediction_id",
    "model_id",
    "predicted_at",
    "probability",
    "outcome",
    "outcome_available_at",
}


def _fingerprint(value):

    return sha256(
        json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    ).hexdigest()


def _timestamp(value):

    if type(value) is not str:
        raise ValueError("Timestamp string required")

    try:
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )
    except ValueError as exc:
        raise ValueError("Invalid timestamp") from exc

    if parsed.tzinfo is None:
        raise ValueError("Timezone required")

    return parsed.astimezone(timezone.utc)


def _identity(value):

    if (
        type(value) is not str
        or not value
        or value.strip() != value
    ):
        raise ValueError("Invalid identity")

    return value


def _probability(value):

    if type(value) not in (int, float):
        raise ValueError("Numeric probability required")

    if not isfinite(value) or not 0 <= value <= 1:
        raise ValueError("Invalid probability")

    return float(value)


def _validate_records(records):

    if not isinstance(records, (list, tuple)):
        raise ValueError("Record sequence required")

    validated = []
    identities = set()

    for record in records:

        if not isinstance(record, Mapping):
            raise ValueError("Record mapping required")

        if set(record) != FIELDS:
            raise ValueError("Invalid record schema")

        prediction_id = _identity(record["prediction_id"])
        model_id = _identity(record["model_id"])

        identity = (model_id, prediction_id)

        if identity in identities:
            raise ValueError("Duplicate prediction identity")

        identities.add(identity)

        predicted = _timestamp(record["predicted_at"])
        probability = _probability(record["probability"])

        outcome = record["outcome"]
        available = record["outcome_available_at"]

        if outcome is None:

            if available is not None:
                raise ValueError("Outcome timestamp without label")

        else:

            if type(outcome) is not int or outcome not in (0, 1):
                raise ValueError("Binary outcome required")

            available = _timestamp(available)

            if available <= predicted:
                raise ValueError(
                    "Outcome must follow prediction"
                )

        validated.append({
            "prediction_id": prediction_id,
            "model_id": model_id,
            "predicted_at": predicted,
            "probability": probability,
            "outcome": outcome,
            "outcome_available_at": available,
        })

    return sorted(
        validated,
        key=lambda row: (
            row["predicted_at"],
            row["model_id"],
            row["prediction_id"],
        ),
    )


def _ratio(numerator, denominator):

    return (
        numerator / denominator
        if denominator
        else None
    )


def _roc_auc(rows):

    positives = sum(
        row["outcome"] == 1 for row in rows
    )

    negatives = len(rows) - positives

    if not positives or not negatives:
        return None

    ordered = sorted(
        rows,
        key=lambda row: row["probability"],
    )

    rank_sum = 0.0
    start = 0

    while start < len(ordered):

        end = start + 1

        while (
            end < len(ordered)
            and ordered[end]["probability"]
            == ordered[start]["probability"]
        ):
            end += 1

        average_rank = (start + 1 + end) / 2

        rank_sum += average_rank * sum(
            row["outcome"] == 1
            for row in ordered[start:end]
        )

        start = end

    return (
        rank_sum - positives * (positives + 1) / 2
    ) / (positives * negatives)


def _metrics(rows, threshold):

    tp = fp = tn = fn = 0

    for row in rows:

        predicted = int(
            row["probability"] >= threshold
        )

        actual = row["outcome"]

        if predicted == 1 and actual == 1:
            tp += 1

        elif predicted == 1 and actual == 0:
            fp += 1

        elif predicted == 0 and actual == 0:
            tn += 1

        else:
            fn += 1

    count = len(rows)

    brier = (
        fsum(
            (row["probability"] - row["outcome"]) ** 2
            for row in rows
        ) / count
        if count
        else None
    )

    return {
        "sample_count": count,
        "true_positive": tp,
        "false_positive": fp,
        "true_negative": tn,
        "false_negative": fn,
        "positive_count": tp + fn,
        "negative_count": tn + fp,
        "accuracy": _ratio(tp + tn, count),
        "precision": _ratio(tp, tp + fp),
        "recall": _ratio(tp, tp + fn),
        "f1": _ratio(2 * tp, 2 * tp + fp + fn),
        "roc_auc": _roc_auc(rows),
        "brier_score": brier,
    }


def assess_rolling_model_performance(
    *,
    records,
    model_id,
    as_of,
    windows=(30, 60, 90),
    minimum_samples=100,
    minimum_class_samples=10,
    minimum_outcome_coverage=0.80,
    classification_threshold=0.50,
    fixture_mode=False,
):
    """Evaluate matured synthetic predictions without fitting."""

    if fixture_mode is not True:
        raise PermissionError("Synthetic fixture mode required")

    model_id = _identity(model_id)
    cutoff = _timestamp(as_of)

    if not isinstance(windows, (list, tuple)) or not windows:
        raise ValueError("Rolling windows required")

    if any(
        type(window) is not int
        or not 1 <= window <= 3650
        for window in windows
    ):
        raise ValueError("Invalid rolling window")

    if len(set(windows)) != len(windows):
        raise ValueError("Duplicate rolling windows")

    if type(minimum_samples) is not int or minimum_samples < 2:
        raise ValueError("Invalid minimum sample count")

    if (
        type(minimum_class_samples) is not int
        or minimum_class_samples < 1
    ):
        raise ValueError("Invalid minimum class count")

    coverage_threshold = _probability(
        minimum_outcome_coverage
    )

    if coverage_threshold == 0:
        raise ValueError("Positive coverage required")

    threshold = _probability(
        classification_threshold
    )

    if not 0 < threshold < 1:
        raise ValueError("Invalid classification threshold")

    validated = _validate_records(records)

    selected = [
        row for row in validated
        if row["model_id"] == model_id
    ]

    available_predictions = [
        row for row in selected
        if row["predicted_at"] <= cutoff
    ]

    evidence = []

    for row in available_predictions:

        matured = (
            row["outcome_available_at"] is not None
            and row["outcome_available_at"] <= cutoff
        )

        evidence.append({
            "prediction_id": row["prediction_id"],
            "model_id": row["model_id"],
            "predicted_at": row["predicted_at"].isoformat(),
            "probability": row["probability"],
            "outcome": row["outcome"] if matured else None,
            "outcome_available_at": (
                row["outcome_available_at"].isoformat()
                if matured else None
            ),
        })

    results = {}

    for days in sorted(windows):

        start = cutoff - timedelta(days=days)

        predictions = [
            row for row in available_predictions
            if start < row["predicted_at"] <= cutoff
        ]

        matured = [
            row for row in predictions
            if row["outcome_available_at"] is not None
            and row["outcome_available_at"] <= cutoff
        ]

        metrics = _metrics(matured, threshold)

        coverage = _ratio(
            len(matured),
            len(predictions),
        )

        blockers = []

        if len(matured) < minimum_samples:
            blockers.append("INSUFFICIENT_MATURED_SAMPLES")

        if metrics["positive_count"] < minimum_class_samples:
            blockers.append("INSUFFICIENT_POSITIVE_OUTCOMES")

        if metrics["negative_count"] < minimum_class_samples:
            blockers.append("INSUFFICIENT_NEGATIVE_OUTCOMES")

        if coverage is None or coverage < coverage_threshold:
            blockers.append("INSUFFICIENT_OUTCOME_COVERAGE")

        results[str(days)] = {
            "window_days": days,
            "start_exclusive": start.isoformat(),
            "end_inclusive": cutoff.isoformat(),
            "prediction_count": len(predictions),
            "matured_count": len(matured),
            "pending_count": len(predictions) - len(matured),
            "outcome_coverage": coverage,
            "metrics": metrics,
            "blockers": blockers,
            "status": (
                "INSUFFICIENT_EVIDENCE"
                if blockers
                else "METRICS_AVAILABLE"
            ),
        }

    result = {
        "status": "SYNTHETIC_ROLLING_PERFORMANCE_COMPLETE",
        "schema_version": "1.0",
        "model_id": model_id,
        "as_of": cutoff.isoformat(),
        "policy": {
            "windows": sorted(windows),
            "minimum_samples": minimum_samples,
            "minimum_class_samples": minimum_class_samples,
            "minimum_outcome_coverage": coverage_threshold,
            "classification_threshold": threshold,
        },
        "windows": results,
        "evidence_fingerprint": _fingerprint(evidence),
        "evidence_complete": all(
            window["status"] == "METRICS_AVAILABLE"
            for window in results.values()
        ),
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
            "CALLER_SUPPLIED_TIMESTAMPS",
            "CALENDAR_DAY_WINDOWS",
            "OUTCOME_AVAILABILITY_NOT_INDEPENDENTLY_VERIFIED",
            "OVERLAPPING_WINDOWS_NOT_INDEPENDENT",
            "BRIER_SCORE_MEASURES_PROBABILISTIC_ERROR",
            "NO_STATISTICAL_UNCERTAINTY_ESTABLISHED",
            "NO_ECONOMIC_PERFORMANCE_CERTIFICATION",
        ],
    }

    result["report_fingerprint"] = _fingerprint(result)

    return result
