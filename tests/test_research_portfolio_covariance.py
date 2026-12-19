import unittest

from copy import deepcopy
from datetime import date, timedelta
from math import sqrt
from statistics import stdev

from app.research_portfolio_covariance import (
    PortfolioCovarianceConfig,
    assess_portfolio_covariance,
)


class PortfolioCovarianceAcceptance(unittest.TestCase):

    def setUp(self):

        self.calendar = tuple(
            (date(2026, 1, 1) + timedelta(days=i))
            .isoformat()
            for i in range(14)
        )

        self.decision = self.calendar[10]

        self.config = PortfolioCovarianceConfig(
            target_annual_volatility=0.15,
            lookback_sessions=6,
            min_observations=5,
        )

        self.high = self.history(0.04)
        self.low = self.history(0.001)
        self.inverse = self.history(-0.04)

        self.histories = {
            "A": self.high,
            "B": dict(self.high),
            "C": self.inverse,
            "D": self.low,
        }

    def history(self, amplitude):

        price = 100.0
        history = {}

        for i, session in enumerate(self.calendar):

            if i:

                price *= 1 + (
                    amplitude if i % 2
                    else -amplitude
                )

            history[session] = price

        return history

    def execute(self, **changes):

        values = dict(
            sessions=self.calendar,
            adjusted_closes=self.histories,
            decision_date=self.decision,
            holdings={},
            candidate="A",
            requested_allocation=5000,
            account_equity=10000,
            price_basis="POINT_IN_TIME_ADJUSTED_CLOSE",
            config=self.config,
        )

        values.update(changes)

        return assess_portfolio_covariance(
            **values
        )

    def test_01_single_asset_covariance(self):

        result = self.execute()

        prices = [
            self.high[session]
            for session in self.calendar[4:11]
        ]

        returns = [
            b / a - 1
            for a, b in zip(prices, prices[1:])
        ]

        expected = stdev(returns) ** 2 * 252

        self.assertAlmostEqual(
            result["covariance_matrix"]["A"]["A"],
            expected,
            places=12,
        )

    def test_02_single_asset_weighted_volatility(self):

        result = self.execute()

        expected = (
            0.5
            * sqrt(
                result["covariance_matrix"]["A"]["A"]
            )
        )

        self.assertAlmostEqual(
            result["requested_annual_volatility"],
            expected,
            places=12,
        )

    def test_03_cash_only_current_portfolio(self):

        result = self.execute()

        self.assertEqual(
            result["current_annual_volatility"],
            0,
        )

    def test_04_high_risk_allocation_reduced(self):

        result = self.execute()

        self.assertTrue(
            result["covariance_gate_passed"]
        )

        self.assertGreater(
            result["adjusted_allocation"], 0
        )

        self.assertLess(
            result["adjusted_allocation"], 5000
        )

        self.assertLessEqual(
            result["adjusted_annual_volatility"],
            0.15 + 1e-10,
        )

    def test_05_low_risk_allocation_preserved(self):

        result = self.execute(candidate="D")

        self.assertEqual(
            result["adjusted_allocation"],
            5000,
        )

    def test_06_positive_covariance(self):

        result = self.execute(
            holdings={"A": 1000},
            candidate="B",
        )

        matrix = result["covariance_matrix"]

        self.assertAlmostEqual(
            matrix["A"]["B"],
            matrix["A"]["A"],
            places=12,
        )

    def test_07_negative_covariance(self):

        result = self.execute(
            holdings={"A": 1000},
            candidate="C",
        )

        self.assertLess(
            result["covariance_matrix"]["A"]["C"],
            0,
        )

    def test_08_covariance_symmetry(self):

        result = self.execute(
            holdings={"A": 1000, "B": 1000},
            candidate="C",
        )

        matrix = result["covariance_matrix"]

        for left in matrix:

            for right in matrix:

                self.assertEqual(
                    matrix[left][right],
                    matrix[right][left],
                )

    def test_09_perfect_hedge_reduces_risk(self):

        result = self.execute(
            holdings={"A": 2000},
            candidate="C",
            requested_allocation=2000,
        )

        self.assertTrue(
            result["covariance_gate_passed"]
        )

        self.assertLess(
            result["adjusted_annual_volatility"],
            1e-7,
        )

    def test_10_existing_risk_consumes_capacity(self):

        empty = self.execute()

        existing = self.execute(
            holdings={"B": 1000},
        )

        self.assertLess(
            existing["adjusted_allocation"],
            empty["adjusted_allocation"],
        )

    def test_11_above_target_risk_increase_blocked(self):

        result = self.execute(
            holdings={"B": 5000},
        )

        self.assertFalse(
            result["covariance_gate_passed"]
        )

        self.assertEqual(
            result["adjusted_allocation"], 0
        )

    def test_12_above_target_risk_reduction_allowed(self):

        result = self.execute(
            holdings={"A": 7000},
            candidate="C",
            requested_allocation=1000,
        )

        self.assertTrue(
            result["covariance_gate_passed"]
        )

        self.assertLess(
            result["adjusted_annual_volatility"],
            result["current_annual_volatility"],
        )

        self.assertEqual(
            result["reason"],
            "RISK_REDUCING_ALLOCATION_ABOVE_TARGET",
        )

    def test_13_risk_reducing_allocation_not_oversized(self):

        result = self.execute(
            holdings={"A": 2000},
            candidate="C",
            requested_allocation=7000,
        )

        self.assertTrue(
            result["covariance_gate_passed"]
        )

        self.assertLess(
            result["adjusted_allocation"],
            7000,
        )

        self.assertLessEqual(
            result["adjusted_annual_volatility"],
            0.15 + 1e-10,
        )

    def test_14_cash_capacity_preserved(self):

        result = self.execute(
            holdings={"D": 9000},
            candidate="D",
            requested_allocation=5000,
        )

        self.assertEqual(
            result["adjusted_allocation"],
            1000,
        )

    def test_15_weights_include_cash(self):

        result = self.execute(
            holdings={"D": 1000},
            candidate="A",
        )

        self.assertAlmostEqual(
            sum(result["adjusted_weights"].values())
            + result["adjusted_cash_weight"],
            1.0,
            places=12,
        )

    def test_16_existing_candidate_weight_accumulates(self):

        result = self.execute(
            holdings={"D": 1000},
            candidate="D",
            requested_allocation=2000,
        )

        self.assertAlmostEqual(
            result["adjusted_weights"]["D"],
            0.30,
            places=12,
        )

    def test_17_missing_candidate_history(self):

        result = self.execute(
            adjusted_closes={}
        )

        self.assertEqual(
            result["reason"],
            "MISSING_SYMBOL_HISTORY",
        )

    def test_18_missing_holding_history(self):

        result = self.execute(
            holdings={"B": 1000},
            adjusted_closes={"A": self.high},
        )

        self.assertEqual(
            result["reason"],
            "MISSING_SYMBOL_HISTORY",
        )

    def test_19_missing_synchronized_observation(self):

        history = dict(self.high)

        del history[self.calendar[8]]

        result = self.execute(
            adjusted_closes={"A": history}
        )

        self.assertEqual(
            result["reason"],
            "MISSING_PRICE_OBSERVATION",
        )

    def test_20_invalid_price_blocks_assessment(self):

        history = dict(self.high)

        history[self.decision] = -1

        result = self.execute(
            adjusted_closes={"A": history}
        )

        self.assertEqual(
            result["reason"],
            "INVALID_PRICE_OBSERVATION",
        )

    def test_21_nonfinite_price_blocks_assessment(self):

        history = dict(self.high)

        history[self.decision] = float("nan")

        result = self.execute(
            adjusted_closes={"A": history}
        )

        self.assertEqual(
            result["reason"],
            "INVALID_PRICE_OBSERVATION",
        )

    def test_22_flat_history_blocks_assessment(self):

        result = self.execute(
            adjusted_closes={
                "A": {
                    session: 100
                    for session in self.calendar
                }
            }
        )

        self.assertEqual(
            result["reason"],
            "ZERO_ASSET_VOLATILITY",
        )

    def test_23_future_information_excluded(self):

        first = self.execute()

        histories = deepcopy(self.histories)

        for history in histories.values():

            for session in self.calendar:

                if session > self.decision:

                    history[session] = float("nan")

        second = self.execute(
            adjusted_closes=histories
        )

        self.assertEqual(first, second)

    def test_24_lookback_boundary(self):

        result = self.execute()

        self.assertEqual(
            result["window_start"],
            self.calendar[4],
        )

        self.assertEqual(
            result["window_end"],
            self.decision,
        )

        self.assertEqual(
            result["observations"], 6
        )

    def test_25_insufficient_observations(self):

        result = self.execute(
            decision_date=self.calendar[2]
        )

        self.assertEqual(
            result["reason"],
            "INSUFFICIENT_OBSERVATIONS",
        )

    def test_26_invalid_calendar_rejected(self):

        with self.assertRaises(ValueError):

            self.execute(
                sessions=tuple(
                    reversed(self.calendar)
                )
            )

    def test_27_invalid_basis_rejected(self):

        with self.assertRaises(ValueError):

            self.execute(price_basis="RAW_CLOSE")

    def test_28_leverage_rejected(self):

        with self.assertRaises(ValueError):

            self.execute(
                holdings={"A": 11000}
            )

    def test_29_short_positions_rejected(self):

        with self.assertRaises(ValueError):

            self.execute(
                holdings={"A": -100}
            )

    def test_30_invalid_equity_rejected(self):

        with self.assertRaises(ValueError):

            self.execute(account_equity=0)

    def test_31_invalid_configuration_rejected(self):

        with self.assertRaises(ValueError):

            PortfolioCovarianceConfig(
                target_annual_volatility=-0.15
            )

    def test_32_zero_requested_allocation(self):

        result = self.execute(
            requested_allocation=0
        )

        self.assertFalse(
            result["covariance_gate_passed"]
        )

        self.assertEqual(
            result["adjusted_allocation"], 0
        )

    def test_33_allocation_never_increases(self):

        for candidate in ("A", "C", "D"):

            for amount in (100, 1000, 5000, 20000):

                result = self.execute(
                    candidate=candidate,
                    requested_allocation=amount,
                )

                self.assertLessEqual(
                    result["adjusted_allocation"],
                    amount,
                )

                self.assertLessEqual(
                    result["adjusted_allocation"],
                    10000,
                )

    def test_34_deterministic_assessment(self):

        self.assertEqual(
            self.execute(),
            self.execute(),
        )

    def test_35_input_evidence_preserved(self):

        before = deepcopy(self.histories)

        self.execute()

        self.assertEqual(
            self.histories, before
        )

    def test_36_authorization_boundaries(self):

        result = self.execute()

        self.assertTrue(
            result["research_only"]
        )

        for flag in (
            "historical_data_certified",
            "economic_acceptance",
            "execution_authorized",
            "production_authorized",
            "paper_trading_authorized",
            "live_trading_authorized",
        ):

            self.assertIs(result[flag], False)


if __name__ == "__main__":
    unittest.main()
