"""Controlled retraining recommendation acceptance."""

import unittest
from copy import deepcopy

from app.research_model_health import assess_model_health

from app.research_model_retraining_policy import (
    recommend_retraining,
    AUTHORIZATION_FIELDS,
    _fingerprint,
)


def make_records(prefix, predicted, available, bad=False, model_id="FIXTURE_A"):

    probabilities = [0.9, 0.8, 0.2, 0.1]
    outcomes = [1, 1, 0, 0]

    if bad:
        probabilities = [
            1 - value for value in probabilities
        ]

    return [
        {
            "prediction_id": f"{prefix}-{index}",
            "model_id": model_id,
            "predicted_at": predicted,
            "probability": probability,
            "outcome": outcome,
            "outcome_available_at": available,
        }
        for index, (probability, outcome) in enumerate(
            zip(probabilities, outcomes)
        )
    ]


def make_health(
    period=1,
    bad=True,
    drift=False,
    incomplete=False,
    threshold=0.50,
    model_id="FIXTURE_A",
):

    reference = make_records(
        "REF",
        "2027-01-20T12:00:00Z",
        "2027-01-21T12:00:00Z",
        model_id=model_id,
    )

    if period == 1:

        predicted = "2027-02-20T12:00:00Z"
        available = "2027-02-21T12:00:00Z"
        cutoff = "2027-03-02T12:00:00Z"

    elif period == 2:

        predicted = "2027-03-20T12:00:00Z"
        available = "2027-03-21T12:00:00Z"
        cutoff = "2027-04-01T12:00:00Z"

    elif period == 3:

        predicted = "2027-04-20T12:00:00Z"
        available = "2027-04-21T12:00:00Z"
        cutoff = "2027-05-01T12:00:00Z"

    else:
        raise ValueError("Invalid fixture period")

    current = make_records(
        f"CUR-{period}",
        predicted,
        available,
        bad=bad,
        model_id=model_id,
    )

    if incomplete:
        current = current[:1]

    return assess_model_health(
        records=reference + current,
        model_id=model_id,
        reference_as_of="2027-01-31T12:00:00Z",
        current_as_of=cutoff,
        windows=(30,),
        minimum_samples=4,
        minimum_class_samples=2,
        classification_threshold=threshold,
        drift_inputs={
            "reference_features": {
                "RSI": [40.0] * 100,
            },
            "current_features": {
                "RSI": (
                    [70.0] * 100
                    if drift
                    else [40.0] * 100
                ),
            },
            "reference_predictions": [0.5] * 100,
            "current_predictions": [0.5] * 100,
            "expected_features": ["RSI"],
        },
        fixture_mode=True,
    )


class RetrainingPolicyAcceptance(unittest.TestCase):

    def setUp(self):

        self.args = {
            "health_reports": [
                make_health(period=1),
                make_health(period=2),
            ],
            "model_id": "FIXTURE_A",
            "as_of": "2027-04-01T12:00:00Z",
            "fixture_mode": True,
        }

    def assess(self, **changes):

        return recommend_retraining(
            **{**self.args, **changes}
        )

    def test_01_persistent_deterioration(self):

        result = self.assess()

        self.assertEqual(
            result["recommendation"],
            "MANUAL_RETRAINING_REVIEW",
        )

        self.assertTrue(
            result["manual_review_recommended"]
        )

        self.assertEqual(
            result["consecutive_critical_periods"],
            2,
        )

    def test_02_single_critical_period(self):

        result = self.assess(
            health_reports=[make_health(period=2)]
        )

        self.assertEqual(
            result["recommendation"],
            "MONITOR_PERSISTENCE",
        )

    def test_03_healthy_model(self):

        result = self.assess(
            health_reports=[
                make_health(period=2, bad=False)
            ]
        )

        self.assertEqual(
            result["recommendation"],
            "CONTINUE_RESEARCH_MONITORING",
        )

    def test_04_drift_alone(self):

        result = self.assess(
            health_reports=[
                make_health(
                    period=1,
                    bad=False,
                    drift=True,
                ),
                make_health(
                    period=2,
                    bad=False,
                    drift=True,
                ),
            ]
        )

        self.assertEqual(
            result["recommendation"],
            "INVESTIGATE_MODEL_HEALTH",
        )

        self.assertEqual(
            result["consecutive_critical_periods"],
            0,
        )

    def test_05_incomplete_evidence(self):

        result = self.assess(
            health_reports=[
                make_health(
                    period=2,
                    incomplete=True,
                )
            ]
        )

        self.assertEqual(
            result["recommendation"],
            "COLLECT_VALID_EVIDENCE",
        )

    def test_06_critical_incomplete_evidence(self):

        result = self.assess(
            health_reports=[
                make_health(
                    period=2,
                    incomplete=True,
                    drift=True,
                )
            ]
        )

        self.assertEqual(
            result["recommendation"],
            "ESCALATE_INCOMPLETE_CRITICAL_EVIDENCE",
        )

    def test_07_recovery_resets_persistence(self):

        result = self.assess(
            health_reports=[
                make_health(period=1),
                make_health(period=2, bad=False),
                make_health(period=3),
            ],
            as_of="2027-05-01T12:00:00Z",
        )

        self.assertEqual(
            result["consecutive_critical_periods"],
            1,
        )

    def test_08_gap_resets_persistence(self):

        result = self.assess(
            health_reports=[
                make_health(period=1),
                make_health(period=3),
            ],
            as_of="2027-05-01T12:00:00Z",
        )

        self.assertEqual(
            result["consecutive_critical_periods"],
            1,
        )

    def test_09_cooldown_active(self):

        result = self.assess(
            last_retraining_at="2027-01-31T12:00:00Z",
            cooldown_days=90,
        )

        self.assertTrue(result["cooldown_active"])

        self.assertEqual(
            result["recommendation"],
            "DEFER_RETRAINING_REVIEW",
        )

    def test_10_cooldown_expired(self):

        result = self.assess(
            last_retraining_at="2027-01-31T12:00:00Z",
            cooldown_days=30,
        )

        self.assertFalse(result["cooldown_active"])

        self.assertTrue(
            result["manual_review_recommended"]
        )

    def test_11_pre_retraining_evidence_excluded(self):

        result = self.assess(
            last_retraining_at="2027-03-02T12:00:00Z",
            cooldown_days=10,
        )

        self.assertEqual(
            result["eligible_report_count"],
            1,
        )

        self.assertEqual(
            result["consecutive_critical_periods"],
            1,
        )

    def test_12_stale_report(self):

        result = self.assess(
            as_of="2027-04-20T12:00:00Z"
        )

        self.assertTrue(result["latest_report_stale"])

        self.assertEqual(
            result["recommendation"],
            "COLLECT_VALID_EVIDENCE",
        )

    def test_13_future_report_rejected(self):

        with self.assertRaises(ValueError):

            self.assess(
                as_of="2027-03-15T12:00:00Z"
            )

    def test_14_duplicate_report_rejected(self):

        report = make_health(period=2)

        with self.assertRaises(ValueError):

            self.assess(
                health_reports=[report, report]
            )

    def test_15_duplicate_cutoff_rejected(self):

        with self.assertRaises(ValueError):

            self.assess(
                health_reports=[
                    make_health(period=2),
                    make_health(period=2, bad=False),
                ]
            )

    def test_16_model_mismatch_rejected(self):

        with self.assertRaises(ValueError):

            self.assess(model_id="FIXTURE_B")

    def test_17_policy_change_rejected(self):

        with self.assertRaises(ValueError):

            self.assess(
                health_reports=[
                    make_health(period=1),
                    make_health(
                        period=2,
                        threshold=0.60,
                    ),
                ]
            )

    def test_18_report_tampering_rejected(self):

        self.args["health_reports"][0][
            "health_status"
        ] = "HEALTHY"

        with self.assertRaises(ValueError):
            self.assess()

    def test_19_component_tampering_rejected(self):

        report = self.args["health_reports"][0]

        report["drift_report"][
            "overall_status"
        ] = "CRITICAL"

        report.pop("report_fingerprint")

        report["report_fingerprint"] = (
            _fingerprint(report)
        )

        with self.assertRaises(ValueError):
            self.assess()

    def test_20_authorized_input_rejected(self):

        report = self.args["health_reports"][0]

        report["training_authorized"] = True

        report.pop("report_fingerprint")

        report["report_fingerprint"] = (
            _fingerprint(report)
        )

        with self.assertRaises(PermissionError):
            self.assess()

    def test_21_empty_evidence(self):

        result = self.assess(health_reports=[])

        self.assertEqual(
            result["recommendation"],
            "COLLECT_VALID_EVIDENCE",
        )

    def test_22_invalid_policy(self):

        for changes in (
            {"minimum_consecutive_periods": 1},
            {"minimum_consecutive_periods": True},
            {"cooldown_days": 0},
            {"maximum_report_age_days": 0},
            {
                "last_retraining_at":
                "2027-05-01T12:00:00Z"
            },
        ):

            with self.subTest(changes=changes):

                with self.assertRaises(ValueError):
                    self.assess(**changes)

    def test_23_fixture_gate(self):

        with self.assertRaises(PermissionError):

            self.assess(fixture_mode=False)

    def test_24_order_invariance(self):

        original = self.assess()

        self.args["health_reports"].reverse()

        self.assertEqual(original, self.assess())

    def test_25_inputs_preserved(self):

        original = deepcopy(self.args)

        self.assess()

        self.assertEqual(original, self.args)

    def test_26_report_fingerprint(self):

        result = self.assess()

        fingerprint = result.pop(
            "report_fingerprint"
        )

        self.assertEqual(
            fingerprint,
            _fingerprint(result),
        )

    def test_27_authorizations_closed(self):

        result = self.assess()

        for field in AUTHORIZATION_FIELDS:

            self.assertIs(result[field], False)

        for field in (
            "training_executed",
            "retraining_executed",
            "registry_modified",
            "champion_replaced",
        ):

            self.assertIs(result[field], False)

    def test_28_higher_persistence_requirement(self):

        result = self.assess(
            minimum_consecutive_periods=3
        )

        self.assertEqual(
            result["recommendation"],
            "MONITOR_PERSISTENCE",
        )



class LifecycleSafetyAcceptance(unittest.TestCase):

    def setUp(self):
        from hashlib import sha256

        self.artifacts = {
            "FIXTURE_A": b"active-model-fixture",
            "FIXTURE_B": b"rollback-model-fixture",
        }

        self.health = {
            "FIXTURE_A": make_health(period=2),
            "FIXTURE_B": make_health(
                period=2,
                bad=False,
                model_id="FIXTURE_B",
            ),
        }

        def entry(model_id):
            return {
                "model_id": model_id,
                "artifact_sha256": sha256(
                    self.artifacts[model_id]
                ).hexdigest(),
                "health_report_fingerprint":
                    self.health[model_id]["report_fingerprint"],
            }

        self.policy = {
            "active": entry("FIXTURE_A"),
            "rollback": entry("FIXTURE_B"),
            "valid_from": "2027-04-01T12:00:00Z",
            "valid_until": "2027-05-01T12:00:00Z",
            "maximum_report_age_days": 7,
        }

    def assess(self, **changes):
        from app.research_model_retraining_policy import (
            assess_model_lifecycle,
        )

        arguments = {
            "policy": self.policy,
            "expected_policy_fingerprint":
                _fingerprint(self.policy),
            "artifacts": self.artifacts,
            "health_reports": self.health,
            "as_of": "2027-04-01T12:00:00Z",
            "fixture_mode": True,
        }

        arguments.update(changes)

        return assess_model_lifecycle(**arguments)

    def assertSuspended(self, result):
        self.assertEqual(
            result["decision"], "SUSPEND_NEW_EXPOSURE"
        )
        self.assertIsNone(result["selected_model_id"])
        self.assertTrue(result["synthetic_new_exposure_blocked"])

    def test_01_critical_active_selects_healthy_rollback(self):
        result = self.assess()

        self.assertEqual(
            result["decision"],
            "SELECT_ROLLBACK_FOR_SYNTHETIC_REVIEW",
        )
        self.assertEqual(
            result["selected_model_id"], "FIXTURE_B"
        )

    def test_02_healthy_active_retained(self):
        self.health["FIXTURE_A"] = make_health(
            period=2, bad=False
        )

        self.policy["active"]["health_report_fingerprint"] = (
            self.health["FIXTURE_A"]["report_fingerprint"]
        )

        result = self.assess()

        self.assertEqual(
            result["selected_model_id"], "FIXTURE_A"
        )

    def test_03_no_approved_rollback_suspends(self):
        self.policy["rollback"] = None
        del self.artifacts["FIXTURE_B"]
        del self.health["FIXTURE_B"]

        self.assertSuspended(self.assess())

    def test_04_policy_anchor_mismatch(self):
        self.assertSuspended(
            self.assess(
                expected_policy_fingerprint="0" * 64
            )
        )

    def test_05_corrupted_active_artifact(self):
        self.artifacts["FIXTURE_A"] = b"tampered"

        self.assertSuspended(self.assess())

    def test_06_corrupted_rollback_artifact(self):
        self.artifacts["FIXTURE_B"] = b"tampered"

        self.assertSuspended(self.assess())

    def test_07_stale_monitoring_suspends(self):
        self.assertSuspended(
            self.assess(as_of="2027-04-20T12:00:00Z")
        )

    def test_08_retired_model_blocked(self):
        self.policy["rollback"]["model_id"] = "model_v27"

        self.assertSuspended(self.assess())

    def test_09_unhealthy_rollback_suspends(self):
        self.health["FIXTURE_B"] = make_health(
            period=2,
            bad=True,
            model_id="FIXTURE_B",
        )

        self.policy["rollback"]["health_report_fingerprint"] = (
            self.health["FIXTURE_B"]["report_fingerprint"]
        )

        self.assertSuspended(self.assess())

    def test_10_rehashed_health_not_independently_approved(self):
        report = self.health["FIXTURE_B"]

        report["health_status"] = "CRITICAL"
        report.pop("report_fingerprint")
        report["report_fingerprint"] = _fingerprint(report)

        self.assertSuspended(self.assess())

    def test_11_authorization_boundaries(self):
        result = self.assess()

        for field in AUTHORIZATION_FIELDS:
            self.assertIs(result[field], False)

        for field in (
            "model_loaded",
            "registry_modified",
            "champion_replaced",
            "rollback_executed",
            "independent_authority_verified",
        ):
            self.assertIs(result[field], False)

        with self.assertRaises(PermissionError):
            self.assess(fixture_mode=False)


if __name__ == "__main__":
    unittest.main()
