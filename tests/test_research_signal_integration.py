"""O5-D synthetic integration acceptance."""

from dataclasses import replace
from datetime import date, timedelta

import exchange_calendars as xcals
import pytest

from app.research_universe import (
    SecurityEvidence,
    SessionEvidence,
)

from app.research_signal_integration import (
    generate_research_signals,
)

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
)


HASH = "a" * 64
AS_OF = date(2027, 1, 4)

CALENDAR = xcals.get_calendar(
    "XNYS",
    start="2026-07-01",
    end="2027-02-01",
)

SESSIONS = tuple(
    item.date()
    for item in CALENDAR.sessions_in_range(
        "2026-09-01",
        AS_OF.isoformat(),
    )[-50:]
)

DECISION = (
    CALENDAR.session_close(AS_OF.isoformat())
    .to_pydatetime()
    + timedelta(hours=1)
)


def security(
    ticker="AAA",
    identity="SYNTHETIC-001",
    **changes,
):
    return replace(
        SecurityEvidence(
            security_id=identity,
            ticker=ticker,
            security_type="COMMON_STOCK",
            exchange="NYSE",
            sector="Technology",
            listing_date=SESSIONS[0],
            delisting_date=None,
            membership_date=AS_OF,
            available_at=DECISION,
            source_fingerprint=HASH,
            membership_verified=True,
            identity_verified=True,
            sector_verified=True,
            corporate_actions_verified=True,
        ),
        **changes,
    )


def history(
    identity="SYNTHETIC-001",
    slope=1.0,
    base=20.0,
    **changes,
):
    return [
        replace(
            SessionEvidence(
                security_id=identity,
                session=session,
                available_at=(
                    CALENDAR.session_close(
                        session.isoformat()
                    ).to_pydatetime()
                    + timedelta(minutes=15)
                ),
                raw_close=base + index * slope,
                adjusted_close=base + index * slope,
                volume=100_000,
                source_fingerprint=HASH,
            ),
            **changes,
        )
        for index, session in enumerate(SESSIONS)
    ]


def run(securities=None, observations=None, **changes):
    arguments = {
        "securities": (
            [security()]
            if securities is None else securities
        ),
        "observations_by_security": (
            {"SYNTHETIC-001": history()}
            if observations is None else observations
        ),
        "signal_session": AS_OF,
        "decision_at": DECISION,
        "allowed_exchanges": {"NYSE", "NASDAQ"},
        "fixture_mode": True,
    }

    arguments.update(changes)

    return generate_research_signals(**arguments)


def test_eligible_universe_generates_signal():
    result = run()

    assert result["universe_eligible_count"] == 1
    assert result["eligible_count"] == 1

    candidate = result["candidates"][0]

    assert candidate["symbol"] == "AAA"
    assert candidate["rank"] == 1
    assert candidate["score"] == pytest.approx(
        69 / 49 - 1
    )


def test_existing_indicator_integration():
    result = run()
    assessment = result["assessments"][0]

    assert assessment["sma20"] == pytest.approx(59.5)
    assert assessment["sma50"] == pytest.approx(44.5)

    assert assessment[
        "average_dollar_volume_20"
    ] == pytest.approx(5_950_000)


@pytest.mark.parametrize(
    "changes,reason",
    [
        (
            {"membership_verified": False},
            "UNVERIFIED_MEMBERSHIP",
        ),
        (
            {"identity_verified": False},
            "UNVERIFIED_IDENTITY",
        ),
        (
            {"sector_verified": False},
            "UNVERIFIED_SECTOR",
        ),
        (
            {"corporate_actions_verified": False},
            "UNVERIFIED_CORPORATE_ACTIONS",
        ),
        (
            {"security_type": "ETF"},
            "UNSUPPORTED_SECURITY_TYPE",
        ),
        (
            {"source_fingerprint": ""},
            "INVALID_SECURITY_PROVENANCE",
        ),
        (
            {"delisting_date": AS_OF},
            "DELISTED",
        ),
        (
            {"membership_date": SESSIONS[-2]},
            "NONCONTEMPORANEOUS_MEMBERSHIP",
        ),
    ],
)
def test_universe_exclusions_block_signals(
    changes, reason
):
    result = run(
        securities=[security(**changes)]
    )

    assert result["candidates"] == []
    assert result["universe_excluded_count"] == 1

    assert reason in result[
        "universe_decisions"
    ][0]["reasons"]


@pytest.mark.parametrize(
    "changes,reason",
    [
        (
            {"raw_close": 4.99},
            "PRICE_BELOW_MINIMUM",
        ),
        (
            {"volume": 1},
            "LIQUIDITY_BELOW_MINIMUM",
        ),
        (
            {"source_fingerprint": ""},
            "INVALID_OBSERVATION_PROVENANCE",
        ),
        (
            {"adjusted_close": 0},
            "INVALID_OBSERVATION",
        ),
        (
            {
                "available_at":
                    DECISION + timedelta(seconds=1)
            },
            "OBSERVATION_NOT_AVAILABLE",
        ),
    ],
)
def test_invalid_observations_block_signals(
    changes, reason
):
    result = run(
        observations={
            "SYNTHETIC-001": history(**changes)
        }
    )

    assert result["candidates"] == []

    assert reason in result[
        "universe_decisions"
    ][0]["reasons"]


def test_exact_eligibility_boundaries():
    result = run(
        observations={
            "SYNTHETIC-001": history(
                raw_close=5.0,
                volume=200_000,
            )
        }
    )

    assert result["universe_eligible_count"] == 1
    assert result["eligible_count"] == 1


def test_missing_required_session():
    rows = history()
    rows.pop(10)

    result = run(
        observations={"SYNTHETIC-001": rows}
    )

    assert result["candidates"] == []

    assert "MISSING_REQUIRED_SESSIONS" in result[
        "universe_decisions"
    ][0]["reasons"]


def test_future_observation_fails_closed():
    rows = history()

    rows.append(
        replace(
            rows[-1],
            session=date(2027, 1, 5),
        )
    )

    result = run(
        observations={"SYNTHETIC-001": rows}
    )

    assert result["candidates"] == []

    assert "FUTURE_OBSERVATION" in result[
        "universe_decisions"
    ][0]["reasons"]


def test_duplicate_observation_fails_closed():
    rows = history()
    rows.append(rows[-1])

    result = run(
        observations={"SYNTHETIC-001": rows}
    )

    assert result["candidates"] == []


def test_identity_mismatch_fails_closed():
    result = run(
        observations={
            "SYNTHETIC-001": history(identity="OTHER")
        }
    )

    assert result["candidates"] == []


@pytest.mark.parametrize("slope", [0.0, -0.1])
def test_eligible_universe_nonpositive_momentum(slope):
    result = run(
        observations={
            "SYNTHETIC-001": history(slope=slope)
        }
    )

    assert result["universe_eligible_count"] == 1
    assert result["eligible_count"] == 0

    assert result["assessments"][0]["reason"] == (
        "NONPOSITIVE_MOMENTUM"
    )


def test_trend_confirmation_required():
    rows = history()

    rows = [
        replace(
            row,
            adjusted_close=(
                100.0 if index < 29
                else 20.0 + index - 29
            ),
        )
        for index, row in enumerate(rows)
    ]

    result = run(
        observations={"SYNTHETIC-001": rows}
    )

    assert result["universe_eligible_count"] == 1
    assert result["eligible_count"] == 0

    assert result["assessments"][0]["reason"] == (
        "TREND_NOT_CONFIRMED"
    )


def test_ranking_and_excluded_security():
    securities = [
        security(),
        security("BBB", "SYNTHETIC-002"),
        security(
            "CCC",
            "SYNTHETIC-003",
            membership_verified=False,
        ),
    ]

    observations = {
        "SYNTHETIC-001": history(),
        "SYNTHETIC-002": history(
            "SYNTHETIC-002",
            slope=2.0,
        ),
        "SYNTHETIC-003": history(
            "SYNTHETIC-003",
            slope=100.0,
        ),
    }

    result = run(securities, observations)

    assert [
        item["symbol"]
        for item in result["candidates"]
    ] == ["BBB", "AAA"]

    assert [
        item["rank"]
        for item in result["candidates"]
    ] == [1, 2]

    assert result["universe_excluded_count"] == 1


def test_tie_break_and_order_invariance():
    securities = [
        security(),
        security("BBB", "SYNTHETIC-002"),
    ]

    observations = {
        "SYNTHETIC-001": history(),
        "SYNTHETIC-002": history("SYNTHETIC-002"),
    }

    original = run(securities, observations)

    reordered = run(
        list(reversed(securities)),
        {
            key: list(reversed(rows))
            for key, rows in reversed(
                list(observations.items())
            )
        },
    )

    assert original == reordered

    assert [
        item["symbol"]
        for item in original["candidates"]
    ] == ["AAA", "BBB"]


def test_canonical_identity_preserved():
    result = run()

    assert result["eligible_security_identity"]["AAA"] == {
        "security_id": "SYNTHETIC-001",
        "sector": "Technology",
    }


def test_source_provenance_fingerprint():
    original = run()

    rows = history()
    rows[0] = replace(
        rows[0],
        source_fingerprint="b" * 64,
    )

    updated = run(
        observations={"SYNTHETIC-001": rows}
    )

    assert original["candidates"] == updated["candidates"]

    assert original["universe_fingerprint"] != (
        updated["universe_fingerprint"]
    )

    assert original["integration_fingerprint"] != (
        updated["integration_fingerprint"]
    )


def test_reproducibility():
    assert run() == run()


def test_no_fixture_authorization():
    with pytest.raises(ValueError):
        run(fixture_mode=False)


def test_before_session_close_rejected():
    close = CALENDAR.session_close(
        AS_OF.isoformat()
    ).to_pydatetime()

    with pytest.raises(ValueError):
        run(
            decision_at=close - timedelta(seconds=1)
        )


def test_next_open_boundary_rejected():
    next_session = CALENDAR.next_session(
        AS_OF.isoformat()
    )

    opening = CALENDAR.session_open(
        next_session
    ).to_pydatetime()

    with pytest.raises(ValueError):
        run(decision_at=opening)


def test_preclose_bar_rejected():
    rows = history()

    close = CALENDAR.session_close(
        AS_OF.isoformat()
    ).to_pydatetime()

    rows[-1] = replace(
        rows[-1],
        available_at=close - timedelta(seconds=1),
    )

    with pytest.raises(ValueError):
        run(
            observations={"SYNTHETIC-001": rows}
        )


def test_naive_decision_rejected():
    with pytest.raises(ValueError):
        run(
            decision_at=DECISION.replace(tzinfo=None)
        )


def test_next_session_contract():
    assert run()["earliest_entry_session"] == "2027-01-05"


def test_empty_universe():
    result = run(securities=[], observations={})

    assert result["candidates"] == []
    assert result["declared_universe_count"] == 0


def test_unknown_security_observations_rejected():
    with pytest.raises(ValueError):
        run(
            observations={"UNKNOWN": history()}
        )


def test_duplicate_security_identity_rejected():
    with pytest.raises(ValueError):
        run(
            securities=[
                security(),
                security(ticker="BBB"),
            ]
        )


def test_candidate_contract_preserved():
    candidate = run()["candidates"][0]

    assert set(candidate) == {
        "symbol",
        "rank",
        "score",
        "approved",
    }


def test_input_isolation():
    securities = [security()]
    observations = {"SYNTHETIC-001": history()}

    original = tuple(observations["SYNTHETIC-001"])

    result = run(securities, observations)
    result["candidates"][0]["score"] = 999

    assert tuple(
        observations["SYNTHETIC-001"]
    ) == original

    assert run(
        securities, observations
    )["candidates"][0]["score"] != 999


def test_authorization_safeguards():
    result = run()

    for field in AUTHORIZATION_FIELDS:
        assert result[field] is False

    assert all(
        value is False
        for value in result["authorization_gates"].values()
    )

    assert result["execution_authorized"] is False
    assert result["operational_execution_authorized"] is False
    assert result["persistent_collection_authorized"] is False
    assert result["research_only"] is True
    assert result["fixture_mode"] is True

    assert result["integration_scope"] == (
        "SYNTHETIC_FIXTURE_ONLY"
    )


def test_explicit_exchange_policy_required():
    with pytest.raises(ValueError):
        run(allowed_exchanges=set())
