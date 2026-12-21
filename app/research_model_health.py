"""Unified synthetic model health assessment."""

from collections.abc import Mapping
from datetime import timedelta
from math import isfinite

from app.research_model_drift import assess_model_drift

from app.research_model_rolling_performance import (
    assess_rolling_model_performance,
    _fingerprint,
    _timestamp,
)


METRIC_DIRECTIONS = {
    "accuracy": "HIGHER_IS_BETTER",
    "f1": "HIGHER_IS_BETTER",
    "roc_auc": "HIGHER_IS_BETTER",
    "brier_score": "LOWER_IS_BETTER",
}


DEFAULT_THRESHOLDS = {
    "accuracy": (0.05, 0.10),
    "f1": (0.05, 0.10),
    "roc_auc": (0.05, 0.10),
    "brier_score": (0.03, 0.06),
}


def _validate_thresholds(thresholds):

    if thresholds is None:
        thresholds = DEFAULT_THRESHOLDS

    if not isinstance(thresholds, Mapping):
        raise ValueError("Threshold mapping required")

    if set(thresholds) != set(METRIC_DIRECTIONS):
        raise ValueError("Incomplete metric threshold policy")

    result = {}

    for metric in METRIC_DIRECTIONS:

        values = thresholds[metric]

        if not isinstance(values, (list, tuple)):
            raise ValueError("Threshold pair required")

        if len(values) != 2:
            raise ValueError("Threshold pair required")

        warning, critical = values

        for value in values:

            if type(value) not in (int, float):
                raise ValueError("Numeric threshold required")

            if not isfinite(value):
                raise ValueError("Nonfinite threshold")

        if not 0 < warning < critical <= 1:
            raise ValueError("Invalid deterioration thresholds")

        result[metric] = {
            "warning": float(warning),
            "critical": float(critical),
        }

    return result


def _compare_metric(
    metric,
    reference,
    current,
    thresholds,
    evidence_complete,
):

    policy = thresholds[metric]

    deterioration = None

    if (
        not evidence_complete
        or reference is None
        or current is None
    ):

        status = "INSUFFICIENT_EVIDENCE"

    else:

        if METRIC_DIRECTIONS[metric] == "HIGHER_IS_BETTER":
            deterioration = reference - current

        else:
            deterioration = current - reference

        # Stabilize decimal threshold comparisons.
        deterioration = round(deterioration, 12)

        if deterioration >= policy["critical"]:
            status = "CRITICAL"

        elif deterioration >= policy["warning"]:
            status = "WARNING"

        else:
            status = "NORMAL"

    return {
        "reference": reference,
        "current": current,
        "direction": METRIC_DIRECTIONS[metric],
        "deterioration": deterioration,
        "warning_threshold": policy["warning"],
        "critical_threshold": policy["critical"],
        "status": status,
    }


def _aggregate(statuses):

    if "CRITICAL" in statuses:
        return "CRITICAL"

    if "INSUFFICIENT_EVIDENCE" in statuses:
        return "INSUFFICIENT_EVIDENCE"

    if "WARNING" in statuses:
        return "WARNING"

    return "NORMAL"


def assess_model_health(
    *,
    records,
    model_id,
    reference_as_of,
    current_as_of,
    drift_inputs,
    windows=(30, 60, 90),
    minimum_samples=100,
    minimum_class_samples=10,
    minimum_outcome_coverage=0.80,
    classification_threshold=0.50,
    deterioration_thresholds=None,
    fixture_mode=False,
):
    """Combine accepted monitoring engines without model execution."""

    if fixture_mode is not True:
        raise PermissionError("Synthetic fixture mode required")

    reference_cutoff = _timestamp(reference_as_of)
    current_cutoff = _timestamp(current_as_of)

    if reference_cutoff >= current_cutoff:
        raise ValueError("Reference must precede current cutoff")

    if not isinstance(windows, (list, tuple)) or not windows:
        raise ValueError("Rolling windows required")

    if any(
        type(days) is not int
        or not 1 <= days <= 3650
        for days in windows
    ):
        raise ValueError("Invalid rolling window")

    if len(set(windows)) != len(windows):
        raise ValueError("Duplicate rolling windows")

    earliest_current_start = (
        current_cutoff - timedelta(days=max(windows))
    )

    if reference_cutoff > earliest_current_start:
        raise ValueError(
            "Reference and current performance windows overlap"
        )

    thresholds = _validate_thresholds(
        deterioration_thresholds
    )

    if not isinstance(drift_inputs, Mapping):
        raise ValueError("Drift inputs mapping required")

    if "fixture_mode" in drift_inputs:
        raise ValueError("Nested fixture override prohibited")

    drift = assess_model_drift(
        **dict(drift_inputs),
        fixture_mode=True,
    )

    performance_policy = {
        "records": records,
        "model_id": model_id,
        "windows": windows,
        "minimum_samples": minimum_samples,
        "minimum_class_samples": minimum_class_samples,
        "minimum_outcome_coverage": minimum_outcome_coverage,
        "classification_threshold": classification_threshold,
        "fixture_mode": True,
    }

    reference = assess_rolling_model_performance(
        **performance_policy,
        as_of=reference_cutoff.isoformat(),
    )

    current = assess_rolling_model_performance(
        **performance_policy,
        as_of=current_cutoff.isoformat(),
    )

    comparisons = {}
    reasons = []

    statuses = [drift["overall_status"]]

    if drift["overall_status"] != "NORMAL":

        reasons.append({
            "component": "DISTRIBUTION_DRIFT",
            "status": drift["overall_status"],
        })

    for days in sorted(windows):

        key = str(days)

        ref_window = reference["windows"][key]
        cur_window = current["windows"][key]

        complete = (
            ref_window["status"] == "METRICS_AVAILABLE"
            and cur_window["status"] == "METRICS_AVAILABLE"
        )

        metric_results = {}

        for metric in METRIC_DIRECTIONS:

            comparison = _compare_metric(
                metric,
                ref_window["metrics"][metric],
                cur_window["metrics"][metric],
                thresholds,
                complete,
            )

            metric_results[metric] = comparison

            if comparison["status"] != "NORMAL":

                reasons.append({
                    "component": "ROLLING_PERFORMANCE",
                    "window_days": days,
                    "metric": metric,
                    "status": comparison["status"],
                })

        window_status = _aggregate([
            item["status"]
            for item in metric_results.values()
        ])

        statuses.append(window_status)

        comparisons[key] = {
            "window_days": days,
            "reference_blockers": ref_window["blockers"],
            "current_blockers": cur_window["blockers"],
            "metrics": metric_results,
            "status": window_status,
        }

    evidence_complete = (
        drift["evidence_complete"]
        and reference["evidence_complete"]
        and current["evidence_complete"]
        and all(
            item["status"] != "INSUFFICIENT_EVIDENCE"
            for window in comparisons.values()
            for item in window["metrics"].values()
        )
    )

    if not evidence_complete:
        statuses.append("INSUFFICIENT_EVIDENCE")

    aggregate = _aggregate(statuses)

    health_status = (
        "HEALTHY" if aggregate == "NORMAL"
        else aggregate
    )

    score = {
        "HEALTHY": 100,
        "WARNING": 50,
        "CRITICAL": 0,
        "INSUFFICIENT_EVIDENCE": None,
    }[health_status]

    recommendation = {
        "HEALTHY": "CONTINUE_RESEARCH_MONITORING",
        "WARNING": "REVIEW_MODEL_DETERIORATION",
        "CRITICAL": "ESCALATE_FOR_MANUAL_REVIEW",
        "INSUFFICIENT_EVIDENCE": "COLLECT_VALID_EVIDENCE",
    }[health_status]

    result = {
        "status": "SYNTHETIC_MODEL_HEALTH_COMPLETE",
        "schema_version": "1.0",
        "model_id": model_id,
        "reference_as_of": reference_cutoff.isoformat(),
        "current_as_of": current_cutoff.isoformat(),
        "health_status": health_status,
        "health_score": score,
        "score_method": "ORDINAL_WORST_COMPONENT",
        "evidence_complete": evidence_complete,
        "recommendation": recommendation,
        "reasons": reasons,
        "deterioration_thresholds": thresholds,
        "drift_report": drift,
        "reference_performance": reference,
        "current_performance": current,
        "performance_comparisons": comparisons,
        "component_fingerprints": {
            "drift": drift["report_fingerprint"],
            "reference": reference["report_fingerprint"],
            "current": current["report_fingerprint"],
        },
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
            "ORDINAL_SCORE_NOT_CALIBRATED_PROBABILITY",
            "CALLER_SUPPLIED_DRIFT_OBSERVATIONS",
            "DRIFT_MODEL_AND_TIME_IDENTITY_NOT_VERIFIED",
            "NO_INDEPENDENT_SOURCE_PROVENANCE",
            "UNAPPROVED_DETERIORATION_THRESHOLDS",
            "NO_STATISTICAL_UNCERTAINTY_ESTABLISHED",
            "NO_AUTOMATIC_RETRAINING",
            "NO_ECONOMIC_ACCEPTANCE",
        ],
    }

    result["report_fingerprint"] = _fingerprint(result)

    return result
