from dataclasses import replace
from datetime import date, datetime, timedelta, timezone

import pytest

from app.research_universe import (
    SecurityEvidence,
    SessionEvidence,
    evaluate_security,
    build_research_universe,
)


UTC = timezone.utc
HASH = "a" * 64

# Synthetic session sequence.
# Actual exchange calendar integration remains external.
SESSIONS = tuple(
    date(2026, 1, 1) + timedelta(days=i)
    for i in range(50)
)

AS_OF = SESSIONS[-1]

DECISION_AT = datetime(
    AS_OF.year, AS_OF.month, AS_OF.day,
    23, 0, tzinfo=UTC,
)

EXCHANGES = {"NYSE", "NASDAQ"}


def security(**changes):
    baseline = SecurityEvidence(
        security_id="SYNTHETIC-001",
        ticker="TESTA",
        security_type="COMMON_STOCK",
        exchange="NYSE",
        sector="Technology",
        listing_date=SESSIONS[0],
        delisting_date=None,
        membership_date=AS_OF,
        available_at=DECISION_AT,
        source_fingerprint=HASH,
        membership_verified=True,
        identity_verified=True,
        sector_verified=True,
        corporate_actions_verified=True,
    )
    return replace(baseline, **changes)


def observations(**changes):
    return [
        replace(
            SessionEvidence(
                security_id="SYNTHETIC-001",
                session=session,
                available_at=datetime(
                    session.year,
                    session.month,
                    session.day,
                    22, 0, tzinfo=UTC,
                ),
                raw_close=10.0,
                adjusted_close=10.0,
                volume=100_000,
                source_fingerprint=HASH,
            ),
            **changes,
        )
        for session in SESSIONS
    ]


def evaluate(sec=None, rows=None, sessions=SESSIONS):
    return evaluate_security(
        security() if sec is None else sec,
        observations() if rows is None else rows,
        sessions,
        AS_OF,
        DECISION_AT,
        allowed_exchanges=EXCHANGES,
    )


def test_eligible_security():
    result = evaluate()
    assert result.eligible
    assert result.reasons == ()
    assert result.average_dollar_volume == 1_000_000


def test_exact_price_and_liquidity_boundaries():
    result = evaluate(
        rows=observations(
            raw_close=5.0,
            volume=200_000,
        )
    )
    assert result.eligible


def test_price_below_minimum():
    result = evaluate(
        rows=observations(raw_close=4.99)
    )
    assert not result.eligible
    assert "PRICE_BELOW_MINIMUM" in result.reasons


def test_liquidity_below_minimum():
    result = evaluate(
        rows=observations(volume=99_999)
    )
    assert not result.eligible
    assert "LIQUIDITY_BELOW_MINIMUM" in result.reasons


def test_raw_price_used_for_dollar_volume():
    result = evaluate(
        rows=observations(adjusted_close=100.0)
    )
    assert result.average_dollar_volume == 1_000_000


@pytest.mark.parametrize(
    "changes,reason",
    [
        (
            {"security_type": "ETF"},
            "UNSUPPORTED_SECURITY_TYPE",
        ),
        (
            {"security_type": "WARRANT"},
            "UNSUPPORTED_SECURITY_TYPE",
        ),
        (
            {"exchange": "OTC"},
            "EXCHANGE_NOT_ALLOWED",
        ),
        (
            {"test_issue": True},
            "TEST_ISSUE",
        ),
        (
            {"listing_date": AS_OF + timedelta(days=1)},
            "NOT_YET_LISTED",
        ),
        (
            {"delisting_date": AS_OF},
            "DELISTED",
        ),
        (
            {"membership_date": AS_OF - timedelta(days=1)},
            "NONCONTEMPORANEOUS_MEMBERSHIP",
        ),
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
            {"available_at": DECISION_AT + timedelta(seconds=1)},
            "SECURITY_EVIDENCE_NOT_AVAILABLE",
        ),
        (
            {"source_fingerprint": ""},
            "INVALID_SECURITY_PROVENANCE",
        ),
    ],
)
def test_security_exclusions(changes, reason):
    result = evaluate(sec=security(**changes))
    assert not result.eligible
    assert reason in result.reasons


def test_future_delisting_does_not_exclude():
    result = evaluate(
        sec=security(
            delisting_date=AS_OF + timedelta(days=1)
        )
    )
    assert result.eligible


def test_missing_session():
    rows = observations()
    del rows[10]
    result = evaluate(rows=rows)
    assert not result.eligible
    assert "MISSING_REQUIRED_SESSIONS" in result.reasons


def test_insufficient_warmup():
    result = evaluate(
        rows=observations()[1:],
        sessions=SESSIONS[1:],
    )
    assert not result.eligible
    assert "INSUFFICIENT_WARMUP" in result.reasons


def test_future_observation():
    rows = observations()
    rows.append(
        replace(
            rows[-1],
            session=AS_OF + timedelta(days=1),
        )
    )
    result = evaluate(rows=rows)
    assert not result.eligible
    assert "FUTURE_OBSERVATION" in result.reasons


def test_late_observation():
    rows = observations()
    rows[-1] = replace(
        rows[-1],
        available_at=DECISION_AT + timedelta(seconds=1),
    )
    result = evaluate(rows=rows)
    assert not result.eligible
    assert "OBSERVATION_NOT_AVAILABLE" in result.reasons


def test_duplicate_session():
    rows = observations()
    result = evaluate(rows=rows + [rows[-1]])
    assert not result.eligible
    assert "DUPLICATE_SESSION" in result.reasons


def test_identity_mismatch():
    result = evaluate(
        rows=observations(security_id="OTHER")
    )
    assert not result.eligible
    assert "SECURITY_IDENTITY_MISMATCH" in result.reasons


@pytest.mark.parametrize(
    "changes",
    [
        {"raw_close": float("nan")},
        {"adjusted_close": 0},
        {"volume": -1},
        {"volume": float("inf")},
    ],
)
def test_invalid_numeric_evidence(changes):
    result = evaluate(rows=observations(**changes))
    assert not result.eligible
    assert "INVALID_OBSERVATION" in result.reasons


def test_invalid_observation_provenance():
    result = evaluate(
        rows=observations(source_fingerprint="")
    )
    assert not result.eligible
    assert "INVALID_OBSERVATION_PROVENANCE" in result.reasons


def test_no_permanent_ticker_suffix_blacklist():
    assert evaluate(
        sec=security(ticker="SYNTHW")
    ).eligible


def test_explicit_exchange_policy_required():
    with pytest.raises(ValueError):
        evaluate_security(
            security(),
            observations(),
            SESSIONS,
            AS_OF,
            DECISION_AT,
            allowed_exchanges=set(),
        )


def test_deterministic_universe():
    first = security()

    second = security(
        security_id="SYNTHETIC-002",
        ticker="TESTB",
    )

    mapping = {
        first.security_id: observations(),
        second.security_id: observations(
            security_id=second.security_id
        ),
    }

    def build(items):
        return build_research_universe(
            items,
            mapping,
            SESSIONS,
            AS_OF,
            DECISION_AT,
            allowed_exchanges=EXCHANGES,
        )

    assert build([first, second]) == build([second, first])
    assert all(item.eligible for item in build([first, second]))


def test_duplicate_canonical_identity():
    with pytest.raises(ValueError):
        build_research_universe(
            [security(), security(ticker="TESTB")],
            {},
            SESSIONS,
            AS_OF,
            DECISION_AT,
            allowed_exchanges=EXCHANGES,
        )


def test_ambiguous_ticker_mapping():
    with pytest.raises(ValueError):
        build_research_universe(
            [
                security(),
                security(security_id="SYNTHETIC-002"),
            ],
            {},
            SESSIONS,
            AS_OF,
            DECISION_AT,
            allowed_exchanges=EXCHANGES,
        )


def test_missing_observations_fail_closed():
    result = evaluate(rows=[])
    assert not result.eligible
    assert "MISSING_REQUIRED_SESSIONS" in result.reasons


def test_naive_decision_time_rejected():
    with pytest.raises(ValueError):
        evaluate_security(
            security(),
            observations(),
            SESSIONS,
            AS_OF,
            DECISION_AT.replace(tzinfo=None),
            allowed_exchanges=EXCHANGES,
        )
