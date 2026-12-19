import copy
import unittest

from datetime import timedelta

import exchange_calendars as xcals

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)

from app.research_prospective_evidence import (
    create_protocol_snapshot,
    verify_protocol_snapshot,
    append_evidence_record,
    verify_evidence_chain,
)

from tests.test_research_prospective_protocol import (
    ProspectiveProtocolAcceptance,
)


class ProspectiveEvidenceAcceptance(unittest.TestCase):

    def setUp(self):

        fixture = ProspectiveProtocolAcceptance()
        fixture.setUp()

        self.protocol = fixture.protocol

        self.snapshot = create_protocol_snapshot(
            self.protocol,
            snapshot_at="2026-12-01T12:00:00+00:00",
            fixture_mode=True,
        )

        self.sessions = self.snapshot[
            "payload"
        ]["evaluation_sessions"]

        self.calendar = xcals.get_calendar(
            "XNYS",
            start=self.sessions[0],
            end=self.sessions[-1],
        )

    def record(self, index=0):

        session = self.sessions[index]

        timestamp = (
            self.calendar.session_close(
                session
            ).to_pydatetime()
            + timedelta(minutes=5)
        )

        return {
            "session": session,
            "captured_at": timestamp.isoformat(),
            "status": "CAPTURED",
            "source_artifacts": {
                "synthetic_prices": "a" * 64,
            },
            "provider_provenance": "SYNTHETIC_PROVIDER",
            "candidates": [{
                "symbol": "A",
                "rank": 1,
                "score": 0.25,
                "approved": True,
            }],
            "corporate_action_status":
                "FIXTURE_NO_ACTIONS_DECLARED",
            "missing_reason": None,
        }

    def append(self, records=None, record=None):

        if records is None:
            records = []

        if record is None:
            record = self.record(len(records))

        return append_evidence_record(
            self.snapshot,
            records,
            record,
            fixture_mode=True,
        )

    def verify(self, records, **kwargs):

        return verify_evidence_chain(
            self.snapshot,
            records,
            fixture_mode=True,
            **kwargs,
        )

    def test_evidence_01_snapshot_verified(self):

        result = verify_protocol_snapshot(
            self.snapshot,
            fixture_mode=True,
        )

        self.assertTrue(result["snapshot_verified"])

    def test_evidence_02_calendar_duration(self):

        self.assertGreaterEqual(len(self.sessions), 120)

    def test_evidence_03_snapshot_deterministic(self):

        repeated = create_protocol_snapshot(
            self.protocol,
            snapshot_at="2026-12-01T12:00:00+00:00",
            fixture_mode=True,
        )

        self.assertEqual(self.snapshot, repeated)

    def test_evidence_04_fixture_required(self):

        with self.assertRaises(ValueError):

            create_protocol_snapshot(
                self.protocol,
                snapshot_at="2026-12-01T12:00:00+00:00",
            )

    def test_evidence_05_snapshot_before_preparation(self):

        with self.assertRaises(ValueError):

            create_protocol_snapshot(
                self.protocol,
                snapshot_at="2026-11-01T12:00:00+00:00",
                fixture_mode=True,
            )

    def test_evidence_06_snapshot_after_start(self):

        with self.assertRaises(ValueError):

            create_protocol_snapshot(
                self.protocol,
                snapshot_at="2027-01-05T12:00:00+00:00",
                fixture_mode=True,
            )

    def test_evidence_07_insufficient_exchange_sessions(self):

        self.protocol["evaluation"]["end"] = "2027-04-01"

        with self.assertRaises(ValueError):

            create_protocol_snapshot(
                self.protocol,
                snapshot_at="2026-12-01T12:00:00+00:00",
                fixture_mode=True,
            )

    def test_evidence_08_snapshot_mutation_detected(self):

        changed = copy.deepcopy(self.snapshot)

        changed["payload"]["protocol"][
            "execution"
        ]["starting_capital"] = 9000

        with self.assertRaises(ValueError):

            verify_protocol_snapshot(
                changed,
                fixture_mode=True,
            )

    def test_evidence_09_snapshot_anchor(self):

        result = verify_protocol_snapshot(
            self.snapshot,
            expected_snapshot_fingerprint=
                self.snapshot["snapshot_fingerprint"],
            fixture_mode=True,
        )

        self.assertTrue(result["external_anchor_checked"])

    def test_evidence_10_wrong_snapshot_anchor(self):

        with self.assertRaises(ValueError):

            verify_protocol_snapshot(
                self.snapshot,
                expected_snapshot_fingerprint="b" * 64,
                fixture_mode=True,
            )

    def test_evidence_11_empty_chain(self):

        result = self.verify([])

        self.assertEqual(result["record_count"], 0)
        self.assertEqual(result["captured_sessions"], 0)

    def test_evidence_12_first_record(self):

        self.assertEqual(
            self.verify(self.append())["captured_sessions"],
            1,
        )

    def test_evidence_13_multiple_records(self):

        records = self.append()
        records = self.append(records)

        self.assertEqual(
            self.verify(records)["record_count"],
            2,
        )

    def test_evidence_14_previous_hash(self):

        records = self.append()
        records = self.append(records)

        self.assertEqual(
            records[1]["payload"]["previous_hash"],
            records[0]["record_fingerprint"],
        )

    def test_evidence_15_duplicate_session(self):

        records = self.append()

        with self.assertRaises(ValueError):

            self.append(records, self.record(0))

    def test_evidence_16_skipped_session(self):

        with self.assertRaises(ValueError):

            self.append(record=self.record(1))

    def test_evidence_17_before_close(self):

        record = self.record()

        record["captured_at"] = (
            self.calendar.session_close(
                self.sessions[0]
            ).to_pydatetime()
            - timedelta(seconds=1)
        ).isoformat()

        with self.assertRaises(ValueError):
            self.append(record=record)

    def test_evidence_18_after_next_open(self):

        record = self.record()

        record["captured_at"] = (
            self.calendar.session_open(
                self.sessions[1]
            ).to_pydatetime().isoformat()
        )

        with self.assertRaises(ValueError):
            self.append(record=record)

    def test_evidence_19_timezone_required(self):

        record = self.record()
        record["captured_at"] = "2027-01-04T22:00:00"

        with self.assertRaises(ValueError):
            self.append(record=record)

    def test_evidence_20_artifact_hash_required(self):

        record = self.record()
        record["source_artifacts"] = {}

        with self.assertRaises(ValueError):
            self.append(record=record)

    def test_evidence_21_invalid_artifact_hash(self):

        record = self.record()

        record["source_artifacts"] = {
            "synthetic_prices": "invalid"
        }

        with self.assertRaises(ValueError):
            self.append(record=record)

    def test_evidence_22_candidate_rank(self):

        record = self.record()
        record["candidates"][0]["rank"] = 2

        with self.assertRaises(ValueError):
            self.append(record=record)

    def test_evidence_23_duplicate_symbol(self):

        record = self.record()

        candidate = dict(record["candidates"][0])
        candidate["rank"] = 2

        record["candidates"].append(candidate)

        with self.assertRaises(ValueError):
            self.append(record=record)

    def test_evidence_24_invalid_score(self):

        record = self.record()

        record["candidates"][0]["score"] = float("nan")

        with self.assertRaises(ValueError):
            self.append(record=record)

    def test_evidence_25_invalid_approval(self):

        record = self.record()

        record["candidates"][0]["approved"] = 1

        with self.assertRaises(ValueError):
            self.append(record=record)

    def test_evidence_26_missing_session_record(self):

        record = self.record()

        record.update(
            status="MISSING",
            candidates=[],
            source_artifacts={},
            missing_reason="Synthetic missing source",
            corporate_action_status="UNKNOWN",
        )

        result = self.verify(
            self.append(record=record)
        )

        self.assertEqual(result["missing_sessions"], 1)
        self.assertEqual(result["captured_sessions"], 0)

    def test_evidence_27_missing_with_candidates(self):

        record = self.record()

        record.update(
            status="MISSING",
            missing_reason="Synthetic missing source",
        )

        with self.assertRaises(ValueError):
            self.append(record=record)

    def test_evidence_28_modified_record(self):

        records = self.append()

        records[0]["payload"][
            "candidates"
        ][0]["score"] = 0.99

        with self.assertRaises(ValueError):
            self.verify(records)

    def test_evidence_29_reordered_chain(self):

        records = self.append()
        records = self.append(records)

        with self.assertRaises(ValueError):
            self.verify(list(reversed(records)))

    def test_evidence_30_truncation_with_anchor(self):

        records = self.append()
        records = self.append(records)

        head = records[-1]["record_fingerprint"]

        with self.assertRaises(ValueError):

            self.verify(
                records[:-1],
                expected_head_fingerprint=head,
            )

    def test_evidence_31_head_anchor_verified(self):

        records = self.append()

        result = self.verify(
            records,
            expected_head_fingerprint=
                records[-1]["record_fingerprint"],
        )

        self.assertTrue(
            result["external_head_anchor_checked"]
        )

    def test_evidence_32_input_unchanged(self):

        records = self.append()
        original = copy.deepcopy(records)

        record = self.record(1)
        original_record = copy.deepcopy(record)

        self.append(records, record)

        self.assertEqual(records, original)
        self.assertEqual(record, original_record)

    def test_evidence_33_coverage_accounting(self):

        result = self.verify(self.append())

        self.assertEqual(
            result["recorded_coverage"],
            1.0,
        )

        self.assertAlmostEqual(
            result["planned_coverage"],
            1 / len(self.sessions),
        )

    def test_evidence_34_no_authorizations(self):

        result = self.verify(self.append())

        for name in AUTHORIZATION_FIELDS:
            self.assertIs(result[name], False)

        self.assertEqual(
            result["authorization_gates"],
            {gate: False for gate in "ABCDEFG"},
        )

    def test_evidence_35_limitations_preserved(self):

        result = self.verify(self.append())

        self.assertFalse(result["evaluation_complete"])

        self.assertFalse(
            result["immutable_storage_established"]
        )

        self.assertFalse(
            result["trusted_timestamp_established"]
        )

        self.assertFalse(
            result["source_artifacts_independently_verified"]
        )

    def test_evidence_36_deterministic_chain(self):

        first = self.append()
        second = self.append()

        self.assertEqual(first, second)

        self.assertEqual(
            self.verify(first),
            self.verify(second),
        )
