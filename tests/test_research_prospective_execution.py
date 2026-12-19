import copy
import tempfile
import unittest

from decimal import Decimal
from hashlib import sha256
from pathlib import Path

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)

from app.research_prospective_evidence import (
    create_protocol_snapshot,
    append_evidence_record,
)

from app.research_prospective_execution import (
    prepare_execution_inputs,
)

from app.research_backtest_engine import load_candidates

from app.research_data_provenance import ArtifactFingerprint

from app.research_portfolio_scheduler import PortfolioConfig

from app.position_sizing import CapitalProtectionLimits

from app.research_execution_costs import ExecutionCostConfig

from tests import test_research_prospective_evidence as fixtures


class ProspectiveExecutionAcceptance(unittest.TestCase):

    def setUp(self):

        self.fixture = fixtures.ProspectiveEvidenceAcceptance()
        self.fixture.setUp()

        self.snapshot = self.fixture.snapshot
        self.records = self.fixture.append()

    def prepare(
        self,
        snapshot=None,
        records=None,
        **changes,
    ):

        if snapshot is None:
            snapshot = self.snapshot

        if records is None:
            records = self.records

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
            "candidate_sectors": {"A": "TECHNOLOGY"},
            "fixture_mode": True,
        }

        arguments.update(changes)

        return prepare_execution_inputs(**arguments)

    def modified_protocol(self, **changes):

        protocol = copy.deepcopy(self.fixture.protocol)

        protocol["execution"].update(changes)

        snapshot = create_protocol_snapshot(
            protocol,
            snapshot_at="2026-12-01T12:00:00+00:00",
            fixture_mode=True,
        )

        records = append_evidence_record(
            snapshot,
            [],
            self.fixture.record(),
            fixture_mode=True,
        )

        return snapshot, records

    def test_adapter_01_preparation_status(self):

        self.assertEqual(
            self.prepare()["status"],
            "SYNTHETIC_EXECUTION_INPUTS_PREPARED",
        )

    def test_adapter_02_fixture_required(self):

        with self.assertRaises(ValueError):
            self.prepare(fixture_mode=False)

    def test_adapter_03_snapshot_anchor_required(self):

        with self.assertRaises(ValueError):
            self.prepare(expected_snapshot_fingerprint=None)

    def test_adapter_04_head_anchor_required(self):

        with self.assertRaises(ValueError):
            self.prepare(expected_head_fingerprint=None)

    def test_adapter_05_wrong_anchor_rejected(self):

        with self.assertRaises(ValueError):
            self.prepare(expected_head_fingerprint="b" * 64)

    def test_adapter_06_portfolio_config_reused(self):

        self.assertIsInstance(
            self.prepare()["config"],
            PortfolioConfig,
        )

    def test_adapter_07_starting_capital(self):

        self.assertEqual(
            self.prepare()["config"].starting_capital,
            7000,
        )

    def test_adapter_08_allocation_conversion(self):

        self.assertEqual(
            self.prepare()["config"].allocation_pct,
            20.0,
        )

    def test_adapter_09_exit_configuration(self):

        config = self.prepare()["config"]

        execution = self.fixture.protocol["execution"]

        self.assertEqual(
            config.hold_sessions,
            execution["holding_sessions"],
        )

        self.assertEqual(
            config.stop_pct,
            execution["stop_pct"],
        )

        self.assertEqual(
            config.target_pct,
            execution["target_pct"],
        )

    def test_adapter_10_explicit_cost_configuration(self):

        config = self.prepare()["config"]

        self.assertIsInstance(
            config.execution_costs,
            ExecutionCostConfig,
        )

        self.assertEqual(config.round_trip_cost_pct, 0)

    def test_adapter_11_slippage_mapping(self):

        costs = self.prepare()["config"].execution_costs

        self.assertEqual(
            costs.buy_slippage_bps,
            Decimal("10"),
        )

        self.assertEqual(
            costs.sell_slippage_bps,
            Decimal("10"),
        )

    def test_adapter_12_commission_mapping(self):

        costs = self.prepare()["config"].execution_costs

        self.assertEqual(
            costs.fixed_order_fee,
            Decimal("1"),
        )

    def test_adapter_13_capital_protection_reused(self):

        self.assertIsInstance(
            self.prepare()["capital_limits"],
            CapitalProtectionLimits,
        )

    def test_adapter_14_risk_weight_conversion(self):

        limits = self.prepare()["capital_limits"]

        self.assertEqual(
            limits.max_trade_risk_pct,
            Decimal("2"),
        )

        self.assertEqual(
            limits.max_portfolio_risk_pct,
            Decimal("6"),
        )

    def test_adapter_15_exposure_conversion(self):

        limits = self.prepare()["capital_limits"]

        self.assertEqual(
            limits.max_exposure_pct,
            Decimal("90"),
        )

    def test_adapter_16_sector_conversion(self):

        limits = self.prepare()["capital_limits"]

        self.assertEqual(
            limits.max_sector_pct,
            Decimal("40"),
        )

    def test_adapter_17_missing_sector_rejected(self):

        with self.assertRaises(ValueError):
            self.prepare(candidate_sectors={})

    def test_adapter_18_sector_normalization(self):

        result = self.prepare(
            candidate_sectors={"A": " technology "}
        )

        self.assertEqual(
            result["candidate_sectors"],
            {"A": "TECHNOLOGY"},
        )

    def test_adapter_19_candidate_identity_preserved(self):

        candidate = self.prepare()["candidates"][0]

        self.assertEqual(candidate.symbol, "A")
        self.assertEqual(candidate.rank, 1)

        self.assertEqual(
            candidate.signal_date,
            self.fixture.sessions[0],
        )

    def test_adapter_20_approval_mapping(self):

        result = self.prepare()

        self.assertEqual(
            result["approved_candidates"],
            {("A", self.fixture.sessions[0]): True},
        )

    def test_adapter_21_candidate_csv_schema(self):

        content = self.prepare()["candidate_csv"]

        self.assertTrue(
            content.startswith(b"Symbol,Date,Rank\n")
        )

    def test_adapter_22_candidate_fingerprint(self):

        result = self.prepare()

        self.assertEqual(
            result["candidate_sha256"],
            sha256(result["candidate_csv"]).hexdigest(),
        )

    def test_adapter_23_existing_candidate_loader(self):

        result = self.prepare()

        with tempfile.TemporaryDirectory() as directory:

            path = Path(directory) / "candidates.csv"

            path.write_bytes(result["candidate_csv"])

            artifact = ArtifactFingerprint(
                path=str(path),
                sha256=result["candidate_sha256"],
            )

            loaded = load_candidates(artifact)

        self.assertEqual(
            tuple(loaded),
            result["candidates"],
        )

    def test_adapter_24_next_session_calendar(self):

        result = self.prepare()

        self.assertEqual(
            result["execution_sessions"][1],
            self.fixture.sessions[1],
        )

        self.assertEqual(
            len(result["execution_sessions"]),
            1 + result["config"].hold_sessions,
        )

    def test_adapter_25_unsupported_entry_delay(self):

        snapshot, records = self.modified_protocol(
            entry_delay_sessions=2,
        )

        with self.assertRaises(ValueError):
            self.prepare(
                snapshot=snapshot,
                records=records,
            )

    def test_adapter_26_empty_evidence_rejected(self):

        with self.assertRaises(ValueError):
            self.prepare(records=[])

    def test_adapter_27_modified_evidence_rejected(self):

        records = copy.deepcopy(self.records)

        records[0]["payload"]["candidates"][0]["score"] = 99

        with self.assertRaises(ValueError):
            self.prepare(records=records)

    def test_adapter_28_deterministic_input_fingerprint(self):

        first = self.prepare()
        second = self.prepare()

        self.assertEqual(
            first["input_fingerprint"],
            second["input_fingerprint"],
        )

        self.assertEqual(
            first["input_fingerprint"],
            protocol_fingerprint(first["input_record"]),
        )

    def test_adapter_29_authorizations_closed(self):

        result = self.prepare()

        for name in AUTHORIZATION_FIELDS:
            self.assertIs(result[name], False)

        self.assertFalse(result["execution_authorized"])
        self.assertFalse(result["backtest_executed"])
        self.assertFalse(result["operationally_ready"])
        self.assertFalse(result["evaluation_complete"])

    def test_adapter_30_input_isolation(self):

        snapshot_before = copy.deepcopy(self.snapshot)
        records_before = copy.deepcopy(self.records)

        self.prepare()

        self.assertEqual(self.snapshot, snapshot_before)
        self.assertEqual(self.records, records_before)
