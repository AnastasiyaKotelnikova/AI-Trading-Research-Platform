"""Offline review of one synthetic security and its 50 session declarations."""
import json
import re
from app import research_option_b_exclusion as dates

OWNER = dates.FILE.with_name("O7_A_OPTION_B_OWNER_ATTESTATION_V1.json")
PIN = "17967a8dbed8725410268a4a81b62bcbdf7934ea0f7ea4f510a9918bd05af456"
SCOPE = "SYNTHETIC_OPTION_B_INVENTORY_V1"


def _attestation(report):
    a = json.loads(OWNER.read_text(encoding="utf-8-sig"), object_pairs_hook=dates._unique)
    if a.pop("record_fingerprint", None) != PIN or dates._hash(a) != PIN:
        raise ValueError("Owner record changed")
    body = dict(report)
    digest = body.pop("report_fingerprint", None)
    if (digest != dates._hash(body) or digest != a["option_b_report_fingerprint"]
            or report["record"] != a["original_exclusion_record_fingerprint"]
            or report["calendar"] != a["option_b_calendar_fingerprint"]
            or report["cutoff"] != a["development_observation_cutoff"]
            or report["option_b_period"] != a["conditional_evaluation_period"]):
        raise ValueError("Owner and calendar reports disagree")
    return a


def review(*, security, day, decision, purpose, rows, manifest, expected_manifest,
           fixture_mode=False):
    """The manifest is separately retained synthetic metadata, never a permission."""
    if fixture_mode is not True or purpose != "INDICATOR_INITIALIZATION":
        raise PermissionError("Synthetic indicator initialization only")
    if type(security) is not str or not re.fullmatch(r"SIM[A-Z0-9]{1,16}", security):
        raise ValueError("Expected synthetic security")
    context = dict(scope=SCOPE, security=security, day=day, decision=decision,
                   purpose=purpose, owner=PIN)
    if (type(manifest) is not dict or set(manifest) != set(context) | {"entries"}
            or any(manifest[k] != v for k, v in context.items())
            or type(expected_manifest) is not str or dates._hash(manifest) != expected_manifest
            or type(manifest["entries"]) is not list or len(manifest["entries"]) != 50):
        raise ValueError("Inventory anchor, context or size mismatch")
    native = dates.review_history(day=day, decision=decision, rows=rows,
                                  purpose=purpose, fixture_mode=True)
    report = native["calendar_review"]
    owner = _attestation(report)
    pending = []
    for row, entry in zip(rows, manifest["entries"], strict=True):
        day_key = row["session"]
        bound = dates._hash(dict(security=security, row=row))
        if (type(entry) is not dict or set(entry) != {"session", "row_hash", "prior_use"}
                or entry["session"] != day_key or entry["row_hash"] != bound
                or entry["prior_use"] not in ("UNKNOWN", "INSPECTED", "DEVELOPMENT", "UNUSED")):
            raise ValueError("Inventory row mismatch")
        use = entry["prior_use"]
        reasons = []
        if use == "UNKNOWN":
            reasons.append("UNRESOLVED_USE")
        if day_key <= report["cutoff"]:
            reasons.append("CUTOFF_REVIEW")
        if "2026-11-02" <= day_key <= "2026-11-12":
            reasons.append("INSPECTED_RANGE")
        if day_key == "2026-11-12":
            reasons.append("INCOMPLETE_NOV_12_INVENTORY")
        if use in ("INSPECTED", "DEVELOPMENT"):
            reasons.append("PRIOR_USE_REVIEW")
            if use == "DEVELOPMENT" and day_key > report["cutoff"]:
                reasons.append("REASSESS_DEVELOPMENT_HISTORY")
        if reasons:
            pending.append(dict(session=day_key, reasons=reasons))
    result = dict(context, owner_as_of=owner["as_of_date"], manifest_hash=expected_manifest,
                  calendar_report=report["report_fingerprint"], reviewed_rows=len(rows),
                  pending=pending, pending_sessions=len(pending),
                  fixture_decision="REVIEW_REQUIRED" if pending else "SYNTHETIC_ROWS_MATCH",
                  launch_reconfirmation_required=True, history_independence_verified=False,
                  holdout_exclusions_verified=False, calendar_eligibility_verified=False,
                  complete_historical_inventory_verified=False, independent_external_verification=False,
                  operational_authorization=False, observation_clock_started=False,
                  collection_authorized=False, execution_authorized=False, access_authorized=False)
    result["report_fingerprint"] = dates._hash(result)
    return result
