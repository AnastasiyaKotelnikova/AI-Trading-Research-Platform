"""O6-E fixed-window adapter and fee-aware passive benchmark.
Accepted calendar, candidate checks, corporate actions and coverage reused.
"""
from collections.abc import Mapping
from dataclasses import replace
from decimal import Decimal
from app.research_fixed_evaluation import (
    _require_fixture, _flags, SCOPE, PRICE_BASIS, ACTION_STATUS,
    verify_fixed_evaluation_calendar, capture_coverage,
    approved_fixture_portfolio_configuration,
)
from app.research_portfolio_scheduler import Candidate
from app.research_fidelity_portfolio_scheduler import run_portfolio
from app.research_fidelity_execution_costs import (
    FidelityCostConfig, scenario_costs, affordable_shares, calculate_fill,
)
from app.research_execution_costs import positive_price
from app.research_benchmark_sensitivity import (
    _sessions, _validate_actions, MARKET_SYMBOLS, MARKET_ACTION_STATUS,
)
from app.research_corporate_actions import (
    ActionLedger, PositionBasis, apply_effective_action,
    settle_dividends, receivable_value,
)
from app.research_execution_integration import _serialize

def run_fixed_evaluation_portfolio(
    *,
    plan,
    expected_calendar_fingerprint,
    candidates,
    bars,
    captured_sessions,
    missing_reasons,
    candidate_sectors,
    approved_candidates,
    corporate_actions=(),
    price_basis=None,
    corporate_action_status=None,
    slippage_bps=10,
    fixture_mode=False,
):

    _require_fixture(fixture_mode)

    if price_basis != PRICE_BASIS:
        raise ValueError(
            "As-traded unadjusted prices required"
        )

    if corporate_action_status != ACTION_STATUS:
        raise ValueError(
            "Complete synthetic action declaration required"
        )

    sessions = verify_fixed_evaluation_calendar(
        plan,
        expected_calendar_fingerprint,
        fixture_mode=True,
    )

    captured_sessions = tuple(captured_sessions)

    coverage = capture_coverage(
        plan,
        expected_calendar_fingerprint,
        captured_sessions,
        missing_reasons,
        fixture_mode=True,
    )

    candidates = tuple(candidates)

    for item in candidates:

        if not isinstance(item, Candidate):
            raise TypeError("Candidate required")

        if item.signal_date not in captured_sessions:
            raise ValueError(
                "Signal lacks contemporaneous fixture capture"
            )

    identities = {
        (item.symbol, item.signal_date)
        for item in candidates
    }

    if (
        not isinstance(approved_candidates, Mapping)
        or set(approved_candidates) != identities
    ):
        raise ValueError(
            "Candidate approval inventory mismatch"
        )

    if not isinstance(bars, Mapping):
        raise ValueError("Execution bar mapping required")

    for key in bars:

        if (
            not isinstance(key, tuple)
            or len(key) != 2
            or key[1] not in sessions
        ):
            raise ValueError(
                "Execution bar outside fixed calendar"
            )

    config, limits = (
        approved_fixture_portfolio_configuration(
            slippage_bps
        )
    )

    config = replace(config, execution_costs=scenario_costs(slippage_bps))

    engine = run_portfolio(
        sessions,
        candidates,
        bars,
        config,
        corporate_actions=corporate_actions,
        price_basis=price_basis,
        capital_limits=limits,
        candidate_sectors=candidate_sectors,
        approved_candidates=approved_candidates,
        fixed_evaluation_boundary=True,
        boundary_fixture_mode=True,
    )

    complete = engine["status"] == "COMPLETE"

    if complete:

        if engine["open_positions"]:
            raise RuntimeError(
                "Final positions not liquidated"
            )

        if [
            row["Date"]
            for row in engine["equity_curve"]
        ] != list(sessions):
            raise RuntimeError(
                "Execution escaped fixed calendar"
            )

        if any(
            trade["entry_date"] >= sessions[-1]
            for trade in engine["completed"]
        ):
            raise RuntimeError(
                "Final-session entry violation"
            )

    return {
        "status": (
            "SYNTHETIC_FIXED_EXECUTION_COMPLETE"
            if complete
            else "SYNTHETIC_FIXED_EXECUTION_BLOCKED"
        ),
        "scope": SCOPE,
        "calendar_fingerprint": (
            expected_calendar_fingerprint
        ),
        "execution_sessions": list(sessions),
        "execution_complete": complete,
        "capture_coverage": coverage,
        "engine_result": engine,
        "approved_portfolio_parameter_values_used": True,
        "regulatory_fee_schedule_resolved": False,
        **_flags(),
    }

def market_reference(
    *,
    symbol,
    sessions,
    prices,
    starting_capital,
    costs,
    actions=(),
    price_basis=None,
    action_status=None,
    fixture_mode=False,
):

    _require_fixture(fixture_mode)
    if not isinstance(costs, FidelityCostConfig):
        raise TypeError("Expected FidelityCostConfig")

    sessions = _sessions(sessions)

    if symbol not in MARKET_SYMBOLS:
        raise ValueError("Unexpected market reference")

    if price_basis != PRICE_BASIS:
        raise ValueError("As-traded prices required")

    if action_status != MARKET_ACTION_STATUS:
        raise ValueError(
            "Complete synthetic corporate-action declaration required"
        )

    if set(prices) != set(sessions):
        raise ValueError("Market reference calendar mismatch")

    normalized = {
        session: positive_price(prices[session])
        for session in sessions
    }

    actions = _validate_actions(
        actions,
        {symbol},
        sessions,
    )

    initial = positive_price(starting_capital)

    ledger = ActionLedger()

    position = None
    cash = initial

    entry = None
    exit_fill = None

    curve = []

    for index, session in enumerate(sessions):

        price = normalized[session]

        # Effective actions apply to ownership carried
        # from the preceding session.
        for action in actions:

            if action.effective_date == session:

                ledger, position = apply_effective_action(
                    ledger,
                    action,
                    position,
                    session,
                )

        ledger, credit = settle_dividends(
            ledger,
            session,
        )

        cash += credit

        if index == 0:

            shares = affordable_shares(
                price,
                cash,
                cash,
                costs,
            )

            if shares < 1:
                raise ValueError(
                    "Unaffordable market reference"
                )

            entry = calculate_fill(
                "BUY",
                price,
                shares,
                costs,
            )

            cash += entry.cash_flow

            # Thresholds are accounting placeholders.
            # Passive references never evaluate stop
            # or target orders.
            position = PositionBasis(
                symbol=symbol,
                shares=shares,
                reference_price=price,
                stop_price=price / Decimal("2"),
                target_price=price * Decimal("2"),
                original_notional=entry.reference_notional,
            )

        if index == len(sessions) - 1:

            exit_fill = calculate_fill(
                "SELL",
                price,
                position.shares,
                costs,
            )

            cash += exit_fill.cash_flow
            position = None

        unpaid = receivable_value(ledger)

        market_value = (
            price * position.shares
            if position is not None
            else Decimal("0")
        )

        equity = cash + market_value + unpaid

        if cash < 0 or equity <= 0:
            raise ValueError(
                "Invalid market reference accounting"
            )

        curve.append({
            "Date": session,
            "Equity": float(equity),
            "Cash": float(cash),
            "DividendReceivable": float(unpaid),
            "Shares": (
                position.shares
                if position is not None
                else 0
            ),
        })

    final = cash + receivable_value(ledger)

    return {
        "symbol": symbol,
        "method": (
            "FIRST_CLOSE_BUY_LAST_CLOSE_SELL"
        ),
        "starting_capital": float(initial),
        "final_equity": float(final),
        "net_return_pct": float(
            (final / initial - 1) * 100
        ),
        "transaction_costs": float(
            entry.total_execution_cost
            + exit_fill.total_execution_cost
        ),
        "sell_side_assessment_usd": float(exit_fill.sell_side_assessment),
        "exit_executed_notional": str(exit_fill.execution_notional),
        "entry_fill": _serialize(entry),
        "exit_fill": _serialize(exit_fill),
        "dividend_cash_received": float(
            ledger.dividend_cash_received
        ),
        "dividend_receivable": float(
            receivable_value(ledger)
        ),
        "processed_event_ids": sorted(
            ledger.processed_event_ids
        ),
        "paid_event_ids": sorted(
            ledger.paid_event_ids
        ),
        "equity_curve": curve,
        "dividend_reinvestment": False,
        "scope": SCOPE,
    }
