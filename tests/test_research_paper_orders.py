"""Synthetic paper order lifecycle acceptance."""

from copy import deepcopy
from hashlib import sha256
import json
import unittest

from app.research_paper_orders import (
    SyntheticOrderBook,
    AUTHORIZATION_FIELDS,
)


T0 = "2027-01-04T14:30:00Z"
T1 = "2027-01-04T14:31:00Z"
T2 = "2027-01-04T14:32:00Z"
T3 = "2027-01-04T14:33:00Z"


class PaperOrderAcceptance(unittest.TestCase):

    def setUp(self):

        self.book = SyntheticOrderBook(
            fixture_mode=True
        )

    def create(self, **changes):

        values = {
            "order_id": "ORDER-1",
            "client_order_id": "CLIENT-1",
            "symbol": "FIXTURE",
            "side": "BUY",
            "quantity": 10,
            "order_type": "MARKET",
            "event_id": "EVENT-1",
            "timestamp": T0,
        }

        values.update(changes)

        return self.book.create_order(**values)

    def accept(self, **changes):

        values = {
            "order_id": "ORDER-1",
            "event_id": "EVENT-2",
            "timestamp": T1,
        }

        values.update(changes)

        return self.book.accept_order(**values)

    def fill(self, **changes):

        values = {
            "order_id": "ORDER-1",
            "fill_id": "FILL-1",
            "quantity": 10,
            "price": "20",
            "fee": "0.50",
            "event_id": "EVENT-3",
            "timestamp": T2,
        }

        values.update(changes)

        return self.book.apply_fill(**values)

    def cancel(self, **changes):

        values = {
            "order_id": "ORDER-1",
            "event_id": "EVENT-4",
            "timestamp": T3,
        }

        values.update(changes)

        return self.book.cancel_order(**values)

    def ready(self, **changes):

        self.create(**changes)
        self.accept()

    def test_01_fixture_gate(self):

        for value in (False, None, 1, "true"):

            with self.assertRaises(PermissionError):

                SyntheticOrderBook(
                    fixture_mode=value
                )

    def test_02_create_order(self):

        order = self.create()

        self.assertEqual(order["status"], "NEW")
        self.assertEqual(
            order["remaining_quantity"], 10
        )

    def test_03_accept_order(self):

        self.create()

        self.assertEqual(
            self.accept()["status"],
            "ACCEPTED",
        )

    def test_04_complete_fill(self):

        self.ready()

        order = self.fill()

        self.assertEqual(order["status"], "FILLED")
        self.assertEqual(
            order["remaining_quantity"], 0
        )
        self.assertEqual(
            order["filled_notional"], "200"
        )

    def test_05_partial_fill(self):

        self.ready()

        order = self.fill(quantity=4)

        self.assertEqual(
            order["status"],
            "PARTIALLY_FILLED",
        )
        self.assertEqual(
            order["remaining_quantity"], 6
        )

    def test_06_multiple_fills(self):

        self.ready()

        self.fill(
            quantity=4,
            price="20",
            fee="0.25",
        )

        order = self.fill(
            fill_id="FILL-2",
            event_id="EVENT-4",
            timestamp=T3,
            quantity=6,
            price="21",
            fee="0.35",
        )

        self.assertEqual(order["status"], "FILLED")
        self.assertEqual(
            order["filled_notional"], "206"
        )
        self.assertEqual(
            order["average_fill_price"], "20.6"
        )
        self.assertEqual(
            order["total_fees"], "0.6"
        )

    def test_07_cancel_active_order(self):

        self.ready()

        self.assertEqual(
            self.cancel()["status"],
            "CANCELED",
        )

    def test_08_cancel_partial_order(self):

        self.ready()
        self.fill(quantity=4)

        order = self.cancel()

        self.assertEqual(order["status"], "CANCELED")
        self.assertEqual(
            order["filled_quantity"], 4
        )
        self.assertEqual(
            order["remaining_quantity"], 6
        )

    def test_09_reject_new_order(self):

        self.create()

        order = self.book.reject_order(
            order_id="ORDER-1",
            event_id="EVENT-2",
            timestamp=T1,
            reason="FIXTURE_REJECTION",
        )

        self.assertEqual(order["status"], "REJECTED")
        self.assertEqual(
            order["terminal_reason"],
            "FIXTURE_REJECTION",
        )

    def test_10_duplicate_order_id(self):

        self.create()

        with self.assertRaises(ValueError):

            self.create(
                event_id="EVENT-NEW",
                client_order_id="CLIENT-NEW",
            )

    def test_11_duplicate_client_order_id(self):

        self.create()

        with self.assertRaises(ValueError):

            self.create(
                event_id="EVENT-NEW",
                order_id="ORDER-NEW",
            )

    def test_12_duplicate_event_id(self):

        self.create()

        with self.assertRaises(ValueError):

            self.accept(event_id="EVENT-1")

    def test_13_duplicate_fill_id(self):

        self.ready()
        self.fill(quantity=4)

        with self.assertRaises(ValueError):

            self.fill(
                quantity=2,
                event_id="EVENT-4",
                timestamp=T3,
            )

    def test_14_overfill_rejected(self):

        self.ready()

        with self.assertRaises(ValueError):

            self.fill(quantity=11)

    def test_15_fill_before_acceptance(self):

        self.create()

        with self.assertRaises(ValueError):

            self.fill()

    def test_16_fill_after_cancellation(self):

        self.ready()
        self.cancel()

        with self.assertRaises(ValueError):

            self.fill(
                timestamp=T3,
                event_id="EVENT-5",
            )

    def test_17_fill_after_completion(self):

        self.ready()
        self.fill()

        with self.assertRaises(ValueError):

            self.fill(
                timestamp=T3,
                event_id="EVENT-4",
                fill_id="FILL-2",
                quantity=1,
            )

    def test_18_reopen_rejected_order(self):

        self.create()

        self.book.reject_order(
            order_id="ORDER-1",
            event_id="EVENT-2",
            timestamp=T1,
            reason="REJECTED_FIXTURE",
        )

        with self.assertRaises(ValueError):

            self.accept(
                event_id="EVENT-3",
                timestamp=T2,
            )

    def test_19_invalid_quantity(self):

        for quantity in (0, -1, True, 1.5, "10"):

            with self.subTest(quantity=quantity):

                with self.assertRaises(ValueError):

                    self.create(quantity=quantity)

    def test_20_invalid_side(self):

        with self.assertRaises(ValueError):

            self.create(side="SHORT")

    def test_21_invalid_order_type(self):

        with self.assertRaises(ValueError):

            self.create(order_type="UNKNOWN")

    def test_22_missing_limit_price(self):

        with self.assertRaises(ValueError):

            self.create(order_type="LIMIT")

    def test_23_market_order_limit_rejected(self):

        with self.assertRaises(ValueError):

            self.create(limit_price="20")

    def test_24_buy_limit_enforcement(self):

        self.ready(
            order_type="LIMIT",
            limit_price="20",
        )

        with self.assertRaises(ValueError):

            self.fill(price="20.01")

        self.assertEqual(
            self.fill(price="19.99")["status"],
            "FILLED",
        )

    def test_25_sell_limit_enforcement(self):

        self.ready(
            side="SELL",
            order_type="LIMIT",
            limit_price="20",
        )

        with self.assertRaises(ValueError):

            self.fill(price="19.99")

        self.assertEqual(
            self.fill(price="20.01")["status"],
            "FILLED",
        )

    def test_26_invalid_fill_price(self):

        self.ready()

        for price in (
            "0",
            "-1",
            "NaN",
            "Infinity",
            True,
            20.0,
        ):

            with self.subTest(price=price):

                with self.assertRaises(ValueError):

                    self.fill(price=price)

    def test_27_negative_fee_rejected(self):

        self.ready()

        with self.assertRaises(ValueError):

            self.fill(fee="-0.01")

    def test_28_chronological_violation(self):

        self.ready()

        with self.assertRaises(ValueError):

            self.fill(timestamp=T0)

    def test_29_naive_timestamp_rejected(self):

        with self.assertRaises(ValueError):

            self.create(
                timestamp="2027-01-04T14:30:00"
            )

    def test_30_failed_event_preserves_state(self):

        self.ready()

        before = self.book.snapshot()

        with self.assertRaises(ValueError):

            self.fill(quantity=100)

        self.assertEqual(
            before,
            self.book.snapshot(),
        )

    def test_31_snapshot_isolation(self):

        self.ready()

        snapshot = self.book.snapshot()

        snapshot["orders"][0]["quantity"] = 999
        snapshot["events"].clear()

        self.assertEqual(
            self.book.get_order(
                "ORDER-1"
            )["quantity"],
            10,
        )

        self.assertEqual(
            self.book.snapshot()["event_count"],
            2,
        )

    def test_32_event_chain_integrity(self):

        self.ready()
        self.fill()

        events = self.book.snapshot()["events"]

        previous = None

        for index, event in enumerate(events, 1):

            self.assertEqual(
                event["sequence"], index
            )

            self.assertEqual(
                event["previous_fingerprint"],
                previous,
            )

            payload = deepcopy(event)

            fingerprint = payload.pop(
                "event_fingerprint"
            )

            expected = sha256(
                json.dumps(
                    payload,
                    sort_keys=True,
                    separators=(",", ":"),
                    ensure_ascii=True,
                    allow_nan=False,
                ).encode("utf-8")
            ).hexdigest()

            self.assertEqual(
                fingerprint,
                expected,
            )

            previous = fingerprint

    def test_33_deterministic_report(self):

        self.ready()
        self.fill()

        first = self.book.snapshot()

        self.book = SyntheticOrderBook(
            fixture_mode=True
        )

        self.ready()
        self.fill()

        self.assertEqual(
            first,
            self.book.snapshot(),
        )

    def test_34_authorizations_closed(self):

        self.ready()
        self.fill()

        result = self.book.snapshot()

        for field in AUTHORIZATION_FIELDS:

            self.assertIs(result[field], False)

        for field in (
            "broker_connected",
            "external_orders_submitted",
            "production_data_accessed",
            "capital_protection_integrated",
            "portfolio_accounting_integrated",
        ):

            self.assertIs(result[field], False)

    def test_35_report_fingerprint(self):

        self.ready()
        self.fill()

        result = self.book.snapshot()

        fingerprint = result.pop(
            "report_fingerprint"
        )

        expected = sha256(
            json.dumps(
                result,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=True,
                allow_nan=False,
            ).encode("utf-8")
        ).hexdigest()

        self.assertEqual(
            fingerprint,
            expected,
        )

    def test_36_multiple_order_isolation(self):

        self.ready()

        self.create(
            order_id="ORDER-2",
            client_order_id="CLIENT-2",
            symbol="FIXTURE2",
            event_id="EVENT-3",
            timestamp=T2,
        )

        self.fill(
            event_id="EVENT-4",
            timestamp=T3,
        )

        result = self.book.snapshot()

        self.assertEqual(result["order_count"], 2)
        self.assertEqual(
            result["terminal_order_count"], 1
        )

        self.assertEqual(
            self.book.get_order(
                "ORDER-2"
            )["status"],
            "NEW",
        )


if __name__ == "__main__":
    unittest.main()
