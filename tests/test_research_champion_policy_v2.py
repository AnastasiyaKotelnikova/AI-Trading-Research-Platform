'''O8-D V2 targeted synthetic acceptance.'''

from copy import deepcopy
from pathlib import Path
import json
import unittest

from app.research_champion_policy_v2 import (
    review_policy_v2, fp
)
from app.research_champion_statistics_v2 import (
    adjusted_statistics, POLICY_V2
)
from tests import test_research_champion_policy as prior

P = json.loads(
    (Path(__file__).resolve().parents[1] /
     "docs/O8_D_VALIDATION_POLICY_V2.json")
    .read_text(encoding="utf-8")
)


class TestAdjustedStatistics(unittest.TestCase):

    def evaluate(self, values, **changes):
        args = dict(
            policy=P,
            differences=values,
            expected_differences=fp(values),
            fixture_mode=True
        )
        return adjusted_statistics(
            **dict(args, **changes)
        )

    def test_policy_fingerprint(self):
        self.assertEqual(fp(P), POLICY_V2)

    def test_all_checkpoints(self):
        for n in (120, 240, 480):
            with self.subTest(n=n):
                r = self.evaluate([.001] * n)
                self.assertEqual(r["sessions"], n)
                self.assertEqual(r["confidence"], 59/60)

                for interval in r["intervals"].values():
                    self.assertAlmostEqual(
                        interval["lower"], .001
                    )
                    self.assertAlmostEqual(
                        interval["upper"], .001
                    )

    def test_deterministic_replay(self):
        values = [.001, -.001, .0003] * 40
        self.assertEqual(
            self.evaluate(values),
            self.evaluate(values)
        )

    def test_unscheduled_checkpoint(self):
        with self.assertRaises(ValueError):
            self.evaluate([.001] * 121)

    def test_wrong_anchor(self):
        with self.assertRaises(ValueError):
            self.evaluate(
                [.001] * 120,
                expected_differences="0" * 64
            )

    def test_fixture_only(self):
        with self.assertRaises(ValueError):
            self.evaluate(
                [.001] * 120,
                fixture_mode=False
            )

    def test_policy_tampering(self):
        altered = deepcopy(P)
        altered["statistical_control"]["seed"] = 43

        with self.assertRaises(ValueError):
            self.evaluate(
                [.001] * 120,
                policy=altered
            )

    def test_nonfinite_values(self):
        values = [.001] * 120
        values[0] = float("inf")

        with self.assertRaises(
            (ValueError, TypeError, ArithmeticError)
        ):
            self.evaluate(values)

    def test_no_statistical_authority(self):
        r = self.evaluate([.001] * 120)

        self.assertIsNone(r["economic_decision"])
        self.assertFalse(r["statistical_adequacy_verified"])
        self.assertFalse(r["operational_authorization"])


class TestIntegratedV2(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from datetime import date, timedelta

        prior.Integrated.setUpClass()
        cls.fixture = deepcopy(prior.Integrated.fixture)

        cls.schedule = list(
            cls.fixture["design"]["plan"]["schedule"]
        )

        day = date.fromisoformat(cls.schedule[-1])

        while len(cls.schedule) < 480:
            day += timedelta(days=1)

            if (
                day.weekday() < 5
                and not day.isoformat().startswith("2026-10")
            ):
                cls.schedule.append(day.isoformat())

    def setUp(self):
        self.bundle = deepcopy(self.fixture)

    def evaluate(self, **changes):
        bundles = [self.bundle]

        args = dict(
            policy=P,
            schedule=self.schedule,
            expected_schedule=fp(self.schedule),
            bundles=bundles,
            expected_bundles=fp(bundles),
            fixture_mode=True
        )

        return review_policy_v2(
            **dict(args, **changes)
        )

    def test_initial_acceptance(self):
        r = self.evaluate()

        self.assertEqual(
            r["fixture_decision"], "ACCEPT",
            r["reasons"]
        )
        self.assertEqual(
            r["checkpoint_history"][0]["checkpoint"],
            120
        )
        self.assertEqual(
            r["statistics"]["confidence"], 59/60
        )

    def test_economic_rejection(self):
        for row in self.bundle["evidence"]["champion"]["returns"]:
            row["net_fraction"] = 0

        r = self.evaluate()

        self.assertEqual(
            r["fixture_decision"], "REJECT",
            r["reasons"]
        )

    def test_verified_risk_rejection(self):
        self.bundle["sessions"][-1]["champion"] = .126
        r = self.evaluate()

        self.assertEqual(
            r["fixture_decision"], "REJECT"
        )
        self.assertIn("TURNOVER", r["reasons"])

    def test_adequacy_shortfall(self):
        self.bundle["adequate_before_freeze"] = False
        r = self.evaluate()

        self.assertEqual(
            r["fixture_decision"], "CONTINUE"
        )
        self.assertIn("ADEQUACY", r["reasons"])

    def test_wrong_bundle_anchor(self):
        r = self.evaluate(
            expected_bundles="0" * 64
        )
        self.assertEqual(
            r["fixture_decision"], "BLOCKED"
        )

    def test_wrong_schedule_anchor(self):
        r = self.evaluate(
            expected_schedule="0" * 64
        )
        self.assertEqual(
            r["fixture_decision"], "BLOCKED"
        )

    def test_failed_parent_gate(self):
        self.bundle["gates"]["independent"] = False
        r = self.evaluate()

        self.assertEqual(
            r["fixture_decision"], "BLOCKED"
        )

    def test_replay(self):
        self.assertEqual(
            self.evaluate(), self.evaluate()
        )

    def test_no_input_mutation(self):
        before = deepcopy(self.bundle)
        self.evaluate()
        self.assertEqual(self.bundle, before)

    def test_no_operational_authority(self):
        r = self.evaluate()

        for key in (
            "statistical_adequacy_verified",
            "economic_acceptance",
            "dataset_approved",
            "access_authorized",
            "prediction_authorized",
            "training_authorized",
            "promotion_authorized",
            "execution_authorized",
            "operational_authorization",
            "observation_clock_started"
        ):
            self.assertIs(r[key], False, key)

        self.assertIsNone(r["operational_verdict"])

    def test_terminal_continuation_rejected(self):
        bundles = [
            self.bundle,
            deepcopy(self.bundle)
        ]

        r = self.evaluate(
            bundles=bundles,
            expected_bundles=fp(bundles)
        )

        self.assertEqual(
            r["fixture_decision"], "BLOCKED"
        )
