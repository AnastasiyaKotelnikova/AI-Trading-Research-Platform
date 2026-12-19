import unittest
from decimal import Decimal as D

from app.research_corporate_actions import (
    PositionBasis,
    CorporateAction,
    ActionLedger,
    UnsupportedCorporateAction,
    apply_effective_action,
    settle_dividends,
    receivable_value,
)


EX_DATE = "2026-01-06"
PAY_DATE = "2026-01-20"


class CorporateActionAcceptance(unittest.TestCase):

    def position(self, shares=10):
        return PositionBasis(
            symbol="A",
            shares=shares,
            reference_price=D("100"),
            stop_price=D("95"),
            target_price=D("108"),
            original_notional=D(shares) * D("100"),
        )

    def dividend(self, **changes):
        values = {
            "event_id": "DIV-A-1",
            "symbol": "A",
            "kind": "CASH_DIVIDEND",
            "effective_date": EX_DATE,
            "value": D("1.25"),
            "payment_date": PAY_DATE,
            "verified": True,
        }

        values.update(changes)
        return CorporateAction(**values)

    def split(self, ratio="2", **changes):
        values = {
            "event_id": "SPLIT-A-1",
            "symbol": "A",
            "kind": "STOCK_SPLIT",
            "effective_date": EX_DATE,
            "value": D(ratio),
            "verified": True,
        }

        values.update(changes)
        return CorporateAction(**values)

    def entitlement(self):
        return apply_effective_action(
            ActionLedger(),
            self.dividend(),
            self.position(),
            EX_DATE,
        )

    def test_01_dividend_entitlement(self):
        ledger, position = self.entitlement()

        self.assertEqual(
            receivable_value(ledger), D("12.50")
        )

        self.assertEqual(position, self.position())

    def test_02_entitlement_not_cash(self):
        ledger, _ = self.entitlement()

        self.assertEqual(
            ledger.dividend_cash_received, D("0")
        )

    def test_03_no_early_payment(self):
        ledger, _ = self.entitlement()

        updated, credit = settle_dividends(
            ledger, "2026-01-19"
        )

        self.assertEqual(credit, D("0"))
        self.assertEqual(updated, ledger)

    def test_04_payment_date_credit(self):
        ledger, _ = self.entitlement()

        updated, credit = settle_dividends(
            ledger, PAY_DATE
        )

        self.assertEqual(credit, D("12.50"))

        self.assertEqual(
            receivable_value(updated), D("0")
        )

        self.assertEqual(
            updated.dividend_cash_received, D("12.50")
        )

    def test_05_no_duplicate_payment(self):
        ledger, _ = self.entitlement()

        ledger, _ = settle_dividends(
            ledger, PAY_DATE
        )

        updated, credit = settle_dividends(
            ledger, "2026-01-21"
        )

        self.assertEqual(credit, D("0"))
        self.assertEqual(updated, ledger)

    def test_06_payment_after_position_exit(self):
        ledger, position = self.entitlement()

        position = None

        ledger, credit = settle_dividends(
            ledger, PAY_DATE
        )

        self.assertEqual(credit, D("12.50"))

    def test_07_no_prior_position_no_entitlement(self):
        ledger, position = apply_effective_action(
            ActionLedger(),
            self.dividend(),
            None,
            EX_DATE,
        )

        self.assertIsNone(position)
        self.assertEqual(receivable_value(ledger), D("0"))

    def test_08_duplicate_event_rejected(self):
        ledger, position = self.entitlement()

        with self.assertRaises(ValueError):
            apply_effective_action(
                ledger,
                self.dividend(),
                position,
                EX_DATE,
            )

    def test_09_split_share_quantity(self):
        _, position = apply_effective_action(
            ActionLedger(),
            self.split(),
            self.position(),
            EX_DATE,
        )

        self.assertEqual(position.shares, 20)

    def test_10_split_price_basis(self):
        _, position = apply_effective_action(
            ActionLedger(),
            self.split(),
            self.position(),
            EX_DATE,
        )

        self.assertEqual(
            position.reference_price, D("50")
        )

        self.assertEqual(
            position.stop_price, D("47.5")
        )

        self.assertEqual(
            position.target_price, D("54")
        )

    def test_11_split_value_preservation(self):
        original = self.position()

        _, updated = apply_effective_action(
            ActionLedger(),
            self.split(),
            original,
            EX_DATE,
        )

        self.assertEqual(
            original.shares * original.reference_price,
            updated.shares * updated.reference_price,
        )

        self.assertEqual(
            original.original_notional,
            updated.original_notional,
        )

    def test_12_reverse_split(self):
        _, position = apply_effective_action(
            ActionLedger(),
            self.split("0.2"),
            self.position(),
            EX_DATE,
        )

        self.assertEqual(position.shares, 2)

        self.assertEqual(
            position.reference_price, D("500")
        )

        self.assertEqual(
            position.original_notional, D("1000")
        )

    def test_13_fractional_split_blocked(self):
        with self.assertRaises(
            UnsupportedCorporateAction
        ):
            apply_effective_action(
                ActionLedger(),
                self.split("0.5"),
                self.position(shares=3),
                EX_DATE,
            )

    def test_14_wrong_effective_date(self):
        with self.assertRaises(ValueError):
            apply_effective_action(
                ActionLedger(),
                self.dividend(),
                self.position(),
                "2026-01-07",
            )

    def test_15_wrong_symbol(self):
        with self.assertRaises(ValueError):
            apply_effective_action(
                ActionLedger(),
                self.dividend(symbol="B"),
                self.position(),
                EX_DATE,
            )

    def test_16_unverified_action_rejected(self):
        with self.assertRaises(ValueError):
            self.dividend(verified=False)

    def test_17_unsupported_action_rejected(self):
        for kind in [
            "MERGER",
            "SPINOFF",
            "CAPITAL_DISTRIBUTION",
            "UNKNOWN",
        ]:
            with self.subTest(kind=kind):
                with self.assertRaises(
                    UnsupportedCorporateAction
                ):
                    self.dividend(kind=kind)

    def test_18_invalid_action_value(self):
        for value in [
            0, -1, True, "NaN", "Infinity"
        ]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    self.dividend(value=value)

    def test_19_invalid_payment_date(self):
        for payment in [
            None,
            "2026-01-05",
            "invalid",
        ]:
            with self.subTest(payment=payment):
                with self.assertRaises(ValueError):
                    self.dividend(payment_date=payment)

    def test_20_multiple_dividend_entitlements(self):
        ledger, position = self.entitlement()

        ledger, position = apply_effective_action(
            ledger,
            self.dividend(
                event_id="DIV-A-2",
                value=D("0.50"),
            ),
            position,
            EX_DATE,
        )

        self.assertEqual(
            receivable_value(ledger), D("17.50")
        )

        ledger, credit = settle_dividends(
            ledger, PAY_DATE
        )

        self.assertEqual(credit, D("17.50"))

    def test_21_split_does_not_change_prior_receivable(self):
        ledger, position = self.entitlement()

        ledger, position = apply_effective_action(
            ledger,
            self.split(),
            position,
            EX_DATE,
        )

        self.assertEqual(position.shares, 20)

        self.assertEqual(
            receivable_value(ledger), D("12.50")
        )

    def test_22_original_state_preserved(self):
        original_ledger = ActionLedger()
        original_position = self.position()

        apply_effective_action(
            original_ledger,
            self.split(),
            original_position,
            EX_DATE,
        )

        self.assertEqual(original_position.shares, 10)

        self.assertEqual(
            original_ledger.processed_event_ids,
            frozenset(),
        )

    def test_23_non_session_payment_processed_later(self):
        ledger, _ = apply_effective_action(
            ActionLedger(),
            self.dividend(
                payment_date="2026-01-17"
            ),
            self.position(),
            EX_DATE,
        )

        ledger, credit = settle_dividends(
            ledger, "2026-01-20"
        )

        self.assertEqual(credit, D("12.50"))

    def test_24_invalid_position_basis(self):
        with self.assertRaises(ValueError):
            self.position(shares=0)

        with self.assertRaises(ValueError):
            PositionBasis(
                "A", 10, 100, 110, 108, 1000
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
