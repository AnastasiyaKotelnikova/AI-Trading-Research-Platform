"""O5-E: targeted synthetic execution acceptance."""

from copy import deepcopy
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

from app.research_prospective_evidence import (
    append_evidence_record,
)

from app.research_prospective_execution import (
    prepare_execution_inputs,
)

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)

from app.research_execution_integration import (
    simulate_research_execution,
)

from app.research_trade_execution import Bar

from tests import (
    test_research_prospective_execution as prior,
)


HASH = "a" * 64


@pytest.fixture
def scenario():

    accepted = prior.ProspectiveExecutionAcceptance()
    accepted.setUp()

    snapshot = accepted.snapshot

    record = deepcopy(
        accepted.fixture.record()
    )

    session = date.fromisoformat(record["session"])

    calendar = xcals.get_calendar(
        "XNYS",
        start=(session - timedelta(days=180)).isoformat(),
        end=(session + timedelta(days=30)).isoformat(),
    )

    sessions = [
        item.date()
        for item in calendar.sessions_in_range(
            (session - timedelta(days=180)).isoformat(),
            session.isoformat(),
        )[-50:]
    ]

    decision = calendar.session_close(
        session.isoformat()
    ).to_pydatetime()

    security = SecurityEvidence(
        security_id="SYNTHETIC-001",
        ticker="A",
        security_type="COMMON_STOCK",
        exchange="NYSE",
        sector="Technology",
        listing_date=sessions[0],
        delisting_date=None,
        membership_date=session,
        available_at=decision,
        source_fingerprint=HASH,
        membership_verified=True,
        identity_verified=True,
        sector_verified=True,
        corporate_actions_verified=True,
    )

    history = [
        SessionEvidence(
            security_id="SYNTHETIC-001",
            session=day,
            available_at=calendar.session_close(
                day.isoformat()
            ).to_pydatetime(),
            raw_close=20.0 + index,
            adjusted_close=20.0 + index,
            volume=100_000,
            source_fingerprint=HASH,
        )
        for index, day in enumerate(sessions)
    ]

    request = {
        "securities": [security],
        "observations_by_security": {
            "SYNTHETIC-001": history,
        },
        "signal_session": session,
        "decision_at": decision,
        "allowed_exchanges": {"NYSE", "NASDAQ"},
    }

    signals = generate_research_signals(
        **request,
        fixture_mode=True,
    )

    assert len(signals["candidates"]) == 1

    record["candidates"] = deepcopy(
        signals["candidates"]
    )

    records = append_evidence_record(
        snapshot,
        [],
        record,
        fixture_mode=True,
    )

    arguments = {
        "snapshot": snapshot,
        "records": records,
        "expected_snapshot_fingerprint":
            snapshot["snapshot_fingerprint"],
        "expected_head_fingerprint":
            records[-1]["record_fingerprint"],
        "signal_requests": {
            session.isoformat(): request,
        },
        "price_basis": "AS_TRADED_UNADJUSTED",
        "fixture_mode": True,
    }

    prepared = prepare_execution_inputs(
        snapshot=snapshot,
        records=records,
        expected_snapshot_fingerprint=
            arguments["expected_snapshot_fingerprint"],
        expected_head_fingerprint=
            arguments["expected_head_fingerprint"],
        candidate_sectors={"A": "TECHNOLOGY"},
        fixture_mode=True,
    )

    execution_sessions = prepared["execution_sessions"]

    arguments["bars"] = {
        ("A", day): Bar(
            day, 100, 100, 100, 100
        )
        for day in execution_sessions
    }

    arguments["bars"][
        ("A", execution_sessions[0])
    ] = Bar(
        execution_sessions[0],
        69, 69, 69, 69,
    )

    return arguments, prepared


def test_complete_execution(scenario):

    arguments, prepared = scenario

    result = simulate_research_execution(
        **arguments
    )

    assert result["status"] == (
        "SYNTHETIC_EXECUTION_COMPLETE"
    )

    engine = result["engine_result"]

    assert engine["capital_protection_enabled"]
    assert len(engine["completed"]) == 1

    trade = engine["completed"][0]

    assert trade["entry_date"] == (
        prepared["execution_sessions"][1]
    )

    assert trade["original_shares"] > 0
    assert trade["total_cost"] > 0

    assert engine["net_profit"] < 0


@pytest.mark.parametrize(
    "outcome",
    [
        "STOP",
        "TARGET",
        "AMBIGUOUS_STOP_FIRST",
        "STOP_GAP",
        "TARGET_GAP",
        "TIME_EXIT",
    ],
)
def test_exit_behavior(scenario, outcome):

    arguments, prepared = scenario

    sessions = prepared["execution_sessions"]
    config = prepared["config"]

    stop = 100 * (
        1 - config.stop_pct / 100
    )

    target = 100 * (
        1 + config.target_pct / 100
    )

    if outcome == "STOP":

        day = sessions[1]

        arguments["bars"][("A", day)] = Bar(
            day, 100, 100, stop * 0.99, 100
        )

    elif outcome == "TARGET":

        day = sessions[1]

        arguments["bars"][("A", day)] = Bar(
            day, 100, target * 1.01, 100, 100
        )

    elif outcome == "AMBIGUOUS_STOP_FIRST":

        day = sessions[1]

        arguments["bars"][("A", day)] = Bar(
            day, 100, target * 1.01,
            stop * 0.99, 100
        )

    elif outcome == "STOP_GAP":

        day = sessions[2]
        price = stop * 0.98

        arguments["bars"][("A", day)] = Bar(
            day, price, price, price, price
        )

    elif outcome == "TARGET_GAP":

        day = sessions[2]
        price = target * 1.02

        arguments["bars"][("A", day)] = Bar(
            day, price, price, price, price
        )

    result = simulate_research_execution(
        **arguments
    )

    assert result["synthetic_execution_complete"]

    trade = result["engine_result"]["completed"][0]

    assert trade["outcome"] == outcome


def test_missing_entry_bar(scenario):

    arguments, prepared = scenario

    del arguments["bars"][
        ("A", prepared["execution_sessions"][1])
    ]

    result = simulate_research_execution(
        **arguments
    )

    assert not result["engine_result"]["completed"]
    assert result["engine_result"]["rejected"]


def test_missing_active_position_bar(scenario):

    arguments, prepared = scenario

    del arguments["bars"][
        ("A", prepared["execution_sessions"][2])
    ]

    result = simulate_research_execution(
        **arguments
    )

    assert result["status"] == (
        "SYNTHETIC_EXECUTION_BLOCKED"
    )

    assert not result["synthetic_execution_complete"]


def test_capital_limit_preserved(scenario):

    arguments, prepared = scenario

    result = simulate_research_execution(
        **arguments
    )

    trade = result["engine_result"]["completed"][0]

    config = prepared["config"]

    assert (
        trade["original_shares"] * 100
        <= config.starting_capital
        * config.allocation_pct / 100
    )


def test_fixture_mode_required(scenario):

    arguments, _ = scenario

    arguments["fixture_mode"] = False

    with pytest.raises(ValueError):
        simulate_research_execution(**arguments)


def test_wrong_anchor_rejected(scenario):

    arguments, _ = scenario

    arguments["expected_head_fingerprint"] = (
        "b" * 64
    )

    with pytest.raises(ValueError):
        simulate_research_execution(**arguments)


def test_missing_signal_evidence(scenario):

    arguments, _ = scenario

    arguments["signal_requests"] = {}

    with pytest.raises(ValueError):
        simulate_research_execution(**arguments)


def test_anchored_candidate_mismatch(scenario):

    arguments, _ = scenario

    accepted = prior.ProspectiveExecutionAcceptance()
    accepted.setUp()

    record = deepcopy(accepted.fixture.record())

    record["candidates"] = deepcopy(
        arguments["records"][0]["payload"]["candidates"]
    )

    record["candidates"][0]["score"] += 0.001

    records = append_evidence_record(
        arguments["snapshot"],
        [],
        record,
        fixture_mode=True,
    )

    arguments["records"] = records

    arguments["expected_head_fingerprint"] = (
        records[-1]["record_fingerprint"]
    )

    with pytest.raises(
        ValueError,
        match="Captured candidates",
    ):
        simulate_research_execution(**arguments)


def test_adjusted_execution_prices_rejected(scenario):

    arguments, _ = scenario

    arguments["price_basis"] = (
        "POINT_IN_TIME_ADJUSTED_CLOSE"
    )

    with pytest.raises(ValueError):
        simulate_research_execution(**arguments)


def test_unknown_bar_symbol_rejected(scenario):

    arguments, prepared = scenario

    day = prepared["execution_sessions"][1]

    arguments["bars"][("UNKNOWN", day)] = Bar(
        day, 100, 100, 100, 100
    )

    with pytest.raises(ValueError):
        simulate_research_execution(**arguments)


def test_deterministic_result(scenario):

    arguments, _ = scenario

    first = simulate_research_execution(**arguments)
    second = simulate_research_execution(**arguments)

    assert first == second

    unsigned = dict(first)

    expected = unsigned.pop("result_fingerprint")

    assert protocol_fingerprint(unsigned) == expected


def test_execution_bar_fingerprint(scenario):

    arguments, prepared = scenario

    first = simulate_research_execution(**arguments)

    day = prepared["execution_sessions"][1]

    arguments["bars"][("A", day)] = Bar(
        day, 100, 101, 99, 100
    )

    second = simulate_research_execution(**arguments)

    assert first["input_fingerprint"] != (
        second["input_fingerprint"]
    )


def test_signal_provenance_fingerprint(scenario):

    arguments, _ = scenario

    first = simulate_research_execution(**arguments)

    request = next(
        iter(arguments["signal_requests"].values())
    )

    history = request[
        "observations_by_security"
    ]["SYNTHETIC-001"]

    history[0] = replace(
        history[0],
        source_fingerprint="b" * 64,
    )

    second = simulate_research_execution(**arguments)

    assert first["input_fingerprint"] != (
        second["input_fingerprint"]
    )


def test_input_isolation(scenario):

    arguments, _ = scenario

    before = deepcopy(arguments)

    simulate_research_execution(**arguments)

    assert arguments == before


def test_closed_authorization_gates(scenario):

    arguments, _ = scenario

    result = simulate_research_execution(**arguments)

    for field in AUTHORIZATION_FIELDS:
        assert result[field] is False

    assert all(
        value is False
        for value in result["authorization_gates"].values()
    )

    assert result["research_only"] is True
    assert result["fixture_mode"] is True

    assert result["execution_authorized"] is False

    assert result[
        "operational_execution_authorized"
    ] is False

    assert result[
        "persistent_collection_authorized"
    ] is False

    assert result[
        "historical_backtest_executed"
    ] is False

    assert result["evaluation_complete"] is False
