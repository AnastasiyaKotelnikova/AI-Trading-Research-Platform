"""Synthetic model drift acceptance."""

import unittest
from copy import deepcopy

from app.research_model_drift import (
    assess_model_drift,
    _fingerprint,
)


class ModelDriftAcceptance(unittest.TestCase):

    def setUp(self):

        self.args = {
            "reference_features": {
                "RSI": [40.0] * 100,
                "Return_5D": [0.0] * 100,
            },
            "current_features": {
                "RSI": [40.0] * 100,
                "Return_5D": [0.0] * 100,
            },
            "reference_predictions": [0.5] * 100,
            "current_predictions": [0.5] * 100,
            "expected_features": ["RSI", "Return_5D"],
            "fixture_mode": True,
        }

    def assess(self, **changes):

        return assess_model_drift(
            **{**self.args, **changes}
        )

    def test_01_identical_distributions(self):

        result = self.assess()

        self.assertEqual(result["overall_status"], "NORMAL")
        self.assertTrue(result["evidence_complete"])

        for item in result["feature_results"].values():
            self.assertEqual(item["ks_distance"], 0.0)

    def test_02_complete_feature_shift(self):

        self.args["current_features"]["RSI"] = [70.0] * 100

        result = self.assess()

        self.assertEqual(result["overall_status"], "CRITICAL")

        self.assertEqual(
            result["feature_results"]["RSI"]["ks_distance"],
            1.0,
        )

    def test_03_warning_threshold(self):

        self.args["current_features"]["RSI"] = (
            [40.0] * 85 + [70.0] * 15
        )

        result = self.assess()

        self.assertEqual(result["overall_status"], "WARNING")

    def test_04_zero_reference_mean(self):

        self.args["current_features"]["Return_5D"] = (
            [0.1] * 100
        )

        result = self.assess()

        self.assertEqual(result["overall_status"], "CRITICAL")

    def test_05_equal_mean_distribution_change(self):

        self.args["current_features"]["RSI"] = (
            [20.0] * 50 + [60.0] * 50
        )

        result = self.assess()

        self.assertEqual(
            result["feature_results"]["RSI"]["ks_distance"],
            0.5,
        )

    def test_06_prediction_drift(self):

        result = self.assess(
            current_predictions=[0.9] * 100
        )

        self.assertEqual(
            result["prediction_result"]["status"],
            "CRITICAL",
        )

        self.assertEqual(result["overall_status"], "CRITICAL")

    def test_07_missing_feature_rejected(self):

        del self.args["current_features"]["RSI"]

        with self.assertRaises(ValueError):
            self.assess()

    def test_08_extra_feature_rejected(self):

        self.args["current_features"]["Unknown"] = [1] * 100

        with self.assertRaises(ValueError):
            self.assess()

    def test_09_duplicate_schema_rejected(self):

        with self.assertRaises(ValueError):

            self.assess(
                expected_features=["RSI", "RSI"]
            )

    def test_10_inconsistent_rows_rejected(self):

        self.args["current_features"]["RSI"] = [40] * 99

        with self.assertRaises(ValueError):
            self.assess()

    def test_11_prediction_alignment(self):

        with self.assertRaises(ValueError):

            self.assess(
                current_predictions=[0.5] * 99
            )

    def test_12_reference_sample_sufficiency(self):

        self.args["reference_features"] = {
            "RSI": [40] * 10,
            "Return_5D": [0] * 10,
        }

        result = self.assess(
            reference_predictions=[0.5] * 10
        )

        self.assertEqual(
            result["overall_status"],
            "INSUFFICIENT_EVIDENCE",
        )

        self.assertFalse(result["evidence_complete"])

    def test_13_current_sample_sufficiency(self):

        self.args["current_features"] = {
            "RSI": [40] * 10,
            "Return_5D": [0] * 10,
        }

        result = self.assess(
            current_predictions=[0.5] * 10
        )

        self.assertEqual(
            result["overall_status"],
            "INSUFFICIENT_EVIDENCE",
        )

    def test_14_missingness_blocker(self):

        self.args["current_features"]["RSI"] = (
            [40] * 90 + [None] * 10
        )

        result = self.assess(minimum_samples=50)

        self.assertIn(
            "EXCESS_CURRENT_MISSINGNESS",
            result["feature_results"]["RSI"]["blockers"],
        )

        self.assertEqual(
            result["overall_status"],
            "INSUFFICIENT_EVIDENCE",
        )

    def test_15_acceptable_missingness(self):

        self.args["current_features"]["RSI"] = (
            [40] * 95 + [None] * 5
        )

        result = self.assess(minimum_samples=90)

        self.assertEqual(result["overall_status"], "NORMAL")

        self.assertEqual(
            result["feature_results"]["RSI"]["current_missing_count"],
            5,
        )

    def test_16_empty_samples(self):

        result = self.assess(
            current_features={
                "RSI": [],
                "Return_5D": [],
            },
            current_predictions=[],
        )

        self.assertEqual(
            result["overall_status"],
            "INSUFFICIENT_EVIDENCE",
        )

    def test_17_nan_rejected(self):

        self.args["current_features"]["RSI"][0] = float("nan")

        with self.assertRaises(ValueError):
            self.assess()

    def test_18_infinity_rejected(self):

        self.args["current_features"]["RSI"][0] = float("inf")

        with self.assertRaises(ValueError):
            self.assess()

    def test_19_boolean_rejected(self):

        self.args["current_features"]["RSI"][0] = True

        with self.assertRaises(ValueError):
            self.assess()

    def test_20_invalid_prediction_rejected(self):

        for value in (-0.1, 1.1):

            with self.subTest(value=value):

                with self.assertRaises(ValueError):

                    self.assess(
                        current_predictions=[value] * 100
                    )

    def test_21_invalid_policy_rejected(self):

        for changes in (
            {"minimum_samples": 1},
            {"minimum_samples": True},
            {"warning_threshold": 0.5},
            {"critical_threshold": 1.1},
            {"maximum_missing_fraction": 1.0},
        ):

            with self.subTest(changes=changes):

                with self.assertRaises(ValueError):
                    self.assess(**changes)

    def test_22_critical_not_hidden_by_missingness(self):

        self.args["current_features"]["RSI"] = [70] * 100

        self.args["current_features"]["Return_5D"] = (
            [None] * 100
        )

        result = self.assess()

        self.assertEqual(result["overall_status"], "CRITICAL")
        self.assertFalse(result["evidence_complete"])

    def test_23_fixture_gate(self):

        with self.assertRaises(PermissionError):

            self.assess(fixture_mode=False)

    def test_24_deterministic_report(self):

        self.assertEqual(
            self.assess(),
            self.assess(),
        )

    def test_25_report_fingerprint(self):

        result = self.assess()

        fingerprint = result.pop("report_fingerprint")

        self.assertEqual(
            fingerprint,
            _fingerprint(result),
        )

    def test_26_inputs_preserved(self):

        original = deepcopy(self.args)

        self.assess()

        self.assertEqual(original, self.args)

    def test_27_authorizations_closed(self):

        result = self.assess()

        for key, value in result.items():

            if key.endswith("_authorized"):
                self.assertIs(value, False)

        self.assertFalse(result["economic_acceptance"])
        self.assertFalse(result["model_health_certified"])
        self.assertFalse(result["source_evidence_verified"])
        self.assertFalse(result["thresholds_approved"])

    def test_28_evidence_fingerprint_changes(self):

        original = self.assess()

        self.args["current_features"]["RSI"][0] = 41

        changed = self.assess()

        self.assertNotEqual(
            original["report_fingerprint"],
            changed["report_fingerprint"],
        )


if __name__ == "__main__":
    unittest.main()
