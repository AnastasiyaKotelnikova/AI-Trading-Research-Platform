"""Acceptance tests for synthetic benchmark selection."""

import unittest

from copy import deepcopy
from datetime import timedelta
from hashlib import sha256

import exchange_calendars as xcals

from app.research_prospective_benchmarks import (
    generate_prospective_benchmarks,
    RANDOM_ALGORITHM,
)

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)

from app.research_prospective_signals import (
    generate_prospective_signals,
    PRICE_BASIS,
    LIQUIDITY_BASIS,
)


class BenchmarkSelectionAcceptance(unittest.TestCase):

    def setUp(self):

        self.session = "2027-01-04"

        self.calendar = xcals.get_calendar(
            "XNYS",
            start="2026-07-01",
            end="2027-02-28",
        )

        sessions = self.calendar.sessions_in_range(
            "2026-07-01",
            self.session,
        )[-50:]

        self.decision = (
            self.calendar.session_close(
                self.session
            ).to_pydatetime()
            + timedelta(minutes=60)
        ).isoformat()

        self.histories = {}

        for symbol in (
            "AAA",
            "BBB",
            "CCC",
            "DDD",
        ):

            rows = []

            for index, session in enumerate(sessions):

                if symbol == "AAA":
                    price = 20 + index
                    volume = 100_000

                elif symbol == "BBB":
                    price = 100 - index
                    volume = 200_000

                elif symbol == "CCC":
                    price = 50
                    volume = 300_000

                else:
                    price = 4
                    volume = 1_000_000

                available = (
                    self.calendar.session_close(
                        session
                    ).to_pydatetime()
                    + timedelta(minutes=15)
                )

                rows.append({
                    "session":
                        session.date().isoformat(),
                    "adjusted_close": price,
                    "raw_close": price,
                    "volume": volume,
                    "available_at":
                        available.isoformat(),
                })

            self.histories[symbol] = rows

        self.universe = {
            "as_of": self.session,
            "available_at": self.decision,
            "symbols": sorted(self.histories),
        }

    def run_benchmarks(self, **changes):

        arguments = {
            "histories": self.histories,
            "universe": self.universe,
            "signal_session": self.session,
            "decision_at": self.decision,
            "random_seed": 42,
            "fixture_mode": True,
        }

        arguments.update(changes)

        return generate_prospective_benchmarks(
            **arguments
        )

    def candidates(self, name, result=None):

        if result is None:
            result = self.run_benchmarks()

        return result["benchmarks"][name][
            "candidates"
        ]

    def symbols(self, name, result=None):

        return [
            row["symbol"]
            for row in self.candidates(
                name,
                result,
            )
        ]

    def test_01_fixture_required(self):

        with self.assertRaises(PermissionError):
            self.run_benchmarks(fixture_mode=False)

    def test_02_exact_fixture_flag(self):

        with self.assertRaises(PermissionError):
            self.run_benchmarks(fixture_mode=1)

    def test_03_common_pool(self):

        result = self.run_benchmarks()

        self.assertEqual(
            [
                row["symbol"]
                for row in result["common_pool"]
            ],
            ["AAA", "BBB", "CCC"],
        )

    def test_04_liquidity_order(self):

        self.assertEqual(
            self.symbols("LIQUIDITY_RANKING"),
            ["CCC", "BBB", "AAA"],
        )

    def test_05_liquidity_formula(self):

        candidates = self.candidates(
            "LIQUIDITY_RANKING"
        )

        self.assertEqual(
            candidates[0]["score"],
            15_000_000,
        )

    def test_06_momentum_independence(self):

        result = self.run_benchmarks()

        self.assertEqual(
            [
                item["symbol"]
                for item in result[
                    "strategy_candidates"
                ]
            ],
            ["AAA"],
        )

        self.assertIn(
            "BBB",
            self.symbols(
                "LIQUIDITY_RANKING",
                result,
            ),
        )

    def test_07_flat_trend_eligible(self):

        self.assertIn(
            "CCC",
            self.symbols("RANDOM_SELECTION"),
        )

    def test_08_minimum_price(self):

        result = self.run_benchmarks()

        for name in result["benchmarks"]:

            self.assertNotIn(
                "DDD",
                self.symbols(name, result),
            )

    def test_09_minimum_liquidity(self):

        for row in self.histories["CCC"]:
            row["volume"] = 1

        self.assertNotIn(
            "CCC",
            self.symbols("LIQUIDITY_RANKING"),
        )

    def test_10_price_boundary(self):

        for row in self.histories["DDD"]:
            row["raw_close"] = 5

        self.assertIn(
            "DDD",
            self.symbols("LIQUIDITY_RANKING"),
        )

    def test_11_liquidity_boundary(self):

        for row in self.histories["CCC"]:
            row["volume"] = 20_000

        self.assertIn(
            "CCC",
            self.symbols("LIQUIDITY_RANKING"),
        )

    def test_12_raw_price_basis(self):

        for row in self.histories["CCC"]:
            row["adjusted_close"] = 500

        result = self.run_benchmarks()

        self.assertEqual(
            self.candidates(
                "LIQUIDITY_RANKING",
                result,
            )[0]["score"],
            15_000_000,
        )

    def test_13_liquidity_tie_break(self):

        self.histories["BBB"] = deepcopy(
            self.histories["CCC"]
        )

        self.assertEqual(
            self.symbols("LIQUIDITY_RANKING")[:2],
            ["BBB", "CCC"],
        )

    def test_14_random_pool_equivalence(self):

        result = self.run_benchmarks()

        self.assertEqual(
            set(self.symbols(
                "LIQUIDITY_RANKING",
                result,
            )),
            set(self.symbols(
                "RANDOM_SELECTION",
                result,
            )),
        )

    def test_15_random_reproducibility(self):

        first = self.run_benchmarks()
        second = self.run_benchmarks()

        self.assertEqual(first, second)

    def test_16_seed_binding(self):

        first = self.run_benchmarks(
            random_seed=42
        )

        second = self.run_benchmarks(
            random_seed=43
        )

        self.assertNotEqual(
            first["benchmark_fingerprint"],
            second["benchmark_fingerprint"],
        )

        self.assertNotEqual(
            first["benchmarks"][
                "RANDOM_SELECTION"
            ]["random_keys"],
            second["benchmarks"][
                "RANDOM_SELECTION"
            ]["random_keys"],
        )

    def test_17_random_algorithm(self):

        result = self.run_benchmarks()

        keys = result["benchmarks"][
            "RANDOM_SELECTION"
        ]["random_keys"]

        for symbol, key in keys.items():

            expected = sha256(
                (
                    f"{RANDOM_ALGORITHM}|"
                    f"42|{self.session}|{symbol}"
                ).encode("utf-8")
            ).hexdigest()

            self.assertEqual(key, expected)

        self.assertEqual(
            self.symbols(
                "RANDOM_SELECTION",
                result,
            ),
            sorted(
                keys,
                key=lambda symbol: (
                    keys[symbol],
                    symbol,
                ),
            ),
        )

    def test_18_invalid_seeds(self):

        for seed in (
            True,
            None,
            -1,
            2**64,
            1.5,
            "42",
        ):

            with self.subTest(seed=seed):

                with self.assertRaises(ValueError):
                    self.run_benchmarks(
                        random_seed=seed
                    )

    def test_19_missing_history(self):

        del self.histories["BBB"]

        self.assertNotIn(
            "BBB",
            self.symbols("RANDOM_SELECTION"),
        )

    def test_20_missing_session(self):

        self.histories["BBB"].pop()

        self.assertNotIn(
            "BBB",
            self.symbols("LIQUIDITY_RANKING"),
        )

    def test_21_future_observation(self):

        row = deepcopy(
            self.histories["AAA"][-1]
        )

        row["session"] = "2027-01-05"

        self.histories["AAA"].append(row)

        with self.assertRaisesRegex(
            ValueError,
            "Future observation",
        ):
            self.run_benchmarks()

    def test_22_late_observation(self):

        self.histories["AAA"][-1][
            "available_at"
        ] = "2027-01-05T12:00:00+00:00"

        with self.assertRaisesRegex(
            ValueError,
            "Late observation",
        ):
            self.run_benchmarks()

    def test_23_late_universe(self):

        self.universe["available_at"] = (
            "2027-01-05T12:00:00+00:00"
        )

        with self.assertRaises(ValueError):
            self.run_benchmarks()

    def test_24_duplicate_session(self):

        self.histories["AAA"].append(
            deepcopy(
                self.histories["AAA"][-1]
            )
        )

        with self.assertRaises(ValueError):
            self.run_benchmarks()

    def test_25_invalid_price_basis(self):

        with self.assertRaises(ValueError):
            self.run_benchmarks(
                price_basis="UNKNOWN"
            )

    def test_26_invalid_liquidity_basis(self):

        with self.assertRaises(ValueError):
            self.run_benchmarks(
                liquidity_basis="UNKNOWN"
            )

    def test_27_order_invariance(self):

        first = self.run_benchmarks()

        self.universe["symbols"].reverse()

        self.histories = dict(
            reversed(
                list(self.histories.items())
            )
        )

        for rows in self.histories.values():
            rows.reverse()

        self.assertEqual(
            first,
            self.run_benchmarks(),
        )

    def test_28_empty_pool(self):

        for rows in self.histories.values():

            for row in rows:
                row["volume"] = 0

        result = self.run_benchmarks()

        self.assertEqual(
            result["common_eligible_count"],
            0,
        )

        for name in result["benchmarks"]:

            self.assertEqual(
                self.candidates(name, result),
                [],
            )

    def test_29_candidate_contract(self):

        result = self.run_benchmarks()

        for name in result["benchmarks"]:

            candidates = self.candidates(
                name,
                result,
            )

            self.assertEqual(
                [row["rank"] for row in candidates],
                list(
                    range(1, len(candidates) + 1)
                ),
            )

            for row in candidates:

                self.assertEqual(
                    set(row),
                    {
                        "symbol",
                        "rank",
                        "score",
                        "approved",
                    },
                )

                self.assertIs(
                    row["approved"],
                    True,
                )

    def test_30_fingerprint_verification(self):

        result = self.run_benchmarks()

        self.assertEqual(
            result["benchmark_fingerprint"],
            protocol_fingerprint(
                result["manifest"]
            ),
        )

        for item in result["benchmarks"].values():

            self.assertEqual(
                item["candidate_fingerprint"],
                protocol_fingerprint(
                    item["candidates"]
                ),
            )

    def test_31_input_binding(self):

        first = self.run_benchmarks()

        self.histories["AAA"][-1][
            "volume"
        ] += 1

        second = self.run_benchmarks()

        self.assertNotEqual(
            first["signal_input_fingerprint"],
            second["signal_input_fingerprint"],
        )

        self.assertNotEqual(
            first["benchmark_fingerprint"],
            second["benchmark_fingerprint"],
        )

    def test_32_input_isolation(self):

        histories = deepcopy(self.histories)
        universe = deepcopy(self.universe)

        self.run_benchmarks()

        self.assertEqual(
            self.histories,
            histories,
        )

        self.assertEqual(
            self.universe,
            universe,
        )

    def test_33_strategy_continuity(self):

        result = self.run_benchmarks()

        strategy = generate_prospective_signals(
            histories=self.histories,
            universe=self.universe,
            signal_session=self.session,
            decision_at=self.decision,
            price_basis=PRICE_BASIS,
            liquidity_basis=LIQUIDITY_BASIS,
            fixture_mode=True,
        )

        self.assertEqual(
            result["strategy_candidates"],
            strategy["candidates"],
        )

        self.assertEqual(
            result["signal_input_fingerprint"],
            strategy["input_fingerprint"],
        )

    def test_34_next_session_alignment(self):

        result = self.run_benchmarks()

        self.assertEqual(
            result["earliest_entry_session"],
            "2027-01-05",
        )

    def test_35_coverage_counts(self):

        result = self.run_benchmarks()

        self.assertEqual(
            result["universe_count"],
            4,
        )

        self.assertEqual(
            result["common_eligible_count"],
            3,
        )

        self.assertEqual(
            result["excluded_count"],
            1,
        )

    def test_36_authorization_safeguards(self):

        result = self.run_benchmarks()

        self.assertIs(
            result["research_only"],
            True,
        )

        self.assertIs(
            result["fixture_mode"],
            True,
        )

        for name in AUTHORIZATION_FIELDS:

            self.assertIs(
                result[name],
                False,
            )

        for value in result[
            "authorization_gates"
        ].values():

            self.assertIs(value, False)

        for name in (
            "execution_authorized",
            "backtest_executed",
            "historical_backtest_executed",
            "external_data_acquired",
        ):

            self.assertIs(
                result[name],
                False,
            )


if __name__ == "__main__":
    unittest.main()
