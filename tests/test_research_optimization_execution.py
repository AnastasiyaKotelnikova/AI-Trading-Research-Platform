import copy
import unittest

from dataclasses import replace
from math import fsum

from app.research_portfolio_optimizer import (
    PortfolioOptimizationConfig,
)

from app.research_optimization_execution import (
    plan_optimized_allocation,
)


class OptimizationExecutionAcceptance(
    unittest.TestCase
):

    def setUp(self):

        self.returns = {
            "A": 0.12,
            "B": 0.10,
            "C": 0.08,
        }

        self.covariance = {
            a: {
                b: 0.04 if a == b else 0.0
                for b in self.returns
            }
            for a in self.returns
        }

        self.sectors = {
            "A": "TECH",
            "B": "TECH",
            "C": "HEALTH",
        }

        self.config = PortfolioOptimizationConfig(
            allocation_steps=10,
            max_position_weight=0.40,
            max_sector_weight=0.50,
            minimum_cash_weight=0.10,
            target_annual_volatility=0.15,
        )

        self.inputs = {
            "expected_returns": self.returns,
            "covariance": self.covariance,
            "sectors": self.sectors,
            "prices": {
                s: 100.0 for s in self.returns
            },
            "existing_shares": {},
            "available_cash": 10000.0,
            "approved_candidates": {
                s: True for s in self.returns
            },
            "config": self.config,
            "fixture_mode": True,
        }

    def plan(self, **changes):

        values = dict(self.inputs)

        values.update(changes)

        return plan_optimized_allocation(
            **values
        )

    def test_01_actual_purchases_proposed(self):

        result = self.plan()

        self.assertTrue(
            result["allocation_validated"]
        )

        self.assertGreater(
            len(result["purchases"]), 0
        )

    def test_02_whole_shares(self):

        result = self.plan()

        for item in result["purchases"]:

            self.assertIs(
                type(item["shares"]), int
            )

            self.assertGreater(
                item["shares"], 0
            )

    def test_03_cash_reconciliation(self):

        result = self.plan(
            commission_per_purchase=2.0
        )

        debit = fsum(
            item["cash_debit"]
            for item in result["purchases"]
        )

        self.assertAlmostEqual(
            10000 - debit,
            result["final"]["cash"],
        )

    def test_04_transaction_costs(self):

        result = self.plan(
            commission_per_purchase=2.0,
            slippage_bps=25.0,
        )

        self.assertGreater(
            result["total_transaction_cost"],
            0,
        )

        self.assertAlmostEqual(
            result["initial"]["equity"]
            - result["total_transaction_cost"],
            result["final"]["equity"],
        )

    def test_05_slippage(self):

        result = self.plan(
            slippage_bps=50.0
        )

        self.assertTrue(
            result["purchases"]
        )

        for item in result["purchases"]:

            self.assertAlmostEqual(
                item["fill_price"], 100.5
            )

    def test_06_cash_reserve(self):

        result = self.plan(
            commission_per_purchase=5.0,
            slippage_bps=100.0,
        )

        self.assertGreaterEqual(
            result["final"]["cash_weight"],
            0.10 - 1e-10,
        )

    def test_07_position_limit(self):

        result = self.plan(
            commission_per_purchase=10.0
        )

        self.assertTrue(all(
            w <= 0.40 + 1e-10
            for w in result[
                "final"
            ]["weights"].values()
        ))

    def test_08_sector_limit(self):

        result = self.plan(
            commission_per_purchase=10.0
        )

        self.assertLessEqual(
            result["final"][
                "sector_weights"
            ]["TECH"],
            0.50 + 1e-10,
        )

    def test_09_portfolio_volatility(self):

        result = self.plan(
            commission_per_purchase=10.0
        )

        self.assertLessEqual(
            result["final"][
                "annualized_volatility"
            ],
            0.15 + 1e-10,
        )

    def test_10_existing_holdings_preserved(self):

        result = self.plan(
            existing_shares={"A": 10},
            available_cash=9000.0,
        )

        self.assertGreaterEqual(
            result["final_shares"]["A"], 10
        )

        self.assertEqual(
            result["initial_shares"]["A"], 10
        )

    def test_11_existing_holdings_reduce_purchase(self):

        baseline = self.plan()

        existing = self.plan(
            existing_shares={"A": 10},
            available_cash=9000.0,
        )

        def purchased(result):

            return sum(
                item["shares"]
                for item in result["purchases"]
                if item["symbol"] == "A"
            )

        self.assertLess(
            purchased(existing),
            purchased(baseline),
        )

    def test_12_unapproved_candidate(self):

        result = self.plan(
            approved_candidates={
                "A": False,
                "B": True,
                "C": True,
            }
        )

        self.assertEqual(
            result["final_shares"]["A"], 0
        )

    def test_13_all_candidates_unapproved(self):

        result = self.plan(
            approved_candidates={
                s: False for s in self.returns
            }
        )

        self.assertEqual(
            result["purchases"], []
        )

        self.assertEqual(
            result["final"]["cash"], 10000.0
        )

    def test_14_existing_limit_violation(self):

        result = self.plan(
            existing_shares={"A": 90},
            available_cash=1000.0,
        )

        self.assertEqual(
            result["status"],
            "EXISTING_PORTFOLIO_OUTSIDE_LIMITS",
        )

        self.assertEqual(
            result["purchases"], []
        )

        self.assertFalse(
            result["allocation_validated"]
        )

    def test_15_insufficient_whole_share_cash(self):

        result = self.plan(
            available_cash=50.0
        )

        self.assertEqual(
            result["purchases"], []
        )

        self.assertEqual(
            result["final"]["cash"], 50.0
        )

    def test_16_excessive_commission(self):

        result = self.plan(
            commission_per_purchase=10001.0
        )

        self.assertEqual(
            result["purchases"], []
        )

        self.assertEqual(
            result["final"]["cash"], 10000.0
        )

    def test_17_optimizer_search_failure(self):

        result = self.plan(
            config=replace(
                self.config,
                max_search_nodes=1,
            )
        )

        self.assertEqual(
            result["status"],
            "OPTIMIZER_INCOMPLETE",
        )

        self.assertFalse(
            result["allocation_validated"]
        )

        self.assertEqual(
            result["purchases"], []
        )

    def test_18_missing_price(self):

        with self.assertRaises(ValueError):

            self.plan(
                prices={"A": 100.0}
            )

    def test_19_invalid_price(self):

        with self.assertRaises(ValueError):

            self.plan(
                prices={
                    "A": 0,
                    "B": 100,
                    "C": 100,
                }
            )

    def test_20_unknown_existing_holding(self):

        with self.assertRaises(ValueError):

            self.plan(
                existing_shares={"UNKNOWN": 1}
            )

    def test_21_invalid_existing_shares(self):

        for quantity in (
            -1, 1.5, True
        ):

            with self.subTest(
                quantity=quantity
            ):

                with self.assertRaises(
                    ValueError
                ):

                    self.plan(
                        existing_shares={
                            "A": quantity
                        }
                    )

    def test_22_missing_approval(self):

        with self.assertRaises(ValueError):

            self.plan(
                approved_candidates={
                    "A": True
                }
            )

    def test_23_invalid_approval(self):

        with self.assertRaises(ValueError):

            self.plan(
                approved_candidates={
                    "A": "YES",
                    "B": True,
                    "C": True,
                }
            )

    def test_24_invalid_cash(self):

        for value in (
            -1, float("nan"), True
        ):

            with self.subTest(value=value):

                with self.assertRaises(
                    ValueError
                ):

                    self.plan(
                        available_cash=value
                    )

    def test_25_invalid_transaction_costs(self):

        for changes in (
            {"commission_per_purchase": -1},
            {"slippage_bps": -1},
            {"slippage_bps": 10001},
        ):

            with self.subTest(
                changes=changes
            ):

                with self.assertRaises(
                    ValueError
                ):

                    self.plan(**changes)

    def test_26_deterministic(self):

        self.assertEqual(
            self.plan(),
            self.plan(),
        )

    def test_27_input_not_modified(self):

        before = copy.deepcopy(
            self.inputs
        )

        self.plan()

        self.assertEqual(
            self.inputs, before
        )

    def test_28_synthetic_only(self):

        with self.assertRaises(
            PermissionError
        ):

            self.plan(
                fixture_mode=False
            )

    def test_29_authorizations_disabled(self):

        result = self.plan()

        self.assertTrue(
            result["research_only"]
        )

        for key in (
            "historical_data_certified",
            "economic_acceptance",
            "execution_authorized",
            "production_authorized",
            "paper_trading_authorized",
            "live_trading_authorized",
        ):

            self.assertIs(
                result[key], False
            )

        for item in result["purchases"]:

            self.assertIs(
                item["execution_authorized"],
                False,
            )

    def test_30_post_cost_target_limit(self):

        result = self.plan(
            commission_per_purchase=10.0,
            slippage_bps=100.0,
        )

        self.assertTrue(
            result["purchases"]
        )

        for symbol in self.returns:

            self.assertLessEqual(
                result["final"]["weights"][
                    symbol
                ],
                result["optimizer_result"][
                    "weights"
                ][symbol] + 1e-10,
            )

    def test_31_final_constraint_validation(self):

        result = self.plan(
            commission_per_purchase=10.0,
            slippage_bps=50.0,
        )

        self.assertTrue(all(
            result["final"][
                "constraint_checks"
            ].values()
        ))

    def test_32_position_count(self):

        result = self.plan(
            config=replace(
                self.config,
                max_positions=1,
            )
        )

        self.assertLessEqual(
            sum(
                q > 0
                for q in result[
                    "final_shares"
                ].values()
            ),
            1,
        )

    def test_33_share_reconciliation(self):

        result = self.plan(
            existing_shares={"A": 10},
            available_cash=9000.0,
        )

        for symbol in self.returns:

            purchased = sum(
                item["shares"]
                for item in result["purchases"]
                if item["symbol"] == symbol
            )

            self.assertEqual(
                result["initial_shares"][symbol]
                + purchased,
                result["final_shares"][symbol],
            )

    def test_34_negative_expected_returns(self):

        result = self.plan(
            expected_returns={
                s: -0.1 for s in self.returns
            }
        )

        self.assertEqual(
            result["purchases"], []
        )

        self.assertEqual(
            result["final"]["cash"], 10000.0
        )

    def test_35_cost_reduces_executable_size(self):

        baseline = self.plan()

        costly = self.plan(
            commission_per_purchase=50.0,
            slippage_bps=100.0,
        )

        self.assertLess(
            sum(costly["final_shares"].values()),
            sum(baseline["final_shares"].values()),
        )

    def test_36_no_forced_sales(self):

        result = self.plan(
            expected_returns={
                s: -0.1 for s in self.returns
            },
            existing_shares={"A": 10},
            available_cash=9000.0,
        )

        self.assertEqual(
            result["final_shares"]["A"], 10
        )

        self.assertEqual(
            result["purchases"], []
        )


if __name__ == "__main__":

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(
        OptimizationExecutionAcceptance
    )

    if suite.countTestCases() != 36:
        raise RuntimeError(
            "Unexpected acceptance inventory"
        )

    result = unittest.TextTestRunner(
        verbosity=2
    ).run(suite)

    print(
        "Executed execution planning tests:",
        result.testsRun,
    )

    raise SystemExit(
        0 if result.wasSuccessful() else 1
    )
