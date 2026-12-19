"""Offline point-in-time research universe eligibility.

Consumes caller-supplied evidence only.
No network, persistence, production execution or trading.
"""

from dataclasses import dataclass
from datetime import date, datetime
from math import isfinite, fsum


MIN_PRICE = 5.0
MIN_DOLLAR_VOLUME = 1_000_000.0
LIQUIDITY_LOOKBACK = 20
MIN_WARMUP = 50


@dataclass(frozen=True)
class SecurityEvidence:
    security_id: str
    ticker: str
    security_type: str
    exchange: str
    sector: str
    listing_date: date
    delisting_date: date | None
    membership_date: date
    available_at: datetime
    source_fingerprint: str
    membership_verified: bool = False
    identity_verified: bool = False
    sector_verified: bool = False
    corporate_actions_verified: bool = False
    test_issue: bool = False


@dataclass(frozen=True)
class SessionEvidence:
    security_id: str
    session: date
    available_at: datetime
    raw_close: float
    adjusted_close: float
    volume: float
    source_fingerprint: str


@dataclass(frozen=True)
class EligibilityDecision:
    security_id: str
    ticker: str
    evaluation_date: date
    eligible: bool
    reasons: tuple[str, ...]
    price: float | None = None
    average_dollar_volume: float | None = None


def _fingerprint_valid(value):
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(c in "0123456789abcdefABCDEF" for c in value)
    )


def _aware(value):
    return (
        isinstance(value, datetime)
        and value.tzinfo is not None
        and value.utcoffset() is not None
    )


def _number(value, positive=False):
    if isinstance(value, bool):
        return False

    if not isinstance(value, (int, float)):
        return False

    return (
        isfinite(value)
        and (value > 0 if positive else value >= 0)
    )


def evaluate_security(
    security,
    observations,
    completed_sessions,
    evaluation_date,
    decision_at,
    *,
    allowed_exchanges,
):
    """Evaluate eligibility without obtaining or storing data.

    completed_sessions must come from the existing exchange
    calendar infrastructure and contain only completed sessions.

    allowed_exchanges must be explicitly supplied by the caller.
    """

    if not _aware(decision_at):
        raise ValueError("Timezone-aware decision time required")

    sessions = tuple(completed_sessions)

    if (
        not sessions
        or sessions != tuple(sorted(set(sessions)))
        or sessions[-1] != evaluation_date
        or any(s > evaluation_date for s in sessions)
    ):
        raise ValueError("Invalid completed-session calendar")

    if not allowed_exchanges:
        raise ValueError("Explicit exchange policy required")

    reasons = []
    price = None
    average_dollar_volume = None

    def reject(reason):
        if reason not in reasons:
            reasons.append(reason)

    if not security.security_id or not security.ticker:
        reject("MISSING_SECURITY_IDENTITY")

    if security.security_type != "COMMON_STOCK":
        reject("UNSUPPORTED_SECURITY_TYPE")

    if security.exchange not in allowed_exchanges:
        reject("EXCHANGE_NOT_ALLOWED")

    if security.test_issue:
        reject("TEST_ISSUE")

    if security.listing_date > evaluation_date:
        reject("NOT_YET_LISTED")

    if security.delisting_date is not None:
        if security.delisting_date <= security.listing_date:
            reject("INVALID_LISTING_INTERVAL")

        if security.delisting_date <= evaluation_date:
            reject("DELISTED")

    if security.membership_date != evaluation_date:
        reject("NONCONTEMPORANEOUS_MEMBERSHIP")

    if not security.membership_verified:
        reject("UNVERIFIED_MEMBERSHIP")

    if not security.identity_verified:
        reject("UNVERIFIED_IDENTITY")

    if not security.sector or not security.sector_verified:
        reject("UNVERIFIED_SECTOR")

    if not security.corporate_actions_verified:
        reject("UNVERIFIED_CORPORATE_ACTIONS")

    if (
        not _aware(security.available_at)
        or security.available_at > decision_at
    ):
        reject("SECURITY_EVIDENCE_NOT_AVAILABLE")

    if not _fingerprint_valid(security.source_fingerprint):
        reject("INVALID_SECURITY_PROVENANCE")

    if len(sessions) < MIN_WARMUP:
        reject("INSUFFICIENT_WARMUP")

    required_sessions = sessions[-MIN_WARMUP:]
    session_set = set(sessions)
    by_session = {}

    for row in observations:

        if row.security_id != security.security_id:
            reject("SECURITY_IDENTITY_MISMATCH")
            continue

        if row.session > evaluation_date:
            reject("FUTURE_OBSERVATION")
            continue

        if row.session not in session_set:
            reject("OFF_SESSION_OBSERVATION")
            continue

        if row.session < security.listing_date:
            reject("PRE_LISTING_OBSERVATION")
            continue

        if row.session in by_session:
            reject("DUPLICATE_SESSION")
            continue

        if (
            not _aware(row.available_at)
            or row.available_at > decision_at
        ):
            reject("OBSERVATION_NOT_AVAILABLE")
            continue

        if not _fingerprint_valid(row.source_fingerprint):
            reject("INVALID_OBSERVATION_PROVENANCE")
            continue

        if not (
            _number(row.raw_close, positive=True)
            and _number(row.adjusted_close, positive=True)
            and _number(row.volume)
        ):
            reject("INVALID_OBSERVATION")
            continue

        by_session[row.session] = row

    if any(s not in by_session for s in required_sessions):
        reject("MISSING_REQUIRED_SESSIONS")

    if evaluation_date in by_session:
        price = float(by_session[evaluation_date].raw_close)

        if price < MIN_PRICE:
            reject("PRICE_BELOW_MINIMUM")

    liquidity_sessions = sessions[-LIQUIDITY_LOOKBACK:]

    if (
        len(liquidity_sessions) == LIQUIDITY_LOOKBACK
        and all(s in by_session for s in liquidity_sessions)
    ):
        dollar_values = [
            by_session[s].raw_close * by_session[s].volume
            for s in liquidity_sessions
        ]

        if not all(isfinite(v) for v in dollar_values):
            reject("INVALID_DOLLAR_VOLUME")
        else:
            try:
                average_dollar_volume = (
                    fsum(dollar_values) / LIQUIDITY_LOOKBACK
                )
            except OverflowError:
                reject("INVALID_DOLLAR_VOLUME")

            if (
                average_dollar_volume is not None
                and average_dollar_volume < MIN_DOLLAR_VOLUME
            ):
                reject("LIQUIDITY_BELOW_MINIMUM")
    else:
        reject("INSUFFICIENT_LIQUIDITY_HISTORY")

    return EligibilityDecision(
        security_id=security.security_id,
        ticker=security.ticker,
        evaluation_date=evaluation_date,
        eligible=not reasons,
        reasons=tuple(sorted(reasons)),
        price=price,
        average_dollar_volume=average_dollar_volume,
    )


def build_research_universe(
    securities,
    observations_by_security,
    completed_sessions,
    evaluation_date,
    decision_at,
    *,
    allowed_exchanges,
):
    """Return deterministic decisions, including exclusions."""

    securities = tuple(securities)
    completed_sessions = tuple(completed_sessions)
    allowed_exchanges = frozenset(allowed_exchanges)

    identities = [s.security_id for s in securities]
    tickers = [s.ticker for s in securities]

    if len(identities) != len(set(identities)):
        raise ValueError("Duplicate canonical security identity")

    if len(tickers) != len(set(tickers)):
        raise ValueError("Ambiguous contemporaneous ticker mapping")

    return tuple(
        evaluate_security(
            security,
            observations_by_security.get(
                security.security_id, ()
            ),
            completed_sessions,
            evaluation_date,
            decision_at,
            allowed_exchanges=allowed_exchanges,
        )
        for security in sorted(
            securities,
            key=lambda s: (s.ticker, s.security_id),
        )
    )
