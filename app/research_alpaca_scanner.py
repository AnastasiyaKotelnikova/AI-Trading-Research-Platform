"""Read-only SQLite input for the existing synthetic prospective scanner."""
from copy import deepcopy
from decimal import Decimal

from app import research_alpaca_action_store as actions
from app import research_provider_fixture_v2 as provider
from app.research_prospective_protocol import protocol_fingerprint as digest

store = actions.store


def _check(condition, message):
    if not condition:
        raise ValueError(message)


def _effects(bundle, review):
    """Summarize differences without feeding quarantined events to the ranker."""
    raw = {symbol: history["rows"] for batch in bundle["report"]["reports"].values()
           if batch["kind"] == "bars" for symbol, history in batch["by_symbol"].items()}
    adjusted = review["adjustments"]
    _check(set(raw) == set(adjusted), "Adjustment roster mismatch")
    effects = {}
    for symbol, rows in sorted(raw.items()):
        changed, ids = [], set()
        for bar, item in zip(rows, adjusted[symbol], strict=True):
            _check(bar["session"] == item["session"]
                   and Decimal(str(bar["raw_close"])) == Decimal(item["raw"]),
                   "Adjusted series detached from raw bars")
            if Decimal(item["adjusted"]) != Decimal(item["raw"]):
                changed.append(item["session"])
            ids.update(item["events"])
        effects[symbol] = dict(changed_sessions=len(changed), applied_events=sorted(ids),
                               last_changed=changed[-1] if changed else None,
                               series_anchor=digest(adjusted[symbol]))
    return effects


def scan(path, *, expected_head, receipt, expected_scenario, ledger=None,
         expected_ledger=None, fixture_mode=False):
    """Explicitly select the expected scenario anchor or None for the base fixture."""
    p = store._path(path, fixture_mode)
    receipt = deepcopy(receipt)
    with store.db._connection(p) as con:
        base = actions._base(con, expected_head, receipt)
        day = receipt["binding"]["day"]
        has_table = con.execute("SELECT 1 FROM sqlite_master WHERE type='table' "
                                "AND name='action_scenarios'").fetchone()
        present = bool(has_table and con.execute(
            "SELECT 1 FROM action_scenarios WHERE day=?", (day,)).fetchone())
        _check(present == (expected_scenario is not None), "Scenario inventory mismatch")
        report = dict(schema="O7_ALPACA_SCANNER_V1", day=day, head=expected_head,
                      binding=receipt["binding_fingerprint"], source=base["report_fingerprint"],
                      scenario=expected_scenario, native_status="V1_QUARANTINED",
                      native_eligible_symbols=[], ranked_symbols=[], indicators=[],
                      adjustments={}, reasons={}, pending_dates=[], fixture_mode=True,
                      research_only=True, observation_clock_started=False,
                      economic_session_valid=False, operational_authorization=False,
                      signal_eligibility_certified=False, collection_authorized=False,
                      execution_authorized=False, paper_trading_authorized=False,
                      live_trading_authorized=False, training_authorized=False)
        if present:
            _check(ledger is None and expected_ledger is None, "Mixed evidence paths")
            saved = actions._read(con, base, receipt, expected_scenario)
            verified = saved["review"]
            report.update(status="SESSION_BLOCKED", review=verified["report_fingerprint"],
                          adjustments=_effects(base, verified["report"]),
                          reasons={"batch":"CORPORATE_ACTION_QUARANTINE"})
        else:
            # This review independently cross-checks original pages and the complete
            # fictional ledger before invoking the established V2 history gates.
            checked = provider.review(bundle=base, expected_acquisition=report["source"],
                                      ledger=ledger, expected_ledger=expected_ledger, fixture_mode=True)
            r = checked["report"]
            _check(r["native_status"] == "V1_QUARANTINED" and not r["native_eligible_symbols"]
                   and r["operational_decision"] == "BLOCKED", "Unexpected native release")
            pending = sorted({x["session"] for a in r["history"].values() for x in a["pending"]})
            report.update(status=r["fixture_status"], review=checked["report_fingerprint"],
                          ledger=expected_ledger, reasons=r["reasons"], pending_dates=pending)
            rank = r["ranking"]
            if rank is None:
                _check(r["fixture_status"] == "SESSION_BLOCKED" and not r["ranked_symbols"]
                       and r["reasons"], "Missing review decision")
            else:
                _check(not pending and not r["reasons"] and rank["signal_session"] == day
                       and rank["configuration"]["price_basis"] == provider.v2.PRICE_BASIS
                       and rank["configuration"]["liquidity_basis"] == provider.v2.LIQUIDITY_BASIS,
                       "Ranking scope mismatch")
                metrics = ("symbol","reason","momentum_20","sma20","sma50","average_dollar_volume_20")
                report.update(ranked_symbols=r["ranked_symbols"], scanner_input=rank["input_fingerprint"],
                              indicators=[{k:a[k] for k in metrics} for a in rank["assessments"]])
    return dict(report=report, report_fingerprint=digest(report))


def replay(path, *, expected_report, **inputs):
    result = scan(path, **inputs)
    _check(result["report_fingerprint"] == expected_report, "Scanner replay mismatch")
    return result
