"""Synthetic monitoring dashboard acceptance."""

import unittest
from copy import deepcopy
from hashlib import sha256

from app.research_model_monitoring_dashboard import (
    build_monitoring_dashboard,
    AUTHORIZATION_FIELDS,
    _fingerprint,
    _safe,
)

from app.research_model_retraining_policy import (
    recommend_retraining,
)

from app.research_model_version_comparison import (
    compare_model_versions,
)

from tests.test_research_model_retraining_policy import (
    make_health,
)

from tests.test_research_model_version_comparison import (
    make_records,
)


def rehash(report):

    report.pop("report_fingerprint", None)
    report["report_fingerprint"] = _fingerprint(report)


class MonitoringDashboardAcceptance(unittest.TestCase):

    def setUp(self):

        health_reports = [
            make_health(period=1),
            make_health(period=2),
        ]

        retraining = recommend_retraining(
            health_reports=health_reports,
            model_id="FIXTURE_A",
            as_of="2027-04-01T12:00:00Z",
            fixture_mode=True,
        )

        records = make_records()

        for row in records:

            if row["model_id"] == "FIXTURE_CHAMPION":
                row["model_id"] = "FIXTURE_A"

        comparison = compare_model_versions(
            records=records,
            champion_id="FIXTURE_A",
            alternative_id="FIXTURE_ALTERNATIVE",
            as_of="2027-04-01T12:00:00Z",
            window_days=30,
            minimum_samples=4,
            minimum_class_samples=2,
            fixture_mode=True,
        )

        self.args = {
            "health_report": health_reports[-1],
            "retraining_report": retraining,
            "comparison_report": comparison,
            "fixture_mode": True,
        }

    def assess(self, **changes):

        return build_monitoring_dashboard(
            **{**self.args, **changes}
        )

    def test_01_dashboard_complete(self):

        result = self.assess()

        self.assertEqual(
            result["status"],
            "SYNTHETIC_MONITORING_DASHBOARD_COMPLETE",
        )

        self.assertTrue(
            result["html"].startswith("<!doctype html>")
        )

        self.assertTrue(
            result["html"].endswith("</html>")
        )

    def test_02_synthetic_banner(self):

        html = self.assess()["html"]

        self.assertIn("SYNTHETIC RESEARCH ONLY", html)
        self.assertIn("Not actual champion performance", html)

    def test_03_health_status_preserved(self):

        result = self.assess()

        self.assertEqual(
            result["health_status"],
            "CRITICAL",
        )

        self.assertEqual(result["health_score"], 0)

    def test_04_drift_displayed(self):

        html = self.assess()["html"]

        self.assertIn("Feature and prediction drift", html)
        self.assertIn("RSI", html)
        self.assertIn("Prediction distribution", html)

    def test_05_rolling_metrics_displayed(self):

        html = self.assess()["html"]

        for metric in (
            "Accuracy", "Precision", "Recall",
            "F1", "ROC-AUC", "Brier", "Coverage",
        ):

            self.assertIn(metric, html)

    def test_06_reference_comparison_displayed(self):

        self.assertIn(
            "Reference versus current performance",
            self.assess()["html"],
        )

    def test_07_retraining_recommendation_preserved(self):

        result = self.assess()

        self.assertEqual(
            result["retraining_recommendation"],
            "MANUAL_RETRAINING_REVIEW",
        )

        self.assertIn(
            "MANUAL_RETRAINING_REVIEW",
            result["html"],
        )

    def test_08_challenger_recommendation_preserved(self):

        result = self.assess()

        self.assertEqual(
            result["comparison_recommendation"],
            "MANUAL_CHALLENGER_REVIEW",
        )

        self.assertTrue(result["comparison_available"])

    def test_09_missing_comparison_explicit(self):

        result = self.assess(
            comparison_report=None
        )

        self.assertFalse(result["comparison_available"])

        self.assertIsNone(
            result["comparison_recommendation"]
        )

        self.assertIn(
            "Comparison evidence not supplied",
            result["html"],
        )

    def test_10_health_tampering_rejected(self):

        self.args["health_report"][
            "health_status"
        ] = "HEALTHY"

        with self.assertRaises(ValueError):
            self.assess()

    def test_11_retraining_tampering_rejected(self):

        self.args["retraining_report"][
            "recommendation"
        ] = "AUTO_TRAIN"

        with self.assertRaises(ValueError):
            self.assess()

    def test_12_comparison_tampering_rejected(self):

        self.args["comparison_report"][
            "recommendation"
        ] = "AUTO_PROMOTE"

        with self.assertRaises(ValueError):
            self.assess()

    def test_13_health_history_mismatch(self):

        report = self.args["retraining_report"]

        report["health_report_fingerprints"][-1] = (
            "0" * 64
        )

        rehash(report)

        with self.assertRaises(ValueError):
            self.assess()

    def test_14_retraining_model_mismatch(self):

        report = self.args["retraining_report"]

        report["model_id"] = "OTHER_MODEL"

        rehash(report)

        with self.assertRaises(ValueError):
            self.assess()

    def test_15_comparison_model_mismatch(self):

        report = self.args["comparison_report"]

        report["champion_id"] = "OTHER_MODEL"

        rehash(report)

        with self.assertRaises(ValueError):
            self.assess()

    def test_16_future_comparison_rejected(self):

        report = self.args["comparison_report"]

        report["as_of"] = "2027-05-01T12:00:00Z"

        rehash(report)

        with self.assertRaises(ValueError):
            self.assess()

    def test_17_nested_authorization_rejected(self):

        report = self.args["comparison_report"]

        component = report["alternative_performance"]

        component["training_authorized"] = True

        rehash(component)
        rehash(report)

        with self.assertRaises(PermissionError):
            self.assess()

    def test_18_top_level_authorization_rejected(self):

        report = self.args["retraining_report"]

        report["retraining_authorized"] = True

        rehash(report)

        with self.assertRaises(PermissionError):
            self.assess()

    def test_19_html_escaping(self):

        value = '<script>alert("test")</script>'

        rendered = _safe(value)

        self.assertNotIn("<script>", rendered)
        self.assertIn("&lt;script&gt;", rendered)
        self.assertIn("&quot;", rendered)

    def test_20_no_external_dependencies(self):

        html = self.assess()["html"]

        for token in (
            "<script",
            "<iframe",
            "http://",
            "https://",
            "<form",
        ):

            self.assertNotIn(token, html)

        self.assertIn(
            "Content-Security-Policy",
            html,
        )

    def test_21_html_fingerprint(self):

        result = self.assess()

        self.assertEqual(
            result["html_sha256"],
            sha256(
                result["html"].encode("utf-8")
            ).hexdigest(),
        )

    def test_22_report_fingerprint(self):

        result = self.assess()

        fingerprint = result.pop(
            "report_fingerprint"
        )

        self.assertEqual(
            fingerprint,
            _fingerprint(result),
        )

    def test_23_deterministic_dashboard(self):

        self.assertEqual(
            self.assess(),
            self.assess(),
        )

    def test_24_inputs_preserved(self):

        original = deepcopy(self.args)

        self.assess()

        self.assertEqual(original, self.args)

    def test_25_fixture_gate(self):

        with self.assertRaises(PermissionError):
            self.assess(fixture_mode=False)

    def test_26_authorizations_closed(self):

        result = self.assess()

        for field in AUTHORIZATION_FIELDS:

            self.assertIs(result[field], False)

        for field in (
            "files_written",
            "network_requests",
            "model_binaries_loaded",
            "training_executed",
            "registry_modified",
            "champion_replaced",
            "rollback_executed",
        ):

            self.assertIs(result[field], False)

    def test_27_component_fingerprints_preserved(self):

        result = self.assess()

        for name in (
            "health",
            "retraining",
            "comparison",
        ):

            self.assertEqual(
                result["component_fingerprints"][name],
                self.args[
                    name + "_report"
                ]["report_fingerprint"],
            )

    def test_28_limitations_displayed(self):

        result = self.assess()

        for limitation in (
            "SYNTHETIC_DASHBOARD_ONLY",
            "NO_LIVE_DATA_CONNECTION",
            "NO_AUTOMATIC_REFRESH",
            "REPORT_HASHES_NOT_AUTHENTICATION",
        ):

            self.assertIn(
                limitation,
                result["limitations"],
            )

            self.assertIn(
                limitation,
                result["html"],
            )


if __name__ == "__main__":
    unittest.main()
