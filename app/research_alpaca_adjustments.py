"""Read-only reconciliation of synthetic action evidence and Alpaca-format windows."""
from datetime import date, datetime
from types import SimpleNamespace
import json

from app import research_alpaca_window_store as bridge
from app import research_acquisition_eligibility_v2 as v2
from app.research_provider_fixture_v2 import LISTINGS
from app.research_adjustment_provenance import ActionCoverage, ActionEvidence, validate_adjustments
from app.research_corporate_actions import CorporateAction, decimal_value
from app.research_prospective_protocol import protocol_fingerprint as digest


def _check(ok, message):
    if not ok:
        raise ValueError(message)


def _stamp(value):
    at = datetime.fromisoformat(value)
    _check(at.utcoffset() is not None, "Timezone required")
    return at


def review(bundle, *, expected_source, expected_windows, ledger, expected_ledger, fixture_mode=False):
    """A provider candidate never supplies the verified flag of a ledger event."""
    v2._only(fixture_mode)
    _check(type(ledger) is dict and set(ledger)=={"scope","source","records"}
           and ledger["scope"]=="SYNTHETIC_ADJUSTMENTS_ONLY"
           and ledger["source"]==expected_source and digest(ledger)==expected_ledger,
           "Detached ledger mismatch")
    native = v2.review_v1(bundle, expected_source=expected_source, fixture_mode=True)
    binding = bridge._bound(bundle, expected_source, expected_windows)
    report = bundle["report"]
    plan = report["plan"]
    ids = plan["planned_asset_ids"]
    _check(ids and set(ids) == set(ledger["records"]) == {"SIMA","SIMB"}
           and ids == {s:v[0] for s,v in LISTINGS.items()}, "Synthetic roster mismatch")
    decision = _stamp(plan["roster"]["decision_at"])
    bars, actions = {}, {}
    for part in report["reports"].values():
        if part["kind"]=="bars":
            bars.update(part["by_symbol"])
        else:
            for symbol in part["symbols"]:
                _check(symbol not in actions, "Repeated action batch")
                actions[symbol] = part
    _check(set(actions)==set(ids)==set(bars), "Incomplete acquisition")
    output, seen = {}, set()
    for symbol, sid in sorted(ids.items()):
        item = ledger["records"][symbol]
        _check(set(item)=={"asset","complete","available_at","events","closes"}
               and item["asset"]==sid and item["complete"] is True
               and type(item["events"]) is list and type(item["closes"]) is dict,
               "Incomplete independent fixture coverage")
        at = _stamp(item["available_at"])
        part = actions[symbol]
        rows = bars[symbol]["rows"]
        sessions = [date.fromisoformat(row["session"]) for row in rows]
        _check(len(rows)==50 and set(item["closes"])=={r["session"] for r in rows}
               and sessions[-1].isoformat()==binding["day"], "Wrong adjustment dates")
        _check(part["pagination_complete"] is True and not part["unresolved_event_count"]
               and all(_stamp(p["received_at"]) <= at for p in part["page_manifest"])
               and all(_stamp(r["received_at"]) <= at for r in rows) and at <= decision,
               "Unresolved event or invalid evidence time")
        events = [e for e in part["events"] if e["symbol"]==symbol]
        candidates = {e["event_id"]:e for e in events}
        _check(len(events)==len(candidates)==len(item["events"]), "Action count mismatch")
        evidence = []
        for entry in item["events"]:
            _check(set(entry)=={"event_id","symbol","kind","effective_date","value","payment_date","verified"}
                   and entry["verified"] is True and entry["symbol"]==symbol,
                   "Explicit synthetic ledger event required")
            action = CorporateAction(**entry)
            key = action.event_id
            _check(key not in seen and key in candidates, "Unknown or duplicate action")
            seen.add(key)
            event = candidates[key]
            c = event["candidate"]
            _check(c and not event["issue"] and c["verified"] is False
                   and c["kind"]==action.kind and c["effective_date"]==action.effective_date
                   and c["payment_date"]==action.payment_date and decimal_value(c["value"])==action.value
                   and date.fromisoformat(action.effective_date) in sessions,
                   "Unmatched or out-of-window action")
            evidence.append(ActionEvidence(sid, action, at, expected_ledger))
        observations = [SimpleNamespace(security_id=sid, session=d, raw_close=r["raw_close"],
                        adjusted_close=item["closes"][r["session"]], available_at=_stamp(r["received_at"]),
                        source_fingerprint=r["source_sha256"]) for r,d in zip(rows,sessions,strict=True)]
        result = validate_adjustments(security_id=sid, observations=observations, actions=evidence,
            coverage=ActionCoverage(sid,sessions[0],sessions[-1],at,expected_ledger,True),
            completed_sessions=sessions, signal_session=sessions[-1], decision_at=decision,
            fixture_mode=True)
        output[symbol] = [dict(session=x.session.isoformat(), raw=str(x.raw_close),
                               adjusted=str(x.adjusted_close), factor=str(x.factor),
                               events=list(x.event_ids)) for x in result]
    return v2._report("SYNTHETIC_ADJUSTMENTS_MATCH",expected_source, binding=digest(binding),
                      ledger=expected_ledger, quarantine=native["report_fingerprint"],
                      adjustments=output, corporate_action_completeness_verified=False,
                      provider_authenticity_verified=False, identity_verified=False,
                      eligible_symbols=[], ranking=None)


def replay(path, *, expected_head, receipt, ledger, expected_ledger, fixture_mode=False):
    """Rebuild a selected window in a single read transaction. No adjusted data is written."""
    store = bridge.store
    p = store._path(path,fixture_mode)
    with store.db._connection(p) as con:
        sources, _ = store._load(con,expected_head)
        binding = receipt["binding"]
        day = binding["day"]
        _check(digest(binding)==receipt["binding_fingerprint"] and day in sources
               and sources[day]==binding["source"], "Receipt mismatch")
        report = json.loads(con.execute("SELECT report FROM windows WHERE day=?", (day,)).fetchone()[0])
        original = dict(con.execute("SELECT name,body FROM originals WHERE day=?", (day,)))
        bundle = dict(report=report, artifacts=original, report_fingerprint=sources[day])
        result = review(bundle, expected_source=sources[day], expected_windows=binding["windows"],
                        ledger=ledger, expected_ledger=expected_ledger, fixture_mode=True)
        _check(result["report"]["binding"]==receipt["binding_fingerprint"],"Stored binding drift")
        return result
