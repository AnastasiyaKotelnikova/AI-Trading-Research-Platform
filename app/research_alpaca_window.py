"""Read-only, in-memory audit of one Alpaca-format daily bars batch."""
from collections import Counter
from datetime import date, datetime, time, timedelta
from hashlib import sha256

import exchange_calendars as xcals
from app.providers import alpaca
from app import research_option_b_exclusion as dates
from app.research_prospective_protocol import protocol_fingerprint as digest


def inspect_window(manifest, bodies, *, expected_manifest, fixture_mode=False):
    """Inputs are detached from transport. No account, credentials or HTTP client."""
    if fixture_mode is not True:
        raise PermissionError("Offline review only")
    alpaca._acquisition_guard(True)
    if (type(manifest) is not dict or set(manifest) != {"day","symbols","decision_at","pages"}
            or type(expected_manifest) is not str or digest(manifest) != expected_manifest):
        raise ValueError("Manifest mismatch")
    day, symbols, pages = (manifest[k] for k in ("day","symbols","pages"))
    if (type(symbols) is not list or type(pages) is not list or type(bodies) is not list
            or not 1 <= len(pages) == len(bodies) <= 1000):
        raise ValueError("Invalid batch inventory")
    _, warm, sessions = dates._inputs()
    i = sessions.index(day)
    window = (warm + sessions)[i+1:i+51]
    calendar = xcals.get_calendar("XNYS")
    close = calendar.session_close(day).to_pydatetime()
    earliest = close + timedelta(minutes=alpaca.SAFETY_DELAY_MINUTES)
    decision = alpaca._utc(manifest["decision_at"])
    if not earliest <= decision < calendar.session_open(calendar.next_session(day)).to_pydatetime():
        raise ValueError("Outside decision window")
    start = datetime.combine(date.fromisoformat(window[0]), time.min, tzinfo=alpaca.NY)
    spec = alpaca.build_research_batch_requests(symbols, start=start, end=close,
        request_at=earliest, signal_session=date.fromisoformat(day), fixture_mode=True)[0]
    chain = []
    budget = alpaca.RequestBudget()
    for meta, raw in zip(pages, bodies, strict=True):
        if (type(meta) is not dict or set(meta) != {"method","url","params","requested_at",
                "received_at","http_status","body_sha256"} or type(raw) is not bytes
                or not 0 < len(raw) <= 32*1024*1024 or sha256(raw).hexdigest() != meta["body_sha256"]):
            raise ValueError("Original response binding mismatch")
        budget.reserve(alpaca._utc(meta["requested_at"]))
        chain.append(dict({k:v for k,v in meta.items() if k != "body_sha256"}, body=raw))
    result = alpaca.validate_research_batch_pages(spec, chain, earliest_request_at=earliest,
                                                  decision_at=decision, fixture_mode=True)
    # Count all source timestamps even when normalization withheld an entire symbol.
    counts = {s: Counter() for s in symbols}
    for raw in bodies:
        for symbol, bars in alpaca._raw_acquisition_json(raw)["bars"].items():
            for bar in bars:
                session = alpaca._utc(bar["t"]).astimezone(alpaca.NY).date().isoformat()
                counts[symbol][session] += 1
    audit = {}
    for symbol, counter in counts.items():
        normalized = result["by_symbol"][symbol]
        missing = sorted(set(window)-counter.keys())
        extra = sorted(counter.keys()-set(window))
        duplicates = sorted(k for k,n in counter.items() if n > 1)
        valid = (not missing and not extra and not duplicates
                 and normalized["status"] == "RAW_HISTORY_VALIDATED"
                 and [x["session"] for x in normalized["rows"]] == window)
        audit[symbol] = dict(raw_valid=valid, missing=missing, unexpected=extra,
                             duplicates=duplicates, source_rows=sum(counter.values()),
                             status=normalized["status"], reason=normalized.get("reason"))
    complete = all(x["raw_valid"] for x in audit.values())
    report = dict(schema="O7_ALPACA_WINDOW_V1", manifest_anchor=expected_manifest,
                  day=day, sessions=window, coverage=audit, raw_batch_complete=complete,
                  page_count=len(pages), validation_anchor=digest(result),
                  missing_dates=sorted({d for a in audit.values() for d in a["missing"]}),
                  # Never publish a partial batch for downstream processing.
                  raw_rows={s:r["rows"] for s,r in result["by_symbol"].items()} if complete else {},
                  fixture_mode=True, research_only=True, eligible_symbols=[], ranking=None,
                  corporate_action_completeness_verified=False, provider_authenticity_verified=False,
                  independent_receipt_time_verified=False, operational_authorization=False,
                  observation_clock_started=False, economic_session_valid=False,
                  collection_authorized=False, execution_authorized=False,
                  paper_trading_authorized=False, live_trading_authorized=False)
    return dict(report=report, report_fingerprint=digest(report))
