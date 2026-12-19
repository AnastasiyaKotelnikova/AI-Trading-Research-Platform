
import unittest
from datetime import date, timedelta

from app.research_portfolio_correlation import (
    CorrelationConfig,
    assess_portfolio_correlation,
)


class PortfolioCorrelationAcceptance(unittest.TestCase):

    def setUp(self):

        self.sessions = tuple(
            (date(2026, 1, 1) + timedelta(days=i)).isoformat()
            for i in range(9)
        )

        self.changes = [
            0.01, -0.02, 0.03, -0.01,
            0.02, -0.03, 0.04, -0.02,
        ]

        self.config = CorrelationConfig(
            lookback_sessions=6,
            min_observations=5,
            max_positive_correlation=0.80,
        )

        self.histories = {
            "A": self.history(self.changes),
            "B": self.history(self.changes),
            "C": self.history(
                [-value for value in self.changes]
            ),
        }

    def history(self, changes):

        price = 100.0
        result = {self.sessions[0]: price}

        for session, change in zip(
            self.sessions[1:],
            changes,
        ):
            price *= 1 + change
            result[session] = price

        return result

    def assess(self, **changes):

        values = dict(
            sessions=self.sessions,
            adjusted_closes=self.histories,
            decision_date=self.sessions[6],
            candidate="A",
            holdings=["B"],
            price_basis="POINT_IN_TIME_ADJUSTED_CLOSE",
            config=self.config,
        )

        values.update(changes)

        return assess_portfolio_correlation(**values)

    def test_01_perfect_positive_correlation(self):

        result = self.assess()

        self.assertAlmostEqual(
            result["comparisons"][0]["correlation"],
            1.0,
        )

        self.assertFalse(
            result["correlation_gate_passed"]
        )

    def test_02_negative_correlation(self):

        result = self.assess(holdings=["C"])

        self.assertAlmostEqual(
            result["comparisons"][0]["correlation"],
            -1.0,
        )

        self.assertTrue(
            result["correlation_gate_passed"]
        )

    def test_03_any_holding_breach_rejects(self):

        result = self.assess(holdings=["C", "B"])

        self.assertEqual(result["status"], "REJECTED")
        self.assertEqual(len(result["comparisons"]), 2)

    def test_04_future_prices_excluded(self):

        first = self.assess()

        self.histories["A"][self.sessions[7]] = -100
        self.histories["B"][self.sessions[8]] = 999999

        self.assertEqual(first, self.assess())

    def test_05_insufficient_observations(self):

        result = self.assess(
            decision_date=self.sessions[2],
        )

        self.assertEqual(
            result["reason"],
            "INSUFFICIENT_OBSERVATIONS",
        )

    def test_06_missing_price_blocks(self):

        del self.histories["B"][self.sessions[3]]

        result = self.assess()

        self.assertEqual(
            result["reason"],
            "MISSING_PRICE_OBSERVATION",
        )

    def test_07_missing_symbol_blocks(self):

        result = self.assess(holdings=["UNKNOWN"])

        self.assertEqual(
            result["reason"],
            "MISSING_SYMBOL_HISTORY",
        )

    def test_08_invalid_price_blocks(self):

        self.histories["B"][self.sessions[3]] = -1

        result = self.assess()

        self.assertEqual(
            result["reason"],
            "INVALID_PRICE_OBSERVATION",
        )

    def test_09_nonfinite_price_blocks(self):

        self.histories["B"][self.sessions[3]] = float("nan")

        result = self.assess()

        self.assertEqual(
            result["reason"],
            "INVALID_PRICE_OBSERVATION",
        )

    def test_10_constant_price_blocks(self):

        self.histories["B"] = {
            session: 100.0
            for session in self.sessions
        }

        result = self.assess()

        self.assertEqual(
            result["reason"],
            "ZERO_RETURN_VARIANCE",
        )

    def test_11_empty_holdings(self):

        result = self.assess(holdings=[])

        self.assertTrue(
            result["correlation_gate_passed"]
        )

        self.assertEqual(
            result["reason"],
            "NO_EXISTING_HOLDINGS",
        )

    def test_12_duplicate_holdings_rejected(self):

        with self.assertRaises(ValueError):

            self.assess(holdings=["B", "b"])

    def test_13_duplicate_candidate_rejected(self):

        with self.assertRaises(ValueError):

            self.assess(holdings=["A"])

    def test_14_invalid_calendar_rejected(self):

        with self.assertRaises(ValueError):

            self.assess(
                sessions=tuple(reversed(self.sessions))
            )

    def test_15_invalid_price_basis_rejected(self):

        with self.assertRaises(ValueError):

            self.assess(price_basis="AS_TRADED_UNADJUSTED")

    def test_16_invalid_configuration(self):

        for changes in (
            {"lookback_sessions": 0},
            {"min_observations": 100},
            {"max_positive_correlation": 1.5},
            {"max_positive_correlation": float("nan")},
        ):

            with self.subTest(changes=changes):

                with self.assertRaises(ValueError):

                    CorrelationConfig(**changes)

    def test_17_lookback_boundary(self):

        result = self.assess(
            decision_date=self.sessions[-1],
        )

        self.assertEqual(result["observations"], 6)

        self.assertEqual(
            result["window_start"],
            self.sessions[2],
        )

    def test_18_deterministic_holding_order(self):

        first = self.assess(holdings=["B", "C"])
        second = self.assess(holdings=["C", "B"])

        self.assertEqual(first, second)

    def test_19_threshold_boundary(self):

        result = self.assess(
            config=CorrelationConfig(
                lookback_sessions=6,
                min_observations=5,
                max_positive_correlation=1.0,
            )
        )

        self.assertTrue(
            result["correlation_gate_passed"]
        )

    def test_20_authorizations_remain_disabled(self):

        result = self.assess(holdings=["C"])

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
    unittest.main(verbosity=2)
