import copy
import unittest

from dataclasses import replace
from itertools import product
from math import fsum

from app.research_portfolio_optimizer import (
    PortfolioOptimizationConfig,
    optimize_research_portfolio,
)


class PortfolioOptimizationAcceptance(
    unittest.TestCase
):

    def setUp(self):

        self.returns = {
            "A": 0.12,
            "B": 0.10,
            "C": 0.08,
        }

        self.covariance = {
            "A": {
                "A": 0.04,
                "B": 0.01,
                "C": 0.00,
            },
            "B": {
                "A": 0.01,
                "B": 0.04,
                "C": 0.00,
            },
            "C": {
                "A": 0.00,
                "B": 0.00,
                "C": 0.04,
            },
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

    def run_optimizer(self, **changes):

        values = {
            "expected_returns": self.returns,
            "covariance": self.covariance,
            "sectors": self.sectors,
            "config": self.config,
            "fixture_mode": True,
        }

        values.update(changes)

        return optimize_research_portfolio(
            **values
        )

    def test_01_valid_allocation(self):

        result = self.run_optimizer()

        self.assertTrue(
            result["optimization_complete"]
        )

        self.assertTrue(
            result["allocation_validated"]
        )

        self.assertGreater(
            sum(result["weights"].values()), 0
        )

    def test_02_long_only(self):

        result = self.run_optimizer()

        self.assertTrue(all(
            weight >= 0
            for weight in result["weights"].values()
        ))

    def test_03_no_leverage(self):

        result = self.run_optimizer()

        self.assertLessEqual(
            sum(result["weights"].values()),
            1.0,
        )

    def test_04_cash_reserve(self):

        result = self.run_optimizer()

        self.assertGreaterEqual(
            result["cash_weight"],
            0.10 - 1e-10,
        )

    def test_05_position_limit(self):

        result = self.run_optimizer()

        self.assertTrue(all(
            weight <= 0.40 + 1e-10
            for weight in result["weights"].values()
        ))

    def test_06_sector_limit(self):

        result = self.run_optimizer()

        self.assertLessEqual(
            result["sector_weights"]["TECH"],
            0.50 + 1e-10,
        )

    def test_07_volatility_limit(self):

        result = self.run_optimizer()

        self.assertLessEqual(
            result["annualized_volatility"],
            0.15 + 1e-10,
        )

    def test_08_position_count(self):

        result = self.run_optimizer(
            config=replace(
                self.config,
                max_positions=1,
            )
        )

        self.assertLessEqual(
            sum(
                w > 0
                for w in result["weights"].values()
            ),
            1,
        )

    def test_09_cash_only_negative_returns(self):

        result = self.run_optimizer(
            expected_returns={
                symbol: -0.10
                for symbol in self.returns
            }
        )

        self.assertEqual(
            result["status"], "CASH_ONLY"
        )

        self.assertEqual(
            result["cash_weight"], 1.0
        )

    def test_10_cash_only_full_reserve(self):

        result = self.run_optimizer(
            config=replace(
                self.config,
                minimum_cash_weight=1.0,
            )
        )

        self.assertEqual(
            result["cash_weight"], 1.0
        )

    def test_11_tighter_volatility(self):

        result = self.run_optimizer(
            config=replace(
                self.config,
                target_annual_volatility=0.05,
            )
        )

        self.assertLessEqual(
            result["annualized_volatility"],
            0.05 + 1e-10,
        )

    def test_12_risk_aversion(self):

        low = self.run_optimizer(
            config=replace(
                self.config,
                risk_aversion=0,
            )
        )

        high = self.run_optimizer(
            config=replace(
                self.config,
                risk_aversion=100,
            )
        )

        self.assertLessEqual(
            high["annualized_variance"],
            low["annualized_variance"] + 1e-10,
        )

    def test_13_collective_diversification(self):

        result = self.run_optimizer()

        self.assertGreater(
            sum(
                w > 0
                for w in result["weights"].values()
            ),
            1,
        )

    def test_14_covariance_changes_allocation(self):

        config = replace(
            self.config,
            risk_aversion=10,
            max_sector_weight=1.0,
            max_position_weight=1.0,
        )

        independent = {
            a: {
                b: 0.04 if a == b else 0.0
                for b in self.returns
            }
            for a in self.returns
        }

        correlated = {
            a: {
                b: 0.04
                for b in self.returns
            }
            for a in self.returns
        }

        first = self.run_optimizer(
            covariance=independent,
            config=config,
        )

        second = self.run_optimizer(
            covariance=correlated,
            config=config,
        )

        self.assertNotEqual(
            first["weights"],
            second["weights"],
        )

    def test_15_independent_grid_oracle(self):

        result = self.run_optimizer()

        best = 0.0

        symbols = sorted(self.returns)

        for units in product(range(5), repeat=3):

            w = [
                amount / 10
                for amount in units
            ]

            if sum(units) > 9:
                continue

            if units[0] + units[1] > 5:
                continue

            variance = fsum(
                w[i] * w[j]
                * self.covariance[
                    symbols[i]
                ][symbols[j]]
                for i in range(3)
                for j in range(3)
            )

            if variance > 0.15 ** 2 + 1e-10:
                continue

            expected = fsum(
                w[i] * self.returns[symbols[i]]
                for i in range(3)
            )

            score = expected - 2 * variance

            best = max(best, score)

        self.assertAlmostEqual(
            result["objective_value"],
            best,
            places=10,
        )

    def test_16_metrics_reconciliation(self):

        result = self.run_optimizer()

        weights = result["weights"]

        expected = fsum(
            weights[s] * self.returns[s]
            for s in weights
        )

        variance = fsum(
            weights[a] * weights[b]
            * self.covariance[a][b]
            for a in weights
            for b in weights
        )

        self.assertAlmostEqual(
            result["expected_annual_return"],
            expected,
        )

        self.assertAlmostEqual(
            result["annualized_variance"],
            variance,
        )

        self.assertAlmostEqual(
            result["objective_value"],
            expected - 2 * variance,
        )

    def test_17_allocation_reconciliation(self):

        result = self.run_optimizer()

        self.assertAlmostEqual(
            sum(result["weights"].values())
            + result["cash_weight"],
            1.0,
        )

        self.assertTrue(all(
            result["constraint_checks"].values()
        ))

    def test_18_deterministic(self):

        self.assertEqual(
            self.run_optimizer(),
            self.run_optimizer(),
        )

    def test_19_input_order_independence(self):

        reversed_returns = dict(
            reversed(list(self.returns.items()))
        )

        self.assertEqual(
            self.run_optimizer(),
            self.run_optimizer(
                expected_returns=reversed_returns
            ),
        )

    def test_20_no_input_mutation(self):

        before = copy.deepcopy((
            self.returns,
            self.covariance,
            self.sectors,
        ))

        self.run_optimizer()

        self.assertEqual(
            before,
            (
                self.returns,
                self.covariance,
                self.sectors,
            ),
        )

    def test_21_missing_covariance(self):

        matrix = copy.deepcopy(self.covariance)

        del matrix["A"]["B"]

        with self.assertRaises(ValueError):

            self.run_optimizer(
                covariance=matrix
            )

    def test_22_asymmetric_covariance(self):

        matrix = copy.deepcopy(self.covariance)

        matrix["A"]["B"] = 0.02

        with self.assertRaises(ValueError):

            self.run_optimizer(
                covariance=matrix
            )

    def test_23_indefinite_covariance(self):

        matrix = copy.deepcopy(self.covariance)

        matrix["A"]["B"] = 0.08
        matrix["B"]["A"] = 0.08

        with self.assertRaises(ValueError):

            self.run_optimizer(
                covariance=matrix
            )

    def test_24_zero_asset_variance(self):

        matrix = copy.deepcopy(self.covariance)

        matrix["A"]["A"] = 0.0

        with self.assertRaises(ValueError):

            self.run_optimizer(
                covariance=matrix
            )

    def test_25_nonfinite_return(self):

        returns = dict(self.returns)

        returns["A"] = float("nan")

        with self.assertRaises(ValueError):

            self.run_optimizer(
                expected_returns=returns
            )

    def test_26_nonfinite_covariance(self):

        matrix = copy.deepcopy(self.covariance)

        matrix["A"]["A"] = float("inf")

        with self.assertRaises(ValueError):

            self.run_optimizer(
                covariance=matrix
            )

    def test_27_missing_sector(self):

        sectors = dict(self.sectors)

        del sectors["A"]

        with self.assertRaises(ValueError):

            self.run_optimizer(sectors=sectors)

    def test_28_invalid_configuration(self):

        for changes in (
            {"max_position_weight": 1.1},
            {"max_sector_weight": 0},
            {"minimum_cash_weight": -0.1},
            {"target_annual_volatility": 0},
            {"risk_aversion": -1},
            {"allocation_steps": True},
            {"max_search_nodes": 0},
        ):

            with self.subTest(changes=changes):

                with self.assertRaises(ValueError):

                    replace(
                        self.config,
                        **changes,
                    )

    def test_29_candidate_limit(self):

        with self.assertRaises(ValueError):

            self.run_optimizer(
                config=replace(
                    self.config,
                    max_candidates=2,
                )
            )

    def test_30_search_limit_fail_closed(self):

        result = self.run_optimizer(
            config=replace(
                self.config,
                max_search_nodes=1,
            )
        )

        self.assertEqual(
            result["status"],
            "SEARCH_LIMIT_EXCEEDED",
        )

        self.assertFalse(
            result["optimization_complete"]
        )

        self.assertFalse(
            result["allocation_validated"]
        )

        self.assertEqual(
            result["weights"], {}
        )

    def test_31_synthetic_only(self):

        with self.assertRaises(PermissionError):

            self.run_optimizer(
                fixture_mode=False
            )

    def test_32_authorizations_disabled(self):

        result = self.run_optimizer()

        self.assertTrue(result["research_only"])

        for key in (
            "historical_data_certified",
            "economic_acceptance",
            "execution_authorized",
            "production_authorized",
            "paper_trading_authorized",
            "live_trading_authorized",
        ):

            self.assertIs(result[key], False)

    def test_33_negative_covariance_supported(self):

        matrix = copy.deepcopy(self.covariance)

        matrix["A"]["B"] = -0.02
        matrix["B"]["A"] = -0.02

        result = self.run_optimizer(
            covariance=matrix
        )

        self.assertTrue(
            result["allocation_validated"]
        )

        self.assertLessEqual(
            result["annualized_volatility"],
            self.config.target_annual_volatility
            + 1e-10,
        )

    def test_34_sector_case_normalization(self):

        result = self.run_optimizer(
            sectors={
                "A": "tech",
                "B": "TECH",
                "C": "health",
            }
        )

        self.assertLessEqual(
            result["sector_weights"]["TECH"],
            0.50 + 1e-10,
        )

    def test_35_zero_objective_prefers_cash(self):

        result = self.run_optimizer(
            expected_returns={
                s: 0.0 for s in self.returns
            },
            config=replace(
                self.config,
                risk_aversion=0,
            ),
        )

        self.assertEqual(
            result["status"], "CASH_ONLY"
        )

    def test_36_grid_resolution(self):

        result = self.run_optimizer()

        for weight in result["weights"].values():

            self.assertAlmostEqual(
                weight * 10,
                round(weight * 10),
            )


if __name__ == "__main__":

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(
        PortfolioOptimizationAcceptance
    )

    if suite.countTestCases() != 36:
        raise RuntimeError(
            "Unexpected acceptance inventory"
        )

    result = unittest.TextTestRunner(
        verbosity=2
    ).run(suite)

    print(
        "Executed optimization tests:",
        result.testsRun,
    )

    raise SystemExit(
        0 if result.wasSuccessful() else 1
    )
