"""Reconcile the owner-attested O7 cutoff with Option B. No data acquisition."""
from pathlib import Path
from hashlib import sha256
import json
from app import research_option_b_history as history
from app import research_restricted_level_1 as level1

RECORD = "41508d81850f8d71ff1770e9003ab21329b0c380741af8950c12dee07129bcfc"
WARMUP = "1e67198ab9c63973515ecdf8eea65e9bc0bfb9ae8ebdde9ff9f12ee5414f3e55"
SESSIONS = "1dabbe623a403287c8745fc97878886c65d842fc037c1c128fc821ca57aee6a8"
FILE = Path(__file__).resolve().parents[1] / "docs/O7_DEVELOPMENT_HISTORY_EXCLUSION.json"


def _hash(data):
    return sha256(json.dumps(data, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode()).hexdigest()


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate exclusion key")
    return result


def _inputs():
    source = json.loads(FILE.read_text(encoding="utf-8"), object_pairs_hook=_unique)
    if source.pop("record_fingerprint", None) != RECORD or _hash(source) != RECORD:
        raise ValueError("Exclusion record changed")
    option = history.build(fixture_mode=True)
    warm, sessions = option["warmup_sessions"], option["sessions"]
    if (option["calendar_fingerprint"] != history.PIN or _hash(warm) != WARMUP
            or _hash(sessions) != SESSIONS):
        raise ValueError("Option B schedule changed")
    p = level1.policy()
    keys = {"history_independence_verified", "holdout_exclusions_verified",
            "calendar_eligibility_verified"}
    if not keys.issubset(p["additional_checks"]):
        raise ValueError("Missing Level 1 history requirements")
    return source, list(warm), list(sessions)


def _counts(window, cutoff):
    return dict(first=window[0], last=window[-1],
                at_or_before_cutoff=sum(d <= cutoff for d in window),
                inspected_november=sum("2026-11-02" <= d <= "2026-11-12" for d in window),
                october_2026=sum(d.startswith("2026-10-") for d in window))


def assess(*, fixture_mode=False):
    if fixture_mode is not True:
        raise PermissionError("Offline dates only")
    source, warm, sessions = _inputs()
    cutoff = source["development_observation_cutoff"]
    days = warm + sessions
    windows = [_counts(days[i+1:i+51], cutoff) for i in range(len(sessions))]
    result = dict(
        scope="OFFLINE_OPTION_B_DATE_RECONCILIATION", record=RECORD,
        level_1_policy=level1.POLICY_SHA, calendar=history.PIN,
        source_period=[source["evaluation_start"], source["evaluation_end"]],
        option_b_period=[sessions[0], sessions[-1]], cutoff=cutoff,
        evaluation_sessions=len(sessions),
        evaluation_dates_at_or_before_cutoff=sum(d <= cutoff for d in sessions),
        pre_start=_counts(warm, cutoff), first_inclusive=windows[0],
        first_without_inspected_november=next(w["last"] for w in windows if not w["inspected_november"]),
        first_entirely_after_cutoff=next(w["last"] for w in windows if not w["at_or_before_cutoff"]),
        windows_requiring_cutoff_review=sum(w["at_or_before_cutoff"] > 0 for w in windows),
        complete_historical_inventory_verified=source["complete_historical_inventory_verified"],
        independent_external_verification=source["independent_external_verification"],
        launch_reconfirmation_required=source["launch_reconfirmation_required"],
        history_independence_verified=False, holdout_exclusions_verified=False,
        calendar_eligibility_verified=False, operational_authorization=False,
        observation_clock_started=False, collection_authorized=False, execution_authorized=False,
        status="OPERATIONAL_ELIGIBILITY_UNVERIFIED")
    result["report_fingerprint"] = _hash(result)
    return result


def review_history(*, day, decision, rows, purpose, fixture_mode=False):
    """Augment the existing single-history fixture review without certifying its labels."""
    if fixture_mode is not True:
        raise PermissionError("Offline history only")
    report = assess(fixture_mode=True)
    native = history.review(day=day, decision=decision, rows=rows,
                            purpose=purpose, fixture_mode=True)
    dates = [r["session"] for r in rows]
    stats = _counts(dates, report["cutoff"])
    if (stats["first"] != native["first"] or stats["last"] != native["last"]
            or stats["inspected_november"] != native["inspected_dates"]
            or native["access_authorized"] is not False
            or native["operational_authorization"] is not False):
        raise ValueError("History review mismatch")
    return dict(calendar_review=report, synthetic_history=native, inclusive_window=stats,
                history_independence_verified=False, operational_authorization=False)


if __name__ == "__main__":
    print(json.dumps(assess(fixture_mode=True), indent=2))
