"""Acceptance for persistent capture workflow integration."""

import unittest
from copy import deepcopy
from datetime import timedelta
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json

from app.research_prospective_capture_workflow import (
    capture_generated_session,
    capture_missing_session,
    replay_capture_workflow,
    prepare_captured_evaluation,
    run_captured_synthetic_evaluation,
    PROVIDER,
)

from app.research_prospective_capture import (
    initialize_capture_store,
    capture_session,
    read_capture_artifact,
)

from app.research_prospective_evidence import (
    create_protocol_snapshot,
)

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
)

from app.research_prospective_signals import (
    PRICE_BASIS,
    LIQUIDITY_BASIS,
)

from tests import test_research_prospective_capture as capture_tests
from tests import test_research_prospective_signals as signal_tests


class CaptureWorkflowAcceptance(unittest.TestCase):

    def setUp(self):

        self.store = capture_tests.ProspectiveCaptureAcceptance()
        self.addCleanup(self.store.doCleanups)
        self.store.setUp()

        self.path = self.store.path
        self.anchor = self.store.anchor

        self.fixture = signal_tests.ProspectiveSignalAcceptance()
        self.fixture.setUp()

        self.signals = self.fixture.run_signals()

        self.session = self.signals["signal_session"]
        self.decision = self.signals["decision_at"]

    def arguments(self, head=None):

        return {
            "path": self.path,
            "histories": self.fixture.histories,
            "universe": self.fixture.universe,
            "signal_session": self.session,
            "decision_at": self.decision,
            "corporate_action_status":
                "FIXTURE_NO_ACTIONS_DECLARED",
            "expected_snapshot_fingerprint": self.anchor,
            "expected_head_fingerprint": head,
            "fixture_mode": True,
        }

    def capture(self, **changes):

        args = self.arguments()
        args.update(changes)

        return capture_generated_session(**args)

    def replay_arguments(self, head):

        return {
            "path": self.path,
            "expected_snapshot_fingerprint": self.anchor,
            "expected_head_fingerprint": head,
            "fixture_mode": True,
        }

    def replay(self, head, **changes):

        args = self.replay_arguments(head)
        args.update(changes)

        return replay_capture_workflow(**args)

    def missing(self, index, head=None):

        session = self.store.sessions[index]

        decision = (
            self.store.calendar.session_close(session)
            .to_pydatetime()
            + timedelta(minutes=60)
        ).isoformat()

        return capture_missing_session(
            signal_session=session,
            decision_at=decision,
            missing_reason="SYNTHETIC_MISSING_DATA",
            **self.replay_arguments(head),
        )

    def test_workflow_01_generated_capture(self):

        result = self.capture()

        self.assertEqual(result["record_count"], 1)
        self.assertEqual(result["signals"], self.signals)

    def test_workflow_02_fixture_required(self):

        with self.assertRaises(PermissionError):
            self.capture(fixture_mode=False)

        with self.assertRaises(PermissionError):
            self.replay(None, fixture_mode=False)

    def test_workflow_03_input_binding(self):

        result = self.capture()

        content = read_capture_artifact(
            session=self.session,
            name="signal_inputs",
            **self.replay_arguments(
                result["head_fingerprint"]
            ),
        )

        self.assertEqual(
            sha256(content).hexdigest(),
            result["signal_input_artifact_sha256"],
        )

        inputs = json.loads(content)

        self.assertEqual(
            inputs["histories"],
            self.fixture.histories,
        )

        self.assertEqual(
            inputs["universe"],
            self.fixture.universe,
        )

    def test_workflow_04_deterministic_replay(self):

        head = self.capture()["head_fingerprint"]

        first = self.replay(head)
        second = self.replay(head)

        self.assertEqual(first, second)
        self.assertTrue(first["signal_replay_verified"])
        self.assertEqual(first["replayed_session_count"], 1)

    def test_workflow_05_head_anchor_required(self):

        self.capture()

        with self.assertRaises(ValueError):
            self.replay(None)

        with self.assertRaises(ValueError):
            self.replay("0" * 64)

    def test_workflow_06_duplicate_capture(self):

        head = self.capture()["head_fingerprint"]

        with self.assertRaises(ValueError):
            self.capture(expected_head_fingerprint=head)

        self.assertEqual(
            self.store.verify()["record_count"],
            1,
        )

    def test_workflow_07_invalid_input_no_write(self):

        universe = deepcopy(self.fixture.universe)
        universe["as_of"] = "2026-12-31"

        with self.assertRaises(ValueError):
            self.capture(universe=universe)

        self.assertEqual(
            self.store.verify()["record_count"],
            0,
        )

    def test_workflow_08_late_observation_rejected(self):

        histories = deepcopy(self.fixture.histories)

        histories["AAA"][-1]["available_at"] = (
            "2027-12-31T23:00:00+00:00"
        )

        with self.assertRaisesRegex(
            ValueError,
            "Late observation",
        ):
            self.capture(histories=histories)

        self.assertEqual(
            self.store.verify()["record_count"],
            0,
        )

    def test_workflow_09_future_observation_rejected(self):

        histories = deepcopy(self.fixture.histories)

        histories["AAA"][-1]["session"] = "2027-12-31"

        with self.assertRaisesRegex(
            ValueError,
            "Future observation",
        ):
            self.capture(histories=histories)

        self.assertEqual(
            self.store.verify()["record_count"],
            0,
        )

    def test_workflow_10_missing_session_continuity(self):

        first = self.capture()

        second = self.missing(
            1,
            head=first["head_fingerprint"],
        )

        replay = self.replay(second["head_fingerprint"])

        self.assertEqual(replay["record_count"], 2)
        self.assertEqual(replay["replayed_session_count"], 1)
        self.assertEqual(replay["missing_session_count"], 1)

    def test_workflow_11_configuration_mismatch(self):

        protocol = deepcopy(
            self.store.snapshot["payload"]["protocol"]
        )

        protocol["execution"]["minimum_price"] = 6.0

        snapshot = create_protocol_snapshot(
            protocol,
            snapshot_at="2026-12-01T12:00:00+00:00",
            fixture_mode=True,
        )

        path = (
            Path(self.store.temp.name)
            / "mismatch.synthetic.sqlite3"
        )

        anchor = snapshot["snapshot_fingerprint"]

        initialize_capture_store(
            path=path,
            snapshot=snapshot,
            expected_snapshot_fingerprint=anchor,
            fixture_mode=True,
        )

        with self.assertRaisesRegex(
            ValueError,
            "Signal configuration mismatch",
        ):
            self.capture(
                path=path,
                expected_snapshot_fingerprint=anchor,
            )

    def test_workflow_12_generic_record_rejected(self):

        result = self.store.capture()

        with self.assertRaises(ValueError):
            self.replay(result["head_fingerprint"])

    def test_workflow_13_forged_signal_rejected(self):

        signals = deepcopy(self.signals)

        signals["candidates"][0]["score"] = 999.0

        inputs = {
            "histories": self.fixture.histories,
            "universe": self.fixture.universe,
            "signal_session": self.session,
            "decision_at": self.decision,
            "price_basis": PRICE_BASIS,
            "liquidity_basis": LIQUIDITY_BASIS,
        }

        artifacts = {
            "signal_inputs":
                json.dumps(inputs).encode("utf-8"),
            "signal_result":
                json.dumps(signals).encode("utf-8"),
        }

        record, _ = self.store.fixture_record()

        record["provider_provenance"] = PROVIDER
        record["captured_at"] = self.decision
        record["candidates"] = signals["candidates"]

        record["source_artifacts"] = {
            name: sha256(content).hexdigest()
            for name, content in artifacts.items()
        }

        result = capture_session(
            record=record,
            artifacts=artifacts,
            **self.replay_arguments(None),
        )

        self.assertEqual(result["record_count"], 1)

        with self.assertRaisesRegex(
            ValueError,
            "Deterministic signal replay mismatch",
        ):
            self.replay(result["head_fingerprint"])

    def test_workflow_14_preparation_integration(self):

        head = self.capture()["head_fingerprint"]

        prepared = prepare_captured_evaluation(
            **self.replay_arguments(head),
        )

        self.assertEqual(
            prepared["status"],
            "SYNTHETIC_CAPTURE_EVALUATION_PREPARED",
        )

        self.assertTrue(
            prepared["replay"]["signal_replay_verified"]
        )

        self.assertIn(
            "manifest",
            prepared["preparation"],
        )

        self.assertFalse(prepared["backtest_executed"])

    def test_workflow_15_unified_execution(self):

        head = self.capture()["head_fingerprint"]

        evaluated = run_captured_synthetic_evaluation(
            candidate_sectors={"AAA": "TECHNOLOGY"},
            **self.replay_arguments(head),
        )

        self.assertEqual(
            evaluated["status"],
            "SYNTHETIC_CAPTURE_EXECUTION_COMPLETE",
        )

        self.assertTrue(
            evaluated["synthetic_backtest_executed"]
        )

        self.assertFalse(
            evaluated["historical_backtest_executed"]
        )

        self.assertEqual(
            evaluated["execution"]["candidate_count"],
            1,
        )

        self.assertTrue(
            evaluated["execution"]["temporary_artifacts_removed"]
        )

    def test_workflow_16_authorization_and_replay_gate(self):

        head = self.capture()["head_fingerprint"]

        replay = self.replay(head)

        for field in AUTHORIZATION_FIELDS:
            self.assertIs(replay[field], False)

        self.assertFalse(replay["execution_authorized"])
        self.assertFalse(replay["immutable_storage_established"])
        self.assertFalse(replay["trusted_timestamp_established"])

        with patch(
            "app.research_prospective_capture_workflow."
            "run_prospective_synthetic_integration"
        ) as engine:

            with self.assertRaises(ValueError):

                run_captured_synthetic_evaluation(
                    candidate_sectors={"AAA": "TECHNOLOGY"},
                    **self.replay_arguments("0" * 64),
                )

            engine.assert_not_called()


if __name__ == "__main__":
    unittest.main()
