"""Acceptance of comparable synthetic benchmark execution."""

import unittest

from copy import deepcopy
from unittest.mock import patch
from pathlib import Path

from app.research_prospective_benchmark_execution import (
    prepare_comparable_benchmarks,
    run_comparable_benchmark_execution,
    PORTFOLIO_NAMES,
    _net_return,
)

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)

from tests import (
    test_research_prospective_capture_workflow
    as capture_workflow_tests
)


class ComparableBenchmarkExecutionAcceptance(
    unittest.TestCase
):

    def setUp(self):

        self.fixture = (
            capture_workflow_tests
            .CaptureWorkflowAcceptance()
        )

        self.addCleanup(
            self.fixture.doCleanups
        )

        self.fixture.setUp()

        self.head = self.fixture.capture()[
            "head_fingerprint"
        ]

        self.arguments = (
            self.fixture.replay_arguments(
                self.head
            )
        )

        self.sectors = {
            "AAA": "TECHNOLOGY",
        }

    def prepare(self, **changes):

        arguments = dict(self.arguments)
        arguments.update(changes)

        return prepare_comparable_benchmarks(
            **arguments
        )

    def execute(self, **changes):

        arguments = {
            **self.arguments,
            "candidate_sectors":
                self.sectors,
        }

        arguments.update(changes)

        return run_comparable_benchmark_execution(
            **arguments
        )

    def test_01_preparation_fixture_gate(self):

        with self.assertRaises(PermissionError):
            self.prepare(fixture_mode=False)

    def test_02_execution_fixture_gate(self):

        with self.assertRaises(PermissionError):
            self.execute(fixture_mode=1)

    def test_03_original_head_required(self):

        with self.assertRaises(ValueError):
            self.prepare(
                expected_head_fingerprint=None
            )

    def test_04_wrong_head_rejected(self):

        with self.assertRaises(ValueError):
            self.prepare(
                expected_head_fingerprint="0" * 64
            )

    def test_05_wrong_snapshot_rejected(self):

        with self.assertRaises(ValueError):
            self.prepare(
                expected_snapshot_fingerprint=
                    "0" * 64
            )

    def test_06_three_portfolios(self):

        result = self.prepare()

        self.assertEqual(
            set(result["chains"]),
            set(PORTFOLIO_NAMES),
        )

    def test_07_original_chain_preserved(self):

        result = self.prepare()

        original = self.fixture.replay(
            self.head
        )

        self.assertEqual(
            result["chains"]["MOMENTUM"],
            original["records"],
        )

        self.assertEqual(
            result["heads"]["MOMENTUM"],
            self.head,
        )

    def test_08_derived_heads_distinct(self):

        result = self.prepare()

        self.assertEqual(
            len(set(result["heads"].values())),
            3,
        )

    def test_09_session_alignment(self):

        result = self.prepare()

        sessions = []

        for records in result["chains"].values():

            sessions.append([
                record["payload"]["session"]
                for record in records
            ])

        self.assertTrue(
            all(
                value == sessions[0]
                for value in sessions
            )
        )

    def test_10_candidate_continuity(self):

        result = self.prepare()

        for records in result["chains"].values():

            self.assertEqual(
                [
                    item["symbol"]
                    for item in records[0][
                        "payload"
                    ]["candidates"]
                ],
                ["AAA"],
            )

    def test_11_action_status_preserved(self):

        result = self.prepare()

        for records in result["chains"].values():

            self.assertEqual(
                records[0]["payload"][
                    "corporate_action_status"
                ],
                "FIXTURE_NO_ACTIONS_DECLARED",
            )

    def test_12_deterministic_preparation(self):

        self.assertEqual(
            self.prepare(),
            self.prepare(),
        )

    def test_13_manifest_fingerprint(self):

        result = self.prepare()

        self.assertEqual(
            result["comparison_input_fingerprint"],
            protocol_fingerprint(
                result["manifest"]
            ),
        )

    def test_14_preparation_no_execution(self):

        with patch(
            "app.research_prospective_benchmark_execution."
            "run_prospective_synthetic_integration"
        ) as engine:

            result = self.prepare()

            engine.assert_not_called()

        self.assertFalse(
            result["backtest_executed"]
        )

    def test_15_actual_synthetic_comparison(self):

        result = self.execute()

        self.assertEqual(
            result["status"],
            "SYNTHETIC_BENCHMARK_COMPARISON_COMPLETE",
        )

        self.assertTrue(
            result["synthetic_backtest_executed"]
        )

        self.assertEqual(
            set(result["executions"]),
            set(PORTFOLIO_NAMES),
        )

    def test_16_independent_portfolios(self):

        result = self.execute()

        portfolios = list(
            result["executions"].values()
        )

        self.assertEqual(
            len({
                id(item["workflow_report"])
                for item in portfolios
            }),
            3,
        )

        for item in portfolios:

            self.assertEqual(
                item["candidate_count"],
                1,
            )

    def test_17_equal_fixture_returns(self):

        result = self.execute()

        values = list(
            result["portfolio_returns_pct"].values()
        )

        for value in values:

            self.assertAlmostEqual(
                value,
                values[0],
            )

    def test_18_excess_return_formula(self):

        result = self.execute()

        returns = result[
            "portfolio_returns_pct"
        ]

        for name, excess in result[
            "momentum_excess_return_pp"
        ].items():

            self.assertAlmostEqual(
                excess,
                returns["MOMENTUM"] - returns[name],
            )

        self.assertEqual(
            set(result["momentum_excess_return_pp"]),
            {
                "LIQUIDITY_RANKING",
                "RANDOM_SELECTION",
            },
        )

    def test_19_execution_window_alignment(self):

        result = self.execute()

        windows = [
            item["execution_sessions"]
            for item in result["executions"].values()
        ]

        self.assertTrue(
            all(
                window == windows[0]
                for window in windows
            )
        )

    def test_20_original_store_read_only(self):

        path = Path(self.fixture.path)

        before = path.read_bytes()

        self.execute()

        self.assertEqual(
            path.read_bytes(),
            before,
        )

    def test_21_invalid_return_rejected(self):

        for value in (
            float("nan"),
            float("inf"),
            float("-inf"),
        ):

            with self.subTest(value=value):

                with self.assertRaises(ValueError):

                    _net_return({
                        "workflow_report": {
                            "performance": {
                                "Total_Return_Pct":
                                    value,
                            },
                        },
                    })

    def test_22_replay_failure_blocks_execution(self):

        with patch(
            "app.research_prospective_benchmark_execution."
            "run_prospective_synthetic_integration"
        ) as engine:

            with self.assertRaises(ValueError):

                self.execute(
                    expected_head_fingerprint=
                        "0" * 64
                )

            engine.assert_not_called()

    def test_23_missing_sector_rejected(self):

        with self.assertRaises(ValueError):
            self.execute(
                candidate_sectors={}
            )

    def test_24_authorization_safeguards(self):

        result = self.execute()

        for field in AUTHORIZATION_FIELDS:

            self.assertIs(
                result[field],
                False,
            )

        for gate in result[
            "authorization_gates"
        ].values():

            self.assertIs(gate, False)

        self.assertFalse(
            result["historical_backtest_executed"]
        )

        self.assertFalse(
            result["execution_authorized"]
        )

        self.assertTrue(
            result["original_evidence_preserved"]
        )

        self.assertEqual(
            result["comparison_fingerprint"],
            protocol_fingerprint(
                result["manifest"]
            ),
        )


if __name__ == "__main__":
    unittest.main()
