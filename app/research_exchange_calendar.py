"""Authoritative exchange-calendar integration for research.

Uses the locally installed exchange_calendars package.
No network requests, model loading or production integration.
"""

from datetime import date, timedelta

import exchange_calendars as xcals

from app.research_portfolio_scheduler import (
    PortfolioConfig,
    run_portfolio,
)


EXCHANGE = "XNYS"


def canonical_date(value):
    if not isinstance(value, str):
        raise ValueError("Expected ISO date string")

    parsed = date.fromisoformat(value)

    if parsed.isoformat() != value:
        raise ValueError("Noncanonical ISO date")

    return parsed


def get_exchange_sessions(start, end):
    """Return all XNYS sessions within inclusive date bounds."""

    start_date = canonical_date(start)
    end_date = canonical_date(end)

    if start_date > end_date:
        raise ValueError("Start date follows end date")

    calendar = xcals.get_calendar(EXCHANGE)

    first = calendar.first_session.date()
    last = calendar.last_session.date()

    if start_date < first or end_date > last:
        raise ValueError(
            "Requested dates exceed available calendar coverage"
        )

    sessions = calendar.sessions_in_range(
        start,
        end,
    )

    return tuple(
        session.date().isoformat()
        for session in sessions
    )


def validate_exchange_sessions(sessions, start, end):
    """Reject missing, extra, duplicated or unordered sessions."""

    supplied = tuple(sessions)
    expected = get_exchange_sessions(start, end)

    if not expected:
        raise ValueError("No exchange sessions in requested range")

    if supplied != expected:

        missing = sorted(
            set(expected) - set(supplied)
        )

        extra = sorted(
            set(supplied) - set(expected)
        )

        raise ValueError(
            "Exchange calendar mismatch: "
            f"missing={missing}; extra={extra}; "
            "ordering or duplicate mismatch may also exist"
        )

    return expected


def build_execution_sessions(
    signal_start,
    signal_end,
    hold_sessions=5,
):
    """Include every signal session and required future sessions.

    A signal on the final eligible exchange session enters
    on the next session and can remain open for hold_sessions.
    """

    if (
        not isinstance(hold_sessions, int)
        or isinstance(hold_sessions, bool)
        or hold_sessions < 1
    ):
        raise ValueError("Invalid holding period")

    signal_sessions = get_exchange_sessions(
        signal_start,
        signal_end,
    )

    if not signal_sessions:
        raise ValueError("No signal sessions in requested range")

    calendar = xcals.get_calendar(EXCHANGE)

    final_signal = signal_sessions[-1]

    try:
        final_holding = calendar.session_offset(
            final_signal,
            hold_sessions,
        ).date().isoformat()

    except (ValueError, IndexError) as exc:
        raise ValueError(
            "Insufficient exchange-calendar coverage"
        ) from exc

    sessions = get_exchange_sessions(
        signal_sessions[0],
        final_holding,
    )

    if len(sessions) != (
        len(signal_sessions) + hold_sessions
    ):
        raise RuntimeError(
            "Execution calendar extension mismatch"
        )

    return sessions


def run_exchange_portfolio(
    signal_start,
    signal_end,
    candidates,
    bars,
    config=None,
    *,
    corporate_actions=(),
    price_basis=None,
    capital_limits=None,
    candidate_sectors=None,
    approved_candidates=None,
    correlation_config=None,
    correlation_sessions=None,
    correlation_adjusted_closes=None,
    correlation_price_basis=None,
    volatility_config=None,
    volatility_sessions=None,
    volatility_adjusted_closes=None,
    volatility_price_basis=None,
    covariance_config=None,
    covariance_sessions=None,
    covariance_adjusted_closes=None,
    covariance_price_basis=None,
    optimization_config=None,
    optimization_evidence=None,
    optimization_fixture_mode=False,
    multi_strategy_config=None,
    candidate_strategies=None,
    strategy_budget_evidence=None,
    multi_strategy_fixture_mode=False,
):
    """Run the accepted scheduler with verified XNYS sessions."""

    if config is None:
        config = PortfolioConfig()

    if not isinstance(config, PortfolioConfig):
        raise TypeError("Expected PortfolioConfig")

    candidates = tuple(candidates)

    signal_sessions = set(
        get_exchange_sessions(
            signal_start,
            signal_end,
        )
    )

    for candidate in candidates:
        if candidate.signal_date not in signal_sessions:
            raise ValueError(
                "Candidate outside authorized signal sessions"
            )

    sessions = build_execution_sessions(
        signal_start,
        signal_end,
        config.hold_sessions,
    )

    result = run_portfolio(
        sessions,
        candidates,
        bars,
        config,
        corporate_actions=corporate_actions,
        price_basis=price_basis,
        capital_limits=capital_limits,
        candidate_sectors=candidate_sectors,
        approved_candidates=approved_candidates,
        correlation_config=correlation_config,
        correlation_sessions=correlation_sessions,
        correlation_adjusted_closes=correlation_adjusted_closes,
        correlation_price_basis=correlation_price_basis,
        volatility_config=volatility_config,
        volatility_sessions=volatility_sessions,
        volatility_adjusted_closes=volatility_adjusted_closes,
        volatility_price_basis=volatility_price_basis,
        covariance_config=covariance_config,
        covariance_sessions=covariance_sessions,
        covariance_adjusted_closes=covariance_adjusted_closes,
        covariance_price_basis=covariance_price_basis,
        optimization_config=optimization_config,
        optimization_evidence=optimization_evidence,
        optimization_fixture_mode=optimization_fixture_mode,
        multi_strategy_config=multi_strategy_config,
        candidate_strategies=candidate_strategies,
        strategy_budget_evidence=strategy_budget_evidence,
        multi_strategy_fixture_mode=multi_strategy_fixture_mode,
    )

    result["exchange_calendar"] = EXCHANGE
    result["signal_start"] = signal_start
    result["signal_end"] = signal_end
    result["execution_sessions"] = list(sessions)
    result["calendar_verified"] = True

    return result



def get_bounded_exchange_schedule(start, end):
    """Construct explicit local calendar metadata.

    Both boundaries must be exchange sessions.
    This does not establish independent exchange accuracy
    or authorize an operational evaluation schedule.
    """
    start_date = canonical_date(start)
    end_date = canonical_date(end)

    if start_date >= end_date:
        raise ValueError("Invalid bounded schedule range")

    calendar = xcals.get_calendar(
        EXCHANGE,
        start=start,
        end=end,
    )

    sessions = calendar.sessions

    if (
        not len(sessions)
        or sessions[0].date() != start_date
        or sessions[-1].date() != end_date
    ):
        raise ValueError("Boundaries must be exchange sessions")

    def utc_stamp(value):
        return value.tz_convert("UTC").isoformat().replace(
            "+00:00", "Z"
        )

    return tuple(
        {
            "session": session.date().isoformat(),
            "open_at": utc_stamp(calendar.session_open(session)),
            "close_at": utc_stamp(calendar.session_close(session)),
        }
        for session in sessions
    )


def validate_bounded_exchange_schedule(schedule, start, end):
    """Reject altered, incomplete or unordered schedule metadata."""
    if type(schedule) not in (list, tuple):
        raise ValueError("Invalid schedule inventory")

    expected = get_bounded_exchange_schedule(start, end)

    for row in schedule:
        if (
            type(row) is not dict
            or set(row) != {"session", "open_at", "close_at"}
            or any(type(value) is not str for value in row.values())
        ):
            raise ValueError("Invalid schedule fields")

    if tuple(schedule) != expected:
        raise ValueError("Bounded exchange schedule mismatch")

    return expected
