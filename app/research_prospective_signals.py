"""Isolated synthetic prospective momentum signal generation."""

from collections.abc import Mapping
from datetime import date, datetime, timedelta, timezone
from math import isfinite, fsum

import exchange_calendars as xcals

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)


PRICE_BASIS = "POINT_IN_TIME_ADJUSTED_CLOSE"
LIQUIDITY_BASIS = "AS_TRADED_CLOSE_TIMES_SHARE_VOLUME"

WARMUP_SESSIONS = 50
MOMENTUM_SESSIONS = 20
LIQUIDITY_SESSIONS = 20
MINIMUM_PRICE = 5.0
MINIMUM_DOLLAR_VOLUME = 1_000_000.0


def _day(value):
    if type(value) is not str:
        raise ValueError("Session must be an ISO date")

    try:
        result = date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError("Invalid session date") from exc

    if result.isoformat() != value:
        raise ValueError("Noncanonical session date")

    return result


def _timestamp(value):
    if type(value) is not str:
        raise ValueError("Timestamp must be a string")

    try:
        result = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )
    except ValueError as exc:
        raise ValueError("Invalid timestamp") from exc

    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError("Timezone required")

    return result.astimezone(timezone.utc)


def _symbol(value):
    if (
        type(value) is not str
        or not value
        or value != value.strip()
        or value != value.upper()
        or any(char.isspace() for char in value)
    ):
        raise ValueError("Noncanonical symbol")

    return value


def _number(value, *, positive=False):
    if type(value) not in (int, float):
        raise ValueError("Invalid numeric value")

    try:
        result = float(value)
    except (OverflowError, ValueError) as exc:
        raise ValueError("Invalid numeric value") from exc

    if not isfinite(result):
        raise ValueError("Nonfinite numeric value")

    if positive and result <= 0:
        raise ValueError("Positive value required")

    if not positive and result < 0:
        raise ValueError("Negative value")

    return result


def _fields(value, required):
    if not isinstance(value, Mapping):
        raise ValueError("Mapping required")

    if set(value) != set(required):
        raise ValueError("Unexpected or missing fields")

    return value


def _flags():
    return {
        **{
            field: False
            for field in AUTHORIZATION_FIELDS
        },
        "authorization_gates": {
            gate: False for gate in "ABCDEFG"
        },
        "execution_authorized": False,
    }


def generate_prospective_signals(
    *,
    histories,
    universe,
    signal_session,
    decision_at,
    price_basis,
    liquidity_basis,
    fixture_mode=False,
):
    """Generate evidence-compatible synthetic research candidates."""

    if fixture_mode is not True:
        raise ValueError("Synthetic fixture mode required")

    if price_basis != PRICE_BASIS:
        raise ValueError("Unsupported signal price basis")

    if liquidity_basis != LIQUIDITY_BASIS:
        raise ValueError("Unsupported liquidity basis")

    session = _day(signal_session)
    decision = _timestamp(decision_at)

    calendar = xcals.get_calendar(
        "XNYS",
        start=(session - timedelta(days=180)).isoformat(),
        end=(session + timedelta(days=30)).isoformat(),
    )

    if not calendar.is_session(signal_session):
        raise ValueError("Signal date is not an exchange session")

    close = calendar.session_close(
        signal_session
    ).to_pydatetime()

    next_session = calendar.next_session(signal_session)

    next_open = calendar.session_open(
        next_session
    ).to_pydatetime()

    if not close <= decision < next_open:
        raise ValueError("Decision outside completed-session window")

    available_sessions = calendar.sessions_in_range(
        max(
            session - timedelta(days=180),
            calendar.first_session.date(),
        ).isoformat(),
        signal_session,
    )

    required_sessions = [
        item.date().isoformat()
        for item in available_sessions[-WARMUP_SESSIONS:]
    ]

    if len(required_sessions) != WARMUP_SESSIONS:
        raise ValueError("Insufficient exchange calendar history")

    required_set = set(required_sessions)

    _fields(
        universe,
        ("as_of", "available_at", "symbols"),
    )

    if _day(universe["as_of"]) != session:
        raise ValueError("Universe date mismatch")

    universe_available = _timestamp(
        universe["available_at"]
    )

    if universe_available > decision:
        raise ValueError("Universe unavailable at decision")

    if type(universe["symbols"]) is not list:
        raise ValueError("Universe symbols must be a list")

    symbols = [
        _symbol(item)
        for item in universe["symbols"]
    ]

    if len(symbols) != len(set(symbols)):
        raise ValueError("Duplicate universe symbol")

    if not isinstance(histories, Mapping):
        raise ValueError("Histories must be a mapping")

    for symbol in histories:
        _symbol(symbol)

    if set(histories) - set(symbols):
        raise ValueError("History outside declared universe")

    assessments = []
    eligible = []
    normalized_inputs = {}

    for symbol in sorted(symbols):

        assessment = {
            "symbol": symbol,
            "eligible": False,
            "reason": None,
        }

        rows = histories.get(symbol, [])

        if type(rows) is not list:
            raise ValueError("History must be a list")

        indexed = {}

        for row in rows:

            if not isinstance(row, Mapping):
                raise ValueError("History row must be a mapping")

            if "session" not in row:
                raise ValueError("Missing history session")

            row_day = _day(row["session"])

            # Future rows cannot contribute to this decision.
            if row_day > session:
                continue

            row_session = row_day.isoformat()

            # Older rows outside the required window are unused.
            if row_session not in required_set:
                continue

            _fields(
                row,
                (
                    "session",
                    "adjusted_close",
                    "raw_close",
                    "volume",
                    "available_at",
                ),
            )

            if row_session in indexed:
                raise ValueError("Duplicate price session")

            timestamp = _timestamp(row["available_at"])

            row_close = calendar.session_close(
                row_session
            ).to_pydatetime()

            if timestamp < row_close:
                raise ValueError("Daily bar available before close")

            adjusted = _number(
                row["adjusted_close"],
                positive=True,
            )

            raw = _number(
                row["raw_close"],
                positive=True,
            )

            volume = _number(row["volume"])

            dollar_volume = raw * volume

            if not isfinite(dollar_volume):
                raise ValueError("Dollar volume overflow")

            indexed[row_session] = {
                "session": row_session,
                "adjusted_close": adjusted,
                "raw_close": raw,
                "volume": volume,
                "available_at": timestamp.isoformat(),
            }

        normalized_inputs[symbol] = [
            indexed[item]
            for item in required_sessions
            if item in indexed
        ]

        if set(indexed) != required_set:
            assessment["reason"] = "INCOMPLETE_SESSION_HISTORY"
            assessments.append(assessment)
            continue

        ordered = [
            indexed[item]
            for item in required_sessions
        ]

        if any(
            _timestamp(row["available_at"]) > decision
            for row in ordered
        ):
            assessment["reason"] = "DATA_NOT_AVAILABLE_AT_DECISION"
            assessments.append(assessment)
            continue

        adjusted = [
            row["adjusted_close"]
            for row in ordered
        ]

        latest = adjusted[-1]

        momentum = (
            latest / adjusted[-MOMENTUM_SESSIONS - 1]
            - 1.0
        )

        sma20 = fsum(
            value / 20.0
            for value in adjusted[-20:]
        )

        sma50 = fsum(
            value / 50.0
            for value in adjusted[-50:]
        )

        average_dollar_volume = fsum(
            row["raw_close"] * row["volume"] / LIQUIDITY_SESSIONS
            for row in ordered[-LIQUIDITY_SESSIONS:]
        )

        if not all(
            isfinite(value)
            for value in (
                momentum,
                sma20,
                sma50,
                average_dollar_volume,
            )
        ):
            raise ValueError("Nonfinite calculated indicator")

        raw_price = ordered[-1]["raw_close"]

        assessment.update({
            "momentum_20": momentum,
            "sma20": sma20,
            "sma50": sma50,
            "adjusted_close": latest,
            "raw_close": raw_price,
            "average_dollar_volume_20": average_dollar_volume,
        })

        if raw_price < MINIMUM_PRICE:
            assessment["reason"] = "PRICE_BELOW_MINIMUM"

        elif average_dollar_volume < MINIMUM_DOLLAR_VOLUME:
            assessment["reason"] = "INSUFFICIENT_LIQUIDITY"

        elif momentum <= 0:
            assessment["reason"] = "NONPOSITIVE_MOMENTUM"

        elif not latest > sma20 > sma50:
            assessment["reason"] = "TREND_NOT_CONFIRMED"

        else:
            assessment["eligible"] = True
            assessment["reason"] = "STRATEGY_ELIGIBLE"
            eligible.append(assessment)

        assessments.append(assessment)

    ranked = sorted(
        eligible,
        key=lambda item: (
            -item["momentum_20"],
            item["symbol"],
        ),
    )

    candidates = [
        {
            "symbol": item["symbol"],
            "rank": index,
            "score": item["momentum_20"],
            "approved": True,
        }
        for index, item in enumerate(ranked, start=1)
    ]

    configuration = {
        "momentum_sessions": MOMENTUM_SESSIONS,
        "liquidity_sessions": LIQUIDITY_SESSIONS,
        "warmup_sessions": WARMUP_SESSIONS,
        "minimum_price": MINIMUM_PRICE,
        "minimum_average_dollar_volume": MINIMUM_DOLLAR_VOLUME,
        "price_basis": PRICE_BASIS,
        "liquidity_basis": LIQUIDITY_BASIS,
        "trend_rule": "ADJUSTED_CLOSE_GT_SMA20_GT_SMA50",
        "ranking_rule": "MOMENTUM_DESC_SYMBOL_ASC",
    }

    input_payload = {
        "signal_session": signal_session,
        "decision_at": decision.isoformat(),
        "universe": {
            "as_of": signal_session,
            "available_at": universe_available.isoformat(),
            "symbols": sorted(symbols),
        },
        "required_sessions": required_sessions,
        "histories": normalized_inputs,
        "configuration": configuration,
    }

    return {
        "status": "SYNTHETIC_SIGNALS_GENERATED",
        "signal_session": signal_session,
        "decision_at": decision.isoformat(),
        "earliest_entry_session": next_session.date().isoformat(),
        "configuration": configuration,
        "configuration_fingerprint": protocol_fingerprint(
            configuration
        ),
        "input_fingerprint": protocol_fingerprint(input_payload),
        "candidate_fingerprint": protocol_fingerprint(candidates),
        "candidates": candidates,
        "assessments": assessments,
        "universe_count": len(symbols),
        "eligible_count": len(candidates),
        "excluded_count": len(symbols) - len(candidates),
        "research_only": True,
        "fixture_mode": True,
        "evidence_scope": "SYNTHETIC_FIXTURE_ONLY",
        "limitations": [
            "DECLARED_UNIVERSE_NOT_INDEPENDENTLY_VERIFIED",
            "PRICE_ADJUSTMENTS_NOT_INDEPENDENTLY_VERIFIED",
            "AVAILABILITY_TIMESTAMPS_NOT_INDEPENDENTLY_VERIFIED",
            "PROVIDER_PERMISSION_NOT_ESTABLISHED",
            "CONFIGURATION_NOT_OPERATIONALLY_APPROVED",
            "NO_ECONOMIC_ACCEPTANCE",
            "CANDIDATE_APPROVAL_MEANS_FIXTURE_ELIGIBILITY_ONLY",
        ],
        **_flags(),
    }
