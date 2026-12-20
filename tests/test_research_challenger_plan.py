from copy import deepcopy
import unittest
from tests import test_research_champion_comparison as prior
from app import research_challenger_plan as engine

fp = engine.fp


class ChallengerPlan(unittest.TestCase):
    def setUp(self):
        fixture = prior.Comparison()
        fixture.setUp()
        self.design = deepcopy(fixture.design)
        parent = engine.review_design(**self.design, fixture_mode=True)
        self.r = dict(scope="SYNTHETIC_ONLY", design_report=parent["report_fingerprint"],
                      candidate_id="fixture_challenger_a", registered_on="2025-04-01",
                      specification={k: fp({"fixture": k}) for k in
                                     ("algorithm", "features", "label", "selection_rule")},
                      development=[dict(session="2025-01-06", features_as_of="2025-01-03",
                                        label_available_on="2025-01-13",
                                        source="GENERATED_FIXTURE")])

    def review(self, mode=True, anchor=None):
        return engine.review_challenger_plan(
            design=self.design, registration=self.r,
            expected_registration=fp(self.r) if anchor is None else anchor,
            fixture_mode=mode)

    def blocked(self):
        with self.assertRaises(ValueError):
            self.review()

    def test_replay_and_no_mutation(self):
        original = deepcopy((self.design, self.r))
        report = self.review()
        self.assertEqual(report, self.review())
        self.assertEqual(report["status"], "SYNTHETIC_PLAN_REVIEWED")
        self.assertEqual(report.pop("report_fingerprint"), fp(report))
        self.assertEqual(original, (self.design, self.r))

    def test_no_authority(self):
        report = self.review()
        for key in ("training_authorized", "prediction_authorized", "promotion_authorized",
                    "replacement_authorized", "rollback_authorized", "collection_authorized",
                    "execution_authorized", "observation_clock_started",
                    "operational_authorization", "provenance_verified",
                    "independent_freeze_verified"):
            self.assertIs(report[key], False)

    def test_nonfixture(self):
        with self.assertRaises(ValueError):
            self.review(mode=1)

    def test_wrong_parent(self):
        self.r["design_report"] = "0"*64
        self.blocked()

    def test_parent_plan_tampering(self):
        self.design["plan"]["schedule"][0] = "2001-01-01"
        with self.assertRaises((ValueError, AssertionError)):
            self.review()

    def test_champion_identity(self):
        self.r["candidate_id"] = "model_v33"
        self.blocked()

    def test_substitution(self):
        anchor = fp(self.r)
        self.r["specification"]["features"] = "a"*64
        with self.assertRaises(ValueError):
            self.review(anchor=anchor)

    def test_outcome_injection(self):
        self.r["evaluation_f1"] = 0.99
        self.blocked()

    def test_invalid_digest(self):
        self.r["specification"]["label"] = "0"*64
        self.blocked()

    def test_late_freeze(self):
        self.r["registered_on"] = self.design["plan"]["schedule"][0]
        self.blocked()

    def test_feature_leakage(self):
        self.r["development"][0]["features_as_of"] = "2025-01-07"
        self.blocked()

    def test_immature_label(self):
        self.r["development"][0]["label_available_on"] = self.r["registered_on"]
        self.blocked()

    def test_reserved_source(self):
        self.r["development"][0]["source"] = "O7_OUTCOMES"
        self.blocked()

    def test_reserved_interval(self):
        self.r["registered_on"] = "2027-01-01"
        self.r["development"][0].update(features_as_of="2026-09-30",
            session="2026-10-01", label_available_on="2026-11-02")
        with self.assertRaisesRegex(ValueError, "Reserved October"):
            self.review()

    def test_duplicate_session(self):
        self.r["development"] *= 2
        self.blocked()

    def test_empty_inventory(self):
        self.r["development"] = []
        self.blocked()
