"""Synthetic unified model health acceptance tests."""

import unittest
from copy import deepcopy

from app.research_model_health import (
    assess_model_health,
    _compare_metric,
    _validate_thresholds,
    _fingerprint,
)


def make_records(prefix, predicted, available):

    return [
        {
            "prediction_id": f"{prefix}-{index}",
            "model_id": "FIXTURE_A",
            "predicted_at": predicted,
            "probability": probability,
            "outcome": outcome,
            "outcome_available_at": available,
        }
        for index, (probability, outcome) in enumerate([
            (0.9, 1),
            (0.8, 1),
            (0.2, 0),
            (0.1, 0),
        ])
    ]


class ModelHealthAcceptance(unittest.TestCase):

    def setUp(self):

        reference = make_records(
            "REF",
            "2027-01-20T12:00:00Z",
            "2027-01-21T12:00:00Z",
        )

        current = make_records(
            "CUR",
            "2027-04-25T12:00:00Z",
            "2027-04-26T12:00:00Z",
        )

        self.args = {
            "records": reference + current,
            "model_id": "FIXTURE_A",
            "reference_as_of": "2027-01-31T12:00:00Z",
            "current_as_of": "2027-05-01T12:00:00Z",
            "windows": (30, 60, 90),
            "minimum_samples": 4,
            "minimum_class_samples": 2,
            "drift_inputs": {
                "reference_features": {
                    "RSI": [40.0] * 100,
                },
                "current_features": {
                    "RSI": [40.0] * 100,
                },
                "reference_predictions": [0.5] * 100,
                "current_predictions": [0.5] * 100,
                "expected_features": ["RSI"],
            },
            "fixture_mode": True,
        }

    def assess(self, **changes):

        return assess_model_health(
            **{**self.args, **changes}
        )

    def test_01_healthy(self):

        result = self.assess()

        self.assertEqual(result["health_status"], "HEALTHY")
        self.assertEqual(result["health_score"], 100)
        self.assertTrue(result["evidence_complete"])
        self.assertEqual(result["reasons"], [])

    def test_02_feature_drift_warning(self):

        self.args["drift_inputs"]["current_features"]["RSI"] = (
            [40.0] * 85 + [70.0] * 15
        )

        result = self.assess()

        self.assertEqual(result["health_status"], "WARNING")
        self.assertEqual(result["health_score"], 50)

    def test_03_critical_feature_drift(self):

        self.args["drift_inputs"]["current_features"]["RSI"] = (
            [70.0] * 100
        )

        result = self.assess()

        self.assertEqual(result["health_status"], "CRITICAL")
        self.assertEqual(result["health_score"], 0)

    def test_04_critical_prediction_drift(self):

        self.args["drift_inputs"]["current_predictions"] = (
            [0.9] * 100
        )

        self.assertEqual(
            self.assess()["health_status"],
            "CRITICAL",
        )

    def test_05_performance_deterioration_without_drift(self):

        for row in self.args["records"][4:]:
            row["probability"] = 1 - row["probability"]

        result = self.assess()

        self.assertEqual(
            result["drift_report"]["overall_status"],
            "NORMAL",
        )

        self.assertEqual(result["health_status"], "CRITICAL")

        self.assertEqual(
            result["performance_comparisons"]["30"]
            ["metrics"]["roc_auc"]["deterioration"],
            1.0,
        )

    def test_06_brier_deterioration_direction(self):

        policy = _validate_thresholds(None)

        result = _compare_metric(
            "brier_score", 0.10, 0.14, policy, True
        )

        self.assertEqual(result["status"], "WARNING")
        self.assertEqual(result["deterioration"], 0.04)

    def test_07_improvement_not_deterioration(self):

        policy = _validate_thresholds(None)

        for metric in ("accuracy", "f1", "roc_auc"):

            result = _compare_metric(
                metric, 0.60, 0.80, policy, True
            )

            self.assertEqual(result["status"], "NORMAL")
            self.assertLess(result["deterioration"], 0)

        result = _compare_metric(
            "brier_score", 0.20, 0.10, policy, True
        )

        self.assertEqual(result["status"], "NORMAL")

    def test_08_warning_boundary(self):

        result = _compare_metric(
            "roc_auc",
            0.70,
            0.65,
            _validate_thresholds(None),
            True,
        )

        self.assertEqual(result["status"], "WARNING")

    def test_09_critical_boundary(self):

        result = _compare_metric(
            "f1",
            0.70,
            0.60,
            _validate_thresholds(None),
            True,
        )

        self.assertEqual(result["status"], "CRITICAL")

    def test_10_insufficient_current_performance(self):

        self.args["records"] = self.args["records"][:4]

        result = self.assess()

        self.assertEqual(
            result["health_status"],
            "INSUFFICIENT_EVIDENCE",
        )

        self.assertIsNone(result["health_score"])
        self.assertFalse(result["evidence_complete"])

    def test_11_insufficient_reference_performance(self):

        self.args["records"] = self.args["records"][4:]

        result = self.assess()

        self.assertEqual(
            result["health_status"],
            "INSUFFICIENT_EVIDENCE",
        )

    def test_12_insufficient_drift_evidence(self):

        self.args["drift_inputs"]["current_features"]["RSI"] = (
            [40.0] * 10
        )

        self.args["drift_inputs"]["current_predictions"] = (
            [0.5] * 10
        )

        result = self.assess()

        self.assertEqual(
            result["health_status"],
            "INSUFFICIENT_EVIDENCE",
        )

    def test_13_critical_not_hidden_by_missing_evidence(self):

        self.args["records"] = self.args["records"][:4]

        self.args["drift_inputs"]["current_predictions"] = (
            [0.9] * 100
        )

        result = self.assess()

        self.assertEqual(result["health_status"], "CRITICAL")
        self.assertFalse(result["evidence_complete"])

    def test_14_overlapping_windows_rejected(self):

        with self.assertRaises(ValueError):

            self.assess(
                reference_as_of="2027-03-01T12:00:00Z"
            )

    def test_15_reversed_cutoffs_rejected(self):

        with self.assertRaises(ValueError):

            self.assess(
                reference_as_of="2027-06-01T12:00:00Z"
            )

    def test_16_adjacent_windows_allowed(self):

        result = self.assess(
            reference_as_of="2027-01-31T12:00:00Z",
            current_as_of="2027-05-01T12:00:00Z",
        )

        self.assertEqual(result["health_status"], "HEALTHY")

    def test_17_invalid_threshold_policy(self):

        for policy in (
            {},
            {"accuracy": (0.05, 0.10)},
            {
                "accuracy": (0.10, 0.05),
                "f1": (0.05, 0.10),
                "roc_auc": (0.05, 0.10),
                "brier_score": (0.03, 0.06),
            },
        ):

            with self.subTest(policy=policy):

                with self.assertRaises(ValueError):

                    self.assess(
                        deterioration_thresholds=policy
                    )

    def test_18_nested_fixture_override_rejected(self):

        self.args["drift_inputs"]["fixture_mode"] = True

        with self.assertRaises(ValueError):
            self.assess()

    def test_19_fixture_gate(self):

        with self.assertRaises(PermissionError):
            self.assess(fixture_mode=False)

    def test_20_component_fingerprint_binding(self):

        result = self.assess()

        for name, report_key in (
            ("drift", "drift_report"),
            ("reference", "reference_performance"),
            ("current", "current_performance"),
        ):

            self.assertEqual(
                result["component_fingerprints"][name],
                result[report_key]["report_fingerprint"],
            )

    def test_21_deterministic_report(self):

        self.assertEqual(self.assess(), self.assess())

    def test_22_report_fingerprint(self):

        result = self.assess()

        expected = result.pop("report_fingerprint")

        self.assertEqual(expected, _fingerprint(result))

    def test_23_inputs_preserved(self):

        original = deepcopy(self.args)

        self.assess()

        self.assertEqual(original, self.args)

    def test_24_authorizations_closed(self):

        result = self.assess()

        for report in (
            result,
            result["drift_report"],
            result["reference_performance"],
            result["current_performance"],
        ):

            for key, value in report.items():

                if key.endswith("_authorized"):
                    self.assertIs(value, False)

            self.assertFalse(report["economic_acceptance"])
            self.assertFalse(report["model_health_certified"])
            self.assertFalse(report["source_evidence_verified"])
            self.assertFalse(report["thresholds_approved"])


if __name__ == "__main__":
    unittest.main()
