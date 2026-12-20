"""O7-C descriptive quality review of an anchored synthetic store only."""

from itertools import groupby


def _summarize(rows, sessions, minimum):
    """Partition the scheduled prefix. No economic eligibility is inferred."""
    if not sessions or not 0 < minimum <= len(sessions):
        raise ValueError("Invalid review window")
    if [r["session"] for r in rows] != list(sessions):
        raise ValueError("Session alignment mismatch")

    groups = {key: [] for key in (
        "LEGACY_SYNTHETIC", "QUARANTINED", "MISSING", "UNRECORDED"
    )}
    reasons = {}
    for row in rows:
        kind = row["classification"]
        if kind not in groups or row["economically_valid"] is not False:
            raise ValueError("Unsupported interim evidence")
        if row["recorded"] is not (kind != "UNRECORDED"):
            raise ValueError("Inconsistent record status")
        day = row["session"]
        groups[kind].append(day)
        if kind == "MISSING":
            reason = row["missing_reason"]
            if not isinstance(reason, str) or not reason.strip():
                raise ValueError("Missing reason required")
            reasons[day] = reason

    captured = len(groups["LEGACY_SYNTHETIC"]) + len(groups["QUARANTINED"])
    gaps = {"MISSING", "UNRECORDED"}
    runs = groupby(rows, key=lambda r: r["classification"] in gaps)
    longest = max((sum(1 for _ in run) for gap, run in runs if gap), default=0)
    return {
        "groups": groups,
        "missing_reasons": reasons,
        "unexplained_sessions": groups["UNRECORDED"],
        "longest_capture_gap_sessions": longest,
        "scheduled": len(sessions),
        "recorded": len(sessions) - len(groups["UNRECORDED"]),
        "raw_captures": captured,
        "raw_capture_fraction": captured / len(sessions),
        "minimum_captures": minimum,
        "raw_count_only_met": captured >= minimum,
        "raw_count_shortfall": max(0, minimum - captured),
        "valid_economic_sessions": 0,
        "economic_coverage_met": False,
    }


def review_interim(*, path, expected_snapshot_fingerprint,
                   expected_head_fingerprint, expected_amendment_fingerprint,
                   fixture_mode=False):
    """Run O7-B at the frozen cutoff. Supply a store ending by session 60."""
    if fixture_mode is not True:
        raise PermissionError("Synthetic fixture mode required")

    from app.research_collection_monitor import monitor_collection
    from app.research_configuration_binding import (
        EXPECTED_CALENDAR, load_configuration_records,
    )
    from app.research_fixed_evaluation import (
        INTERIM_SESSIONS, MINIMUM_INTERIM_CAPTURED, verify_fixed_evaluation_calendar,
    )
    from app.research_prospective_protocol import AUTHORIZATION_FIELDS, protocol_fingerprint

    plan = load_configuration_records(fixture_mode=True)["O6-D"]["verified_synthetic_calendar"]
    calendar = list(verify_fixed_evaluation_calendar(
        plan, EXPECTED_CALENDAR, fixture_mode=True
    ))
    days = calendar[:INTERIM_SESSIONS]
    if (len(days) != 60 or days[-1] != plan["interim_session"]
            or MINIMUM_INTERIM_CAPTURED != plan["minimum_interim_captured"]
            or MINIMUM_INTERIM_CAPTURED != 57):
        raise ValueError("Frozen interim policy mismatch")

    result = monitor_collection(
        path=path, through_session=days[-1],
        expected_snapshot_fingerprint=expected_snapshot_fingerprint,
        expected_head_fingerprint=expected_head_fingerprint,
        expected_amendment_fingerprint=expected_amendment_fingerprint,
        fixture_mode=True,
    )
    monitor = result["report"]
    rows = monitor["sessions"]
    if (protocol_fingerprint(monitor) != result["report_fingerprint"]
            or monitor["scope"] != "OFFLINE_SYNTHETIC_ONLY"
            or monitor["store_integrity_verified"] is not True
            or monitor["through_session"] != days[-1]
            or monitor["due_session_count"] != len(days)
            or monitor["economically_valid_session_count"] != 0
            or [r["session"] for r in rows] != calendar
            or any(r["classification"] != "FUTURE" or r["recorded"]
                   for r in rows[len(days):])):
        raise ValueError("Inconsistent monitor evidence")

    quality = _summarize(rows[:len(days)], days, MINIMUM_INTERIM_CAPTURED)
    if (quality["raw_captures"] != monitor["captured_session_count"]
            or quality["recorded"] != monitor["recorded_session_count"]):
        raise ValueError("Capture counts disagree")

    report = {
        "schema": "O7_C_INTERIM_REVIEW_V1",
        "scope": monitor["scope"],
        "policy": "DESCRIPTIVE_ONLY_NO_EARLY_STOP",
        "cutoff_session": days[-1],
        "calendar_fingerprint": EXPECTED_CALENDAR,
        "monitor_fingerprint": result["report_fingerprint"],
        "snapshot_fingerprint": monitor["snapshot_fingerprint"],
        "head_fingerprint": monitor["head_fingerprint"],
        "amendment_fingerprint": monitor["amendment_fingerprint"],
        "quality": quality,
        "blockers": monitor["blockers"],
        "portfolio_risk": {
            "status": "UNAVAILABLE_NO_VERIFIED_INTERIM_VALUATIONS",
            "maximum_drawdown_pct": None,
            "execution_costs_usd": None,
            "benchmark_comparisons": None,
        },
        "economic_decision": "NOT_EVALUABLE",
        "interim_acceptance": False,
        "early_stopping_allowed": False,
        "optimization_allowed": False,
        "extension_allowed": False,
        "observation_clock_started": False,
        "operational_authorization": False,
        "collection_authorized": False,
        "execution_authorized": False,
        "economic_evaluation_authorized": False,
        **{field: False for field in AUTHORIZATION_FIELDS},
    }
    return {"report": report, "report_fingerprint": protocol_fingerprint(report)}
