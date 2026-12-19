"""Acceptance tests for the static unified dashboard."""

import unittest

from copy import deepcopy
from decimal import Decimal
from hashlib import sha256
from unittest.mock import patch

from app.research_unified_dashboard_html import (
    build_unified_html,
    allocation_values,
    allocation_chart,
    render_section,
    AUTHORIZATION_FIELDS,
    ACTIVITY_FIELDS,
    SECTION_LABELS,
    _fingerprint,
)

from tests.test_research_unified_dashboard import (
    UnifiedDashboardAcceptance as UnifiedFixture,
)


class UnifiedHTMLAcceptance(unittest.TestCase):

    def setUp(self):

        self.fixture = UnifiedFixture()

        self.addCleanup(
            self.fixture.doCleanups
        )

        self.fixture.setUp()

    def build(self, **changes):

        arguments = {
            "monitoring_inputs":
                self.fixture.monitoring_inputs,
            "paper_gateway_response":
                self.fixture.paper.recovery(),
            "fixture_mode": True,
        }

        arguments.update(changes)

        return build_unified_html(**arguments)

    def test_01_fixture_gate(self):

        with self.assertRaises(PermissionError):

            build_unified_html()

    def test_02_exact_fixture_boolean(self):

        with self.assertRaises(PermissionError):

            build_unified_html(fixture_mode=1)

    def test_03_empty_dashboard(self):

        result = build_unified_html(
            fixture_mode=True
        )

        self.assertEqual(
            result["available_section_count"], 0
        )

        self.assertEqual(
            result["unavailable_section_count"], 8
        )

    def test_04_all_sections_present(self):

        html = self.build()["html"]

        for name in SECTION_LABELS.values():

            self.assertIn(
                f"<h2>{name}</h2>",
                html,
            )

    def test_05_availability_counts(self):

        result = self.build()

        self.assertEqual(
            result["available_section_count"], 2
        )

        self.assertEqual(
            result["unavailable_section_count"], 6
        )

    def test_06_monitoring_only(self):

        result = self.build(
            paper_gateway_response=None
        )

        self.assertEqual(
            result["available_section_count"], 1
        )

        self.assertIn(
            "Model Monitoring",
            result["html"],
        )

    def test_07_paper_only(self):

        result = self.build(
            monitoring_inputs=None
        )

        self.assertEqual(
            result["available_section_count"], 1
        )

    def test_08_missing_values_not_zero(self):

        html = build_unified_html(
            fixture_mode=True
        )["html"]

        self.assertIn(
            '<div class="metric-value">Unavailable</div>',
            html,
        )

        self.assertNotIn("$0.00", html)

    def test_09_account_values(self):

        self.fixture.paper.fill()

        html = self.build()["html"]

        self.assertIn("$6,998.90", html)
        self.assertIn("$5,998.90", html)

    def test_10_allocation_reconciles(self):

        self.fixture.paper.fill()

        report = self.fixture.build()

        metrics = report["sections"][
            "paper_simulation"
        ]["metrics"]

        values = allocation_values(metrics)

        self.assertEqual(
            sum(values.values()),
            Decimal(metrics["equity"]),
        )

        self.assertEqual(
            values["position_value"],
            Decimal("1000"),
        )

    def test_11_reservation_not_double_counted(self):

        self.fixture.paper.fixture.buy()

        report = self.fixture.build()

        metrics = report["sections"][
            "paper_simulation"
        ]["metrics"]

        values = allocation_values(metrics)

        self.assertEqual(
            values["reserved_cash"],
            Decimal("1001.1"),
        )

        self.assertEqual(
            values["available_cash"],
            Decimal("5998.9"),
        )

        self.assertEqual(
            sum(values.values()),
            Decimal("7000"),
        )

    def test_12_zero_equity_chart(self):

        metrics = {
            "equity": "0",
            "cash": "0",
            "available_cash": "0",
            "reserved_cash": "0",
        }

        self.assertIn(
            "No positive equity",
            allocation_chart(metrics),
        )

    def test_13_invalid_allocation_rejected(self):

        metrics = {
            "equity": "100",
            "cash": "100",
            "available_cash": "100",
            "reserved_cash": "20",
        }

        with self.assertRaises(ValueError):

            allocation_values(metrics)

    def test_14_nonfinite_value_rejected(self):

        metrics = {
            "equity": "NaN",
            "cash": "100",
            "available_cash": "100",
            "reserved_cash": "0",
        }

        with self.assertRaises(ValueError):

            allocation_values(metrics)

    def test_15_html_escaping(self):

        section = {
            "availability": "UNAVAILABLE",
            "reason": "<script>alert(1)</script>",
        }

        html = render_section(
            "market_scanner", section
        )

        self.assertNotIn("<script>", html)

        self.assertIn(
            "&lt;script&gt;",
            html,
        )

    def test_16_static_security(self):

        html = self.build()["html"].lower()

        self.assertIn(
            "content-security-policy",
            html,
        )

        self.assertIn(
            "default-src 'none'",
            html,
        )

        for forbidden in (
            "<script",
            "<iframe",
            "<form",
            "http://",
            "https://",
            "javascript:",
        ):

            self.assertNotIn(
                forbidden, html
            )

    def test_17_synthetic_warning(self):

        html = self.build()["html"]

        self.assertIn(
            "SYNTHETIC RESEARCH ONLY",
            html,
        )

        self.assertIn(
            "Not actual investment performance",
            html,
        )

    def test_18_authorization_violation(self):

        report = self.fixture.build()

        report["live_trading_authorized"] = True

        with patch(
            "app.research_unified_dashboard_html."
            "build_unified_report",
            return_value=report,
        ):

            with self.assertRaises(ValueError):

                self.build()

    def test_19_source_fingerprint_violation(self):

        report = self.fixture.build()

        report["report_fingerprint"] = "INVALID"

        with patch(
            "app.research_unified_dashboard_html."
            "build_unified_report",
            return_value=report,
        ):

            with self.assertRaises(ValueError):

                self.build()

    def test_20_inputs_unchanged(self):

        inputs = deepcopy(
            self.fixture.monitoring_inputs
        )

        response = self.fixture.paper.recovery()

        before = deepcopy(response)

        self.build(
            paper_gateway_response=response
        )

        self.assertEqual(
            inputs,
            self.fixture.monitoring_inputs,
        )

        self.assertEqual(
            response, before
        )

    def test_21_deterministic_output(self):

        response = self.fixture.paper.recovery()

        first = self.build(
            paper_gateway_response=response
        )

        second = self.build(
            paper_gateway_response=response
        )

        self.assertEqual(first, second)

    def test_22_html_fingerprint(self):

        result = self.build()

        self.assertEqual(
            result["html_sha256"],
            sha256(
                result["html"].encode("utf-8")
            ).hexdigest(),
        )

    def test_23_report_fingerprint(self):

        result = self.build()

        fingerprint = result.pop(
            "report_fingerprint"
        )

        self.assertEqual(
            fingerprint,
            _fingerprint(result),
        )

    def test_24_authorizations_closed(self):

        result = self.build()

        self.assertIs(
            result["research_only"], True
        )

        self.assertIs(
            result["fixture_mode"], True
        )

        self.assertIs(
            result["operationally_ready"], False
        )

        self.assertIs(
            result["economic_acceptance_established"],
            False,
        )

        for field in (
            *AUTHORIZATION_FIELDS,
            *ACTIVITY_FIELDS,
        ):

            self.assertIs(
                result[field], False
            )


if __name__ == "__main__":
    unittest.main()
