"""Portfolio dashboard integration acceptance."""

import unittest

from copy import deepcopy
from decimal import Decimal

from app.research_unified_portfolio_dashboard import (
    build_portfolio_risk_section,
)

from app.research_paper_orders import (
    AUTHORIZATION_FIELDS,
    _fingerprint,
)

from tests.test_research_paper_dashboard import (
    PaperDashboardAcceptance,
)


class PortfolioDashboardAcceptance(unittest.TestCase):

    def setUp(self):

        self.fixture = PaperDashboardAcceptance()

        self.addCleanup(
            self.fixture.doCleanups
        )

        self.fixture.setUp()

    def build(self):

        return build_portfolio_risk_section(
            gateway_response=self.fixture.recovery(),
            fixture_mode=True,
        )

    def test_01_fixture_gate(self):

        with self.assertRaises(PermissionError):

            build_portfolio_risk_section(
                gateway_response={}
            )

    def test_02_empty_account(self):

        report = self.build()

        self.assertEqual(
            Decimal(report["equity"]),
            Decimal("7000"),
        )

        self.assertEqual(
            Decimal(report["market_exposure"]),
            Decimal("0"),
        )

        self.assertTrue(report["reconciled"])

    def test_03_filled_position(self):

        self.fixture.fill()

        report = self.build()

        self.assertEqual(
            Decimal(report["market_exposure"]),
            Decimal("1000"),
        )

        self.assertEqual(
            Decimal(report["equity"]),
            Decimal("6998.9"),
        )

        self.assertEqual(
            report["open_position_count"], 1
        )

    def test_04_cash_reservation(self):

        self.fixture.fixture.buy()

        report = self.build()

        self.assertEqual(
            Decimal(report["reserved_cash"]),
            Decimal("1001.1"),
        )

        self.assertEqual(
            Decimal(report["available_cash"]),
            Decimal("5998.9"),
        )

        self.assertEqual(
            Decimal(report["market_exposure"]),
            Decimal("0"),
        )

    def test_05_provenance_and_reproducibility(self):

        response = self.fixture.recovery()

        before = deepcopy(response)

        first = build_portfolio_risk_section(
            gateway_response=response,
            fixture_mode=True,
        )

        second = build_portfolio_risk_section(
            gateway_response=response,
            fixture_mode=True,
        )

        self.assertEqual(first, second)
        self.assertEqual(response, before)

        fingerprint = first.pop(
            "report_fingerprint"
        )

        self.assertEqual(
            fingerprint,
            _fingerprint(first),
        )

    def test_06_authorizations_closed(self):

        report = self.build()

        self.assertIs(
            report["operationally_verified"], False
        )

        for field in AUTHORIZATION_FIELDS:

            self.assertIs(
                report[field], False
            )

        for field in (
            "broker_connected",
            "external_orders_submitted",
            "production_data_accessed",
        ):

            self.assertIs(
                report[field], False
            )


if __name__ == "__main__":
    unittest.main()
