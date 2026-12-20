from copy import deepcopy
import unittest
from tests import test_research_challenger_plan as registration_tests
from tests import test_research_champion_comparison as prior
from app.research_challenger_comparison import compare_three_fixtures, fp


class ThreeArm(unittest.TestCase):
    def setUp(self):
        seed = registration_tests.ChallengerPlan()
        seed.setUp()
        f = prior.Comparison()
        f.setUp()
        self.e = deepcopy(f.e)
        self.r = deepcopy(seed.r)
        self.r["design_report"] = self.e["design_report"]
        self.c = dict(registration=fp(self.r), candidate_id=self.r["candidate_id"],
                      parent_evidence=fp(self.e), unit=self.e["unit"],
                      execution=self.e["baseline"]["execution"],
                      signals=[dict(session=s["session"], scores=[
                          {k: row[k] for k in ("security_id", "probability", "scored_at")}
                          for row in s["candidates"]]) for s in self.e["signals"]],
                      returns=deepcopy(self.e["champion"]["returns"]))
        self.args = dict(design=f.design, registration=self.r, expected_registration=fp(self.r),
                         evidence=self.e, expected_evidence=fp(self.e), challenger=self.c,
                         fixture_mode=True)

    def run_review(self, **changes):
        args = dict(self.args, expected_challenger=fp(self.c))
        args.update(changes)
        return compare_three_fixtures(**args)

    def blocked(self, **changes):
        with self.assertRaises(ValueError):
            self.run_review(**changes)

    def test_paired_arithmetic(self):
        for arm, value in (("baseline", 0.0001), ("champion", 0.0003)):
            for row in self.e[arm]["returns"]:
                row["net_fraction"] = value
        for row in self.c["returns"]:
            row["net_fraction"] = 0.0008
        self.c["parent_evidence"] = fp(self.e)
        result = self.run_review(expected_evidence=fp(self.e))
        for pair, expected in (("champion_minus_baseline", .0002),
                               ("challenger_minus_baseline", .0007),
                               ("challenger_minus_champion", .0005)):
            d = result["differences"][pair]
            self.assertAlmostEqual(d["mean"], expected)
            self.assertEqual(len(d["daily"]), result["sessions"])
            for value in d["daily"]:
                self.assertAlmostEqual(value, expected)

    def test_replay_and_no_mutation(self):
        original = deepcopy(self.args)
        report = self.run_review()
        self.assertEqual(report, self.run_review())
        self.assertEqual(original, self.args)
        self.assertEqual(report.pop("report_fingerprint"), fp(report))

    def test_tied_scores_reproduce_baseline(self):
        for signal, row, base in zip(self.c["signals"], self.c["returns"],
                                     self.e["baseline"]["returns"]):
            for score in signal["scores"]:
                score["probability"] = .5
            row["order"] = deepcopy(base["order"])
        self.assertEqual(self.run_review()["changed_order_sessions"]["baseline"], 0)

    def test_no_authority(self):
        r = self.run_review()
        self.assertIsNone(r["model_selected"])
        self.assertEqual(r["inference"], "DESCRIPTIVE_ONLY")
        for k in ("execution_verified", "economic_acceptance", "training_authorized",
                  "promotion_authorized", "replacement_authorized", "rollback_authorized",
                  "prediction_authorized", "collection_authorized", "execution_authorized",
                  "observation_clock_started", "operational_authorization"):
            self.assertIs(r[k], False)

    def test_nonfixture(self):
        self.blocked(fixture_mode=1)

    def test_anchor(self):
        self.blocked(expected_challenger="0"*64)

    def test_parent_alteration(self):
        self.e["baseline"]["returns"][0]["net_fraction"] = .234567
        self.blocked()

    def test_wrong_registration(self):
        self.c["registration"] = "0"*64
        self.blocked()

    def test_candidate_substitution(self):
        self.c["candidate_id"] = "fixture_challenger_b"
        self.blocked()

    def test_execution_mismatch(self):
        self.c["execution"] = "0"*64
        self.blocked()

    def test_unit_mismatch(self):
        self.c["unit"] = "PERCENT"
        self.blocked()

    def test_truncated_ledger(self):
        self.c["returns"].pop()
        self.blocked()

    def test_wrong_day(self):
        self.c["signals"][0]["session"] = "1900-01-01"
        self.blocked()

    def scores(self):
        return next(s["scores"] for s in self.c["signals"] if s["scores"])

    def test_missing_score(self):
        self.scores().pop()
        self.blocked()

    def test_duplicate_score(self):
        rows = self.scores()
        rows.append(deepcopy(rows[0]))
        self.blocked()

    def test_future_score(self):
        self.scores()[0]["scored_at"] = "2099-01-01T00:00:00Z"
        self.blocked()

    def test_invalid_probability(self):
        self.scores()[0]["probability"] = 1.01
        self.blocked()

    def test_order_mismatch(self):
        self.c["returns"][0]["order"] = ["UNKNOWN"]
        self.blocked()

    def test_invalid_return(self):
        self.c["returns"][0]["net_fraction"] = -1
        self.blocked()
