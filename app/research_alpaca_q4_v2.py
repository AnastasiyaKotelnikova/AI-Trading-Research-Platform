"""Offline rolling acquisition links. V1 owns prestart and the first signal."""
from app import research_alpaca_q4_v1 as first

q4, fp, check = first.q4, first.fp, first.require
VERSION = "ALPACA_Q4_ROLLING_SYNTHETIC_V2"


def _later(context, source, seen):
    q4.pre.fields(source, ("bundle", "pin", "events", "expected_events", "securities",
                           "pack", "plan", "expected_plan"))
    plan = source["plan"]
    seq = plan["sequence"]
    check(type(seq) is int and 2 <= seq <= 120 and fp(plan) == source["expected_plan"],
          "Later plan")
    m = context["result"]["manifest"]
    dates = (m["warmup_sessions"] + m["evaluation_sessions"])[seq:seq+50]
    day = dates[-1]
    check(plan["session"] == day and context["fixture_mode"] is True, "Later session")
    listings = first.provider.LISTINGS
    events = source["events"]
    check(fp(events) == source["expected_events"] and events == {
        k: dict.fromkeys(dates, "SYNTHETIC_NO_EVENT") for k in listings}, "Rolling event ledger")
    securities = source["securities"]
    check(len(securities) == len(listings) and {s["security_id"] for s in securities} == set(listings)
          and sorted(listings) == context["scope"]["roster"], "Rolling roster")
    for sec in securities:
        key = sec["security_id"]
        check(sec["ticker"] == key and sec["security_type"] == "COMMON_STOCK"
              and sec["exchange"] == listings[key][2] and sec["sector"] == listings[key][4],
              "Rolling classification")
    w = source["pack"]["window"]
    quarantine, histories = first._window(source["bundle"], source["pin"], dates, w["as_of"],
                                           w["rows"], seen)
    request = q4.legacy._decode_request(q4.legacy._encode(dict(
        securities=securities, observations_by_security=histories, signal_session=day,
        decision_at=w["as_of"], allowed_exchanges=sorted({s[2] for s in listings.values()}))))
    row, artifacts, decision = q4.prepare(request=request, pack=source["pack"], plan=plan,
        expected_plan=source["expected_plan"], context=context,
        action_status="FIXTURE_NO_ACTIONS_DECLARED", fixture_mode=True)
    link = dict(version=VERSION, session=day, sequence=seq, plan=source["expected_plan"],
                acquisition=source["pin"], events=source["expected_events"], quarantine=quarantine,
                decision=fp(decision), record=fp(row), binding=context["expected_pin"])
    return dict(record=row, artifacts=artifacts, link=link, link_pin=fp(link))


def prepare_later(*, context, source, fixture_mode=False):
    """Prepare one candidate for capture_session. Only replay checks the full history."""
    q4.legacy._require_fixture(fixture_mode)
    return _later(context, source, {})


def replay(*, initial, later, expected_links, path, expected_head, proofs,
           execution_inputs=None, fixture_mode=False):
    """Rebuild independently anchored acquisitions and replay all SQLite prefixes."""
    q4.legacy._require_fixture(fixture_mode)
    ctx = initial["inputs"]["context"]
    m = ctx["result"]["manifest"]
    sessions = m["evaluation_sessions"]
    day1 = sessions[0]
    check(type(later) is dict and bool(later) and set(later) <= set(sessions[1:])
          and set(expected_links) == set(proofs) == set(later) | {day1}, "Acquisition inventory")
    for day in expected_links:
        seq = sessions.index(day)+1
        src = initial["inputs"] if seq == 1 else later[day]
        check(src["plan"]["sequence"] == seq and src["plan"]["session"] == day
              and proofs[day]["plan"] == src["plan"]
              and proofs[day]["expected_plan"] == src["expected_plan"] == fp(src["plan"]),
              "Plan association")
    store = q4.db.verify_capture_store(path=path, expected_snapshot_fingerprint=m["snapshot"],
                                       expected_head_fingerprint=expected_head, fixture_mode=True)
    rows = store["session_records"]
    check([r["session"] for r in rows] == list(sessions)
          and {r["session"] for r in rows if r["status"] == "CAPTURED"} == set(expected_links),
          "SQLite acquisition inventory")
    built = first.prepare(**initial, fixture_mode=True)
    seen, links = {}, {}
    # Seed the full OHLCV history, including highs and lows absent from signal rows.
    first._window(initial["bundles"]["first"], initial["pins"]["first"],
                  m["warmup_sessions"][1:]+[day1], ctx["first"]["as_of"], ctx["first"]["rows"], seen)
    for row in rows:
        day = row["session"]
        if day not in expected_links:
            continue
        if day != day1:
            built = _later(ctx, later[day], seen)
        link = built["link"]
        check(fp(link) == expected_links[day] and fp(row) == link["record"], "Acquisition link mismatch")
        links[day] = link
    result = q4.replay(path=path, expected_head=expected_head, context=ctx, proofs=proofs,
                       execution_inputs=execution_inputs, fixture_mode=True)
    r = result["report"]
    check(fp(r) == result["report_fingerprint"] and r["full_head"] == expected_head
          and set(r["links"]) == set(links) and set(r["missing"]) == set(sessions)-set(links)
          and all(r["links"][d]["decision"] == link["decision"] for d, link in links.items())
          and r["native_ranking_eligible"] is r["quarantine_released"] is r["operational_authorization"]
          is r["trading_authorized"] is False and r["observation_count"] == 0, "Rolling replay mismatch")
    report = dict(version=VERSION, links=dict(expected_links), q4=r, q4_pin=fp(r),
                  synthetic_only=True, native_status="V1_QUARANTINED", provider_authenticity_verified=False,
                  operational_authorization=False, trading_authorized=False, observation_count=0, budget_usd=0)
    return dict(report=report, report_fingerprint=fp(report))
