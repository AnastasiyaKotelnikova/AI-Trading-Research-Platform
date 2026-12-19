"""Regression checks for non-session calendar lookback boundaries."""

from datetime import date, timedelta

import exchange_calendars as xcals
import pytest

from app.research_signal_integration import (
    generate_research_signals,
)

from app.research_prospective_signals import (
    generate_prospective_signals,
    PRICE_BASIS,
    LIQUIDITY_BASIS,
)


@pytest.mark.parametrize(
    "signal_text",
    [
        "2027-01-07",
        "2027-01-08",
        "2027-05-25",
    ],
)
def test_non_session_lookback_boundary(
    signal_text,
):

    signal_session = date.fromisoformat(
        signal_text
    )

    requested_start = (
        signal_session - timedelta(days=180)
    )

    calendar = xcals.get_calendar(
        "XNYS",
        start=requested_start.isoformat(),
        end=(
            signal_session + timedelta(days=30)
        ).isoformat(),
    )

    assert requested_start < (
        calendar.first_session.date()
    )

    decision = calendar.session_close(
        signal_text
    ).to_pydatetime()

    direct = generate_prospective_signals(
        histories={},
        universe={
            "as_of": signal_text,
            "available_at": decision.isoformat(),
            "symbols": [],
        },
        signal_session=signal_text,
        decision_at=decision.isoformat(),
        price_basis=PRICE_BASIS,
        liquidity_basis=LIQUIDITY_BASIS,
        fixture_mode=True,
    )

    integrated = generate_research_signals(
        securities=[],
        observations_by_security={},
        signal_session=signal_session,
        decision_at=decision,
        allowed_exchanges={
            "NYSE",
            "NASDAQ",
        },
        fixture_mode=True,
    )

    assert direct["signal_session"] == signal_text

    assert integrated["signal_session"] == signal_text

    assert direct["candidates"] == []

    assert integrated["candidates"] == []

    assert integrated["declared_universe_count"] == 0

    assert integrated[
        "operational_execution_authorized"
    ] is False


def test_non_session_signal_still_rejected():

    from datetime import datetime, timezone

    with pytest.raises(
        ValueError,
        match="Signal date is not an exchange session",
    ):

        generate_research_signals(
            securities=[],
            observations_by_security={},
            signal_session=date(2027, 1, 9),
            decision_at=datetime(
                2027, 1, 9, 21,
                tzinfo=timezone.utc,
            ),
            allowed_exchanges={
                "NYSE",
                "NASDAQ",
            },
            fixture_mode=True,
        )
