"""Synthetic execution adapter behavioral acceptance."""

from decimal import Decimal
import unittest

from app.research_execution_costs import (
    ExecutionCostConfig,
)

from app.research_paper_orders import (
    SyntheticOrderBook,
    AUTHORIZATION_FIELDS,
    _fingerprint,
)

from app.research_paper_execution import (
    SyntheticExecutionEngine,
)


T0 = "2027-01-04T14:30:00Z"
T1 = "2027-01-04T14:31:00Z"
T2 = "2027-01-04T14:32:00Z"
T3 = "2027-01-04T14:33:00Z"
T4 = "2027-01-04T14:34:00Z"


class PaperExecutionAcceptance(unittest.TestCase):

    def setUp(self):

        self.book = SyntheticOrderBook(
            fixture_mode=True
        )

        self.config = ExecutionCostConfig(
            buy_slippage_bps=10,
            sell_slippage_bps=10,
            commission_per_share="0.01",
        )

        self.engine = SyntheticExecutionEngine(
            order_book=self.book,
            cost_config=self.config,
            fixture_mode=True,
        )

    def create(
        self,
        order_id="O1",
        accept=True,
        **changes,
    ):

        values = {
            "order_id": order_id,
            "client_order_id": "C-" + order_id,
            "symbol": "FIXTURE",
            "side": "BUY",
            "quantity": 10,
            "order_type": "MARKET",
            "event_id": "CREATE-" + order_id,
            "timestamp": T0,
        }

        values.update(changes)

        self.book.create_order(**values)

        if accept:

            self.book.accept_order(
                order_id=order_id,
                event_id="ACCEPT-" + order_id,
                timestamp=T1,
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

        return self.engine.execute(**values)

    def second(self, **changes):

        values = {
            "observation_id": "OBS2",
            "timestamp": T3,
            "attempt_id": "ATT2",
            "fill_id": "FILL2",
            "event_id": "EXEC2",
        }

        values.update(changes)

        return self.execute(**values)

    def test_01_fixture_gate(self):

        with self.assertRaises(PermissionError):

            SyntheticExecutionEngine(
                order_book=self.book,
                cost_config=self.config,
            )

    def test_02_invalid_book(self):

        with self.assertRaises(TypeError):

            SyntheticExecutionEngine(
                order_book={},
                cost_config=self.config,
                fixture_mode=True,
            )

    def test_03_invalid_cost_config(self):

        with self.assertRaises(TypeError):

            SyntheticExecutionEngine(
                order_book=self.book,
                cost_config={},
                fixture_mode=True,
            )

    def test_04_market_buy_execution(self):

        self.create()

        result = self.execute()

        self.assertEqual(
            result["status"], "FILL_APPLIED"
        )

        self.assertEqual(
            result["execution_price"], "100.1"
        )

        self.assertEqual(
            result["order_status_after"], "FILLED"
        )

    def test_05_buy_cash_flow(self):

        self.create()

        result = self.execute()

        self.assertEqual(
            result["cash_flow"], "-1001.1"
        )

        self.assertEqual(
            result["commission"], "0.1"
        )

        self.assertEqual(
            result["slippage_cost"], "1"
        )

    def test_06_market_sell_execution(self):

        self.create(side="SELL")

        result = self.execute()

        self.assertEqual(
            result["execution_price"], "99.9"
        )

        self.assertEqual(
            result["cash_flow"], "998.9"
        )

    def test_07_partial_liquidity(self):

        self.create()

        result = self.execute(
            available_quantity=4
        )

        self.assertEqual(
            result["filled_quantity"], 4
        )

        self.assertEqual(
            result["order_status_after"],
            "PARTIALLY_FILLED",
        )

        self.assertEqual(
            self.book.get_order("O1")[
                "remaining_quantity"
            ],
            6,
        )

    def test_08_remaining_quantity_cap(self):

        self.create()

        result = self.execute(
            available_quantity=100
        )

        self.assertEqual(
            result["filled_quantity"], 10
        )

        self.assertEqual(
            result["remaining_observation_quantity"],
            90,
        )

    def test_09_multiple_partial_fills(self):

        self.create()

        self.execute(available_quantity=4)

        result = self.second(
            reference_price="110",
            available_quantity=6,
        )

        self.assertEqual(
            result["order_status_after"],
            "FILLED",
        )

        self.assertEqual(
            self.engine.snapshot()["fill_count"],
            2,
        )

    def test_10_zero_liquidity(self):

        self.create()

        before = self.book.snapshot()

        result = self.execute(
            available_quantity=0
        )

        self.assertEqual(
            result["status"], "NO_FILL"
        )

        self.assertEqual(
            before, self.book.snapshot()
        )

    def test_11_buy_limit_after_slippage(self):

        self.create(
            order_type="LIMIT",
            limit_price="100",
        )

        result = self.execute()

        self.assertEqual(
            result["reason"],
            "LIMIT_PRICE_NOT_EXECUTABLE",
        )

        self.assertEqual(
            self.book.get_order("O1")["status"],
            "ACCEPTED",
        )

    def test_12_buy_limit_executable(self):

        self.create(
            order_type="LIMIT",
            limit_price="100.1",
        )

        self.assertEqual(
            self.execute()["status"],
            "FILL_APPLIED",
        )

    def test_13_sell_limit_after_slippage(self):

        self.create(
            side="SELL",
            order_type="LIMIT",
            limit_price="100",
        )

        self.assertEqual(
            self.execute()["status"],
            "NO_FILL",
        )

    def test_14_sell_limit_executable(self):

        self.create(
            side="SELL",
            order_type="LIMIT",
            limit_price="99.9",
        )

        self.assertEqual(
            self.execute()["status"],
            "FILL_APPLIED",
        )

    def test_15_symbol_mismatch(self):

        self.create()

        with self.assertRaises(ValueError):

            self.execute(symbol="OTHER")

    def test_16_invalid_liquidity(self):

        self.create()

        for quantity in (-1, True, 1.5, "10"):

            with self.subTest(quantity=quantity):

                with self.assertRaises(ValueError):

                    self.execute(
                        available_quantity=quantity
                    )

    def test_17_invalid_reference_price(self):

        self.create()

        for price in (
            "0",
            "-1",
            "NaN",
            "Infinity",
            True,
        ):

            with self.subTest(price=price):

                with self.assertRaises(ValueError):

                    self.execute(
                        reference_price=price
                    )

    def test_18_order_not_accepted(self):

        self.create(accept=False)

        with self.assertRaises(ValueError):

            self.execute()

    def test_19_terminal_order_blocked(self):

        self.create()
        self.execute()

        with self.assertRaises(ValueError):

            self.second()

    def test_20_observation_before_acceptance(self):

        self.create()

        with self.assertRaises(ValueError):

            self.execute(timestamp=T0)

    def test_21_same_timestamp_blocked(self):

        self.create()

        with self.assertRaises(ValueError):

            self.execute(timestamp=T1)

    def test_22_duplicate_attempt(self):

        self.create()
        self.execute(available_quantity=4)

        with self.assertRaises(ValueError):

            self.second(attempt_id="ATT1")

    def test_23_shared_observation_liquidity(self):

        self.create(accept=False)
        self.create("O2", accept=False)

        for order_id in ("O1", "O2"):

            self.book.accept_order(
                order_id=order_id,
                event_id="ACCEPT-" + order_id,
                timestamp=T1,
            )

        self.execute(available_quantity=15)

        result = self.second(
            order_id="O2",
            observation_id="OBS1",
            timestamp=T2,
            available_quantity=15,
        )

        self.assertEqual(
            result["filled_quantity"], 5
        )

        self.assertEqual(
            result["remaining_observation_quantity"],
            0,
        )

    def test_24_conflicting_observation(self):

        self.create()

        self.execute(available_quantity=4)

        before = self.engine.snapshot()

        with self.assertRaises(ValueError):

            self.second(
                observation_id="OBS1",
                available_quantity=100,
            )

        self.assertEqual(
            before, self.engine.snapshot()
        )

    def test_25_failed_fill_preserves_state(self):

        self.create()
        self.execute(available_quantity=4)

        before = self.engine.snapshot()
        book_before = self.book.snapshot()

        with self.assertRaises(ValueError):

            self.second(fill_id="FILL1")

        self.assertEqual(
            before, self.engine.snapshot()
        )

        self.assertEqual(
            book_before, self.book.snapshot()
        )

    def test_26_fixed_fee_configuration_blocked(self):

        with self.assertRaises(ValueError):

            SyntheticExecutionEngine(
                order_book=self.book,
                cost_config=ExecutionCostConfig(
                    fixed_order_fee="1",
                ),
                fixture_mode=True,
            )

    def test_27_minimum_fee_configuration_blocked(self):

        with self.assertRaises(ValueError):

            SyntheticExecutionEngine(
                order_book=self.book,
                cost_config=ExecutionCostConfig(
                    minimum_order_fee="1",
                ),
                fixture_mode=True,
            )

    def test_28_total_cost_accounting(self):

        self.create()

        self.execute(available_quantity=4)

        self.second(
            available_quantity=6,
        )

        totals = self.engine.snapshot()["totals"]

        self.assertEqual(
            totals["reference_notional"], "1000"
        )

        self.assertEqual(
            totals["execution_notional"], "1001"
        )

        self.assertEqual(
            totals["commission"], "0.1"
        )

        self.assertEqual(
            totals["slippage_cost"], "1"
        )

        self.assertEqual(
            totals["total_execution_cost"], "1.1"
        )

        self.assertEqual(
            totals["cash_flow"], "-1001.1"
        )

    def test_29_order_fill_reconciliation(self):

        self.create()

        result = self.execute()

        order = self.book.get_order("O1")

        self.assertEqual(
            order["filled_notional"],
            result["execution_notional"],
        )

        self.assertEqual(
            order["total_fees"],
            result["commission"],
        )

        self.assertEqual(
            order["fills"][0]["fill_id"],
            result["fill_id"],
        )

    def test_30_snapshot_isolation(self):

        self.create()
        self.execute()

        result = self.engine.snapshot()

        result["attempts"].clear()
        result["observations"].clear()

        self.assertEqual(
            self.engine.snapshot()["fill_count"],
            1,
        )

    def test_31_fingerprint_integrity(self):

        self.create()
        self.execute()

        report = self.engine.snapshot()

        fingerprint = report.pop(
            "report_fingerprint"
        )

        self.assertEqual(
            fingerprint,
            _fingerprint(report),
        )

        attempt = report["attempts"][0]

        fingerprint = attempt.pop(
            "attempt_fingerprint"
        )

        self.assertEqual(
            fingerprint,
            _fingerprint(attempt),
        )

    def test_32_deterministic_execution(self):

        self.create()
        self.execute()

        first = self.engine.snapshot()

        self.setUp()
        self.create()
        self.execute()

        self.assertEqual(
            first, self.engine.snapshot()
        )

    def test_33_authorizations_closed(self):

        self.create()
        self.execute()

        report = self.engine.snapshot()

        for field in AUTHORIZATION_FIELDS:

            self.assertIs(
                report[field], False
            )

        for field in (
            "broker_connected",
            "external_orders_submitted",
            "production_data_accessed",
            "capital_protection_integrated",
            "portfolio_accounting_integrated",
        ):

            self.assertIs(
                report[field], False
            )

    def test_34_excess_precision_blocks_fill(self):

        self.create()

        before = self.book.snapshot()

        with self.assertRaises(ValueError):

            self.execute(
                reference_price="1.123456"
            )

        self.assertEqual(
            before, self.book.snapshot()
        )

    def test_35_commission_bps_reused(self):

        self.engine = SyntheticExecutionEngine(
            order_book=self.book,
            cost_config=ExecutionCostConfig(
                commission_bps=10,
            ),
            fixture_mode=True,
        )

        self.create()

        result = self.execute()

        self.assertEqual(
            result["commission"], "1"
        )

        self.assertEqual(
            result["cash_flow"], "-1001"
        )

    def test_36_no_fill_does_not_consume_liquidity(self):

        self.create(
            accept=False,
            order_type="LIMIT",
            limit_price="90",
        )

        self.create("O2", accept=False)

        for order_id in ("O1", "O2"):

            self.book.accept_order(
                order_id=order_id,
                event_id="ACCEPT-" + order_id,
                timestamp=T1,
            )

        first = self.execute()

        self.assertEqual(
            first["status"], "NO_FILL"
        )

        result = self.second(
            order_id="O2",
            observation_id="OBS1",
            timestamp=T2,
        )

        self.assertEqual(
            result["filled_quantity"], 10
        )


if __name__ == "__main__":
    unittest.main()
