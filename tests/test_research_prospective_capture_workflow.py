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


class AcquisitionIntegrationAcceptance(unittest.TestCase):
    """Actual response shapes, synthetic data only, no network or persistence."""

    def setUp(self):
        from app.research_prospective_capture_workflow import (
            prepare_research_acquisition_plan, assemble_research_acquisition,
            replay_research_acquisition,
        )
        from tests.test_research_universe import TestActualFormatSourceReconciliation
        from app.providers import alpaca
        self.alpaca = alpaca
        self.prepare = prepare_research_acquisition_plan
        self.assemble = assemble_research_acquisition
        self.replay_acquisition = replay_research_acquisition
        self.inputs = TestActualFormatSourceReconciliation().fixture()
        close = self.inputs["session_close"]
        self.inputs["source_receipts"] = {
            key: close + timedelta(minutes=5) for key in self.inputs["source_receipts"]
        }
        for submission in self.inputs["sec_submissions"].values():
            submission["received_at"] = close + timedelta(minutes=6)
        self.plan = self.prepare(roster_inputs=self.inputs, fixture_mode=True)
        self.bar_id = next(k for k, v in self.plan["requests"].items() if v["kind"] == "bars")
        self.action_id = next(k for k, v in self.plan["requests"].items() if v["kind"] == "actions")

    def page(self, request_id, payload, *, token=None, requested=None, received=None):
        from datetime import datetime
        spec = self.plan["requests"][request_id]
        start = datetime.fromisoformat(self.plan["earliest_request_at"])
        params = dict(spec["params"])
        if token is not None:
            params["page_token"] = token
        return {
            "method": "GET", "url": spec["url"], "params": params, "http_status": 200,
            "requested_at": (requested or start).isoformat(),
            "received_at": (received or start).isoformat(),
            "body": json.dumps(payload).encode(),
        }

    def price_rows(self):
        from datetime import datetime
        import exchange_calendars as xcals
        first = self.plan["warmup_start_session"]
        last = self.inputs["signal_session"].isoformat()
        calendar = xcals.get_calendar("XNYS", start=first, end=last)
        return [
            {"t": datetime.combine(s.date(), datetime.min.time(), tzinfo=self.alpaca.NY).isoformat(),
             "o": 10, "h": 12, "l": 9, "c": 11, "v": 1000000}
            for s in calendar.sessions_in_range(first, last)
        ]

    def dividend(self, **changes):
        action = {"id": "event-1", "symbol": "AAA", "ex_date": "2027-01-04",
                  "rate": 0.25, "payable_date": "2027-02-01", "cusip": "synthetic-cusip",
                  "currency": "USD", "foreign": False}
        action.update(changes)
        return action

    def responses(self, *, missing=False, events=None):
        rows = self.price_rows()
        return {
            self.bar_id: [
                self.page(self.bar_id, {"bars": {"AAA": rows}, "next_page_token": "p2"}),
                self.page(self.bar_id, {"bars": {} if missing else {"CCC": rows},
                                       "next_page_token": None}, token="p2"),
            ],
            self.action_id: [
                self.page(self.action_id, {"corporate_actions": (
                    {"cash_dividends": [self.dividend()]} if events is None else events
                ), "next_page_token": None}),
            ],
        }

    def execute(self, responses=None):
        return self.assemble(roster_inputs=self.inputs,
                             responses_by_request=self.responses() if responses is None else responses,
                             fixture_mode=True)

    def test_acquisition_01_plan_preserves_roster_and_requests_all_actions(self):
        self.assertEqual(self.plan["roster"]["summary"]["directory_rows"], 5)
        self.assertEqual(set(self.plan["planned_asset_ids"]), {"AAA", "CCC"})
        bars = self.plan["requests"][self.bar_id]["params"]
        actions = self.plan["requests"][self.action_id]["params"]
        self.assertEqual(bars["asof"], "-")
        self.assertEqual(bars["adjustment"], "raw")
        self.assertEqual(bars["feed"], "sip")
        self.assertEqual(actions["data_quality"], "all")
        self.assertNotIn("types", actions)
        self.assertFalse(self.plan["signal_eligibility_certified"])

    def test_acquisition_02_complete_bytes_and_replay(self):
        bundle = self.execute()
        report = bundle["report"]
        raw = report["reports"][self.bar_id]["by_symbol"]
        for ticker in ("AAA", "CCC"):
            self.assertEqual(raw[ticker]["status"], "RAW_HISTORY_VALIDATED")
            self.assertEqual(len(raw[ticker]["rows"]), self.plan["required_sessions"])
        action = report["reports"][self.action_id]["events"][0]
        self.assertEqual(action["candidate"]["value"], "0.25")
        self.assertFalse(action["candidate"]["verified"])
        self.assertTrue(self.replay_acquisition(bundle, expected_fingerprint=bundle["report_fingerprint"],
                                                fixture_mode=True)["acquisition_replay_verified"])
        for name, content in bundle["artifacts"].items():
            self.assertEqual(sha256(content).hexdigest(), report["artifact_sha256"][name])
        self.assertFalse(report["operational_authorization"])
        self.assertFalse(report["observation_clock_started"])

    def test_acquisition_03_missing_symbol_and_empty_actions_not_certified(self):
        report = self.execute(self.responses(missing=True, events={}))["report"]
        self.assertEqual(report["reports"][self.bar_id]["by_symbol"]["CCC"]["status"],
                         "UNRESOLVED_RAW_HISTORY")
        actions = report["reports"][self.action_id]
        self.assertEqual(actions["returned_event_count"], 0)
        self.assertFalse(actions["no_actions_certified"])
        self.assertFalse(actions["corporate_action_completeness_verified"])

    def test_acquisition_04_incomplete_unsupported_duplicate_and_future_actions(self):
        events = {
            "cash_dividends": [self.dividend(), self.dividend(),
                               self.dividend(id="incomplete", ex_date=None),
                               self.dividend(id="future", ex_date="2027-01-08")],
            "forward_splits": [{"id": "forward", "symbol": "CCC", "ex_date": "2027-01-04",
                                "old_rate": 1, "new_rate": 10, "cusip": "synthetic"}],
            "reverse_splits": [{"id": "reverse", "symbol": "AAA", "ex_date": "2027-01-04",
                                "old_rate": 10, "new_rate": 1, "old_cusip": "old", "new_cusip": "new"}],
            "name_changes": [{"id": "rename", "symbol": "AAA"}],
        }
        actions = self.execute(self.responses(events=events))["report"]["reports"][self.action_id]
        self.assertEqual(actions["returned_event_count"], 7)
        self.assertEqual(actions["unresolved_event_count"], 4)
        by_id = {event["event_id"]: event for event in actions["events"]}
        self.assertIsNone(by_id["event-1"]["candidate"])
        self.assertTrue(by_id["future"]["candidate"]["future_effective"])
        self.assertEqual(by_id["forward"]["candidate"]["value"], "10")
        self.assertEqual(by_id["reverse"]["candidate"]["value"], "0.1")

    def test_acquisition_05_request_and_pagination_mismatch(self):
        responses = self.responses()
        responses[self.bar_id].pop()
        with self.assertRaisesRegex(ValueError, "Incomplete acquisition pagination"):
            self.execute(responses)
        responses = self.responses()
        responses[self.action_id][0]["params"]["types"] = "cash_dividend"
        with self.assertRaisesRegex(ValueError, "request binding mismatch"):
            self.execute(responses)
        responses = self.responses()
        responses[self.bar_id][1]["url"] = "https://example.invalid/"
        with self.assertRaisesRegex(ValueError, "request binding mismatch"):
            self.execute(responses)

    def test_acquisition_06_receipt_and_calendar_controls(self):
        responses = self.responses()
        responses[self.bar_id][0]["received_at"] = (
            self.inputs["decision_at"] + timedelta(seconds=1)).isoformat()
        with self.assertRaisesRegex(ValueError, "receipt outside decision window"):
            self.execute(responses)
        responses = self.responses()
        responses[self.action_id][0]["requested_at"] = self.inputs["session_close"].isoformat()
        with self.assertRaisesRegex(ValueError, "receipt outside decision window"):
            self.execute(responses)
        inputs = deepcopy(self.inputs)
        inputs["session_close"] -= timedelta(minutes=1)
        with self.assertRaisesRegex(ValueError, "exchange close mismatch"):
            self.prepare(roster_inputs=inputs, fixture_mode=True)

    def test_acquisition_07_duplicate_json_and_unexpected_symbol(self):
        responses = self.responses()
        responses[self.action_id][0]["body"] = (
            b'{"corporate_actions":{},"next_page_token":null,"next_page_token":null}')
        with self.assertRaisesRegex(ValueError, "Duplicate JSON field"):
            self.execute(responses)
        responses = self.responses()
        responses[self.bar_id][0]["body"] = json.dumps({
            "bars": {"UNPLANNED": self.price_rows()}, "next_page_token": "p2"}).encode()
        with self.assertRaisesRegex(ValueError, "Unexpected bars response symbol"):
            self.execute(responses)

    def test_acquisition_08_tamper_and_anchor_rejection(self):
        bundle = self.execute()
        anchor = bundle["report_fingerprint"]
        name = next(name for name in bundle["artifacts"] if name.startswith("acquisition_"))
        bundle["artifacts"][name] += b" "
        with self.assertRaisesRegex(ValueError, "original-byte inventory mismatch"):
            self.replay_acquisition(bundle, expected_fingerprint=anchor, fixture_mode=True)
        with self.assertRaisesRegex(ValueError, "anchor mismatch"):
            self.replay_acquisition(bundle, expected_fingerprint="0" * 64, fixture_mode=True)

    def test_acquisition_09_global_request_budget(self):
        responses = self.responses()
        responses[self.action_id] = [
            self.page(self.action_id, {"corporate_actions": {},
                      "next_page_token": str(i + 1) if i < 198 else None},
                      token=str(i) if i else None)
            for i in range(199)
        ]
        with self.assertRaisesRegex(PermissionError, "Provider rate limit"):
            self.execute(responses)

    def test_acquisition_10_authorization_and_inventory(self):
        with self.assertRaises(PermissionError):
            self.prepare(roster_inputs=self.inputs, fixture_mode=False)
        with self.assertRaises(PermissionError):
            self.assemble(roster_inputs=self.inputs, responses_by_request={}, fixture_mode=False)
        with self.assertRaises(PermissionError):
            self.alpaca.get_history("AAA")
        responses = self.responses()
        del responses[self.action_id]
        with self.assertRaisesRegex(ValueError, "Incomplete acquisition request inventory"):
            self.execute(responses)
        self.assertIs(self.alpaca.NETWORK_ENABLED, False)
        self.assertIs(self.alpaca.PERSISTENT_COLLECTION_ENABLED, False)

    def test_sec_transport_01_gzip_identity_equivalence(self):
        import gzip
        from hashlib import sha256
        from app.research_universe import decode_sec_submission_transport
        raw = self.inputs["sec_submissions"]["0000000101"]["content"]
        wire = gzip.compress(raw, mtime=0)
        decoded, meta = decode_sec_submission_transport(wire_bytes=wire, content_encoding="gzip")
        self.assertEqual(decoded, raw)
        self.assertEqual(meta["wire_fingerprint"], sha256(wire).hexdigest())
        self.assertEqual(meta["source_fingerprint"], sha256(raw).hexdigest())
        self.assertEqual(meta["wire_byte_count"], len(wire))
        self.assertEqual(meta["source_byte_count"], len(raw))
        identity, identity_meta = decode_sec_submission_transport(
            wire_bytes=raw, content_encoding="identity")
        self.assertEqual(identity, decoded)
        self.assertEqual(identity_meta["wire_fingerprint"], meta["source_fingerprint"])

    def test_sec_transport_02_malformed_or_trailing_streams(self):
        import gzip
        from app.research_universe import decode_sec_submission_transport as decode
        good = gzip.compress(b'{"cik":1}', mtime=0)
        for wire in (good[:-1], good + b"x", good + good, b"not gzip",
                     good[:-5] + bytes([good[-5] ^ 1]) + good[-4:]):
            with self.subTest(wire=wire):
                with self.assertRaises(ValueError):
                    decode(wire_bytes=wire, content_encoding="gzip")

    def test_sec_transport_03_size_and_encoding_limits(self):
        import gzip
        from app.research_universe import (
            decode_sec_submission_transport as decode,
            SEC_SUBMISSION_WIRE_LIMIT as wire_limit,
            SEC_SUBMISSION_DECODED_LIMIT as decoded_limit,
        )
        for wire, encoding in (
            (b"x" * (wire_limit + 1), "identity"),
            (gzip.compress(b"x" * (decoded_limit + 1), mtime=0), "gzip"),
            (b"", "identity"),
            (gzip.compress(b"", mtime=0), "gzip"),
            (b"{}", "br"),
            (b"{}", True),
            (bytearray(b"{}"), "identity"),
        ):
            with self.assertRaises(ValueError):
                decode(wire_bytes=wire, content_encoding=encoding)

    def test_sec_transport_04_compressed_full_package_replay(self):
        import gzip
        from hashlib import sha256
        from app.research_prospective_capture_workflow import replay_research_acquisition
        original_roster = self.plan["roster"]
        cik = "0000000101"
        evidence = self.inputs["sec_submissions"][cik]
        raw = evidence["content"]
        wire = gzip.compress(raw, mtime=0)
        evidence.update(content=wire, content_encoding="gzip")
        bundle = self.execute()
        roster = bundle["report"]["plan"]["roster"]
        self.assertEqual(roster["summary"], original_roster["summary"])
        self.assertEqual(roster["directory_rows"], original_roster["directory_rows"])
        self.assertEqual(bundle["artifacts"]["roster_sec_" + cik], wire)
        self.assertEqual(bundle["report"]["artifact_sha256"]["roster_sec_" + cik],
                         sha256(wire).hexdigest())
        meta = roster["submission_manifest"][cik]
        self.assertEqual(meta["source_fingerprint"], sha256(raw).hexdigest())
        self.assertEqual(meta["wire_fingerprint"], sha256(wire).hexdigest())
        result = replay_research_acquisition(
            bundle, expected_fingerprint=bundle["report_fingerprint"], fixture_mode=True)
        self.assertTrue(result["acquisition_replay_verified"])
        self.assertFalse(result["operational_authorization"])
        self.assertFalse(result["observation_clock_started"])

    def test_sec_transport_05_tamper_and_declared_encoding(self):
        import gzip
        from copy import deepcopy
        from app.research_prospective_capture_workflow import replay_research_acquisition
        cik = "0000000101"
        evidence = self.inputs["sec_submissions"][cik]
        evidence.update(content=gzip.compress(evidence["content"], mtime=0),
                        content_encoding="gzip")
        bundle = self.execute()
        changed = deepcopy(bundle)
        changed["artifacts"]["roster_sec_" + cik] += b"x"
        with self.assertRaisesRegex(ValueError, "original-byte inventory mismatch"):
            replay_research_acquisition(changed,
                expected_fingerprint=bundle["report_fingerprint"], fixture_mode=True)
        changed = deepcopy(bundle)
        changed["report"]["plan"]["roster"]["submission_manifest"][cik]["content_encoding"] = "identity"
        with self.assertRaisesRegex(ValueError, "anchor mismatch"):
            replay_research_acquisition(changed,
                expected_fingerprint=bundle["report_fingerprint"], fixture_mode=True)

    def test_sec_transport_06_reject_late_or_unknown_issuer(self):
        import gzip
        from copy import deepcopy
        from datetime import timedelta
        cik = "0000000101"
        inputs = deepcopy(self.inputs)
        evidence = inputs["sec_submissions"][cik]
        evidence.update(content=gzip.compress(evidence["content"], mtime=0),
                        content_encoding="gzip",
                        received_at=inputs["decision_at"] + timedelta(seconds=1))
        with self.assertRaisesRegex(ValueError, "receipt outside"):
            self.prepare(roster_inputs=inputs, fixture_mode=True)
        evidence["received_at"] = inputs["session_close"]
        inputs["sec_submissions"]["9999999999"] = inputs["sec_submissions"].pop(cik)
        with self.assertRaisesRegex(ValueError, "Unexpected SEC submission inventory"):
            self.prepare(roster_inputs=inputs, fixture_mode=True)

    def test_sec_transport_07_legacy_schema_preserved(self):
        bundle = self.execute()
        manifest = bundle["report"]["plan"]["roster"]["submission_manifest"]["0000000101"]
        self.assertEqual(set(manifest), {"source_fingerprint", "received_at"})
        self.assertTrue(self.replay_acquisition(bundle,
            expected_fingerprint=bundle["report_fingerprint"],
            fixture_mode=True)["acquisition_replay_verified"])
        self.assertEqual(bundle["report"]["plan"]["roster"], self.plan["roster"])
        self.assertFalse(bundle["report"]["operational_authorization"])
        self.assertFalse(bundle["report"]["persistent_collection_authorized"])

if __name__ == "__main__":
    unittest.main()
