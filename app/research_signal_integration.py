"""O5-D offline point-in-time research signal integration.

Synthetic fixtures only.
No acquisition, persistence, execution, ML or trading.
"""

from dataclasses import asdict
from datetime import date, datetime, timedelta, timezone
from collections.abc import Mapping

import exchange_calendars as xcals

from app.research_universe import (
    build_research_universe,
)

from app.research_prospective_signals import (
    generate_prospective_signals,
    PRICE_BASIS,
    LIQUIDITY_BASIS,
    WARMUP_SESSIONS,
)

from app.research_prospective_protocol import (
    protocol_fingerprint,
)


def _serialize(value):
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc).isoformat()

    if isinstance(value, date):
        return value.isoformat()

    if isinstance(value, dict):
        return {
            key: _serialize(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [_serialize(item) for item in value]

    return value


def generate_research_signals(
    *,
    securities,
    observations_by_security,
    signal_session,
    decision_at,
    allowed_exchanges,
    fixture_mode=False,
):
    """Integrate verified fixture eligibility and existing signals."""

    if fixture_mode is not True:
        raise ValueError("Synthetic fixture mode required")

    if type(signal_session) is not date:
        raise ValueError("Signal session must be a date")

    if (
        not isinstance(decision_at, datetime)
        or decision_at.tzinfo is None
        or decision_at.utcoffset() is None
    ):
        raise ValueError("Timezone-aware decision time required")

    if not isinstance(observations_by_security, Mapping):
        raise ValueError("Observations must be a mapping")

    decision_at = decision_at.astimezone(timezone.utc)

    securities = tuple(securities)
    allowed_exchanges = frozenset(allowed_exchanges)

    if not allowed_exchanges:
        raise ValueError("Explicit exchange policy required")

    identities = {
        security.security_id
        for security in securities
    }

    if set(observations_by_security) - identities:
        raise ValueError("Observations outside declared universe")

    observations = {
        key: tuple(rows)
        for key, rows in observations_by_security.items()
    }

    calendar = xcals.get_calendar(
        "XNYS",
        start=(
            signal_session - timedelta(days=180)
        ).isoformat(),
        end=(
            signal_session + timedelta(days=30)
        ).isoformat(),
    )

    session_text = signal_session.isoformat()

    if not calendar.is_session(session_text):
        raise ValueError("Signal date is not an exchange session")

    close = calendar.session_close(
        session_text
    ).to_pydatetime()

    next_session = calendar.next_session(session_text)

    next_open = calendar.session_open(
        next_session
    ).to_pydatetime()

    if not close <= decision_at < next_open:
        raise ValueError(
            "Decision outside completed-session window"
        )

    completed_sessions = tuple(
        item.date()
        for item in calendar.sessions_in_range(
            max(
                signal_session - timedelta(days=180),
                calendar.first_session.date(),
            ).isoformat(),
            session_text,
        )
    )

    if len(completed_sessions) < WARMUP_SESSIONS:
        raise ValueError("Insufficient exchange calendar history")

    decisions = build_research_universe(
        securities,
        observations,
        completed_sessions,
        signal_session,
        decision_at,
        allowed_exchanges=allowed_exchanges,
    )

    securities_by_id = {
        security.security_id: security
        for security in securities
    }

    histories = {}
    accepted_evidence = []
    accepted_identity = {}

    required_sessions = set(
        completed_sessions[-WARMUP_SESSIONS:]
    )

    for eligibility in decisions:

        if not eligibility.eligible:
            continue

        security = securities_by_id[
            eligibility.security_id
        ]

        rows = sorted(
            observations.get(
                eligibility.security_id, ()
            ),
            key=lambda row: row.session,
        )

        # Validate daily-bar availability against actual close.
        for row in rows:
            row_close = calendar.session_close(
                row.session.isoformat()
            ).to_pydatetime()

            if row.available_at < row_close:
                raise ValueError(
                    "Daily bar available before close"
                )

        signal_rows = [
            row
            for row in rows
            if row.session in required_sessions
        ]

        histories[eligibility.ticker] = [
            {
                "session": row.session.isoformat(),
                "adjusted_close": row.adjusted_close,
                "raw_close": row.raw_close,
                "volume": row.volume,
                "available_at": row.available_at.isoformat(),
            }
            for row in signal_rows
        ]

        accepted_identity[eligibility.ticker] = {
            "security_id": security.security_id,
            "sector": security.sector,
        }

        accepted_evidence.append({
            "security": _serialize(asdict(security)),
            "observations": [
                _serialize(asdict(row))
                for row in rows
            ],
        })

    result = generate_prospective_signals(
        histories=histories,
        universe={
            "as_of": session_text,
            "available_at": decision_at.isoformat(),
            "symbols": sorted(histories),
        },
        signal_session=session_text,
        decision_at=decision_at.isoformat(),
        price_basis=PRICE_BASIS,
        liquidity_basis=LIQUIDITY_BASIS,
        fixture_mode=True,
    )

    universe_decisions = [
        _serialize(asdict(item))
        for item in decisions
    ]

    universe_fingerprint = protocol_fingerprint({
        "signal_session": session_text,
        "decision_at": decision_at.isoformat(),
        "allowed_exchanges": sorted(allowed_exchanges),
        "decisions": universe_decisions,
        "accepted_evidence": accepted_evidence,
    })

    integration_fingerprint = protocol_fingerprint({
        "universe_fingerprint": universe_fingerprint,
        "signal_input_fingerprint":
            result["input_fingerprint"],
        "configuration_fingerprint":
            result["configuration_fingerprint"],
        "candidate_fingerprint":
            result["candidate_fingerprint"],
    })

    return {
        **result,
        "integration_status":
            "SYNTHETIC_UNIVERSE_SIGNALS_GENERATED",
        "declared_universe_count": len(decisions),
        "universe_eligible_count": len(histories),
        "universe_excluded_count":
            len(decisions) - len(histories),
        "universe_decisions": universe_decisions,
        "eligible_security_identity": accepted_identity,
        "universe_fingerprint": universe_fingerprint,
        "integration_fingerprint": integration_fingerprint,
        "integration_scope": "SYNTHETIC_FIXTURE_ONLY",
        "persistent_collection_authorized": False,
        "operational_execution_authorized": False,
    }
