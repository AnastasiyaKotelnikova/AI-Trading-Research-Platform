"""Short O7-A fixtures. No 120-session replay."""
from contextlib import closing
from dataclasses import replace
from datetime import timedelta
from hashlib import sha256
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from unittest import TestCase

from app import research_preflight_capture as api
from app import research_prospective_capture as store
from app import research_evidence_integration as legacy

SOURCE = b"synthetic source bytes"
KEY = sha256(SOURCE).hexdigest()


import pytest
from tests.test_research_execution_integration import scenario


class CaptureTests(TestCase):
    @pytest.fixture(autouse=True)
    def prepare_store(self, scenario):
        args, _ = scenario
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "o7.synthetic.sqlite3"
        self.snapshot = args["snapshot"]
        request = next(iter(args["signal_requests"].values()))
        self.anchor = self.snapshot["snapshot_fingerprint"]
        self.anchors = dict(path=self.path, expected_snapshot_fingerprint=self.anchor,
                            fixture_mode=True)
        store.initialize_capture_store(snapshot=self.snapshot, **self.anchors)
        request["decision_at"] += timedelta(minutes=30)
        request["securities"] = [replace(s, source_fingerprint=KEY)
                                 for s in request["securities"]]
        request["observations_by_security"] = {
            k: [replace(r, source_fingerprint=KEY) for r in rows]
            for k, rows in request["observations_by_security"].items()}
        self.kw = dict(**self.anchors, request=request, source_artifacts={KEY: SOURCE},
                       corporate_action_status="FIXTURE_NO_ACTIONS_DECLARED",
                       expected_head_fingerprint=None)

    def capture(self, **changes):
        return api.capture_preflight_session(**{**self.kw, **changes})

    def replay(self, head, **changes):
        return api.replay_preflight_evidence(**{**self.anchors, "expected_head_fingerprint": head,
                                                **changes})

    def reject(self, error=ValueError, **changes):
        before = self.path.read_bytes()
        with self.assertRaises(error):
            self.capture(**changes)
        self.assertEqual(before, self.path.read_bytes())

    def test_roundtrip(self):
        result = self.capture()
        head = result["head_fingerprint"]
        before = self.path.read_bytes()
        report = self.replay(head)
        self.assertEqual(before, self.path.read_bytes())
        manifest = report["replay_manifest"]
        self.assertEqual(manifest["replayed_sessions"][0]["preflight_fingerprint"],
                         result["preflight_fingerprint"])
        self.assertEqual(report["replay_fingerprint"], api.protocol_fingerprint(manifest))
        for item in (result, report):
            for key in ("collection_authorized", "execution_authorized", "trusted_timestamp_established",
                        "operational_data_contract_verified", "observation_clock_started"):
                self.assertIs(item[key], False)
        with closing(sqlite3.connect(self.path)) as db:
            rows = dict(db.execute("SELECT name,content FROM artifacts").fetchall())
        self.assertEqual(rows[api.PREFIX+KEY], SOURCE)
        self.assertEqual(len(rows), 4)

    def test_mode(self):
        self.reject(PermissionError, fixture_mode=False)
        with self.assertRaises(PermissionError):
            self.replay(None, fixture_mode=1)

    def test_missing_source(self):
        self.reject(source_artifacts={})

    def test_changed_source(self):
        self.reject(source_artifacts={KEY: b"different"})

    def test_early_decision(self):
        self.kw["request"]["decision_at"] -= timedelta(minutes=11)
        self.reject()

    def test_placeholder_sector(self):
        securities = self.kw["request"]["securities"]
        securities[0] = replace(securities[0], sector="Unknown")
        self.reject()

    def test_unknown_actions(self):
        self.reject(corporate_action_status="UNKNOWN")

    def test_head_required(self):
        self.capture()
        with self.assertRaisesRegex(ValueError, "head anchor"):
            self.replay(None)
        self.reject()

    def test_snapshot_mismatch(self):
        self.reject(expected_snapshot_fingerprint="f"*64)

    def test_changed_blob(self):
        head = self.capture()["head_fingerprint"]
        with closing(sqlite3.connect(self.path)) as db:
            with db:
                db.execute("UPDATE artifacts SET content=? WHERE name=?", (b"x", api.PREFIX+KEY))
        with self.assertRaisesRegex(ValueError, "Artifact content mismatch"):
            self.replay(head)

    def test_rehashed_false_report(self):
        record, artifacts, _ = api._build(self.snapshot, legacy._encode_request(self.kw["request"]),
                                          {KEY: SOURCE}, self.kw["corporate_action_status"])
        artifacts[api.REPORT] = b"{}"
        record["source_artifacts"] = store._artifact_hashes(artifacts)
        forged = store.capture_session(**self.anchors, expected_head_fingerprint=None,
                                       record=record, artifacts=artifacts)
        with self.assertRaisesRegex(ValueError, "deterministic replay mismatch"):
            self.replay(forged["head_fingerprint"])

    def test_legacy_rejected(self):
        old = legacy.capture_research_session(**{k:v for k,v in self.kw.items()
                                                 if k != "source_artifacts"})
        with self.assertRaisesRegex(ValueError, "Unvalidated capture"):
            self.replay(old["head_fingerprint"])

    def test_explicit_missing_and_stale_head(self):
        from app.research_data_contract_preflight import _close
        from datetime import date
        head = self.capture()["head_fingerprint"]
        day = self.snapshot["payload"]["evaluation_sessions"][1]
        missing = legacy.capture_missing_research_session(
            **self.anchors, session=day, missing_reason="SYNTHETIC_MISSING_DATA",
            captured_at=(_close(date.fromisoformat(day))+timedelta(minutes=30)).isoformat(),
            expected_head_fingerprint=head)
        with self.assertRaisesRegex(ValueError, "head anchor mismatch"):
            self.replay(head)
        result = self.replay(missing["head_fingerprint"])["replay_manifest"]
        self.assertEqual(result["missing_sessions"], [day])
        self.assertEqual(len(result["replayed_sessions"]), 1)
