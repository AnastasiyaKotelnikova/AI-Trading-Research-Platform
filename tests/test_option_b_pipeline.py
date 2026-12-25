"""Synthetic O5-D evidence through Option B Fidelity assessment."""
from copy import deepcopy
from datetime import date
from statistics import median

import exchange_calendars as xcals

from app.research_option_b_execution import (
    EXPECTED_BINDING, EXPECTED_SNAPSHOT, FEE, run_bound_execution,
    build as build_configuration_binding, _history,
)
from app.research_option_b_assessment import assess_bound_execution
from app.research_universe import SecurityEvidence, SessionEvidence
from app.research_fixed_evaluation import ACTION_STATUS, PRICE_BASIS
from app.research_benchmark_sensitivity import fixture_input_fingerprint
from app.research_prospective_capture import initialize_capture_store
from app.research_evidence_integration import capture_research_session
from app.research_prospective_protocol import AUTHORIZATION_FIELDS, protocol_fingerprint
from app.research_trade_execution import Bar


def reject(function, **kwargs):
    try:
        function(**kwargs)
    except (ValueError, PermissionError):
        return
    raise AssertionError("Invalid fixture accepted")


def test_option_b_pipeline(tmp_path):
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

    assert len(sessions) == 120
    assert (sessions[0], sessions[59], sessions[-1]) == (
        "2027-01-14", "2027-04-12", "2027-07-08")
    declarations = {}
    requests = {}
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
                SecurityEvidence(
                    security_type="COMMON_STOCK", exchange="NYSE",
                    delisting_date=None, source_fingerprint="a" * 64,
                    membership_verified=True, identity_verified=True,
                    sector_verified=True, corporate_actions_verified=True,
                    security_id=identity,
                    ticker=symbol,
                    sector=sector,
                    listing_date=dates[0],
                    membership_date=day,
                    available_at=closes[day],
                )
            )

            histories[identity] = [
                SessionEvidence(
                    source_fingerprint="a" * 64,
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

        declarations[session] = {
            sid: {d.isoformat(): dict(independent=True, holdout=False) for d in history_days}
            for sid in histories
        }
        requests[session] = request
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

    history_anchor = protocol_fingerprint(declarations)
    kwargs = dict(
        declarations=declarations, expected_history_fingerprint=history_anchor,
        expected_fee_configuration_fingerprint=FEE,
        capture_path=path,
        expected_binding_fingerprint=EXPECTED_BINDING,
        expected_snapshot_fingerprint=EXPECTED_SNAPSHOT,
        expected_head_fingerprint=head,
        expected_fixture_input_fingerprint=input_anchor,
        **params,
    )

    for change in (
        dict(fixture_mode=False), dict(expected_snapshot_fingerprint="f"*64),
        dict(expected_binding_fingerprint="f"*64),
        dict(expected_fee_configuration_fingerprint="f"*64),
        dict(expected_fixture_input_fingerprint="f"*64),
    ):
        reject(run_bound_execution, **(kwargs | change))

    first = sessions[0]
    partial = dict(records=[dict(payload=dict(session=first, status="CAPTURED"))],
                   signal_requests={first: requests[first]})
    labels = {first: declarations[first]}
    _history(partial, labels, protocol_fingerprint(labels), bars)
    for change in (dict(holdout=True), dict(independent=False)):
        altered = deepcopy(labels)
        next(iter(next(iter(altered[first].values())).values())).update(change)
        reject(_history, replay=partial, labels=altered,
               expected=protocol_fingerprint(altered), bars=bars)
    reject(_history, replay=partial, labels=labels, expected="0"*64, bars=bars)
    changed = dict(bars)
    changed["A", first] = Bar(first, 101, 101, 101, 101)
    reject(_history, replay=partial, labels=labels, expected=protocol_fingerprint(labels),
           bars=changed)
    print("Execution and history rejection PASS 9/9", flush=True)
    result = run_bound_execution(**kwargs)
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


    assert result["manifest"]["history_fingerprint"] == history_anchor
    assert result["manifest"]["head_fingerprint"] == head
    print("Replay and comparison PASS | 120 sessions, 4 scenarios, 20 seeds", flush=True)
    assessment = dict(
        execution_result=result, expected_result_fingerprint=digest,
        expected_history_fingerprint=history_anchor,
        expected_head_fingerprint=head, expected_fixture_input_fingerprint=input_anchor,
        expected_fee_configuration_fingerprint=FEE, fixture_mode=True,
    )
    for field in ("expected_head_fingerprint", "expected_history_fingerprint",
                  "expected_result_fingerprint", "expected_fixture_input_fingerprint"):
        reject(assess_bound_execution, **(assessment | {field: "0"*64}))
    changed = deepcopy(result)
    changed["scenarios"]["10"]["portfolio_returns_pct"]["CASH"] = 1
    reject(assess_bound_execution, **(assessment | {"execution_result": changed}))
    print("Assessment rejection PASS 5/5", flush=True)
    report = assess_bound_execution(**assessment)
    assert report["economic_acceptance"] is False
    assert report["operational_authorization"] is False
    assert report["observation_clock_started"] is False
    assert report["economic_decision"] == "NOT_EVALUABLE_OPERATIONALLY"
    assert report["source_execution_fingerprint"] == digest
    assert report["execution_sessions"] == list(sessions)
    assert set(report["scenarios"]) == {"5", "10", "25", "50"}
    unsigned = dict(report)
    assert unsigned.pop("report_fingerprint") == protocol_fingerprint(unsigned)
    print("Execution fingerprint:", digest)
    print("Report fingerprint:", report["report_fingerprint"])
    print("Synthetic rule decision:", report["synthetic_rule_decision"])
    print("Operational decision:", report["economic_decision"])
