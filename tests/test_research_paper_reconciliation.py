"""Independent paper reconciliation acceptance."""

from copy import deepcopy
import unittest

from app.research_paper_orders import (
    AUTHORIZATION_FIELDS,
    _fingerprint,
)

from app.research_paper_reconciliation import (
    reconcile_paper_snapshot,
)

from tests.test_research_paper_capital import (
    PaperCapitalAcceptance as CapitalFixture,
)


def rehash(report):

    report.pop("report_fingerprint", None)

    report["report_fingerprint"] = (
        _fingerprint(report)
    )


class PaperReconciliationAcceptance(
    unittest.TestCase
):

    def setUp(self):

        self.fixture = CapitalFixture()
        self.fixture.setUp()

    def snapshot(self):

        return self.fixture.snapshot()

    def reconcile(self, snapshot=None):

        return reconcile_paper_snapshot(
            snapshot=(
                self.snapshot()
                if snapshot is None
                else snapshot
            ),
            fixture_mode=True,
        )

    def filled(self):

        self.fixture.buy()
        self.fixture.execute()

        return self.snapshot()

    def pending(self):

        self.fixture.buy()

        return self.snapshot()

    def test_01_fixture_gate(self):

        with self.assertRaises(PermissionError):

            reconcile_paper_snapshot(
                snapshot=self.snapshot()
            )

    def test_02_empty_account(self):

        result = self.reconcile()

        self.assertTrue(result["reconciled"])
        self.assertEqual(result["cash"], "7000")

    def test_03_pending_buy(self):

        result = self.reconcile(self.pending())

        self.assertEqual(
            result["reserved_cash"], "1001.1"
        )

    def test_04_completed_buy(self):

        result = self.reconcile(self.filled())

        self.assertEqual(result["fill_count"], 1)

        self.assertEqual(
            result["holdings"], {"FIXTURE": 10}
        )

    def test_05_partial_buy(self):

        self.fixture.buy()

        self.fixture.execute(
            available_quantity=4
        )

        result = self.reconcile()

        self.assertEqual(
            result["reserved_cash"], "600.66"
        )

        self.assertEqual(
            result["holdings"], {"FIXTURE": 4}
        )

    def test_06_cancelled_buy(self):

        self.fixture.buy()
        self.fixture.cancel()

        result = self.reconcile()

        self.assertEqual(
            result["reservation_count"], 0
        )

    def test_07_pending_sell(self):

        self.filled()
        self.fixture.sell(quantity=6)

        result = self.reconcile()

        self.assertEqual(
            result["reserved_shares"],
            {"FIXTURE": 6},
        )

    def test_08_partial_sell(self):

        self.filled()
        self.fixture.sell()

        self.fixture.execute(
            "S1",
            available_quantity=4,
            timestamp="2027-01-04T14:34:00Z",
        )

        result = self.reconcile()

        self.assertEqual(
            result["holdings"], {"FIXTURE": 6}
        )

        self.assertEqual(
            result["reserved_shares"],
            {"FIXTURE": 6},
        )

    def test_09_closed_position(self):

        self.filled()
        self.fixture.sell()

        self.fixture.execute(
            "S1",
            reference_price="110",
            timestamp="2027-01-04T14:34:00Z",
        )

        result = self.reconcile()

        self.assertEqual(result["holdings"], {})
        self.assertEqual(result["cash"], "7097.7")

    def test_10_no_fill(self):

        self.fixture.buy(
            order_type="LIMIT",
            limit_price="90",
        )

        self.fixture.execute()

        result = self.reconcile()

        self.assertEqual(result["fill_count"], 0)
        self.assertEqual(result["attempt_count"], 1)

    def test_11_controller_tampering(self):

        snapshot = self.pending()
        snapshot["available_cash"] = "9999"

        with self.assertRaises(ValueError):

            self.reconcile(snapshot)

    def test_12_nested_ledger_tampering(self):

        snapshot = self.filled()

        snapshot["ledger"]["cash"] = "9999"

        rehash(snapshot)

        with self.assertRaises(ValueError):

            self.reconcile(snapshot)

    def test_13_rehashed_cash_mismatch(self):

        snapshot = self.filled()

        snapshot["ledger"]["cash"] = "9999"

        rehash(snapshot["ledger"])
        rehash(snapshot)

        with self.assertRaisesRegex(
            ValueError, "Cash reconciliation"
        ):

            self.reconcile(snapshot)

    def test_14_rehashed_position_mismatch(self):

        snapshot = self.filled()

        snapshot["ledger"]["positions"][0][
            "quantity"
        ] = 11

        rehash(snapshot["ledger"])
        rehash(snapshot)

        with self.assertRaisesRegex(
            ValueError, "Position quantity"
        ):

            self.reconcile(snapshot)

    def test_15_rehashed_equity_mismatch(self):

        snapshot = self.filled()

        snapshot["ledger"]["equity"] = "9999"

        rehash(snapshot["ledger"])
        rehash(snapshot)

        with self.assertRaisesRegex(
            ValueError, "ledger replay"
        ):

            self.reconcile(snapshot)

    def test_16_missing_reservation(self):

        snapshot = self.pending()

        snapshot["reservations"] = []

        rehash(snapshot)

        with self.assertRaisesRegex(
            ValueError, "reservation coverage"
        ):

            self.reconcile(snapshot)

    def test_17_duplicate_reservation(self):

        snapshot = self.pending()

        snapshot["reservations"].append(
            deepcopy(snapshot["reservations"][0])
        )

        rehash(snapshot)

        with self.assertRaises(ValueError):

            self.reconcile(snapshot)

    def test_18_reservation_cash_mismatch(self):

        snapshot = self.pending()

        snapshot["reservations"][0][
            "reserved_cash"
        ] = "1"

        rehash(snapshot)

        with self.assertRaisesRegex(
            ValueError, "Cash reservation"
        ):

            self.reconcile(snapshot)

    def test_19_reservation_risk_mismatch(self):

        snapshot = self.pending()

        snapshot["reservations"][0][
            "reserved_risk"
        ] = "0"

        rehash(snapshot)

        with self.assertRaisesRegex(
            ValueError, "Risk reservation"
        ):

            self.reconcile(snapshot)

    def test_20_share_reservation_mismatch(self):

        self.filled()
        self.fixture.sell(quantity=6)

        snapshot = self.snapshot()

        snapshot["reservations"][0][
            "reserved_shares"
        ] = 1

        rehash(snapshot)

        with self.assertRaisesRegex(
            ValueError, "Share reservation"
        ):

            self.reconcile(snapshot)

    def test_21_aggregate_reservation_mismatch(self):

        snapshot = self.pending()

        snapshot["reserved_cash"] = "0"

        rehash(snapshot)

        with self.assertRaisesRegex(
            ValueError, "Aggregate reservation"
        ):

            self.reconcile(snapshot)

    def test_22_available_cash_mismatch(self):

        snapshot = self.pending()

        snapshot["available_cash"] = "7000"

        rehash(snapshot)

        with self.assertRaisesRegex(
            ValueError, "Available cash"
        ):

            self.reconcile(snapshot)

    def test_23_missing_order_metadata(self):

        snapshot = self.pending()

        snapshot["order_metadata"] = {}

        rehash(snapshot)

        with self.assertRaisesRegex(
            ValueError, "metadata coverage"
        ):

            self.reconcile(snapshot)

    def test_24_authorization_violation(self):

        snapshot = self.filled()

        snapshot[AUTHORIZATION_FIELDS[0]] = True

        rehash(snapshot)

        with self.assertRaises(ValueError):

            self.reconcile(snapshot)

    def test_25_source_unchanged(self):

        snapshot = self.filled()
        before = deepcopy(snapshot)

        self.reconcile(snapshot)

        self.assertEqual(snapshot, before)

    def test_26_deterministic_result(self):

        snapshot = self.filled()

        self.assertEqual(
            self.reconcile(snapshot),
            self.reconcile(snapshot),
        )

    def test_27_report_fingerprint(self):

        result = self.reconcile(self.filled())

        fingerprint = result.pop(
            "report_fingerprint"
        )

        self.assertEqual(
            fingerprint, _fingerprint(result)
        )

    def test_28_authorizations_closed(self):

        result = self.reconcile(self.filled())

        for field in AUTHORIZATION_FIELDS:

            self.assertIs(result[field], False)

        for field in (
            "broker_connected",
            "external_orders_submitted",
            "production_data_accessed",
        ):

            self.assertIs(result[field], False)


if __name__ == "__main__":
    unittest.main()
