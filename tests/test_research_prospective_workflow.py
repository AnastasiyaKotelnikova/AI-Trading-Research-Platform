import copy
import unittest

from unittest.mock import patch

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)

from app.research_prospective_evidence import (
    create_protocol_snapshot,
)

from app.research_prospective_workflow import (
    prepare_prospective_evaluation,
)

from tests import test_research_prospective_evidence as fixtures


class ProspectiveWorkflowAcceptance(unittest.TestCase):

    def setUp(self):

        self.fixture = fixtures.ProspectiveEvidenceAcceptance()
        self.fixture.setUp()

        self.snapshot = self.fixture.snapshot
        self.records = self.fixture.append()

    def prepare(self, records=None, snapshot=None, **changes):

        if records is None:
            records = self.records

        if snapshot is None:
            snapshot = self.snapshot

        arguments = {
            "snapshot": snapshot,
            "records": records,
            "expected_snapshot_fingerprint":
                snapshot["snapshot_fingerprint"],
            "expected_head_fingerprint": (
                records[-1]["record_fingerprint"]
                if records
                else snapshot["snapshot_fingerprint"]
            ),
            "fixture_mode": True,
        }

        arguments.update(changes)

        return prepare_prospective_evaluation(**arguments)

    def test_workflow_01_preparation_complete(self):

        self.assertEqual(
            self.prepare()["status"],
            "SYNTHETIC_PROSPECTIVE_PREPARATION_COMPLETE",
        )

    def test_workflow_02_fixture_required(self):

        with self.assertRaises(ValueError):
            self.prepare(fixture_mode=False)

    def test_workflow_03_snapshot_anchor_required(self):

        with self.assertRaises(ValueError):
            self.prepare(expected_snapshot_fingerprint=None)

    def test_workflow_04_head_anchor_required(self):

        with self.assertRaises(ValueError):
            self.prepare(expected_head_fingerprint=None)

    def test_workflow_05_wrong_snapshot_anchor(self):

        with self.assertRaises(ValueError):
            self.prepare(expected_snapshot_fingerprint="b" * 64)

    def test_workflow_06_wrong_head_anchor(self):

        with self.assertRaises(ValueError):
            self.prepare(expected_head_fingerprint="b" * 64)

    def test_workflow_07_empty_chain(self):

        result = self.prepare(records=[])

        self.assertEqual(result["recorded_session_count"], 0)
        self.assertEqual(result["candidate_count"], 0)
        self.assertFalse(result["operationally_ready"])

    def test_workflow_08_candidate_preservation(self):

        candidate = self.prepare()["manifest"][
            "candidate_manifest"
        ][0]

        self.assertEqual(candidate["symbol"], "A")
        self.assertEqual(candidate["rank"], 1)
        self.assertEqual(candidate["score"], 0.25)
        self.assertEqual(
            candidate["signal_date"],
            self.fixture.sessions[0],
        )

    def test_workflow_09_next_session_entry(self):

        candidate = self.prepare()["manifest"][
            "candidate_manifest"
        ][0]

        self.assertEqual(
            candidate["earliest_entry_session"],
            self.fixture.sessions[1],
        )

    def test_workflow_10_longer_entry_delay(self):

        protocol = copy.deepcopy(self.fixture.protocol)

        protocol["execution"]["entry_delay_sessions"] = 3

        snapshot = create_protocol_snapshot(
            protocol,
            snapshot_at="2026-12-01T12:00:00+00:00",
            fixture_mode=True,
        )

        from app.research_prospective_evidence import (
            append_evidence_record,
        )

        records = append_evidence_record(
            snapshot,
            [],
            self.fixture.record(),
            fixture_mode=True,
        )

        result = self.prepare(
            snapshot=snapshot,
            records=records,
        )

        self.assertEqual(
            result["manifest"]["candidate_manifest"][0][
                "earliest_entry_session"
            ],
            self.fixture.sessions[3],
        )

    def test_workflow_11_unapproved_candidate_excluded(self):

        record = self.fixture.record()
        record["candidates"][0]["approved"] = False

        result = self.prepare(
            records=self.fixture.append(record=record)
        )

        self.assertEqual(result["candidate_count"], 0)
        self.assertEqual(result["excluded_candidate_count"], 1)

        self.assertEqual(
            result["manifest"]["excluded_candidates"][0]["reason"],
            "CANDIDATE_NOT_APPROVED",
        )

    def test_workflow_12_unknown_actions_block_candidate(self):

        record = self.fixture.record()
        record["corporate_action_status"] = "UNKNOWN"

        result = self.prepare(
            records=self.fixture.append(record=record)
        )

        self.assertEqual(result["candidate_count"], 0)

        self.assertIn(
            "UNKNOWN_CORPORATE_ACTION_EVIDENCE",
            result["structural_blockers"],
        )

    def test_workflow_13_missing_session_preserved(self):

        record = self.fixture.record()

        record.update(
            status="MISSING",
            source_artifacts={},
            candidates=[],
            corporate_action_status="UNKNOWN",
            missing_reason="Synthetic missing source",
        )

        result = self.prepare(
            records=self.fixture.append(record=record)
        )

        self.assertEqual(result["missing_session_count"], 1)
        self.assertEqual(result["captured_session_count"], 0)

        self.assertEqual(
            result["manifest"]["missing_sessions"],
            [self.fixture.sessions[0]],
        )

    def test_workflow_14_coverage_accounting(self):

        result = self.prepare()

        self.assertEqual(result["recorded_coverage"], 1.0)

        self.assertAlmostEqual(
            result["planned_coverage"],
            1 / len(self.fixture.sessions),
        )

        self.assertFalse(
            result["planned_coverage_requirement_met"]
        )

    def test_workflow_15_observation_milestones(self):

        result = self.prepare()

        self.assertFalse(
            result["minimum_capture_count_reached"]
        )

        self.assertFalse(
            result["extended_capture_count_reached"]
        )

        self.assertFalse(result["all_sessions_recorded"])

    def test_workflow_16_source_fingerprint_preserved(self):

        result = self.prepare()

        self.assertEqual(
            result["manifest"]["session_manifest"][0][
                "source_artifacts"
            ],
            {"synthetic_prices": "a" * 64},
        )

        self.assertEqual(
            result["manifest"]["candidate_manifest"][0][
                "source_record_fingerprint"
            ],
            self.records[0]["record_fingerprint"],
        )

    def test_workflow_17_protocol_configuration_preserved(self):

        manifest = self.prepare()["manifest"]

        protocol = self.snapshot["payload"]["protocol"]

        self.assertEqual(
            manifest["execution_configuration"],
            protocol["execution"],
        )

        self.assertEqual(
            manifest["benchmark_configuration"],
            protocol["benchmarks"],
        )

        self.assertEqual(
            manifest["economic_thresholds"],
            protocol["economic_thresholds"],
        )

    def test_workflow_18_modified_evidence_rejected(self):

        records = copy.deepcopy(self.records)

        records[0]["payload"]["candidates"][0]["score"] = 99

        with self.assertRaises(ValueError):
            self.prepare(records=records)

    def test_workflow_19_deterministic_result(self):

        self.assertEqual(self.prepare(), self.prepare())

    def test_workflow_20_fingerprints_verified(self):

        result = self.prepare()

        self.assertEqual(
            result["manifest_fingerprint"],
            protocol_fingerprint(result["manifest"]),
        )

        expected = result.pop("result_fingerprint")

        self.assertEqual(
            expected,
            protocol_fingerprint(result),
        )

    def test_workflow_21_input_isolation(self):

        snapshot_before = copy.deepcopy(self.snapshot)
        records_before = copy.deepcopy(self.records)

        result = self.prepare()

        result["manifest"]["candidate_manifest"][0]["score"] = 99

        self.assertEqual(self.snapshot, snapshot_before)
        self.assertEqual(self.records, records_before)

    def test_workflow_22_authorization_gates_closed(self):

        result = self.prepare()

        for name in AUTHORIZATION_FIELDS:
            self.assertIs(result[name], False)

        self.assertEqual(
            result["authorization_gates"],
            {gate: False for gate in "ABCDEFG"},
        )

        self.assertFalse(result["execution_authorized"])
        self.assertFalse(result["backtest_executed"])
        self.assertFalse(result["evaluation_complete"])

    def test_workflow_23_operational_limitations_preserved(self):

        result = self.prepare()

        self.assertFalse(result["operationally_ready"])
        self.assertFalse(result["immutable_storage_established"])
        self.assertFalse(result["trusted_timestamp_established"])

        self.assertFalse(
            result["source_artifacts_independently_verified"]
        )

        self.assertIn(
            "PROVIDER_USAGE_NOT_AUTHORIZED",
            result["operational_blockers"],
        )

    def test_workflow_24_existing_contracts_reused(self):

        from app import research_prospective_workflow as workflow

        with patch.object(
            workflow,
            "verify_protocol_snapshot",
            wraps=workflow.verify_protocol_snapshot,
        ) as snapshot_check:

            with patch.object(
                workflow,
                "verify_evidence_chain",
                wraps=workflow.verify_evidence_chain,
            ) as evidence_check:

                result = self.prepare()

        snapshot_check.assert_called_once()
        evidence_check.assert_called_once()

        self.assertTrue(result["snapshot_verified"])
        self.assertTrue(result["evidence_chain_verified"])
