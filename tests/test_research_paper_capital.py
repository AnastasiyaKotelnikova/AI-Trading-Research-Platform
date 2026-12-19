"""Synthetic capital controller behavioral acceptance."""

from decimal import Decimal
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

from app.research_paper_capital import (
    SyntheticCapitalController,
)


T0 = "2027-01-04T14:30:00Z"
T1 = "2027-01-04T14:31:00Z"
T2 = "2027-01-04T14:32:00Z"
T3 = "2027-01-04T14:33:00Z"
T4 = "2027-01-04T14:34:00Z"


class PaperCapitalAcceptance(unittest.TestCase):

    def setUp(self):

        self.reset()

    def reset(
        self,
        cash="7000",
        *,
        max_exposure_amount=None,
        **changes,
    ):

        values = {
            "max_positions": 5,
            "max_position_pct": 100,
            "max_trade_risk_pct": 100,
            "max_portfolio_risk_pct": 100,
            "max_exposure_pct": 100,
            "max_sector_pct": 100,
        }

        values.update(changes)

        self.limits = CapitalProtectionLimits(
            **values
        )

        self.config = ExecutionCostConfig(
            buy_slippage_bps=10,
            sell_slippage_bps=10,
            commission_per_share="0.01",
        )

        self.controller = SyntheticCapitalController(
            initial_cash=cash,
            limits=self.limits,
            cost_config=self.config,
            as_of=T0,
            fixture_mode=True,
            max_exposure_amount=max_exposure_amount,
        )

    def buy(self, order_id="O1", **changes):

        values = {
            "order_id": order_id,
            "client_order_id": "C-" + order_id,
            "symbol": "FIXTURE",
            "side": "BUY",
            "quantity": 10,
            "order_type": "MARKET",
            "event_id": "CREATE-" + order_id,
            "acceptance_event_id":
                "ACCEPT-" + order_id,
            "timestamp": T1,
            "approved": True,
            "sector": "TECH",
            "entry_ceiling": "100",
            "stop": "95",
        }

        values.update(changes)

        return self.controller.submit_order(
            **values
        )

    def sell(self, order_id="S1", **changes):

        values = {
            "order_id": order_id,
            "client_order_id": "C-" + order_id,
            "symbol": "FIXTURE",
            "side": "SELL",
            "quantity": 10,
            "order_type": "MARKET",
            "event_id": "CREATE-" + order_id,
            "acceptance_event_id":
                "ACCEPT-" + order_id,
            "timestamp": T3,
            "approved": True,
        }

        values.update(changes)

        return self.controller.submit_order(
            **values
        )

    def execute(self, order_id="O1", **changes):

        values = {
            "order_id": order_id,
            "observation_id": "OBS-" + order_id,
            "symbol": "FIXTURE",
            "reference_price": "100",
            "available_quantity": 10,
            "timestamp": T2,
            "attempt_id": "ATT-" + order_id,
            "fill_id": "FILL-" + order_id,
            "event_id": "EXEC-" + order_id,
        }

        values.update(changes)

        return self.controller.execute(**values)

    def snapshot(self):

        return self.controller.snapshot()

    def cancel(self, order_id="O1", **changes):

        values = {
            "order_id": order_id,
            "event_id": "CANCEL-" + order_id,
            "timestamp": T3,
        }

        values.update(changes)

        return self.controller.cancel_order(
            **values
        )

    def test_01_fixture_gate(self):

        with self.assertRaises(PermissionError):

            SyntheticCapitalController(
                initial_cash="7000",
                limits=self.limits,
                cost_config=self.config,
                as_of=T0,
            )

    def test_02_initial_account(self):

        result = self.snapshot()

        self.assertEqual(
            result["available_cash"], "7000"
        )

        self.assertEqual(
            result["reserved_cash"], "0"
        )

    def test_03_buy_reservation(self):

        self.buy()

        result = self.snapshot()

        self.assertEqual(
            result["reserved_cash"], "1001.1"
        )

        self.assertEqual(
            result["available_cash"], "5998.9"
        )

    def test_04_insufficient_cash(self):

        self.reset(cash="1000")

        with self.assertRaises(ValueError):

            self.buy()

    def test_05_outstanding_cash_protected(self):

        self.buy(quantity=40)

        with self.assertRaises(ValueError):

            self.buy(
                "O2",
                symbol="OTHER",
                quantity=35,
            )

    def test_06_duplicate_pending_symbol(self):

        self.buy()

        with self.assertRaises(ValueError):

            self.buy("O2")

    def test_07_unapproved_candidate(self):

        with self.assertRaises(PermissionError):

            self.buy(approved=False)

    def test_08_invalid_stop(self):

        with self.assertRaises(ValueError):

            self.buy(stop="100")

    def test_09_individual_position_limit(self):

        self.reset(max_position_pct=10)

        with self.assertRaises(ValueError):

            self.buy()

    def test_10_sector_limit(self):

        self.reset(max_sector_pct=20)

        self.buy()

        with self.assertRaises(ValueError):

            self.buy("O2", symbol="OTHER")

    def test_11_portfolio_exposure_limit(self):

        self.reset(max_exposure_pct=20)

        self.buy()

        with self.assertRaises(ValueError):

            self.buy(
                "O2",
                symbol="OTHER",
                sector="ENERGY",
            )

    def test_12_position_count_limit(self):

        self.reset(max_positions=1)

        self.buy()

        with self.assertRaises(ValueError):

            self.buy("O2", symbol="OTHER")

    def test_13_individual_risk_limit(self):

        self.reset(max_trade_risk_pct=0.5)

        with self.assertRaises(ValueError):

            self.buy()

    def test_14_aggregate_risk_limit(self):

        self.reset(
            max_portfolio_risk_pct=1
        )

        self.buy()

        with self.assertRaises(ValueError):

            self.buy("O2", symbol="OTHER")

    def test_15_requested_allocation_limit(self):

        with self.assertRaises(ValueError):

            self.buy(
                requested_allocation_pct="5"
            )

    def test_16_complete_fill(self):

        self.buy()

        result = self.execute()

        self.assertEqual(
            result["status"], "FILL_APPLIED"
        )

        snapshot = self.snapshot()

        self.assertEqual(
            snapshot["reserved_cash"], "0"
        )

        self.assertEqual(
            snapshot["ledger"]["cash"], "5998.9"
        )

    def test_17_partial_fill_reservation(self):

        self.buy()

        self.execute(available_quantity=4)

        result = self.snapshot()

        self.assertEqual(
            result["reserved_cash"], "600.66"
        )

        self.assertEqual(
            result["available_cash"], "5998.9"
        )

    def test_18_cancel_releases_cash(self):

        self.buy()

        self.cancel()

        self.assertEqual(
            self.snapshot()["available_cash"],
            "7000",
        )

    def test_19_partial_cancel_releases_cash(self):

        self.buy()

        self.execute(available_quantity=4)

        self.cancel()

        result = self.snapshot()

        self.assertEqual(
            result["reserved_cash"], "0"
        )

        self.assertEqual(
            result["available_cash"], "6599.56"
        )

    def test_20_price_ceiling(self):

        self.buy()

        before = self.snapshot()

        with self.assertRaisesRegex(
            ValueError,
            "RESERVATION_PRICE_CEILING_EXCEEDED",
        ):

            self.execute(
                reference_price="101"
            )

        self.assertEqual(
            before, self.snapshot()
        )

    def test_21_limit_above_ceiling(self):

        with self.assertRaises(ValueError):

            self.buy(
                order_type="LIMIT",
                limit_price="101",
            )

    def test_22_no_fill_preserves_reservation(self):

        self.buy(
            order_type="LIMIT",
            limit_price="90",
        )

        result = self.execute()

        self.assertEqual(
            result["status"], "NO_FILL"
        )

        self.assertEqual(
            self.snapshot()["reserved_cash"],
            "1001.1",
        )

    def test_23_unowned_sell_blocked(self):

        before = self.snapshot()

        with self.assertRaises(ValueError):

            self.sell()

        self.assertEqual(
            before, self.snapshot()
        )

    def test_24_sell_share_reservation(self):

        self.buy()
        self.execute()
        self.sell(quantity=6)

        result = self.snapshot()

        self.assertEqual(
            result["reservations"][0][
                "reserved_shares"
            ],
            6,
        )

    def test_25_double_sell_blocked(self):

        self.buy()
        self.execute()
        self.sell(quantity=6)

        with self.assertRaises(ValueError):

            self.sell("S2", quantity=5)

    def test_26_sell_cancel_releases_shares(self):

        self.buy()
        self.execute()
        self.sell()

        self.cancel(
            "S1",
            timestamp=T4,
        )

        self.sell(
            "S2",
            timestamp=T4,
        )

        self.assertEqual(
            self.snapshot()["reservations"][0][
                "reserved_shares"
            ],
            10,
        )

    def test_27_sell_execution(self):

        self.buy()
        self.execute()
        self.sell()

        self.execute(
            "S1",
            reference_price="110",
            timestamp=T4,
        )

        result = self.snapshot()

        self.assertEqual(
            result["ledger"]["cash"], "7097.7"
        )

        self.assertEqual(
            result["ledger"]["open_position_count"],
            0,
        )

    def test_28_partial_sell_reservation(self):

        self.buy()
        self.execute()
        self.sell()

        self.execute(
            "S1",
            available_quantity=4,
            timestamp=T4,
        )

        result = self.snapshot()

        self.assertEqual(
            result["reservations"][0][
                "reserved_shares"
            ],
            6,
        )

        self.assertEqual(
            result["ledger"]["positions"][0][
                "quantity"
            ],
            6,
        )

    def test_29_duplicate_open_position(self):

        self.buy()
        self.execute()

        with self.assertRaises(ValueError):

            self.buy("O2", timestamp=T3)

    def test_30_rejected_order_preserves_state(self):

        self.buy()

        before = self.snapshot()

        with self.assertRaises(ValueError):

            self.buy(
                "O2",
                symbol="OTHER",
                quantity=10000,
            )

        self.assertEqual(
            before, self.snapshot()
        )

    def test_31_failed_execution_preserves_state(self):

        self.buy()

        before = self.snapshot()

        with self.assertRaises(ValueError):

            self.execute(symbol="OTHER")

        self.assertEqual(
            before, self.snapshot()
        )

    def test_32_chronology(self):

        self.buy()

        with self.assertRaises(ValueError):

            self.cancel(timestamp=T0)

    def test_33_snapshot_isolation(self):

        self.buy()

        result = self.snapshot()

        result["reservations"].clear()

        self.assertEqual(
            self.snapshot()["reserved_cash"],
            "1001.1",
        )

    def test_34_fingerprint(self):

        self.buy()
        self.execute()

        result = self.snapshot()

        fingerprint = result.pop(
            "report_fingerprint"
        )

        self.assertEqual(
            fingerprint,
            _fingerprint(result),
        )

    def test_35_authorizations_closed(self):

        self.buy()
        self.execute()

        result = self.snapshot()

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

    def test_36_deterministic_reproduction(self):

        self.buy()
        self.execute()

        first = self.snapshot()

        self.reset()

        self.buy()
        self.execute()

        self.assertEqual(
            first, self.snapshot()
        )


    def test_37_emergency_halt_blocks_submission(self):
        self.controller.halt_new_exposure(
            timestamp=T1,
            reason="OWNER_STOP",
        )

        before = self.snapshot()

        with self.assertRaisesRegex(
            PermissionError, "EMERGENCY_HALT"
        ):
            self.buy()

        self.assertEqual(before, self.snapshot())

    def test_38_halt_blocks_pending_buy_fill(self):
        self.buy()

        self.controller.halt_new_exposure(
            timestamp=T1,
            reason="OWNER_STOP",
        )

        before = self.snapshot()

        with self.assertRaisesRegex(
            PermissionError, "EMERGENCY_HALT"
        ):
            self.execute()

        self.assertEqual(before, self.snapshot())

    def test_39_cancel_available_during_halt(self):
        self.buy()
        self.execute(available_quantity=4)

        self.controller.halt_new_exposure(
            timestamp=T2,
            reason="OWNER_STOP",
        )

        self.cancel()

        result = self.snapshot()

        self.assertEqual(result["reserved_cash"], "0")
        self.assertTrue(
            result["safety"]["new_exposure_blocked"]
        )

    def test_40_existing_position_exit_during_halt(self):
        self.buy()
        self.execute()

        self.controller.halt_new_exposure(
            timestamp=T2,
            reason="OWNER_STOP",
        )

        self.sell()

        self.execute(
            "S1",
            timestamp=T4,
            reference_price="100",
        )

        self.assertEqual(
            self.snapshot()["ledger"]["open_position_count"],
            0,
        )

    def test_41_halt_is_one_way_and_idempotent(self):
        first = self.controller.halt_new_exposure(
            timestamp=T1,
            reason="OWNER_STOP",
        )

        second = self.controller.halt_new_exposure(
            timestamp=T2,
            reason="SECOND_REQUEST",
        )

        self.assertEqual(first, second)

        self.assertTrue(
            self.snapshot()["safety"]["new_exposure_blocked"]
        )

    def test_42_hard_dollar_cap(self):
        self.reset(max_exposure_amount="900")

        before = self.snapshot()

        with self.assertRaisesRegex(
            ValueError,
            "HARD_EXPOSURE_LIMIT_EXCEEDED",
        ):
            self.buy(quantity=10)

        self.assertEqual(before, self.snapshot())

        self.buy(quantity=9)
        self.execute(available_quantity=9)

    def test_43_hard_cap_includes_pending_orders(self):
        self.reset(max_exposure_amount="1500")

        self.buy(quantity=10)

        before = self.snapshot()

        with self.assertRaisesRegex(
            ValueError,
            "HARD_EXPOSURE_LIMIT_EXCEEDED",
        ):
            self.buy(
                "O2",
                symbol="OTHER",
                quantity=6,
            )

        self.assertEqual(before, self.snapshot())

    def test_44_external_limit_mutation_isolated(self):
        self.reset(max_position_pct=10)

        object.__setattr__(
            self.limits,
            "max_position_pct",
            Decimal("100"),
        )

        before = self.snapshot()

        with self.assertRaises(ValueError):
            self.buy()

        self.assertEqual(before, self.snapshot())

    def test_45_policy_tampering_blocks_execution(self):
        self.buy()

        self.controller._max_exposure_amount = "999999"

        before = self.snapshot()

        with self.assertRaisesRegex(
            PermissionError,
            "CAPITAL_POLICY_INTEGRITY_FAILURE",
        ):
            self.execute()

        self.assertEqual(before, self.snapshot())

    def test_46_missing_safety_state_fails_closed(self):
        del self.controller._entry_halted

        with self.assertRaisesRegex(
            PermissionError,
            "INVALID_HALT_STATE",
        ):
            self.buy()


    def test_47_halted_snapshot_reconciliation(self):
        from app.research_paper_reconciliation import (
            reconcile_paper_snapshot,
        )

        self.buy()
        self.execute(available_quantity=4)

        self.controller.halt_new_exposure(
            timestamp=T2,
            reason="OWNER_STOP",
        )

        snapshot = self.snapshot()

        report = reconcile_paper_snapshot(
            snapshot=snapshot,
            fixture_mode=True,
        )

        self.assertIs(report["reconciled"], True)
        self.assertEqual(report["holdings"], {"FIXTURE": 4})

        self.assertEqual(
            report["source_controller_fingerprint"],
            snapshot["report_fingerprint"],
        )

        self.cancel()
        self.sell(quantity=4)

        self.execute(
            "S1",
            timestamp=T4,
            reference_price="100",
        )

        report = reconcile_paper_snapshot(
            snapshot=self.snapshot(),
            fixture_mode=True,
        )

        self.assertIs(report["reconciled"], True)
        self.assertEqual(report["open_position_count"], 0)


    def _open_journal_controller(self, head, *, cash="7000", as_of=T0):
        return SyntheticCapitalController(
            initial_cash=cash, limits=self.limits,
            cost_config=self.config, as_of=as_of, fixture_mode=True,
            safety_journal_path=self.journal_path,
            expected_safety_head=head,
        )

    def _start_journal(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from app.research_paper_capital import initialize_safety_journal

        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.journal_path = Path(directory.name) / "test.safety.synthetic.sqlite3"
        self.journal_policy = self.snapshot()["safety"]["policy_fingerprint"]
        self.genesis_head = initialize_safety_journal(
            path=self.journal_path, policy_fingerprint=self.journal_policy,
            as_of=T0, fixture_mode=True,
        )
        self.controller = self._open_journal_controller(self.genesis_head)

    def test_48_journal_halt_survives_restart(self):
        self._start_journal()
        self.controller.halt_new_exposure(timestamp=T1, reason="OWNER_STOP")
        head = self.snapshot()["safety"]["journal_head"]
        self.assertNotEqual(self.genesis_head, head)
        self.controller = self._open_journal_controller(head, as_of=T2)
        self.assertEqual(
            self.snapshot()["safety"]["block_reason"],
            "PERSISTENT_EMERGENCY_HALT",
        )
        with self.assertRaisesRegex(PermissionError, "PERSISTENT_EMERGENCY_HALT"):
            self.buy(timestamp=T3)

    def test_49_restart_with_prior_accepted_order_blocks_entries(self):
        self._start_journal()
        self.buy()
        head = self.snapshot()["safety"]["journal_head"]
        self.controller = self._open_journal_controller(head, as_of=T2)
        self.assertTrue(self.snapshot()["safety"]["restart_requires_reconciliation"])
        with self.assertRaisesRegex(PermissionError, "RESTART_RECONCILIATION_REQUIRED"):
            self.buy(timestamp=T3)

    def test_50_stale_anchor_and_concurrent_writer_rejected(self):
        self._start_journal()
        concurrent = self._open_journal_controller(self.genesis_head)
        self.buy()
        with self.assertRaisesRegex(PermissionError, "SAFETY_JOURNAL_INVALID"):
            self._open_journal_controller(self.genesis_head)
        active = self.controller
        self.controller = concurrent
        before = self.snapshot()["order_book"]
        with self.assertRaisesRegex(PermissionError, "SAFETY_JOURNAL_INVALID"):
            self.buy()
        self.assertEqual(before, self.snapshot()["order_book"])
        self.controller = active

    def test_51_tamper_blocks_new_entries(self):
        import sqlite3
        from contextlib import closing

        self._start_journal()
        with closing(sqlite3.connect(self.journal_path)) as connection:
            with connection:
                connection.execute(
                    "UPDATE safety_events SET record = '{}' WHERE sequence = 0"
                )
        with self.assertRaisesRegex(PermissionError, "SAFETY_JOURNAL_INVALID"):
            self.buy()

    def test_52_missing_journal_blocks_entries(self):
        self._start_journal()
        self.journal_path.unlink()
        with self.assertRaisesRegex(PermissionError, "SAFETY_JOURNAL_INVALID"):
            self.buy()

    def test_53_journal_policy_and_exclusive_creation(self):
        from app.research_paper_capital import initialize_safety_journal

        self._start_journal()
        with self.assertRaisesRegex(PermissionError, "SAFETY_JOURNAL_INVALID"):
            self._open_journal_controller(self.genesis_head, cash="8000")
        with self.assertRaises(FileExistsError):
            initialize_safety_journal(
                path=self.journal_path, policy_fingerprint=self.journal_policy,
                as_of=T0, fixture_mode=True,
            )
        self.assertEqual(self.snapshot()["safety"]["journal_head"], self.genesis_head)

    def test_54_halt_cancel_and_exit_are_journaled(self):
        from app.research_paper_reconciliation import reconcile_paper_snapshot
        import json
        import sqlite3
        from contextlib import closing

        self._start_journal()
        self.buy()
        self.execute(available_quantity=4)
        self.controller.halt_new_exposure(timestamp=T2, reason="OWNER_STOP")
        self.cancel()
        self.sell(quantity=4)
        self.execute("S1", timestamp=T4)
        snapshot = self.snapshot()
        self.assertTrue(snapshot["safety"]["new_exposure_blocked"])
        result = reconcile_paper_snapshot(snapshot=snapshot, fixture_mode=True)
        self.assertEqual(result["open_position_count"], 0)
        with closing(sqlite3.connect(self.journal_path)) as connection:
            rows = connection.execute(
                "SELECT record, digest FROM safety_events ORDER BY sequence"
            ).fetchall()
        self.assertEqual(
            [json.loads(record)["kind"] for record, _ in rows],
            ["GENESIS", "SUBMIT", "EXECUTE", "HALT", "CANCEL", "SUBMIT", "EXECUTE"],
        )
        self.assertEqual(rows[-1][1], snapshot["safety"]["journal_head"])
        for field in AUTHORIZATION_FIELDS:
            self.assertIs(snapshot[field], False)

    def test_55_failed_halt_persistence_latches_current_instance(self):
        self._start_journal()
        self.journal_path.unlink()
        import sqlite3
        with self.assertRaises(sqlite3.Error):
            self.controller.halt_new_exposure(timestamp=T1, reason="OWNER_STOP")
        self.assertTrue(self.snapshot()["safety"]["halt_persistence_failed"])
        with self.assertRaisesRegex(PermissionError, "SAFETY_HALT_PERSISTENCE_FAILED"):
            self.controller.halt_new_exposure(timestamp=T2, reason="OWNER_STOP")
        with self.assertRaisesRegex(PermissionError, "EMERGENCY_HALT"):
            self.buy(timestamp=T2)

    def test_56_lifecycle_suspension_binds_to_persistent_halt(self):
        from app.research_model_retraining_policy import assess_model_lifecycle

        self._start_journal()
        report = assess_model_lifecycle(
            policy=None, expected_policy_fingerprint=None,
            artifacts={}, health_reports={}, as_of=T1, fixture_mode=True,
        )
        self.assertEqual(report["decision"], "SUSPEND_NEW_EXPOSURE")
        self.controller.apply_model_lifecycle_report(
            report=report, expected_report_fingerprint=report["report_fingerprint"],
            timestamp=T1,
        )
        snapshot = self.snapshot()
        self.assertEqual(snapshot["safety"]["halt_event"]["reason"],
                         "MODEL_LIFECYCLE_SUSPENDED")
        self.assertEqual(snapshot["safety"]["halt_event"]["evidence_fingerprint"],
                         report["report_fingerprint"])
        self.controller = self._open_journal_controller(
            snapshot["safety"]["journal_head"], as_of=T2,
        )
        with self.assertRaisesRegex(PermissionError, "PERSISTENT_EMERGENCY_HALT"):
            self.buy(timestamp=T3)

    def test_57_invalid_lifecycle_report_halts(self):
        self._start_journal()
        self.controller.apply_model_lifecycle_report(
            report={}, expected_report_fingerprint="0" * 64, timestamp=T1,
        )
        self.assertEqual(self.snapshot()["safety"]["halt_event"]["reason"],
                         "MODEL_LIFECYCLE_EVIDENCE_INVALID")

    def test_58_rollback_review_never_resumes_exposure(self):
        from app.research_model_retraining_policy import (
            AUTHORIZATION_FIELDS as MODEL_FLAGS,
            _fingerprint as model_fingerprint,
        )

        self._start_journal()
        report = dict.fromkeys(MODEL_FLAGS, False)
        report.update(
            status="SYNTHETIC_MODEL_LIFECYCLE_COMPLETE", as_of=T1,
            fixture_mode=True, research_only=True,
            model_loaded=False, registry_modified=False, champion_replaced=False,
            rollback_executed=False, independent_authority_verified=False,
            decision="SELECT_ROLLBACK_FOR_SYNTHETIC_REVIEW",
            active_model_id="model_v33", selected_model_id="model_v32",
            synthetic_new_exposure_blocked=False,
        )
        report["report_fingerprint"] = model_fingerprint(report)
        self.controller.apply_model_lifecycle_report(
            report=report, expected_report_fingerprint=report["report_fingerprint"],
            timestamp=T1,
        )
        self.assertEqual(self.snapshot()["safety"]["halt_event"]["reason"],
                         "MODEL_ROLLBACK_REVIEW_REQUIRED")
        report.pop("report_fingerprint")
        report.update(decision="KEEP_ACTIVE_FOR_SYNTHETIC_REVIEW",
                      selected_model_id="model_v33", as_of=T2)
        report["report_fingerprint"] = model_fingerprint(report)
        self.assertIsNone(self.controller.apply_model_lifecycle_report(
            report=report, expected_report_fingerprint=report["report_fingerprint"],
            timestamp=T2,
        ))
        with self.assertRaisesRegex(PermissionError, "EMERGENCY_HALT"):
            self.buy(timestamp=T3)

if __name__ == "__main__":
    unittest.main()
