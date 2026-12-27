"""Offline continuity check between two synthetic Option B inventories."""
from datetime import datetime
from app import research_option_b_inventory as inv

dates = inv.dates
SCOPE = "SYNTHETIC_OPTION_B_PRESTART_V1"


def _instant(value):
    if type(value) is not str:
        raise ValueError("Timestamp required")
    t = datetime.fromisoformat(value)
    if t.utcoffset() is None:
        raise ValueError("Time zone required")
    return t


def review(*, prestart, expected_prestart, first, fixture_mode=False):
    if fixture_mode is not True or type(first) is not dict or first.get("fixture_mode") is not True:
        raise PermissionError("Offline fixtures only")
    if (type(prestart) is not dict or set(prestart) != {
            "scope", "owner", "security", "purpose", "as_of", "rows", "prior_use"}
            or prestart["scope"] != SCOPE or prestart["owner"] != inv.PIN
            or prestart["security"] != first.get("security")
            or prestart["purpose"] != first.get("purpose")
            or type(expected_prestart) is not str or dates._hash(prestart) != expected_prestart):
        raise ValueError("Pre-start context or anchor mismatch")
    _, warm, sessions = dates._inputs()
    if first.get("day") != sessions[0]:
        raise ValueError("First signal session required")
    native = inv.review(**first)
    rows, uses = prestart["rows"], prestart["prior_use"]
    if any(type(x) is not list or len(x) != len(warm) for x in (rows, uses)):
        raise ValueError("Incomplete pre-start inventory")
    ex = dates.history.xcals.get_calendar("XNYS")
    at = _instant(prestart["as_of"])
    if not ex.session_close(warm[-1]).to_pydatetime() <= at < ex.session_open(sessions[0]).to_pydatetime():
        raise ValueError("Outside synthetic pre-start interval")
    for d, row, use in zip(warm, rows, uses, strict=True):
        if (type(row) is not dict or set(row) != {"session","available_at","holdout","independent"}
                or row["session"] != d or row["holdout"] is not False
                or row["independent"] is not True
                or use not in ("UNKNOWN","INSPECTED","DEVELOPMENT","UNUSED")):
            raise ValueError("Invalid pre-start declaration")
        if not ex.session_close(d).to_pydatetime() <= _instant(row["available_at"]) <= at:
            raise ValueError("Pre-start availability mismatch")
    if (rows[1:] != first["rows"][:-1]
            or uses[1:] != [e["prior_use"] for e in first["manifest"]["entries"][:-1]]):
        raise ValueError("Overlapping declarations changed")
    pending = [item for item in native["pending"] if item["session"] in warm]
    reasons = ["CUTOFF_REVIEW", "INSPECTED_RANGE"]
    if uses[0] == "UNKNOWN":
        reasons.append("UNRESOLVED_USE")
    elif uses[0] != "UNUSED":
        reasons.append("PRIOR_USE_REVIEW")
    pending.insert(0, dict(session=warm[0], reasons=reasons))
    result = dict(scope=SCOPE, security=prestart["security"], prestart_hash=expected_prestart,
                  first_report=native["report_fingerprint"], prestart_only=warm[0],
                  signal_only=sessions[0], overlap=len(warm)-1, distinct_sessions=len(warm)+1,
                  prestart_pending=pending, first_pending=native["pending"],
                  fixture_decision="REVIEW_REQUIRED", launch_reconfirmation_required=True,
                  history_independence_verified=False, holdout_exclusions_verified=False,
                  calendar_eligibility_verified=False, complete_historical_inventory_verified=False,
                  independent_external_verification=False, access_authorized=False,
                  operational_authorization=False, observation_clock_started=False,
                  collection_authorized=False, execution_authorized=False)
    result["report_fingerprint"] = dates._hash(result)
    return result
