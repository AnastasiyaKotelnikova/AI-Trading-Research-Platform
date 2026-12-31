"""Future-only O7 applicability. Synthetic declarations only, no release authority."""
from datetime import date, datetime
import json
import re

from app.research_independent_calendar_v1 import fingerprint
from app.research_option_b_binding_v2 import FLAGS, verify
from app.research_option_b_history_v2 import review, xcals
from app.research_option_b_exclusion import RECORD, FILE, _hash, _unique

VERSION = "FUTURE_ONLY_O7_PRESTART_V2"
CHECKS = ("direct", "indirect", "label_5", "label_20")
SOURCES = ("membership", "identity", "classification", "raw_price", "revision",
           "actions", "adjustment", "availability")
COVERAGE = ("roster_complete", "pagination_complete", "ticker_continuity",
            "delistings_retained", "classification_checked", "actions_complete",
            "adjustments_reconciled", "source_permitted", "retention_confirmed")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(value, names):
    require(type(value) is dict and set(value) == set(names), "Unexpected fixture fields")


def digest(value):
    require(type(value) is str and re.fullmatch("[0-9a-f]{64}", value)
            and value != "0"*64, "Invalid fixture reference")


def instant(value):
    require(type(value) is str, "Expected ISO timestamp")
    t = datetime.fromisoformat(value)
    require(t.utcoffset() is not None, "Timezone required")
    return t


def cutoff_floor():
    source = json.loads(FILE.read_text(encoding="utf-8-sig"), object_pairs_hook=_unique)
    require(source.pop("record_fingerprint") == RECORD == _hash(source),
            "Historical exclusion changed")
    return source["development_observation_cutoff"]


def dependencies(scope, calendar, days):
    fields(scope, ("binding", "cutoff", "roster", "archive", "checks", "inventory_complete"))
    cutoff = scope["cutoff"]
    require(type(cutoff) is str and date.fromisoformat(cutoff).isoformat() == cutoff
            and cutoff_floor() <= cutoff < days[0], "Development cutoff conflict")
    require(scope["inventory_complete"] is True, "Incomplete dependency inventory")
    roster = scope["roster"]
    require(type(roster) is list and roster and all(type(k) is str and
            re.fullmatch("SIM[A-Z0-9]{1,16}", k) for k in roster)
            and len(set(roster)) == len(roster), "Invalid synthetic roster")
    archive = scope["archive"]
    require(type(archive) is dict and archive, "Historical inventory required")
    fields(scope["checks"], archive)
    for key, ref in archive.items():
        digest(ref)
        item = scope["checks"][key]
        fields(item, ("source", "calendar", "by_security"))
        require(item["source"] == ref and item["calendar"] == calendar,
                "Dependency source or calendar mismatch")
        fields(item["by_security"], roster)
        for record in item["by_security"].values():
            fields(record, CHECKS)
            for check in record.values():
                fields(check, ("finding", "evidence"))
                digest(check["evidence"])
                require(check["finding"] == "ABSENT", "Historical dependency unresolved")
    return set(archive.values())


def window(data, pin, scope, dates, decision_start, decision_end, archive, ex):
    digest(pin)
    require(fingerprint(data) == pin, "Window anchor mismatch")
    fields(data, ("scope", "as_of", "rows"))
    require(data["scope"] == fingerprint(scope), "Window scope mismatch")
    at = instant(data["as_of"])
    require(decision_start <= at < decision_end, "Decision outside window")
    fields(data["rows"], scope["roster"])
    for security, rows in data["rows"].items():
        require(type(rows) is list and len(rows) == 50, "Expected 50 rows")
        for day, row in zip(dates, rows, strict=True):
            fields(row, ("session", "security", "available_at", "holdout", "independent",
                         "prior_use", "sources", "coverage", "quarantined"))
            require(row["session"] == day and row["security"] == security, "Row identity mismatch")
            require(row["prior_use"] == "UNUSED" and row["holdout"] is False
                    and row["independent"] is True and row["quarantined"] is False,
                    "Ineligible history")
            require(ex.session_close(day).to_pydatetime() <= instant(row["available_at"]) <= at,
                    "Unavailable at decision")
            fields(row["coverage"], COVERAGE)
            require(all(v is True for v in row["coverage"].values()), "Incomplete Q4 evidence")
            fields(row["sources"], SOURCES)
            for ref in row["sources"].values():
                digest(ref)
                require(ref not in archive, "Excluded source reused")


def review_prestart(*, result, expected_pin, candidate, candidate_pin, binding, binding_pin,
                    consumers, consumers_pin, root, scope, scope_pin, prestart, prestart_pin,
                    first=None, first_pin=None, fixture_mode=False):
    if fixture_mode is not True:
        raise PermissionError("Synthetic fixtures only")
    digest(scope_pin)
    require(fingerprint(scope) == scope_pin, "Scope anchor mismatch")
    verify(result, expected_pin, candidate, candidate_pin, binding, binding_pin,
           consumers, consumers_pin, root=root, fixture_mode=True)
    m = result["manifest"]
    require(m["synthetic_only"] is True and all(m[k] is False for k in FLAGS)
            and scope.get("binding") == expected_pin, "Binding or permission mismatch")
    warm, sessions = m["warmup_sessions"], m["evaluation_sessions"]
    days = warm + sessions
    require(len(warm) == 50 and len(sessions) == 120 and days == sorted(set(days)),
            "Invalid O7 schedule")
    archive = dependencies(scope, m["calendar"], days)
    ex = xcals.get_calendar("XNYS")
    day = sessions[0]
    window(prestart, prestart_pin, scope, warm, ex.session_close(warm[-1]).to_pydatetime(),
           ex.session_open(day).to_pydatetime(), archive, ex)
    require((first is None) == (first_pin is None), "First window and anchor required together")
    reports = {}
    if first is not None:
        window(first, first_pin, scope, warm[1:]+[day], ex.session_close(day).to_pydatetime(),
               ex.session_open(sessions[1]).to_pydatetime(), archive, ex)
        for key in scope["roster"]:
            rows = first["rows"][key]
            require(prestart["rows"][key][1:] == rows[:-1], "Shared history changed")
            declarations = [{k: r[k] for k in ("session", "available_at", "holdout", "independent")}
                            for r in rows]
            checked = review(day, first["as_of"], declarations, result=result,
                             expected_pin=expected_pin, candidate=candidate, candidate_pin=candidate_pin,
                             binding=binding, binding_pin=binding_pin, consumers=consumers,
                             consumers_pin=consumers_pin, root=root,
                             purpose="INDICATOR_INITIALIZATION", fixture_mode=True)
            reports[key] = checked["history_fingerprint"]
    report = dict(version=VERSION, binding=expected_pin, calendar=m["calendar"],
                  scope=scope_pin, prestart=prestart_pin, first=first_pin,
                  fixture_status="SYNTHETIC_CONTINUITY_MATCH" if reports else "FIRST_SIGNAL_PENDING",
                  overlap=49 if reports else None, distinct_sessions=51 if reports else 50,
                  history_pins=reports, synthetic_only=True, actual_remediation_excluded=False,
                  historical_independence_verified=False, native_ranking_eligible=False,
                  quarantine_released=False, launch_reconfirmation_required=True,
                  calendar_approved=False, q2_closed=False, q3_qualified=False, q4_qualified=False,
                  q5_qualified=False, trading_authorized=False, observation_count=0,
                  **dict.fromkeys(FLAGS, False))
    return dict(report=report, report_fingerprint=fingerprint(report))
