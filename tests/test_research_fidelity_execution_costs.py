"""Targeted O6-E arithmetic acceptance; no network or data files."""
from dataclasses import replace
from decimal import Decimal as D

import pytest

from app.research_execution_costs import (
    ExecutionCostConfig, calculate_fill as legacy_fill,
)
from app.research_fidelity_execution_costs import (
    FidelityCostConfig, calculate_fill, scenario_costs, sell_assessment,
    affordable_shares, reconcile_round_trip,
)


@pytest.mark.parametrize("notional,expected", [
    ("0", "0.00"), ("0.01", "0.01"), ("333.33", "0.01"),
    ("333.34", "0.02"), ("1000", "0.03"), ("1000.01", "0.04"),
    ("10000", "0.30"), ("10000.01", "0.31"),
])
def test_sell_assessment_round_up(notional, expected):
    assert sell_assessment(D(notional)) == D(expected)


@pytest.mark.parametrize("bps", [5, 10, 25, 50])
def test_all_scenarios_and_no_double_count(bps):
    cfg = scenario_costs(bps)
    legacy = ExecutionCostConfig(buy_slippage_bps=bps, sell_slippage_bps=bps)
    buy = calculate_fill("BUY", 100, 10, cfg)
    sell = calculate_fill("SELL", 110, 10, cfg)
    assert buy.commission == buy.sell_side_assessment == sell.commission == 0
    assert buy.cash_flow == legacy_fill("BUY", 100, 10, legacy).cash_flow
    assert affordable_shares(100, 1000, 1000, cfg) == affordable_shares(100, 1000, 1000, legacy)
    prior = legacy_fill("SELL", 110, 10, legacy)
    assert sell.sell_side_assessment == sell_assessment(sell.execution_notional)
    assert sell.cash_flow == prior.cash_flow - sell.sell_side_assessment
    accounting = reconcile_round_trip(buy, sell)
    assert accounting.net_profit == buy.cash_flow + sell.cash_flow
    assert accounting.total_commission == 0
    assert accounting.total_execution_cost == accounting.total_slippage + sell.sell_side_assessment
    assert accounting.net_profit == accounting.reference_profit - accounting.total_execution_cost


def test_sell_notional_is_execution_not_reference():
    sell = calculate_fill("SELL", D("1000.01"), 1, scenario_costs(10))
    assert sell.reference_notional > D("1000")
    assert sell.execution_notional < D("1000")
    assert sell.sell_side_assessment == D("0.03")


def test_each_sell_order_rounded_separately():
    cfg = scenario_costs(10)
    first = calculate_fill("SELL", 100, 1, cfg)
    second = calculate_fill("SELL", 100, 1, cfg)
    combined = calculate_fill("SELL", 100, 2, cfg)
    assert first.sell_side_assessment + second.sell_side_assessment == D("0.02")
    assert combined.sell_side_assessment == D("0.01")


def test_target_limit_effective_slippage_retains_fee():
    cfg = replace(scenario_costs(10), sell_slippage_bps=D("0"))
    fill = calculate_fill("SELL", 100, 10, cfg)
    assert fill.execution_price == D("100")
    assert fill.slippage_cost == 0
    assert fill.sell_side_assessment == D("0.03")


def test_split_quantities():
    cfg = scenario_costs(10)
    buy = calculate_fill("BUY", 100, 10, cfg)
    sell = calculate_fill("SELL", 50, 20, cfg)
    account = reconcile_round_trip(buy, sell)
    assert account.net_profit == buy.cash_flow + sell.cash_flow
    assert sell.sell_side_assessment == sell_assessment(sell.execution_notional)


@pytest.mark.parametrize("kwargs", [
    {"commission_bps": 1}, {"fixed_order_fee": 1},
    {"minimum_order_fee": 1}, {"commission_per_share": 1},
    {"sell_side_assessment_usd_per_1000": "0.04"},
])
def test_unapproved_or_additive_fee_rejected(kwargs):
    with pytest.raises(ValueError):
        FidelityCostConfig(**kwargs)


@pytest.mark.parametrize("bps", [0, 7, True, "10"])
def test_unapproved_scenario(bps):
    with pytest.raises(ValueError):
        scenario_costs(bps)


def test_legacy_path_unchanged():
    legacy = legacy_fill("SELL", 100, 10, ExecutionCostConfig())
    assert legacy.cash_flow == D("1000")
    assert legacy.total_execution_cost == 0
    with pytest.raises(TypeError):
        calculate_fill("SELL", 100, 10, ExecutionCostConfig())
