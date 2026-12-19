import csv
import json
import unittest

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from app.research_backtest_engine import (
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

from app.research_exchange_calendar import (
    build_execution_sessions,
)

from app.research_backtest_workflow import (
    run_research_workflow,
    save_research_report,
    compare_from_initial_capital,
    validate_equity_curve,
    build_research_report,
    fingerprint,
    json_value,
    preceding_session,
)


class WorkflowAcceptance(unittest.TestCase):

    def setUp(self):

        self.temp = TemporaryDirectory()

        self.addCleanup(
            self.temp.cleanup
        )

        self.root = Path(
            self.temp.name
        )

        self.start = "2026-01-05"
        self.end = "2026-01-07"

        self.sessions = tuple(
            build_execution_sessions(
                self.start,
                self.end,
                2,
            )
        )

        self.prices = self.root / "prices.csv"
        self.actions = self.root / "actions.csv"
        self.candidates = self.root / "candidates.csv"
        self.benchmark = self.root / "benchmark.csv"

        self.evidence = (
            self.root / "fixture_evidence.txt"
        )

        self.evidence.write_text(
            "Synthetic fixture evidence only.",
            encoding="utf-8",
        )

        self.write_csv(
            self.prices,
            PRICE_COLUMNS,
            [
                ("A", session, 100, 100, 100, 100)
                for session in self.sessions
            ],
        )

        self.write_csv(
            self.actions,
            ACTION_COLUMNS,
            [],
        )

        self.write_csv(
            self.candidates,
            CANDIDATE_COLUMNS,
            [
                ("A", self.start, 1),
            ],
        )

        self.write_csv(
            self.benchmark,
            ("Date", "Adjusted_Close"),
            [
                (
                    preceding_session(
                        self.sessions[0]
                    ),
                    100,
                ),
                *[
                    (session, 100 + index)
                    for index, session in enumerate(
                        self.sessions,
                        1,
                    )
                ],
            ],
        )

        self.config = PortfolioConfig(
            starting_capital=1000,
            max_positions=2,
            allocation_pct=100,
            hold_sessions=2,
            stop_pct=5,
            target_pct=8,
            round_trip_cost_pct=0,
            execution_costs=ExecutionCostConfig(
                fixed_order_fee=1,
            ),
        )

    def write_csv(
        self,
        path,
        columns,
        rows,
    ):

        with path.open(
            "w",
            newline="",
            encoding="utf-8",
        ) as handle:

            writer = csv.writer(handle)

            writer.writerow(columns)

            writer.writerows(rows)

    def artifact(self, path):

        return ArtifactFingerprint(
            str(path),
            file_sha256(path),
        )

    def price_provenance(self):

        return DatasetProvenance(
            artifact=self.artifact(
                self.prices
            ),
            source="SYNTHETIC_PRICE_PROVIDER",
            coverage_start=self.sessions[0],
            coverage_end=self.sessions[-1],
            symbols=frozenset(("A",)),
            price_basis="AS_TRADED_UNADJUSTED",
            evidence=(
                self.artifact(self.evidence),
            ),
            point_in_time_verified=True,
            completeness_verified=True,
            price_basis_verified=True,
        )

    def action_provenance(self):

        return DatasetProvenance(
            artifact=self.artifact(
                self.actions
            ),
            source="SYNTHETIC_ACTION_PROVIDER",
            coverage_start=self.sessions[0],
            coverage_end=self.sessions[-1],
            symbols=frozenset(("A",)),
            evidence=(
                self.artifact(self.evidence),
            ),
            point_in_time_verified=True,
            completeness_verified=True,
        )

    def execute(self, **changes):

        values = {
            "signal_start": self.start,
            "signal_end": self.end,
            "candidate_artifact":
                self.artifact(self.candidates),
            "price_provenance":
                self.price_provenance(),
            "action_provenance":
                self.action_provenance(),
            "config": self.config,
            "benchmark_artifacts": {
                "SYNTHETIC_MARKET":
                    self.artifact(self.benchmark),
            },
            "strict": True,
            "fixture_mode": True,
        }

        values.update(changes)

        return run_research_workflow(
            **values
        )

    def test_01_complete_workflow(self):

        report = self.execute()

        self.assertEqual(
            report["status"],
            "RESEARCH_WORKFLOW_REPORT_COMPLETE",
        )

        self.assertEqual(
            report["provenance_status"],
            VERIFIED,
        )

        self.assertTrue(
            report["input_contract_accepted"]
        )

    def test_02_execution_cost_accounting(self):

        report = self.execute()

        self.assertAlmostEqual(
            report["performance"]["Final_Equity"],
            998.0,
        )

        self.assertAlmostEqual(
            report["performance"]["Total_Return_Pct"],
            -0.2,
        )

    def test_03_deterministic_report(self):

        first = self.execute()
        second = self.execute()

        self.assertEqual(first, second)

    def test_04_initial_capital_benchmark(self):

        report = self.execute()

        comparison = report["benchmarks"][
            "SYNTHETIC_MARKET"
        ]

        self.assertAlmostEqual(
            comparison["Portfolio_Return_Pct"],
            -0.2,
        )

        self.assertAlmostEqual(
            comparison["Benchmark_Return_Pct"],
            len(self.sessions),
        )

    def test_05_first_session_loss_retained(self):

        equity = pd.DataFrame({
            "Date": ["2026-01-05", "2026-01-06"],
            "Equity": [900, 950],
        })

        benchmark = pd.DataFrame({
            "Date": [
                "2026-01-02",
                "2026-01-05",
                "2026-01-06",
            ],
            "Adjusted_Close": [
                100, 102, 104,
            ],
        })

        result = compare_from_initial_capital(
            equity,
            benchmark,
            1000,
            "2026-01-02",
            "FIXTURE",
        )

        self.assertAlmostEqual(
            result["Portfolio_Return_Pct"],
            -5,
        )

        self.assertAlmostEqual(
            result["Benchmark_Return_Pct"],
            4,
        )

    def test_06_default_execution_lock(self):

        with self.assertRaises(
            PermissionError
        ):

            self.execute(
                fixture_mode=False
            )

    def test_07_real_provider_blocked(self):

        provenance = replace(
            self.price_provenance(),
            source="YAHOO",
        )

        with self.assertRaises(
            PermissionError
        ):

            self.execute(
                price_provenance=provenance
            )

    def test_08_strict_rejects_provisional(self):

        provenance = replace(
            self.price_provenance(),
            completeness_verified=False,
        )

        with self.assertRaises(ValueError):

            self.execute(
                price_provenance=provenance
            )

    def test_09_provisional_report(self):

        provenance = replace(
            self.price_provenance(),
            completeness_verified=False,
        )

        report = self.execute(
            price_provenance=provenance,
            strict=False,
        )

        self.assertEqual(
            report["provenance_status"],
            PROVISIONAL,
        )

        self.assertFalse(
            report["input_contract_accepted"]
        )

    def test_10_unknown_price_basis_blocked(self):

        provenance = replace(
            self.price_provenance(),
            price_basis="UNKNOWN",
        )

        with self.assertRaises(ValueError):

            self.execute(
                price_provenance=provenance,
                strict=False,
            )

    def test_11_benchmark_hash_mismatch(self):

        artifact = self.artifact(
            self.benchmark
        )

        with self.benchmark.open(
            "a",
            encoding="utf-8",
        ) as handle:

            handle.write("\n")

        with self.assertRaises(ValueError):

            self.execute(
                benchmark_artifacts={
                    "MARKET": artifact,
                },
            )

    def test_12_missing_benchmark_baseline(self):

        self.write_csv(
            self.benchmark,
            ("Date", "Adjusted_Close"),
            [
                (session, 100)
                for session in self.sessions
            ],
        )

        with self.assertRaises(ValueError):

            self.execute()

    def test_13_missing_benchmark_session(self):

        self.write_csv(
            self.benchmark,
            ("Date", "Adjusted_Close"),
            [
                (
                    preceding_session(
                        self.sessions[0]
                    ),
                    100,
                ),
                *[
                    (session, 100)
                    for session in self.sessions[:-1]
                ],
            ],
        )

        with self.assertRaises(ValueError):

            self.execute()

    def test_14_duplicate_benchmark_date(self):

        self.write_csv(
            self.benchmark,
            ("Date", "Adjusted_Close"),
            [
                (self.start, 100),
                (self.start, 101),
            ],
        )

        with self.assertRaises(ValueError):

            self.execute()

    def test_15_invalid_benchmark_price(self):

        self.write_csv(
            self.benchmark,
            ("Date", "Adjusted_Close"),
            [
                (self.start, -100),
            ],
        )

        with self.assertRaises(ValueError):

            self.execute()

    def test_16_empty_benchmark_mapping(self):

        with self.assertRaises(ValueError):

            self.execute(
                benchmark_artifacts={}
            )

    def test_17_equity_session_mismatch(self):

        with self.assertRaises(ValueError):

            validate_equity_curve(
                [
                    {
                        "Date": self.start,
                        "Equity": 1000,
                    }
                ],
                self.sessions,
            )

    def test_18_incomplete_execution(self):

        report = self.execute()

        engine = dict(
            report["engine_result"]
        )

        engine["equity_curve"] = []

        result = build_research_report(
            engine_result=engine,
            config=self.config,
            sessions=self.sessions,
            benchmark_artifacts={},
            input_fingerprint="fixture",
        )

        self.assertIsNone(
            result["performance"]
        )

        self.assertEqual(
            result["status"],
            "INCOMPLETE_EXECUTION_NO_FINAL_METRICS",
        )

    def test_19_explicit_blocked_status(self):

        report = self.execute()

        engine = dict(
            report["engine_result"]
        )

        engine["status"] = "BLOCKED"

        result = build_research_report(
            engine_result=engine,
            config=self.config,
            sessions=self.sessions,
            benchmark_artifacts={},
            input_fingerprint="fixture",
        )

        self.assertIsNone(
            result["performance"]
        )

    def test_20_no_production_authorizations(self):

        report = self.execute()

        for flag in (
            "historical_data_certified",
            "economic_acceptance",
            "production_approved",
            "paper_trading_approved",
            "live_trading_approved",
        ):

            self.assertIs(
                report[flag],
                False,
            )

    def test_21_save_report(self):

        report = self.execute()

        destination = (
            self.root / "report.json"
        )

        artifact = save_research_report(
            report,
            destination,
        )

        self.assertEqual(
            artifact.sha256,
            file_sha256(destination),
        )

        self.assertEqual(
            json.loads(
                destination.read_text(
                    encoding="utf-8"
                )
            ),
            report,
        )

    def test_22_prevent_report_overwrite(self):

        report = self.execute()

        destination = (
            self.root / "report.json"
        )

        save_research_report(
            report,
            destination,
        )

        with self.assertRaises(
            FileExistsError
        ):

            save_research_report(
                report,
                destination,
            )

    def test_23_tampered_report_blocked(self):

        report = self.execute()

        report["performance"][
            "Final_Equity"
        ] = 999999

        with self.assertRaises(ValueError):

            save_research_report(
                report,
                self.root / "report.json",
            )

    def test_24_nonfinite_report_blocked(self):

        with self.assertRaises(ValueError):

            json_value(
                float("nan")
            )

    def test_25_configuration_fingerprint(self):

        first = self.execute()

        second = self.execute(
            config=replace(
                self.config,
                starting_capital=2000,
            )
        )

        self.assertNotEqual(
            first["input_fingerprint"],
            second["input_fingerprint"],
        )

    def test_26_result_fingerprint(self):

        report = self.execute()

        expected = report.pop(
            "result_fingerprint"
        )

        self.assertEqual(
            expected,
            fingerprint(report),
        )


if __name__ == "__main__":
    unittest.main()
