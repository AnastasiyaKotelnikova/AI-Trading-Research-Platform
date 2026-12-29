"""Offline comparison of a replayed V1 acquisition with a separate daily inventory."""
from datetime import datetime
from app import research_acquisition_eligibility_v2 as v2


def _time(value):
    if type(value) is not str:
        raise ValueError("Expected an ISO timestamp")
    at = datetime.fromisoformat(value)
    if at.utcoffset() is None:
        raise ValueError("Time zone required")
    return at


def _index(records, key):
    result = {}
    for item in records:
        k = key(item)
        if k in result:
            raise ValueError("Duplicate inventory entry")
        result[k] = item
    return result


def review(bundle, *, expected_source, inventory, expected_inventory,
           benchmark_symbols=(), open_positions=None, fixture_mode=False):
    """Inventory is a separately anchored declaration. Never release V1 quarantine."""
    if fixture_mode is not True:
        raise PermissionError("Offline fixtures only")
    if (type(inventory) is not dict or set(inventory) != {"source", "rows"}
            or inventory["source"] != expected_source or type(inventory["rows"]) is not list
            or v2.digest(inventory) != expected_inventory):
        raise ValueError("Inventory binding mismatch")
    parent = v2.review_v1(bundle, expected_source=expected_source,
                          benchmark_symbols=benchmark_symbols, open_positions=open_positions,
                          fixture_mode=True)
    q = parent["report"]["quarantine"]["report"]
    report = bundle["report"]
    roster = report["plan"]["roster"]
    day = roster["signal_session"]
    decision = _time(roster["decision_at"])
    history, warm, sessions = v2.inv.dates._inputs()
    i = sessions.index(day)
    window = (warm + sessions)[i+1:i+51]
    cutoff = history["development_observation_cutoff"]
    issues = []
    if q["unacquired_restriction_symbols"]:
        issues.append("UNCOVERED_RESTRICTIONS")
    if any(roster["source_only_pairs"].values()) or report["plan"]["unplanned_exact_matches"]:
        issues.append("INCOMPLETE_ROSTER")
    if not report["request_inventory_complete"]:
        issues.append("INCOMPLETE_REQUESTS")
    bars, actions = {}, {}
    for key, part in report["reports"].items():
        if part["kind"] not in ("bars", "actions"):
            raise ValueError("Unexpected report kind")
        target = bars if part["kind"] == "bars" else actions
        if part["pagination_complete"] is not True or not part["page_manifest"]:
            issues.append("INCOMPLETE_PAGES/"+key)
        for symbol in part["symbols"]:
            if symbol in target:
                raise ValueError("Overlapping request batches")
            target[symbol] = part
    listings = _index((x for x in roster["directory_rows"] if not x["explicit_source_exclusion"]),
                      lambda x: x["symbol"])
    if not listings or set(listings) != set(bars) or set(listings) != set(actions):
        issues.append("ROSTER_MISMATCH")
    entries = _index(inventory["rows"], lambda x: (x["symbol"], x["session"]))
    if set(entries) - {(s, d) for s in listings for d in window}:
        raise ValueError("Inventory outside roster or window")
    findings = {}
    for s, listing in sorted(listings.items()):
        errors = {}
        c = listing["classification"] or {}
        asset = listing["matched_asset_id"]
        if (not listing["exact_three_source_match"] or listing["reasons"] or not asset
                or c.get("security_id") != asset or c.get("ticker") != s
                or c.get("exchange") != listing["exchange"] or not c.get("sector")
                or not c.get("cik") or c["cik"] != listing["matched_issuer_cik"]):
            issues.append("UNRESOLVED_LISTING/"+s)
        prices = bars.get(s, {})
        raw = prices.get("by_symbol", {}).get(s, {})
        rows = _index(raw.get("rows", []), lambda x: x["session"])
        if raw.get("status") != "RAW_HISTORY_VALIDATED" or list(rows) != window:
            issues.append("RAW_HISTORY/"+s)
        hashes = {p["body_sha256"] for p in prices.get("page_manifest", [])}
        batch = actions.get(s, {})
        if not batch or batch["events"]:
            issues.append("ACTION_REVIEW/"+s)
        for date in window:
            reasons = []
            bar = rows.get(date)
            entry = entries.get((s, date))
            if not bar or bar["source_sha256"] not in hashes or _time(bar["received_at"]) > decision:
                reasons.append("MISSING_OR_LATE_BAR")
            if date <= cutoff:
                reasons.append("CUTOFF_REVIEW")
            if date == "2026-11-12":
                reasons.append("INCOMPLETE_NOV_12_INVENTORY")
            if entry is None:
                reasons.append("MISSING_DAILY_EVIDENCE")
            else:
                if not bar or entry.get("bar_hash") != v2.digest(bar):
                    reasons.append("BAR_BINDING")
                if entry.get("asset") != asset or entry.get("exchange") != listing["exchange"]:
                    reasons.append("LISTING_CHANGE")
                if entry.get("sector") != c.get("sector") or entry.get("cik") != c.get("cik"):
                    reasons.append("CLASSIFICATION_CHANGE")
                if entry.get("prior_use") != "UNUSED" or entry.get("holdout") is not False:
                    reasons.append("HISTORY_REVIEW")
                if entry.get("actions") != [] or type(entry.get("actions")) is not list:
                    reasons.append("ACTION_COVERAGE")
                if entry.get("adjustment_factor") != "1":
                    reasons.append("ADJUSTMENT_REVIEW")
                at = _time(entry.get("available_at"))
                if at > decision or (bar and at < _time(bar["received_at"])):
                    reasons.append("AVAILABILITY")
            if reasons:
                errors[date] = reasons
        findings[s] = errors
    pending = sorted({d for errors in findings.values() for d in errors})
    status = "REVIEW_REQUIRED" if issues or pending else "DECLARATIONS_MATCH_ONLY"
    return v2._report(status, expected_source, inventory_anchor=expected_inventory,
                      quarantine_anchor=parent["report_fingerprint"], day=day,
                      issues=sorted(issues), by_symbol=findings, pending_dates=pending,
                      expected_rows=len(listings)*len(window), supplied_rows=len(entries),
                      provider_authenticity_verified=False, corporate_action_completeness_verified=False,
                      eligible_symbols=[], ranking=None)
