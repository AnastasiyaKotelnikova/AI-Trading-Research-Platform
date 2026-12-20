"""O8-C synthetic design review only. No holdout, model, dataset or ledger I/O."""
from datetime import date, datetime, timezone
import re

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS, DEVELOPMENT_CATEGORIES, RESERVED_START, RESERVED_END,
    protocol_fingerprint, validate_prospective_protocol,
)

CHAMPION = "85ce7c1d09b856cef35d014094e4be1af1354ed371d2d124fce52117f28250ce"
REGISTRY = "24b86d0478e25c9c0d739a8fb7417fd0389abe78739c8d50e954ce25a0c5a2d8"
EXCLUSION = "41508d81850f8d71ff1770e9003ab21329b0c380741af8950c12dee07129bcfc"
O7_END = date(2027, 6, 25)
ATTESTED = date(2026, 12, 19)
HORIZON = 5


def _check(ok, reason):
    if not ok:
        raise ValueError(reason)


def _fields(obj, names):
    _check(type(obj) is dict and set(obj) == set(names.split()), "Unexpected fields")


def _date(s):
    _check(type(s) is str, "Date string required")
    d = date.fromisoformat(s)
    _check(d.isoformat() == s, "Noncanonical date")
    return d


def _stamp(s):
    _check(type(s) is str and s.endswith("Z"), "UTC timestamp required")
    dt = datetime.fromisoformat(s)
    _check(dt.isoformat(timespec="seconds").replace("+00:00", "Z") == s,
           "Noncanonical timestamp")
    return dt


def _digest(value):
    _check(type(value) is str and re.fullmatch("[0-9a-f]{64}", value)
           and value != "0" * 64, "Invalid evidence fingerprint")


def _dates(values):
    _check(type(values) is list and values, "Session list required")
    result = [_date(v) for v in values]
    _check(result == sorted(set(result)) and all(d.weekday() < 5 for d in result),
           "Invalid session order or weekday")
    return result


def _inventory(rows, days):
    _check(type(rows) is list and len(rows) == len(days), "Missing paired session")
    for row, d in zip(rows, days):
        _fields(row, "session security_ids")
        ids = row["security_ids"]
        _check(_date(row["session"]) == d and type(ids) is list
               and all(type(k) is str and k.strip() == k and k for k in ids)
               and ids == sorted(set(ids)), "Invalid opportunity inventory")
    _check(any(r["security_ids"] for r in rows[:-HORIZON]), "No mature opportunity")


def review_design(*, baseline, plan, prior_uses, expected_baseline, expected_plan,
                  expected_history, fixture_mode=False):
    """Compare caller-anchored synthetic declarations. Never consumes a holdout.

    plan['opportunities'] is an illustrative pre-outcome inventory, never a
    requirement to know future constituents at freeze. The two arms must see
    identical opportunities, but may choose different actions.
    """
    _check(fixture_mode is True, "Synthetic fixture required")
    validated = validate_prospective_protocol(baseline, fixture_mode=True)
    for digest in (expected_baseline, expected_plan, expected_history):
        _digest(digest)
    _check(validated["protocol_fingerprint"] == expected_baseline, "Baseline anchor mismatch")
    _check(protocol_fingerprint(plan) == expected_plan, "Plan anchor mismatch")
    _check(protocol_fingerprint(prior_uses) == expected_history, "History anchor mismatch")
    base = validated["canonical_protocol"]
    _fields(plan, "baseline champion registry exclusion model_id intervention analysis "
                  "dataset_spec features environment schedule warmup freeze reconfirmed "
                  "exposures opportunities champion_opportunities")
    _check(plan["baseline"] == expected_baseline and plan["model_id"] == "model_v33"
           and plan["champion"] == CHAMPION and plan["registry"] == REGISTRY
           and plan["exclusion"] == EXCLUSION, "Design identity mismatch")
    for key in ("intervention", "analysis", "dataset_spec", "features", "environment"):
        _digest(plan[key])
    sessions = _dates(plan["schedule"])
    warmup = _dates(plan["warmup"])
    start, end = sessions[0], sessions[-1]
    ev = base["evaluation"]
    _check(start > O7_END, "Separate post-O7 fixture window required")
    _check(start == _date(ev["start"]) and end == _date(ev["end"])
           and len(sessions) == ev["extended_sessions"] and len(sessions) > HORIZON,
           "Schedule or horizon mismatch")
    _check(len(warmup) >= 252 and warmup[-1] < start
           and not any(RESERVED_START <= d <= RESERVED_END for d in warmup),
           "Invalid or reserved warm-up")
    freeze = _stamp(plan["freeze"])
    reconfirmed = _stamp(plan["reconfirmed"])
    prepared = datetime.fromisoformat(base["prepared_at"]).astimezone(timezone.utc)
    _check(prepared <= freeze <= reconfirmed and freeze.date() > O7_END
           and reconfirmed.date() < start, "Invalid freeze or reconfirmation chronology")
    exposures = plan["exposures"]
    _check(type(exposures) is dict and set(exposures) == set(DEVELOPMENT_CATEGORIES),
           "Incomplete exposure inventory")
    for category in DEVELOPMENT_CATEGORIES:
        periods = base["development_periods"][category]
        _check(periods, "Missing development ranges")
        item = exposures[category]
        _fields(item, "cutoff last_available")
        cutoff = _date(item["cutoff"])
        available = _stamp(item["last_available"])
        _check(cutoff >= ATTESTED and cutoff >= max(_date(r["end"]) for r in periods)
               and cutoff <= available.date() and available <= freeze,
               "Stale exclusion or post-freeze exposure")
    _check(_date(exposures["previously_inspected_outcomes"]["cutoff"]) >= O7_END,
           "Post-O7 review missing")
    _check(type(prior_uses) is list, "Missing prior-use declarations")
    for item in prior_uses:
        _fields(item, "experiment_id start end")
        left, right = _date(item["start"]), _date(item["end"])
        name = item["experiment_id"]
        _check(type(name) is str and name and name == name.strip() and left <= right,
               "Invalid prior use")
        _check(name != base["experiment_id"] and right < start, "Reused ID or holdout")
        _check(right <= _date(exposures["previously_inspected_outcomes"]["cutoff"]),
               "Undeclared prior use")
    for key in ("opportunities", "champion_opportunities"):
        _inventory(plan[key], sessions)
    _check(plan["opportunities"] == plan["champion_opportunities"], "Paired inventory mismatch")
    endpoints = [{"signal": d.isoformat(),
                  "label_end": sessions[i + HORIZON].isoformat()
                  if i + HORIZON < len(sessions) else None}
                 for i, d in enumerate(sessions)]
    report = dict(status="SYNTHETIC_DESIGN_ONLY", baseline=expected_baseline,
                  plan=expected_plan, prior_uses=expected_history, session_count=len(sessions),
                  contained_signal_dates=len(sessions) - HORIZON, horizons=endpoints,
                  authorization_gates=dict(validated["authorization_gates"]),
                  limitations=validated["limitations"] + [
                      "NO_EXTERNAL_HISTORY_OR_LEDGER_VERIFICATION",
                      "NO_ACTUAL_LABEL_OR_CALENDAR_CERTIFICATION",
                      "NO_DATASET_OR_CHAMPION_ELIGIBILITY_DECISION"],
                  access_authorized=False, dataset_approved=False, prediction_authorized=False,
                  operational_authorization=False, observation_clock_started=False)
    report.update({key: False for key in AUTHORIZATION_FIELDS})
    report["report_fingerprint"] = protocol_fingerprint(report)
    return report
