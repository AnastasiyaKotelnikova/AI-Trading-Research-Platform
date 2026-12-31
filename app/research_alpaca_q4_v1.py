"""First-signal cross-check of two fictional acquisition windows against Q4 V2."""
from datetime import timedelta

from app import research_evidence_integration_v2 as q4
from app import research_provider_fixture_v2 as provider
from app.providers import alpaca

fp, require, instant = q4.fp, q4.check, q4.pre.instant
VERSION = "ALPACA_Q4_SYNTHETIC_V1"


def _window(bundle, pin, days, at, rows, seen):
    # review_v1 verifies original bytes by rebuilding the entire acquisition.
    v1 = provider.v2.review_v1(bundle, expected_source=pin, fixture_mode=True)
    review = v1["report"]
    require(fp(review) == v1["report_fingerprint"] and review["fixture_status"] == "V1_QUARANTINED"
            and review["operational_decision"] == "BLOCKED" and not review["ranked_symbols"]
            and review["quarantine"]["report"]["action_event_count"] == 0, "V1 quarantine or events")
    report = bundle["report"]
    plan = report["plan"]
    roster = plan["roster"]
    listings = provider.LISTINGS
    require(roster["signal_session"] == days[-1] and instant(roster["decision_at"]) == instant(at)
            and plan["warmup_start_session"] == days[0] and plan["required_sessions"] == 50
            and alpaca.SAFETY_DELAY_MINUTES == 20
            and instant(plan["earliest_request_at"]) >= instant(roster["session_close"])+timedelta(minutes=20),
            "Acquisition schedule")
    require(len(roster["directory_rows"]) == len(listings) and not any(roster["source_only_pairs"].values())
            and not plan["unplanned_exact_matches"]
            and plan["planned_asset_ids"] == {k: v[0] for k, v in listings.items()}, "Roster mismatch")
    reports = report["reports"]
    kinds = {x["kind"]: x for x in reports.values()}
    require(len(reports) == 2 and set(kinds) == {"bars", "actions"}
            and all(x["pagination_complete"] is True and x["symbols"] == sorted(listings)
                    for x in reports.values()), "Batch inventory")
    latest = max(instant(p["received_at"]) for x in reports.values() for p in x["page_manifest"])
    require(latest < instant(at), "No time for decision")
    histories = {}
    for entry in roster["directory_rows"]:
        key = entry["symbol"]
        asset, cik, venue, sic, sector = listings[key]
        c = entry["classification"]
        require(entry["exact_three_source_match"] and not entry["reasons"] and entry["exchange"] == venue
                and entry["matched_asset_id"] == asset and entry["matched_issuer_cik"] == str(cik).zfill(10)
                and c and c["security_id"] == asset and c["ticker"] == key and c["sic"] == sic
                and c["sector"] == sector, "Dated identity mismatch")
        history = kinds["bars"]["by_symbol"][key]
        require(history["status"] == "RAW_HISTORY_VALIDATED"
                and [b["session"] for b in history["rows"]] == days, "Raw history incomplete")
        require(instant(rows[key][-1]["available_at"]) >= latest, "Premature source availability")
        histories[key] = []
        for bar, row in zip(history["rows"], rows[key], strict=True):
            d = bar["session"]
            values = tuple(bar[k] for k in ("raw_open", "raw_high", "raw_low", "raw_close", "volume"))
            require(seen.setdefault((key, d), values) == values, "Revised shared bar")
            item = dict(security_id=key, session=d, available_at=row["available_at"],
                        raw_close=float(bar["raw_close"]), adjusted_close=float(bar["raw_close"]),
                        volume=bar["volume"])
            require(row["session"] == d and fp(item) == row["sources"]["raw_price"], "Price source mismatch")
            histories[key].append(dict(item, source_fingerprint=fp(item)))
    return v1["report_fingerprint"], histories


def prepare(*, bundles, pins, events, expected_events, securities, inputs, fixture_mode=False):
    """Require separate daily no-event declarations. Never infer them from empty pages."""
    q4.legacy._require_fixture(fixture_mode)
    ctx, plan = inputs["context"], inputs["plan"]
    m = ctx["result"]["manifest"]
    days = m["warmup_sessions"] + m["evaluation_sessions"][:1]
    require(ctx["fixture_mode"] is True and inputs["fixture_mode"] is True and plan["sequence"] == 1
            and plan["session"] == days[-1] and ctx["scope"]["roster"] == sorted(provider.LISTINGS)
            and inputs["action_status"] == "FIXTURE_NO_ACTIONS_DECLARED", "Restricted first signal")
    require(set(bundles) == set(pins) == {"prestart", "first"}, "Two anchored windows required")
    require(fp(events) == expected_events and events == {
        k: {d: "SYNTHETIC_NO_EVENT" for d in days} for k in provider.LISTINGS}, "Incomplete event ledger")
    require(inputs["pack"]["window"] == ctx["first"] and "request" not in inputs, "Wrong decision")
    seen, quarantine = {}, {}
    for name, window in (("prestart", days[:-1]), ("first", days[1:])):
        w = ctx[name]
        require(fp(w) == ctx[name+"_pin"], "Window anchor")
        quarantine[name], histories = _window(bundles[name], pins[name], window, w["as_of"], w["rows"], seen)
    require(len(securities) == len(provider.LISTINGS)
            and {s["security_id"] for s in securities} == set(provider.LISTINGS), "Security inventory")
    request = q4.legacy._decode_request(q4.legacy._encode(dict(
        securities=securities, observations_by_security=histories, signal_session=days[-1],
        decision_at=ctx["first"]["as_of"], allowed_exchanges=sorted({s[2] for s in provider.LISTINGS.values()}))))
    for sec in request["securities"]:
        key = sec.security_id
        require(key in provider.LISTINGS and sec.ticker == key and sec.security_type == "COMMON_STOCK"
                and sec.exchange == provider.LISTINGS[key][2] and sec.sector == provider.LISTINGS[key][4],
                "Q4 classification mismatch")
        prior = ctx["prestart"]["rows"][key]
        require(prior[1:] == ctx["first"]["rows"][key][:-1], "Changed prior evidence")
    require(q4.pre.review_prestart(**ctx)["report"]["fixture_status"] == "SYNTHETIC_CONTINUITY_MATCH",
            "Continuity not established")
    row, blobs, decision = q4.prepare(request=request, **inputs)
    link = dict(version=VERSION, acquisitions=dict(pins), quarantine=quarantine, event_ledger=expected_events,
                binding=ctx["expected_pin"], prestart=ctx["prestart_pin"], first=ctx["first_pin"],
                decision=fp(decision), record=fp(row), synthetic_only=True, native_status="V1_QUARANTINED",
                operational_authorization=False, observation_count=0, trading_authorized=False)
    return dict(record=row, artifacts=blobs, link=link, link_pin=fp(link))


def replay(*, source, expected_link, path, expected_head, proofs, execution_inputs=None, fixture_mode=False):
    """Require the separately retained link before replay through unchanged Q4, O7 and Option B."""
    q4.legacy._require_fixture(fixture_mode)
    built = prepare(**source, fixture_mode=True)
    require(built["link_pin"] == expected_link, "Acquisition link mismatch")
    ctx = source["inputs"]["context"]
    day = built["record"]["session"]
    require(set(proofs) == {day}, "Only first signal supported")
    store = q4.db.verify_capture_store(path=path, expected_snapshot_fingerprint=ctx["result"]["manifest"]["snapshot"],
                                      expected_head_fingerprint=expected_head, fixture_mode=True)
    require(fp(store["session_records"][0]) == built["link"]["record"], "Different Q4 capture")
    result = q4.replay(path=path, expected_head=expected_head, proofs=proofs, context=ctx,
                       execution_inputs=execution_inputs, fixture_mode=True)
    r = result["report"]
    require(fp(r) == result["report_fingerprint"] and r["links"][day]["decision"] == built["link"]["decision"]
            and r["full_head"] == expected_head and not r["quarantine_released"]
            and not r["operational_authorization"] and not r["native_ranking_eligible"], "Replay mismatch")
    report = dict(link=expected_link, q4=r, q4_pin=fp(r), native_status="V1_QUARANTINED",
                  synthetic_only=True, independent_receipt_verified=False, operational_authorization=False,
                  provider_authenticity_verified=False, observation_count=0, budget_usd=0)
    return dict(report=report, report_fingerprint=fp(report))
