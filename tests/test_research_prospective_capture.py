"""Acceptance tests for transactional synthetic evidence capture."""

import unittest
from copy import deepcopy
from datetime import timedelta
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import sqlite3

import exchange_calendars as xcals

from app.research_prospective_capture import (
    initialize_capture_store,
    verify_capture_store,
    capture_session,
    read_capture_artifact,
)

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
)

from app.research_prospective_evidence import (
    create_protocol_snapshot,
)

from tests import test_research_prospective_protocol as protocol_tests
from tests import test_research_prospective_signals as signal_tests


class ProspectiveCaptureAcceptance(unittest.TestCase):

    def setUp(self):

        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.path = (
            Path(self.temp.name)
            / "evidence.synthetic.sqlite3"
        )

        fixture = protocol_tests.ProspectiveProtocolAcceptance()
        fixture.setUp()

        self.snapshot = create_protocol_snapshot(
            fixture.protocol,
            snapshot_at="2026-12-01T12:00:00+00:00",
            fixture_mode=True,
        )

        self.anchor = self.snapshot["snapshot_fingerprint"]

        self.calendar = xcals.get_calendar(
            "XNYS",
            start="2026-07-01",
            end="2027-12-31",
        )

        self.sessions = self.snapshot["payload"]["evaluation_sessions"]

        self.initialize()

    def initialize(self, **changes):

        args = {
            "path": self.path,
            "snapshot": self.snapshot,
            "expected_snapshot_fingerprint": self.anchor,
            "fixture_mode": True,
        }

        args.update(changes)

        return initialize_capture_store(**args)

    def verify(self, **changes):

        args = {
            "path": self.path,
            "expected_snapshot_fingerprint": self.anchor,
            "fixture_mode": True,
        }

        args.update(changes)

        return verify_capture_store(**args)

    def fixture_record(self, index=0, missing=False):

        session = self.sessions[index]

        captured_at = (
            self.calendar.session_close(session)
            .to_pydatetime()
            + timedelta(minutes=60)
        ).isoformat()

        artifacts = (
            {}
            if missing
            else {
                "synthetic_prices": b"AAA,100,101,102\n",
                "synthetic_universe": b"AAA\n",
            }
        )

        record = {
            "session": session,
            "captured_at": captured_at,
            "status": "MISSING" if missing else "CAPTURED",
            "source_artifacts": {
                name: sha256(content).hexdigest()
                for name, content in artifacts.items()
            },
            "provider_provenance": "SYNTHETIC_PROVIDER",
            "candidates": (
                []
                if missing
                else [{
                    "symbol": "AAA",
                    "rank": 1,
                    "score": 0.25,
                    "approved": True,
                }]
            ),
            "corporate_action_status":
                "FIXTURE_NO_ACTIONS_DECLARED",
            "missing_reason":
                "SYNTHETIC_MISSING_DATA" if missing else None,
        }

        return record, artifacts

    def capture(self, index=0, missing=False, head=None, **changes):

        record, artifacts = self.fixture_record(
            index=index,
            missing=missing,
        )

        args = {
            "path": self.path,
            "record": record,
            "artifacts": artifacts,
            "expected_snapshot_fingerprint": self.anchor,
            "expected_head_fingerprint": head,
            "fixture_mode": True,
        }

        args.update(changes)

        return capture_session(**args)

    def modify(self, sql, args=()):

        connection = sqlite3.connect(self.path)

        try:
            connection.execute(sql, args)
            connection.commit()
        finally:
            connection.close()

    def test_capture_01_empty_store(self):

        result = self.verify()

        self.assertEqual(result["record_count"], 0)
        self.assertEqual(result["artifact_count"], 0)
        self.assertEqual(result["snapshot"], self.snapshot)

    def test_capture_02_fixture_required(self):

        with self.assertRaises(PermissionError):
            self.verify(fixture_mode=False)

        with self.assertRaises(PermissionError):
            self.capture(fixture_mode=False)

        with self.assertRaises(PermissionError):
            self.initialize(fixture_mode=False)

    def test_capture_03_no_store_replacement(self):

        original = self.path.read_bytes()

        with self.assertRaises(FileExistsError):
            self.initialize()

        self.assertEqual(self.path.read_bytes(), original)

    def test_capture_04_snapshot_anchor_required(self):

        with self.assertRaises(ValueError):
            self.verify(expected_snapshot_fingerprint=None)

    def test_capture_05_wrong_snapshot_anchor(self):

        with self.assertRaises(ValueError):
            self.verify(expected_snapshot_fingerprint="0" * 64)

    def test_capture_06_first_session(self):

        result = self.capture()

        self.assertEqual(result["record_count"], 1)
        self.assertEqual(result["artifact_count"], 2)

        self.assertEqual(
            result["status"],
            "SYNTHETIC_SESSION_CAPTURED",
        )

    def test_capture_07_multiple_sessions(self):

        first = self.capture()

        second = self.capture(
            index=1,
            head=first["head_fingerprint"],
        )

        self.assertEqual(second["record_count"], 2)
        self.assertEqual(second["artifact_count"], 4)

    def test_capture_08_missing_session(self):

        result = self.capture(missing=True)

        self.assertEqual(result["record_count"], 1)
        self.assertEqual(result["artifact_count"], 0)

        self.assertEqual(
            result["session_records"][0]["status"],
            "MISSING",
        )

    def test_capture_09_duplicate_session(self):

        first = self.capture()

        with self.assertRaises(ValueError):
            self.capture(head=first["head_fingerprint"])

        self.assertEqual(self.verify()["record_count"], 1)

    def test_capture_10_skipped_session(self):

        with self.assertRaises(ValueError):
            self.capture(index=1)

        self.assertEqual(self.verify()["record_count"], 0)

    def test_capture_11_missing_head_anchor(self):

        self.capture()

        with self.assertRaises(ValueError):
            self.capture(index=1)

    def test_capture_12_wrong_head_anchor(self):

        self.capture()

        with self.assertRaises(ValueError):
            self.capture(index=1, head="0" * 64)

    def test_capture_13_artifact_hash_mismatch(self):

        record, artifacts = self.fixture_record()

        artifacts["synthetic_prices"] = b"modified"

        with self.assertRaises(ValueError):
            self.capture(record=record, artifacts=artifacts)

        self.assertEqual(self.verify()["record_count"], 0)

    def test_capture_14_missing_artifact(self):

        record, artifacts = self.fixture_record()

        del artifacts["synthetic_prices"]

        with self.assertRaises(ValueError):
            self.capture(record=record, artifacts=artifacts)

    def test_capture_15_extra_artifact(self):

        record, artifacts = self.fixture_record()

        artifacts["extra"] = b"extra"

        with self.assertRaises(ValueError):
            self.capture(record=record, artifacts=artifacts)

    def test_capture_16_modified_stored_bytes(self):

        self.capture()

        self.modify(
            """
            UPDATE artifacts SET content = ?
            WHERE name = ?
            """,
            (b"tampered", "synthetic_prices"),
        )

        with self.assertRaises(ValueError):
            self.verify()

    def test_capture_17_deleted_stored_artifact(self):

        self.capture()

        self.modify(
            "DELETE FROM artifacts WHERE name = ?",
            ("synthetic_prices",),
        )

        with self.assertRaises(ValueError):
            self.verify()

    def test_capture_18_modified_stored_record(self):

        self.capture()

        record, _ = self.fixture_record()

        record["candidates"][0]["score"] = 999.0

        self.modify(
            "UPDATE sessions SET record_json = ?",
            (json.dumps(record),),
        )

        with self.assertRaises(ValueError):
            self.verify()

    def test_capture_19_truncation_detected(self):

        first = self.capture()

        second = self.capture(
            index=1,
            head=first["head_fingerprint"],
        )

        self.modify(
            "DELETE FROM artifacts WHERE sequence = 2"
        )

        self.modify(
            "DELETE FROM sessions WHERE sequence = 2"
        )

        with self.assertRaises(ValueError):
            self.verify(
                expected_head_fingerprint=second["head_fingerprint"]
            )

    def test_capture_20_original_artifact_recovery(self):

        result = self.capture()

        content = read_capture_artifact(
            path=self.path,
            session=self.sessions[0],
            name="synthetic_prices",
            expected_snapshot_fingerprint=self.anchor,
            expected_head_fingerprint=result["head_fingerprint"],
            fixture_mode=True,
        )

        self.assertEqual(content, b"AAA,100,101,102\n")

    def test_capture_21_transaction_rollback(self):

        import app.research_prospective_capture as capture_module

        original = capture_module._load

        calls = 0

        def fail_after_write(*args, **kwargs):

            nonlocal calls

            calls += 1

            if calls == 2:
                raise RuntimeError("Synthetic interrupted capture")

            return original(*args, **kwargs)

        with patch.object(
            capture_module,
            "_load",
            side_effect=fail_after_write,
        ):

            with self.assertRaises(RuntimeError):
                self.capture()

        result = self.verify()

        self.assertEqual(result["record_count"], 0)
        self.assertEqual(result["artifact_count"], 0)

        self.assertEqual(
            self.capture()["record_count"],
            1,
        )

    def test_capture_22_signal_evidence_persistence(self):

        fixture = signal_tests.ProspectiveSignalAcceptance()
        fixture.setUp()

        signals = fixture.run_signals()

        record, _ = self.fixture_record()

        artifacts = {
            "signal_result": json.dumps(
                signals,
                sort_keys=True,
                allow_nan=False,
            ).encode("utf-8"),
            "price_history": json.dumps(
                fixture.histories,
                sort_keys=True,
                allow_nan=False,
            ).encode("utf-8"),
            "universe": json.dumps(
                fixture.universe,
                sort_keys=True,
                allow_nan=False,
            ).encode("utf-8"),
        }

        record["captured_at"] = signals["decision_at"]
        record["candidates"] = signals["candidates"]

        record["source_artifacts"] = {
            name: sha256(content).hexdigest()
            for name, content in artifacts.items()
        }

        result = self.capture(
            record=record,
            artifacts=artifacts,
        )

        self.assertEqual(result["artifact_count"], 3)

        recovered = read_capture_artifact(
            path=self.path,
            session=record["session"],
            name="signal_result",
            expected_snapshot_fingerprint=self.anchor,
            expected_head_fingerprint=result["head_fingerprint"],
            fixture_mode=True,
        )

        self.assertEqual(
            json.loads(recovered),
            signals,
        )

        self.assertEqual(
            result["session_records"][0]["candidates"],
            signals["candidates"],
        )

    def test_capture_23_storage_isolation(self):

        with self.assertRaises(ValueError):
            self.initialize(
                path=Path.cwd() / "blocked.synthetic.sqlite3"
            )

        with self.assertRaises(ValueError):
            self.initialize(
                path=Path(self.temp.name) / "production.sqlite3"
            )

    def test_capture_24_authorization_safeguards(self):

        result = self.capture()

        for field in AUTHORIZATION_FIELDS:
            self.assertIs(result[field], False)

        self.assertFalse(result["execution_authorized"])
        self.assertFalse(result["immutable_storage_established"])
        self.assertFalse(result["trusted_timestamp_established"])
        self.assertFalse(result["provider_certified"])
        self.assertTrue(result["research_only"])
        self.assertTrue(result["fixture_mode"])


if __name__ == "__main__":
    unittest.main()
