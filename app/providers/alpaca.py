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
