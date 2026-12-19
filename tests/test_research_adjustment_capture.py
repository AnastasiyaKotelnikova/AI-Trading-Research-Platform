"""O7-A targeted synthetic adjustment capture acceptance."""

from dataclasses import asdict, replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import pytest

from app import research_adjustment_capture as api
from app import research_evidence_integration as legacy
from app import research_prospective_capture as store
from app import research_source_binding as source
from app import research_identity_continuity as identity
from app.research_data_contract_preflight import _close

from tests.test_research_execution_integration import scenario


class AdjustmentCaptureTests(TestCase):

    @pytest.fixture(autouse=True)
    def prepare_store(self, scenario):
        args, _ = scenario

        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)

        self.path = (
            Path(temp.name)
            / "adjustment.synthetic.sqlite3"
        )

        snapshot = args["snapshot"]

        self.anchors = dict(
            path=self.path,
            fixture_mode=True,
            expected_snapshot_fingerprint=
                snapshot["snapshot_fingerprint"],
        )

        store.initialize_capture_store(
            snapshot=snapshot,
            **self.anchors,
        )

        self.req = next(
            iter(args["signal_requests"].values())
        )

        self.req["decision_at"] += timedelta(minutes=30)

        self.day = self.req["signal_session"]
        self.decision = self.req["decision_at"]
        self.close = _close(self.day)

        self.sid = self.req["securities"][0].security_id

        self.bars = self.req[
            "observations_by_security"
        ][self.sid]

        # Establish a synthetic unadjusted baseline.
        self.bars[:] = [
            replace(
                row,
                adjusted_close=row.raw_close,
            )
            for row in self.bars
        ]

        self.evidence = dict(
            schema=api.SCHEMA,
            publisher="Synthetic adjustment fixture",
            received_at=self.decision.isoformat(),
            signal_session=self.day.isoformat(),
            coverage=[
                dict(
                    security_id=self.sid,
                    start_session=min(
                        row.session for row in self.bars
                    ).isoformat(),
                    end_session=self.day.isoformat(),
                    available_at=self.close.isoformat(),
                    complete=True,
                )
            ],
            actions=[],
        )

        self.bind()

    def bind(self):
        def fields(item):
            result = asdict(item)
            del result["source_fingerprint"]
            return result

        common = dict(
            schema=source.SCHEMA,
            publisher="Synthetic source fixture",
            received_at=self.decision.isoformat(),
            signal_session=self.day,
        )

        roster = legacy._encode(dict(
            **common,
            securities=[
                dict(
                    fields(self.req["securities"][0]),
                    sector_as_of=self.day,
                )
            ],
            bars=[],
        ))

        history = legacy._encode(dict(
            **common,
            securities=[],
            bars=[fields(row) for row in self.bars],
        ))

        a = legacy._digest(roster)
        b = legacy._digest(history)

        self.req["securities"][0] = replace(
            self.req["securities"][0],
            source_fingerprint=a,
        )

        self.bars[:] = [
            replace(row, source_fingerprint=b)
            for row in self.bars
        ]

        self.kw = dict(
            **self.anchors,
            expected_head_fingerprint=None,
            request=self.req,
            source_artifacts={a: roster, b: history},
            adjustment_evidence=legacy._encode(
                self.evidence
            ),
        )

    def refresh_evidence(self):
        self.kw["adjustment_evidence"] = legacy._encode(
            self.evidence
        )

    def capture(self):
        return api.capture_adjustment_session(**self.kw)

    def replay(self, head):
        return api.replay_adjustment_evidence(
            **self.anchors,
            expected_head_fingerprint=head,
        )

    def reject(self, error=ValueError):
        before = self.path.read_bytes()

        with self.assertRaises(error):
            self.capture()

        self.assertEqual(
            self.path.read_bytes(),
            before,
        )

    def add_split(self):
        effective = self.bars[-1].session

        self.evidence["actions"] = [
            dict(
                security_id=self.sid,
                available_at=self.close.isoformat(),
                action=dict(
                    event_id="SPLIT-001",
                    symbol=self.req["securities"][0].ticker,
                    kind="STOCK_SPLIT",
                    effective_date=effective.isoformat(),
                    value="2",
                    payment_date=None,
                    verified=True,
                ),
            )
        ]

        self.bars[:] = [
            replace(
                row,
                adjusted_close=(
                    row.raw_close / 2
                    if row.session < effective
                    else row.raw_close
                ),
            )
            for row in self.bars
        ]

        self.bind()

    def test_01_capture_and_replay(self):
        saved = self.capture()

        self.assertEqual(
            saved["status"],
            "SYNTHETIC_ADJUSTMENT_CAPTURED",
        )

        report = self.replay(saved["head_fingerprint"])

        self.assertEqual(
            report["status"],
            "SYNTHETIC_ADJUSTMENT_REPLAY_VERIFIED",
        )

        self.assertEqual(
            report["adjustment_manifest"]["reports"],
            [saved["adjustment_report"]],
        )

    def test_02_split_capture_and_replay(self):
        self.add_split()

        saved = self.capture()

        report = self.replay(saved["head_fingerprint"])

        adjustment = report[
            "adjustment_manifest"
        ]["reports"][0]["adjustment"]

        self.assertEqual(adjustment["action_count"], 1)

        self.assertEqual(
            adjustment["results"][0]["factor"],
            "0.5",
        )

        self.assertEqual(
            adjustment["results"][-1]["factor"],
            "1",
        )

    def test_03_raw_price_preservation(self):
        self.add_split()

        saved = self.capture()

        from decimal import Decimal

        rows = saved["adjustment_report"][
            "adjustment"
        ]["results"]

        expected = {
            row.session.isoformat():
                Decimal(str(row.raw_close))
            for row in self.bars
        }

        for row in rows:
            self.assertEqual(
                Decimal(row["raw_close"]),
                expected[row["session"]],
            )

    def test_04_deterministic_replay(self):
        saved = self.capture()
        head = saved["head_fingerprint"]

        before = self.path.read_bytes()

        self.assertEqual(
            self.replay(head),
            self.replay(head),
        )

        self.assertEqual(
            self.path.read_bytes(),
            before,
        )

    def test_05_missing_coverage(self):
        self.evidence["coverage"] = []
        self.refresh_evidence()
        self.reject()

    def test_06_incomplete_coverage(self):
        self.evidence["coverage"][0]["complete"] = False
        self.refresh_evidence()
        self.reject()

    def test_07_late_receipt(self):
        self.evidence["received_at"] = (
            self.decision + timedelta(seconds=1)
        ).isoformat()

        self.refresh_evidence()
        self.reject()

    def test_08_premature_coverage(self):
        self.evidence["coverage"][0]["available_at"] = (
            self.close - timedelta(seconds=1)
        ).isoformat()

        self.refresh_evidence()
        self.reject()

    def test_09_wrong_signal_session(self):
        self.evidence["signal_session"] = (
            self.day + timedelta(days=1)
        ).isoformat()

        self.refresh_evidence()
        self.reject()

    def test_10_wrong_security_identity(self):
        self.evidence["coverage"][0][
            "security_id"
        ] = "UNKNOWN"

        self.refresh_evidence()
        self.reject()

    def test_11_unexplained_adjusted_price(self):
        self.bars[0] = replace(
            self.bars[0],
            adjusted_close=self.bars[0].raw_close / 2,
        )

        # Rebind source bytes so source matching passes.
        # Mathematical provenance must reject the price.
        self.bind()
        self.reject()

    def test_12_source_field_mismatch(self):
        self.bars[0] = replace(
            self.bars[0],
            raw_close=self.bars[0].raw_close + 1,
        )

        self.reject()

    def test_13_future_action_rejected(self):
        self.add_split()

        self.evidence["actions"][0]["action"][
            "effective_date"
        ] = (
            self.day + timedelta(days=1)
        ).isoformat()

        self.refresh_evidence()
        self.reject()

    def test_14_late_action_rejected(self):
        self.add_split()

        self.evidence["actions"][0]["available_at"] = (
            self.decision + timedelta(seconds=1)
        ).isoformat()

        self.refresh_evidence()
        self.reject()

    def test_15_wrong_action_ticker(self):
        self.add_split()

        self.evidence["actions"][0]["action"][
            "symbol"
        ] = "WRONG"

        self.refresh_evidence()
        self.reject()

    def test_16_duplicate_action(self):
        self.add_split()

        self.evidence["actions"].append(
            self.evidence["actions"][0]
        )

        self.refresh_evidence()
        self.reject()

    def test_17_noncanonical_evidence(self):
        self.kw["adjustment_evidence"] += b"\n"
        self.reject()

    def test_18_fixture_only(self):
        self.kw["fixture_mode"] = False
        self.reject(PermissionError)

    def test_19_authorization_safeguards(self):
        saved = self.capture()

        report = self.replay(saved["head_fingerprint"])

        for result in (saved, report):
            for field in (
                "operational_authorization",
                "observation_clock_started",
                "source_authenticity_verified",
                "adjustment_provenance_verified",
                "operational_data_contract_verified",
            ):
                self.assertIs(result[field], False)

            self.assertIs(
                result["synthetic_adjustment_validated"],
                True,
            )

    def test_20_external_head_required(self):
        self.capture()

        with self.assertRaises(ValueError):
            self.replay(None)

    def test_21_wrong_head_rejected(self):
        self.capture()

        with self.assertRaises(ValueError):
            self.replay("0" * 64)

    def test_22_legacy_capture_not_accepted(self):
        args = dict(self.kw)
        del args["adjustment_evidence"]

        args["corporate_action_status"] = (
            "FIXTURE_NO_ACTIONS_DECLARED"
        )

        saved = identity.capture_identity_session(**args)

        with self.assertRaisesRegex(
            ValueError,
            "Missing adjustment artifacts",
        ):
            self.replay(saved["head_fingerprint"])

    def test_23_stale_append_preserves_store(self):
        self.capture()

        # The request still carries an empty head anchor.
        self.reject()

    def test_24_duplicate_coverage_rejected(self):
        self.evidence["coverage"].append(
            self.evidence["coverage"][0]
        )

        self.refresh_evidence()
        self.reject()

    def test_25_evidence_digest_bound(self):
        saved = self.capture()

        expected = legacy._digest(
            self.kw["adjustment_evidence"]
        )

        adjustment = saved["adjustment_report"][
            "adjustment"
        ]

        self.assertEqual(
            adjustment["adjustment_source_fingerprint"],
            expected,
        )

        for row in adjustment["results"]:
            self.assertIn(
                expected,
                row["source_fingerprints"],
            )


if __name__ == "__main__":
    import unittest
    unittest.main(verbosity=2)


class MultiSessionAdjustmentTests(TestCase):

    @pytest.fixture(autouse=True)
    def prepare_store(self, scenario):
        args, _ = scenario

        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)

        self.path = (
            Path(temp.name)
            / "adjustment_multi.synthetic.sqlite3"
        )

        snapshot = args["snapshot"]

        from datetime import date

        self.days = [
            date.fromisoformat(day)
            for day in snapshot["payload"][
                "evaluation_sessions"
            ][:2]
        ]

        self.template = next(
            iter(args["signal_requests"].values())
        )["securities"][0]

        self.anchors = dict(
            path=self.path,
            fixture_mode=True,
            expected_snapshot_fingerprint=
                snapshot["snapshot_fingerprint"],
        )

        store.initialize_capture_store(
            snapshot=snapshot,
            **self.anchors,
        )

    def inputs(self, index, head, sid=None, invalid=False):
        from app.research_universe import SessionEvidence

        day = self.days[index]
        close = _close(day)
        decision = close + timedelta(minutes=30)

        security = replace(
            self.template,
            security_id=(
                sid or self.template.security_id
            ),
            membership_date=day,
            available_at=close,
        )

        bar = SessionEvidence(
            security_id=security.security_id,
            session=day,
            available_at=close,
            raw_close=100,
            adjusted_close=50 if invalid else 100,
            volume=1000000,
            source_fingerprint="a" * 64,
        )

        def fields(item):
            result = asdict(item)
            del result["source_fingerprint"]
            return result

        common = dict(
            schema=source.SCHEMA,
            publisher="Multi-session fixture",
            received_at=decision.isoformat(),
            signal_session=day,
        )

        roster = legacy._encode(dict(
            **common,
            securities=[
                dict(
                    fields(security),
                    sector_as_of=day,
                )
            ],
            bars=[],
        ))

        history = legacy._encode(dict(
            **common,
            securities=[],
            bars=[fields(bar)],
        ))

        a = legacy._digest(roster)
        b = legacy._digest(history)

        security = replace(
            security,
            source_fingerprint=a,
        )

        bar = replace(
            bar,
            source_fingerprint=b,
        )

        request = dict(
            securities=[security],
            observations_by_security={
                security.security_id: [bar],
            },
            signal_session=day,
            decision_at=decision,
            allowed_exchanges={"NYSE", "NASDAQ"},
        )

        evidence = legacy._encode(dict(
            schema=api.SCHEMA,
            publisher="Multi-session action fixture",
            received_at=decision.isoformat(),
            signal_session=day.isoformat(),
            coverage=[
                dict(
                    security_id=security.security_id,
                    start_session=day.isoformat(),
                    end_session=day.isoformat(),
                    available_at=close.isoformat(),
                    complete=True,
                )
            ],
            actions=[],
        ))

        return dict(
            **self.anchors,
            expected_head_fingerprint=head,
            request=request,
            source_artifacts={
                a: roster,
                b: history,
            },
            adjustment_evidence=evidence,
        )

    def first(self):
        return api.capture_adjustment_session(
            **self.inputs(0, None)
        )["head_fingerprint"]

    def test_multi_session_append_and_replay(self):
        first_head = self.first()

        saved = api.capture_adjustment_session(
            **self.inputs(1, first_head)
        )

        head = saved["head_fingerprint"]

        self.assertNotEqual(head, first_head)

        before = self.path.read_bytes()

        report = api.replay_adjustment_evidence(
            **self.anchors,
            expected_head_fingerprint=head,
        )

        manifest = report["adjustment_manifest"]

        self.assertEqual(manifest["record_count"], 2)
        self.assertEqual(len(manifest["reports"]), 2)

        self.assertEqual(
            [
                item["adjustment"]["signal_session"]
                for item in manifest["reports"]
            ],
            [day.isoformat() for day in self.days],
        )

        self.assertEqual(
            report["adjustment_fingerprint"],
            api.protocol_fingerprint(manifest),
        )

        self.assertEqual(
            report,
            api.replay_adjustment_evidence(
                **self.anchors,
                expected_head_fingerprint=head,
            ),
        )

        self.assertEqual(
            self.path.read_bytes(),
            before,
        )

    def test_multi_session_invalid_adjustment_atomic(self):
        head = self.first()
        before = self.path.read_bytes()

        with self.assertRaisesRegex(
            ValueError,
            "Adjusted price mismatch",
        ):
            api.capture_adjustment_session(
                **self.inputs(
                    1,
                    head,
                    invalid=True,
                )
            )

        self.assertEqual(
            self.path.read_bytes(),
            before,
        )

    def test_multi_session_identity_conflict_atomic(self):
        head = self.first()
        before = self.path.read_bytes()

        with self.assertRaisesRegex(
            ValueError,
            "release",
        ):
            api.capture_adjustment_session(
                **self.inputs(
                    1,
                    head,
                    sid="CONFLICTING-SECURITY",
                )
            )

        self.assertEqual(
            self.path.read_bytes(),
            before,
        )
