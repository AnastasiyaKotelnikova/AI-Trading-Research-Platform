"""Acceptance tests for unified report aggregation."""

import unittest

from copy import deepcopy
from unittest.mock import patch

from app.research_unified_dashboard import (
    build_unified_report,
    _validate_component,
    AUTHORIZATION_FIELDS,
    ACTIVITY_FIELDS,
    SECTION_NAMES,
    _fingerprint,
)

from tests.test_research_model_monitoring_dashboard import (
    MonitoringDashboardAcceptance,
)

from tests.test_research_paper_dashboard import (
    PaperDashboardAcceptance,
)


class UnifiedDashboardAcceptance(unittest.TestCase):

    def setUp(self):

        self.monitoring = MonitoringDashboardAcceptance()

        self.addCleanup(
            self.monitoring.doCleanups
        )

        self.monitoring.setUp()

        self.paper = PaperDashboardAcceptance()

        self.addCleanup(
            self.paper.doCleanups
        )

        self.paper.setUp()

        self.monitoring_inputs = {
            key: deepcopy(value)
            for key, value in self.monitoring.args.items()
            if key != "fixture_mode"
        }

    def build(self, **changes):

        arguments = {
            "monitoring_inputs": self.monitoring_inputs,
            "paper_gateway_response": self.paper.recovery(),
            "fixture_mode": True,
        }

        arguments.update(changes)

        return build_unified_report(**arguments)

    def test_01_fixture_gate(self):

        with self.assertRaises(PermissionError):

            build_unified_report()

    def test_02_exact_fixture_boolean(self):

        with self.assertRaises(PermissionError):

            build_unified_report(
                fixture_mode=1
            )

    def test_03_empty_report(self):

        result = build_unified_report(
            fixture_mode=True
        )

        self.assertEqual(
            result["available_section_count"], 0
        )

        self.assertEqual(
            result["unavailable_section_count"], 8
        )

    def test_04_complete_section_inventory(self):

        result = self.build()

        self.assertEqual(
            set(result["sections"]),
            set(SECTION_NAMES),
        )

        self.assertEqual(
            result["section_count"], 8
        )

    def test_05_monitoring_only(self):

        result = self.build(
            paper_gateway_response=None
        )

        self.assertEqual(
            result["available_sections"],
            ["model_monitoring"],
        )

    def test_06_paper_only(self):

        result = self.build(
            monitoring_inputs=None
        )

        self.assertEqual(
            result["available_sections"],
            ["paper_simulation"],
        )

    def test_07_both_components(self):

        result = self.build()

        self.assertEqual(
            result["available_section_count"], 2
        )

        self.assertEqual(
            result["unavailable_section_count"], 6
        )

    def test_08_monitoring_metrics_preserved(self):

        result = self.build()

        source = result["component_reports"][
            "model_monitoring"
        ]

        metrics = result["sections"][
            "model_monitoring"
        ]["metrics"]

        for key, value in metrics.items():

            self.assertEqual(
                value, source[key]
            )

    def test_09_paper_metrics_preserved(self):

        self.paper.fill()

        result = self.build()

        metrics = result["sections"][
            "paper_simulation"
        ]["metrics"]

        self.assertEqual(
            metrics["equity"], "6998.9"
        )

        self.assertEqual(
            metrics["cash"], "5998.9"
        )

        self.assertEqual(
            metrics["open_position_count"], 1
        )

    def test_10_missing_sections_not_zero(self):

        result = self.build()

        for name in result["unavailable_sections"]:

            section = result["sections"][name]

            self.assertIsNone(section["metrics"])

            self.assertIsNone(
                section["source_fingerprint"]
            )

            self.assertEqual(
                section["evidence_scope"], "NONE"
            )

    def test_11_component_fingerprint_chain(self):

        result = self.build()

        for name in result["available_sections"]:

            self.assertEqual(
                result["component_fingerprints"][name],
                result["component_reports"][name][
                    "report_fingerprint"
                ],
            )

    def test_12_component_html_hash_preserved(self):

        result = self.build()

        for name in result["available_sections"]:

            self.assertEqual(
                result["sections"][name][
                    "source_html_sha256"
                ],
                result["component_reports"][name][
                    "html_sha256"
                ],
            )

    def test_13_component_timestamps_preserved(self):

        result = self.build()

        for name in result["available_sections"]:

            self.assertEqual(
                result["sections"][name]["as_of"],
                result["component_reports"][name]["as_of"],
            )

    def test_14_invalid_monitoring_type(self):

        with self.assertRaises(ValueError):

            self.build(
                monitoring_inputs=[]
            )

    def test_15_missing_monitoring_input(self):

        with self.assertRaises(ValueError):

            self.build(
                monitoring_inputs={}
            )

    def test_16_unknown_monitoring_input(self):

        inputs = deepcopy(
            self.monitoring_inputs
        )

        inputs["credentials"] = "FORBIDDEN"

        with self.assertRaises(ValueError):

            self.build(
                monitoring_inputs=inputs
            )

    def test_17_fixture_override_rejected(self):

        inputs = deepcopy(
            self.monitoring_inputs
        )

        inputs["fixture_mode"] = False

        with self.assertRaises(ValueError):

            self.build(
                monitoring_inputs=inputs
            )

    def test_18_invalid_paper_type(self):

        with self.assertRaises(ValueError):

            self.build(
                paper_gateway_response=[]
            )

    def test_19_corrupted_gateway_response(self):

        response = self.paper.recovery()

        response["report_fingerprint"] = "INVALID"

        with self.assertRaises(ValueError):

            self.build(
                paper_gateway_response=response
            )

    def test_20_component_authorization_rejected(self):

        report = self.paper.dashboard()

        report["live_trading_authorized"] = True

        with patch(
            "app.research_unified_dashboard."
            "build_paper_dashboard",
            return_value=report,
        ):

            with self.assertRaises(ValueError):

                self.build()

    def test_21_component_activity_rejected(self):

        report = self.paper.dashboard()

        report["broker_connected"] = True

        with patch(
            "app.research_unified_dashboard."
            "build_paper_dashboard",
            return_value=report,
        ):

            with self.assertRaises(ValueError):

                self.build()

    def test_22_component_fingerprint_rejected(self):

        report = self.paper.dashboard()

        report["report_fingerprint"] = "INVALID"

        with patch(
            "app.research_unified_dashboard."
            "build_paper_dashboard",
            return_value=report,
        ):

            with self.assertRaises(ValueError):

                self.build()

    def test_23_component_html_hash_rejected(self):

        report = self.paper.dashboard()

        report.pop("report_fingerprint")

        report["html"] += "ALTERED"

        report["report_fingerprint"] = (
            _fingerprint(report)
        )

        with patch(
            "app.research_unified_dashboard."
            "build_paper_dashboard",
            return_value=report,
        ):

            with self.assertRaises(ValueError):

                self.build()

    def test_24_inputs_unchanged(self):

        monitoring_before = deepcopy(
            self.monitoring_inputs
        )

        response = self.paper.recovery()

        paper_before = deepcopy(response)

        self.build(
            paper_gateway_response=response
        )

        self.assertEqual(
            monitoring_before,
            self.monitoring_inputs,
        )

        self.assertEqual(
            paper_before,
            response,
        )

    def test_25_deterministic_output(self):

        response = self.paper.recovery()

        first = self.build(
            paper_gateway_response=response
        )

        second = self.build(
            paper_gateway_response=response
        )

        self.assertEqual(first, second)

    def test_26_unified_fingerprint(self):

        result = self.build()

        fingerprint = result.pop(
            "report_fingerprint"
        )

        self.assertEqual(
            fingerprint,
            _fingerprint(result),
        )

    def test_27_operational_readiness_closed(self):

        result = self.build()

        self.assertIs(
            result["operationally_ready"], False
        )

        self.assertIs(
            result["economic_acceptance_established"],
            False,
        )

        for section in result["sections"].values():

            self.assertIs(
                section["operationally_verified"],
                False,
            )

    def test_28_all_authorizations_closed(self):

        result = self.build()

        self.assertIs(
            result["research_only"], True
        )

        self.assertIs(
            result["fixture_mode"], True
        )

        for field in AUTHORIZATION_FIELDS:

            self.assertIs(
                result[field], False
            )

        for field in ACTIVITY_FIELDS:

            self.assertIs(
                result[field], False
            )


if __name__ == "__main__":
    unittest.main()
