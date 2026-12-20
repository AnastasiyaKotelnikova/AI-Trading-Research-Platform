'''Governed prospective evaluation preparation.

Synthetic evidence assessment and candidate manifest preparation.

This workflow does not execute a strategy, certify market data,
approve economic thresholds or authorize operational collection.
'''

from copy import deepcopy

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)

from app.research_prospective_evidence import (
    verify_protocol_snapshot,
    verify_evidence_chain,
)


SCHEMA_VERSION = "1.0"
EVIDENCE_SCOPE = "SYNTHETIC_FIXTURE_ONLY"


def prepare_prospective_evaluation(
    *,
    snapshot,
    records,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    fixture_mode=False,
):
    '''Prepare a deterministic, non-executable research manifest.'''

    if fixture_mode is not True:
        raise ValueError("Synthetic fixture mode required")

    if expected_snapshot_fingerprint is None:
        raise ValueError("Snapshot fingerprint anchor required")

    if expected_head_fingerprint is None:
        raise ValueError("Evidence head fingerprint anchor required")

    snapshot = deepcopy(snapshot)
    records = deepcopy(records)

    snapshot_result = verify_protocol_snapshot(
        snapshot,
        expected_snapshot_fingerprint=
            expected_snapshot_fingerprint,
        fixture_mode=True,
    )

    evidence_result = verify_evidence_chain(
        snapshot,
        records,
        expected_snapshot_fingerprint=
            expected_snapshot_fingerprint,
        expected_head_fingerprint=
            expected_head_fingerprint,
        fixture_mode=True,
    )

    payload = snapshot["payload"]
    protocol = payload["protocol"]

    planned_sessions = payload["evaluation_sessions"]

    execution = protocol["execution"]
    thresholds = protocol["economic_thresholds"]

    entry_delay = execution["entry_delay_sessions"]

    minimum_sessions = payload["minimum_sessions"]
    extended_sessions = payload["extended_sessions"]

    candidate_manifest = []
    session_manifest = []
    missing_sessions = []
    unknown_action_sessions = []
    excluded_candidates = []

    captured_count = 0

    for index, envelope in enumerate(records):

        record = envelope["payload"]

        if record["provider_provenance"] == (
            "SYNTHETIC_QUARANTINE_CAPTURE_V1"
        ):
            raise PermissionError(
                "Quarantined evidence cannot enter economic evaluation"
            )

        session = record["session"]

        action_status = record["corporate_action_status"]

        session_manifest.append({
            "session": session,
            "sequence": record["sequence"],
            "captured_at": record["captured_at"],
            "status": record["status"],
            "record_fingerprint":
                envelope["record_fingerprint"],
            "source_artifacts":
                deepcopy(record["source_artifacts"]),
            "provider_provenance":
                record["provider_provenance"],
            "corporate_action_status": action_status,
            "missing_reason": record["missing_reason"],
        })

        if record["status"] == "MISSING":

            missing_sessions.append(session)
            continue

        captured_count += 1

        if action_status == "UNKNOWN":
            unknown_action_sessions.append(session)

        entry_index = index + entry_delay

        entry_session = (
            planned_sessions[entry_index]
            if entry_index < len(planned_sessions)
            else None
        )

        for candidate in record["candidates"]:

            item = {
                "symbol": candidate["symbol"],
                "signal_date": session,
                "rank": candidate["rank"],
                "score": candidate["score"],
                "approved": candidate["approved"],
                "captured_at": record["captured_at"],
                "earliest_entry_session": entry_session,
                "source_record_fingerprint":
                    envelope["record_fingerprint"],
                "execution_authorized": False,
            }

            if not candidate["approved"]:
                reason = "CANDIDATE_NOT_APPROVED"

            elif action_status == "UNKNOWN":
                reason = "CORPORATE_ACTION_EVIDENCE_UNKNOWN"

            elif entry_session is None:
                reason = "ENTRY_OUTSIDE_EVALUATION_WINDOW"

            else:
                reason = None

            if reason is not None:

                excluded_candidates.append({
                    **item,
                    "reason": reason,
                })

                continue

            candidate_manifest.append(item)

    recorded_count = len(records)
    planned_count = len(planned_sessions)

    recorded_coverage = (
        captured_count / recorded_count
        if recorded_count
        else 0.0
    )

    planned_coverage = captured_count / planned_count

    required_coverage = thresholds["minimum_data_coverage"]

    minimum_capture_count_reached = (
        captured_count >= minimum_sessions
    )

    extended_capture_count_reached = (
        captured_count >= extended_sessions
    )

    coverage_requirement_met = (
        recorded_count > 0
        and recorded_coverage >= required_coverage
    )

    all_sessions_recorded = recorded_count == planned_count

    planned_coverage_requirement_met = (
        planned_coverage >= required_coverage
    )

    blockers = []

    if not minimum_capture_count_reached:
        blockers.append("MINIMUM_CAPTURE_COUNT_NOT_REACHED")

    if not extended_capture_count_reached:
        blockers.append("EXTENDED_CAPTURE_COUNT_NOT_REACHED")

    if not coverage_requirement_met:
        blockers.append("RECORDED_COVERAGE_BELOW_THRESHOLD")

    if not planned_coverage_requirement_met:
        blockers.append("PLANNED_COVERAGE_BELOW_THRESHOLD")

    if not all_sessions_recorded:
        blockers.append("EVALUATION_WINDOW_NOT_FULLY_RECORDED")

    if unknown_action_sessions:
        blockers.append("UNKNOWN_CORPORATE_ACTION_EVIDENCE")

    if not candidate_manifest:
        blockers.append("NO_ELIGIBLE_CANDIDATE_RECORDS")

    structural_observation_checks_passed = not blockers

    operational_blockers = [
        "SYNTHETIC_EVIDENCE_ONLY",
        "HYPOTHESIS_AND_DATA_CONTRACT_NOT_APPROVED",
        "ACTUAL_CONFIGURATION_NOT_FROZEN",
        "PROVIDER_USAGE_NOT_AUTHORIZED",
        "SOURCE_ARTIFACTS_NOT_INDEPENDENTLY_VERIFIED",
        "IMMUTABLE_STORAGE_NOT_ESTABLISHED",
        "TRUSTED_TIMESTAMPS_NOT_ESTABLISHED",
        "DEVELOPMENT_HISTORY_NOT_INDEPENDENTLY_VERIFIED",
        "EXECUTION_COST_CALIBRATION_PENDING",
        "ECONOMIC_THRESHOLDS_NOT_APPROVED",
        "EXECUTION_AUTHORIZATION_NOT_GRANTED",
    ]

    manifest = {
        "schema_version": SCHEMA_VERSION,
        "experiment_id": payload["experiment_id"],
        "protocol_fingerprint":
            payload["protocol_fingerprint"],
        "snapshot_fingerprint":
            snapshot_result["snapshot_fingerprint"],
        "evidence_head_fingerprint":
            evidence_result["head_fingerprint"],
        "evidence_scope": EVIDENCE_SCOPE,
        "planned_sessions": list(planned_sessions),
        "session_manifest": session_manifest,
        "candidate_manifest": candidate_manifest,
        "excluded_candidates": excluded_candidates,
        "missing_sessions": missing_sessions,
        "unknown_action_sessions": unknown_action_sessions,
        "execution_configuration": deepcopy(execution),
        "benchmark_configuration":
            deepcopy(protocol["benchmarks"]),
        "economic_thresholds": deepcopy(thresholds),
        "required_report_metrics":
            list(protocol["report_metrics"]),
    }

    result = {
        "status": "SYNTHETIC_PROSPECTIVE_PREPARATION_COMPLETE",
        "schema_version": SCHEMA_VERSION,
        "research_only": True,
        "fixture_mode": True,
        "evidence_scope": EVIDENCE_SCOPE,
        "snapshot_verified":
            snapshot_result["snapshot_verified"],
        "evidence_chain_verified":
            evidence_result["chain_verified"],
        "snapshot_anchor_checked":
            snapshot_result["external_anchor_checked"],
        "head_anchor_checked":
            evidence_result["external_head_anchor_checked"],
        "planned_session_count": planned_count,
        "recorded_session_count": recorded_count,
        "captured_session_count": captured_count,
        "missing_session_count": len(missing_sessions),
        "unrecorded_session_count":
            planned_count - recorded_count,
        "recorded_coverage": recorded_coverage,
        "planned_coverage": planned_coverage,
        "required_coverage": required_coverage,
        "minimum_capture_count_reached":
            minimum_capture_count_reached,
        "extended_capture_count_reached":
            extended_capture_count_reached,
        "recorded_coverage_requirement_met":
            coverage_requirement_met,
        "planned_coverage_requirement_met":
            planned_coverage_requirement_met,
        "all_sessions_recorded": all_sessions_recorded,
        "structural_observation_checks_passed":
            structural_observation_checks_passed,
        "structural_blockers": blockers,
        "operational_blockers": operational_blockers,
        "candidate_count": len(candidate_manifest),
        "excluded_candidate_count": len(excluded_candidates),
        "manifest": manifest,
        "manifest_fingerprint":
            protocol_fingerprint(manifest),
        "operationally_ready": False,
        "execution_authorized": False,
        "evaluation_complete": False,
        "backtest_executed": False,
        "immutable_storage_established": False,
        "trusted_timestamp_established": False,
        "source_artifacts_independently_verified": False,
        "authorization_gates": {
            gate: False for gate in "ABCDEFG"
        },
    }

    result.update({
        name: False
        for name in AUTHORIZATION_FIELDS
    })

    result["result_fingerprint"] = protocol_fingerprint(
        result
    )

    return result
