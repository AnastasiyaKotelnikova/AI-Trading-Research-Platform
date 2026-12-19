"""O6-E synthetic anchored execution integration tests."""

from copy import deepcopy
from dataclasses import replace
from datetime import date
from statistics import median

import exchange_calendars as xcals
import pytest

from app.research_bound_execution import (
    EXPECTED_BINDING,
    EXPECTED_SNAPSHOT,
    _candidate_inventory,
    _coverage_inputs,
    _require_anchors,
    _verify_signal_prices,
    run_bound_execution,
)

from app.research_configuration_binding import (
    build_configuration_binding,
)

from app.research_fixed_evaluation import (
    ACTION_STATUS,
    PRICE_BASIS,
)

from app.research_benchmark_sensitivity import (
    fixture_input_fingerprint,
)

from app.research_prospective_capture import (
    initialize_capture_store,
)

from app.research_evidence_integration import (
    capture_research_session,
)

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)

from app.research_trade_execution import Bar

from tests.test_research_execution_integration import (
    scenario,
)


def test_binding_anchor_matches_configuration():

    result = build_configuration_binding(
        fixture_mode=True
    )

    assert result["binding_fingerprint"] == EXPECTED_BINDING

    assert result["snapshot"][
        "snapshot_fingerprint"
    ] == EXPECTED_SNAPSHOT


@pytest.mark.parametrize(
    "index",
    [0, 1, 2, 3],
)
def test_missing_anchor_rejected(index):

    values = [
        EXPECTED_BINDING,
        EXPECTED_SNAPSHOT,
        "a" * 64,
        "b" * 64,
    ]

    values[index] = None

    with pytest.raises(ValueError):
        _require_anchors(*values)


def test_fixture_gate():

    with pytest.raises(PermissionError):

        run_bound_execution(
            capture_path=None,
            expected_binding_fingerprint=None,
            expected_snapshot_fingerprint=None,
            expected_head_fingerprint=None,
            expected_fixture_input_fingerprint=None,
            bars={},
            market_prices={},
            market_actions=(),
            market_action_status=None,
            price_basis=None,
            market_price_basis=None,
            fixture_mode=False,
        )


def test_incomplete_inventory_rejected():

    with pytest.raises(ValueError):

        _coverage_inputs(
            [],
            ("2027-01-04",),
        )


def test_wrong_session_rejected():

    with pytest.raises(ValueError):

        _coverage_inputs(
            [
                {
                    "payload": {
                        "session": "2027-01-05",
                        "status": "CAPTURED",
                    }
                }
            ],
            ("2027-01-04",),
        )


def test_missing_session_preserved():

    captured, missing = _coverage_inputs(
        [
            {
                "payload": {
                    "session": "2027-01-04",
                    "status": "MISSING",
                    "missing_reason": "FIXTURE_GAP",
                }
            }
        ],
        ("2027-01-04",),
    )

    assert captured == ()

    assert missing == {
        "2027-01-04": "FIXTURE_GAP"
    }


def test_unknown_actions_rejected():

    with pytest.raises(ValueError):

        _coverage_inputs(
            [
                {
                    "payload": {
                        "session": "2027-01-04",
                        "status": "CAPTURED",
                        "corporate_action_status": "UNKNOWN",
                    }
                }
            ],
            ("2027-01-04",),
        )


def test_unapproved_candidate_excluded():

    records = [
        {
            "payload": {
                "session": "2027-01-04",
                "status": "CAPTURED",
                "corporate_action_status": (
                    "FIXTURE_NO_ACTIONS_DECLARED"
                ),
                "candidates": [
                    {
                        "symbol": "A",
                        "rank": 1,
                        "approved": False,
                    }
                ],
            }
        }
    ]

    assert _candidate_inventory(records) == ()


def test_duplicate_candidate_rejected():

    candidate = {
        "symbol": "A",
        "rank": 1,
        "approved": True,
    }

    records = [
        {
            "payload": {
                "session": "2027-01-04",
                "status": "CAPTURED",
                "corporate_action_status": (
                    "FIXTURE_NO_ACTIONS_DECLARED"
                ),
                "candidates": [
                    candidate,
                    deepcopy(candidate),
                ],
            }
        }
    ]

    with pytest.raises(ValueError):
        _candidate_inventory(records)


def test_signal_execution_price_mismatch():

    prepared = {
        "session_manifests": [
            {
                "status": "CAPTURED",
                "session": "2027-01-04",
                "common_pool": [
                    {
                        "symbol": "A",
                        "raw_close": 100.0,
                    }
                ],
            }
        ]
    }

    bars = {
        ("A", "2027-01-04"): Bar(
            "2027-01-04",
            101, 101, 101, 101,
        )
    }

    with pytest.raises(
        ValueError,
        match="Signal and execution close mismatch",
    ):

        _verify_signal_prices(
            prepared,
            bars,
        )


def test_execution_input_mutation_rejected():

    sessions = (
        "2027-01-04",
        "2027-01-05",
    )

    market = {
        symbol: {
            session: 100.0
            for session in sessions
        }
        for symbol in ("SPY", "QQQ")
    }

    params = {
        "bars": {},
        "market_prices": market,
        "market_actions": (),
        "market_action_status": ACTION_STATUS,
        "price_basis": PRICE_BASIS,
        "market_price_basis": PRICE_BASIS,
        "fixture_mode": True,
    }

    anchor = fixture_input_fingerprint(
        **params
    )

    market["SPY"][sessions[0]] = 101.0

    with pytest.raises(
        ValueError,
        match="Execution input fingerprint mismatch",
    ):

        run_bound_execution(
            capture_path=None,
            expected_binding_fingerprint=EXPECTED_BINDING,
            expected_snapshot_fingerprint=EXPECTED_SNAPSHOT,
            expected_head_fingerprint="a" * 64,
            expected_fixture_input_fingerprint=anchor,
            **params,
        )


def test_incomplete_persistent_window(
    scenario,
    tmp_path,
):

    binding = build_configuration_binding(
        fixture_mode=True
    )

    snapshot = binding["snapshot"]

    path = tmp_path / "partial.synthetic.sqlite3"

    initialize_capture_store(
        path=path,
        snapshot=snapshot,
        expected_snapshot_fingerprint=EXPECTED_SNAPSHOT,
        fixture_mode=True,
    )

    arguments, _ = scenario

    request = deepcopy(
        next(iter(
            arguments["signal_requests"].values()
        ))
    )

    stored = capture_research_session(
        path=path,
        request=request,
        corporate_action_status=(
            "FIXTURE_NO_ACTIONS_DECLARED"
        ),
        expected_snapshot_fingerprint=EXPECTED_SNAPSHOT,
        expected_head_fingerprint=None,
        fixture_mode=True,
    )

    sessions = snapshot["payload"]["evaluation_sessions"]

    params = {
        "bars": {},
        "market_prices": {
            symbol: {
                session: 100.0
                for session in sessions
            }
            for symbol in ("SPY", "QQQ")
        },
        "market_actions": (),
        "market_action_status": ACTION_STATUS,
        "price_basis": PRICE_BASIS,
        "market_price_basis": PRICE_BASIS,
        "fixture_mode": True,
    }

    with pytest.raises(
        ValueError,
        match="Complete 120-session inventory required",
    ):

        run_bound_execution(
            capture_path=path,
            expected_binding_fingerprint=EXPECTED_BINDING,
            expected_snapshot_fingerprint=EXPECTED_SNAPSHOT,
            expected_head_fingerprint=stored[
                "head_fingerprint"
            ],
            expected_fixture_input_fingerprint=(
                fixture_input_fingerprint(**params)
            ),
            **params,
        )


def test_complete_bound_execution(
    scenario,
    tmp_path,
):

    binding = build_configuration_binding(
        fixture_mode=True
    )

    snapshot = binding["snapshot"]

    sessions = snapshot["payload"]["evaluation_sessions"]

    path = tmp_path / "complete.synthetic.sqlite3"

    initialize_capture_store(
        path=path,
        snapshot=snapshot,
        expected_snapshot_fingerprint=EXPECTED_SNAPSHOT,
        fixture_mode=True,
    )

    arguments, _ = scenario

    template = deepcopy(
        next(iter(
            arguments["signal_requests"].values()
        ))
    )

    security = template["securities"][0]

    original = template["observations_by_security"][
        security.security_id
    ][0]

    calendar = xcals.get_calendar("XNYS")

    start = calendar.session_offset(
        sessions[0], -50
    ).date().isoformat()

    dates = [
        item.date()
        for item in calendar.sessions_in_range(
            start,
            sessions[-1],
        )
    ]

    closes = {
        day: calendar.session_close(
            day.isoformat()
        ).to_pydatetime()
        for day in dates
    }

    synthetic = {
        "A": {},
        "B": {},
    }

    for index, day in enumerate(dates):

        synthetic["A"][day] = round(
            50.0 + index * 0.10,
            2,
        )

        synthetic["B"][day] = 75.0

    head = None
    bars = {}

    for index, session in enumerate(
        sessions,
        start=1,
    ):

        day = date.fromisoformat(session)

        end = dates.index(day) + 1

        history_days = dates[end - 50:end]

        securities = []
        histories = {}

        for symbol, sector in (
            ("A", "Technology"),
            ("B", "Healthcare"),
        ):

            identity = (
                "SYNTHETIC-001"
                if symbol == "A"
                else "SYNTHETIC-002"
            )

            securities.append(
                replace(
                    security,
                    security_id=identity,
                    ticker=symbol,
                    sector=sector,
                    listing_date=dates[0],
                    membership_date=day,
                    available_at=closes[day],
                )
            )

            histories[identity] = [
                replace(
                    original,
                    security_id=identity,
                    session=history_day,
                    available_at=closes[history_day],
                    raw_close=synthetic[symbol][history_day],
                    adjusted_close=synthetic[symbol][history_day],
                    volume=(
                        200000
                        if symbol == "A"
                        else 300000
                    ),
                )
                for history_day in history_days
            ]

            price = synthetic[symbol][day]

            bars[(symbol, session)] = Bar(
                session,
                price,
                price,
                price,
                price,
            )

        request = {
            "securities": securities,
            "observations_by_security": histories,
            "signal_session": day,
            "decision_at": closes[day],
            "allowed_exchanges": {
                "NYSE",
                "NASDAQ",
            },
        }

        stored = capture_research_session(
            path=path,
            request=request,
            corporate_action_status=(
                "FIXTURE_NO_ACTIONS_DECLARED"
            ),
            expected_snapshot_fingerprint=EXPECTED_SNAPSHOT,
            expected_head_fingerprint=head,
            fixture_mode=True,
        )

        head = stored["head_fingerprint"]

        if index % 20 == 0:

            print(
                f"Synthetic evidence: {index}/120",
                flush=True,
            )

    params = {
        "bars": bars,
        "market_prices": {
            "SPY": {
                session: round(
                    100.0 + index * 0.05,
                    2,
                )
                for index, session in enumerate(sessions)
            },
            "QQQ": {
                session: round(
                    100.0 + index * 0.08,
                    2,
                )
                for index, session in enumerate(sessions)
            },
        },
        "market_actions": (),
        "market_action_status": ACTION_STATUS,
        "price_basis": PRICE_BASIS,
        "market_price_basis": PRICE_BASIS,
        "fixture_mode": True,
    }

    input_anchor = fixture_input_fingerprint(
        **params
    )

    print(
        "Starting anchored comparison and sensitivity",
        flush=True,
    )

    result = run_bound_execution(
        capture_path=path,
        expected_binding_fingerprint=EXPECTED_BINDING,
        expected_snapshot_fingerprint=EXPECTED_SNAPSHOT,
        expected_head_fingerprint=head,
        expected_fixture_input_fingerprint=input_anchor,
        **params,
    )

    assert result["synthetic_execution_complete"] is True

    assert result["primary_scenario"] == "10"

    assert result["coverage_requirements_met"] is True

    assert result["manifest"][
        "post_evaluation_tail_sessions"
    ] == 0

    assert result["manifest"][
        "verified_signal_prices"
    ] == 240

    assert result["manifest"][
        "execution_sessions"
    ] == list(sessions)

    assert set(result["scenarios"]) == {
        "5", "10", "25", "50"
    }

    for bps, item in result["scenarios"].items():

        assert item["slippage_bps_per_side"] == int(
            bps
        )

        assert set(item["portfolio_returns_pct"]) == {
            "MOMENTUM",
            "LIQUIDITY_RANKING",
            "RANDOM_SELECTION",
            "SPY",
            "QQQ",
            "CASH",
        }

        for curve in item["equity_curves"].values():

            assert len(curve) == 120

            assert [
                row["Date"]
                for row in curve
            ] == list(sessions)

        for engine in item["executions"].values():

            assert engine["status"] == "COMPLETE"

            assert engine["open_positions"] == {}

            assert engine["fixed_evaluation_boundary"] is True

            assert engine["capital_protection_enabled"] is True

            assert all(
                trade["entry_date"] < sessions[-1]
                for trade in engine["completed"]
            )

            assert all(
                trade["exit_date"] == sessions[-1]
                for trade in engine["forced_exit_trades"]
            )

        momentum = item["executions"]["MOMENTUM"]

        assert len(momentum["completed"]) > 0

        assert momentum["forced_exit_count"] >= 1

        assert item["portfolio_returns_pct"]["CASH"] == 0

        ensemble = item["random_ensemble"]

        assert ensemble["seed_count"] == 20

        assert [
            row["seed"]
            for row in ensemble["members"]
        ] == list(range(42, 62))

        values = [
            row["net_return_pct"]
            for row in ensemble["members"]
        ]

        assert ensemble["median_net_return_pct"] == (
            median(values)
        )

        assert ensemble["minimum_net_return_pct"] == (
            min(values)
        )

        assert ensemble["maximum_net_return_pct"] == (
            max(values)
        )

        assert values[0] == item[
            "portfolio_returns_pct"
        ]["RANDOM_SELECTION"]

        unsigned = deepcopy(item)

        digest = unsigned.pop("scenario_fingerprint")

        assert protocol_fingerprint(unsigned) == digest

    assert result["manifest_fingerprint"] == (
        protocol_fingerprint(result["manifest"])
    )

    unsigned = deepcopy(result)

    digest = unsigned.pop("result_fingerprint")

    assert protocol_fingerprint(unsigned) == digest

    assert fixture_input_fingerprint(
        **params
    ) == input_anchor

    for field in AUTHORIZATION_FIELDS:

        assert result[field] is False

    assert all(
        value is False
        for value in result[
            "authorization_gates"
        ].values()
    )

    assert result["observation_clock_started"] is False

    assert result["economic_assessment_complete"] is False

    print("\n=== VERIFIED SYNTHETIC INTEGRATION ===")
    print("Sessions:", len(sessions))
    print("Captured sessions:", len(sessions))
    print("Common securities:", len(
        result["manifest"]["common_symbols"]
    ))
    print("Cost scenarios:", len(result["scenarios"]))
    print("Random seeds per scenario: 20")
    print("Portfolio comparison: COMPLETE")
    print("Final boundary: VERIFIED")
    print("Execution fingerprint:", digest)
