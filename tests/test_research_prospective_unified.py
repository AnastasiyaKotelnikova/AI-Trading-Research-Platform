import copy
import unittest

from unittest.mock import patch

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
)

from app.research_prospective_unified import (
    run_prospective_synthetic_integration,
)

from app.research_backtest_workflow import (
    run_research_workflow,
)

from tests import test_research_prospective_evidence as fixtures


class ProspectiveUnifiedAcceptance(unittest.TestCase):

    def setUp(self):

        self.fixture = fixtures.ProspectiveEvidenceAcceptance()
        self.fixture.setUp()

        self.snapshot = self.fixture.snapshot
        self.records = self.fixture.append()

    def execute(self, **changes):

        arguments = {
            "snapshot": self.snapshot,
            "records": self.records,
            "expected_snapshot_fingerprint":
                self.snapshot["snapshot_fingerprint"],
            "expected_head_fingerprint":
                self.records[-1]["record_fingerprint"],
            "candidate_sectors": {"A": "TECHNOLOGY"},
            "fixture_mode": True,
        }

        arguments.update(changes)

        return run_prospective_synthetic_integration(
            **arguments
        )

    def test_unified_01_complete_integration(self):

        result = self.execute()

        self.assertEqual(
            result["status"],
            "SYNTHETIC_PROSPECTIVE_INTEGRATION_COMPLETE",
        )

        self.assertTrue(
            result["synthetic_backtest_executed"]
        )

    def test_unified_02_fixture_required(self):

        with self.assertRaises(PermissionError):
            self.execute(fixture_mode=False)

    def test_unified_03_snapshot_anchor_required(self):

        with self.assertRaises(ValueError):
            self.execute(
                expected_snapshot_fingerprint=None
            )

    def test_unified_04_head_anchor_required(self):

        with self.assertRaises(ValueError):
            self.execute(
                expected_head_fingerprint=None
            )

    def test_unified_05_wrong_anchor_rejected(self):

        with self.assertRaises(ValueError):
            self.execute(
                expected_head_fingerprint="b" * 64
            )

    def test_unified_06_modified_evidence_rejected(self):

        records = copy.deepcopy(self.records)

        records[0]["payload"]["candidates"][0]["score"] = 99

        with self.assertRaises(ValueError):
            self.execute(records=records)

    def test_unified_07_missing_sector_rejected(self):

        with self.assertRaises(ValueError):
            self.execute(candidate_sectors={})

    def test_unified_08_existing_workflow_reused(self):

        with patch(
            "app.research_prospective_unified."
            "run_research_workflow",
            wraps=run_research_workflow,
        ) as workflow:

            self.execute()

        workflow.assert_called_once()

        arguments = workflow.call_args.kwargs

        self.assertTrue(arguments["fixture_mode"])
        self.assertTrue(arguments["strict"])

        self.assertIsNotNone(
            arguments["capital_limits"]
        )

        self.assertEqual(
            arguments["candidate_sectors"],
            {"A": "TECHNOLOGY"},
        )

    def test_unified_09_real_synthetic_trade_completed(self):

        result = self.execute()

        engine = result["workflow_report"]["engine_result"]

        self.assertEqual(
            len(engine["completed"]),
            1,
        )

        trade = engine["completed"][0]

        self.assertEqual(trade["symbol"], "A")
        self.assertGreater(trade["shares"], 0)

    def test_unified_10_next_session_entry(self):

        engine = self.execute()[
            "workflow_report"
        ]["engine_result"]

        trade = engine["completed"][0]

        self.assertEqual(
            trade["signal_date"],
            self.fixture.sessions[0],
        )

        self.assertEqual(
            trade["entry_date"],
            self.fixture.sessions[1],
        )

    def test_unified_11_time_exit(self):

        engine = self.execute()[
            "workflow_report"
        ]["engine_result"]

        trade = engine["completed"][0]

        self.assertEqual(
            trade["outcome"],
            "TIME_EXIT",
        )

        holding = self.fixture.protocol[
            "execution"
        ]["holding_sessions"]

        self.assertEqual(
            trade["exit_date"],
            self.fixture.sessions[holding],
        )

    def test_unified_12_costs_reduce_equity(self):

        engine = self.execute()[
            "workflow_report"
        ]["engine_result"]

        self.assertLess(
            engine["final_equity"],
            7000,
        )

        self.assertGreater(
            engine["completed"][0]["total_cost"],
            0,
        )

    def test_unified_13_candidate_fingerprint(self):

        result = self.execute()

        engine = result["workflow_report"]["engine_result"]

        self.assertEqual(
            engine["candidate_fingerprint"],
            result["artifact_fingerprints"]["candidates"],
        )

    def test_unified_14_price_fingerprint(self):

        result = self.execute()

        engine = result["workflow_report"]["engine_result"]

        self.assertEqual(
            engine["price_fingerprint"],
            result["artifact_fingerprints"]["prices"],
        )

    def test_unified_15_action_fingerprint(self):

        result = self.execute()

        engine = result["workflow_report"]["engine_result"]

        self.assertEqual(
            engine["action_fingerprint"],
            result["artifact_fingerprints"]["actions"],
        )

    def test_unified_16_benchmark_reports(self):

        report = self.execute()["workflow_report"]

        self.assertIn("SPY", report["benchmarks"])
        self.assertIn("QQQ", report["benchmarks"])
        self.assertIn("cash_baseline", report)
        self.assertIn("performance", report)

    def test_unified_17_temporary_artifacts_removed(self):

        self.assertTrue(
            self.execute()["temporary_artifacts_removed"]
        )

    def test_unified_18_authorizations_closed(self):

        result = self.execute()

        for name in AUTHORIZATION_FIELDS:
            self.assertIs(result[name], False)

        self.assertTrue(
            all(
                value is False
                for value in
                result["authorization_gates"].values()
            )
        )

    def test_unified_19_no_operational_acceptance(self):

        result = self.execute()

        for name in (
            "historical_backtest_executed",
            "operationally_ready",
            "evaluation_complete",
            "execution_authorized",
            "external_data_acquired",
        ):
            self.assertIs(result[name], False)

    def test_unified_20_input_isolation(self):

        snapshot_before = copy.deepcopy(self.snapshot)
        records_before = copy.deepcopy(self.records)

        self.execute()

        self.assertEqual(
            self.snapshot,
            snapshot_before,
        )

        self.assertEqual(
            self.records,
            records_before,
        )

    def test_unified_21_deterministic_artifacts(self):

        first = self.execute()
        second = self.execute()

        self.assertEqual(
            first["artifact_fingerprints"],
            second["artifact_fingerprints"],
        )

        self.assertEqual(
            first["adapter_input_fingerprint"],
            second["adapter_input_fingerprint"],
        )

    def test_unified_22_no_external_price_interface(self):

        with self.assertRaises(TypeError):

            self.execute(
                price_provenance="external.csv"
            )

    def test_unified_23_tail_policy_fail_closed(self):

        with patch(
            "app.research_prospective_unified."
            "prepare_execution_inputs",
            return_value={
                "post_evaluation_tail_sessions":
                    ["2027-08-02"]
            },
        ):

            with self.assertRaises(ValueError):
                self.execute()

    def test_unified_24_limitations_preserved(self):

        limitations = self.execute()["limitations"]

        for name in (
            "NO_ACTUAL_MOMENTUM_SIGNAL_GENERATION",
            "CAPTURED_SOURCE_ARTIFACTS_NOT_VERIFIED",
            "NO_LIQUIDITY_RANKING_BASELINE",
            "NO_RANDOM_SELECTION_BASELINE",
            "NO_ECONOMIC_ACCEPTANCE",
        ):
            self.assertIn(name, limitations)
