"""Synthetic research-only multi-strategy capital allocation."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from math import isfinite, fsum


TOLERANCE = 1e-10


def _number(value, name):

    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not isfinite(value)
    ):
        raise ValueError("Invalid " + name)

    return float(value)


def _identifier(value, name):

    if (
        not isinstance(value, str)
        or not value
        or value.strip() != value
    ):
        raise ValueError("Invalid " + name)

    return value


def _day(value):

    if not isinstance(value, str):
        raise ValueError("Invalid date")

    parsed = date.fromisoformat(value)

    if parsed.isoformat() != value:
        raise ValueError("Noncanonical date")

    return value


def _mapping(value, name):

    if not isinstance(value, Mapping):
        raise ValueError("Invalid " + name)

    return dict(value)


def _flags():

    return {
        "research_only": True,
        "historical_data_certified": False,
        "economic_acceptance": False,
        "execution_authorized": False,
        "production_authorized": False,
        "paper_trading_authorized": False,
        "live_trading_authorized": False,
    }


@dataclass(frozen=True)
class MultiStrategyAllocationConfig:

    max_strategy_weight: float = 0.50
    max_position_weight: float = 0.20
    max_total_exposure: float = 0.90
    minimum_cash_weight: float = 0.10
    max_positions: int = 10

    def __post_init__(self):

        for name in (
            "max_strategy_weight",
            "max_position_weight",
            "max_total_exposure",
        ):

            value = _number(
                getattr(self, name), name
            )

            if not 0 < value <= 1:
                raise ValueError("Invalid " + name)

        cash = _number(
            self.minimum_cash_weight,
            "minimum_cash_weight",
        )

        if not 0 <= cash <= 1:
            raise ValueError(
                "Invalid minimum cash weight"
            )

        if (
            type(self.max_positions) is not int
            or self.max_positions < 1
        ):
            raise ValueError(
                "Invalid maximum positions"
            )


@dataclass(frozen=True)
class StrategyCandidate:

    symbol: str
    strategy: str
    signal_date: str
    rank: int
    requested_allocation: float
    approved: bool

    def __post_init__(self):

        _identifier(self.symbol, "symbol")
        _identifier(self.strategy, "strategy")
        _day(self.signal_date)

        if self.symbol != self.symbol.upper():
            raise ValueError(
                "Symbol must be canonical uppercase"
            )

        if (
            type(self.rank) is not int
            or self.rank < 1
        ):
            raise ValueError("Invalid rank")

        if _number(
            self.requested_allocation,
            "requested allocation",
        ) <= 0:
            raise ValueError(
                "Requested allocation must be positive"
            )

        if type(self.approved) is not bool:
            raise ValueError("Invalid approval")


def allocate_multi_strategy_capital(
    *,
    candidates,
    strategy_budgets,
    existing_positions,
    available_cash,
    decision_date,
    budget_as_of,
    config=None,
    fixture_mode=False,
):

    """
    Allocate incremental purchase ceilings.

    Budgets are explicit fractions of marked account equity.
    Existing positions have one strategy owner per symbol.
    No orders, sales, leverage or model updates are performed.
    """

    if fixture_mode is not True:
        raise PermissionError(
            "Multi-strategy allocation requires synthetic fixtures"
        )

    if config is None:
        config = MultiStrategyAllocationConfig()

    if not isinstance(
        config, MultiStrategyAllocationConfig
    ):
        raise ValueError(
            "Invalid allocation configuration"
        )

    decision_date = _day(decision_date)
    budget_as_of = _day(budget_as_of)

    if budget_as_of > decision_date:
        raise ValueError(
            "Future strategy budget evidence"
        )

    cash = _number(
        available_cash, "available cash"
    )

    if cash < 0:
        raise ValueError("Negative available cash")

    budgets = _mapping(
        strategy_budgets, "strategy budgets"
    )

    if not budgets:
        raise ValueError("Missing strategy budgets")

    for strategy, value in budgets.items():

        _identifier(strategy, "strategy")

        weight = _number(
            value, "strategy budget"
        )

        if not 0 <= weight <= 1:
            raise ValueError(
                "Invalid strategy budget"
            )

        budgets[strategy] = weight

    if fsum(budgets.values()) > 1 + TOLERANCE:
        raise ValueError(
            "Strategy budgets exceed account equity"
        )

    positions = _mapping(
        existing_positions, "existing positions"
    )

    holdings = {}

    for symbol, record in positions.items():

        _identifier(symbol, "position symbol")

        if symbol != symbol.upper():
            raise ValueError(
                "Noncanonical position symbol"
            )

        record = _mapping(
            record, "existing position"
        )

        if set(record) != {
            "strategy", "market_value"
        }:
            raise ValueError(
                "Invalid existing position fields"
            )

        strategy = record["strategy"]

        _identifier(strategy, "position strategy")

        if strategy not in budgets:
            raise ValueError(
                "Unknown existing strategy owner"
            )

        value = _number(
            record["market_value"],
            "existing market value",
        )

        if value <= 0:
            raise ValueError(
                "Invalid existing market value"
            )

        holdings[symbol] = {
            "strategy": strategy,
            "market_value": value,
        }

    candidates = tuple(candidates)

    identities = set()

    for candidate in candidates:

        if not isinstance(
            candidate, StrategyCandidate
        ):
            raise ValueError(
                "Invalid strategy candidate"
            )

        if candidate.strategy not in budgets:
            raise ValueError(
                "Unknown candidate strategy"
            )

        if candidate.signal_date > decision_date:
            raise ValueError(
                "Future candidate signal"
            )

        if budget_as_of > candidate.signal_date:
            raise ValueError(
                "Budget evidence postdates candidate signal"
            )

        identity = (
            candidate.symbol,
            candidate.strategy,
            candidate.signal_date,
        )

        if identity in identities:
            raise ValueError(
                "Duplicate candidate identity"
            )

        identities.add(identity)

    exposure = fsum(
        item["market_value"]
        for item in holdings.values()
    )

    equity = cash + exposure

    if not isfinite(equity) or equity <= 0:
        raise ValueError("Invalid account equity")

    epsilon = equity * TOLERANCE

    strategy_exposure = {
        strategy: 0.0
        for strategy in sorted(budgets)
    }

    for record in holdings.values():

        strategy_exposure[
            record["strategy"]
        ] += record["market_value"]

    strategy_limits = {
        strategy: equity * min(
            budgets[strategy],
            config.max_strategy_weight,
        )
        for strategy in sorted(budgets)
    }

    initial_strategy_exposure = dict(
        strategy_exposure
    )

    initial_exposure = exposure
    initial_cash = cash

    occupied = set(holdings)

    proposals = []
    decisions = []

    def result(status, validated, violations=()):

        return {
            "status": status,
            "allocation_validated": validated,
            "decision_date": decision_date,
            "budget_as_of": budget_as_of,
            "account_equity": equity,
            "initial_cash": initial_cash,
            "remaining_cash": cash,
            "initial_exposure": initial_exposure,
            "final_exposure": exposure,
            "strategy_budgets": dict(
                sorted(budgets.items())
            ),
            "strategy_limits": strategy_limits,
            "initial_strategy_exposure":
                initial_strategy_exposure,
            "final_strategy_exposure":
                dict(strategy_exposure),
            "proposals": proposals,
            "decisions": decisions,
            "violations": list(violations),
            "evidence_scope": "SYNTHETIC_FIXTURE_ONLY",
            **_flags(),
        }

    violations = []

    if len(occupied) > config.max_positions:
        violations.append("EXISTING_POSITION_COUNT")

    if exposure > (
        equity * config.max_total_exposure
        + epsilon
    ):
        violations.append("EXISTING_TOTAL_EXPOSURE")

    if cash < (
        equity * config.minimum_cash_weight
        - epsilon
    ):
        violations.append("EXISTING_CASH_RESERVE")

    for symbol, record in sorted(
        holdings.items()
    ):

        if record["market_value"] > (
            equity * config.max_position_weight
            + epsilon
        ):

            violations.append(
                "EXISTING_POSITION_LIMIT:" + symbol
            )

    for strategy in sorted(budgets):

        if strategy_exposure[strategy] > (
            strategy_limits[strategy] + epsilon
        ):

            violations.append(
                "EXISTING_STRATEGY_LIMIT:" + strategy
            )

    if violations:

        return result(
            "EXISTING_PORTFOLIO_OUTSIDE_LIMITS",
            False,
            violations,
        )

    ordered = sorted(
        candidates,
        key=lambda item: (
            item.rank,
            -budgets[item.strategy],
            item.strategy,
            item.symbol,
            item.signal_date,
        ),
    )

    for candidate in ordered:

        record = {
            "symbol": candidate.symbol,
            "strategy": candidate.strategy,
            "signal_date": candidate.signal_date,
            "rank": candidate.rank,
            "requested_allocation":
                float(candidate.requested_allocation),
            "approved_allocation": 0.0,
            "allocation_approved": False,
            "reason": None,
            "execution_authorized": False,
        }

        decisions.append(record)

        if not candidate.approved:

            record["reason"] = "CANDIDATE_NOT_APPROVED"
            continue

        if candidate.symbol in occupied:

            record["reason"] = (
                "SYMBOL_ALREADY_ALLOCATED_OR_HELD"
            )

            continue

        if len(occupied) >= config.max_positions:

            record["reason"] = "POSITION_COUNT_LIMIT"
            continue

        strategy = candidate.strategy

        remaining_strategy_budget = max(
            0.0,
            strategy_limits[strategy]
            - strategy_exposure[strategy],
        )

        remaining_exposure = max(
            0.0,
            equity * config.max_total_exposure
            - exposure,
        )

        spendable_cash = max(
            0.0,
            cash - equity * config.minimum_cash_weight,
        )

        allocation = min(
            float(candidate.requested_allocation),
            remaining_strategy_budget,
            remaining_exposure,
            spendable_cash,
            equity * config.max_position_weight,
        )

        if allocation <= epsilon:

            record["reason"] = (
                "NO_AVAILABLE_ALLOCATION"
            )

            continue

        cash -= allocation
        exposure += allocation

        strategy_exposure[
            strategy
        ] += allocation

        occupied.add(candidate.symbol)

        record.update({
            "approved_allocation": allocation,
            "allocation_approved": True,
            "reason": (
                "FULL_ALLOCATION"
                if abs(
                    allocation
                    - candidate.requested_allocation
                ) <= epsilon
                else "ALLOCATION_REDUCED"
            ),
        })

        proposals.append({
            "symbol": candidate.symbol,
            "strategy": strategy,
            "signal_date": candidate.signal_date,
            "rank": candidate.rank,
            "allocation_ceiling": allocation,
            "execution_authorized": False,
        })

    total_allocated = fsum(
        item["allocation_ceiling"]
        for item in proposals
    )

    checks = {
        "shared_cash_reconciliation": (
            abs(
                initial_cash - total_allocated - cash
            ) <= epsilon
        ),
        "exposure_reconciliation": (
            abs(
                initial_exposure
                + total_allocated
                - exposure
            ) <= epsilon
        ),
        "equity_reconciliation": (
            abs(cash + exposure - equity) <= epsilon
        ),
        "strategy_exposure_reconciliation": (
            abs(
                fsum(strategy_exposure.values())
                - exposure
            ) <= epsilon
        ),
        "no_leverage": cash >= -epsilon,
        "cash_reserve": (
            cash >= (
                equity * config.minimum_cash_weight
                - epsilon
            )
        ),
        "total_exposure": (
            exposure <= (
                equity * config.max_total_exposure
                + epsilon
            )
        ),
        "strategy_limits": all(
            strategy_exposure[name]
            <= strategy_limits[name] + epsilon
            for name in budgets
        ),
        "position_limits": all(
            item["allocation_ceiling"]
            <= equity * config.max_position_weight
            + epsilon
            for item in proposals
        ),
        "position_count": (
            len(occupied) <= config.max_positions
        ),
        "unique_symbols": (
            len({
                item["symbol"]
                for item in proposals
            }) == len(proposals)
        ),
        "no_existing_symbol_overlap": all(
            item["symbol"] not in holdings
            for item in proposals
        ),
        "approved_candidates_only": all(
            any(
                candidate.approved
                and candidate.symbol == item["symbol"]
                and candidate.strategy == item["strategy"]
                and candidate.signal_date == item["signal_date"]
                and candidate.rank == item["rank"]
                and item["allocation_ceiling"]
                    <= candidate.requested_allocation
                    + epsilon
                for candidate in candidates
            )
            for item in proposals
        ),
    }

    if not all(checks.values()):

        raise RuntimeError(
            "Final strategy allocation validation failed"
        )

    output = result(
        "ALLOCATION_COMPLETE"
        if proposals
        else "NO_NEW_ALLOCATION",
        True,
    )

    output["constraint_checks"] = checks

    return output
