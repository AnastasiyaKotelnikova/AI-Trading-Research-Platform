"""Read-only synthetic prospective collection monitoring."""

from datetime import date

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)

from app.research_prospective_capture import (
    verify_capture_store,
)

from app.research_prospective_capture_workflow import (
    PROVIDER as LEGACY_PROVIDER,
    replay_capture_workflow,
)

from app.research_quarantine_capture import (
    PROVIDER as QUARANTINE_PROVIDER,
    replay_quarantine_capture,
)

from app.research_quarantine_configuration import (
    verify_quarantine_configuration,
)

from app.research_configuration_binding import (
    build_configuration_binding,
)


def monitor_collection(
    *,
    path,
    through_session,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    expected_amendment_fingerprint,
    fixture_mode=False,
):
    """Inspect evidence without collecting or executing anything.

    through_session is an explicit synthetic reporting cutoff,
    not an independently verified current date or timestamp.
    """

    if fixture_mode is not True:
        raise PermissionError("Synthetic fixture mode required")

    if type(through_session) is not str:
        raise ValueError("Reporting cutoff must be an ISO date")

    cutoff = date.fromisoformat(through_session)

    if cutoff.isoformat() != through_session:
        raise ValueError("Noncanonical reporting cutoff")

    verify_quarantine_configuration(
        expected_amendment_fingerprint=
            expected_amendment_fingerprint,
        fixture_mode=True,
    )

    options = {
        "path": path,
        "expected_snapshot_fingerprint":
            expected_snapshot_fingerprint,
        "expected_head_fingerprint":
            expected_head_fingerprint,
        "fixture_mode": True,
    }

    current = verify_capture_store(**options)

    if current["head_fingerprint"] != expected_head_fingerprint:
        raise ValueError("Missing or stale external head anchor")

    approved = build_configuration_binding(
        fixture_mode=True
    )["snapshot"]

    if current["snapshot"] != approved:
        raise ValueError("Approved configuration snapshot mismatch")

    payload = current["snapshot"]["payload"]

    planned = list(payload["evaluation_sessions"])

    records = current["session_records"]

    by_session = {
        record["session"]: record
        for record in records
    }

    if len(by_session) != len(records):
        raise ValueError("Duplicate session evidence")

    if set(by_session) - set(planned):
        raise ValueError("Unplanned session evidence")

    if any(session > through_session for session in by_session):
        raise ValueError("Evidence beyond reporting cutoff")

    providers = {
        record["provider_provenance"]
        for record in records
    }

    replay_fingerprint = None
    replay_mode = "EMPTY_STORE"

    if providers == {QUARANTINE_PROVIDER}:

        replay = replay_quarantine_capture(
            **options,
            expected_amendment_fingerprint=
                expected_amendment_fingerprint,
        )

        replay_fingerprint = replay["replay_fingerprint"]
        replay_mode = "QUARANTINE"

    elif providers == {LEGACY_PROVIDER}:

        replay = replay_capture_workflow(**options)

        replay_fingerprint = replay["replay_fingerprint"]
        replay_mode = "LEGACY_SYNTHETIC"

    elif providers:
        raise ValueError(
            "Mixed or unsupported capture provenance"
        )

    counts = {
        "QUARANTINED": 0,
        "LEGACY_SYNTHETIC": 0,
        "MISSING": 0,
        "UNRECORDED": 0,
        "FUTURE": 0,
    }

    sessions = []

    for session in planned:

        record = by_session.get(session)

        if session > through_session:
            classification = "FUTURE"

        elif record is None:
            classification = "UNRECORDED"

        elif record["status"] == "MISSING":
            classification = "MISSING"

        elif record["status"] != "CAPTURED":
            raise ValueError("Unsupported session status")

        elif record["provider_provenance"] == QUARANTINE_PROVIDER:
            classification = "QUARANTINED"

        else:
            classification = "LEGACY_SYNTHETIC"

        counts[classification] += 1

        sessions.append({
            "session": session,
            "classification": classification,
            "recorded": record is not None,
            "economically_valid": False,
            "missing_reason": (
                record["missing_reason"]
                if record is not None
                else None
            ),
        })

    due_count = len(planned) - counts["FUTURE"]

    recorded_count = len(records)

    captured_count = (
        counts["QUARANTINED"]
        + counts["LEGACY_SYNTHETIC"]
    )

    blockers = ["SYNTHETIC_EVIDENCE_ONLY"]

    if not due_count:
        blockers.append("NO_SESSIONS_DUE")

    if counts["UNRECORDED"]:
        blockers.append("UNRECORDED_DUE_SESSIONS")

    if counts["MISSING"]:
        blockers.append("EXPLICITLY_MISSING_SESSIONS")

    if counts["QUARANTINED"]:
        blockers.append("QUARANTINED_SESSIONS")

    if counts["LEGACY_SYNTHETIC"]:
        blockers.append("LEGACY_EVIDENCE_NOT_OPERATIONALLY_VALID")

    report = {
        "schema": "O7_COLLECTION_MONITOR_V1",
        "scope": "OFFLINE_SYNTHETIC_ONLY",
        "through_session": through_session,
        "snapshot_fingerprint":
            expected_snapshot_fingerprint,
        "amendment_fingerprint":
            expected_amendment_fingerprint,
        "head_fingerprint":
            expected_head_fingerprint,
        "replay_fingerprint": replay_fingerprint,
        "replay_mode": replay_mode,
        "store_integrity_verified": True,
        "external_head_anchor_checked":
            expected_head_fingerprint is not None,
        "empty_store_confirmed": not records,
        "planned_session_count": len(planned),
        "due_session_count": due_count,
        "recorded_session_count": recorded_count,
        "captured_session_count": captured_count,
        "economically_valid_session_count": 0,
        "classification_counts": counts,
        "recording_coverage": (
            recorded_count / due_count
            if due_count else None
        ),
        "capture_coverage": (
            captured_count / due_count
            if due_count else None
        ),
        "economic_coverage": (
            0.0 if due_count else None
        ),
        "required_coverage":
            payload["protocol"]["economic_thresholds"][
                "minimum_data_coverage"
            ],
        "minimum_sessions": payload["minimum_sessions"],
        "extended_sessions": payload["extended_sessions"],
        "minimum_economic_observation_reached": False,
        "extended_economic_observation_reached": False,
        "sessions": sessions,
        "blockers": blockers,
        "operationally_ready": False,
        "economic_acceptance": False,
        "economic_evaluation_authorized": False,
        "collection_authorized": False,
        "execution_authorized": False,
        "operational_authorization": False,
        "observation_clock_started": False,
        "trusted_timestamp_established": False,
        "source_artifacts_independently_verified": False,
        **{field: False for field in AUTHORIZATION_FIELDS},
    }

    return {
        "status": "SYNTHETIC_COLLECTION_MONITOR_COMPLETE",
        "report": report,
        "report_fingerprint": protocol_fingerprint(report),
    }
