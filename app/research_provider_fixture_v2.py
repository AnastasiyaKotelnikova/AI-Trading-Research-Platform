"""Cross-check fictional provider messages against a separate V2 test ledger."""
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
import json
from app import research_acquisition_eligibility_v2 as v2
from app import research_prospective_capture_workflow as workflow
from app.providers.alpaca import NY

# Fictional asset, issuer, venue, SIC and corresponding FF12 group.
LISTINGS = {
    "SIMA": ("00000000-0000-0000-0000-000000000001", 101, "NASDAQ", "2001", "NoDur"),
    "SIMB": ("00000000-0000-0000-0000-000000000002", 303, "NYSE", "3711", "Durbl"),
}
DAYS = ("2027-01-14", "2027-03-04")


def _check(ok, message):
    if not ok:
        raise ValueError(message)


def _wire(day, flat):
    """Construct fictional source bytes independently of V2 fixture prices."""
    _check(day in DAYS and type(flat) is bool, "Unsupported fixture")
    session = date.fromisoformat(day)
    close = datetime.combine(session, datetime.min.time(), tzinfo=timezone.utc) + timedelta(hours=21)
    stamp = session.strftime("%m%d%Y") + "16:01"
    footer = f"File Creation Time: {stamp}||||\n"
    assets, issuers, filings = [], [], {}
    for symbol, (asset, cik, venue, sic, _) in LISTINGS.items():
        assets.append({"id": asset, "symbol": symbol, "exchange": venue,
                       "class": "us_equity", "status": "active"})
        issuers.append([cik, symbol, symbol, venue])
        content = dict(cik=cik, tickers=[symbol], exchanges=[venue], sic=sic)
        filings[str(cik).zfill(10)] = dict(content=v2._encode(content),
                                           received_at=close + timedelta(minutes=6))
    roster = dict(
        nasdaq_bytes=("Symbol|Security Name|Market Category|ETF|Test Issue\n"
                      "SIMA|Synthetic A Common Stock|Q|N|N\n" + footer).encode(),
        other_bytes=("ACT Symbol|Security Name|Exchange|ETF|Test Issue\n"
                     "SIMB|Synthetic B Common Stock|N|N|N\n" + footer).encode(),
        alpaca_assets_bytes=v2._encode(assets),
        sec_directory_bytes=v2._encode(dict(fields=["cik","name","ticker","exchange"], data=issuers)),
        sec_submissions=filings, signal_session=session, session_close=close,
        decision_at=close + timedelta(hours=1),
        source_receipts={k: close + timedelta(minutes=5)
                         for k in ("nasdaq","other","alpaca_assets","sec_directory")})
    plan = workflow.prepare_research_acquisition_plan(roster_inputs=roster, fixture_mode=True)
    _, warm, sessions = v2.inv.dates._inputs()
    i = sessions.index(day)
    dates = (warm + sessions)[i+1:i+51]
    bars = {s: [] for s in LISTINGS}
    for index, d in enumerate(dates):
        t = datetime.combine(date.fromisoformat(d), datetime.min.time(), tzinfo=NY)
        for s, slope in (("SIMA", 1), ("SIMB", 2)):
            price = 20 if flat else 20 + slope * index
            bars[s].append(dict(t=t.isoformat(), o=price, h=price+1, l=price-1,
                                c=price, v=200000))
    pages = {}
    for key, spec in plan["requests"].items():
        payload = {"bars": bars} if spec["kind"] == "bars" else {"corporate_actions": {}}
        payload["next_page_token"] = None
        pages[key] = [dict(method="GET", url=spec["url"], params=spec["params"],
                           requested_at=plan["earliest_request_at"],
                           received_at=(close + timedelta(minutes=35)).isoformat(),
                           http_status=200, body=v2._encode(payload))]
    return dict(roster_inputs=roster, responses_by_request=pages, fixture_mode=True)


def fixture(day, scenario="clean", *, fixture_mode=False):
    v2._only(fixture_mode)
    _check(day in DAYS and scenario in ("clean", "flat", "prior_use", "holdout", "incomplete"),
           "Unsupported fixture")
    ledger = v2.fixture(day, scenario, fixture_mode=True)
    bundle = workflow.assemble_research_acquisition(**_wire(day, scenario == "flat"))
    return dict(ledger=ledger, bundle=bundle, expected_ledger=sha256(ledger).hexdigest(),
                expected_acquisition=bundle["report_fingerprint"])


def review(*, ledger, bundle, expected_ledger, expected_acquisition, fixture_mode=False):
    v2._only(fixture_mode)
    _check(type(ledger) is bytes and len(ledger) <= 100000 and type(expected_ledger) is str
           and sha256(ledger).hexdigest() == expected_ledger, "Ledger anchor mismatch")
    data = json.loads(ledger)
    _check(type(data) is dict and data.get("schema") == v2.SCHEMA, "Fixture ledger required")
    ref = fixture(data["day"], data["scenario"], fixture_mode=True)
    _check(ledger == ref["ledger"], "Unexpected ledger content")
    native = v2.review_v1(bundle, expected_source=expected_acquisition, fixture_mode=True)
    q = native["report"]["quarantine"]["report"]
    _check(native["report"]["fixture_status"] == "V1_QUARANTINED" and
           set(q["decision"]["blocked_symbols"]) == set(LISTINGS) and
           q["eligible_symbols"] == [] and q["action_event_count"] == 0,
           "Native quarantine or action inventory mismatch")
    _check(expected_acquisition == ref["expected_acquisition"] and bundle == ref["bundle"],
           "Provider bytes outside the fixed synthetic example")
    report = bundle["report"]
    roster = report["plan"]["roster"]
    _check(roster["signal_session"] == data["day"] and len(roster["directory_rows"]) == 2
           and not any(roster["source_only_pairs"].values())
           and not report["plan"]["unplanned_exact_matches"], "Incomplete roster")
    sectors = {}
    for row in roster["directory_rows"]:
        symbol = row["symbol"]
        asset, cik, venue, sic, sector = LISTINGS[symbol]
        c = row["classification"]
        _check(row["exact_three_source_match"] is True and not row["reasons"]
               and row["matched_asset_id"] == asset and row["exchange"] == venue
               and row["matched_issuer_cik"] == str(cik).zfill(10)
               and c and c["security_id"] == asset and c["ticker"] == symbol
               and c["sic"] == sic and c["sector"] == sector, "Unresolved listing or sector")
        sectors[symbol] = sector
    prices, = [x for x in report["reports"].values() if x["kind"] == "bars"]
    _check(set(sectors) == set(prices["by_symbol"]) == set(LISTINGS), "Roster mismatch")
    for symbol, history in prices["by_symbol"].items():
        _check(history["status"] == "RAW_HISTORY_VALIDATED", "Missing history")
        record = data["records"][symbol]
        _check(len(history["rows"]) == len(record["bars"]) == 50, "Missing sessions")
        for raw, bar in zip(history["rows"], record["bars"], strict=True):
            _check(raw["session"] == bar["session"] and raw["raw_close"] == bar["close"]
                   and raw["volume"] == bar["volume"]
                   and datetime.fromisoformat(raw["received_at"]) == datetime.fromisoformat(data["received_at"]),
                   "Normalized price, volume or receipt mismatch")
            bar.update(close=int(raw["raw_close"]), volume=int(raw["volume"]))
    # The full synthetic ledger must still pass V2, including the daily actions.
    result = v2.review(v2._encode(data), expected_source=expected_ledger, fixture_mode=True)
    r = result["report"]
    _check(r["economic_session_valid"] is False and r["operational_authorization"] is False
           and r["operational_decision"] == "BLOCKED", "Unexpected parent authority")
    out = dict(r, schema="O7_A_PROVIDER_FIXTURE_REVIEW_V2", sectors=sectors,
               acquisition_anchor=expected_acquisition, v1_anchor=native["report_fingerprint"],
               eligibility_anchor=result["report_fingerprint"], native_status="V1_QUARANTINED",
               native_eligible_symbols=[], provider_authenticity_verified=False,
               corporate_action_completeness_verified=False)
    return dict(report=out, report_fingerprint=v2.digest(out))


def replay(*, expected_report, **kwargs):
    result = review(**kwargs)
    _check(type(expected_report) is str and result["report_fingerprint"] == expected_report,
           "Replay mismatch")
    return result
