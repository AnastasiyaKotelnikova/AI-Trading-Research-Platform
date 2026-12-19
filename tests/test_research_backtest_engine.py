import csv
import unittest

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from app.research_backtest_engine import (
    run_research_backtest,
    PRICE_COLUMNS,
    ACTION_COLUMNS,
    CANDIDATE_COLUMNS,
)

from app.research_data_provenance import (
    ArtifactFingerprint,
    DatasetProvenance,
    file_sha256,
    VERIFIED,
    PROVISIONAL,
)

from app.research_execution_costs import (
    ExecutionCostConfig,
)

from app.research_portfolio_scheduler import (
    PortfolioConfig,
)


D0 = "2026-01-05"
D1 = "2026-01-06"
D2 = "2026-01-07"
D3 = "2026-01-08"
D4 = "2026-01-09"

DATES = (D0, D1, D2, D3, D4)


class UnifiedBacktestAcceptance(unittest.TestCase):

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)

        self.price_path = self.root / "prices.csv"
        self.action_path = self.root / "actions.csv"
        self.candidate_path = self.root / "candidates.csv"

        self.price_evidence = self.root / "price_evidence.txt"
        self.action_evidence = self.root / "action_evidence.txt"

        self.price_evidence.write_text(
            "Synthetic fixture attestation",
            encoding="utf-8",
        )

        self.action_evidence.write_text(
            "Synthetic action fixture attestation",
            encoding="utf-8",
        )

        self.write_prices()
        self.write_actions([])
        self.write_candidates([("A", D0, 1)])

        self.config = PortfolioConfig(
            starting_capital=1000,
            allocation_pct=100,
            max_positions=2,
            hold_sessions=2,
            round_trip_cost_pct=0,
            execution_costs=ExecutionCostConfig(
                fixed_order_fee=1,
            ),
        )

    def write_csv(self, path, columns, rows):
        with path.open(
            "w",
            newline="",
            encoding="utf-8",
        ) as handle:
            writer = csv.writer(handle)
            writer.writerow(columns)
            writer.writerows(rows)

    def fingerprint(self, path):
        return ArtifactFingerprint(
            str(path),
            file_sha256(path),
        )

    def write_prices(
        self,
        overrides=None,
        missing=(),
        extra=(),
    ):
        overrides = overrides or {}
        rows = []

        for symbol in ("A", "B"):
            for session in DATES:

                key = (symbol, session)

                if key in missing:
                    continue

                price = overrides.get(key, 100)

                values = (
                    price if isinstance(price, tuple)
                    else (price,) * 4
                )

                rows.append(
                    (symbol, session, *values)
                )

        rows.extend(extra)

        self.write_csv(
            self.price_path,
            PRICE_COLUMNS,
            rows,
        )

    def write_actions(self, rows):
        self.write_csv(
            self.action_path,
            ACTION_COLUMNS,
            rows,
        )

    def write_candidates(self, rows):
        self.write_csv(
            self.candidate_path,
            CANDIDATE_COLUMNS,
            rows,
        )

    def dividend(
        self,
        payment=D3,
        verified="true",
        value="2",
    ):
        return (
            "DIV-A",
            "A",
            "CASH_DIVIDEND",
            D2,
            value,
            payment,
            verified,
        )

    def split(self, ratio="2", session=D2):
        return (
            "SPLIT-A",
            "A",
            "STOCK_SPLIT",
            session,
            ratio,
            "",
            "true",
        )

    def price_provenance(self):
        return DatasetProvenance(
            artifact=self.fingerprint(
                self.price_path
            ),
            source="SYNTHETIC_PRICE_PROVIDER",
            coverage_start=D0,
            coverage_end=D4,
            symbols=frozenset(("A", "B")),
            price_basis="AS_TRADED_UNADJUSTED",
            evidence=(
                self.fingerprint(
                    self.price_evidence
                ),
            ),
            point_in_time_verified=True,
            completeness_verified=True,
            price_basis_verified=True,
        )

    def action_provenance(self):
        return DatasetProvenance(
            artifact=self.fingerprint(
                self.action_path
            ),
            source="SYNTHETIC_ACTION_PROVIDER",
            coverage_start=D0,
            coverage_end=D4,
            symbols=frozenset(("A", "B")),
            evidence=(
                self.fingerprint(
                    self.action_evidence
                ),
            ),
            point_in_time_verified=True,
            completeness_verified=True,
        )

    def execute(self, **changes):
        values = {
            "signal_start": D0,
            "signal_end": D2,
            "candidate_artifact": self.fingerprint(
                self.candidate_path
            ),
            "price_provenance": self.price_provenance(),
            "action_provenance": self.action_provenance(),
            "config": self.config,
            "strict": True,
        }

        values.update(changes)

        return run_research_backtest(**values)

    def test_01_verified_input_execution(self):
        result = self.execute()

        self.assertEqual(result["status"], "COMPLETE")
        self.assertEqual(
            result["provenance_status"], VERIFIED
        )
        self.assertTrue(
            result["input_contract_accepted"]
        )
        self.assertTrue(result["calendar_verified"])
        self.assertAlmostEqual(
            result["final_equity"], 998
        )

    def test_02_research_only_governance(self):
        result = self.execute()

        self.assertTrue(result["research_only"])

        for key in (
            "historical_data_certified",
            "economic_acceptance",
            "production_approved",
            "paper_trading_approved",
            "live_trading_approved",
        ):
            self.assertFalse(result[key])

    def test_03_candidate_fingerprint_mismatch(self):
        artifact = self.fingerprint(
            self.candidate_path
        )

        self.write_candidates([("B", D0, 1)])

        with self.assertRaises(ValueError):
            self.execute(
                candidate_artifact=artifact
            )

    def test_04_price_fingerprint_mismatch(self):
        provenance = self.price_provenance()

        self.write_prices({
            ("A", D1): 99,
        })

        with self.assertRaises(ValueError):
            self.execute(
                price_provenance=provenance
            )

    def test_05_action_fingerprint_mismatch(self):
        provenance = self.action_provenance()

        self.write_actions([self.dividend()])

        with self.assertRaises(ValueError):
            self.execute(
                action_provenance=provenance
            )

    def test_06_evidence_fingerprint_mismatch(self):
        provenance = self.price_provenance()

        self.price_evidence.write_text(
            "Changed evidence",
            encoding="utf-8",
        )

        with self.assertRaises(ValueError):
            self.execute(
                price_provenance=provenance
            )

    def test_07_strict_requires_action_coverage(self):
        with self.assertRaises(ValueError):
            self.execute(
                action_provenance=None
            )

    def test_08_provisional_exploration(self):
        result = self.execute(
            action_provenance=None,
            strict=False,
        )

        self.assertEqual(
            result["provenance_status"],
            PROVISIONAL,
        )

        self.assertFalse(
            result["input_contract_accepted"]
        )

    def test_09_adjusted_prices_always_blocked(self):
        provenance = replace(
            self.price_provenance(),
            price_basis="SPLIT_ADJUSTED",
        )

        with self.assertRaises(ValueError):
            self.execute(
                price_provenance=provenance,
                strict=False,
            )

    def test_10_holding_extension_coverage(self):
        provenance = replace(
            self.price_provenance(),
            coverage_end=D2,
        )

        with self.assertRaises(ValueError):
            self.execute(
                price_provenance=provenance
            )

    def test_11_explicit_costs_required(self):
        config = replace(
            self.config,
            execution_costs=None,
        )

        with self.assertRaises(ValueError):
            self.execute(config=config)

    def test_12_duplicate_price_identity(self):
        self.write_prices(
            extra=[
                ("A", D1, 100, 100, 100, 100)
            ]
        )

        with self.assertRaises(ValueError):
            self.execute()

    def test_13_duplicate_candidate_identity(self):
        self.write_candidates([
            ("A", D0, 1),
            ("A", D0, 2),
        ])

        with self.assertRaises(ValueError):
            self.execute()

    def test_14_missing_active_bar_blocks(self):
        self.write_prices(
            missing=[("A", D2)]
        )

        result = self.execute()

        self.assertEqual(
            result["status"],
            "BLOCKED_DATA_GAP",
        )

        self.assertIsNone(
            result["final_equity"]
        )

    def test_15_unverified_action_rejected(self):
        self.write_actions([
            self.dividend(verified="false")
        ])

        with self.assertRaises(ValueError):
            self.execute()

    def test_16_duplicate_action_rejected(self):
        event = self.dividend()

        self.write_actions([event, event])

        with self.assertRaises(ValueError):
            self.execute()

    def test_17_dividend_with_explicit_fees(self):
        self.write_actions([
            self.dividend()
        ])

        result = self.execute()
        trade = result["completed"][0]

        self.assertEqual(trade["shares"], 9)

        self.assertAlmostEqual(
            trade["profit_loss"], -2
        )

        self.assertAlmostEqual(
            result["dividend_cash_received"], 18
        )

        self.assertAlmostEqual(
            result["final_equity"], 1016
        )

    def test_18_dividend_price_drop_with_fees(self):
        self.write_actions([
            self.dividend()
        ])

        self.write_prices({
            ("A", D2): 98,
        })

        result = self.execute()

        self.assertAlmostEqual(
            result["completed"][0]["profit_loss"],
            -20,
        )

        self.assertAlmostEqual(
            result["final_equity"], 998
        )

    def test_19_unpaid_dividend_with_fees(self):
        self.write_actions([
            self.dividend(
                payment="2026-02-02"
            )
        ])

        result = self.execute()

        self.assertAlmostEqual(
            result["ending_cash"], 998
        )

        self.assertAlmostEqual(
            result["dividend_receivable"], 18
        )

        self.assertAlmostEqual(
            result["final_equity"], 1016
        )

    def test_20_split_with_explicit_fees(self):
        self.write_actions([
            self.split()
        ])

        self.write_prices({
            ("A", D2): 50,
        })

        result = self.execute()
        trade = result["completed"][0]

        self.assertEqual(
            trade["original_shares"], 9
        )

        self.assertEqual(trade["shares"], 18)

        self.assertAlmostEqual(
            trade["profit_loss"], -2
        )

        self.assertAlmostEqual(
            result["final_equity"], 998
        )

    def test_21_split_with_slippage(self):
        self.write_actions([
            self.split()
        ])

        self.write_prices({
            ("A", D2): 50,
        })

        config = replace(
            self.config,
            execution_costs=ExecutionCostConfig(
                buy_slippage_bps=100,
                sell_slippage_bps=100,
                fixed_order_fee=1,
            ),
        )

        result = self.execute(config=config)
        trade = result["completed"][0]

        self.assertEqual(trade["shares"], 18)

        self.assertAlmostEqual(
            trade["entry_price"], 101
        )

        self.assertAlmostEqual(
            trade["exit_price"], 49.5
        )

        self.assertAlmostEqual(
            trade["total_slippage"], 18
        )

        self.assertAlmostEqual(
            result["final_equity"], 980
        )

    def test_22_split_target_limit_protection(self):
        self.write_actions([
            self.split()
        ])

        self.write_prices({
            ("A", D2): (50, 55, 49, 54),
        })

        config = replace(
            self.config,
            execution_costs=ExecutionCostConfig(
                sell_slippage_bps=100,
                fixed_order_fee=1,
            ),
        )

        result = self.execute(config=config)
        trade = result["completed"][0]

        self.assertEqual(trade["outcome"], "TARGET")

        self.assertAlmostEqual(
            trade["exit_price"], 54
        )

        self.assertAlmostEqual(
            trade["profit_loss"], 70
        )

        self.assertAlmostEqual(
            result["final_equity"], 1070
        )

    def test_23_split_stop_slippage(self):
        self.write_actions([
            self.split()
        ])

        self.write_prices({
            ("A", D2): (50, 51, 46, 48),
        })

        config = replace(
            self.config,
            execution_costs=ExecutionCostConfig(
                sell_slippage_bps=100,
                fixed_order_fee=1,
            ),
        )

        result = self.execute(config=config)
        trade = result["completed"][0]

        self.assertEqual(trade["outcome"], "STOP")

        self.assertAlmostEqual(
            trade["exit_price"], 47.025
        )

        self.assertAlmostEqual(
            result["final_equity"], 944.45
        )

    def test_24_split_per_share_commission(self):
        self.write_actions([
            self.split()
        ])

        self.write_prices({
            ("A", D2): 50,
        })

        config = replace(
            self.config,
            execution_costs=ExecutionCostConfig(
                commission_per_share="0.10",
            ),
        )

        result = self.execute(config=config)
        trade = result["completed"][0]

        self.assertAlmostEqual(
            trade["entry_commission"], 0.9
        )

        self.assertAlmostEqual(
            trade["exit_commission"], 1.8
        )

        self.assertAlmostEqual(
            result["final_equity"], 997.3
        )

    def test_25_fractional_split_blocks(self):
        self.write_actions([
            self.split(ratio="0.5")
        ])

        result = self.execute()

        self.assertEqual(
            result["status"],
            "BLOCKED_CORPORATE_ACTION",
        )

        self.assertIsNone(
            result["final_equity"]
        )

    def test_26_dividend_then_split(self):
        self.write_actions([
            self.dividend(),
            self.split(session=D3),
        ])

        self.write_prices({
            ("A", D3): 50,
            ("A", D4): 50,
        })

        config = replace(
            self.config,
            hold_sessions=3,
        )

        result = self.execute(
            config=config,
            signal_end=D1,
        )

        self.assertEqual(
            result["completed"][0]["shares"], 18
        )

        self.assertAlmostEqual(
            result["dividend_cash_received"], 18
        )

        self.assertAlmostEqual(
            result["final_equity"], 1016
        )

    def test_27_dividend_cannot_fund_same_day_entry(self):
        self.write_actions([
            self.dividend(payment=D2)
        ])

        self.write_candidates([
            ("A", D0, 1),
            ("B", D1, 1),
        ])

        result = self.execute()

        self.assertEqual(
            len(result["completed"]), 1
        )

        self.assertEqual(
            result["rejected"][0]["reason"],
            "INSUFFICIENT_WHOLE_SHARE_CAPITAL",
        )

    def test_28_dividend_available_following_session(self):
        self.write_actions([
            self.dividend(payment=D2)
        ])

        self.write_candidates([
            ("A", D0, 1),
            ("B", D2, 1),
        ])

        result = self.execute()

        self.assertEqual(
            len(result["completed"]), 2
        )

        self.assertAlmostEqual(
            result["completed"][1]["allocation_budget"],
            1016,
        )

        self.assertAlmostEqual(
            result["final_equity"], 1014
        )

    def test_29_result_fingerprints(self):
        result = self.execute()

        self.assertEqual(
            result["candidate_fingerprint"],
            file_sha256(self.candidate_path),
        )

        self.assertEqual(
            result["price_fingerprint"],
            file_sha256(self.price_path),
        )

        self.assertEqual(
            result["action_fingerprint"],
            file_sha256(self.action_path),
        )

    def test_30_execution_configuration_recorded(self):
        result = self.execute()

        config = result["execution_configuration"]

        self.assertEqual(
            config["starting_capital"], 1000
        )

        self.assertEqual(
            config["explicit_costs"]["fixed_order_fee"],
            "1",
        )

    def test_31_empty_candidates_rejected(self):
        self.write_candidates([])

        with self.assertRaises(ValueError):
            self.execute()

    def test_32_deterministic_result(self):
        self.assertEqual(
            self.execute(),
            self.execute(),
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
