"""Synthetic paper dashboard acceptance."""

from copy import deepcopy
from hashlib import sha256
import unittest

from app.research_paper_dashboard import (
    build_paper_dashboard,
    table,
)

from app.research_paper_orders import (
    AUTHORIZATION_FIELDS,
    _fingerprint,
)

from tests.test_research_paper_gateway import (
    PaperGatewayAcceptance as GatewayFixture,
)


def rehash(report):
    report.pop("report_fingerprint", None)
    report["report_fingerprint"] = (
        _fingerprint(report)
    )


class PaperDashboardAcceptance(
    unittest.TestCase
):
    def setUp(self):
        self.fixture = GatewayFixture()

        self.addCleanup(
            self.fixture.doCleanups
        )

        self.fixture.setUp()

    def recovery(self):
        return self.fixture.dispatch()

    def dashboard(self, response=None):
        return build_paper_dashboard(
            gateway_response=(
                self.recovery()
                if response is None
                else response
            ),
            fixture_mode=True,
        )

    def fill(self):
        self.fixture.buy()

        self.fixture.dispatch(
            operation="execute",
            arguments=(
                self.fixture.execution_arguments()
            ),
            request_id="REQUEST2",
        )

    def test_01_fixture_gate(self):
        with self.assertRaises(PermissionError):
            build_paper_dashboard(
                gateway_response=self.recovery()
            )

    def test_02_empty_account(self):
        result = self.dashboard()

        self.assertEqual(result["cash"], "7000")
        self.assertEqual(result["equity"], "7000")
        self.assertEqual(
            result["open_position_count"], 0
        )

    def test_03_pending_buy(self):
        self.fixture.buy()

        result = self.dashboard()

        self.assertEqual(
            result["reserved_cash"], "1001.1"
        )

        self.assertEqual(
            result["pending_order_count"], 1
        )

    def test_04_filled_position(self):
        self.fill()

        result = self.dashboard()

        self.assertEqual(
            result["cash"], "5998.9"
        )

        self.assertEqual(
            result["open_position_count"], 1
        )

        self.assertIn(
            "FIXTURE", result["html"]
        )

    def test_05_partial_fill(self):
        self.fixture.buy()

        arguments = (
            self.fixture.execution_arguments()
        )

        arguments["available_quantity"] = 4

        self.fixture.dispatch(
            operation="execute",
            arguments=arguments,
            request_id="REQUEST2",
        )

        result = self.dashboard()

        self.assertEqual(
            result["reserved_cash"], "600.66"
        )

        self.assertEqual(
            result["pending_order_count"], 1
        )

    def test_06_pending_sell(self):
        self.fill()

        self.fixture.fixture.sell()

        result = self.dashboard()

        self.assertEqual(
            result["pending_order_count"], 1
        )

        self.assertIn(
            "Reserved shares", result["html"]
        )

    def test_07_gateway_fingerprint(self):
        response = self.recovery()

        response["request_id"] = "CHANGED"

        with self.assertRaises(ValueError):
            self.dashboard(response)

    def test_08_wrong_operation(self):
        response = self.fixture.buy()

        with self.assertRaises(ValueError):
            self.dashboard(response)

    def test_09_authorization_violation(self):
        response = self.recovery()

        response[AUTHORIZATION_FIELDS[0]] = True

        rehash(response)

        with self.assertRaises(PermissionError):
            self.dashboard(response)

    def test_10_reconciliation_mismatch(self):
        response = self.recovery()

        recovery = response["result"]

        recovery["reconciliation"]["cash"] = (
            "9999"
        )

        rehash(recovery["reconciliation"])
        rehash(recovery)
        rehash(response)

        with self.assertRaises(ValueError):
            self.dashboard(response)

    def test_11_html_escaping(self):
        result = table(
            ["Symbol"],
            [["<script>alert(1)</script>"]],
        )

        self.assertNotIn("<script>", result)

        self.assertIn(
            "&lt;script&gt;", result
        )

    def test_12_static_security(self):
        result = self.dashboard()

        html = result["html"]

        self.assertIn(
            "Content-Security-Policy", html
        )

        self.assertNotIn("<script", html)
        self.assertNotIn("<form", html)
        self.assertNotIn("<iframe", html)
        self.assertNotIn("https://", html)
        self.assertNotIn("http://", html)

    def test_13_source_unchanged(self):
        self.fill()

        response = self.recovery()

        before = deepcopy(response)

        journal_before = (
            self.fixture.journal.recover()
        )

        self.dashboard(response)

        self.assertEqual(response, before)

        self.assertEqual(
            self.fixture.journal.recover(),
            journal_before,
        )

    def test_14_deterministic_output(self):
        response = self.recovery()

        self.assertEqual(
            self.dashboard(response),
            self.dashboard(response),
        )

    def test_15_report_fingerprints(self):
        result = self.dashboard()

        self.assertEqual(
            result["html_sha256"],
            sha256(
                result["html"].encode("utf-8")
            ).hexdigest(),
        )

        fingerprint = result.pop(
            "report_fingerprint"
        )

        self.assertEqual(
            fingerprint, _fingerprint(result)
        )

    def test_16_authorizations_closed(self):
        result = self.dashboard()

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
