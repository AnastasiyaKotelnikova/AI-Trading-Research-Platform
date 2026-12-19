import unittest

from decimal import Decimal as D

from app.research_execution_costs import (
    ExecutionCostConfig,
    calculate_execution_price,
    calculate_fill,
    affordable_shares,
    reconcile_round_trip,
)


class ExecutionCostAcceptance(unittest.TestCase):

    def test_01_zero_cost_buy(self):
        fill = calculate_fill(
            "BUY", 100, 10, ExecutionCostConfig()
        )

        self.assertEqual(fill.execution_price, D("100"))
        self.assertEqual(fill.cash_flow, D("-1000"))
        self.assertEqual(fill.total_execution_cost, D("0"))

    def test_02_zero_cost_sell(self):
        fill = calculate_fill(
            "SELL", 110, 10, ExecutionCostConfig()
        )

        self.assertEqual(fill.cash_flow, D("1100"))

    def test_03_adverse_buy_slippage(self):
        config = ExecutionCostConfig(
            buy_slippage_bps=25
        )

        fill = calculate_fill("BUY", 100, 10, config)

        self.assertEqual(fill.execution_price, D("100.25"))
        self.assertEqual(fill.slippage_cost, D("2.50"))

    def test_04_adverse_sell_slippage(self):
        config = ExecutionCostConfig(
            sell_slippage_bps=25
        )

        fill = calculate_fill("SELL", 100, 10, config)

        self.assertEqual(fill.execution_price, D("99.75"))
        self.assertEqual(fill.slippage_cost, D("2.50"))

    def test_05_asymmetric_slippage(self):
        config = ExecutionCostConfig(
            buy_slippage_bps=10,
            sell_slippage_bps=30,
        )

        self.assertEqual(
            calculate_execution_price("BUY", 100, config),
            D("100.10"),
        )

        self.assertEqual(
            calculate_execution_price("SELL", 100, config),
            D("99.70"),
        )

    def test_06_notional_commission(self):
        config = ExecutionCostConfig(
            commission_bps=10
        )

        fill = calculate_fill("BUY", 100, 10, config)

        self.assertEqual(fill.commission, D("1"))

    def test_07_commission_on_actual_fill(self):
        config = ExecutionCostConfig(
            buy_slippage_bps=100,
            commission_bps=10,
        )

        fill = calculate_fill("BUY", 100, 10, config)

        self.assertEqual(
            fill.execution_notional, D("1010")
        )

        self.assertEqual(fill.commission, D("1.01"))

    def test_08_per_share_commission(self):
        config = ExecutionCostConfig(
            commission_per_share="0.005"
        )

        fill = calculate_fill("BUY", 100, 100, config)

        self.assertEqual(fill.commission, D("0.5"))

    def test_09_fixed_order_fee(self):
        config = ExecutionCostConfig(
            fixed_order_fee="1.25"
        )

        fill = calculate_fill("BUY", 100, 10, config)

        self.assertEqual(fill.commission, D("1.25"))

    def test_10_minimum_order_fee(self):
        config = ExecutionCostConfig(
            commission_per_share="0.005",
            minimum_order_fee=1,
        )

        fill = calculate_fill("BUY", 100, 10, config)

        self.assertEqual(fill.commission, D("1"))

    def test_11_minimum_fee_not_additive(self):
        config = ExecutionCostConfig(
            commission_per_share="0.10",
            minimum_order_fee=1,
        )

        fill = calculate_fill("BUY", 100, 20, config)

        self.assertEqual(fill.commission, D("2"))

    def test_12_combined_commissions(self):
        config = ExecutionCostConfig(
            commission_bps=10,
            commission_per_share="0.01",
            fixed_order_fee="0.50",
        )

        fill = calculate_fill("BUY", 100, 10, config)

        self.assertEqual(fill.commission, D("1.60"))

    def test_13_buy_cash_accounting(self):
        config = ExecutionCostConfig(
            buy_slippage_bps=25,
            fixed_order_fee=1,
        )

        fill = calculate_fill("BUY", 100, 10, config)

        self.assertEqual(fill.cash_flow, D("-1003.50"))

        self.assertEqual(
            fill.total_execution_cost, D("3.50")
        )

    def test_14_sell_cash_accounting(self):
        config = ExecutionCostConfig(
            sell_slippage_bps=25,
            fixed_order_fee=1,
        )

        fill = calculate_fill("SELL", 100, 10, config)

        self.assertEqual(fill.cash_flow, D("996.50"))

    def test_15_whole_share_sizing(self):
        self.assertEqual(
            affordable_shares(
                100, 1050, 1050, ExecutionCostConfig()
            ),
            10,
        )

    def test_16_cash_constraint(self):
        self.assertEqual(
            affordable_shares(
                100, 450, 1000, ExecutionCostConfig()
            ),
            4,
        )

    def test_17_allocation_constraint(self):
        self.assertEqual(
            affordable_shares(
                100, 1000, 450, ExecutionCostConfig()
            ),
            4,
        )

    def test_18_fee_inclusive_sizing(self):
        config = ExecutionCostConfig(
            fixed_order_fee=1
        )

        self.assertEqual(
            affordable_shares(
                100, 1000, 1000, config
            ),
            9,
        )

    def test_19_slippage_inclusive_sizing(self):
        config = ExecutionCostConfig(
            buy_slippage_bps=25
        )

        self.assertEqual(
            affordable_shares(
                100, 1000, 1000, config
            ),
            9,
        )

    def test_20_exact_budget_boundary(self):
        config = ExecutionCostConfig(
            buy_slippage_bps=25,
            fixed_order_fee=1,
        )

        self.assertEqual(
            affordable_shares(
                100, "1003.50", "1003.50", config
            ),
            10,
        )

    def test_21_insufficient_capital(self):
        config = ExecutionCostConfig(
            fixed_order_fee=1
        )

        self.assertEqual(
            affordable_shares(
                100, 100, 100, config
            ),
            0,
        )

    def test_22_zero_budget(self):
        self.assertEqual(
            affordable_shares(
                100, 0, 1000, ExecutionCostConfig()
            ),
            0,
        )

    def test_23_maximal_affordable_quantity(self):
        config = ExecutionCostConfig(
            buy_slippage_bps=17,
            commission_bps=3,
            commission_per_share="0.005",
            minimum_order_fee="1",
        )

        for budget in [10, 100, 1000, 7000, 100000]:
            with self.subTest(budget=budget):

                shares = affordable_shares(
                    "13.27", budget, budget, config
                )

                if shares:
                    fill = calculate_fill(
                        "BUY", "13.27", shares, config
                    )

                    self.assertLessEqual(
                        -fill.cash_flow, D(budget)
                    )

                next_fill = calculate_fill(
                    "BUY", "13.27", shares + 1, config
                )

                self.assertGreater(
                    -next_fill.cash_flow, D(budget)
                )

    def test_24_round_trip_reconciliation(self):
        config = ExecutionCostConfig(
            buy_slippage_bps=25,
            sell_slippage_bps=25,
            fixed_order_fee=1,
        )

        entry = calculate_fill(
            "BUY", 100, 10, config
        )

        exit = calculate_fill(
            "SELL", 110, 10, config
        )

        result = reconcile_round_trip(entry, exit)

        self.assertEqual(
            result.reference_profit, D("100")
        )

        self.assertEqual(
            result.total_slippage, D("5.25")
        )

        self.assertEqual(
            result.total_commission, D("2")
        )

        self.assertEqual(
            result.total_execution_cost, D("7.25")
        )

        self.assertEqual(
            result.net_profit, D("92.75")
        )

        self.assertEqual(
            result.net_profit,
            result.reference_profit
            - result.total_execution_cost,
        )

    def test_25_flat_price_round_trip_loss(self):
        config = ExecutionCostConfig(
            buy_slippage_bps=25,
            sell_slippage_bps=25,
            fixed_order_fee=1,
        )

        entry = calculate_fill(
            "BUY", 100, 10, config
        )

        exit = calculate_fill(
            "SELL", 100, 10, config
        )

        result = reconcile_round_trip(entry, exit)

        self.assertEqual(
            result.net_profit, D("-7")
        )

    def test_26_split_quantity_reconciliation(self):
        config = ExecutionCostConfig()

        entry = calculate_fill(
            "BUY", 100, 10, config
        )

        exit = calculate_fill(
            "SELL", 50, 20, config
        )

        result = reconcile_round_trip(entry, exit)

        self.assertEqual(result.net_profit, D("0"))

    def test_27_invalid_prices(self):
        for value in [
            0, -1, True, "NaN", "Infinity", None
        ]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    calculate_fill(
                        "BUY", value, 1,
                        ExecutionCostConfig()
                    )

    def test_28_invalid_share_quantity(self):
        for shares in [0, -1, 1.5, True]:
            with self.subTest(shares=shares):
                with self.assertRaises(ValueError):
                    calculate_fill(
                        "BUY", 100, shares,
                        ExecutionCostConfig()
                    )

    def test_29_invalid_cost_configuration(self):
        for value in [
            -1, True, "NaN", "Infinity", 10000
        ]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    ExecutionCostConfig(
                        buy_slippage_bps=value
                    )

        with self.assertRaises(ValueError):
            ExecutionCostConfig(
                commission_per_share=-1
            )

    def test_30_invalid_cash_or_allocation(self):
        for cash, allocation in [
            (-1, 1000),
            (1000, -1),
            ("NaN", 1000),
        ]:
            with self.subTest(
                cash=cash, allocation=allocation
            ):
                with self.assertRaises(ValueError):
                    affordable_shares(
                        100, cash, allocation,
                        ExecutionCostConfig()
                    )

    def test_31_invalid_execution_side(self):
        with self.assertRaises(ValueError):
            calculate_fill(
                "SHORT", 100, 10,
                ExecutionCostConfig()
            )

    def test_32_invalid_round_trip_order(self):
        fill = calculate_fill(
            "BUY", 100, 10,
            ExecutionCostConfig()
        )

        with self.assertRaises(ValueError):
            reconcile_round_trip(fill, fill)

    def test_33_decimal_precision(self):
        config = ExecutionCostConfig(
            buy_slippage_bps=1
        )

        fill = calculate_fill(
            "BUY", "13.123456", 3, config
        )

        self.assertEqual(
            fill.execution_price,
            D("13.1247683456"),
        )

    def test_34_deterministic_execution(self):
        config = ExecutionCostConfig(
            buy_slippage_bps=25,
            commission_bps=10,
        )

        self.assertEqual(
            calculate_fill("BUY", 100, 10, config),
            calculate_fill("BUY", 100, 10, config),
        )

    def test_35_negative_net_sell_proceeds_visible(self):
        config = ExecutionCostConfig(
            fixed_order_fee=5
        )

        fill = calculate_fill(
            "SELL", 1, 1, config
        )

        self.assertEqual(fill.cash_flow, D("-4"))

    def test_36_net_return_uses_actual_invested_cash(self):
        config = ExecutionCostConfig(
            fixed_order_fee=1
        )

        entry = calculate_fill(
            "BUY", 100, 1, config
        )

        exit = calculate_fill(
            "SELL", 110, 1, config
        )

        result = reconcile_round_trip(entry, exit)

        self.assertEqual(result.net_profit, D("8"))

        self.assertEqual(
            result.net_return_pct,
            D("8") / D("101") * D("100"),
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
