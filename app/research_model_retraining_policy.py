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



def assess_model_lifecycle(
    *,
    policy,
    expected_policy_fingerprint,
    artifacts,
    health_reports,
    as_of,
    fixture_mode=False,
):
    """Synthetic lifecycle decision; never changes model artifacts.

    The caller supplies an externally retained policy fingerprint.
    It is a synthetic anchor, not administrative authentication.
    """

    from hashlib import sha256

    from app.research_governance_workflow import (
        RETIRED_MODELS,
    )

    if fixture_mode is not True:
        raise PermissionError("Synthetic fixture mode required")

    result = {
        "status": "SYNTHETIC_MODEL_LIFECYCLE_COMPLETE",
        "as_of": None,
        "policy_fingerprint": None,
        "active_model_id": None,
        "selected_model_id": None,
        "decision": "SUSPEND_NEW_EXPOSURE",
        "reason": None,
        "synthetic_new_exposure_blocked": True,
        "verified_models": {},
        "research_only": True,
        "fixture_mode": True,
        "model_loaded": False,
        "registry_modified": False,
        "champion_replaced": False,
        "rollback_executed": False,
        "independent_authority_verified": False,
    }

    result.update({
        field: False
        for field in AUTHORIZATION_FIELDS
    })

    def finish(reason, decision="SUSPEND_NEW_EXPOSURE",
               selected=None):

        result["reason"] = reason
        result["decision"] = decision
        result["selected_model_id"] = selected

        result["synthetic_new_exposure_blocked"] = (
            selected is None
        )

        result["report_fingerprint"] = _fingerprint(result)

        return result

    def digest_valid(value):
        return (
            type(value) is str
            and len(value) == 64
            and all(c in "0123456789abcdef" for c in value)
        )

    def entry_id(entry):

        if type(entry) is not dict or set(entry) != {
            "model_id",
            "artifact_sha256",
            "health_report_fingerprint",
        }:
            raise ValueError("Invalid approved model entry")

        model_id = _identity(entry["model_id"])

        if model_id in RETIRED_MODELS:
            raise ValueError("Retired model")

        if not all(
            digest_valid(entry[field])
            for field in (
                "artifact_sha256",
                "health_report_fingerprint",
            )
        ):
            raise ValueError("Invalid model fingerprint")

        return model_id

    try:
        cutoff = _timestamp(as_of)
        result["as_of"] = cutoff.isoformat()

        if type(policy) is not dict or set(policy) != {
            "active",
            "rollback",
            "valid_from",
            "valid_until",
            "maximum_report_age_days",
        }:
            raise ValueError("Invalid lifecycle policy")

        fingerprint = _fingerprint(policy)

        if (
            not digest_valid(expected_policy_fingerprint)
            or fingerprint != expected_policy_fingerprint
        ):
            raise ValueError("Policy anchor mismatch")

        result["policy_fingerprint"] = fingerprint

        start = _timestamp(policy["valid_from"])
        end = _timestamp(policy["valid_until"])

        if not start <= cutoff < end:
            raise ValueError("Lifecycle policy outside validity")

        age = policy["maximum_report_age_days"]

        if type(age) is not int or not 1 <= age <= 3650:
            raise ValueError("Invalid monitoring age policy")

        active = policy["active"]
        fallback = policy["rollback"]

        active_id = entry_id(active)

        result["active_model_id"] = active_id

        permitted = {active_id}

        if fallback is not None:
            fallback_id = entry_id(fallback)

            if fallback_id == active_id:
                raise ValueError("Rollback identity conflict")

            permitted.add(fallback_id)

        if not isinstance(artifacts, Mapping):
            raise ValueError("Artifact inventory required")

        if not isinstance(health_reports, Mapping):
            raise ValueError("Health inventory required")

        if set(artifacts) - permitted:
            raise ValueError("Unapproved model artifact")

        if set(health_reports) - permitted:
            raise ValueError("Unapproved model health report")

    except Exception:
        return finish("INVALID_OR_EXPIRED_POLICY")

    def verify(entry):

        model_id = entry["model_id"]

        content = artifacts[model_id]

        if (
            type(content) is not bytes
            or not content
            or sha256(content).hexdigest()
                != entry["artifact_sha256"]
        ):
            raise ValueError("Artifact integrity failure")

        health = _verify_health(
            health_reports[model_id],
            model_id,
        )

        if (
            health["fingerprint"]
            != entry["health_report_fingerprint"]
        ):
            raise ValueError("Health anchor mismatch")

        report_time = health["current_cutoff"]

        if (
            report_time > cutoff
            or cutoff - report_time > timedelta(days=age)
        ):
            raise ValueError("Stale or future health evidence")

        result["verified_models"][model_id] = {
            "artifact_sha256": entry["artifact_sha256"],
            "health_fingerprint": health["fingerprint"],
            "health_status": health["health_status"],
        }

        return health

    def healthy(health):
        return (
            health["evidence_complete"] is True
            and health["health_status"] == "HEALTHY"
            and not health["critical_metrics"]
            and not health["warning_metrics"]
        )

    try:
        current = verify(active)

    except Exception:
        return finish("ACTIVE_MODEL_EVIDENCE_INVALID")

    if healthy(current):
        return finish(
            "ACTIVE_MODEL_HEALTHY",
            "KEEP_ACTIVE_FOR_SYNTHETIC_REVIEW",
            active_id,
        )

    if (
        current["health_status"] != "CRITICAL"
        or current["evidence_complete"] is not True
    ):
        return finish(
            "ACTIVE_MODEL_NOT_HEALTHY_OR_INCOMPLETE"
        )

    if fallback is None:
        return finish("NO_PREAPPROVED_ROLLBACK_MODEL")

    try:
        backup = verify(fallback)

        if not healthy(backup):
            raise ValueError("Rollback model not healthy")

        if (
            backup["policy_fingerprint"]
            != current["policy_fingerprint"]
        ):
            raise ValueError("Monitoring policies differ")

    except Exception:
        return finish("ROLLBACK_MODEL_NOT_SUITABLE")

    return finish(
        "PREAPPROVED_ROLLBACK_MODEL_HEALTHY",
        "SELECT_ROLLBACK_FOR_SYNTHETIC_REVIEW",
        fallback["model_id"],
    )
