"""Behavioral acceptance for synthetic portfolio accounting."""

from copy import deepcopy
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

from app.research_paper_ledger import (
    build_paper_ledger,
)


T9 = "2027-01-04T15:00:00Z"


def rehash(record, field):

    record.pop(field, None)

    record[field] = _fingerprint(record)


class PaperLedgerAcceptance(unittest.TestCase):

    def setUp(self):

        self.book = SyntheticOrderBook(
            fixture_mode=True
        )

        self.engine = SyntheticExecutionEngine(
            order_book=self.book,
            cost_config=ExecutionCostConfig(
                buy_slippage_bps=10,
                sell_slippage_bps=10,
                commission_per_share="0.01",
            ),
            fixture_mode=True,
        )

        self.sequence = 0

    def trade(
        self,
        side="BUY",
        quantity=10,
        price="100",
        symbol="FIXTURE",
        order_type="MARKET",
        limit_price=None,
    ):

        self.sequence += 1

        n = self.sequence
        base = 30 + (n - 1) * 3

        order_id = f"O{n}"

        def timestamp(offset):

            return (
                f"2027-01-04T14:"
                f"{base + offset:02d}:00Z"
            )

        arguments = {
            "order_id": order_id,
            "client_order_id": f"C{n}",
            "symbol": symbol,
            "side": side,
            "quantity": quantity,
            "order_type": order_type,
            "event_id": f"CREATE{n}",
            "timestamp": timestamp(0),
        }

        if limit_price is not None:

            arguments["limit_price"] = limit_price

        self.book.create_order(**arguments)

        self.book.accept_order(
            order_id=order_id,
            event_id=f"ACCEPT{n}",
            timestamp=timestamp(1),
        )

        return self.engine.execute(
            order_id=order_id,
            observation_id=f"OBS{n}",
            symbol=symbol,
            reference_price=price,
            available_quantity=quantity,
            timestamp=timestamp(2),
            attempt_id=f"ATT{n}",
            fill_id=f"FILL{n}",
            event_id=f"EXEC{n}",
        )

    def mark(self, price="110"):

        return {
            "price": price,
            "timestamp": T9,
        }

    def assess(self, **changes):

        arguments = {
            "execution_report":
                self.engine.snapshot(),
            "initial_cash": "7000",
            "marks": {
                "FIXTURE": self.mark()
            },
            "as_of": T9,
            "fixture_mode": True,
        }

        arguments.update(changes)

        return build_paper_ledger(**arguments)

    def test_01_fixture_gate(self):

        with self.assertRaises(PermissionError):

            self.assess(fixture_mode=False)

    def test_02_empty_portfolio(self):

        result = self.assess(marks={})

        self.assertEqual(result["cash"], "7000")
        self.assertEqual(result["equity"], "7000")
        self.assertEqual(result["transaction_count"], 0)

    def test_03_buy_cash_accounting(self):

        self.trade()

        self.assertEqual(
            self.assess()["cash"],
            "5998.9",
        )

    def test_04_position_quantity(self):

        self.trade()

        self.assertEqual(
            self.assess()["positions"][0]["quantity"],
            10,
        )

    def test_05_cost_basis_includes_fees(self):

        self.trade()

        result = self.assess()

        self.assertEqual(
            result["active_cost_basis"],
            "1001.1",
        )

        self.assertEqual(
            result["positions"][0]["average_cost"],
            "100.11",
        )

    def test_06_market_value(self):

        self.trade()

        self.assertEqual(
            self.assess()["market_value"],
            "1100",
        )

    def test_07_unrealized_profit(self):

        self.trade()

        self.assertEqual(
            self.assess()["unrealized_pnl"],
            "98.9",
        )

    def test_08_unrealized_loss(self):

        self.trade()

        result = self.assess(
            marks={"FIXTURE": self.mark("90")}
        )

        self.assertEqual(
            result["unrealized_pnl"],
            "-101.1",
        )

    def test_09_portfolio_equity(self):

        self.trade()

        self.assertEqual(
            self.assess()["equity"],
            "7098.9",
        )

    def test_10_insufficient_cash(self):

        self.trade()

        with self.assertRaisesRegex(
            ValueError, "INSUFFICIENT_CASH"
        ):

            self.assess(initial_cash="1000")

    def test_11_exact_cash_boundary(self):

        self.trade()

        result = self.assess(
            initial_cash="1001.1"
        )

        self.assertEqual(result["cash"], "0")

    def test_12_unowned_sale_blocked(self):

        self.trade(side="SELL")

        with self.assertRaisesRegex(
            ValueError,
            "INSUFFICIENT_OWNED_SHARES",
        ):

            self.assess(marks={})

    def test_13_oversell_blocked(self):

        self.trade()

        self.trade(
            side="SELL",
            quantity=11,
        )

        with self.assertRaisesRegex(
            ValueError,
            "INSUFFICIENT_OWNED_SHARES",
        ):

            self.assess()

    def test_14_partial_sale(self):

        self.trade()

        self.trade(
            side="SELL",
            quantity=4,
            price="110",
        )

        result = self.assess()

        self.assertEqual(
            result["positions"][0]["quantity"],
            6,
        )

        self.assertEqual(
            result["active_cost_basis"],
            "600.66",
        )

    def test_15_partial_realized_profit(self):

        self.trade()

        self.trade(
            side="SELL",
            quantity=4,
            price="110",
        )

        self.assertEqual(
            self.assess()["realized_pnl"],
            "39.08",
        )

    def test_16_full_position_close(self):

        self.trade()

        self.trade(
            side="SELL",
            price="110",
        )

        result = self.assess(marks={})

        self.assertEqual(
            result["open_position_count"], 0
        )

        self.assertEqual(
            result["active_cost_basis"], "0"
        )

        self.assertEqual(
            result["realized_pnl"], "97.7"
        )

        self.assertEqual(
            result["equity"], "7097.7"
        )

    def test_17_realized_loss(self):

        self.trade()

        self.trade(
            side="SELL",
            price="90",
        )

        self.assertEqual(
            self.assess(marks={})["realized_pnl"],
            "-102.1",
        )

    def test_18_weighted_average_cost(self):

        self.trade()

        self.trade(price="120")

        result = self.assess()

        self.assertEqual(
            result["positions"][0]["quantity"],
            20,
        )

        self.assertEqual(
            result["positions"][0]["average_cost"],
            "110.12",
        )

    def test_19_multiple_symbols(self):

        self.trade()

        self.trade(
            symbol="FIXTURE2",
            price="50",
        )

        result = self.assess(
            marks={
                "FIXTURE": self.mark(),
                "FIXTURE2": self.mark("55"),
            }
        )

        self.assertEqual(
            result["open_position_count"], 2
        )

        self.assertEqual(
            result["market_value"], "1650"
        )

    def test_20_reopen_closed_position(self):

        self.trade()
        self.trade(side="SELL", price="110")
        self.trade(price="120")

        result = self.assess()

        self.assertEqual(
            result["active_cost_basis"],
            "1201.3",
        )

        self.assertEqual(
            result["realized_pnl"],
            "97.7",
        )

    def test_21_missing_mark(self):

        self.trade()

        with self.assertRaises(ValueError):

            self.assess(marks={})

    def test_22_extra_mark(self):

        self.trade()

        with self.assertRaises(ValueError):

            self.assess(
                marks={
                    "FIXTURE": self.mark(),
                    "OTHER": self.mark(),
                }
            )

    def test_23_stale_mark(self):

        self.trade()

        mark = self.mark()
        mark["timestamp"] = (
            "2027-01-04T14:59:00Z"
        )

        with self.assertRaises(ValueError):

            self.assess(
                marks={"FIXTURE": mark}
            )

    def test_24_future_execution_blocked(self):

        self.trade()

        with self.assertRaises(ValueError):

            self.assess(
                as_of="2027-01-04T14:31:00Z"
            )

    def test_25_invalid_mark_prices(self):

        self.trade()

        for value in (
            "0", "-1", "NaN",
            "Infinity", True, 100.0,
        ):

            with self.subTest(value=value):

                with self.assertRaises(ValueError):

                    self.assess(
                        marks={
                            "FIXTURE":
                                self.mark(value)
                        }
                    )

    def test_26_invalid_initial_cash(self):

        for value in (
            "0", "-1", "NaN", True, 7000,
        ):

            with self.subTest(value=value):

                with self.assertRaises(ValueError):

                    self.assess(
                        initial_cash=value,
                        marks={},
                    )

    def test_27_no_fill_no_cash_impact(self):

        self.trade(
            order_type="LIMIT",
            limit_price="90",
        )

        result = self.assess(marks={})

        self.assertEqual(result["cash"], "7000")

        self.assertEqual(
            result["transaction_count"], 0
        )

    def test_28_report_tampering(self):

        self.trade()

        report = self.engine.snapshot()

        report["fill_count"] = 99

        with self.assertRaises(ValueError):

            self.assess(
                execution_report=report
            )

    def test_29_attempt_tampering(self):

        self.trade()

        report = self.engine.snapshot()

        report["attempts"][0]["cash_flow"] = "-1"

        rehash(report, "report_fingerprint")

        with self.assertRaises(ValueError):

            self.assess(
                execution_report=report
            )

    def test_30_rehashed_accounting_mismatch(self):

        self.trade()

        report = self.engine.snapshot()

        attempt = report["attempts"][0]

        attempt["cash_flow"] = "-1"

        rehash(attempt, "attempt_fingerprint")
        rehash(report, "report_fingerprint")

        with self.assertRaisesRegex(
            ValueError,
            "Execution accounting mismatch",
        ):

            self.assess(
                execution_report=report
            )

    def test_31_duplicate_fill_blocked(self):

        self.trade()

        report = self.engine.snapshot()

        duplicate = deepcopy(
            report["attempts"][0]
        )

        duplicate["attempt_id"] = "DUPLICATE"

        rehash(duplicate, "attempt_fingerprint")

        report["attempts"].append(duplicate)
        report["attempt_count"] += 1

        rehash(report, "report_fingerprint")

        with self.assertRaisesRegex(
            ValueError, "Duplicate fill"
        ):

            self.assess(
                execution_report=report
            )

    def test_32_aggregate_mismatch(self):

        self.trade()

        report = self.engine.snapshot()

        report["totals"]["commission"] = "99"

        rehash(report, "report_fingerprint")

        with self.assertRaisesRegex(
            ValueError, "Aggregate mismatch"
        ):

            self.assess(
                execution_report=report
            )

    def test_33_authorization_boundary(self):

        self.trade()

        report = self.engine.snapshot()

        report[AUTHORIZATION_FIELDS[0]] = True

        rehash(report, "report_fingerprint")

        with self.assertRaises(PermissionError):

            self.assess(
                execution_report=report
            )

    def test_34_costs_not_double_counted(self):

        self.trade()

        result = self.assess(
            marks={
                "FIXTURE": self.mark("100")
            }
        )

        self.assertEqual(
            result["total_pnl"], "-1.1"
        )

        self.assertEqual(
            result["commission_total"], "0.1"
        )

        self.assertEqual(
            result["slippage_total"], "1"
        )

    def test_35_equity_reconciliation(self):

        self.trade(quantity=3)

        self.trade(
            quantity=2,
            price="101",
        )

        self.trade(
            side="SELL",
            quantity=2,
            price="105",
        )

        result = self.assess()

        self.assertLessEqual(
            abs(
                Decimal(
                    result["reconciliation_difference"]
                )
            ),
            Decimal("1e-25"),
        )

    def test_36_deterministic_replay(self):

        self.trade()

        self.assertEqual(
            self.assess(),
            self.assess(),
        )

    def test_37_source_report_unchanged(self):

        self.trade()

        report = self.engine.snapshot()
        before = deepcopy(report)

        self.assess(execution_report=report)

        self.assertEqual(before, report)

    def test_38_transaction_chain(self):

        self.trade()
        self.trade(side="SELL", quantity=4)

        result = self.assess()

        previous = None

        for transaction in result["transactions"]:

            self.assertEqual(
                transaction["previous_fingerprint"],
                previous,
            )

            payload = deepcopy(transaction)

            previous = payload.pop(
                "transaction_fingerprint"
            )

            self.assertEqual(
                previous,
                _fingerprint(payload),
            )

    def test_39_report_fingerprint(self):

        self.trade()

        result = self.assess()

        fingerprint = result.pop(
            "report_fingerprint"
        )

        self.assertEqual(
            fingerprint,
            _fingerprint(result),
        )

    def test_40_all_authorizations_closed(self):

        self.trade()

        result = self.assess()

        for field in AUTHORIZATION_FIELDS:

            self.assertIs(result[field], False)

        for field in (
            "broker_connected",
            "external_orders_submitted",
            "production_data_accessed",
            "capital_protection_integrated",
            "pretrade_cash_reservation",
            "pretrade_share_reservation",
        ):

            self.assertIs(result[field], False)


if __name__ == "__main__":
    unittest.main()
