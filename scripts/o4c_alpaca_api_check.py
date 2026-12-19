"""Read-only O4-C technical qualification check for Alpaca Basic ($0) & Paper API.

- Reads credentials strictly from environment variables (never prints them).
- Performs read-only GET requests only (no orders, no market-data disk writes).
- Tests auth, rate-limit headers, IEX vs. SIP historical bars, and latest quotes.
"""

from datetime import datetime, timedelta, timezone
import json
import os
import sys

import requests

PAPER_BASE_URL = "https://paper-api.alpaca.markets"
DATA_BASE_URL = "https://data.alpaca.markets"
REQUEST_TIMEOUT_SECONDS = 15
TEST_SYMBOLS = ("AAPL", "SPY")


def _iso_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _rate_headers(response: requests.Response) -> dict:
    return {
        "x_ratelimit_limit": response.headers.get("X-RateLimit-Limit"),
        "x_ratelimit_remaining": response.headers.get("X-RateLimit-Remaining"),
        "x_ratelimit_reset": response.headers.get("X-RateLimit-Reset"),
        "date": response.headers.get("Date"),
    }


def _safe_get(
    session: requests.Session,
    url: str,
    headers: dict,
    params: dict | None = None,
) -> dict:
    try:
        response = session.get(
            url,
            headers=headers,
            params=params,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as exc:
        return {
            "ok": False,
            "status_code": None,
            "error": f"{type(exc).__name__}: {exc}",
            "rate_headers": {},
            "payload": None,
        }

    try:
        payload = response.json()
    except ValueError:
        payload = {"raw_text": response.text[:300]}

    return {
        "ok": response.status_code == 200,
        "status_code": response.status_code,
        "rate_headers": _rate_headers(response),
        "payload": payload,
    }


def _summarize_bars(result: dict) -> dict:
    summary = {
        "ok": result["ok"],
        "status_code": result["status_code"],
        "rate_headers": result["rate_headers"],
    }
    payload = result.get("payload")
    if not result["ok"] or not isinstance(payload, dict):
        summary["error_payload"] = payload
        return summary

    bars_by_symbol = payload.get("bars") or {}
    per_symbol = {}
    for symbol in TEST_SYMBOLS:
        rows = bars_by_symbol.get(symbol) or []
        per_symbol[symbol] = {
            "count": len(rows),
            "first_timestamp": rows[0].get("t") if rows else None,
            "last_timestamp": rows[-1].get("t") if rows else None,
            "fields": sorted(rows[0].keys()) if rows else [],
        }

    summary["next_page_token_present"] = payload.get("next_page_token") is not None
    summary["symbols"] = per_symbol
    return summary


def _summarize_quotes(result: dict) -> dict:
    summary = {
        "ok": result["ok"],
        "status_code": result["status_code"],
        "rate_headers": result["rate_headers"],
    }
    payload = result.get("payload")
    if not result["ok"] or not isinstance(payload, dict):
        summary["error_payload"] = payload
        return summary

    quotes = payload.get("quotes") or {}
    summary["symbols"] = {
        symbol: {
            "present": symbol in quotes,
            "timestamp": (quotes.get(symbol) or {}).get("t"),
            "fields": sorted((quotes.get(symbol) or {}).keys()),
        }
        for symbol in TEST_SYMBOLS
    }
    return summary


def main() -> int:
    key_id = os.environ.get("APCA_API_KEY_ID", "").strip()
    secret_key = os.environ.get("APCA_API_SECRET_KEY", "").strip()

    if not key_id or not secret_key:
        print(
            json.dumps(
                {
                    "status": "BLOCKED",
                    "reason": "Missing APCA_API_KEY_ID or APCA_API_SECRET_KEY in environment.",
                },
                indent=2,
            )
        )
        return 1

    headers = {
        "APCA-API-KEY-ID": key_id,
        "APCA-API-SECRET-KEY": secret_key,
        "Accept": "application/json",
    }

    now = datetime.now(timezone.utc)
    start_iso = _iso_utc(now - timedelta(days=21))
    now_iso = _iso_utc(now)
    delayed_iso = _iso_utc(now - timedelta(minutes=20))
    symbols_param = ",".join(TEST_SYMBOLS)

    with requests.Session() as session:
        acct_raw = _safe_get(
            session,
            f"{PAPER_BASE_URL}/v2/account",
            headers=headers,
        )
        acct_payload = acct_raw.get("payload")
        if acct_raw["ok"] and isinstance(acct_payload, dict):
            account_check = {
                "ok": True,
                "status_code": acct_raw["status_code"],
                "rate_headers": acct_raw["rate_headers"],
                "account_status": acct_payload.get("status"),
                "currency": acct_payload.get("currency"),
                "account_blocked": acct_payload.get("account_blocked"),
                "trading_blocked": acct_payload.get("trading_blocked"),
                "pattern_day_trader": acct_payload.get("pattern_day_trader"),
            }
        else:
            account_check = {
                "ok": False,
                "status_code": acct_raw["status_code"],
                "rate_headers": acct_raw["rate_headers"],
                "error_payload": acct_payload if acct_payload is not None else acct_raw.get("error"),
            }

        bars_iex = _summarize_bars(
            _safe_get(
                session,
                f"{DATA_BASE_URL}/v2/stocks/bars",
                headers=headers,
                params={
                    "symbols": symbols_param,
                    "timeframe": "1Day",
                    "start": start_iso,
                    "end": now_iso,
                    "limit": 20,
                    "adjustment": "raw",
                    "feed": "iex",
                },
            )
        )

        bars_sip_now = _summarize_bars(
            _safe_get(
                session,
                f"{DATA_BASE_URL}/v2/stocks/bars",
                headers=headers,
                params={
                    "symbols": symbols_param,
                    "timeframe": "1Day",
                    "start": start_iso,
                    "end": now_iso,
                    "limit": 20,
                    "adjustment": "raw",
                    "feed": "sip",
                },
            )
        )

        bars_sip_delayed = _summarize_bars(
            _safe_get(
                session,
                f"{DATA_BASE_URL}/v2/stocks/bars",
                headers=headers,
                params={
                    "symbols": symbols_param,
                    "timeframe": "1Day",
                    "start": start_iso,
                    "end": delayed_iso,
                    "limit": 20,
                    "adjustment": "raw",
                    "feed": "sip",
                },
            )
        )

        latest_quote_iex = _summarize_quotes(
            _safe_get(
                session,
                f"{DATA_BASE_URL}/v2/stocks/quotes/latest",
                headers=headers,
                params={"symbols": symbols_param, "feed": "iex"},
            )
        )

        latest_quote_sip = _summarize_quotes(
            _safe_get(
                session,
                f"{DATA_BASE_URL}/v2/stocks/quotes/latest",
                headers=headers,
                params={"symbols": symbols_param, "feed": "sip"},
            )
        )

    report = {
        "phase": "O4-C_API_QUALIFICATION",
        "tested_at_utc": now_iso,
        "symbols": list(TEST_SYMBOLS),
        "paper_account_check": account_check,
        "bars_1day_iex_to_now": bars_iex,
        "bars_1day_sip_to_now": bars_sip_now,
        "bars_1day_sip_20m_delayed": bars_sip_delayed,
        "latest_quote_iex": latest_quote_iex,
        "latest_quote_sip": latest_quote_sip,
    }

    print(json.dumps(report, indent=2, sort_keys=True))

    passed = account_check["ok"] and (bars_iex["ok"] or bars_sip_delayed["ok"])
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
