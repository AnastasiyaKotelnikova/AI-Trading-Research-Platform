import unittest
from copy import deepcopy
from hashlib import sha256
import json
from tests import test_research_challenger_comparison as previous
from app.research_challenger_comparison import compare_three_fixtures
from app.research_challenger_governance import review_governance_fixture, fp


class Governance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        seed = previous.ThreeArm()
        seed.setUp()
        args = deepcopy(seed.args)
        args.pop("fixture_mode")
        args["expected_challenger"] = fp(seed.c)
        econ = compare_three_fixtures(**args, fixture_mode=True)
        end = args["design"]["plan"]["schedule"][-1] + "T23:59:59Z"
        disposition = dict(status="RESEARCH_EXPERIMENT_CLOSED_ECONOMIC_ACCEPTANCE_NOT_GRANTED",
            research_only=True, research_experiment_closed=True, research_model_promotion="REJECTED",
            production_champion="model_v33", october_holdout_preserved=True,
            economic_results=dict(economic_acceptance=False))
        for field in ("production_champion_revalidated production_champion_replacement "
                      "production_dataset_replacement additional_model_fitting_authorized "
                      "additional_experiment_optimization_authorized paper_trading_approved "
                      "production_promotion live_trading professional_backtesting_production_acceptance "
                      "october_reserved_evaluation").split():
            disposition[field] = False
        cp = dict(registry=b"Date,Model,Status\n2025-01-01,model_v33,Champion\n",
                  champion=b"fixture only", disposition=json.dumps(disposition).encode())
        h = dict(status="SYNTHETIC_MODEL_HEALTH_COMPLETE", model_id="model_v33",
                 reference_as_of="2024-01-01T00:00:00Z", current_as_of=end,
                 health_status="HEALTHY", drift_status="NORMAL", evidence_complete=True,
                 recommendation="CONTINUE_RESEARCH_MONITORING", fixture_mode=True, research_only=True)
        p = dict(status="SYNTHETIC_MODEL_VERSION_COMPARISON_COMPLETE", champion_id="model_v33",
                 alternative_id=econ["candidate_id"], as_of=end, comparison_mode="CHALLENGER",
                 evidence_complete=True, recommendation="MANUAL_CHALLENGER_REVIEW",
                 checks=dict(auc_improvement=True, f1_non_regression=True,
                             accuracy_non_regression=True, brier_non_regression=True),
                 fixture_mode=True, research_only=True)
        cls.seed = args, cp, dict(checkpoint={k:sha256(v).hexdigest() for k,v in cp.items()},
                                  comparison=econ["report_fingerprint"], health=h, predictive=p)

    def setUp(self):
        self.args, self.cp, self.e = deepcopy(self.seed)
        self.h, self.p = self.e["health"], self.e["predictive"]

    def review(self, mode=True, anchor=None):
        return review_governance_fixture(comparison=self.args, checkpoint=self.cp, evidence=self.e,
            expected_evidence=fp(self.e) if anchor is None else anchor, fixture_mode=mode)

    def denied(self, **kw):
        with self.assertRaises(ValueError):
            self.review(**kw)

    def test_manual_only(self):
        self.assertEqual(self.review()["fixture_decision"], "MANUAL_CHALLENGER_REVIEW")

    def test_retain(self):
        self.p["checks"]["auc_improvement"] = False
        self.p["recommendation"] = "RETAIN_CHAMPION"
        self.assertEqual(self.review()["fixture_decision"], "RETAIN_CHAMPION")

    def test_warning(self):
        self.h.update(health_status="WARNING", drift_status="WARNING",
                      recommendation="REVIEW_MODEL_DETERIORATION")
        self.assertEqual(self.review()["fixture_decision"], "REVIEW_MODEL_DETERIORATION")

    def test_critical_with_gaps(self):
        self.h.update(health_status="CRITICAL", drift_status="CRITICAL",
                      recommendation="ESCALATE_FOR_MANUAL_REVIEW", evidence_complete=False)
        self.assertEqual(self.review()["fixture_decision"], "ESCALATE_FOR_MANUAL_REVIEW")

    def test_insufficient(self):
        self.p.update(checks={}, evidence_complete=False, recommendation="COLLECT_VALID_EVIDENCE")
        self.assertEqual(self.review()["fixture_decision"], "INSUFFICIENT_EVIDENCE")

    def test_health_gap(self):
        self.h.update(health_status="INSUFFICIENT_EVIDENCE", evidence_complete=False,
                      recommendation="COLLECT_VALID_EVIDENCE")
        self.assertEqual(self.review()["fixture_decision"], "INSUFFICIENT_EVIDENCE")

    def test_replay(self):
        r = self.review()
        self.assertEqual(r, self.review())
        self.assertEqual((self.args,self.cp,self.e), self.seed)
        self.assertEqual(r.pop("report_fingerprint"), fp(r))

    def test_no_authority(self):
        r = self.review()
        self.assertIsNone(r["model_selected"])
        self.assertEqual(r["formal_decision"], "DEFERRED")
        for key in ("promotion_authorized rollback_authorized training_authorized retraining_authorized "
                    "replacement_authorized operational_authorization registry_modified economic_acceptance "
                    "paper_trading_authorized live_trading_authorized observation_clock_started").split():
            self.assertIs(r[key], False)

    def test_nonfixture(self):
        self.denied(mode=1)

    def test_anchor(self):
        self.denied(anchor="0"*64)

    def test_checkpoint(self):
        self.cp["champion"] = b"changed"
        self.denied()

    def test_wrong_champion_reanchored(self):
        self.cp["registry"] = self.cp["registry"].replace(b"v33", b"v27")
        self.e["checkpoint"]["registry"] = sha256(self.cp["registry"]).hexdigest()
        self.denied()

    def test_wrong_comparison(self):
        self.e["comparison"] = "0"*64
        self.denied()

    def test_rollback_injection(self):
        self.p["comparison_mode"] = "ROLLBACK_CANDIDATE"
        self.denied()

    def test_identity(self):
        self.p["alternative_id"] = "fixture_challenger_other"
        self.denied()

    def test_cutoff(self):
        self.p["as_of"] = "2024-01-01T00:00:00Z"
        self.denied()

    def test_injected_permission(self):
        self.e["promotion_authorized"] = True
        self.denied()

    def test_drift_conflict(self):
        self.h["drift_status"] = "CRITICAL"
        self.denied()

    def test_false_recommendation(self):
        self.p["checks"]["auc_improvement"] = False
        self.denied()

    def test_boolean_required(self):
        self.p["checks"]["auc_improvement"] = 1
        self.denied()
