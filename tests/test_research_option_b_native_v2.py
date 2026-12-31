"""Q2-D2B-3D. Native synthetic integration with deliberately incomplete coverage."""
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import date
import sqlite3
from contextlib import closing

import exchange_calendars as xcals

from app.research_independent_calendar_v1 import build_candidate, fingerprint
from app.research_independent_calendar_binding_v1 import build_binding
from app.research_independent_calendar_consumers_v1 import build_consumers
from app.research_option_b_binding_v2 import build
from app.research_option_b_execution_v2 import FEE, run_bound_execution
from app.research_evidence_integration import capture_missing_research_session
from app.research_universe import SecurityEvidence, SessionEvidence
from app.research_fixed_evaluation import ACTION_STATUS, PRICE_BASIS
from app.research_benchmark_sensitivity import fixture_input_fingerprint
from app.research_prospective_capture import initialize_capture_store
from app.research_evidence_integration import capture_research_session
from app.research_prospective_protocol import AUTHORIZATION_FIELDS, protocol_fingerprint
from app.research_trade_execution import Bar


ROOT = Path(__file__).resolve().parents[1]


def test_native_execution_v2():
    with TemporaryDirectory(prefix="q2_synthetic_") as temp:
        _exercise(Path(temp))


def _exercise(tmp_path):
    print("Building synthetic V2 calendar and snapshot", flush=True)
    c = build_candidate(start='2027-01-04', end='2029-11-29',
                        o8_start='2028-01-04', fixture_mode=True)
    cp = fingerprint(c)
    b = build_binding(c, cp, root=ROOT, fixture_mode=True)
    bp = fingerprint(b)
    r = build_consumers(c, cp, b, bp, root=ROOT, fixture_mode=True)
    rp = fingerprint(r)
    binding = build(c, cp, b, bp, r, rp, root=ROOT, fixture_mode=True)
    snapshot_pin = binding["snapshot"]["snapshot_fingerprint"]
    binding_pin = fingerprint(binding["manifest"])
    assert binding_pin == binding["binding_fingerprint"]
    calendar_pin = r["option_b_candidate_calendar"]["calendar_fingerprint"]
    snapshot = binding["snapshot"]

    sessions = snapshot["payload"]["evaluation_sessions"]

    path = tmp_path / "complete.synthetic.sqlite3"

    initialize_capture_store(
        path=path,
        snapshot=snapshot,
        expected_snapshot_fingerprint=snapshot_pin,
        fixture_mode=True,
    )

    assert len(sessions) == 120
    assert list(sessions) == c["o7_evaluation"]
    captured = [sessions[0], sessions[-3]]
    reason = "SYNTHETIC_GAP"
    declarations = {}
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

        if session not in captured:
            stored = capture_missing_research_session(
                path=path, session=session, captured_at=closes[day].isoformat(),
                missing_reason=reason, expected_snapshot_fingerprint=snapshot_pin,
                expected_head_fingerprint=head, fixture_mode=True)
            head = stored["head_fingerprint"]
            if index % 20 == 0:
                print(f"SQLite records: {index}/120", flush=True)
            continue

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
        stored = capture_research_session(
            path=path,
            request=request,
            corporate_action_status=(
                "FIXTURE_NO_ACTIONS_DECLARED"
            ),
            expected_snapshot_fingerprint=snapshot_pin,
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
        expected_binding_fingerprint=binding_pin,
        expected_snapshot_fingerprint=snapshot_pin,
        expected_head_fingerprint=head,
        expected_fixture_input_fingerprint=input_anchor,
        **params,
    )

    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        stored_days = [row[0] for row in db.execute(
            "SELECT session FROM sessions ORDER BY sequence")]
    assert stored_days == list(sessions)
    kwargs.update(binding_result=binding, candidate=c, candidate_pin=cp,
                  binding=b, binding_pin=bp, consumers=r, consumers_pin=rp,
                  root=ROOT, expected_calendar_fingerprint=calendar_pin)
    result = run_bound_execution(**kwargs)
    assert result["synthetic_execution_complete"] is True
    assert result["primary_scenario"] == "10"
    assert result["coverage_requirements_met"] is False
    coverage = result["capture_coverage"]
    assert coverage["interim_captured"] == 1 and coverage["final_captured"] == 2
    assert coverage["interim_coverage_met"] is False
    assert coverage["final_coverage_met"] is False
    manifest = result["manifest"]
    assert manifest["execution_sessions"] == list(sessions)
    assert manifest["captured_sessions"] == captured
    assert manifest["missing_sessions"] == {d: reason for d in sessions if d not in captured}
    assert manifest["verified_signal_prices"] == 4
    assert manifest["post_evaluation_tail_sessions"] == 0
    assert manifest["calendar_fingerprint"] == calendar_pin
    assert manifest["head_fingerprint"] == head
    assert manifest["snapshot_fingerprint"] == snapshot_pin
    assert manifest["binding_fingerprint"] == binding_pin
    assert manifest["history_fingerprint"] == history_anchor
    assert manifest["fixture_input_fingerprint"] == input_anchor
    assert manifest["shared_warmup_qualified"] is False
    assert manifest["actual_historical_eligibility_verified"] is False
    assert result["manifest_fingerprint"] == protocol_fingerprint(manifest)
    for key in (*AUTHORIZATION_FIELDS, "operational_authorization", "execution_authorized",
                "observation_clock_started", "economic_assessment_complete"):
        assert result[key] is False, key
    assert result["result_fingerprint"] == protocol_fingerprint(
        {k: v for k, v in result.items() if k != "result_fingerprint"})
    assert set(result["scenarios"]) == {"5", "10", "25", "50"}
    names = {"MOMENTUM", "LIQUIDITY_RANKING", "RANDOM_SELECTION", "SPY", "QQQ", "CASH"}
    for bps, item in result["scenarios"].items():
        assert item["slippage_bps_per_side"] == int(bps)
        assert item["scenario_fingerprint"] == protocol_fingerprint(
            {k: v for k, v in item.items() if k != "scenario_fingerprint"})
        assert set(item["portfolio_returns_pct"]) == set(item["equity_curves"]) == names
        assert item["portfolio_returns_pct"]["CASH"] == 0
        for curve in item["equity_curves"].values():
            assert [row["Date"] for row in curve] == list(sessions)
        assert set(item["executions"]) == names - {"CASH", "SPY", "QQQ"}
        for engine in item["executions"].values():
            assert engine["status"] == "COMPLETE" and not engine["open_positions"]
            assert engine["fixed_evaluation_boundary"] is True
            assert engine["capital_protection_enabled"] is True
        momentum = item["executions"]["MOMENTUM"]
        assert any(t["exit_date"] < sessions[-1] for t in momentum["completed"])
        assert momentum["forced_exit_count"] >= 1
        assert momentum["forced_exit_trades"]
        assert all(t["exit_date"] == sessions[-1] for t in momentum["forced_exit_trades"])
        assert all(float(t["exit_sell_side_assessment"]) > 0 for t in momentum["completed"])
        ensemble = item["random_ensemble"]
        assert [row["seed"] for row in ensemble["members"]] == list(range(42, 62))
        print(f"{bps} bps: six portfolios, 20 seeds, liquidation PASS", flush=True)
