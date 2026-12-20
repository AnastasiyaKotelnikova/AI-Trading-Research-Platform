"""Descriptive O7-D reconciliation. No execution or economic assessment."""

from app.research_interim_review import _summarize


def _reconcile(rows, plan, anchor):
    from app.research_fixed_evaluation import capture_coverage

    days = plan["sessions"]
    n = plan["interim_session_count"]
    interim = _summarize(rows[:n], days[:n], plan["minimum_interim_captured"])
    full = _summarize(rows, days, plan["minimum_final_captured"])
    result = {
        "interim_prefix": interim,
        "full_window": full,
        "inventory_complete": not full["unexplained_sessions"],
        "both_raw_thresholds_met": None,
        "coverage_status": "INCOMPLETE_INVENTORY",
    }
    # O6 requires a reason for each absent capture. Never invent one.
    if full["unexplained_sessions"]:
        return result
    captures = [r["session"] for r in rows if r["classification"] != "MISSING"]
    coverage = capture_coverage(plan, anchor, captures, full["missing_reasons"],
                                fixture_mode=True)
    for prefix, summary in (("interim", interim), ("final", full)):
        if (coverage[prefix + "_captured"] != summary["raw_captures"]
                or coverage[prefix + "_coverage_met"] != summary["raw_count_only_met"]):
            raise ValueError("Fixed coverage disagreement")
    result["both_raw_thresholds_met"] = (
        coverage["interim_coverage_met"] and coverage["final_coverage_met"]
    )
    result["coverage_status"] = "RAW_COUNTS_RECONCILED"
    return result


def review_extended(*, path, expected_snapshot_fingerprint,
                    expected_head_fingerprint, expected_amendment_fingerprint,
                    fixture_mode=False):
    """Inspect one anchored store at the final calendar cutoff, in fixture mode."""
    if fixture_mode is not True:
        raise PermissionError("Synthetic fixture mode required")

    from app.research_collection_monitor import monitor_collection
    from app.research_configuration_binding import EXPECTED_CALENDAR, load_configuration_records
    from app.research_fixed_evaluation import verify_fixed_evaluation_calendar
    from app.research_prospective_protocol import AUTHORIZATION_FIELDS, protocol_fingerprint

    plan = load_configuration_records(fixture_mode=True)["O6-D"]["verified_synthetic_calendar"]
    days = list(verify_fixed_evaluation_calendar(plan, EXPECTED_CALENDAR, fixture_mode=True))
    result = monitor_collection(
        path=path, through_session=days[-1], fixture_mode=True,
        expected_snapshot_fingerprint=expected_snapshot_fingerprint,
        expected_head_fingerprint=expected_head_fingerprint,
        expected_amendment_fingerprint=expected_amendment_fingerprint,
    )
    m = result["report"]
    if (protocol_fingerprint(m) != result["report_fingerprint"]
            or m["scope"] != "OFFLINE_SYNTHETIC_ONLY"
            or m["store_integrity_verified"] is not True
            or m["head_fingerprint"] != expected_head_fingerprint
            or m["snapshot_fingerprint"] != expected_snapshot_fingerprint
            or m["amendment_fingerprint"] != expected_amendment_fingerprint
            or m["through_session"] != days[-1]
            or m["due_session_count"] != len(days)
            or m["economically_valid_session_count"] != 0):
        raise ValueError("Final monitor binding mismatch")

    quality = _reconcile(m["sessions"], plan, EXPECTED_CALENDAR)
    full = quality["full_window"]
    if (full["recorded"] != m["recorded_session_count"]
            or full["raw_captures"] != m["captured_session_count"]):
        raise ValueError("Monitor counts disagree")

    report = {
        "schema": "O7_D_EXTENDED_REVIEW_V1",
        "scope": m["scope"],
        "cutoff_session": days[-1],
        "interim_session": plan["interim_session"],
        "calendar_fingerprint": EXPECTED_CALENDAR,
        "monitor_fingerprint": result["report_fingerprint"],
        "head_fingerprint": expected_head_fingerprint,
        "snapshot_fingerprint": expected_snapshot_fingerprint,
        "amendment_fingerprint": expected_amendment_fingerprint,
        "quality": quality,
        "blockers": m["blockers"],
        "economic_decision": "NOT_EVALUABLE",
        "observation_clock_started": False,
        "operational_authorization": False,
        "economic_evaluation_authorized": False,
        "collection_authorized": False,
        "execution_authorized": False,
        "extension_allowed": False,
        "evaluation_complete": False,
        **{key: False for key in AUTHORIZATION_FIELDS},
    }
    return {"report": report, "report_fingerprint": protocol_fingerprint(report)}
