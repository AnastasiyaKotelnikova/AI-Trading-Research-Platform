"""O7-E opt-in offline reconciliation of an existing O5-D execution result."""

from copy import deepcopy

BASE = "SYNTHETIC_BOUND_EXECUTION_COMPLETE"
FIDELITY = "SYNTHETIC_FIDELITY_BOUND_EXECUTION_COMPLETE"


def _match_inventory(manifest, replay_id, days, captured, missing):
    for field, expected in (
        ("replay_fingerprint", replay_id),
        ("execution_sessions", list(days)),
        ("captured_sessions", list(captured)),
        ("missing_sessions", missing),
    ):
        if manifest.get(field) != expected:
            raise ValueError("Replay mismatch: " + field)


def _route(result, fee):
    manifest = result["manifest"]
    if fee is None:
        if result["status"] != BASE or "fee_configuration_fingerprint" in manifest:
            raise ValueError("Explicit Fidelity fee anchor required or invalid base result")
        return "BASE"
    if (type(fee) is not str or len(fee) != 64 or result["status"] != FIDELITY
            or manifest.get("fee_configuration_fingerprint") != fee):
        raise ValueError("Fidelity fee anchor mismatch")
    return "FIDELITY"


def _quality(records, plan, calendar_anchor, provider):
    from app.research_bound_execution import _coverage_inputs
    from app.research_extended_review import _reconcile

    if any(e["payload"]["provider_provenance"] != provider for e in records):
        raise ValueError("Expected homogeneous O5-D provenance")
    days = plan["sessions"]
    captured, missing = _coverage_inputs(records, days)
    # O7-D's descriptive bucket only. Native O5-D records remain unchanged.
    rows = [dict(session=day, recorded=True, economically_valid=False,
                 classification="MISSING" if day in missing else "LEGACY_SYNTHETIC",
                 missing_reason=missing.get(day)) for day in days]
    quality = _reconcile(rows, plan, calendar_anchor)
    if not quality["inventory_complete"]:
        raise ValueError("Incomplete session inventory")
    return captured, missing, quality


def assess_reconciled(*, capture_path, execution_result, expected_result_fingerprint,
                      expected_head_fingerprint, expected_fixture_input_fingerprint,
                      expected_amendment_fingerprint,
                      expected_fee_configuration_fingerprint=None, fixture_mode=False):
    """Verify replay and invoke one existing assessor. Never run an execution engine."""
    if fixture_mode is not True:
        raise PermissionError("Synthetic fixture mode required")

    from app.research_configuration_binding import (
        EXPECTED_CALENDAR, load_configuration_records, replay_bound_evidence,
    )
    from app.research_bound_execution import EXPECTED_BINDING, EXPECTED_SNAPSHOT
    from app.research_evidence_integration import PROVIDER
    from app.research_prospective_protocol import AUTHORIZATION_FIELDS, protocol_fingerprint
    from app.research_quarantine_configuration import verify_quarantine_configuration

    verify_quarantine_configuration(
        expected_amendment_fingerprint=expected_amendment_fingerprint, fixture_mode=True)
    result = deepcopy(execution_result)
    unsigned = result.copy()
    if (unsigned.pop("result_fingerprint", None) != expected_result_fingerprint
            or protocol_fingerprint(unsigned) != expected_result_fingerprint):
        raise ValueError("Execution result anchor mismatch")
    manifest = result["manifest"]
    if protocol_fingerprint(manifest) != result["manifest_fingerprint"]:
        raise ValueError("Execution manifest mismatch")
    for field, expected in (
        ("head_fingerprint", expected_head_fingerprint),
        ("fixture_input_fingerprint", expected_fixture_input_fingerprint),
        ("calendar_fingerprint", EXPECTED_CALENDAR),
        ("snapshot_fingerprint", EXPECTED_SNAPSHOT),
        ("binding_fingerprint", EXPECTED_BINDING),
    ):
        if not expected or manifest.get(field) != expected:
            raise ValueError("Execution anchor mismatch: " + field)
    mode = _route(result, expected_fee_configuration_fingerprint)
    bound = replay_bound_evidence(
        capture_path=capture_path, expected_binding_fingerprint=EXPECTED_BINDING,
        expected_snapshot_fingerprint=EXPECTED_SNAPSHOT,
        expected_head_fingerprint=expected_head_fingerprint, fixture_mode=True)
    if bound["complete_session_inventory"] is not True:
        raise ValueError("Incomplete O5-D session inventory")
    replay = bound["replay"]
    plan = load_configuration_records(fixture_mode=True)["O6-D"]["verified_synthetic_calendar"]
    captured, missing, quality = _quality(replay["records"], plan, EXPECTED_CALENDAR, PROVIDER)
    _match_inventory(manifest, replay["replay_fingerprint"], plan["sessions"], captured, missing)
    if result["coverage_requirements_met"] is not quality["both_raw_thresholds_met"]:
        raise ValueError("Coverage disagreement")

    extra = {}
    if mode == "FIDELITY":
        from app.research_fidelity_bound_economic_assessment import assess_bound_execution
        extra["expected_fee_configuration_fingerprint"] = expected_fee_configuration_fingerprint
    else:
        from app.research_bound_economic_assessment import assess_bound_execution
    assessment = assess_bound_execution(
        execution_result=result, expected_result_fingerprint=expected_result_fingerprint,
        expected_head_fingerprint=expected_head_fingerprint,
        expected_fixture_input_fingerprint=expected_fixture_input_fingerprint,
        fixture_mode=True, **extra)
    if (assessment["source_execution_fingerprint"] != expected_result_fingerprint
            or assessment["source_manifest_fingerprint"] != result["manifest_fingerprint"]
            or assessment["capture_coverage"] != result["capture_coverage"]
            or assessment["economic_decision"] != "NOT_EVALUABLE_OPERATIONALLY"
            or assessment["economic_assessment_complete"] is not False):
        raise ValueError("Unexpected assessment binding or scope")
    report = {
        "schema": "O7_E_SYNTHETIC_RECONCILIATION_V1", "mode": mode,
        "provider_provenance": PROVIDER, "quality": quality,
        "replay_fingerprint": replay["replay_fingerprint"],
        "head_fingerprint": expected_head_fingerprint,
        "review_amendment_fingerprint": expected_amendment_fingerprint,
        "quarantine_applied_at_capture_certified": False,
        "assessment": assessment, "economic_decision": "NOT_EVALUABLE_OPERATIONALLY",
        "operational_authorization": False, "collection_authorized": False,
        "execution_authorized": False, "observation_clock_started": False,
        "economic_evaluation_authorized": False,
        **{key: False for key in AUTHORIZATION_FIELDS},
    }
    return {"report": report, "report_fingerprint": protocol_fingerprint(report)}
