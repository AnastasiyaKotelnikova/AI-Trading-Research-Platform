"""Offline synthetic acquisition review. Never promote a V1 quarantine result."""
from dataclasses import asdict
from hashlib import sha256
import json

from app import research_option_b_inventory as inv
from app.research_action_quarantine import classify_action_quarantine
from app.research_prospective_capture_workflow import _generate, protocol_fingerprint as digest
from app.research_prospective_signals import PRICE_BASIS, LIQUIDITY_BASIS

SCHEMA = "O7_A_SYNTHETIC_ACQUISITION_V2"
ROSTER = {"SIMA": ("SIM01", 1), "SIMB": ("SIM02", 2)}
SCENARIOS = ("clean", "unsupported", "unknown_identity", "missing_sector",
             "incomplete", "prior_use", "holdout", "flat", "unresolved_action")


def _only(mode):
    if mode is not True:
        raise PermissionError("Offline fixtures only")


def _encode(data):
    return json.dumps(data, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()


def fixture(day, scenario="clean", *, fixture_mode=False):
    """Generate a complete, finite synthetic source including a daily action ledger."""
    _only(fixture_mode)
    if type(day) is not str or scenario not in SCENARIOS:
        raise ValueError("Unknown synthetic case")
    _, warm, sessions = inv.dates._inputs()
    index = sessions.index(day)
    window = (warm + sessions)[index+1:index+51]
    records = {}
    for symbol, (identifier, sector) in ROSTER.items():
        fault = scenario if symbol == "SIMB" else None
        rows = []
        for i, date in enumerate(window):
            price = 20 if scenario == "flat" else 20 + i * sector
            rows.append(dict(session=date, asset=identifier, close=price, volume=200000,
                             available_at=date+"T21:30:00Z",
                             prior_use="UNKNOWN" if fault == "prior_use" and i == 0 else "UNUSED",
                             holdout=fault == "holdout" and i == 0))
        ledger = {date: [] for date in window}
        if fault == "incomplete":
            del ledger[window[0]]
        if fault in ("unsupported", "unresolved_action"):
            ledger[day].append(dict(kind="SPINOFF", event_id="SIM-E1",
                                    asset=None if fault == "unresolved_action" else identifier))
        records[symbol] = dict(asset=None if fault == "unknown_identity" else identifier,
                               sector=None if fault == "missing_sector" else sector,
                               member_as_of=day, sector_as_of=day, bars=rows, actions=ledger)
    return _encode(dict(schema=SCHEMA, day=day, scenario=scenario, records=records,
                        received_at=day+"T21:35:00Z", decision=day+"T22:00:00Z"))


def _report(status, anchor, **details):
    result = dict(schema="O7_A_ELIGIBILITY_REVIEW_V2", fixture_status=status,
                  source_anchor=anchor, economic_session_valid=False,
                  signal_eligibility_certified=False, economic_acceptance=False,
                  operational_data_contract_verified=False, operational_authorization=False,
                  independent_receipt_time_verified=False, observation_clock_started=False,
                  collection_authorized=False, execution_authorized=False,
                  portfolio_valuation_authorized=False, comparative_evaluation_authorized=False,
                  training_authorized=False, promotion_authorized=False,
                  paper_trading_authorized=False, live_trading_authorized=False,
                  operational_decision="BLOCKED", **details)
    return dict(report=result, report_fingerprint=digest(result))


def review(source, *, expected_source, fixture_mode=False):
    _only(fixture_mode)
    if type(source) is not bytes or len(source) > 100000 or type(expected_source) is not str:
        raise ValueError("Bound fixture bytes required")
    if sha256(source).hexdigest() != expected_source:
        raise ValueError("Source anchor mismatch")
    data = json.loads(source)
    if type(data) is not dict or data.get("schema") != SCHEMA:
        raise ValueError("Unexpected acquisition schema")
    day, decision = data["day"], data["decision"]
    if source != fixture(day, data["scenario"], fixture_mode=True):
        raise ValueError("Source differs from synthetic reference")
    batches = {s: [s] for s in ROSTER}
    events, reasons, histories, audits = [], {}, {}, {}
    coverage = True
    for symbol, (identifier, sector) in ROSTER.items():
        item = data["records"][symbol]
        bars, ledger = item["bars"], item["actions"]
        identity = (item["asset"] == identifier and item["member_as_of"] == day
                    and all(b["asset"] == identifier for b in bars))
        if not identity:
            reasons[symbol] = "IDENTITY_UNRESOLVED"
        elif item["sector"] != sector or item["sector_as_of"] != day:
            reasons[symbol] = "SECTOR_UNRESOLVED"
        coverage &= set(ledger) == {b["session"] for b in bars}
        for actions in ledger.values():
            for action in actions:
                events.append(dict(batch=symbol, symbol=symbol, kind=action["kind"],
                                   identity_verified=identity and action["asset"] == identifier,
                                   verified=False, event_id=action["event_id"]))
        rows = [dict(session=b["session"], available_at=b["available_at"],
                     independent=True, holdout=b["holdout"]) for b in bars]
        entries = [dict(session=r["session"], prior_use=b["prior_use"],
                        row_hash=inv.dates._hash(dict(security=symbol, row=r)))
                   for r, b in zip(rows, bars, strict=True)]
        context = dict(security=symbol, day=day, decision=decision,
                       purpose="INDICATOR_INITIALIZATION")
        manifest = dict(**context, entries=entries, owner=inv.PIN, scope=inv.SCOPE)
        audit = inv.review(**context, rows=rows, manifest=manifest,
                           expected_manifest=inv.dates._hash(manifest), fixture_mode=True)
        audits[symbol] = audit
        if audit["pending"] or audit["fixture_decision"] != "SYNTHETIC_ROWS_MATCH":
            reasons[symbol] = "HISTORY_REVIEW_REQUIRED"
        # Only the no-action fixture can reach ranking. No inferred adjustments.
        if not any(ledger.values()):
            histories[symbol] = [dict(session=b["session"], available_at=data["received_at"],
                                      adjusted_close=b["close"], raw_close=b["close"],
                                      volume=b["volume"]) for b in bars]
    quarantine = classify_action_quarantine(events, batch_symbols=batches,
                                             coverage_verified=coverage, fixture_mode=True)
    for symbol in quarantine.blocked_symbols:
        reasons[symbol] = "CORPORATE_ACTION_QUARANTINE"
    if reasons or set(histories) != set(ROSTER):
        return _report("SESSION_BLOCKED", expected_source, reasons=reasons, history=audits,
                       quarantine=asdict(quarantine), ranking=None, ranked_symbols=[])
    ranking = _generate(dict(histories=histories, signal_session=day, decision_at=decision,
                             universe=dict(as_of=day, available_at=data["received_at"],
                                           symbols=sorted(histories)),
                             price_basis=PRICE_BASIS, liquidity_basis=LIQUIDITY_BASIS))
    names = [c["symbol"] for c in ranking["candidates"]]
    if (ranking["status"] != "SYNTHETIC_SIGNALS_GENERATED" or ranking["fixture_mode"] is not True
            or ranking["universe_count"] != len(ROSTER) or ranking["eligible_count"] != len(names)
            or len(set(names)) != len(names) or set(names) - set(histories)
            or any(v is not False for k, v in ranking.items() if k.endswith(("_authorized","_authorization")))):
        raise ValueError("Unexpected ranking output")
    return _report("SYNTHETIC_RANKED" if names else "NO_CANDIDATES", expected_source,
                   reasons={}, history=audits, quarantine=asdict(quarantine),
                   ranking=ranking, ranked_symbols=names)


def replay(source, *, expected_source, expected_report, fixture_mode=False):
    result = review(source, expected_source=expected_source, fixture_mode=fixture_mode)
    if type(expected_report) is not str or result["report_fingerprint"] != expected_report:
        raise ValueError("Replay mismatch")
    return result


def review_v1(bundle, *, expected_source, benchmark_symbols=(), open_positions=None,
              fixture_mode=False):
    """Keep the native V1 acquisition path blocked even after successful replay."""
    _only(fixture_mode)
    from app.research_acquisition_quarantine import evaluate_acquisition_quarantine
    evidence = evaluate_acquisition_quarantine(
        bundle, expected_fingerprint=expected_source, benchmark_symbols=benchmark_symbols,
        open_positions=open_positions, fixture_mode=True)
    report = evidence["report"]
    if (digest(report) != evidence["report_fingerprint"] or report["eligible_symbols"] != []
            or report["corporate_action_completeness_verified"] is not False
            or report["operational_authorization"] is not False):
        raise ValueError("Unexpected V1 disposition")
    return _report("V1_QUARANTINED", expected_source, quarantine=evidence,
                   ranking=None, ranked_symbols=[])
