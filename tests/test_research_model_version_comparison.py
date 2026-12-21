"""Paired model-version comparison acceptance."""

import unittest
from copy import deepcopy

from app.research_model_version_comparison import (
    compare_model_versions,
    AUTHORIZATION_FIELDS,
    DEFAULT_POLICY,
    _fingerprint,
)


def make_records(
    champion=(0.2, 0.8, 0.7, 0.3),
    alternative=(0.9, 0.8, 0.2, 0.1),
):

    records = []

    for model, probabilities in (
        ("FIXTURE_CHAMPION", champion),
        ("FIXTURE_ALTERNATIVE", alternative),
    ):

        for index, (probability, outcome) in enumerate(
            zip(probabilities, (1, 1, 0, 0))
        ):

            records.append({
                "prediction_id": f"P-{index}",
                "model_id": model,
                "predicted_at": "2027-03-20T12:00:00Z",
                "probability": probability,
                "outcome": outcome,
                "outcome_available_at": (
                    "2027-03-21T12:00:00Z"
                ),
            })

    return records


class ModelVersionComparisonAcceptance(unittest.TestCase):

    def setUp(self):

        self.args = {
            "records": make_records(),
            "champion_id": "FIXTURE_CHAMPION",
            "alternative_id": "FIXTURE_ALTERNATIVE",
            "as_of": "2027-04-01T12:00:00Z",
            "window_days": 30,
            "minimum_samples": 4,
            "minimum_class_samples": 2,
            "fixture_mode": True,
        }

    def assess(self, **changes):

        return compare_model_versions(
            **{**self.args, **changes}
        )

    def test_01_improved_challenger(self):

        result = self.assess()

        self.assertEqual(
            result["recommendation"],
            "MANUAL_CHALLENGER_REVIEW",
        )

        self.assertTrue(result["manual_review_recommended"])
        self.assertTrue(all(result["checks"].values()))

    def test_02_rollback_review(self):

        result = self.assess(
            comparison_mode="ROLLBACK_CANDIDATE"
        )

        self.assertEqual(
            result["recommendation"],
            "MANUAL_ROLLBACK_REVIEW",
        )

        self.assertFalse(result["rollback_executed"])
        self.assertFalse(result["rollback_authorized"])

    def test_03_equal_models_retained(self):

        result = self.assess(
            records=make_records(
                champion=(0.9, 0.8, 0.2, 0.1)
            )
        )

        self.assertEqual(
            result["recommendation"],
            "RETAIN_CHAMPION",
        )

    def test_04_worse_challenger_retained(self):

        result = self.assess(
            records=make_records(
                alternative=(0.1, 0.2, 0.8, 0.9)
            )
        )

        self.assertEqual(
            result["recommendation"],
            "RETAIN_CHAMPION",
        )

    def test_05_auc_improvement_cannot_hide_brier_regression(self):

        result = self.assess(
            records=make_records(
                champion=(0.49, 0.51, 0.52, 0.48),
                alternative=(0.10, 0.10, 0.05, 0.05),
            )
        )

        self.assertTrue(result["checks"]["auc_improvement"])
        self.assertFalse(result["checks"]["brier_non_regression"])

        self.assertEqual(
            result["recommendation"],
            "RETAIN_CHAMPION",
        )

    def test_06_f1_regression_blocks_review(self):

        result = self.assess(
            records=make_records(
                champion=(0.49, 0.51, 0.52, 0.48),
                alternative=(0.40, 0.40, 0.30, 0.30),
            )
        )

        self.assertFalse(result["checks"]["f1_non_regression"])

        self.assertEqual(
            result["recommendation"],
            "RETAIN_CHAMPION",
        )

    def test_07_accuracy_regression_blocks_review(self):

        result = self.assess(
            records=make_records(
                champion=(0.9, 0.8, 0.7, 0.1),
                alternative=(0.4, 0.4, 0.3, 0.2),
            )
        )

        self.assertFalse(
            result["checks"]["accuracy_non_regression"]
        )

        self.assertEqual(
            result["recommendation"],
            "RETAIN_CHAMPION",
        )

    def test_08_missing_pair_rejected(self):

        self.args["records"].pop()

        with self.assertRaises(ValueError):
            self.assess()

    def test_09_label_mismatch_rejected(self):

        self.args["records"][4]["outcome"] = 0

        with self.assertRaises(ValueError):
            self.assess()

    def test_10_prediction_timestamp_mismatch(self):

        self.args["records"][4]["predicted_at"] = (
            "2027-03-19T12:00:00Z"
        )

        with self.assertRaises(ValueError):
            self.assess()

    def test_11_outcome_timestamp_mismatch(self):

        self.args["records"][4]["outcome_available_at"] = (
            "2027-03-22T12:00:00Z"
        )

        with self.assertRaises(ValueError):
            self.assess()

    def test_12_outcome_availability_mismatch(self):

        self.args["records"][4]["outcome_available_at"] = (
            "2027-04-02T12:00:00Z"
        )

        with self.assertRaises(ValueError):
            self.assess()

    def test_13_future_outcomes_excluded(self):

        for index in (0, 4):

            self.args["records"][index][
                "outcome_available_at"
            ] = "2027-04-02T12:00:00Z"

        result = self.assess()

        self.assertEqual(result["paired_matured_count"], 3)

        self.assertEqual(
            result["recommendation"],
            "COLLECT_VALID_EVIDENCE",
        )

    def test_14_future_labels_do_not_change_report(self):

        for index in (0, 4):

            self.args["records"][index][
                "outcome_available_at"
            ] = "2027-04-02T12:00:00Z"

        original = self.assess()

        self.args["records"][0]["outcome"] = 0

        self.assertEqual(original, self.assess())

    def test_15_future_predictions_excluded(self):

        original = self.assess()

        future = deepcopy(self.args["records"][0])

        future["prediction_id"] = "FUTURE"
        future["predicted_at"] = "2027-04-02T12:00:00Z"
        future["outcome_available_at"] = (
            "2027-04-03T12:00:00Z"
        )

        self.args["records"].append(future)

        self.assertEqual(original, self.assess())

    def test_16_duplicate_prediction_rejected(self):

        self.args["records"].append(
            deepcopy(self.args["records"][0])
        )

        with self.assertRaises(ValueError):
            self.assess()

    def test_17_same_model_rejected(self):

        with self.assertRaises(ValueError):

            self.assess(
                alternative_id="FIXTURE_CHAMPION"
            )

    def test_18_unexpected_model_rejected(self):

        self.args["records"][0]["model_id"] = "UNKNOWN"

        with self.assertRaises(ValueError):
            self.assess()

    def test_19_insufficient_samples(self):

        result = self.assess(minimum_samples=100)

        self.assertFalse(result["evidence_complete"])

        self.assertEqual(
            result["recommendation"],
            "COLLECT_VALID_EVIDENCE",
        )

    def test_20_single_class_evidence(self):

        for row in self.args["records"]:
            row["outcome"] = 1

        result = self.assess()

        self.assertFalse(result["evidence_complete"])

    def test_21_empty_evidence(self):

        result = self.assess(records=[])

        self.assertEqual(result["paired_prediction_count"], 0)

        self.assertEqual(
            result["recommendation"],
            "COLLECT_VALID_EVIDENCE",
        )

    def test_22_invalid_policy(self):

        for policy in (
            {},
            {
                **DEFAULT_POLICY,
                "minimum_auc_improvement": 0,
            },
            {
                **DEFAULT_POLICY,
                "maximum_f1_regression": -0.01,
            },
            {
                **DEFAULT_POLICY,
                "maximum_brier_regression": float("nan"),
            },
        ):

            with self.subTest(policy=policy):

                with self.assertRaises(ValueError):

                    self.assess(
                        comparison_policy=policy
                    )

    def test_23_invalid_mode(self):

        with self.assertRaises(ValueError):

            self.assess(comparison_mode="AUTO_PROMOTE")

    def test_24_fixture_gate(self):

        with self.assertRaises(PermissionError):
            self.assess(fixture_mode=False)

    def test_25_order_invariance(self):

        original = self.assess()

        self.args["records"].reverse()

        self.assertEqual(original, self.assess())

    def test_26_input_preservation(self):

        original = deepcopy(self.args)

        self.assess()

        self.assertEqual(original, self.args)

    def test_27_report_fingerprint(self):

        result = self.assess()

        fingerprint = result.pop("report_fingerprint")

        self.assertEqual(fingerprint, _fingerprint(result))

    def test_28_authorizations_closed(self):

        result = self.assess()

        for field in AUTHORIZATION_FIELDS:
            self.assertIs(result[field], False)

        for field in (
            "model_binaries_loaded",
            "training_executed",
            "champion_replaced",
            "rollback_executed",
            "registry_modified",
            "artifact_identity_verified",
            "rollback_target_verified",
            "independent_evaluation_verified",
            "statistical_superiority_established",
        ):

            self.assertIs(result[field], False)

    def test_29_matched_sample_counts(self):

        result = self.assess()

        self.assertEqual(result["paired_prediction_count"], 4)
        self.assertEqual(result["paired_matured_count"], 4)

        for key in (
            "champion_performance",
            "alternative_performance",
        ):

            self.assertEqual(
                result[key]["windows"]["30"]["matured_count"],
                4,
            )

    def test_30_worse_rollback_candidate_rejected(self):

        result = self.assess(
            comparison_mode="ROLLBACK_CANDIDATE",
            records=make_records(
                alternative=(0.1, 0.2, 0.8, 0.9)
            ),
        )

        self.assertEqual(
            result["recommendation"],
            "RETAIN_CHAMPION",
        )

        self.assertFalse(result["rollback_authorized"])


if __name__ == "__main__":
    unittest.main()
