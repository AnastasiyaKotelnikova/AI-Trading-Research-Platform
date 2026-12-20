"""Offline Alpaca Basic historical-data integration.

Personal non-commercial research only.
No network access, credentials, persistent storage or trading.
"""

from datetime import datetime, timedelta, timezone
from math import isfinite
from zoneinfo import ZoneInfo
import re

import pandas as pd


PROVIDER = "alpaca"
SUBSCRIPTION = "basic"
MONTHLY_BUDGET_USD = 0

HISTORICAL_FEED = "sip"
QUOTE_FEED = "iex"
ADJUSTMENT = "raw"
TIMEFRAME = "1Day"

SAFETY_DELAY_MINUTES = 20
RATE_LIMIT_PER_MINUTE = 200

NETWORK_ENABLED = False
PERSISTENT_COLLECTION_ENABLED = False

NY = ZoneInfo("America/New_York")


def _utc(value):
    if isinstance(value, str):
        value = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

    if not isinstance(value, datetime):
        raise ValueError("Invalid timestamp")

    if value.tzinfo is None:
        raise ValueError("Timezone-aware timestamp required")

    return value.astimezone(timezone.utc)


def _symbol(value):
    if not isinstance(value, str):
        raise ValueError("Invalid symbol")

    value = value.strip().upper()

    if not re.fullmatch(r"[A-Z0-9][A-Z0-9.-]{0,14}", value):
        raise ValueError("Invalid symbol")

    return value


def build_history_request(symbol, start, end, now):
    """Prepare request parameters without executing a request."""

    symbol = _symbol(symbol)
    start = _utc(start)
    end = _utc(end)
    now = _utc(now)

    if start >= end:
        raise ValueError("Invalid historical interval")

    if end > now - timedelta(minutes=SAFETY_DELAY_MINUTES):
        raise ValueError("SIP safety delay violation")

    return {
        "symbols": symbol,
        "timeframe": TIMEFRAME,
        "start": start.isoformat().replace("+00:00", "Z"),
        "end": end.isoformat().replace("+00:00", "Z"),
        "feed": HISTORICAL_FEED,
        "adjustment": ADJUSTMENT,
        "limit": 10000,
    }


def _number(value):
    if isinstance(value, bool):
        raise ValueError("Boolean OHLCV value")

    if not isinstance(value, (int, float)):
        raise ValueError("Invalid OHLCV type")

    value = float(value)

    if not isfinite(value):
        raise ValueError("Nonfinite OHLCV value")

    return value


def normalize_history_pages(
    symbol, pages, *, start, end, now
):
    """Normalize complete synthetic response pages in memory.

    Pages are ordered pairs:
        (request_page_token, response_payload)

    No network transport or persistent storage is provided.
    """

    symbol = _symbol(symbol)
    build_history_request(symbol, start, end, now)

    start = _utc(start)
    end = _utc(end)

    rows = []
    seen_dates = set()
    seen_tokens = set()
    expected_token = None
    complete = False

    for request_token, payload in pages:

        if complete:
            raise ValueError("Unexpected extra page")

        if request_token != expected_token:
            raise ValueError("Broken pagination chain")

        if not isinstance(payload, dict):
            raise ValueError("Invalid response payload")

        if "next_page_token" not in payload:
            raise ValueError("Missing pagination metadata")

        bars = payload.get("bars")

        if not isinstance(bars, dict):
            raise ValueError("Missing bars mapping")

        if set(bars) - {symbol}:
            raise ValueError("Unexpected response symbol")

        records = bars.get(symbol, [])

        if not isinstance(records, list):
            raise ValueError("Invalid bar records")

        for bar in records:

            if not isinstance(bar, dict):
                raise ValueError("Invalid bar")

            required = {"t", "o", "h", "l", "c", "v"}

            if not required.issubset(bar):
                raise ValueError("Missing OHLCV fields")

            timestamp = _utc(bar["t"])

            if not start <= timestamp <= end:
                raise ValueError("Bar outside requested interval")

            session = timestamp.astimezone(NY).date()

            if session in seen_dates:
                raise ValueError("Duplicate session")

            o, h, l, c, v = (
                _number(bar[key])
                for key in ("o", "h", "l", "c", "v")
            )

            if min(o, h, l, c) <= 0:
                raise ValueError("Nonpositive price")

            if h < max(o, l, c) or l > min(o, h, c):
                raise ValueError("Invalid OHLC relationship")

            if v < 0 or not v.is_integer():
                raise ValueError("Invalid volume")

            seen_dates.add(session)

            rows.append({
                "Date": pd.Timestamp(session),
                "Open": o,
                "High": h,
                "Low": l,
                "Close": c,
                "Volume": int(v),
            })

        token = payload["next_page_token"]

        if token is None:
            complete = True
        else:
            if not isinstance(token, str) or not token.strip():
                raise ValueError("Invalid pagination token")

            if token in seen_tokens:
                raise ValueError("Repeated pagination token")

            seen_tokens.add(token)
            expected_token = token

    if not complete:
        raise ValueError("Incomplete pagination")

    if not rows:
        raise ValueError("Empty historical response")

    result = (
        pd.DataFrame(rows)
        .sort_values("Date")
        .reset_index(drop=True)
    )

    result.attrs.update({
        "provider": PROVIDER,
        "feed": HISTORICAL_FEED,
        "adjustment": ADJUSTMENT,
        "symbol": symbol,
        "pagination_complete": True,
        "exchange_sessions_validated": False,
        "corporate_actions_validated": False,
        "operationally_approved": False,
    })

    return result


def get_history(symbol, days=120):
    """Prevent operational collection before authorization."""

    raise PermissionError(
        "Alpaca operational collection is not authorized."
    )


class RequestBudget:
    """Offline rolling-window request budget."""

    def __init__(self):
        self._timestamps = []

    def reserve(self, now):
        now = _utc(now)

        if self._timestamps and now < self._timestamps[-1]:
            raise ValueError("Nonmonotonic request clock")

        cutoff = now - timedelta(minutes=1)

        self._timestamps = [
            timestamp
            for timestamp in self._timestamps
            if timestamp > cutoff
        ]

        if len(self._timestamps) >= RATE_LIMIT_PER_MINUTE:
            raise PermissionError("Provider rate limit reached")

        self._timestamps.append(now)

        return RATE_LIMIT_PER_MINUTE - len(self._timestamps)


class DataIntegrityError(ValueError):
    """Reject data that fails operational integrity requirements."""


def normalize_validated_history_pages(
    symbol, pages, *, start, end, now
):
    """Validate synthetic daily history entirely in memory."""

    try:
        import hashlib
        import json
        import exchange_calendars as xcals

        if (
            NETWORK_ENABLED
            or PERSISTENT_COLLECTION_ENABLED
            or MONTHLY_BUDGET_USD != 0
        ):
            raise DataIntegrityError(
                "Offline protection boundary violated"
            )

        symbol = _symbol(symbol)

        request = build_history_request(
            symbol, start, end, now
        )

        start = _utc(start)
        end = _utc(end)
        now = _utc(now)

        # Canonical in-memory snapshot of response pages.
        source_bytes = json.dumps(
            list(pages),
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")

        snapshot = json.loads(source_bytes)

        # Reuse accepted O5-A normalization and validation.
        result = normalize_history_pages(
            symbol,
            snapshot,
            start=start,
            end=end,
            now=now,
        )

        # Reject incorrect source chronology before relying
        # on the normalized, sorted DataFrame.
        previous = None

        for _, payload in snapshot:
            for bar in payload["bars"].get(symbol, []):
                timestamp = _utc(bar["t"])

                if previous is not None and timestamp <= previous:
                    raise DataIntegrityError(
                        "Nonmonotonic source chronology"
                    )

                local = timestamp.astimezone(NY)

                if local.time() != datetime.min.time():
                    raise DataIntegrityError(
                        "Unexpected daily bar timestamp"
                    )

                previous = timestamp

        first_day = start.astimezone(NY).date()
        last_day = end.astimezone(NY).date()

        calendar = xcals.get_calendar(
            "XNYS",
            start=first_day - timedelta(days=7),
            end=last_day + timedelta(days=7),
        )

        expected = set()

        for label in calendar.sessions_in_range(
            pd.Timestamp(first_day),
            pd.Timestamp(last_day),
        ):
            day = pd.Timestamp(label).date()

            bar_timestamp = datetime.combine(
                day,
                datetime.min.time(),
                tzinfo=NY,
            ).astimezone(timezone.utc)

            if not start <= bar_timestamp <= end:
                continue

            close = _utc(
                pd.Timestamp(
                    calendar.session_close(label)
                ).to_pydatetime()
            )

            available_at = close + timedelta(
                minutes=SAFETY_DELAY_MINUTES
            )

            if available_at > now:
                raise DataIntegrityError(
                    f"Session not yet available: {day}"
                )

            expected.add(day)

        if not expected:
            raise DataIntegrityError(
                "No completed expected exchange sessions"
            )

        actual = set(result["Date"].dt.date)

        unexpected = sorted(actual - expected)
        missing = sorted(expected - actual)

        if unexpected:
            raise DataIntegrityError(
                f"Unexpected exchange sessions: {unexpected}"
            )

        if missing:
            raise DataIntegrityError(
                f"Missing exchange sessions: {missing}"
            )

        request_bytes = json.dumps(
            request,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")

        result.attrs.update({
            "exchange_sessions_validated": True,
            "data_integrity_validated": True,
            "calendar": "XNYS",
            "calendar_version": xcals.__version__,
            "expected_sessions": len(expected),
            "observed_sessions": len(actual),
            "missing_sessions": (),
            "source_sha256": hashlib.sha256(
                source_bytes
            ).hexdigest(),
            "request_sha256": hashlib.sha256(
                request_bytes
            ).hexdigest(),
            "request_parameters": request,
            "validated_at_utc": now.isoformat(),
            "source_kind": "synthetic_offline",
            "source_authenticated": False,
            "corporate_actions_validated": False,
            "operationally_approved": False,
        })

        return result

    except DataIntegrityError:
        raise

    except Exception as exc:
        raise DataIntegrityError(
            f"Data integrity validation failed: {exc}"
        ) from exc

# Actual-format acquisition preparation. The transport and persistence locks
# above remain unchanged; every response is supplied by the caller in memory.
_RESEARCH_BARS_URL = "https://data.alpaca.markets/v2/stocks/bars"
_RESEARCH_ACTIONS_URL = "https://data.alpaca.markets/v1/corporate-actions"
_RESEARCH_BATCH_SIZE = 100


def _acquisition_guard(fixture_mode):
    if (fixture_mode is not True or NETWORK_ENABLED is not False
            or PERSISTENT_COLLECTION_ENABLED is not False or MONTHLY_BUDGET_USD != 0):
        raise PermissionError("Offline acquisition preparation only")


def build_research_batch_requests(symbols, *, start, end, request_at, signal_session,
                                  fixture_mode=False):
    """Build GET-only plans for raw bars and unfiltered corporate actions."""
    from datetime import date

    _acquisition_guard(fixture_mode)
    symbols = list(symbols)
    if (not 1 <= len(symbols) <= _RESEARCH_BATCH_SIZE
            or symbols != sorted(set(symbols))
            or any(_symbol(symbol) != symbol for symbol in symbols)):
        raise ValueError("Canonical unique sorted acquisition batch required")
    if type(signal_session) is not date or _utc(end).astimezone(NY).date() != signal_session:
        raise ValueError("Acquisition session mismatch")
    bars = build_history_request(symbols[0], start, end, request_at)
    bars.update(symbols=",".join(symbols), asof="-", sort="asc", currency="USD")
    # No types filter: unsupported and incomplete events must remain visible.
    # This request window is NOT proof of ex-date or publication completeness.
    actions = {
        "symbols": bars["symbols"],
        "start": _utc(start).astimezone(NY).date().isoformat(),
        "end": signal_session.isoformat(),
        "data_quality": "all", "region": "us", "limit": 1000, "sort": "asc",
    }
    return [
        {"kind": "bars", "method": "GET", "url": _RESEARCH_BARS_URL, "params": bars},
        {"kind": "actions", "method": "GET", "url": _RESEARCH_ACTIONS_URL, "params": actions},
    ]


def _raw_acquisition_json(body):
    import json

    def unique(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("Duplicate JSON field")
            result[key] = value
        return result

    def invalid(value):
        raise ValueError("Nonfinite source JSON")

    if type(body) is not bytes or not 0 < len(body) <= 32 * 1024 * 1024:
        raise ValueError("Bounded original response bytes required")
    return json.loads(body.decode("utf-8"), object_pairs_hook=unique, parse_constant=invalid)


def _action_candidate(category, row, symbols, signal_session):
    from app.research_corporate_actions import canonical_date, decimal_value

    # All rows are retained by page/category/index even if they cannot be
    # normalized. Do not construct a verified CorporateAction from this API.
    item = {
        "symbol": row.get("symbol") if type(row) is dict else None,
        "event_id": row.get("id") if type(row) is dict else None,
        "category": category, "candidate": None,
        "issue": None, "provider_publication_time_verified": False,
    }
    try:
        if type(row) is not dict or item["symbol"] not in symbols:
            raise ValueError("UNRESOLVED_ACTION_SYMBOL")
        if type(item["event_id"]) is not str or not item["event_id"].strip():
            raise ValueError("MISSING_ACTION_ID")
        if category not in ("cash_dividends", "forward_splits", "reverse_splits"):
            raise ValueError("UNSUPPORTED_ACTION_CATEGORY")
        ex = canonical_date(row["ex_date"])
        payment = None
        if category == "cash_dividends":
            value = decimal_value(row["rate"])
            payment = canonical_date(row["payable_date"])
            if payment < ex or row.get("foreign") or row.get("currency") not in (None, "", "USD"):
                raise ValueError("UNSUPPORTED_DIVIDEND")
            if not row.get("cusip"):
                raise ValueError("MISSING_ACTION_IDENTITY")
            kind = "CASH_DIVIDEND"
        else:
            old, new = decimal_value(row["old_rate"]), decimal_value(row["new_rate"])
            if min(old, new) <= 0:
                raise ValueError("INVALID_SPLIT_RATIO")
            value = new / old
            if category == "forward_splits":
                if value <= 1 or not row.get("cusip"):
                    raise ValueError("INVALID_FORWARD_SPLIT")
            elif value >= 1 or not row.get("old_cusip") or not row.get("new_cusip"):
                raise ValueError("INVALID_REVERSE_SPLIT")
            kind = "STOCK_SPLIT"
        if value <= 0:
            raise ValueError("NONPOSITIVE_ACTION_VALUE")
        item["candidate"] = {
            "kind": kind, "effective_date": ex.isoformat(), "value": str(value),
            "payment_date": payment.isoformat() if payment else None,
            "future_effective": ex > signal_session, "verified": False,
        }
    except (KeyError, ValueError, TypeError, ArithmeticError) as exc:
        item["issue"] = str(exc)
    return item


def validate_research_batch_pages(spec, pages, *, earliest_request_at, decision_at,
                                  fixture_mode=False):
    """Validate one complete request/page chain and retain original-byte provenance.

    Time fields are supplied local receipt observations, not independent time
    attestations. An empty corporate-action response is never a no-action
    certificate. Missing price sessions remain explicit unresolved results.
    """
    import json
    from collections import Counter
    from datetime import date
    from hashlib import sha256

    _acquisition_guard(fixture_mode)
    kind = spec["kind"]
    expected_url = {"bars": _RESEARCH_BARS_URL, "actions": _RESEARCH_ACTIONS_URL}.get(kind)
    if expected_url is None or spec["url"] != expected_url or spec["method"] != "GET":
        raise ValueError("Unsupported acquisition route")
    params = spec["params"]
    symbols = params["symbols"].split(",")
    if (not symbols or len(symbols) > _RESEARCH_BATCH_SIZE
            or symbols != sorted(set(symbols)) or any(_symbol(s) != s for s in symbols)):
        raise ValueError("Invalid acquisition symbols")
    earliest, decision = _utc(earliest_request_at), _utc(decision_at)
    if type(pages) is not list or not 1 <= len(pages) <= 1000:
        raise ValueError("Bounded response page list required")
    if kind == "bars":
        expected = build_history_request(symbols[0], params["start"], params["end"], earliest)
        expected.update(symbols=",".join(symbols), asof="-", sort="asc", currency="USD")
    else:
        expected = {"symbols": ",".join(symbols), "start": params["start"],
                    "end": params["end"], "data_quality": "all",
                    "region": "us", "limit": 1000, "sort": "asc"}
        from app.research_corporate_actions import canonical_date
        if canonical_date(params["start"]) > canonical_date(params["end"]):
            raise ValueError("Invalid corporate-action request interval")
    if json.dumps(params, sort_keys=True, allow_nan=False) != json.dumps(expected, sort_keys=True):
        raise ValueError("Acquisition request parameters changed")

    previous, token, seen, done = earliest, None, set(), False
    page_manifest, parsed_pages, events = [], [], []
    bar_sources = {s: {} for s in symbols}
    for index, page in enumerate(pages):
        if done or type(page) is not dict or set(page) != {
            "method", "url", "params", "requested_at", "received_at", "http_status", "body"
        }:
            raise ValueError("Invalid acquisition page inventory")
        wanted = dict(params)
        if token is not None:
            wanted["page_token"] = token
        if (page["method"] != "GET" or page["url"] != expected_url
                or json.dumps(page["params"], sort_keys=True, allow_nan=False)
                != json.dumps(wanted, sort_keys=True)):
            raise ValueError("Response request binding mismatch")
        start, receipt = _utc(page["requested_at"]), _utc(page["received_at"])
        if not previous <= start <= receipt <= decision:
            raise ValueError("Acquisition receipt outside decision window or page chronology")
        if type(page["http_status"]) is not int or page["http_status"] != 200:
            raise ValueError("Acquisition HTTP failure")
        payload = _raw_acquisition_json(page["body"])
        if type(payload) is not dict or "next_page_token" not in payload:
            raise ValueError("Missing acquisition pagination metadata")
        following = payload["next_page_token"]
        if following is not None and (type(following) is not str or not following.strip()
                                      or following in seen):
            raise ValueError("Invalid or repeated acquisition page token")
        if following is not None:
            seen.add(following)
        digest = sha256(page["body"]).hexdigest()
        page_manifest.append({
            "index": index, "method": "GET", "url": expected_url, "params": wanted,
            "requested_at": start.isoformat(), "received_at": receipt.isoformat(),
            "http_status": 200, "body_sha256": digest,
            "next_page_token": following,
        })
        if kind == "bars":
            bars = payload.get("bars")
            if type(bars) is not dict or set(bars) - set(symbols):
                raise ValueError("Unexpected bars response symbol")
            for symbol, rows in bars.items():
                if type(rows) is not list:
                    raise ValueError("Invalid bars row inventory")
                for row in rows:
                    if type(row) is not dict or "t" not in row:
                        raise ValueError("Malformed source price timestamp")
                    day = _utc(row["t"]).astimezone(NY).date().isoformat()
                    bar_sources[symbol][day] = (digest, receipt.isoformat())
            parsed_pages.append((token, payload))
        else:
            categories = payload.get("corporate_actions")
            if type(categories) is not dict:
                raise ValueError("Missing corporate-action groups")
            for category, rows in sorted(categories.items()):
                if rows is None:
                    rows = []
                if type(rows) is not list:
                    raise ValueError("Invalid corporate-action row inventory")
                for row_number, row in enumerate(rows):
                    item = _action_candidate(category, row, symbols, date.fromisoformat(params["end"]))
                    item.update(page_index=index, row_index=row_number, source_sha256=digest,
                                first_observed_in_this_acquisition_at=receipt.isoformat())
                    events.append(item)
        previous, token, done = receipt, following, following is None
    if not done:
        raise ValueError("Incomplete acquisition pagination")
    result = {"kind": kind, "symbols": symbols, "page_manifest": page_manifest,
              "pagination_complete": True, "provider_authenticity_verified": False,
              "independent_receipt_time_verified": False}
    if kind == "bars":
        by_symbol = {}
        for symbol in symbols:
            single_pages = [(request_token, {"bars": {symbol: payload["bars"].get(symbol, [])},
                            "next_page_token": payload["next_page_token"]})
                            for request_token, payload in parsed_pages]
            try:
                frame = normalize_validated_history_pages(symbol, single_pages, start=params["start"],
                                                            end=params["end"], now=decision)
                rows = []
                for row in frame.itertuples(index=False):
                    session = row.Date.date().isoformat()
                    digest, receipt = bar_sources[symbol][session]
                    rows.append({"session": session, "raw_open": row.Open, "raw_high": row.High,
                                 "raw_low": row.Low, "raw_close": row.Close, "volume": row.Volume,
                                 "source_sha256": digest, "received_at": receipt})
                by_symbol[symbol] = {"status": "RAW_HISTORY_VALIDATED", "rows": rows}
            except DataIntegrityError as exc:
                by_symbol[symbol] = {"status": "UNRESOLVED_RAW_HISTORY", "rows": [],
                                     "reason": str(exc)}
        result["by_symbol"] = by_symbol
    else:
        ids = Counter(item["event_id"] for item in events if type(item["event_id"]) is str)
        for item in events:
            if type(item["event_id"]) is str and ids[item["event_id"]] > 1:
                item["issue"] = "DUPLICATE_ACTION_ID"
                item["candidate"] = None
        result.update(events=events, returned_event_count=len(events),
                      unresolved_event_count=sum(item["issue"] is not None for item in events),
                      corporate_action_completeness_verified=False,
                      no_actions_certified=False, publication_time_verified=False)
    return result
