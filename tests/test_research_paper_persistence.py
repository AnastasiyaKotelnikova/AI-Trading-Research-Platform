"""Synthetic persistent paper journal acceptance."""

from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import json
import sqlite3
import unittest

from app.position_sizing import (
    CapitalProtectionLimits,
)

from app.research_execution_costs import (
    ExecutionCostConfig,
)

from app.research_paper_orders import (
    AUTHORIZATION_FIELDS,
    _fingerprint,
)

from app.research_paper_persistence import (
    SyntheticPaperJournal,
    encode,
)


T0 = "2027-01-04T14:30:00Z"
T1 = "2027-01-04T14:31:00Z"
T2 = "2027-01-04T14:32:00Z"
T3 = "2027-01-04T14:33:00Z"
T4 = "2027-01-04T14:34:00Z"


class PaperPersistenceAcceptance(
    unittest.TestCase
):

    def setUp(self):

        self.temp = TemporaryDirectory()

        self.addCleanup(self.temp.cleanup)

        self.path = (
            Path(self.temp.name)
            / "paper.synthetic.sqlite3"
        )

        self.limits = CapitalProtectionLimits(
            max_positions=5,
            max_position_pct=100,
            max_trade_risk_pct=100,
            max_portfolio_risk_pct=100,
            max_exposure_pct=100,
            max_sector_pct=100,
        )

        self.costs = ExecutionCostConfig(
            buy_slippage_bps=10,
            sell_slippage_bps=10,
            commission_per_share="0.01",
        )

        self.journal = self.create()

    def create(self, path=None, **changes):

        values = {
            "initial_cash": "7000",
            "limits": self.limits,
            "cost_config": self.costs,
            "as_of": T0,
            "fixture_mode": True,
        }

        values.update(changes)

        return SyntheticPaperJournal.create(
            self.path if path is None else path,
            **values,
        )

    def restart(self):

        self.journal = SyntheticPaperJournal(
            self.path,
            fixture_mode=True,
        )

        return self.journal.recover()

    def buy_arguments(self, **changes):

        values = {
            "order_id": "O1",
            "client_order_id": "C1",
            "symbol": "FIXTURE",
            "side": "BUY",
            "quantity": 10,
            "order_type": "MARKET",
            "event_id": "CREATE1",
            "acceptance_event_id": "ACCEPT1",
            "timestamp": T1,
            "approved": True,
            "sector": "TECH",
            "entry_ceiling": "100",
            "stop": "95",
        }

        values.update(changes)

        return values

    def buy(self, **changes):

        return self.journal.apply(
            command_id="CMD1",
            command="submit_order",
            arguments=self.buy_arguments(
                **changes
            ),
        )

    def execute(self, **changes):

        values = {
            "order_id": "O1",
            "observation_id": "OBS1",
            "symbol": "FIXTURE",
            "reference_price": "100",
            "available_quantity": 10,
            "timestamp": T2,
            "attempt_id": "ATT1",
            "fill_id": "FILL1",
            "event_id": "EXEC1",
        }

        values.update(changes)

        return self.journal.apply(
            command_id="CMD2",
            command="execute",
            arguments=values,
        )

    def cancel(self):

        return self.journal.apply(
            command_id="CMD3",
            command="cancel_order",
            arguments={
                "order_id": "O1",
                "event_id": "CANCEL1",
                "timestamp": T3,
            },
        )

    def sell(self):

        return self.journal.apply(
            command_id="CMD3",
            command="submit_order",
            arguments={
                "order_id": "S1",
                "client_order_id": "CS1",
                "symbol": "FIXTURE",
                "side": "SELL",
                "quantity": 6,
                "order_type": "MARKET",
                "event_id": "CREATES1",
                "acceptance_event_id": "ACCEPTS1",
                "timestamp": T3,
                "approved": True,
            },
        )

    def recover(self):

        return self.journal.recover()

    def snapshot(self):

        return self.recover()["snapshot"]

    def mutate(self, sql, parameters=()):

        with closing(sqlite3.connect(self.path)) as db, db:

            db.execute(sql, parameters)

    def test_01_create_fixture_gate(self):

        with self.assertRaises(PermissionError):

            self.create(
                fixture_mode=False
            )

    def test_02_open_fixture_gate(self):

        with self.assertRaises(PermissionError):

            SyntheticPaperJournal(self.path)

    def test_03_suffix_required(self):

        with self.assertRaises(ValueError):

            self.create(
                path=Path(self.temp.name)
                / "production.sqlite3"
            )

    def test_04_existing_file_protected(self):

        before = self.path.read_bytes()

        with self.assertRaises(FileExistsError):

            self.create()

        self.assertEqual(
            self.path.read_bytes(), before
        )

    def test_05_missing_database(self):

        with self.assertRaises(ValueError):

            SyntheticPaperJournal(
                Path(self.temp.name)
                / "missing.synthetic.sqlite3",
                fixture_mode=True,
            )

    def test_06_genesis_recovery(self):

        result = self.restart()

        self.assertEqual(
            result["command_count"], 0
        )

        self.assertEqual(
            result["snapshot"]["available_cash"],
            "7000",
        )

    def test_07_pending_buy_recovery(self):

        self.buy()

        result = self.restart()

        self.assertEqual(
            result["snapshot"]["reserved_cash"],
            "1001.1",
        )

    def test_08_complete_fill_recovery(self):

        self.buy()
        self.execute()

        result = self.restart()

        self.assertEqual(
            result["snapshot"]["ledger"]["cash"],
            "5998.9",
        )

    def test_09_partial_fill_recovery(self):

        self.buy()

        self.execute(available_quantity=4)

        result = self.restart()

        self.assertEqual(
            result["snapshot"]["reserved_cash"],
            "600.66",
        )

        self.assertEqual(
            result["reconciliation"]["holdings"],
            {"FIXTURE": 4},
        )

    def test_10_cancel_recovery(self):

        self.buy()
        self.cancel()

        result = self.restart()

        self.assertEqual(
            result["snapshot"]["reserved_cash"],
            "0",
        )

    def test_11_continue_after_restart(self):

        self.buy()
        self.restart()
        self.execute()

        self.assertEqual(
            self.recover()["command_count"], 2
        )

    def test_12_sell_reservation_recovery(self):

        self.buy()
        self.execute()
        self.sell()

        result = self.restart()

        self.assertEqual(
            result["reconciliation"][
                "reserved_shares"
            ],
            {"FIXTURE": 6},
        )

    def test_13_partial_sell_recovery(self):

        self.buy()
        self.execute()
        self.sell()

        self.journal.apply(
            command_id="CMD4",
            command="execute",
            arguments={
                "order_id": "S1",
                "observation_id": "OBS2",
                "symbol": "FIXTURE",
                "reference_price": "110",
                "available_quantity": 2,
                "timestamp": T4,
                "attempt_id": "ATT2",
                "fill_id": "FILL2",
                "event_id": "EXEC2",
            },
        )

        result = self.restart()

        self.assertEqual(
            result["reconciliation"]["holdings"],
            {"FIXTURE": 8},
        )

        self.assertEqual(
            result["reconciliation"][
                "reserved_shares"
            ],
            {"FIXTURE": 4},
        )

    def test_14_no_fill_recovery(self):

        self.buy(
            order_type="LIMIT",
            limit_price="90",
        )

        self.execute()

        result = self.restart()

        self.assertEqual(
            result["reconciliation"]["fill_count"],
            0,
        )

        self.assertEqual(
            result["snapshot"]["reserved_cash"],
            "1001.1",
        )

    def test_15_idempotent_command(self):

        self.buy()

        before = self.recover()

        result = self.buy()

        self.assertEqual(
            result["status"],
            "ALREADY_COMMITTED",
        )

        self.assertEqual(
            self.recover(), before
        )

    def test_16_idempotency_after_restart(self):

        self.buy()
        self.restart()

        result = self.buy()

        self.assertEqual(
            result["status"],
            "ALREADY_COMMITTED",
        )

        self.assertEqual(
            self.recover()["command_count"], 1
        )

    def test_17_conflicting_command_id(self):

        self.buy()

        before = self.recover()

        with self.assertRaises(ValueError):

            self.buy(quantity=5)

        self.assertEqual(
            self.recover(), before
        )

    def test_18_rejected_order_not_persisted(self):

        before = self.recover()

        with self.assertRaises(ValueError):

            self.buy(quantity=10000)

        self.assertEqual(
            self.recover(), before
        )

    def test_19_rejected_fill_not_persisted(self):

        self.buy()

        before = self.recover()

        with self.assertRaises(ValueError):

            self.execute(
                reference_price="101"
            )

        self.assertEqual(
            self.recover(), before
        )

    def test_20_unsupported_command(self):

        with self.assertRaises(ValueError):

            self.journal.apply(
                command_id="BAD",
                command="connect_broker",
                arguments={},
            )

    def test_21_reconciliation_failure_rollback(self):

        before = self.recover()

        from app.research_paper_persistence import (
            reconcile_paper_snapshot,
        )

        calls = 0

        def injected_failure(**arguments):

            nonlocal calls

            calls += 1

            if calls == 2:

                raise RuntimeError(
                    "Injected reconciliation failure"
                )

            return reconcile_paper_snapshot(
                **arguments
            )

        with patch(
            "app.research_paper_persistence."
            "reconcile_paper_snapshot",
            side_effect=injected_failure,
        ):

            with self.assertRaises(RuntimeError):

                self.buy()

        self.assertEqual(
            self.restart(), before
        )

    def test_22_sqlite_insert_failure_rollback(self):

        before = self.recover()

        self.mutate(
            """
            CREATE TRIGGER block_insert
            BEFORE INSERT ON journal
            BEGIN
                SELECT RAISE(
                    ABORT, 'Injected failure'
                );
            END
            """
        )

        with self.assertRaises(sqlite3.DatabaseError):

            self.buy()

        self.assertEqual(
            self.restart(), before
        )

    def test_23_uncommitted_write_discarded(self):

        self.buy()

        before = self.recover()

        db = sqlite3.connect(self.path)

        try:

            db.execute("BEGIN IMMEDIATE")

            db.execute(
                "DELETE FROM journal"
            )

        finally:

            db.close()

        self.assertEqual(
            self.restart(), before
        )

    def test_24_genesis_tampering(self):

        self.mutate(
            """
            UPDATE genesis
            SET fingerprint = 'invalid'
            """
        )

        with self.assertRaises(ValueError):

            self.restart()

    def test_25_payload_tampering(self):

        self.buy()

        self.mutate(
            """
            UPDATE journal
            SET payload = '{}'
            WHERE sequence = 1
            """
        )

        with self.assertRaises(
            (ValueError, KeyError)
        ):

            self.restart()

    def test_26_chain_tampering(self):

        self.buy()
        self.execute()

        self.mutate(
            """
            UPDATE journal
            SET previous_fingerprint = 'invalid'
            WHERE sequence = 2
            """
        )

        with self.assertRaises(ValueError):

            self.restart()

    def test_27_missing_middle_command(self):

        self.buy()
        self.execute()

        self.mutate(
            """
            DELETE FROM journal
            WHERE sequence = 1
            """
        )

        with self.assertRaises(ValueError):

            self.restart()

    def test_28_rehashed_snapshot_mismatch(self):

        self.buy()

        with closing(sqlite3.connect(self.path)) as db, db:

            row = db.execute(
                """
                SELECT payload
                FROM journal
                WHERE sequence = 1
                """
            ).fetchone()

            payload = json.loads(row[0])

            payload["snapshot"][
                "available_cash"
            ] = "9999"

            db.execute(
                """
                UPDATE journal
                SET payload = ?, fingerprint = ?
                WHERE sequence = 1
                """,
                (
                    encode(payload),
                    _fingerprint(payload),
                ),
            )

        with self.assertRaisesRegex(
            ValueError,
            "Controller replay mismatch",
        ):

            self.restart()

    def test_29_two_handles_latest_state(self):

        second = SyntheticPaperJournal(
            self.path,
            fixture_mode=True,
        )

        self.buy()

        self.assertEqual(
            second.recover()["command_count"],
            1,
        )

    def test_30_deterministic_recovery(self):

        self.buy()
        self.execute()

        before = self.recover()

        self.assertEqual(
            self.restart(), before
        )

        self.assertEqual(
            self.restart(), before
        )

    def test_31_recovery_fingerprint(self):

        self.buy()

        result = self.recover()

        fingerprint = result.pop(
            "report_fingerprint"
        )

        self.assertEqual(
            fingerprint,
            _fingerprint(result),
        )

    def test_32_authorizations_closed(self):

        self.buy()
        self.execute()

        result = self.restart()

        for field in AUTHORIZATION_FIELDS:

            self.assertIs(
                result[field], False
            )

        for field in (
            "broker_connected",
            "external_orders_submitted",
            "production_data_accessed",
        ):

            self.assertIs(
                result[field], False
            )


if __name__ == "__main__":
    unittest.main()
