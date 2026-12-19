"""O7-A opt-in offline preflight. No provider requests or operational approval."""
from dataclasses import asdict
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
from collections.abc import Mapping

from app.providers import alpaca
from app.research_universe import SecurityEvidence, SessionEvidence
from app.research_prospective_protocol import AUTHORIZATION_FIELDS, protocol_fingerprint

EXCHANGES = frozenset(("NYSE", "NASDAQ"))
FLAGS = ("membership_verified", "identity_verified", "sector_verified",
         "corporate_actions_verified", "test_issue")


def _close(day):
    import exchange_calendars as xcals
    calendar = xcals.get_calendar("XNYS", start=(day-timedelta(days=180)).isoformat(),
                                  end=(day+timedelta(days=30)).isoformat())
    return calendar.session_close(day.isoformat()).to_pydatetime()


def _utc(value):
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("Timezone-aware timestamp required")
    return value.astimezone(timezone.utc)


def _normalized(row):
    return {k: (_utc(v).isoformat() if isinstance(v, datetime)
                else v.isoformat() if isinstance(v, date) else v)
            for k, v in asdict(row).items()}


def _sources(request, artifacts):
    if not isinstance(artifacts, Mapping):
        raise ValueError("Source artifacts required")
    seen = set()
    for row in request:
        key = row.source_fingerprint
        if type(key) is not str:
            raise ValueError("Invalid source fingerprint")
        key = key.lower()
        if key not in seen:
            blob = artifacts.get(key)
            if type(blob) is not bytes or not blob or sha256(blob).hexdigest() != key:
                raise ValueError("Missing or changed source bytes")
            seen.add(key)
    if seen != set(artifacts):
        raise ValueError("Unexpected source inventory")
    return sorted(seen)


def _prepare(*, securities, observations_by_security, signal_session, decision_at,
             allowed_exchanges, source_artifacts, fixture_mode):
    if fixture_mode is not True:
        raise PermissionError("Synthetic fixture mode required")
    if (alpaca.MONTHLY_BUDGET_USD != 0 or alpaca.HISTORICAL_FEED != "sip"
            or alpaca.ADJUSTMENT != "raw" or alpaca.SAFETY_DELAY_MINUTES != 20
            or alpaca.NETWORK_ENABLED is not False
            or alpaca.PERSISTENT_COLLECTION_ENABLED is not False):
        raise ValueError("Unexpected Alpaca fixture policy")
    if type(signal_session) is not date or frozenset(allowed_exchanges) != EXCHANGES:
        raise ValueError("Invalid signal session or exchange policy")
    decision = _utc(decision_at)
    earliest = _utc(_close(signal_session)) + timedelta(minutes=alpaca.SAFETY_DELAY_MINUTES)
    if decision < earliest:
        raise ValueError("Decision before SIP safety delay")
    securities = tuple(securities)
    if not securities or not isinstance(observations_by_security, Mapping):
        raise ValueError("Declared universe required")
    history = {k: tuple(v) for k, v in observations_by_security.items()}
    ids, tickers = set(), set()
    rows = []
    for item in securities:
        if type(item) is not SecurityEvidence:
            raise ValueError("SecurityEvidence required")
        if any(type(getattr(item, name)) is not bool for name in FLAGS):
            raise ValueError("Verification flags must be booleans")
        sid = item.security_id
        if (type(sid) is not str or not sid.strip() or sid != sid.strip()
                or sid in ids or alpaca._symbol(item.ticker) != item.ticker
                or item.ticker in tickers):
            raise ValueError("Invalid or ambiguous identity")
        ids.add(sid)
        tickers.add(item.ticker)
        if item.sector_verified and (type(item.sector) is not str or
                item.sector.strip().casefold() in {"", "unknown", "n/a", "none", "unclassified"}):
            raise ValueError("Placeholder verified sector")
        rows.append(item)
        for bar in history.get(sid, ()):
            if type(bar) is not SessionEvidence or bar.security_id != sid:
                raise ValueError("Bar identity mismatch")
            rows.append(bar)
    if set(history) - ids:
        raise ValueError("Undeclared observation history")
    sources = _sources(rows, source_artifacts)
    payload = {
        "schema": "O7A_SYNTHETIC_INPUT_V1", "session": signal_session.isoformat(),
        "decision_at": decision.isoformat(), "earliest_sip_decision": earliest.isoformat(),
        "allowed_exchanges": sorted(EXCHANGES), "source_digests": sources,
        "securities": [_normalized(s) for s in sorted(securities, key=lambda s: s.security_id)],
        "histories": {key: [_normalized(r) for r in sorted(values, key=lambda r: r.session)]
                      for key, values in history.items()},
    }
    return dict(securities=securities, observations_by_security=history,
                signal_session=signal_session, decision_at=decision,
                allowed_exchanges=EXCHANGES, fixture_mode=True), payload


def preflight_signals(*, fixture_mode=False, **inputs):
    """Validate supplied bytes and declarations, then reuse O5-D eligibility."""
    args, payload = _prepare(fixture_mode=fixture_mode, **inputs)
    from app.research_signal_integration import generate_research_signals
    signals = generate_research_signals(**args)
    report = {
        **{key: False for key in AUTHORIZATION_FIELDS},
        "scope": "SYNTHETIC_FIXTURE_ONLY",
        "input_fingerprint": protocol_fingerprint(payload),
        "source_count": len(payload["source_digests"]),
        "verified_source_bytes_match": True,
        "signal_integration_fingerprint": signals["integration_fingerprint"],
        "universe_decisions": signals["universe_decisions"],
        "operational_data_contract_verified": False,
        "source_authenticity_verified": False, "adjustment_provenance_verified": False,
        "independent_anchor_trust_established": False, "observation_clock_started": False,
        "operational_authorization": False, "collection_authorized": False,
        "execution_authorized": False,
    }
    report["report_fingerprint"] = protocol_fingerprint(report)
    return report
