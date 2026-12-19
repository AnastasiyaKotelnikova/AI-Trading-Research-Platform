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

    def reset(self, cash="7000", **changes):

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


if __name__ == "__main__":
    unittest.main()
