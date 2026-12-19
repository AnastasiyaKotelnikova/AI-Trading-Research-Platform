"""Research-only controlled retraining recommendation policy."""

from collections.abc import Mapping
from datetime import timedelta

from app.research_model_rolling_performance import (
    _fingerprint,
    _timestamp,
    _identity,
)


AUTHORIZATION_FIELDS = (
    "model_execution_authorized",
    "training_authorized",
    "retraining_authorized",
    "champion_promotion_authorized",
    "rollback_authorized",
    "production_pipeline_authorized",
    "paper_trading_authorized",
    "live_trading_authorized",
    "economic_acceptance",
    "model_health_certified",
    "source_evidence_verified",
    "thresholds_approved",
)


def _verify_report(report, expected_status):

    if not isinstance(report, Mapping):
        raise ValueError("Report mapping required")

    if report.get("status") != expected_status:
        raise ValueError("Unexpected report status")

    if report.get("fixture_mode") is not True:
        raise PermissionError("Synthetic report required")

    if report.get("research_only") is not True:
        raise PermissionError("Research-only report required")

    for field in AUTHORIZATION_FIELDS:

        if report.get(field) is not False:
            raise PermissionError(
                f"Unsafe authorization field: {field}"
            )

    payload = dict(report)

    fingerprint = payload.pop(
        "report_fingerprint",
        None,
    )

    if fingerprint != _fingerprint(payload):
        raise ValueError("Report fingerprint mismatch")

    return fingerprint


def _verify_health(report, model_id):

    fingerprint = _verify_report(
        report,
        "SYNTHETIC_MODEL_HEALTH_COMPLETE",
    )

    if report["model_id"] != model_id:
        raise ValueError("Model identity mismatch")

    if report["health_status"] not in (
        "HEALTHY",
        "WARNING",
        "CRITICAL",
        "INSUFFICIENT_EVIDENCE",
    ):
        raise ValueError("Invalid health status")

    if type(report["evidence_complete"]) is not bool:
        raise ValueError("Invalid evidence status")

    if (
        report["health_status"] == "HEALTHY"
        and not report["evidence_complete"]
    ):
        raise ValueError("Healthy report lacks evidence")

    component_specs = (
        (
            "drift",
            "drift_report",
            "SYNTHETIC_DRIFT_ASSESSMENT_COMPLETE",
        ),
        (
            "reference",
            "reference_performance",
            "SYNTHETIC_ROLLING_PERFORMANCE_COMPLETE",
        ),
        (
            "current",
            "current_performance",
            "SYNTHETIC_ROLLING_PERFORMANCE_COMPLETE",
        ),
    )

    for name, key, status in component_specs:

        component = report[key]

        actual = _verify_report(
            component,
            status,
        )

        if actual != report["component_fingerprints"][name]:
            raise ValueError("Component fingerprint mismatch")

        if name != "drift":

            if component["model_id"] != model_id:
                raise ValueError("Component model mismatch")

    reference = report["reference_performance"]
    current = report["current_performance"]

    if reference["policy"] != current["policy"]:
        raise ValueError("Performance policy mismatch")

    reference_cutoff = _timestamp(
        report["reference_as_of"]
    )

    current_cutoff = _timestamp(
        report["current_as_of"]
    )

    if _timestamp(reference["as_of"]) != reference_cutoff:
        raise ValueError("Reference cutoff mismatch")

    if _timestamp(current["as_of"]) != current_cutoff:
        raise ValueError("Current cutoff mismatch")

    if reference_cutoff >= current_cutoff:
        raise ValueError("Invalid cutoff ordering")

    policy = current["policy"]

    longest_window = max(policy["windows"])

    current_start = (
        current_cutoff
        - timedelta(days=longest_window)
    )

    if reference_cutoff > current_start:
        raise ValueError("Reference and current windows overlap")

    critical_metrics = []
    warning_metrics = []

    for days, window in sorted(
        report["performance_comparisons"].items(),
        key=lambda item: int(item[0]),
    ):

        for metric, comparison in sorted(
            window["metrics"].items()
        ):

            status = comparison["status"]

            if status == "CRITICAL":

                critical_metrics.append({
                    "window_days": int(days),
                    "metric": metric,
                })

            elif status == "WARNING":

                warning_metrics.append({
                    "window_days": int(days),
                    "metric": metric,
                })

    policy_fingerprint = _fingerprint({
        "performance_policy": policy,
        "drift_policy": report["drift_report"]["policy"],
        "expected_features": (
            report["drift_report"]["expected_features"]
        ),
        "deterioration_thresholds": (
            report["deterioration_thresholds"]
        ),
    })

    return {
        "fingerprint": fingerprint,
        "reference_cutoff": reference_cutoff,
        "current_cutoff": current_cutoff,
        "current_start": current_start,
        "policy_fingerprint": policy_fingerprint,
        "reference_fingerprint": (
            reference["report_fingerprint"]
        ),
        "health_status": report["health_status"],
        "evidence_complete": report["evidence_complete"],
        "critical_metrics": critical_metrics,
        "warning_metrics": warning_metrics,
        "drift_status": (
            report["drift_report"]["overall_status"]
        ),
    }


def recommend_retraining(
    *,
    health_reports,
    model_id,
    as_of,
    minimum_consecutive_periods=2,
    cooldown_days=30,
    maximum_report_age_days=7,
    last_retraining_at=None,
    fixture_mode=False,
):
    """Recommend manual review without authorizing training."""

    if fixture_mode is not True:
        raise PermissionError("Synthetic fixture mode required")

    model_id = _identity(model_id)
    cutoff = _timestamp(as_of)

    if (
        type(minimum_consecutive_periods) is not int
        or minimum_consecutive_periods < 2
    ):
        raise ValueError("At least two periods required")

    if (
        type(cooldown_days) is not int
        or not 1 <= cooldown_days <= 3650
    ):
        raise ValueError("Invalid cooldown")

    if (
        type(maximum_report_age_days) is not int
        or not 1 <= maximum_report_age_days <= 3650
    ):
        raise ValueError("Invalid report age policy")

    last_retraining = None

    if last_retraining_at is not None:

        last_retraining = _timestamp(
            last_retraining_at
        )

        if last_retraining > cutoff:
            raise ValueError("Future retraining timestamp")

    if not isinstance(health_reports, (list, tuple)):
        raise ValueError("Health report sequence required")

    verified = [
        _verify_health(report, model_id)
        for report in health_reports
    ]

    verified.sort(
        key=lambda item: item["current_cutoff"]
    )

    fingerprints = set()
    cutoffs = set()

    for index, report in enumerate(verified):

        if report["fingerprint"] in fingerprints:
            raise ValueError("Duplicate health report")

        if report["current_cutoff"] in cutoffs:
            raise ValueError("Duplicate monitoring cutoff")

        fingerprints.add(report["fingerprint"])
        cutoffs.add(report["current_cutoff"])

        if report["current_cutoff"] > cutoff:
            raise ValueError("Future monitoring report")

        if index:

            previous = verified[index - 1]

            if (
                report["current_start"]
                < previous["current_cutoff"]
            ):
                raise ValueError(
                    "Monitoring periods overlap"
                )

            if (
                report["policy_fingerprint"]
                != previous["policy_fingerprint"]
            ):
                raise ValueError(
                    "Monitoring policy changed"
                )

            if (
                report["reference_fingerprint"]
                != previous["reference_fingerprint"]
            ):
                raise ValueError(
                    "Reference performance changed"
                )

    eligible = [
        report for report in verified
        if (
            last_retraining is None
            or report["current_start"] >= last_retraining
        )
    ]

    consecutive = 0
    later_start = None

    for report in reversed(eligible):

        if (
            later_start is not None
            and report["current_cutoff"] != later_start
        ):
            break

        if (
            not report["evidence_complete"]
            or not report["critical_metrics"]
        ):
            break

        consecutive += 1
        later_start = report["current_start"]

    cooldown_active = (
        last_retraining is not None
        and cutoff < (
            last_retraining
            + timedelta(days=cooldown_days)
        )
    )

    latest = eligible[-1] if eligible else None

    stale = (
        latest is not None
        and cutoff - latest["current_cutoff"]
        > timedelta(days=maximum_report_age_days)
    )

    blockers = []

    if latest is None:
        blockers.append("NO_ELIGIBLE_HEALTH_REPORTS")

    elif stale:
        blockers.append("STALE_MONITORING_EVIDENCE")

    elif not latest["evidence_complete"]:
        blockers.append("INCOMPLETE_MONITORING_EVIDENCE")

    if cooldown_active:
        blockers.append("RETRAINING_COOLDOWN_ACTIVE")

    if consecutive < minimum_consecutive_periods:
        blockers.append(
            "PERSISTENT_CRITICAL_PERFORMANCE_NOT_ESTABLISHED"
        )

    if latest is None or stale:

        recommendation = "COLLECT_VALID_EVIDENCE"

    elif not latest["evidence_complete"]:

        recommendation = (
            "ESCALATE_INCOMPLETE_CRITICAL_EVIDENCE"
            if latest["health_status"] == "CRITICAL"
            else "COLLECT_VALID_EVIDENCE"
        )

    elif latest["health_status"] == "HEALTHY":

        recommendation = "CONTINUE_RESEARCH_MONITORING"

    elif not latest["critical_metrics"]:

        recommendation = "INVESTIGATE_MODEL_HEALTH"

    elif cooldown_active:

        recommendation = "DEFER_RETRAINING_REVIEW"

    elif consecutive < minimum_consecutive_periods:

        recommendation = "MONITOR_PERSISTENCE"

    else:

        recommendation = "MANUAL_RETRAINING_REVIEW"

    result = {
        "status": (
            "SYNTHETIC_RETRAINING_RECOMMENDATION_COMPLETE"
        ),
        "schema_version": "1.0",
        "model_id": model_id,
        "as_of": cutoff.isoformat(),
        "recommendation": recommendation,
        "manual_review_recommended": (
            recommendation == "MANUAL_RETRAINING_REVIEW"
        ),
        "verified_report_count": len(verified),
        "eligible_report_count": len(eligible),
        "consecutive_critical_periods": consecutive,
        "latest_health_status": (
            latest["health_status"] if latest else None
        ),
        "latest_critical_metrics": (
            latest["critical_metrics"] if latest else []
        ),
        "latest_drift_status": (
            latest["drift_status"] if latest else None
        ),
        "cooldown_active": cooldown_active,
        "latest_report_stale": stale,
        "blockers": blockers,
        "policy": {
            "minimum_consecutive_periods": (
                minimum_consecutive_periods
            ),
            "cooldown_days": cooldown_days,
            "maximum_report_age_days": (
                maximum_report_age_days
            ),
            "last_retraining_at": (
                last_retraining.isoformat()
                if last_retraining is not None
                else None
            ),
        },
        "health_report_fingerprints": [
            report["fingerprint"]
            for report in verified
        ],
        "research_only": True,
        "fixture_mode": True,
        "training_executed": False,
        "retraining_executed": False,
        "registry_modified": False,
        "champion_replaced": False,
        "limitations": [
            "SYNTHETIC_REPORTS_ONLY",
            "HASHES_NOT_INDEPENDENT_AUTHENTICATION",
            "CALLER_SUPPLIED_RETRAINING_HISTORY",
            "DRIFT_PROVENANCE_NOT_CERTIFIED",
            "NONOVERLAPPING_PERIODS_NOT_STATISTICALLY_INDEPENDENT",
            "UNAPPROVED_RETRAINING_POLICY",
            "NO_ECONOMIC_ACCEPTANCE",
            "MANUAL_REVIEW_IS_NOT_TRAINING_AUTHORIZATION",
        ],
    }

    result.update({
        field: False
        for field in AUTHORIZATION_FIELDS
    })

    result["report_fingerprint"] = _fingerprint(result)

    return result
