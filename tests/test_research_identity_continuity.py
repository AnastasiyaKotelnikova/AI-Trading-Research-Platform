"""Targeted synthetic identity checks with short SQLite histories."""
from dataclasses import asdict, replace
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import pytest

from app import research_identity_continuity as api
from app import research_evidence_integration as legacy
from app import research_prospective_capture as store
from app.research_data_contract_preflight import _close
from app.research_universe import SecurityEvidence, SessionEvidence
from tests.test_research_execution_integration import scenario


def roster(n, *entries):
    day = date(2027, 1, 4) + timedelta(days=n)
    rows = []
    for sid, ticker, changes in entries:
        s = SecurityEvidence(sid, ticker, "COMMON_STOCK", "NYSE", "Technology",
                             date(2025, 1, 1), None, day,
                             datetime(day.year, day.month, day.day, 21, tzinfo=timezone.utc), "a"*64,
                             True, True, True, True)
        rows.append(replace(s, **changes))
    return dict(signal_session=day, securities=rows, observations_by_security={})


A = ("one", "AAA", {})
B = ("two", "BBB", {})
REUSE = ("two", "AAA", {})
RENAME = ("one", "CCC", {})


class TimelineTests(TestCase):
    def changed(self, **fields):
        return roster(1, ("one", "AAA", fields))

    def test_rename(self):
        result = api._timeline([roster(0, A), roster(1, RENAME)])
        self.assertEqual(result["events"][0]["kind"], "TICKER_CHANGE_OBSERVED")
        self.assertEqual([r["ticker"] for r in result["observations"]], ["AAA", "CCC"])

    def test_assignment_order(self):
        first = roster(0, A)
        x = api._timeline([first, roster(1, RENAME, REUSE)])
        y = api._timeline([first, roster(1, REUSE, RENAME)])
        self.assertEqual(x, y)
        self.assertEqual(x["events"][-1]["kind"], "TICKER_REUSE_OBSERVED")

    def test_omission_keeps_identity(self):
        with self.assertRaisesRegex(ValueError, "release"):
            api._timeline([roster(0, A), roster(1, B), roster(2, ("three", "AAA", {}))])

    def test_gap_does_not_release(self):
        with self.assertRaisesRegex(ValueError, "release"):
            api._timeline([roster(0, A), roster(2, REUSE)])

    def test_delisting_preserved_after_removal(self):
        result = api._timeline([roster(0, A), self.changed(delisting_date=date(2027, 1, 5)),
                                roster(2, REUSE)])
        self.assertEqual([r["security_id"] for r in result["observations"]],
                         ["one", "one", "two"])
        self.assertFalse(result["observations"][1]["active_listing"])
        self.assertEqual(result["events"][-1]["kind"], "TICKER_REUSE_OBSERVED")

    def test_scheduled_delisting(self):
        start = roster(0, ("one", "AAA", {"delisting_date": date(2027, 1, 6)}))
        with self.assertRaisesRegex(ValueError, "release"):
            api._timeline([start, roster(1, REUSE)])
        result = api._timeline([start, roster(2, REUSE)])
        self.assertEqual(result["events"][-1]["kind"], "TICKER_REUSE_OBSERVED")

    def test_resurrection(self):
        with self.assertRaisesRegex(ValueError, "Changed delisting"):
            api._timeline([roster(0, A), self.changed(delisting_date=date(2027, 1, 5)),
                           roster(2, A)])

    def test_backdated_delisting(self):
        with self.assertRaisesRegex(ValueError, "Retroactive"):
            api._timeline([roster(0, A), self.changed(delisting_date=date(2027, 1, 4))])

    def test_stable_fields(self):
        for fields in [dict(listing_date=date(2024, 1, 1)), dict(test_issue=True),
                       dict(security_type="ETF")]:
            with self.subTest(fields=fields), self.assertRaisesRegex(ValueError, "stable"):
                api._timeline([roster(0, A), self.changed(**fields)])

    def test_unverified_or_stale(self):
        for fields in [dict(identity_verified=False), dict(membership_date=date(2027, 1, 4))]:
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                api._timeline([self.changed(**fields)])

    def test_duplicates(self):
        for entry in (RENAME, REUSE):
            with self.assertRaisesRegex(ValueError, "Ambiguous"):
                api._timeline([roster(0, A, entry)])

    def test_bar_outside_lifetime(self):
        request = self.changed(delisting_date=date(2027, 1, 5))
        security = request["securities"][0]
        for day in (date(2024, 12, 31), date(2027, 1, 5)):
            bar = SessionEvidence("one", day, security.available_at, 20, 20, 1000, "b"*64)
            request["observations_by_security"] = {"one": [bar]}
            with self.assertRaisesRegex(ValueError, "interval"):
                api._timeline([request])

    def test_fixture_only(self):
        args = dict(path=None, expected_snapshot_fingerprint=None,
                    expected_head_fingerprint=None, fixture_mode=1)
        with self.assertRaises(PermissionError):
            api.replay_identity_evidence(**args)
        with self.assertRaises(PermissionError):
            api.capture_identity_session(**args, request={}, source_artifacts={},
                                         corporate_action_status=None)


class StoreTests(TestCase):
    @pytest.fixture(autouse=True)
    def prepare_store(self, scenario):
        args, _ = scenario
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "identity.synthetic.sqlite3"
        snapshot = args["snapshot"]
        self.days = list(map(date.fromisoformat, snapshot["payload"]["evaluation_sessions"][:2]))
        self.anchors = dict(path=self.path, fixture_mode=True,
                            expected_snapshot_fingerprint=snapshot["snapshot_fingerprint"])
        store.initialize_capture_store(snapshot=snapshot, **self.anchors)

    def inputs(self, index, head, sid, ticker):
        day = self.days[index]
        close = _close(day)
        s = SecurityEvidence(sid, ticker, "COMMON_STOCK", "NYSE", "Technology",
                             date(2025, 1, 1), None, day, close, "a"*64, True, True, True, True)
        fields = asdict(s)
        del fields["source_fingerprint"]
        blob = legacy._encode(dict(schema="O7_SYNTHETIC_SOURCE_V1", publisher="Fixture",
                                   received_at=close, signal_session=day, bars=[],
                                   securities=[dict(fields, sector_as_of=day)]))
        key = legacy._digest(blob)
        request = dict(signal_session=day, decision_at=close + timedelta(minutes=30),
                       allowed_exchanges={"NYSE", "NASDAQ"}, observations_by_security={},
                       securities=[replace(s, source_fingerprint=key)])
        return dict(**self.anchors, request=request, expected_head_fingerprint=head,
                    corporate_action_status="FIXTURE_NO_ACTIONS_DECLARED", source_artifacts={key: blob})

    def first(self):
        return api.capture_identity_session(**self.inputs(0, None, "one", "AAA"))["head_fingerprint"]

    def test_two_session_replay(self):
        result = api.capture_identity_session(**self.inputs(1, self.first(), "one", "CCC"))
        head = result["head_fingerprint"]
        before = self.path.read_bytes()
        report = api.replay_identity_evidence(**self.anchors, expected_head_fingerprint=head)
        self.assertEqual(self.path.read_bytes(), before)
        manifest = report["identity_manifest"]
        self.assertEqual(report["identity_fingerprint"], api.protocol_fingerprint(manifest))
        self.assertEqual(manifest["events"][0]["new"], "CCC")
        self.assertEqual(len(manifest["observations"]), 2)
        for field in ("provider_identity_verified", "roster_completeness_verified",
                      "observation_clock_started", "operational_authorization"):
            self.assertIs(report[field], False)

    def test_rejected_append_preserves_store(self):
        args = self.inputs(1, self.first(), "two", "AAA")
        before = self.path.read_bytes()
        with self.assertRaisesRegex(ValueError, "release"):
            api.capture_identity_session(**args)
        self.assertEqual(self.path.read_bytes(), before)

    def test_prior_path_conflict_detected(self):
        result = api.source.capture_source_session(**self.inputs(1, self.first(), "two", "AAA"))
        with self.assertRaisesRegex(ValueError, "release"):
            api.replay_identity_evidence(**self.anchors,
                                         expected_head_fingerprint=result["head_fingerprint"])

    def test_explicit_missing_session(self):
        day = self.days[1]
        saved = legacy.capture_missing_research_session(
            **self.anchors, expected_head_fingerprint=self.first(), session=day.isoformat(),
            captured_at=(_close(day) + timedelta(minutes=30)).isoformat(),
            missing_reason="SYNTHETIC_MISSING_DATA")
        report = api.replay_identity_evidence(
            **self.anchors, expected_head_fingerprint=saved["head_fingerprint"])
        self.assertEqual(report["identity_manifest"]["missing_sessions"], [day.isoformat()])
        self.assertEqual(len(report["identity_manifest"]["observations"]), 1)
