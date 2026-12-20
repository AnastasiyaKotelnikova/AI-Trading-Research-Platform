"""O10 manual fixture replay only. No clock, scheduler, transport or execution."""
from datetime import datetime, timedelta
from hashlib import sha256
from html import escape
import json

from app.research_challenger_governance import review_governance_fixture
from app.research_o9_offline import review_offline_snapshot


def _check(ok, reason):
    if not ok:
        raise ValueError(reason)


def _fields(obj, fields):
    _check(type(obj) is dict and set(obj) == set(fields.split()), "Unexpected field inventory")


def _encode(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()


def digest(obj):
    return sha256(_encode(obj)).hexdigest()


def _utc(value):
    _check(type(value) is str, "UTC string required")
    dt = datetime.fromisoformat(value)
    _check(dt.utcoffset() == timedelta(0), "Explicit UTC required")
    return dt


def _closed(report):
    _check(report.get("operational_authorization") is False and
           all(v is False for k, v in report.items() if k.endswith("_authorized")),
           "Open permission")


def replay_day(*, plan, expected_plan, observation, expected_observation, governance,
               recovery, expected_components, fixture_mode=False):
    """Produce one deterministic report. Invocation is always manual."""
    if fixture_mode is not True:
        raise PermissionError("Synthetic fixtures only")
    _fields(plan, "scope due_utc deadline_utc max_age_seconds")
    _fields(observation, "as_of source_at provider_status")
    _check(plan["scope"] == "SYNTHETIC_ONLY" and digest(plan) == expected_plan, "Plan mismatch")
    _check(digest(observation) == expected_observation, "Observation mismatch")
    due, deadline = _utc(plan["due_utc"]), _utc(plan["deadline_utc"])
    now = _utc(observation["as_of"])
    age = plan["max_age_seconds"]
    _check(type(age) is int and 0 < age <= 86400, "Invalid fixture age")
    _check(due < deadline and due.date() == deadline.date(), "Invalid daily window")
    _check(due <= now <= deadline, "Outside fixture window")
    provider = observation["provider_status"]
    _check(provider in ("OK", "FAILED", "TIMEOUT"), "Unknown provider state")
    reasons = []
    if provider != "OK":
        _check(observation["source_at"] is None, "Inconsistent failure")
        reasons.append("PROVIDER_" + provider)
    else:
        source = _utc(observation["source_at"])
        _check(source <= now, "Future observation")
        if source.date() != due.date() or now-source > timedelta(seconds=age):
            reasons.append("STALE_SOURCE")
    _fields(governance, "comparison checkpoint evidence expected_evidence")
    _fields(recovery, "profile expected_policy expected_head response")
    gov = review_governance_fixture(**governance, fixture_mode=True)
    paper = review_offline_snapshot(**recovery, fixture_mode=True)
    _closed(gov)
    _closed(paper)
    _check(gov["formal_decision"] == "DEFERRED" and paper["operational_decision"] == "BLOCKED",
           "Unexpected parent decision")
    components = dict(governance=gov["report_fingerprint"], recovery=paper["report_fingerprint"])
    _check(digest(components) == expected_components, "Component substitution")
    for stamp in (governance["evidence"]["health"]["current_as_of"], paper["metrics"]["as_of"]):
        t = _utc(stamp)
        _check(t.date() == due.date() and t <= now, "Component date mismatch")
    if paper["status"] != "SYNTHETIC_RECONCILED":
        reasons.append("EXPOSURE_BLOCKED")
    if gov["health_status"] != "HEALTHY" or gov["drift_status"] != "NORMAL":
        reasons.append("HEALTH_" + gov["health_status"])
    if not gov["evidence_complete"]:
        reasons.append("INCOMPLETE_EVIDENCE")
    if gov["fixture_decision"] != "RETAIN_CHAMPION":
        reasons.append(gov["fixture_decision"])
    result = dict(schema="O10_SYNTHETIC_V1", session=due.date().isoformat(),
                  status="REVIEW_REQUIRED" if reasons else "FIXTURE_COMPLETE",
                  reasons=reasons, plan=expected_plan, observation=expected_observation,
                  components=components, provider_status=provider, health=gov["health_status"],
                  drift=gov["drift_status"], recommendation=gov["fixture_decision"],
                  retraining_review="OWNER_REVIEW_ONLY" if reasons else "NO_ACTION",
                  monitoring_provenance_verified=False, metrics=paper["metrics"],
                  operational_decision="BLOCKED", operational_authorization=False,
                  training_authorized=False, retraining_authorized=False, promotion_authorized=False,
                  replacement_authorized=False, rollback_authorized=False, collection_authorized=False,
                  prediction_authorized=False, execution_authorized=False, scheduling_authorized=False,
                  unattended_authorized=False, paper_trading_authorized=False, live_trading_authorized=False,
                  observation_clock_started=False, economic_acceptance=False)
    fields = ["session", "status", "provider_status", "health", "drift", "recommendation",
              "retraining_review", "reasons", "operational_decision"]
    rows = [(k, result[k]) for k in fields] + sorted(result["metrics"].items())
    result["html"] = ("<h1>Synthetic daily review</h1><p>Operational use blocked</p><table>" +
                      "".join("<tr><th>" + escape(k) + "</th><td>" + escape(str(v)) +
                              "</td></tr>" for k, v in rows) + "</table>")
    result["report_fingerprint"] = digest(result)
    return result


def replay_history(*, days, expected_schedule, fixture_mode=False):
    """Exactly one result per scheduled date. No state is published on failure."""
    if fixture_mode is not True:
        raise PermissionError("Synthetic fixtures only")
    _check(type(days) is list and days, "Missing day inputs")
    records = []
    head = "0"*64
    for day in days:
        _fields(day, "plan expected_plan observation expected_observation governance recovery expected_components")
        report = replay_day(**day, fixture_mode=True)
        _check(not records or records[-1]["report"]["session"] < report["session"],
               "Duplicate or out-of-order session")
        record = dict(previous=head, report=report)
        head = digest(record)
        records.append(record)
    schedule = [r["report"]["plan"] for r in records]
    _check(digest(schedule) == expected_schedule, "Schedule mismatch")
    return dict(schema="O10_HISTORY_V1", schedule=expected_schedule, head=head, records=records,
                operational_authorization=False, unattended_authorized=False)


def backup_fixture(*, days, expected_schedule, fixture_mode=False):
    """Return canonical report bytes. No production files or paths accepted."""
    history = replay_history(days=days, expected_schedule=expected_schedule, fixture_mode=fixture_mode)
    return _encode(history), history["head"]


def restore_fixture(*, archive, expected_head, days, expected_schedule, fixture_mode=False):
    """Reproduce all reports from separately retained inputs before returning anything."""
    if fixture_mode is not True:
        raise PermissionError("Synthetic fixtures only")
    _check(type(archive) is bytes and type(expected_head) is str, "Invalid backup inputs")
    history = replay_history(days=days, expected_schedule=expected_schedule, fixture_mode=True)
    _check(history["head"] == expected_head and _encode(history) == archive, "Restore mismatch")
    return history
