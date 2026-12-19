"""Short independent O7 source documents, no persistent replay suite."""
from dataclasses import asdict, replace
from datetime import timedelta
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import pytest

from app import research_source_binding as api
from app import research_evidence_integration as legacy
from app import research_preflight_capture as prior
from app import research_prospective_capture as store
from tests.test_research_execution_integration import scenario


class SourceTests(TestCase):
    @pytest.fixture(autouse=True)
    def prepare_store(self, scenario):
        args, _ = scenario
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "source.synthetic.sqlite3"
        snapshot = args["snapshot"]
        self.anchors = dict(path=self.path, fixture_mode=True,
                            expected_snapshot_fingerprint=snapshot["snapshot_fingerprint"])
        store.initialize_capture_store(snapshot=snapshot, **self.anchors)
        self.req = next(iter(args["signal_requests"].values()))
        self.req["decision_at"] += timedelta(minutes=30)
        self.sid = self.req["securities"][0].security_id
        self.bars = self.req["observations_by_security"][self.sid]

        def row(item):
            fields = asdict(item)
            del fields["source_fingerprint"]
            return fields

        day = self.req["signal_session"]
        common = dict(schema="O7_SYNTHETIC_SOURCE_V1", publisher="Fixture desk",
                      signal_session=day, received_at=self.req["decision_at"].isoformat())
        self.roster = dict(**common, securities=[dict(row(self.req["securities"][0]),
                                                     sector_as_of=day)], bars=[])
        self.history = dict(**common, securities=[], bars=[row(b) for b in self.bars])
        self.bind()

    def bind(self, blob=None):
        roster = legacy._encode(self.roster) if blob is None else blob
        bars = legacy._encode(self.history)
        a, b = (sha256(data).hexdigest() for data in (roster, bars))
        self.req["securities"][0] = replace(self.req["securities"][0], source_fingerprint=a)
        self.bars[:] = [replace(item, source_fingerprint=b) for item in self.bars]
        self.kw = dict(**self.anchors, expected_head_fingerprint=None, request=self.req,
                       source_artifacts={a: roster, b: bars},
                       corporate_action_status="FIXTURE_NO_ACTIONS_DECLARED")

    def reject(self, error=ValueError):
        before = self.path.read_bytes()
        with self.assertRaises(error):
            api.capture_source_session(**self.kw)
        self.assertEqual(self.path.read_bytes(), before)

    def test_capture_and_replay(self):
        saved = api.capture_source_session(**self.kw)
        before = self.path.read_bytes()
        report = api.replay_source_evidence(**self.anchors,
                                             expected_head_fingerprint=saved["head_fingerprint"])
        self.assertEqual(self.path.read_bytes(), before)
        manifest = report["source_manifest"]
        self.assertEqual(manifest["matched_sessions"], [saved["matched_source_rows"]])
        self.assertEqual(saved["matched_source_rows"]["bar_count"], 50)
        self.assertEqual(len(saved["matched_source_rows"]["source_digests"]), 2)
        self.assertEqual(report["source_manifest_fingerprint"], api.protocol_fingerprint(manifest))
        for result in (saved, report):
            for key in ("source_authenticity_verified", "adjustment_provenance_verified",
                        "operational_authorization", "observation_clock_started"):
                self.assertIs(result[key], False)

    def test_guard(self):
        self.kw["fixture_mode"] = 1
        self.reject(PermissionError)
        with self.assertRaises(PermissionError):
            api.replay_source_evidence(**{**self.anchors, "fixture_mode": False},
                                       expected_head_fingerprint=None)

    def test_adjusted_close(self):
        self.bars[0] = replace(self.bars[0], adjusted_close=91.0)
        self.reject()

    def test_raw_close(self):
        self.history["bars"][0]["raw_close"] = 91.0
        self.bind()
        self.reject()

    def test_sector_date(self):
        self.roster["securities"][0]["sector_as_of"] -= timedelta(days=1)
        self.bind()
        self.reject()

    def test_field_type(self):
        self.roster["securities"][0]["identity_verified"] = 1
        self.bind()
        self.reject()

    def test_late_receipt(self):
        self.history["received_at"] = self.req["decision_at"] + timedelta(seconds=1)
        self.bind()
        self.reject()

    def test_before_availability(self):
        self.history["received_at"] = self.bars[-1].available_at - timedelta(seconds=1)
        self.bind()
        self.reject()

    def test_unattributed(self):
        self.roster["publisher"] = " "
        self.bind()
        self.reject()

    def test_duplicate_key(self):
        self.bind(b'{"publisher":"other",' + legacy._encode(self.roster)[1:])
        self.reject()

    def test_extra_source_row(self):
        self.history["bars"].append(self.history["bars"][0])
        self.bind()
        self.reject()

    def test_duplicate_session(self):
        self.bars.append(self.bars[-1])
        self.history["bars"].append(self.history["bars"][-1])
        self.bind()
        self.reject()

    def test_replay_detects_valid_digest_with_unrelated_fields(self):
        self.roster["securities"][0]["sector"] = "Other"
        self.bind()
        saved = prior.capture_preflight_session(**self.kw)
        with self.assertRaisesRegex(ValueError, "Source fields"):
            api.replay_source_evidence(**self.anchors,
                                       expected_head_fingerprint=saved["head_fingerprint"])
