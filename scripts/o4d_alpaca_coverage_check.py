"""O4-D: Isolated Alpaca historical coverage qualification."""

import json
import math
import os
from datetime import date
from zoneinfo import ZoneInfo
from datetime import datetime

import exchange_calendars as xcals
import requests

URL = "https://data.alpaca.markets/v2/stocks/bars"
SYMBOLS = ("AAPL", "MSFT", "SPY")
START = "2021-07-23"
END = "2026-12-18"
MAX_REQUESTS = 12
MIN_COVERAGE = 0.99
MIN_OBSERVATIONS = 504

key = os.environ.get("APCA_API_KEY_ID")
secret = os.environ.get("APCA_API_SECRET_KEY")

if not key or not secret:
    raise SystemExit("BLOCKED: Alpaca credentials missing.")

headers = {
    "APCA-API-KEY-ID": key,
    "APCA-API-SECRET-KEY": secret,
}

calendar = xcals.get_calendar("XNYS")
expected = {
    session.date()
    for session in calendar.sessions_in_range(START, END)
}

records = {symbol: [] for symbol in SYMBOLS}
seen_tokens = set()
request_count = 0
token = None

params = {
    "symbols": ",".join(SYMBOLS),
    "timeframe": "1Day",
    "start": START + "T00:00:00Z",
    "end": END + "T23:59:59Z",
    "feed": "sip",
    "adjustment": "raw",
    "limit": 1000,
}

with requests.Session() as session:
    while True:
        if request_count >= MAX_REQUESTS:
            raise SystemExit("FAIL: Request budget exceeded.")

        if token:
            params["page_token"] = token

        response = session.get(
            URL,
            headers=headers,
            params=params,
            timeout=30,
            allow_redirects=False,
        )
        request_count += 1

        if response.status_code != 200:
            raise SystemExit(
                f"FAIL: HTTP {response.status_code}"
            )

        payload = response.json()

        for symbol, bars in payload["bars"].items():
            if symbol not in records:
                raise SystemExit("FAIL: Unexpected symbol.")
            records[symbol].extend(bars)

        token = payload.get("next_page_token")

        if not token:
            break

        if token in seen_tokens:
            raise SystemExit("FAIL: Repeated pagination token.")

        seen_tokens.add(token)

report = {}
all_passed = True

for symbol, bars in records.items():
    dates = []
    invalid = 0
    zero_volume = 0

    for bar in bars:
        try:
            timestamp = datetime.fromisoformat(
                bar["t"].replace("Z", "+00:00")
            )
            day = timestamp.astimezone(
                ZoneInfo("America/New_York")
            ).date()

            o, h, l, c, v = (
                float(bar[field])
                for field in ("o", "h", "l", "c", "v")
            )

            valid = (
                all(math.isfinite(x) for x in (o, h, l, c, v))
                and min(o, h, l, c) > 0
                and v >= 0
                and h >= max(o, l, c)
                and l <= min(o, h, c)
            )

            if not valid:
                invalid += 1

            if v == 0:
                zero_volume += 1

            dates.append(day)

        except (ValueError, TypeError, KeyError, OverflowError):
            invalid += 1

    observed = set(dates)
    missing = expected - observed
    unexpected = observed - expected
    duplicates = len(dates) - len(observed)
    coverage = len(observed & expected) / len(expected)

    trailing = (
        sum(day > max(observed) for day in expected)
        if observed else len(expected)
    )

    zero_ratio = zero_volume / len(bars) if bars else 1.0

    passed = (
        len(observed) >= MIN_OBSERVATIONS
        and coverage >= MIN_COVERAGE
        and duplicates == 0
        and invalid == 0
        and not unexpected
        and trailing <= 2
        and zero_ratio <= 0.01
        and dates == sorted(dates)
    )

    all_passed = all_passed and passed

    report[symbol] = {
        "observations": len(bars),
        "expected_sessions": len(expected),
        "coverage_pct": round(coverage * 100, 4),
        "first_date": str(min(observed)) if observed else None,
        "last_date": str(max(observed)) if observed else None,
        "missing_sessions": len(missing),
        "unexpected_sessions": len(unexpected),
        "duplicate_dates": duplicates,
        "invalid_bars": invalid,
        "zero_volume_ratio": round(zero_ratio, 6),
        "trailing_missing_sessions": trailing,
        "status": "PASS" if passed else "FAIL",
    }

print(json.dumps({
    "phase": "O4-D",
    "feed": "sip",
    "adjustment": "raw",
    "start": START,
    "end": END,
    "api_requests": request_count,
    "pagination_complete": True,
    "production_cache_modified": False,
    "results": report,
    "status": "PASS" if all_passed else "FAIL",
}, indent=2))

raise SystemExit(0 if all_passed else 1)
