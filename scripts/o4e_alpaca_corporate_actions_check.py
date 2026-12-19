"""O4-E: Alpaca corporate-action qualification."""

import os
import json
from datetime import date
from decimal import Decimal
from collections import Counter

import requests

URL = "https://data.alpaca.markets/v1/corporate-actions"
SYMBOLS = ("AAPL", "NVDA", "MSFT")
MAX_REQUESTS = 10

key = os.environ.get("APCA_API_KEY_ID")
secret = os.environ.get("APCA_API_SECRET_KEY")

if not key or not secret:
    raise SystemExit("BLOCKED: Alpaca credentials missing.")

headers = {
    "APCA-API-KEY-ID": key,
    "APCA-API-SECRET-KEY": secret,
}

params = {
    "symbols": ",".join(SYMBOLS),
    "types": "cash_dividend,forward_split,reverse_split",
    "start": "2024-01-01",
    "end": "2024-12-31",
    "limit": 100,
}

events = []
seen_tokens = set()
request_count = 0

with requests.Session() as session:
    while True:
        if request_count >= MAX_REQUESTS:
            raise SystemExit("FAIL: Request budget exceeded.")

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

        for category, rows in payload["corporate_actions"].items():
            for row in rows or []:
                events.append((category, row))

        token = payload["next_page_token"]

        if not token:
            break

        if token in seen_tokens:
            raise SystemExit("FAIL: Repeated pagination token.")

        seen_tokens.add(token)
        params["page_token"] = token

counts = Counter()
seen_ids = set()
errors = []
known_nvda_split = False
dividend_symbols = set()

for category, row in events:
    try:
        event_id = row["id"]
        symbol = row["symbol"]
        effective = date.fromisoformat(row["ex_date"])

        if not event_id or event_id in seen_ids:
            raise ValueError("Missing or duplicate event ID")

        seen_ids.add(event_id)

        if symbol not in SYMBOLS:
            raise ValueError("Unexpected symbol")

        if category == "cash_dividends":
            value = Decimal(str(row["rate"]))
            payment = date.fromisoformat(row["payable_date"])

            if payment < effective:
                raise ValueError("Payment precedes ex-date")

            if not row.get("cusip"):
                raise ValueError("Missing CUSIP")

            if row.get("foreign") or row.get("currency") not in (
                None, "", "USD"
            ):
                raise ValueError("Unsupported dividend currency")

            kind = "CASH_DIVIDEND"

        elif category in ("forward_splits", "reverse_splits"):
            old_rate = Decimal(str(row["old_rate"]))
            new_rate = Decimal(str(row["new_rate"]))

            if not all(
                x.is_finite() and x > 0
                for x in (old_rate, new_rate)
            ):
                raise ValueError("Invalid split rates")

            value = new_rate / old_rate

            if category == "forward_splits":
                if value <= 1 or not row.get("cusip"):
                    raise ValueError("Invalid forward split")
            else:
                if value >= 1:
                    raise ValueError("Invalid reverse split")
                if not row.get("old_cusip") or not row.get("new_cusip"):
                    raise ValueError("Missing reverse-split identity")

            kind = "STOCK_SPLIT"

        else:
            raise ValueError("Unsupported event category")

        if not value.is_finite() or value <= 0:
            raise ValueError("Invalid corporate-action value")

        counts[kind] += 1

        if kind == "CASH_DIVIDEND":
            dividend_symbols.add(symbol)

        if (
            symbol == "NVDA"
            and kind == "STOCK_SPLIT"
            and effective.isoformat() == "2024-06-10"
            and value == Decimal("10")
        ):
            known_nvda_split = True

    except Exception as exc:
        errors.append({
            "category": category,
            "symbol": row.get("symbol"),
            "error": str(exc),
        })

passed = (
    not errors
    and known_nvda_split
    and dividend_symbols == set(SYMBOLS)
)

print(json.dumps({
    "phase": "O4-E",
    "api_requests": request_count,
    "pagination_complete": True,
    "events_received": len(events),
    "valid_event_counts": dict(counts),
    "dividend_symbols": sorted(dividend_symbols),
    "nvda_10_for_1_split": (
        "PASS" if known_nvda_split else "FAIL"
    ),
    "validation_errors": errors,
    "production_modified": False,
    "market_data_saved": False,
    "status": "PASS" if passed else "FAIL",
}, indent=2))

raise SystemExit(0 if passed else 1)
