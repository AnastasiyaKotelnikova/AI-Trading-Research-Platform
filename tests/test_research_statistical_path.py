"""O7-F. New synthetic integration tests only. Never open a production store."""
from datetime import timedelta
from hashlib import sha256

import exchange_calendars as xcals
import numpy as np
import pytest

from app import research_bound_execution as base
from app import research_fidelity_bound_execution as fidelity
from app.research_benchmark_sensitivity import fixture_input_fingerprint
from app.research_configuration_binding import build_configuration_binding
from app.research_economic_evidence import assess_reconciled
from app.research_evidence_integration import (
    capture_missing_research_session, capture_research_session,
)
from app.research_fixed_evaluation import ACTION_STATUS, PRICE_BASIS
from app.research_prospective_capture import initialize_capture_store
from app.research_prospective_protocol import protocol_fingerprint
from app.research_quarantine_configuration import EXPECTED_AMENDMENT
from app.research_trade_execution import Bar
from app.research_universe import SecurityEvidence, SessionEvidence


FEE = "afc8c36b7c8c56ecfe035b3d638cd6fd28cb1e02129f9179d30f45493afad76d"
NAMES = {"MOMENTUM", "SPY", "QQQ", "CASH", "RANDOM_SELECTION", "LIQUIDITY_RANKING"}


@pytest.fixture(scope="module")
def window(tmp_path_factory):
    snapshot = build_configuration_binding(fixture_mode=True)["snapshot"]
    days = list(snapshot["payload"]["evaluation_sessions"])
    assert len(days) == 120
    path = tmp_path_factory.mktemp("o7f") / "paired.synthetic.sqlite3"
    common = dict(path=path, expected_snapshot_fingerprint=base.EXPECTED_SNAPSHOT,
                  fixture_mode=True)
    initialize_capture_store(snapshot=snapshot, **common)
    calendar = xcals.get_calendar("XNYS")
    start = calendar.session_offset(days[0], -50).date().isoformat()
    dates = [d.date() for d in calendar.sessions_in_range(start, days[-1])]
    assert [d.isoformat() for d in dates[50:]] == days
    closes = [calendar.session_close(d.isoformat()).to_pydatetime() for d in dates]
    histories = {}
    securities = {}
    bars = {}
    for symbol, identity, sector, volume in (
        ("A", "SYNTHETIC-001", "Technology", 200000),
        ("B", "SYNTHETIC-002", "Healthcare", 300000),
    ):
        history = []
        for i, day in enumerate(dates):
            price = round(50.0 + i * 0.10, 2) if symbol == "A" else 75.0
            history.append(SessionEvidence(
                security_id=identity, session=day, available_at=closes[i],
                raw_close=price, adjusted_close=price, volume=volume,
                source_fingerprint="a" * 64,
            ))
            if i >= 50:
                session = day.isoformat()
                bars[symbol, session] = Bar(session, price, price, price, price)
        histories[identity] = history
        securities[identity] = dict(
            security_id=identity, ticker=symbol, sector=sector, security_type="COMMON_STOCK",
            exchange="NYSE", listing_date=dates[0], delisting_date=None,
            source_fingerprint="a" * 64, membership_verified=True,
            identity_verified=True, sector_verified=True, corporate_actions_verified=True,
        )

    head = None
    missed = {days[i]: "SYNTHETIC_MISSING_DATA" for i in (10, 11, 12, 70, 71, 72)}
    for j, session in enumerate(days):
        i = j + 50
        decision = closes[i] + timedelta(hours=1)
        if session in missed:
            stored = capture_missing_research_session(
                session=session, captured_at=decision.isoformat(), missing_reason=missed[session],
                expected_head_fingerprint=head, **common)
        else:
            request = dict(
                signal_session=dates[i], decision_at=decision, allowed_exchanges={"NYSE", "NASDAQ"},
                securities=[SecurityEvidence(**spec, membership_date=dates[i],
                                             available_at=closes[i]) for spec in securities.values()],
                observations_by_security={k: v[i-49:i+1] for k, v in histories.items()},
            )
            stored = capture_research_session(
                request=request, corporate_action_status="FIXTURE_NO_ACTIONS_DECLARED",
                expected_head_fingerprint=head, **common)
        head = stored["head_fingerprint"]
        if (j + 1) % 20 == 0:
            print(f"Built synthetic evidence {j + 1}/120", flush=True)
    params = dict(
        bars=bars, market_prices={
            symbol: {d: round(100 + j * slope + (j % period) * 0.07, 2)
                     for j, d in enumerate(days)}
            for symbol, slope, period in (("SPY", 0.05, 7), ("QQQ", 0.08, 11))
        },
        market_actions=(), corporate_actions=(), market_action_status=ACTION_STATUS,
        price_basis=PRICE_BASIS, market_price_basis=PRICE_BASIS, fixture_mode=True,
    )
    return path, days, head, missed, params, sha256(path.read_bytes()).hexdigest()


def _check_intervals(scenario):
    """Independent test oracle using contiguous block sums instead of expanded draws."""
    daily = scenario["daily_returns"]
    assert set(daily) == NAMES
    assert all(len(v) == 120 for v in daily.values())
    u = scenario["uncertainty"]
    assert u["paired_benchmark_resampling"] is True
    assert u["operational_statistical_acceptance"] is False
    assert u["primary_block_length"] == 10 and u["confidence_level"] == 0.95
    assert u["random_seed"] == 42
    assert set(u["results"]) == {"5", "10", "20"}
    momentum = np.asarray(daily["MOMENTUM"], dtype=float)
    series = {"MOMENTUM": momentum}
    for name in sorted(NAMES - {"MOMENTUM"}):
        series["MOMENTUM_MINUS_" + name] = momentum - np.asarray(daily[name])
    for length in (5, 10, 20):
        block = u["results"][str(length)]
        assert block["replications_completed"] == 10000 and block["status"] == "COMPLETE"
        starts = np.random.default_rng(42).integers(0, 121-length, size=(10000, 120//length))
        for name, values in series.items():
            sums = np.convolve(values, np.ones(length), mode="valid")
            means = sums[starts].sum(axis=1) / 120
            limits = np.quantile(means, [0.025, 0.975])
            interval = block["intervals"][name]
            np.testing.assert_allclose(
                [interval["mean_daily_return"], interval["lower_bound"], interval["upper_bound"]],
                [values.mean(), *limits], rtol=1e-10, atol=1e-12,
            )
    checks = u["primary_positive_lower_bound_checks"]
    assert set(checks) == {"MOMENTUM", "MOMENTUM_MINUS_SPY", "MOMENTUM_MINUS_QQQ"}
    for name, check in checks.items():
        lower = u["results"]["10"]["intervals"][name]["lower_bound"]
        assert check["status"] == ("PASS" if lower > 0 else "FAIL")


@pytest.mark.parametrize("mode", ["BASE", "FIDELITY"])
def test_full_statistical_path(window, mode):
    path, days, head, missed, params, original_digest = window
    engine = base if mode == "BASE" else fidelity
    fee = {} if mode == "BASE" else {"expected_fee_configuration_fingerprint": FEE}
    anchors = dict(capture_path=path, expected_head_fingerprint=head,
                   expected_fixture_input_fingerprint=fixture_input_fingerprint(**params))
    print(f"{mode} running bound synthetic execution", flush=True)
    result = engine.run_bound_execution(
        expected_binding_fingerprint=base.EXPECTED_BINDING,
        expected_snapshot_fingerprint=base.EXPECTED_SNAPSHOT, **anchors, **params, **fee)
    manifest = result["manifest"]
    assert manifest["missing_sessions"] == missed
    assert manifest["captured_sessions"] == [day for day in days if day not in missed]
    assert manifest["verified_signal_prices"] == 228
    print(f"{mode} replaying SQLite and checking statistical assessment", flush=True)
    reviewed = assess_reconciled(
        execution_result=result, expected_result_fingerprint=result["result_fingerprint"],
        expected_amendment_fingerprint=EXPECTED_AMENDMENT, fixture_mode=True, **anchors, **fee)
    report = reviewed["report"]
    assert protocol_fingerprint(report) == reviewed["report_fingerprint"]
    assert report["mode"] == mode and report["head_fingerprint"] == head
    assert report["replay_fingerprint"] == manifest["replay_fingerprint"]
    assert report["quarantine_applied_at_capture_certified"] is False
    assert report["quality"]["both_raw_thresholds_met"] is True
    assert report["quality"]["interim_prefix"]["raw_captures"] == 57
    assert report["quality"]["full_window"]["raw_captures"] == 114
    assert report["quality"]["full_window"]["valid_economic_sessions"] == 0
    assert report["economic_decision"] == "NOT_EVALUABLE_OPERATIONALLY"
    for key in ("execution_authorized", "collection_authorized", "operational_authorization",
                "observation_clock_started", "economic_evaluation_authorized"):
        assert report[key] is False
    assessment = report["assessment"]
    assert assessment["execution_sessions"] == days
    assert assessment["primary_scenario"] == "10"
    if mode == "FIDELITY":
        assert assessment["fee_configuration_fingerprint"] == FEE
    assert set(assessment["scenarios"]) == {"5", "10", "25", "50"}
    for key, scenario in assessment["scenarios"].items():
        assert scenario["decision_role"] == ("PRIMARY" if key == "10" else "DESCRIPTIVE")
        assert scenario["interim_acceptance"] is False
        assert set(scenario["benchmarks"]) == NAMES - {"MOMENTUM"}
        assert scenario["random_ensemble"]["seed_count"] == 20
        assert scenario["random_ensemble"]["favorable_seed_selection_allowed"] is False
        _check_intervals(scenario)
    assert sha256(path.read_bytes()).hexdigest() == original_digest
