"""O7-A offline synthetic adjustment-factor provenance.

No network, persistence, model training or operational execution.
"""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, localcontext
from math import isfinite

from app.research_corporate_actions import (
    CorporateAction,
    canonical_date,
    decimal_value,
    validate_identifier,
)


def _aware(value):
    return (
        isinstance(value, datetime)
        and value.tzinfo is not None
        and value.utcoffset() is not None
    )


def _digest(value):
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(c in "0123456789abcdef" for c in value)
    )


@dataclass(frozen=True)
class ActionEvidence:
    security_id: str
    action: CorporateAction
    available_at: datetime
    source_fingerprint: str


@dataclass(frozen=True)
class ActionCoverage:
    security_id: str
    start_session: date
    end_session: date
    available_at: datetime
    source_fingerprint: str
    complete: bool = False


@dataclass(frozen=True)
class AdjustmentResult:
    security_id: str
    session: date
    raw_close: Decimal
    adjusted_close: Decimal
    factor: Decimal
    event_ids: tuple
    source_fingerprints: tuple


def validate_adjustments(
    *,
    security_id,
    observations,
    actions,
    coverage,
    completed_sessions,
    signal_session,
    decision_at,
    fixture_mode=False,
):
    """Validate backward adjustments as of one decision.

    Completeness and source fingerprints are caller-supplied
    synthetic assertions, not independent provider verification.
    """

    if fixture_mode is not True:
        raise ValueError("Synthetic fixture mode required")

    validate_identifier(security_id)

    if type(signal_session) is not date:
        raise ValueError("Invalid signal session")

    if not _aware(decision_at):
        raise ValueError("Timezone-aware decision required")

    sessions = tuple(completed_sessions)

    if (
        not sessions
        or any(type(s) is not date for s in sessions)
        or sessions != tuple(sorted(set(sessions)))
        or sessions[-1] != signal_session
    ):
        raise ValueError("Invalid completed-session calendar")

    if (
        not isinstance(coverage, ActionCoverage)
        or coverage.security_id != security_id
        or coverage.complete is not True
        or coverage.start_session > sessions[0]
        or coverage.end_session != signal_session
        or not _aware(coverage.available_at)
        or coverage.available_at > decision_at
        or not _digest(coverage.source_fingerprint)
    ):
        raise ValueError("Missing or invalid action coverage")

    rows = {}

    for row in observations:
        if (
            row.security_id != security_id
            or row.session not in sessions
            or row.session in rows
            or not _aware(row.available_at)
            or row.available_at > decision_at
            or not _digest(row.source_fingerprint)
        ):
            raise ValueError("Invalid observation provenance")

        raw = decimal_value(row.raw_close)
        adjusted = decimal_value(row.adjusted_close)

        if raw <= 0 or adjusted <= 0:
            raise ValueError("Invalid observation price")

        rows[row.session] = row

    if set(rows) != set(sessions):
        raise ValueError("Incomplete observation history")

    seen_ids = set()
    effective_actions = {}

    for evidence in actions:
        if (
            not isinstance(evidence, ActionEvidence)
            or evidence.security_id != security_id
            or not isinstance(evidence.action, CorporateAction)
            or not _aware(evidence.available_at)
            or not _digest(evidence.source_fingerprint)
        ):
            raise ValueError("Invalid action provenance")

        action = evidence.action

        if action.event_id in seen_ids:
            raise ValueError("Duplicate action identity")

        seen_ids.add(action.event_id)

        effective = canonical_date(action.effective_date)

        # Future-effective events never adjust an earlier snapshot.
        if effective > signal_session:
            continue

        if effective < sessions[0]:
            continue

        if evidence.available_at > decision_at:
            raise ValueError("Action unavailable at decision")

        if evidence.available_at > coverage.available_at:
            raise ValueError("Action newer than coverage evidence")

        if effective not in rows:
            raise ValueError("Action outside exchange sessions")

        effective_actions.setdefault(effective, []).append(evidence)

    factors = {}

    with localcontext() as context:
        context.prec = 50

        for effective, events in sorted(effective_actions.items()):
            index = sessions.index(effective)

            # An event on the first session does not adjust any
            # earlier observation inside this supplied window.
            if index == 0:
                continue

            kinds = {e.action.kind for e in events}

            if len(kinds) != 1:
                raise ValueError("Ambiguous same-session action basis")

            if kinds == {"STOCK_SPLIT"}:
                if len(events) != 1:
                    raise ValueError("Ambiguous same-session splits")

                factor = Decimal("1") / events[0].action.value

            elif kinds == {"CASH_DIVIDEND"}:
                previous_close = decimal_value(
                    rows[sessions[index - 1]].raw_close
                )

                total_dividend = sum(
                    (e.action.value for e in events),
                    Decimal("0"),
                )

                factor = (
                    previous_close - total_dividend
                ) / previous_close

            else:
                raise ValueError("Unsupported adjustment action")

            if not factor.is_finite() or factor <= 0:
                raise ValueError("Invalid adjustment factor")

            factors[effective] = (
                factor,
                tuple(sorted(
                    events,
                    key=lambda e: e.action.event_id,
                )),
            )

        results = []

        for session in sessions:
            row = rows[session]
            raw = decimal_value(row.raw_close)
            supplied = decimal_value(row.adjusted_close)

            factor = Decimal("1")
            event_ids = []
            fingerprints = [
                row.source_fingerprint,
                coverage.source_fingerprint,
            ]

            for effective, (event_factor, events) in sorted(
                factors.items()
            ):
                if session < effective:
                    factor *= event_factor

                    for event in events:
                        event_ids.append(event.action.event_id)
                        fingerprints.append(
                            event.source_fingerprint
                        )

            expected = raw * factor

            if (
                not expected.is_finite()
                or expected <= 0
                or not isfinite(float(expected))
            ):
                raise ValueError("Invalid reconstructed price")

            # Numerical comparison tolerance only.
            # This is not a strategy or trading threshold.
            tolerance = max(
                Decimal("0.00000001"),
                abs(expected) * Decimal("0.00000001"),
            )

            if abs(expected - supplied) > tolerance:
                raise ValueError(
                    f"Adjusted price mismatch: {session}"
                )

            results.append(
                AdjustmentResult(
                    security_id=security_id,
                    session=session,
                    raw_close=raw,
                    adjusted_close=expected,
                    factor=factor,
                    event_ids=tuple(event_ids),
                    source_fingerprints=tuple(
                        sorted(set(fingerprints))
                    ),
                )
            )

    return tuple(results)
