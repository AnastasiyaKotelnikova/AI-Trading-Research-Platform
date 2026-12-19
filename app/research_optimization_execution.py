"""Synthetic optimization-to-execution allocation bridge.

Produces research purchase proposals only.
Does not submit orders or modify existing holdings.
"""

from collections.abc import Mapping
from math import floor, fsum, sqrt

from app.research_portfolio_optimizer import (
    PortfolioOptimizationConfig,
    optimize_research_portfolio,
    _number,
    _validate_covariance,
    _metrics,
    _authorization_flags,
)

TOL = 1e-10


def plan_optimized_allocation(
    *,
    expected_returns,
    covariance,
    sectors,
    prices,
    existing_shares,
    available_cash,
    approved_candidates,
    config=None,
    commission_per_purchase=0.0,
    slippage_bps=0.0,
    fixture_mode=False,
):

    if fixture_mode is not True:
        raise PermissionError(
            "Synthetic execution fixtures required"
        )

    if config is None:
        config = PortfolioOptimizationConfig()

    if not isinstance(
        config, PortfolioOptimizationConfig
    ):
        raise ValueError("Invalid configuration")

    proposal = optimize_research_portfolio(
        expected_returns=expected_returns,
        covariance=covariance,
        sectors=sectors,
        config=config,
        fixture_mode=True,
    )

    symbols = sorted(expected_returns)

    for mapping, name in (
        (prices, "prices"),
        (existing_shares, "existing_shares"),
        (approved_candidates, "approved_candidates"),
    ):

        if not isinstance(mapping, Mapping):
            raise ValueError(
                "Mapping required: " + name
            )

    if set(prices) != set(symbols):
        raise ValueError("Price universe mismatch")

    if not set(existing_shares) <= set(symbols):
        raise ValueError(
            "Existing holdings outside risk universe"
        )

    if set(approved_candidates) != set(symbols):
        raise ValueError("Approval evidence mismatch")

    marks = {}

    shares = {}

    for symbol in symbols:

        price = _number(
            prices[symbol], symbol
        )

        if price <= 0:
            raise ValueError("Nonpositive price")

        marks[symbol] = price

        quantity = existing_shares.get(
            symbol, 0
        )

        if (
            type(quantity) is not int
            or quantity < 0
        ):
            raise ValueError(
                "Invalid existing shares"
            )

        shares[symbol] = quantity

        if type(
            approved_candidates[symbol]
        ) is not bool:
            raise ValueError(
                "Explicit boolean approval required"
            )

    cash = _number(
        available_cash, "available_cash"
    )

    commission = _number(
        commission_per_purchase,
        "commission_per_purchase",
    )

    slippage = _number(
        slippage_bps, "slippage_bps"
    )

    if (
        cash < 0
        or commission < 0
        or not 0 <= slippage <= 10000
    ):
        raise ValueError(
            "Invalid cash or transaction costs"
        )

    initial_cash = cash

    initial_shares = dict(shares)

    initial_equity = cash + fsum(
        shares[s] * marks[s]
        for s in symbols
    )

    if initial_equity <= 0:
        raise ValueError(
            "Positive account equity required"
        )

    matrix = _validate_covariance(
        symbols, covariance
    )

    returns = [
        float(expected_returns[s])
        for s in symbols
    ]

    def snapshot(positions, remaining_cash):

        values = {
            s: positions[s] * marks[s]
            for s in symbols
        }

        equity = remaining_cash + fsum(
            values.values()
        )

        if equity <= 0:
            raise ValueError(
                "Invalid post-cost equity"
            )

        weights = {
            s: values[s] / equity
            for s in symbols
        }

        sector_weights = {}

        for symbol in symbols:

            sector = sectors[symbol].upper()

            sector_weights[sector] = (
                sector_weights.get(sector, 0.0)
                + weights[symbol]
            )

        expected_return, variance, objective = (
            _metrics(
                [weights[s] for s in symbols],
                returns,
                matrix,
                config.risk_aversion,
            )
        )

        cash_weight = remaining_cash / equity

        checks = {
            "long_only": all(
                type(q) is int and q >= 0
                for q in positions.values()
            ),
            "no_leverage": remaining_cash >= 0,
            "cash_reserve": (
                cash_weight
                >= config.minimum_cash_weight - TOL
            ),
            "position_limit": all(
                w <= config.max_position_weight + TOL
                for w in weights.values()
            ),
            "sector_limit": all(
                w <= config.max_sector_weight + TOL
                for w in sector_weights.values()
            ),
            "position_count": (
                sum(q > 0 for q in positions.values())
                <= config.max_positions
            ),
            "portfolio_volatility": (
                variance
                <= config.target_annual_volatility ** 2
                + TOL
            ),
            "allocation_reconciliation": (
                abs(
                    fsum(weights.values())
                    + cash_weight - 1.0
                ) <= TOL
            ),
        }

        return {
            "equity": equity,
            "cash": remaining_cash,
            "cash_weight": cash_weight,
            "weights": weights,
            "sector_weights": sector_weights,
            "annualized_volatility": sqrt(variance),
            "expected_annual_return": expected_return,
            "objective_value": objective,
            "constraint_checks": checks,
            "constraints_passed": all(
                checks.values()
            ),
        }

    initial = snapshot(shares, cash)

    purchases = []

    decisions = []

    def result(status, final, complete):

        return {
            "status": status,
            "planning_complete": complete,
            "allocation_validated": (
                complete
                and final["constraints_passed"]
            ),
            "optimizer_result": proposal,
            "initial": initial,
            "final": final,
            "initial_shares": initial_shares,
            "final_shares": dict(shares),
            "purchases": purchases,
            "decisions": decisions,
            "total_transaction_cost": fsum(
                item["transaction_cost"]
                for item in purchases
            ),
            "evidence_scope":
                "SYNTHETIC_FIXTURE_ONLY",
            **_authorization_flags(),
        }

    if not proposal["optimization_complete"]:

        return result(
            "OPTIMIZER_INCOMPLETE",
            initial,
            False,
        )

    if not initial["constraints_passed"]:

        return result(
            "EXISTING_PORTFOLIO_OUTSIDE_LIMITS",
            initial,
            False,
        )

    # Highest expected return first, with deterministic
    # symbol ordering for equal expected returns.

    ordered = sorted(
        symbols,
        key=lambda s: (
            -expected_returns[s],
            s,
        ),
    )

    for symbol in ordered:

        target = proposal["weights"][symbol]

        if not approved_candidates[symbol]:

            decisions.append({
                "symbol": symbol,
                "reason": "CANDIDATE_NOT_APPROVED",
            })

            continue

        target_value = target * initial_equity

        existing_value = (
            shares[symbol] * marks[symbol]
        )

        gap = max(
            0.0,
            target_value - existing_value,
        )

        fill_price = marks[symbol] * (
            1.0 + slippage / 10000.0
        )

        if cash <= commission:

            affordable = 0

        else:

            affordable = floor(
                (cash - commission)
                / fill_price
            )

        requested = min(
            floor(gap / marks[symbol]),
            affordable,
        )

        if requested <= 0:

            decisions.append({
                "symbol": symbol,
                "reason":
                    "NO_AFFORDABLE_TARGET_INCREMENT",
            })

            continue

        accepted = None

        # Bounded conservative whole-share search.
        # Reject the candidate if the search cannot
        # establish a feasible purchase.

        if requested > 10000:

            decisions.append({
                "symbol": symbol,
                "reason": "SHARE_SEARCH_LIMIT",
            })

            continue

        for quantity in range(
            requested, 0, -1
        ):

            debit = (
                quantity * fill_price
                + commission
            )

            if debit > cash:
                continue

            trial = dict(shares)

            trial[symbol] += quantity

            remaining = cash - debit

            trial_snapshot = snapshot(
                trial, remaining
            )

            if not trial_snapshot[
                "constraints_passed"
            ]:
                continue

            # Enforce the optimizer target against
            # actual post-transaction equity.

            if (
                trial_snapshot["weights"][symbol]
                > target + TOL
            ):
                continue

            accepted = (
                quantity,
                debit,
                trial,
                remaining,
            )

            break

        if accepted is None:

            decisions.append({
                "symbol": symbol,
                "reason":
                    "POST_COST_CONSTRAINT_REJECTION",
            })

            continue

        quantity, debit, trial, remaining = (
            accepted
        )

        shares = trial

        cash = remaining

        purchases.append({
            "symbol": symbol,
            "shares": quantity,
            "reference_price": marks[symbol],
            "fill_price": fill_price,
            "commission": commission,
            "cash_debit": debit,
            "transaction_cost": (
                debit
                - quantity * marks[symbol]
            ),
            "execution_authorized": False,
        })

        decisions.append({
            "symbol": symbol,
            "reason": "RESEARCH_PURCHASE_PROPOSED",
            "shares": quantity,
        })

    final = snapshot(shares, cash)

    if not final["constraints_passed"]:
        raise RuntimeError(
            "Final portfolio constraint violation"
        )

    if abs(
        initial_cash
        - fsum(
            item["cash_debit"]
            for item in purchases
        )
        - cash
    ) > 1e-8:
        raise RuntimeError(
            "Cash reconciliation failed"
        )

    for symbol in symbols:

        proposed_shares = sum(
            item["shares"]
            for item in purchases
            if item["symbol"] == symbol
        )

        if (
            initial_shares[symbol]
            + proposed_shares
            != shares[symbol]
        ):
            raise RuntimeError(
                "Share reconciliation failed"
            )

    return result(
        (
            "RESEARCH_ALLOCATION_PLAN_COMPLETE"
            if purchases
            else "NO_PURCHASES_PROPOSED"
        ),
        final,
        True,
    )
