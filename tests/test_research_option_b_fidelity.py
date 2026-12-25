"""Targeted Option B Fidelity adapter acceptance."""

from copy import deepcopy
from decimal import Decimal

from app.research_option_b_fidelity import (
    BINDING,
    CALENDAR,
    FEE,
    SCENARIOS,
    run_option_b_portfolio,
    _verify_trade,
)

from app.research_calendar_option_b import build
from app.research_fixed_evaluation import ACTION_STATUS, PRICE_BASIS
from app.research_portfolio_scheduler import Candidate
from app.research_trade_execution import Bar
from app.research_prospective_protocol import protocol_fingerprint


def arguments():

    sessions = build(fixture_mode=True)["sessions"]

    item = Candidate("A", sessions[-3], 1)

    return dict(
        expected_binding_fingerprint=BINDING,
        expected_calendar_fingerprint=CALENDAR,
        expected_fee_configuration_fingerprint=FEE,
        candidates=[item],
        bars={
            ("A", day): Bar(day, 100, 100, 100, 100)
            for day in sessions
        },
        captured_sessions=sessions,
        missing_reasons={},
        candidate_sectors={"A": "Technology"},
        approved_candidates={
            ("A", item.signal_date): True
        },
        corporate_actions=(),
        corporate_action_status=ACTION_STATUS,
        price_basis=PRICE_BASIS,
        fixture_mode=True,
    )


def test_option_b_fidelity():

    args = arguments()

    expected = {
        5: Decimal("1299.35"),
        10: Decimal("1298.70"),
        25: Decimal("1197.00"),
        50: Decimal("1094.50"),
    }

    fingerprints = set()

    for bps in SCENARIOS:

        report = run_option_b_portfolio(
            **args,
            slippage_bps=bps,
        )

        summary = report["summary"]

        assert summary["session_count"] == 120
        assert summary["completed_trades"] == 1
        assert summary["synthetic_only"] is True
        assert summary["economic_acceptance"] is False

        assert Decimal(
            summary["sell_assessment_usd"]
        ) == Decimal("0.04")

        assert report["summary_fingerprint"] == (
            protocol_fingerprint(summary)
        )

        fingerprints.add(report["summary_fingerprint"])

        for field in (
            "operational_authorization",
            "collection_authorized",
            "observation_clock_started",
            "execution_authorized",
            "training_authorized",
            "promotion_authorized",
            "paper_trading_authorized",
            "live_trading_authorized",
            "empirical_execution_costs_verified",
            "regulatory_fee_schedule_resolved",
        ):
            assert summary[field] is False

        engine = report["execution"]["engine_result"]
        trade = engine["completed"][0]

        assert Decimal(
            str(trade["exit_executed_notional"])
        ) == expected[bps]

        print("Permanent execution PASS:", bps, "bps")

    assert len(fingerprints) == 4

    print("Distinct scenario fingerprints PASS 4/4")

    changes = (
        {"expected_binding_fingerprint": "0" * 64},
        {"expected_calendar_fingerprint": "0" * 64},
        {"expected_fee_configuration_fingerprint": "0" * 64},
        {"slippage_bps": 0},
        {"slippage_bps": 15},
        {"slippage_bps": True},
        {"slippage_bps": 10.0},
        {"fixture_mode": False},
        {"fixture_mode": 1},
        {"price_basis": "ADJUSTED"},
        {"corporate_action_status": None},
    )

    for change in changes:
        try:
            run_option_b_portfolio(**(args | change))
        except (ValueError, PermissionError):
            continue

        raise AssertionError(
            "Unexpected acceptance: " + repr(change)
        )

    print("Configuration rejection PASS 11/11")

    for field in (
        "exit_sell_side_assessment",
        "total_sell_side_assessment",
        "entry_sell_side_assessment",
        "entry_commission",
        "exit_commission",
        "total_commission",
    ):
        altered = deepcopy(trade)
        altered[field] = 99

        try:
            _verify_trade(altered)
        except ValueError:
            continue

        raise AssertionError("Undetected fee change: " + field)

    print("Fee tampering rejection PASS 6/6")
    print("Authorization restrictions PASS")
