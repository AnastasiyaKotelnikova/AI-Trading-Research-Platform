"""O8-E fixture-only preregistration. No model or data access."""
from datetime import date
import re

from app.research_champion_design import review_design, CHAMPION
from app.research_prospective_protocol import protocol_fingerprint as fp


def _check(ok, reason):
    if not ok:
        raise ValueError(reason)


def _day(value):
    _check(type(value) is str, "Date required")
    day = date.fromisoformat(value)
    _check(day.isoformat() == value, "Use YYYY-MM-DD")
    return day


def review_challenger_plan(*, design, registration, expected_registration,
                           fixture_mode=False):
    """Validate declared synthetic chronology against a reviewed O8 design."""
    _check(fixture_mode is True, "Synthetic fixtures only")
    _check(type(design) is dict and set(design) == {
        "baseline", "plan", "prior_uses", "expected_baseline",
        "expected_plan", "expected_history"}, "Invalid design inventory")
    parent = review_design(**design, fixture_mode=True)
    r = registration
    _check(type(r) is dict and set(r) == {
        "scope", "design_report", "candidate_id", "specification",
        "development", "registered_on"}, "Invalid registration inventory")
    _check(r["scope"] == "SYNTHETIC_ONLY", "Wrong scope")
    _check(r["design_report"] == parent["report_fingerprint"], "Design mismatch")
    name = r["candidate_id"]
    _check(type(name) is str and re.fullmatch("fixture_challenger_[a-z0-9]{1,32}", name)
           and name != CHAMPION, "Invalid challenger identity")
    spec = r["specification"]
    _check(type(spec) is dict and set(spec) == {
        "algorithm", "features", "label", "selection_rule"}, "Invalid specification")
    for key in ("algorithm", "features", "label", "selection_rule"):
        value = spec[key]
        _check(type(value) is str and re.fullmatch("[0-9a-f]{64}", value)
               and value != "0"*64, "Invalid specification digest")
    frozen = _day(r["registered_on"])
    start = _day(design["plan"]["schedule"][0])
    _check(frozen < start, "Registration must precede evaluation")
    rows = r["development"]
    _check(type(rows) is list and len(rows) > 0, "Development inventory required")
    last = None
    for row in rows:
        _check(type(row) is dict and set(row) == {
            "session", "features_as_of", "label_available_on", "source"},
            "Invalid development row")
        _check(row["source"] == "GENERATED_FIXTURE", "Reserved or unknown source")
        day = _day(row["session"])
        features = _day(row["features_as_of"])
        maturity = _day(row["label_available_on"])
        _check(last is None or last < day, "Duplicate or unordered session")
        _check(features <= day < maturity < frozen, "Feature or label leakage")
        _check(maturity < date(2026, 10, 1) or features > date(2026, 10, 31),
               "Reserved October 2026 overlap")
        last = day
    _check(type(expected_registration) is str and fp(r) == expected_registration,
           "Registration anchor mismatch")
    result = dict(status="SYNTHETIC_PLAN_REVIEWED", candidate_id=name,
                  champion=CHAMPION, design_report=r["design_report"],
                  registration=expected_registration, development_sessions=len(rows),
                  schedule_fingerprint=fp(design["plan"]["schedule"]),
                  provenance_verified=False, independent_freeze_verified=False,
                  training_authorized=False, prediction_authorized=False,
                  promotion_authorized=False, replacement_authorized=False,
                  rollback_authorized=False, collection_authorized=False,
                  execution_authorized=False, observation_clock_started=False,
                  operational_authorization=False)
    result["report_fingerprint"] = fp(result)
    return result
