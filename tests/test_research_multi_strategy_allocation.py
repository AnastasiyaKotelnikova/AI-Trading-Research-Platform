import copy
import unittest

from dataclasses import replace

from app.research_multi_strategy_allocation import (
    MultiStrategyAllocationConfig,
    StrategyCandidate,
    allocate_multi_strategy_capital,
)


DAY = "2026-01-05"


class MultiStrategyAllocationAcceptance(
    unittest.TestCase
):

    def setUp(self):

        self.config = MultiStrategyAllocationConfig()

        self.budgets = {
            "MOMENTUM": 0.50,
            "REVERSAL": 0.30,
        }

        self.candidates = [
            self.candidate("A", "MOMENTUM", 1),
            self.candidate("B", "MOMENTUM", 2),
            self.candidate("C", "REVERSAL", 3),
        ]

    def candidate(
        self,
        symbol,
        strategy,
        rank=1,
        amount=3000,
        approved=True,
        day=DAY,
    ):

        return StrategyCandidate(
            symbol,
            strategy,
            day,
            rank,
            amount,
            approved,
        )

    def execute(self, **changes):

        values = {
            "candidates": self.candidates,
            "strategy_budgets": self.budgets,
            "existing_positions": {},
            "available_cash": 10000,
            "decision_date": DAY,
            "budget_as_of": DAY,
            "config": self.config,
            "fixture_mode": True,
        }

        values.update(changes)

        return allocate_multi_strategy_capital(
            **values
        )

    def test_01_allocation_complete(self):

        result = self.execute()

        self.assertEqual(
            result["status"],
            "ALLOCATION_COMPLETE",
        )

        self.assertEqual(
            len(result["proposals"]), 3
        )

    def test_02_shared_cash_reconciliation(self):

        result = self.execute()

        allocated = sum(
            item["allocation_ceiling"]
            for item in result["proposals"]
        )

        self.assertAlmostEqual(
            allocated + result["remaining_cash"],
            10000,
        )

    def test_03_strategy_budget_limit(self):

        result = self.execute(
            strategy_budgets={
                "MOMENTUM": 0.25,
                "REVERSAL": 0.30,
            }
        )

        self.assertAlmostEqual(
            result["final_strategy_exposure"][
                "MOMENTUM"
            ],
            2500,
        )

    def test_04_strategy_concentration_limit(self):

        result = self.execute(
            config=replace(
                self.config,
                max_strategy_weight=0.25,
            )
        )

        self.assertTrue(all(
            value <= 2500
            for value in result[
                "final_strategy_exposure"
            ].values()
        ))

    def test_05_position_limit(self):

        result = self.execute()

        self.assertTrue(all(
            item["allocation_ceiling"] <= 2000
            for item in result["proposals"]
        ))

    def test_06_total_exposure_limit(self):

        result = self.execute(
            config=replace(
                self.config,
                max_total_exposure=0.30,
            )
        )

        self.assertAlmostEqual(
            result["final_exposure"], 3000
        )

    def test_07_cash_reserve(self):

        result = self.execute(
            config=replace(
                self.config,
                minimum_cash_weight=0.70,
            )
        )

        self.assertGreaterEqual(
            result["remaining_cash"], 7000
        )

    def test_08_position_count(self):

        result = self.execute(
            config=replace(
                self.config,
                max_positions=1,
            )
        )

        self.assertEqual(
            len(result["proposals"]), 1
        )

    def test_09_no_leverage(self):

        result = self.execute()

        self.assertGreaterEqual(
            result["remaining_cash"], 0
        )

        self.assertLessEqual(
            result["final_exposure"],
            result["account_equity"],
        )

    def test_10_duplicate_symbol_resolved(self):

        result = self.execute(
            candidates=[
                self.candidate("A", "MOMENTUM", 1),
                self.candidate("A", "REVERSAL", 2),
            ]
        )

        self.assertEqual(
            len(result["proposals"]), 1
        )

        self.assertEqual(
            result["proposals"][0]["strategy"],
            "MOMENTUM",
        )

    def test_11_unapproved_candidate(self):

        result = self.execute(
            candidates=[
                self.candidate(
                    "A", "MOMENTUM",
                    approved=False,
                )
            ]
        )

        self.assertEqual(
            result["proposals"], []
        )

        self.assertEqual(
            result["remaining_cash"], 10000
        )

    def test_12_approved_overlap_can_win(self):

        result = self.execute(
            candidates=[
                self.candidate(
                    "A", "MOMENTUM",
                    rank=1,
                    approved=False,
                ),
                self.candidate(
                    "A", "REVERSAL", rank=2
                ),
            ]
        )

        self.assertEqual(
            result["proposals"][0]["strategy"],
            "REVERSAL",
        )

    def test_13_existing_symbol_not_reallocated(self):

        result = self.execute(
            available_cash=9000,
            existing_positions={
                "A": {
                    "strategy": "REVERSAL",
                    "market_value": 1000,
                }
            },
        )

        self.assertNotIn(
            "A",
            [
                item["symbol"]
                for item in result["proposals"]
            ],
        )

    def test_14_existing_strategy_exposure(self):

        result = self.execute(
            available_cash=8000,
            existing_positions={
                "X": {
                    "strategy": "MOMENTUM",
                    "market_value": 2000,
                }
            },
        )

        self.assertAlmostEqual(
            result["initial_strategy_exposure"][
                "MOMENTUM"
            ],
            2000,
        )

        self.assertAlmostEqual(
            result["final_strategy_exposure"][
                "MOMENTUM"
            ],
            5000,
        )

    def test_15_existing_equity_reconciliation(self):

        result = self.execute(
            available_cash=8500,
            existing_positions={
                "X": {
                    "strategy": "REVERSAL",
                    "market_value": 1500,
                }
            },
        )

        self.assertAlmostEqual(
            result["account_equity"], 10000
        )

        self.assertAlmostEqual(
            result["final_exposure"]
            + result["remaining_cash"],
            10000,
        )

    def test_16_existing_limit_violation_blocks(self):

        result = self.execute(
            available_cash=7000,
            existing_positions={
                "X": {
                    "strategy": "MOMENTUM",
                    "market_value": 3000,
                }
            },
        )

        self.assertFalse(
            result["allocation_validated"]
        )

        self.assertEqual(
            result["proposals"], []
        )

        self.assertIn(
            "EXISTING_POSITION_LIMIT:X",
            result["violations"],
        )

    def test_17_zero_strategy_budget(self):

        result = self.execute(
            strategy_budgets={
                "MOMENTUM": 0,
                "REVERSAL": 0.30,
            }
        )

        self.assertTrue(
            result["proposals"]
        )

        self.assertTrue(all(
            item["strategy"] == "REVERSAL"
            for item in result["proposals"]
        ))

    def test_18_excessive_budget_rejected(self):

        with self.assertRaises(ValueError):

            self.execute(
                strategy_budgets={
                    "MOMENTUM": 0.80,
                    "REVERSAL": 0.70,
                }
            )

    def test_19_unknown_candidate_strategy(self):

        with self.assertRaises(ValueError):

            self.execute(
                candidates=[
                    self.candidate("A", "UNKNOWN")
                ]
            )

    def test_20_unknown_existing_owner(self):

        with self.assertRaises(ValueError):

            self.execute(
                existing_positions={
                    "X": {
                        "strategy": "UNKNOWN",
                        "market_value": 100,
                    }
                }
            )

    def test_21_negative_cash_rejected(self):

        with self.assertRaises(ValueError):

            self.execute(available_cash=-1)

    def test_22_nonfinite_budget_rejected(self):

        with self.assertRaises(ValueError):

            self.execute(
                strategy_budgets={
                    "MOMENTUM": float("nan"),
                    "REVERSAL": 0.30,
                }
            )

    def test_23_invalid_position_value(self):

        with self.assertRaises(ValueError):

            self.execute(
                existing_positions={
                    "X": {
                        "strategy": "MOMENTUM",
                        "market_value": -100,
                    }
                }
            )

    def test_24_invalid_candidate_approval(self):

        with self.assertRaises(ValueError):

            self.candidate(
                "A", "MOMENTUM", approved=1
            )

    def test_25_invalid_candidate_request(self):

        with self.assertRaises(ValueError):

            self.candidate(
                "A", "MOMENTUM", amount=-100
            )

    def test_26_future_signal_rejected(self):

        with self.assertRaises(ValueError):

            self.execute(
                candidates=[
                    self.candidate(
                        "A",
                        "MOMENTUM",
                        day="2026-01-06",
                    )
                ]
            )

    def test_27_future_budget_rejected(self):

        with self.assertRaises(ValueError):

            self.execute(
                budget_as_of="2026-01-06"
            )

    def test_28_budget_postdates_signal(self):

        with self.assertRaises(ValueError):

            self.execute(
                candidates=[
                    self.candidate(
                        "A",
                        "MOMENTUM",
                        day="2026-01-02",
                    )
                ]
            )

    def test_29_duplicate_identity_rejected(self):

        with self.assertRaises(ValueError):

            self.execute(
                candidates=[
                    self.candidates[0],
                    self.candidates[0],
                ]
            )

    def test_30_deterministic(self):

        self.assertEqual(
            self.execute(),
            self.execute(),
        )

    def test_31_input_order_independent(self):

        self.assertEqual(
            self.execute(),
            self.execute(
                candidates=list(
                    reversed(self.candidates)
                ),
                strategy_budgets=dict(
                    reversed(
                        list(self.budgets.items())
                    )
                ),
            ),
        )

    def test_32_inputs_not_modified(self):

        candidates = copy.deepcopy(
            self.candidates
        )

        budgets = copy.deepcopy(
            self.budgets
        )

        positions = {
            "X": {
                "strategy": "REVERSAL",
                "market_value": 1000,
            }
        }

        before = copy.deepcopy(positions)

        self.execute(
            available_cash=9000,
            existing_positions=positions,
        )

        self.assertEqual(
            candidates, self.candidates
        )

        self.assertEqual(
            budgets, self.budgets
        )

        self.assertEqual(
            positions, before
        )

    def test_33_synthetic_only(self):

        with self.assertRaises(PermissionError):

            self.execute(fixture_mode=False)

    def test_34_authorizations_disabled(self):

        result = self.execute()

        self.assertIs(
            result["research_only"], True
        )

        for key in (
            "historical_data_certified",
            "economic_acceptance",
            "execution_authorized",
            "production_authorized",
            "paper_trading_authorized",
            "live_trading_authorized",
        ):

            self.assertIs(result[key], False)

        self.assertTrue(all(
            item["execution_authorized"] is False
            for item in result["proposals"]
        ))

    def test_35_all_constraints_validated(self):

        result = self.execute()

        self.assertTrue(
            result["allocation_validated"]
        )

        self.assertTrue(
            result["constraint_checks"]
        )

        self.assertTrue(all(
            result["constraint_checks"].values()
        ))

    def test_36_no_candidates_preserves_cash(self):

        result = self.execute(candidates=[])

        self.assertEqual(
            result["status"],
            "NO_NEW_ALLOCATION",
        )

        self.assertEqual(
            result["proposals"], []
        )

        self.assertEqual(
            result["remaining_cash"], 10000
        )


if __name__ == "__main__":

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(
        MultiStrategyAllocationAcceptance
    )

    if suite.countTestCases() != 36:

        raise RuntimeError(
            "Unexpected acceptance inventory"
        )

    result = unittest.TextTestRunner(
        verbosity=2
    ).run(suite)

    print(
        "Executed multi-strategy allocation tests:",
        result.testsRun,
    )

    raise SystemExit(
        0 if result.wasSuccessful() else 1
    )
