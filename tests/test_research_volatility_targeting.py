import unittest

from datetime import date, timedelta
from math import sqrt
from statistics import stdev

from app.research_volatility_targeting import (
    VolatilityTargetConfig,
    assess_volatility_target,
)


class VolatilityTargetAcceptance(unittest.TestCase):

    def setUp(self):

        self.sessions = tuple(
            (date(2026, 1, 1) + timedelta(days=i)).isoformat()
            for i in range(9)
        )

        self.decision = self.sessions[6]

        self.config = VolatilityTargetConfig(
            target_annual_volatility=0.15,
            lookback_sessions=6,
            min_observations=5,
        )

        self.changes = [
            0.03, -0.03, 0.04,
            -0.04, 0.03, -0.03,
            0.50, -0.50,
        ]

        self.history = self.prices(self.changes)

    def prices(self, changes):

        value = 100.0
        history = {self.sessions[0]: value}

        for session, change in zip(
            self.sessions[1:],
            changes,
        ):

            value *= 1 + change
            history[session] = value

        return history

    def assess(self, **changes):

        values = {
            "sessions": self.sessions,
            "adjusted_closes": {"A": self.history},
            "decision_date": self.decision,
            "candidate": "A",
            "requested_allocation": 10000,
            "price_basis":
                "POINT_IN_TIME_ADJUSTED_CLOSE",
            "config": self.config,
        }

        values.update(changes)

        return assess_volatility_target(**values)

    def test_01_realized_volatility_calculation(self):

        result = self.assess()

        expected = (
            stdev(self.changes[:6]) * sqrt(252)
        )

        self.assertAlmostEqual(
            result["realized_annual_volatility"],
            expected,
            places=12,
        )

        self.assertEqual(result["observations"], 6)

    def test_02_high_volatility_reduces_allocation(self):

        result = self.assess()

        self.assertTrue(result["volatility_gate_passed"])

        self.assertLess(
            result["adjusted_allocation"],
            10000,
        )

        self.assertEqual(
            result["reason"],
            "VOLATILITY_ALLOCATION_REDUCED",
        )

    def test_03_exact_allocation_multiplier(self):

        result = self.assess()

        expected = (
            0.15
            / result["realized_annual_volatility"]
        )

        self.assertAlmostEqual(
            result["allocation_multiplier"],
            expected,
        )

        self.assertAlmostEqual(
            result["adjusted_allocation"],
            10000 * expected,
        )

    def test_04_low_volatility_no_leverage(self):

        history = self.prices([
            0.001, -0.001, 0.002,
            -0.002, 0.001, -0.001,
            0.01, -0.01,
        ])

        result = self.assess(
            adjusted_closes={"A": history}
        )

        self.assertTrue(result["volatility_gate_passed"])

        self.assertEqual(
            result["allocation_multiplier"], 1.0
        )

        self.assertEqual(
            result["adjusted_allocation"], 10000
        )

    def test_05_future_prices_excluded(self):

        baseline = self.assess()

        history = dict(self.history)

        history[self.sessions[7]] = float("nan")
        history[self.sessions[8]] = -100

        result = self.assess(
            adjusted_closes={"A": history}
        )

        self.assertEqual(result, baseline)

    def test_06_signal_date_cutoff(self):

        result = self.assess()

        self.assertEqual(
            result["window_end"],
            self.decision,
        )

    def test_07_lookback_boundary(self):

        config = VolatilityTargetConfig(
            target_annual_volatility=0.15,
            lookback_sessions=4,
            min_observations=4,
        )

        result = self.assess(config=config)

        self.assertEqual(
            result["window_start"],
            self.sessions[2],
        )

        self.assertEqual(result["observations"], 4)

    def test_08_insufficient_observations(self):

        result = self.assess(
            decision_date=self.sessions[3]
        )

        self.assertFalse(result["volatility_gate_passed"])

        self.assertEqual(
            result["reason"],
            "INSUFFICIENT_OBSERVATIONS",
        )

    def test_09_missing_symbol_history(self):

        result = self.assess(adjusted_closes={})

        self.assertEqual(
            result["reason"],
            "MISSING_SYMBOL_HISTORY",
        )

        self.assertEqual(
            result["adjusted_allocation"], 0
        )

    def test_10_missing_price_observation(self):

        history = dict(self.history)
        del history[self.sessions[2]]

        result = self.assess(
            adjusted_closes={"A": history}
        )

        self.assertEqual(
            result["reason"],
            "MISSING_PRICE_OBSERVATION",
        )

    def test_11_nonpositive_price(self):

        history = dict(self.history)
        history[self.sessions[2]] = 0

        result = self.assess(
            adjusted_closes={"A": history}
        )

        self.assertEqual(
            result["reason"],
            "INVALID_PRICE_OBSERVATION",
        )

    def test_12_nonfinite_price(self):

        history = dict(self.history)
        history[self.sessions[2]] = float("inf")

        result = self.assess(
            adjusted_closes={"A": history}
        )

        self.assertFalse(result["volatility_gate_passed"])

        self.assertEqual(
            result["reason"],
            "INVALID_PRICE_OBSERVATION",
        )

    def test_13_flat_prices_blocked(self):

        history = {
            session: 100
            for session in self.sessions
        }

        result = self.assess(
            adjusted_closes={"A": history}
        )

        self.assertEqual(
            result["reason"],
            "ZERO_REALIZED_VOLATILITY",
        )

        self.assertEqual(
            result["adjusted_allocation"], 0
        )

    def test_14_invalid_price_basis(self):

        with self.assertRaises(ValueError):

            self.assess(price_basis="RAW_CLOSE")

    def test_15_invalid_calendar(self):

        with self.assertRaises(ValueError):

            self.assess(
                sessions=tuple(reversed(self.sessions))
            )

    def test_16_duplicate_calendar(self):

        with self.assertRaises(ValueError):

            self.assess(
                sessions=self.sessions + (
                    self.sessions[-1],
                )
            )

    def test_17_invalid_configuration(self):

        for changes in [
            {"target_annual_volatility": 0},
            {"target_annual_volatility": float("nan")},
            {"target_annual_volatility": True},
            {"lookback_sessions": 1},
            {"min_observations": 61},
            {"trading_days_per_year": 0},
        ]:

            with self.subTest(changes=changes):

                with self.assertRaises(ValueError):

                    VolatilityTargetConfig(**changes)

    def test_18_invalid_allocation(self):

        for value in [-1, float("nan"), True]:

            with self.subTest(value=value):

                with self.assertRaises(ValueError):

                    self.assess(
                        requested_allocation=value
                    )

    def test_19_zero_allocation(self):

        result = self.assess(
            requested_allocation=0
        )

        self.assertEqual(
            result["reason"],
            "ZERO_REQUESTED_ALLOCATION",
        )

    def test_20_duplicate_symbol_history(self):

        with self.assertRaises(ValueError):

            self.assess(
                adjusted_closes={
                    "A": self.history,
                    "a": self.history,
                }
            )

    def test_21_deterministic_result(self):

        self.assertEqual(
            self.assess(),
            self.assess(),
        )

    def test_22_authorization_boundaries(self):

        result = self.assess()

        self.assertTrue(result["research_only"])

        for name in [
            "historical_data_certified",
            "economic_acceptance",
            "execution_authorized",
            "production_authorized",
            "paper_trading_authorized",
            "live_trading_authorized",
        ]:

            self.assertIs(result[name], False)

    def test_23_allocation_never_increases(self):

        for target in [0.05, 0.15, 0.30, 1.0]:

            config = VolatilityTargetConfig(
                target_annual_volatility=target,
                lookback_sessions=6,
                min_observations=5,
            )

            result = self.assess(config=config)

            self.assertTrue(
                result["volatility_gate_passed"]
            )

            self.assertGreater(
                result["adjusted_allocation"], 0
            )

            self.assertLessEqual(
                result["adjusted_allocation"], 10000
            )

            self.assertLessEqual(
                result["allocation_multiplier"], 1
            )

    def test_24_input_evidence_not_modified(self):

        original = dict(self.history)

        self.assess()

        self.assertEqual(
            self.history,
            original,
        )


if __name__ == "__main__":
    unittest.main()
