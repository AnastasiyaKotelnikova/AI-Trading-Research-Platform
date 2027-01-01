"""Synthetic acquisition reconciliation and restricted Q4 replay. No transport."""
from datetime import date
from types import SimpleNamespace

from app import research_alpaca_q4_v2 as rolling
from app import research_identity_continuity as continuity
from app import research_adjustment_provenance as adj
from app.research_corporate_actions import CorporateAction, decimal_value
from app.research_universe import SecurityEvidence

q4, fp, check = rolling.q4, rolling.fp, rolling.check
instant, fields = q4.pre.instant, q4.pre.fields
VERSION = "O7_SYNTHETIC_WORKFLOW_V1"
PREFIX = VERSION + "/"


def _review(source, dates, seen, actions, owners):
    fields(source, ("bundle", "pin", "ledger", "expected_ledger"))
    bundle, pin = source["bundle"], source["pin"]
    ledger, digest = source["ledger"], source["expected_ledger"]
    fields(ledger, ("schema", "source", "records"))
    check(ledger["schema"] == VERSION and fp(ledger) == digest and ledger["source"] == pin,
          "Detached ledger anchor")
    parent = rolling.first.provider.v2.review_v1(bundle, expected_source=pin, fixture_mode=True)
    check(parent["report"]["fixture_status"] == "V1_QUARANTINED"
          and parent["report"]["operational_decision"] == "BLOCKED", "Quarantine")
    report = bundle["report"]
    plan = report["plan"]
    roster, ids = plan["roster"], plan["planned_asset_ids"]
    day = roster["signal_session"]
    at = instant(roster["decision_at"])
    calendar = q4.pre.xcals.get_calendar("XNYS")
    check(len(dates) == 50 and dates[-1] == day and dates[0] == plan["warmup_start_session"]
          and at < calendar.session_open(calendar.next_session(day)).to_pydatetime(), "Window")
    listings = roster["directory_rows"]
    check(ids and len(set(ids.values())) == len(ids) == len(listings)
          and set(ids) == {x["symbol"] for x in listings} == set(ledger["records"])
          and not any(roster["source_only_pairs"].values()) and not plan["unplanned_exact_matches"]
          and report["request_inventory_complete"] is True, "Roster inventory")
    batches = {"bars": {}, "actions": {}}
    for part in report["reports"].values():
        target = batches[part["kind"]]
        check(part["pagination_complete"] is True and part["page_manifest"]
              and not part.get("unresolved_event_count"), "Incomplete pages or unresolved actions")
        for symbol in part["symbols"]:
            check(symbol not in target, "Duplicate batch")
            target[symbol] = part
    check(all(set(v) == set(ids) for v in batches.values()), "Batch roster")
    sessions = list(map(date.fromisoformat, dates))
    securities, results = [], {}
    for entry in listings:
        symbol = entry["symbol"]
        sid = ids[symbol]
        c = entry["classification"]
        check(symbol.startswith("SIM") and entry["exact_three_source_match"] is True
              and not entry["reasons"] and c and c["security_id"] == sid == entry["matched_asset_id"]
              and c["ticker"] == symbol and c["exchange"] == entry["exchange"]
              and c["cik"] == entry["matched_issuer_cik"] and c["sector"], "Dated classification")
        check(owners.setdefault(sid, c["cik"]) == c["cik"], "Issuer substitution")
        item = ledger["records"][symbol]
        fields(item, ("asset", "listing", "delisting", "available_at", "complete", "events", "closes"))
        available = instant(item["available_at"])
        listed = date.fromisoformat(item["listing"])
        end = date.fromisoformat(item["delisting"]) if item["delisting"] is not None else None
        check(item["asset"] == sid and item["complete"] is True and listed <= sessions[0]
              and (end is None or end > sessions[-1]) and type(item["events"]) is list
              and set(item["closes"]) == set(dates) and available <= at
              and all(instant(p["received_at"]) <= available for group in batches.values()
                      for p in group[symbol]["page_manifest"]), "Ledger coverage or availability")
        securities.append(SecurityEvidence(sid, symbol, "COMMON_STOCK", c["exchange"], c["sector"],
            listed, end, sessions[-1], available, digest, identity_verified=True))
        raw = batches["bars"][symbol]["by_symbol"][symbol]
        check(raw["status"] == "RAW_HISTORY_VALIDATED" and [b["session"] for b in raw["rows"]] == dates,
              "Raw bar inventory")
        observations = []
        for d, bar in zip(sessions, raw["rows"], strict=True):
            prices = tuple(bar[k] for k in ("raw_open","raw_high","raw_low","raw_close","volume"))
            check(seen.setdefault((sid, d), prices) == prices, "Changed raw history")
            observations.append(SimpleNamespace(security_id=sid, session=d, raw_close=bar["raw_close"],
                adjusted_close=item["closes"][bar["session"]], available_at=instant(bar["received_at"]),
                source_fingerprint=bar["source_sha256"]))
        events = [e for e in batches["actions"][symbol]["events"] if e["symbol"] == symbol]
        pending = {e["event_id"]: e for e in events}
        check(len(pending) == len(events) == len(item["events"]), "Action inventory")
        evidence, daily = [], {d: {} for d in dates}
        for row in item["events"]:
            fields(row, ("event_id","symbol","kind","effective_date","value","payment_date","verified"))
            action = CorporateAction(**row)
            event = pending.pop(action.event_id, None)
            candidate = event and event["candidate"]
            check(candidate and not event["issue"] and candidate["verified"] is False
                  and action.symbol == symbol and action.effective_date in daily
                  and candidate["kind"] == action.kind and candidate["effective_date"] == action.effective_date
                  and candidate["payment_date"] == action.payment_date
                  and decimal_value(candidate["value"]) == action.value, "Action mismatch")
            identity = (sid, action.kind, action.effective_date, action.value, action.payment_date)
            check(actions.setdefault(action.event_id, identity) == identity, "Action identity drift")
            daily[action.effective_date][action.event_id] = identity
            evidence.append(adj.ActionEvidence(sid, action, available, digest))
        for d, event_map in daily.items():
            check(seen.setdefault((sid, d), event_map) == event_map, "Changed event history")
        adjusted = adj.validate_adjustments(security_id=sid, observations=observations, actions=evidence,
            coverage=adj.ActionCoverage(sid, sessions[0], sessions[-1], available, digest, True),
            completed_sessions=sessions, signal_session=sessions[-1], decision_at=at, fixture_mode=True)
        results[sid] = [dict(day=x.session.isoformat(), factor=str(x.factor),
                             adjusted=str(x.adjusted_close), events=list(x.event_ids)) for x in adjusted]
    request = dict(signal_session=sessions[-1], securities=securities, observations_by_security={})
    link = dict(day=day, source=pin, ledger=digest, quarantine=parent["report_fingerprint"],
                adjustments=results, decision_at=roster["decision_at"])
    return request, link


def reconcile(*, context, sources, fixture_mode=False):
    """Ordered source reviews start at prestart. Gaps never release identifiers."""
    q4.legacy._require_fixture(fixture_mode)
    check(context["fixture_mode"] is True, "Synthetic context required")
    pre = q4.pre.review_prestart(**context)["report"]
    m = context["result"]["manifest"]
    days = m["warmup_sessions"] + m["evaluation_sessions"]
    check(type(sources) is dict and days[49] in sources and set(sources) <= set(days[49:]),
          "Source calendar")
    requests, windows, changes = [], {}, {}
    prior, seen, events, issuers = {}, {}, {}, {}
    for i, day in enumerate(days[49:]):
        if day not in sources:
            continue
        req, link = _review(sources[day], days[i:i+50], seen, events, issuers)
        roster = {s.security_id: (s.ticker, s.exchange, s.sector) for s in req["securities"]}
        if i and roster != prior:
            changes[day] = dict(added=sorted(roster.keys()-prior.keys()),
                absent=sorted(prior.keys()-roster.keys()),
                changed=sorted(k for k in prior.keys() & roster.keys() if prior[k] != roster[k]))
        requests.append(req)
        windows[day] = link
        prior = roster
    out = dict(schema=VERSION, prestart=pre["fixture_status"], binding=context["expected_pin"],
               windows=windows, changes=changes, timeline=continuity._timeline(requests),
               native_status="V1_QUARANTINED", operational_authorization=False,
               observation_count=0, ranking_credit=False, trading_authorized=False)
    return dict(report=out, report_fingerprint=fp(out))


def missing(*, session, captured_at, link=None, fixture_mode=False):
    """Make a standard gap. Anchor any detached exception review in its reason."""
    q4.legacy._require_fixture(fixture_mode)
    if link is not None:
        check(link["day"] == session and instant(link["decision_at"]) <= instant(captured_at),
              "Gap evidence chronology")
    return dict(session=session, captured_at=captured_at, status="MISSING", source_artifacts={},
                provider_provenance=q4.legacy.PROVIDER, candidates=[], corporate_action_status="UNKNOWN",
                missing_reason=PREFIX+(fp(link) if link is not None else "NO_DECISION"))


def replay(*, path, expected_head, context, sources, expected_review, initial, later, expected_links,
           proofs, execution_inputs=None, fixture_mode=False):
    """Verify a prefix of gaps or a completed synthetic chain. Never backfill a decision."""
    q4.legacy._require_fixture(fixture_mode)
    audit = reconcile(context=context, sources=sources, fixture_mode=True)
    check(audit["report_fingerprint"] == expected_review, "Review anchor")
    a = audit["report"]
    m = context["result"]["manifest"]
    days = m["evaluation_sessions"]
    warm = m["warmup_sessions"][-1]
    store = q4.db.verify_capture_store(path=path, expected_snapshot_fingerprint=m["snapshot"],
                                       expected_head_fingerprint=expected_head, fixture_mode=True)
    rows = store["session_records"]
    dates = [r["session"] for r in rows]
    captured = {r["session"] for r in rows if r["status"] == "CAPTURED"}
    check(dates and dates == days[:len(rows)] and set(sources) <= set(dates) | {warm}
          and captured <= set(sources) and captured == set(proofs) == set(expected_links)
          and set(later) == captured-{days[0]} and (initial is not None) == (days[0] in captured),
          "Session inventory")
    gaps, holds, decisions, seen = {}, [], {}, {}
    first = rolling.first
    for index, day in enumerate([warm]+dates):
        src = sources.get(day)
        link = a["windows"].get(day)
        if src:
            item = src["ledger"]["records"]
            if (day in a["changes"] or set(item) != set(context["scope"]["roster"])
                    or any(x["events"] or x["delisting"] for x in item.values())):
                holds.append(day)
        if day != warm and day not in captured:
            row = rows[index-1]
            check(row == missing(session=day, captured_at=row["captured_at"], link=link, fixture_mode=True),
                  "Detached gap mismatch")
            gaps[day] = row["missing_reason"]
        if not captured:
            continue
        if index in (0,1):
            key = "prestart" if index == 0 else "first"
            check(src and context.get(key) and not holds, "Required initial windows unavailable")
            w = context[key]
            first._window(src["bundle"], src["pin"], (m["warmup_sessions"]+days)[index:index+50],
                          w["as_of"], w["rows"], seen)
        if day not in captured:
            continue
        check(not holds and a["prestart"] == "SYNTHETIC_CONTINUITY_MATCH", "Unresolved transition")
        supplied = initial if index == 1 else later[day]
        for sec in supplied["securities"]:
            entry = item[sec["ticker"]]
            check(entry["listing"] == sec["listing_date"] and entry["delisting"] == sec["delisting_date"],
                  "Listing interval mismatch")
        if index == 1:
            check(initial["inputs"]["context"] == context and initial["pins"] ==
                  {"prestart": sources[warm]["pin"], "first": src["pin"]}, "Initial binding")
            built = first.prepare(**initial, fixture_mode=True)
        else:
            check(later[day]["pin"] == src["pin"], "Source substitution")
            built = rolling._later(context, later[day], seen)
        check(built["link_pin"] == expected_links[day] and built["record"] == rows[index-1]
              and fp(proofs[day]["plan"]) == proofs[day]["expected_plan"]
              and instant(link["decision_at"]) == instant(rows[index-1]["captured_at"]),
              "Decision link")
        decisions[day] = built["link"]["decision"]
    result = None
    if execution_inputs is not None:
        check(captured and not holds, "Execution blocked")
    if captured:
        check(len(rows) == 120, "Complete evidence inventory required")
        replayed = q4.replay(path=path, expected_head=expected_head, context=context, proofs=proofs,
                             execution_inputs=execution_inputs, fixture_mode=True)
        result = replayed["report"]
        check(fp(result) == replayed["report_fingerprint"] and result["full_head"] == expected_head
              and result["missing"] == gaps and {d:x["decision"] for d,x in result["links"].items()} == decisions
              and result["quarantine_released"] is result["operational_authorization"] is False,
              "Q4 replay mismatch")
    out = dict(schema=VERSION, review=expected_review, head=expected_head, q4=result, gaps=gaps,
               first_missing=days[0] in gaps, holds=holds, links=dict(expected_links),
               disposition="REVIEW_REQUIRED" if holds else "NO_DECISIONS" if not captured else "FIXTURE_REPLAY",
               synthetic_only=True, native_status="V1_QUARANTINED", q2_closed=False,
               operational_authorization=False, observation_count=0, ranking_credit=False,
               trading_authorized=False, budget_usd=0)
    return dict(report=out, report_fingerprint=fp(out))
