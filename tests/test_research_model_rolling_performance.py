"""Acceptance tests for synthetic rolling model performance."""

import unittest
from copy import deepcopy

from app.research_model_rolling_performance import (
    assess_rolling_model_performance,
    _fingerprint,
)


def record(
    identity,
    probability,
    outcome,
    predicted="2027-01-20T12:00:00Z",
    available="2027-01-21T12:00:00Z",
    model="FIXTURE_A",
):

    return {
        "prediction_id": identity,
        "model_id": model,
        "predicted_at": predicted,
        "probability": probability,
        "outcome": outcome,
        "outcome_available_at": available,
    }


class RollingPerformanceAcceptance(unittest.TestCase):

    def setUp(self):

        self.args = {
            "records": [
                record("A", 0.9, 1),
                record("B", 0.8, 1),
                record("C", 0.2, 0),
                record("D", 0.1, 0),
            ],
            "model_id": "FIXTURE_A",
            "as_of": "2027-01-31T12:00:00Z",
            "windows": (30, 60, 90),
            "minimum_samples": 4,
            "minimum_class_samples": 2,
            "fixture_mode": True,
        }

    def assess(self, **changes):

        return assess_rolling_model_performance(
            **{**self.args, **changes}
        )

    def window(self, **changes):

        return self.assess(**changes)["windows"]["30"]

    def test_01_perfect_classification(self):

        metrics = self.window()["metrics"]

        for name in (
            "accuracy",
            "precision",
            "recall",
            "f1",
            "roc_auc",
        ):
            self.assertEqual(metrics[name], 1.0)

    def test_02_confusion_matrix(self):

        metrics = self.window()["metrics"]

        self.assertEqual(metrics["true_positive"], 2)
        self.assertEqual(metrics["true_negative"], 2)
        self.assertEqual(metrics["false_positive"], 0)
        self.assertEqual(metrics["false_negative"], 0)

    def test_03_brier_score(self):

        self.assertAlmostEqual(
            self.window()["metrics"]["brier_score"],
            0.025,
        )

    def test_04_inverted_predictions(self):

        for row in self.args["records"]:
            row["probability"] = 1 - row["probability"]

        metrics = self.window()["metrics"]

        self.assertEqual(metrics["accuracy"], 0.0)
        self.assertEqual(metrics["roc_auc"], 0.0)

    def test_05_auc_ties(self):

        for row in self.args["records"]:
            row["probability"] = 0.5

        self.assertEqual(
            self.window()["metrics"]["roc_auc"],
            0.5,
        )

    def test_06_future_prediction_excluded(self):

        original = self.assess()

        self.args["records"].append(
            record(
                "F", 0.9, 1,
                predicted="2027-02-01T12:00:00Z",
                available="2027-02-02T12:00:00Z",
            )
        )

        self.assertEqual(original, self.assess())

    def test_07_future_outcome_excluded(self):

        self.args["records"][0]["outcome_available_at"] = (
            "2027-02-02T12:00:00Z"
        )

        window = self.window()

        self.assertEqual(window["matured_count"], 3)
        self.assertEqual(window["pending_count"], 1)

    def test_08_future_label_cannot_change_report(self):

        self.args["records"][0]["outcome_available_at"] = (
            "2027-02-02T12:00:00Z"
        )

        original = self.assess()

        self.args["records"][0]["outcome"] = 0

        self.assertEqual(original, self.assess())

    def test_09_pending_prediction(self):

        self.args["records"].append(
            record("P", 0.7, None, available=None)
        )

        window = self.window()

        self.assertEqual(window["prediction_count"], 5)
        self.assertEqual(window["pending_count"], 1)
        self.assertEqual(window["outcome_coverage"], 0.8)

    def test_10_model_isolation(self):

        original = self.assess()

        self.args["records"].append(
            record("A", 0.9, 0, model="FIXTURE_B")
        )

        self.assertEqual(original, self.assess())

    def test_11_duplicate_prediction_rejected(self):

        self.args["records"].append(
            deepcopy(self.args["records"][0])
        )

        with self.assertRaises(ValueError):
            self.assess()

    def test_12_window_boundary(self):

        self.args["records"].append(
            record(
                "OLD", 0.9, 1,
                predicted="2027-01-01T12:00:00Z",
                available="2027-01-02T12:00:00Z",
            )
        )

        windows = self.assess()["windows"]

        self.assertEqual(windows["30"]["matured_count"], 4)
        self.assertEqual(windows["60"]["matured_count"], 5)

    def test_13_outcome_at_cutoff_included(self):

        self.args["records"][0]["outcome_available_at"] = (
            self.args["as_of"]
        )

        self.assertEqual(
            self.window()["matured_count"],
            4,
        )

    def test_14_insufficient_samples(self):

        window = self.window(minimum_samples=100)

        self.assertEqual(
            window["status"],
            "INSUFFICIENT_EVIDENCE",
        )

    def test_15_insufficient_coverage(self):

        self.args["records"].append(
            record("P", 0.7, None, available=None)
        )

        window = self.window(
            minimum_outcome_coverage=0.90
        )

        self.assertIn(
            "INSUFFICIENT_OUTCOME_COVERAGE",
            window["blockers"],
        )

    def test_16_single_class_auc_unavailable(self):

        for row in self.args["records"]:
            row["outcome"] = 1

        window = self.window()

        self.assertIsNone(window["metrics"]["roc_auc"])

        self.assertIn(
            "INSUFFICIENT_NEGATIVE_OUTCOMES",
            window["blockers"],
        )

    def test_17_empty_records(self):

        window = self.window(records=[])

        self.assertIsNone(window["metrics"]["accuracy"])
        self.assertIsNone(window["metrics"]["brier_score"])
        self.assertIsNone(window["outcome_coverage"])

        self.assertEqual(
            window["status"],
            "INSUFFICIENT_EVIDENCE",
        )

    def test_18_undefined_precision(self):

        for row in self.args["records"]:
            row["probability"] = 0.1

        self.assertIsNone(
            self.window()["metrics"]["precision"]
        )

    def test_19_invalid_probability(self):

        for value in (
            -0.1, 1.1, float("nan"), float("inf"), True
        ):

            with self.subTest(value=value):

                self.args["records"][0]["probability"] = value

                with self.assertRaises(ValueError):
                    self.assess()

    def test_20_invalid_outcome(self):

        for value in (2, -1, True, "1"):

            with self.subTest(value=value):

                self.args["records"][0]["outcome"] = value

                with self.assertRaises(ValueError):
                    self.assess()

    def test_21_outcome_before_prediction(self):

        self.args["records"][0]["outcome_available_at"] = (
            "2027-01-19T12:00:00Z"
        )

        with self.assertRaises(ValueError):
            self.assess()

    def test_22_timezone_required(self):

        with self.assertRaises(ValueError):

            self.assess(
                as_of="2027-01-31T12:00:00"
            )

    def test_23_missing_outcome_timestamp(self):

        self.args["records"][0]["outcome_available_at"] = None

        with self.assertRaises(ValueError):
            self.assess()

    def test_24_invalid_policy(self):

        for changes in (
            {"windows": (0,)},
            {"windows": (30, 30)},
            {"minimum_samples": True},
            {"minimum_class_samples": 0},
            {"minimum_outcome_coverage": 1.1},
            {"classification_threshold": 0},
        ):

            with self.subTest(changes=changes):

                with self.assertRaises(ValueError):
                    self.assess(**changes)

    def test_25_classification_threshold(self):

        metrics = self.window(
            classification_threshold=0.85
        )["metrics"]

        self.assertEqual(metrics["true_positive"], 1)
        self.assertEqual(metrics["false_negative"], 1)

    def test_26_fixture_gate(self):

        with self.assertRaises(PermissionError):
            self.assess(fixture_mode=False)

    def test_27_input_order_invariance(self):

        original = self.assess()

        self.args["records"].reverse()

        self.assertEqual(original, self.assess())

    def test_28_report_fingerprint(self):

        result = self.assess()
        expected = result.pop("report_fingerprint")

        self.assertEqual(expected, _fingerprint(result))

    def test_29_inputs_preserved(self):

        original = deepcopy(self.args)

        self.assess()

        self.assertEqual(original, self.args)

    def test_30_authorizations_closed(self):

        result = self.assess()

        for key, value in result.items():

            if key.endswith("_authorized"):
                self.assertIs(value, False)

        self.assertFalse(result["economic_acceptance"])
        self.assertFalse(result["source_evidence_verified"])
        self.assertFalse(result["model_health_certified"])
        self.assertFalse(result["thresholds_approved"])

    def test_31_complete_evidence(self):

        result = self.assess()

        self.assertTrue(result["evidence_complete"])

        self.assertEqual(
            set(result["windows"]),
            {"30", "60", "90"},
        )

    def test_32_matured_evidence_change(self):

        original = self.assess()

        self.args["records"][0]["outcome"] = 0

        changed = self.assess()

        self.assertNotEqual(
            original["evidence_fingerprint"],
            changed["evidence_fingerprint"],
        )


if __name__ == "__main__":
    unittest.main()
