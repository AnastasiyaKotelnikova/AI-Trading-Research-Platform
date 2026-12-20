from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tests import test_research_challenger_governance as prior
from app.research_challenger_governance import review_governance_fixture, fp
from app.research_o9_offline import offline_profile, review_offline_snapshot
from app.research_paper_gateway import SyntheticPaperGateway, MODE, closed_policy
from app.research_paper_persistence import SyntheticPaperJournal
from app.position_sizing import CapitalProtectionLimits
from app.research_execution_costs import ExecutionCostConfig
from app import research_o10_offline as engine

digest = engine.digest


class Automation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prior.Governance.setUpClass()
        args, cp, e = deepcopy(prior.Governance.seed)
        cls.day = e["health"]["current_as_of"][:10]
        e["predictive"]["checks"]["auc_improvement"] = False
        e["predictive"]["recommendation"] = "RETAIN_CHAMPION"
        gov = dict(comparison=args, checkpoint=cp, evidence=e, expected_evidence=fp(e))
        cls.normal = cls.paper(False)
        cls.halted = cls.paper(True)
        cls.seed = dict(governance=gov, recovery=cls.normal,
            plan=dict(scope="SYNTHETIC_ONLY",due_utc=cls.day+"T23:59:58Z",
                      deadline_utc=cls.day+"T23:59:59Z",max_age_seconds=60),
            observation=dict(as_of=cls.day+"T23:59:59Z",source_at=cls.day+"T23:58:59Z",
                             provider_status="OK"))

    @classmethod
    def paper(cls, halt):
        with TemporaryDirectory() as folder:
            limits = CapitalProtectionLimits(max_positions=5, max_position_pct=100,
                max_trade_risk_pct=100,max_portfolio_risk_pct=100,max_exposure_pct=100,max_sector_pct=100)
            j = SyntheticPaperJournal.create(Path(folder)/"o10.synthetic.sqlite3", initial_cash="7000",
                limits=limits,cost_config=ExecutionCostConfig(buy_slippage_bps=10,
                sell_slippage_bps=10,commission_per_share="0.01"),as_of=cls.day+"T23:59:55Z",
                o9_cap=1000,fixture_mode=True)
            gateway = SyntheticPaperGateway(journal=j,authorization_policy=closed_policy(),fixture_mode=True)
            if halt:
                gateway.dispatch(dict(request_id="STOP",mode=MODE,operation="halt_new_exposure",
                    arguments=dict(timestamp=cls.day+"T23:59:56Z",reason="FIXTURE_STOP")),
                    expected_head=j.recover()["journal_head"])
            r = j.recover()
            return dict(profile=offline_profile(fixture_mode=True),expected_head=r["journal_head"],
                expected_policy=r["snapshot"]["safety"]["policy_fingerprint"],
                response=gateway.dispatch(dict(request_id="REC",mode=MODE,operation="recover",arguments={}),
                                          expected_head=r["journal_head"]))

    def setUp(self):
        self.a = deepcopy(self.seed)
        self.o = self.a["observation"]
        self.p = self.a["plan"]
        self.h = self.a["governance"]["evidence"]["health"]
        self.pin()

    def pin(self):
        g = self.a["governance"]
        g["expected_evidence"] = fp(g["evidence"])
        gov = review_governance_fixture(**g,fixture_mode=True)
        rec = review_offline_snapshot(**self.a["recovery"],fixture_mode=True)
        self.a.update(expected_plan=digest(self.p),expected_observation=digest(self.o),
            expected_components=digest(dict(governance=gov["report_fingerprint"],
                                            recovery=rec["report_fingerprint"])))
        self.history = dict(days=[self.a],expected_schedule=digest([digest(self.p)]),fixture_mode=True)

    def review(self):
        return engine.replay_day(**self.a,fixture_mode=True)

    def blocked(self):
        with self.assertRaises((ValueError,PermissionError)):
            self.review()

    def test_boundary(self):
        self.assertEqual(self.review()["status"],"FIXTURE_COMPLETE")

    def test_preview_only(self):
        r = self.review()
        self.assertEqual(r["operational_decision"],"BLOCKED")
        self.assertIs(r["operational_authorization"],False)
        self.assertTrue(all(v is False for k,v in r.items() if k.endswith("_authorized")))

    def test_nonfixture(self):
        with self.assertRaises(PermissionError):
            engine.replay_day(**self.a,fixture_mode=1)

    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError,"Duplicate"):
            engine.replay_history(**dict(self.history,days=[self.a,self.a]))

    def test_schedule_gap(self):
        with self.assertRaisesRegex(ValueError,"Schedule"):
            engine.replay_history(**dict(self.history,expected_schedule="0"*64))

    def test_outside_window(self):
        self.p["deadline_utc"]=self.day+"T23:59:58.500Z"
        self.pin()
        self.blocked()

    def test_age_boolean(self):
        self.p["max_age_seconds"]=True
        self.pin()
        self.blocked()

    def test_plan_replacement(self):
        self.p["max_age_seconds"]=100
        self.blocked()

    def test_stale(self):
        self.o["source_at"]=self.day+"T23:58:58Z"
        self.pin()
        self.assertIn("STALE_SOURCE",self.review()["reasons"])

    def test_future(self):
        self.o["source_at"]=self.day+"T23:59:59.001Z"
        self.pin()
        self.blocked()

    def test_timeout(self):
        self.o.update(provider_status="TIMEOUT",source_at=None)
        self.pin()
        self.assertIn("PROVIDER_TIMEOUT",self.review()["reasons"])

    def test_failure(self):
        self.o.update(provider_status="FAILED",source_at=None)
        self.pin()
        self.assertEqual(self.review()["status"],"REVIEW_REQUIRED")

    def test_unknown_status(self):
        self.o["provider_status"]="UNKNOWN"
        self.pin()
        self.blocked()

    def test_observation_substitution(self):
        self.o["source_at"]=self.o["as_of"]
        self.blocked()

    def test_critical(self):
        self.h.update(health_status="CRITICAL",drift_status="CRITICAL",
                      recommendation="ESCALATE_FOR_MANUAL_REVIEW")
        self.pin()
        r=self.review()
        self.assertIn("HEALTH_CRITICAL",r["reasons"])
        self.assertIs(r["retraining_authorized"],False)

    def test_warning(self):
        self.h.update(health_status="WARNING",drift_status="WARNING",
                      recommendation="REVIEW_MODEL_DETERIORATION")
        self.pin()
        self.assertIn("HEALTH_WARNING",self.review()["reasons"])

    def test_incomplete(self):
        self.h.update(health_status="INSUFFICIENT_EVIDENCE",evidence_complete=False,
                      recommendation="COLLECT_VALID_EVIDENCE")
        self.pin()
        self.assertIn("INCOMPLETE_EVIDENCE",self.review()["reasons"])

    def test_challenger(self):
        p=self.a["governance"]["evidence"]["predictive"]
        p["checks"]["auc_improvement"]=True
        p["recommendation"]="MANUAL_CHALLENGER_REVIEW"
        self.pin()
        self.assertIn("MANUAL_CHALLENGER_REVIEW",self.review()["reasons"])

    def test_halt(self):
        self.a["recovery"]=deepcopy(self.halted)
        self.pin()
        self.assertIn("EXPOSURE_BLOCKED",self.review()["reasons"])

    def test_recovery_substitution(self):
        self.a["recovery"]=deepcopy(self.halted)
        self.blocked()

    def test_no_nested_authority(self):
        self.a["governance"]["fixture_mode"]=False
        self.blocked()

    def test_dashboard(self):
        r=self.review()
        self.assertIn("Operational use blocked",r["html"])
        self.assertIn("reserved_cash",r["html"])
        self.assertEqual(r.pop("report_fingerprint"),digest(r))

    def test_replay(self):
        initial=deepcopy(self.a)
        self.assertEqual(self.review(),self.review())
        self.assertEqual(self.a,initial)

    def test_restore(self):
        archive,head=engine.backup_fixture(**self.history)
        with TemporaryDirectory() as directory:
            path=Path(directory)/"fixture.json"
            path.write_bytes(archive)
            restored=engine.restore_fixture(archive=path.read_bytes(),expected_head=head,**self.history)
            self.assertEqual(restored,engine.replay_history(**self.history))

    def test_truncation(self):
        archive,head=engine.backup_fixture(**self.history)
        with self.assertRaisesRegex(ValueError,"Restore"):
            engine.restore_fixture(archive=archive[:-1],expected_head=head,**self.history)

    def test_stale_head(self):
        archive,_=engine.backup_fixture(**self.history)
        with self.assertRaisesRegex(ValueError,"Restore"):
            engine.restore_fixture(archive=archive,expected_head="0"*64,**self.history)

    def test_replaced_inputs(self):
        archive,head=engine.backup_fixture(**self.history)
        self.o.update(provider_status="FAILED",source_at=None)
        self.pin()
        with self.assertRaisesRegex(ValueError,"Restore"):
            engine.restore_fixture(archive=archive,expected_head=head,**self.history)
