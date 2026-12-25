"""Option B synthetic Fidelity portfolio execution.

Offline fixtures only. No acquisition, broker, database,
training, promotion or operational authorization.
"""

from copy import deepcopy
from decimal import Decimal, ROUND_CEILING

from app.research_option_b_binding import build
from app.research_calendar_option_b import build as calendar
from app.research_fidelity_configuration import verify_fee_configuration
from app.research_fidelity_fixed_evaluation import run_fixed_evaluation_portfolio
from app.research_fixed_evaluation import ACTION_STATUS, PRICE_BASIS
from app.research_prospective_protocol import protocol_fingerprint


BINDING = "0788bcc9c8419fcd35e1278fdda461df75eeebc88318c6b0603d88bdd404f645"

CALENDAR = "cabfe197447212432ca067f0d04fbc6f56d5a584861a369996921b9c40bba90d"

FEE = "afc8c36b7c8c56ecfe035b3d638cd6fd28cb1e02129f9179d30f45493afad76d"

SNAPSHOT = "45d62b28f3efff32459c3a61c0be92a406723edfe230cdb13f53af25783dc8f5"

SCENARIOS = (5, 10, 25, 50)


def _require(value, message):
    if not value:
        raise ValueError(message)


def _amount(value):
    result = Decimal(str(value))
    _require(
        result.is_finite() and result >= 0,
        "Invalid monetary value",
    )
    return result


def _verify_trade(trade):

    notional = _amount(trade["exit_executed_notional"])

    _require(notional > 0, "Invalid sell notional")

    expected = (
        notional * Decimal("0.03") / Decimal("1000")
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_CEILING,
    )

    for field in (
        "exit_sell_side_assessment",
        "total_sell_side_assessment",
    ):
        _require(
            _amount(trade[field]) == expected,
            "Sell assessment mismatch",
        )

    for field in (
        "entry_sell_side_assessment",
        "entry_commission",
        "exit_commission",
        "total_commission",
    ):
        _require(
            _amount(trade[field]) == 0,
            "Unexpected commission or purchase charge",
        )

    return expected


def run_option_b_portfolio(
    *,
    expected_binding_fingerprint,
    expected_fee_configuration_fingerprint,
    expected_calendar_fingerprint,
    candidates,
    bars,
    captured_sessions,
    missing_reasons,
    candidate_sectors,
    approved_candidates,
    corporate_actions=(),
    corporate_action_status=None,
    price_basis=None,
    slippage_bps=10,
    fixture_mode=False,
):

    if fixture_mode is not True:
        raise PermissionError("Synthetic fixtures required")

    _require(
        expected_binding_fingerprint == BINDING,
        "Option B binding mismatch",
    )

    _require(
        expected_fee_configuration_fingerprint == FEE,
        "Fee configuration mismatch",
    )

    _require(
        expected_calendar_fingerprint == CALENDAR,
        "Calendar mismatch",
    )

    _require(
        type(slippage_bps) is int
        and slippage_bps in SCENARIOS,
        "Unapproved cost scenario",
    )

    _require(
        price_basis == PRICE_BASIS,
        "Unapproved price basis",
    )

    _require(
        corporate_action_status == ACTION_STATUS,
        "Corporate-action declaration required",
    )

    fee = verify_fee_configuration(
        FEE,
        fixture_mode=True,
    )

    binding = build(fixture_mode=True)
    manifest = binding["manifest"]
    plan = calendar(fixture_mode=True)

    _require(
        binding["binding_fingerprint"] == BINDING
        and manifest["snapshot"] == SNAPSHOT
        and manifest["calendar"] == CALENDAR
        and plan["calendar_fingerprint"] == CALENDAR,
        "Configuration linkage mismatch",
    )

    _require(
        manifest["parent_binding"]
        == fee["parent_binding_fingerprint"],
        "Parent binding mismatch",
    )

    _require(
        manifest["cost_scenarios"] == list(SCENARIOS),
        "Cost policy changed",
    )

    _require(
        manifest["synthetic_only"] is True,
        "Synthetic scope required",
    )

    flags = (
        "operational_authorization",
        "collection_authorized",
        "observation_clock_started",
        "execution_authorized",
        "training_authorized",
        "promotion_authorized",
        "paper_trading_authorized",
        "live_trading_authorized",
    )

    _require(
        all(manifest.get(k) is False for k in flags),
        "Unexpected authorization",
    )

    sessions = list(plan["sessions"])

    _require(
        sessions == manifest["evaluation_sessions"]
        and len(sessions) == 120
        and sessions[0] == "2027-01-14"
        and sessions[59] == "2027-04-12"
        and sessions[-1] == "2027-07-08",
        "Evaluation calendar mismatch",
    )

    result = run_fixed_evaluation_portfolio(
        plan=deepcopy(plan),
        expected_calendar_fingerprint=CALENDAR,
        candidates=deepcopy(tuple(candidates)),
        bars=deepcopy(dict(bars)),
        captured_sessions=tuple(captured_sessions),
        missing_reasons=deepcopy(dict(missing_reasons)),
        candidate_sectors=deepcopy(dict(candidate_sectors)),
        approved_candidates=deepcopy(dict(approved_candidates)),
        corporate_actions=deepcopy(tuple(corporate_actions)),
        corporate_action_status=corporate_action_status,
        price_basis=price_basis,
        slippage_bps=slippage_bps,
        fixture_mode=True,
    )

    _require(
        result["execution_complete"] is True,
        "Incomplete execution",
    )

    _require(
        result["execution_sessions"] == sessions
        and result["calendar_fingerprint"] == CALENDAR,
        "Execution escaped Option B calendar",
    )

    _require(
        result["regulatory_fee_schedule_resolved"] is False,
        "Unexpected regulatory qualification",
    )

    engine = result["engine_result"]

    _require(
        engine["status"] == "COMPLETE"
        and not engine["open_positions"],
        "Incomplete final liquidation",
    )

    _require(
        engine["execution_cost_mode"]
        == "FIDELITY_PROVISIONAL_SELL_ASSESSMENT",
        "Unexpected execution cost engine",
    )

    _require(
        [row["Date"] for row in engine["equity_curve"]]
        == sessions,
        "Equity curve calendar mismatch",
    )

    total = sum(
        (_verify_trade(t) for t in engine["completed"]),
        Decimal("0"),
    )

    summary = {
        "version": "OPTION_B_FIDELITY_SYNTHETIC_V1",
        "binding_fingerprint": BINDING,
        "calendar_fingerprint": CALENDAR,
        "snapshot_fingerprint": SNAPSHOT,
        "fee_configuration_fingerprint": FEE,
        "slippage_bps": slippage_bps,
        "session_count": len(sessions),
        "start": sessions[0],
        "interim": sessions[59],
        "final": sessions[-1],
        "completed_trades": len(engine["completed"]),
        "sell_assessment_usd": str(total),
        "synthetic_only": True,
        "regulatory_fee_schedule_resolved": False,
        "empirical_execution_costs_verified": False,
        "economic_acceptance": False,
        "operational_data_contract_verified": False,
        **dict.fromkeys(flags, False),
    }

    return {
        "summary": summary,
        "summary_fingerprint": protocol_fingerprint(summary),
        "execution": result,
    }
