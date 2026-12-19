"""O6-E provisional Fidelity accounting for synthetic research only.

Purchases have zero commission and zero assessment. Sales have zero
commission and one assessment per modeled filled sell order.
"""
from dataclasses import asdict, dataclass, replace
from decimal import Decimal, ROUND_CEILING

from app.research_execution_costs import (
    ExecutionCostConfig, ExecutionFill, affordable_shares,
    calculate_fill as base_fill, reconcile_round_trip as base_reconcile,
    nonnegative_value,
)

RATE = Decimal("0.03")
CENT = Decimal("0.01")
ZERO = Decimal("0")
COST_SCENARIOS = (5, 10, 25, 50)
FEE_POLICY = {
    "reference": "FIDELITY_PROVISIONAL",
    "commission_usd_per_order": "0",
    "sell_assessment_usd_per_1000_executed_notional": "0.03",
    "rounding": "CEILING_TO_CENT_PER_EXECUTED_SELL_ORDER",
    "purchase_assessment_usd": "0",
    "separate_sec_or_finra_fees": False,
    "primary_slippage_bps_per_side": 10,
    "sensitivity_bps_per_side": list(COST_SCENARIOS),
    "empirical_cost_calibration_required": True,
    "scope": "SYNTHETIC_FIXTURE_ONLY",
}


@dataclass(frozen=True)
class FidelityCostConfig(ExecutionCostConfig):
    sell_side_assessment_usd_per_1000: Decimal = RATE

    def __post_init__(self):
        super().__post_init__()
        rate = nonnegative_value(self.sell_side_assessment_usd_per_1000)
        if rate != RATE:
            raise ValueError("Unapproved assessment rate")
        object.__setattr__(self, "sell_side_assessment_usd_per_1000", rate)
        if any(getattr(self, name) != ZERO for name in (
            "commission_bps", "commission_per_share", "fixed_order_fee",
            "minimum_order_fee",
        )):
            raise ValueError("Separate commissions/fees prohibited")


@dataclass(frozen=True)
class FidelityFill(ExecutionFill):
    sell_side_assessment: Decimal


def scenario_costs(bps):
    if type(bps) is not int or bps not in COST_SCENARIOS:
        raise ValueError("Unapproved cost scenario")
    return FidelityCostConfig(buy_slippage_bps=bps, sell_slippage_bps=bps)


def sell_assessment(executed_notional):
    notional = nonnegative_value(executed_notional)
    return (notional * RATE / Decimal("1000")).quantize(
        CENT, rounding=ROUND_CEILING
    )


def calculate_fill(side, reference_price, shares, config):
    if not isinstance(config, FidelityCostConfig):
        raise TypeError("Expected FidelityCostConfig")
    fill = base_fill(side, reference_price, shares, config)
    fee = sell_assessment(fill.execution_notional) if side == "SELL" else ZERO
    fields = asdict(fill)
    fields["total_execution_cost"] += fee
    fields["cash_flow"] -= fee
    return FidelityFill(**fields, sell_side_assessment=fee)


def reconcile_round_trip(entry, exit):
    if not isinstance(entry, FidelityFill) or not isinstance(exit, FidelityFill):
        raise TypeError("Expected Fidelity fills")
    accounting = base_reconcile(entry, exit)
    return replace(accounting, total_execution_cost=(
        entry.total_execution_cost + exit.total_execution_cost
    ))
