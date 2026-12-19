"""Research-only transaction execution cost accounting.

Pure deterministic accounting functions.

No market-data downloads, model loading, order submission,
production integration or file writes.

Slippage represents an adverse execution assumption,
not an observed historical fill.
"""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_FLOOR


ZERO = Decimal("0")
ONE = Decimal("1")
BPS = Decimal("10000")


def decimal_value(value):
    if isinstance(value, bool):
        raise ValueError("Boolean numeric input")

    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError("Invalid numeric input") from exc

    if not result.is_finite():
        raise ValueError("Nonfinite numeric input")

    return result


def positive_price(value):
    result = decimal_value(value)

    if result <= ZERO:
        raise ValueError("Price must be positive")

    return result


def nonnegative_value(value):
    result = decimal_value(value)

    if result < ZERO:
        raise ValueError("Negative numeric input")

    return result


def validate_shares(shares):
    if (
        not isinstance(shares, int)
        or isinstance(shares, bool)
        or shares < 1
    ):
        raise ValueError("Expected positive whole-share quantity")


@dataclass(frozen=True)
class ExecutionCostConfig:
    buy_slippage_bps: Decimal = ZERO
    sell_slippage_bps: Decimal = ZERO
    commission_bps: Decimal = ZERO
    commission_per_share: Decimal = ZERO
    fixed_order_fee: Decimal = ZERO
    minimum_order_fee: Decimal = ZERO

    def __post_init__(self):
        for name in (
            "buy_slippage_bps",
            "sell_slippage_bps",
            "commission_bps",
            "commission_per_share",
            "fixed_order_fee",
            "minimum_order_fee",
        ):
            value = nonnegative_value(
                getattr(self, name)
            )

            object.__setattr__(self, name, value)

        for name in (
            "buy_slippage_bps",
            "sell_slippage_bps",
            "commission_bps",
        ):
            if getattr(self, name) >= BPS:
                raise ValueError(
                    f"{name} must be below 10000 basis points"
                )


@dataclass(frozen=True)
class ExecutionFill:
    side: str
    shares: int
    reference_price: Decimal
    execution_price: Decimal
    reference_notional: Decimal
    execution_notional: Decimal
    slippage_cost: Decimal
    commission: Decimal
    total_execution_cost: Decimal
    cash_flow: Decimal


def validate_config(config):
    if not isinstance(config, ExecutionCostConfig):
        raise TypeError("Expected ExecutionCostConfig")


def calculate_execution_price(
    side,
    reference_price,
    config,
):
    validate_config(config)

    price = positive_price(reference_price)

    if side == "BUY":
        return price * (
            ONE + config.buy_slippage_bps / BPS
        )

    if side == "SELL":
        return price * (
            ONE - config.sell_slippage_bps / BPS
        )

    raise ValueError("Unsupported execution side")


def calculate_fill(
    side,
    reference_price,
    shares,
    config,
):
    """Calculate one modeled execution and its cash impact.

    Positive cash_flow represents cash received.
    Negative cash_flow represents cash spent.

    The minimum order fee is a floor on combined commissions
    and fixed fees, not an additional charge.
    """

    validate_config(config)
    validate_shares(shares)

    reference = positive_price(reference_price)

    execution = calculate_execution_price(
        side,
        reference,
        config,
    )

    reference_notional = reference * shares
    execution_notional = execution * shares

    commission = max(
        config.minimum_order_fee,
        execution_notional * config.commission_bps / BPS
        + config.commission_per_share * shares
        + config.fixed_order_fee,
    )

    if side == "BUY":
        slippage = (
            execution_notional - reference_notional
        )

        cash_flow = -(
            execution_notional + commission
        )

    else:
        slippage = (
            reference_notional - execution_notional
        )

        cash_flow = (
            execution_notional - commission
        )

    return ExecutionFill(
        side=side,
        shares=shares,
        reference_price=reference,
        execution_price=execution,
        reference_notional=reference_notional,
        execution_notional=execution_notional,
        slippage_cost=slippage,
        commission=commission,
        total_execution_cost=slippage + commission,
        cash_flow=cash_flow,
    )


def affordable_shares(
    reference_price,
    available_cash,
    allocation_budget,
    config,
):
    """Largest whole-share quantity within both cash limits.

    Includes adverse entry slippage and all entry fees.
    Uses monotonic binary search rather than estimating fees.
    """

    validate_config(config)

    price = positive_price(reference_price)

    cash = nonnegative_value(available_cash)
    allocation = nonnegative_value(allocation_budget)

    budget = min(cash, allocation)

    if budget == ZERO:
        return 0

    execution_price = calculate_execution_price(
        "BUY",
        price,
        config,
    )

    upper = int(
        (budget / execution_price).to_integral_value(
            rounding=ROUND_FLOOR
        )
    )

    lower = 0

    while lower < upper:
        middle = (lower + upper + 1) // 2

        fill = calculate_fill(
            "BUY",
            price,
            middle,
            config,
        )

        required_cash = -fill.cash_flow

        if required_cash <= budget:
            lower = middle
        else:
            upper = middle - 1

    return lower


@dataclass(frozen=True)
class RoundTripAccounting:
    reference_profit: Decimal
    execution_profit_before_commission: Decimal
    total_slippage: Decimal
    total_commission: Decimal
    total_execution_cost: Decimal
    net_profit: Decimal
    net_return_pct: Decimal


def reconcile_round_trip(entry, exit):
    """Reconcile a completed position without double-counting.

    Different entry and exit quantities are supported for
    positions affected by verified whole-share stock splits.

    Dividend entitlements and payments remain separate.
    """

    if not isinstance(entry, ExecutionFill):
        raise TypeError("Expected entry fill")

    if not isinstance(exit, ExecutionFill):
        raise TypeError("Expected exit fill")

    if entry.side != "BUY" or exit.side != "SELL":
        raise ValueError("Invalid round-trip execution sides")

    invested_cash = -entry.cash_flow

    if invested_cash <= ZERO:
        raise ValueError("Invalid invested cash")

    reference_profit = (
        exit.reference_notional
        - entry.reference_notional
    )

    execution_profit = (
        exit.execution_notional
        - entry.execution_notional
    )

    total_slippage = (
        entry.slippage_cost + exit.slippage_cost
    )

    total_commission = (
        entry.commission + exit.commission
    )

    total_cost = (
        total_slippage + total_commission
    )

    net_profit = (
        entry.cash_flow + exit.cash_flow
    )

    return RoundTripAccounting(
        reference_profit=reference_profit,
        execution_profit_before_commission=execution_profit,
        total_slippage=total_slippage,
        total_commission=total_commission,
        total_execution_cost=total_cost,
        net_profit=net_profit,
        net_return_pct=(
            net_profit / invested_cash * Decimal("100")
        ),
    )
