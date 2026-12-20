"""Only O8-C v1 cases. Prior comparison supplies a synthetic fixture factory."""
from copy import deepcopy
from fractions import Fraction
import json
from pathlib import Path
import unittest
from tests import test_research_champion_comparison as prior
from app import research_champion_policy as m
from app.research_champion_design import review_design

P = json.loads((Path(__file__).resolve().parents[1] /
                "docs/O8_C_VALIDATION_POLICY_V1.json").read_text(encoding="utf-8-sig"))


class Boundaries(unittest.TestCase):
    def decide(self, lo=.0003, hi=.0004, dd="0.02", b=100, c=125, adequate=True, **changes):
        counts = dict(scheduled=120,captured=114,mature=1000,positive=100,negative=900)
        counts.update(changes)
        return m._decision(P,counts,dict(lower=lo,upper=hi),Fraction(dd),b,c,adequate)[0]

    def test_exact_limits(self):
        self.assertEqual(self.decide(),"ACCEPT")

    def test_left_equality(self):
        self.assertEqual(self.decide(lo=.0002),"INCONCLUSIVE")

    def test_right_equality(self):
        self.assertEqual(self.decide(lo=-.01,hi=.0002),"REJECT")

    def test_just_above(self):
        self.assertEqual(self.decide(lo=.000200001),"ACCEPT")

    def test_no_improvement(self):
        self.assertEqual(self.decide(lo=0,hi=0),"REJECT")

    def test_drawdown_breach(self):
        self.assertEqual(self.decide(dd="0.020001"),"REJECT")

    def test_turnover_breach(self):
        self.assertEqual(self.decide(c=126),"REJECT")

    def test_verified_risk_over_shortfall(self):
        self.assertEqual(self.decide(c=126,captured=113),"REJECT")

    def test_zero_baseline(self):
        self.assertEqual(self.decide(b=0,c=0),"INSUFFICIENT_EVIDENCE")

    def test_short_window(self):
        self.assertEqual(self.decide(scheduled=119),"INSUFFICIENT_EVIDENCE")

    def test_capture_shortfall(self):
        self.assertEqual(self.decide(captured=113),"INSUFFICIENT_EVIDENCE")

    def test_label_shortfall(self):
        self.assertEqual(self.decide(mature=999,negative=899),"INSUFFICIENT_EVIDENCE")

    def test_positive_shortfall(self):
        self.assertEqual(self.decide(positive=99,negative=901),"INSUFFICIENT_EVIDENCE")

    def test_negative_shortfall(self):
        self.assertEqual(self.decide(positive=901,negative=99),"INSUFFICIENT_EVIDENCE")

    def test_interval_absent(self):
        self.assertEqual(self.decide(lo=None,hi=None),"INSUFFICIENT_EVIDENCE")

    def test_longer_window_preserves_ratio(self):
        self.assertEqual(self.decide(scheduled=140,captured=114),"INSUFFICIENT_EVIDENCE")

    def test_drawdown_from_initial_capital(self):
        self.assertEqual(m._drawdown([dict(net_fraction=-.1),dict(net_fraction=-.1)]),Fraction(19,100))


class Integrated(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        f = prior.Comparison()
        f.setUp()
        plan = f.design["plan"]
        ids = ["ID%02d"%i for i in range(10)]
        sessions,clocks,scores,closes = [],[],[],[]
        for i,d in enumerate(plan["schedule"]):
            captured = i < 114
            sessions.append(dict(session=d,captured=captured,reason=None if captured else "GAP",
                                 baseline=.1,champion=.125))
            for key in ("opportunities","champion_opportunities"):
                plan[key][i]["security_ids"] = ids.copy() if captured else []
            s = f.e["signals"][i]
            clocks.append({k:s[k] for k in ("session","close_at","decision_at")})
            s["candidates"] = []
            for j,k in enumerate(ids):
                if i<=118:
                    closes.append(dict(session=d,security_id=k,reason=None,
                                       close=100*1.01**i if j<5 else 100))
                if captured:
                    r = dict(security_id=k,probability=j/10,scored_at=d+"T21:01:00Z")
                    scores.append(dict(r,session=d,reason=None))
                    s["candidates"].append(dict(r,symbol=k,momentum_20=.1))
            for arm in ("baseline","champion"):
                row = f.e[arm]["returns"][i]
                row["order"] = sorted(ids,reverse=arm=="champion") if captured else []
                row["net_fraction"] = .001 if arm=="champion" and i else 0
        f.design["expected_plan"] = m.fp(plan)
        design_id = review_design(**f.design,fixture_mode=True)["report_fingerprint"]
        f.e["design_report"] = design_id
        packet = dict(design=design_id,model=m.CHAMPION,unit=f.e["unit"],spec=m.fp(m.SPEC),
                      sessions=clocks,scores=scores)
        cls.fixture = dict(policy=m.POLICY,design=f.design,gates=dict.fromkeys(m.GATES,True),
                           adequate_before_freeze=True,sessions=sessions,packet=packet,
                           history_bars=[dict(session=r["session"],security_id=r["security_id"],
                                              bars=252) for r in scores],
                           outcomes=dict(packet=m.fp(packet),closes=closes),evidence=f.e)

    def setUp(self):
        self.b = deepcopy(self.fixture)

    def result(self,**kw):
        args = dict(policy=P,bundle=self.b,expected_bundle=m.fp(self.b),fixture_mode=True)
        return m.review_policy(**dict(args,**kw))

    def check(self,decision,**kw):
        r = self.result(**kw)
        self.assertEqual(r["fixture_decision"],decision,r["reasons"])
        return r

    def test_end_to_end(self):
        r = self.check("ACCEPT")
        self.assertEqual(r["audit"]["counts"],dict(scheduled=120,captured=114,mature=1140,
                                                    positive=570,negative=570))
        self.assertEqual(set(r["audit"]["intervals"]),{"5","10","20"})
        self.assertFalse(any(r["authorization_gates"].values()))
        self.assertIsNone(r["operational_verdict"])
        for k in ("observation_clock_started","dataset_approved","economic_acceptance",
                  "operational_authorization","promotion_authorized","training_authorized"):
            self.assertIs(r[k],False)

    def test_replay(self):
        r = self.result()
        self.assertEqual(r,self.result())
        self.assertEqual(self.b,self.fixture)
        self.assertEqual(r.pop("report_fingerprint"),m.fp(r))

    def test_fixture_only(self):
        with self.assertRaises(ValueError):
            self.result(fixture_mode=1)

    def test_anchor(self):
        self.check("BLOCKED",expected_bundle="0"*64)

    def test_policy_rehash(self):
        altered = dict(P,margin_bps_per_session=1)
        self.b["policy"] = m.fp(altered)
        self.check("BLOCKED",policy=altered)

    def test_all_gates(self):
        self.b["sessions"][1]["champion"] = 2
        for key in m.GATES:
            self.b["gates"][key] = False
            self.assertEqual(self.check("BLOCKED")["reasons"],[key])
            self.b["gates"][key] = True

    def test_no_override(self):
        self.b["operational_authorization"] = True
        self.check("BLOCKED")

    def test_adequacy_separate(self):
        self.b["adequate_before_freeze"] = False
        self.check("INSUFFICIENT_EVIDENCE")

    def test_score_disagreement(self):
        self.b["evidence"]["signals"][0]["candidates"][0]["probability"] = .01
        self.check("BLOCKED")

    def test_missing_score(self):
        self.b["packet"]["scores"][0].update(probability=None,scored_at=None,reason="ABSENT")
        self.b["outcomes"]["packet"] = m.fp(self.b["packet"])
        self.b["evidence"]["signals"][0]["candidates"][0].update(probability=None,scored_at=None)
        self.check("INSUFFICIENT_EVIDENCE")

    def test_price_gap(self):
        self.b["outcomes"]["closes"][1].update(close=None,reason="GAP")
        self.check("INSUFFICIENT_EVIDENCE")

    def test_missing_valuation(self):
        self.b["evidence"]["baseline"]["returns"].pop()
        self.check("INSUFFICIENT_EVIDENCE")

    def test_duplicate_valuation(self):
        rows = self.b["evidence"]["baseline"]["returns"]
        rows[2] = rows[1]
        self.check("BLOCKED")

    def test_cost_mismatch(self):
        self.b["evidence"]["champion"]["execution"] = "0"*64
        self.check("BLOCKED")

    def test_unexplained_capture_gap(self):
        self.b["sessions"][-1]["reason"] = ""
        self.check("BLOCKED")

    def test_risk_from_returns(self):
        self.b["evidence"]["champion"]["returns"][1]["net_fraction"] = -.021
        self.assertIn("DRAWDOWN",self.check("REJECT")["reasons"])

    def test_turnover_from_sessions(self):
        self.b["sessions"][-1]["champion"] = .126
        self.assertIn("TURNOVER",self.check("REJECT")["reasons"])

    def test_short_feature_history(self):
        self.b["history_bars"][0]["bars"] = 251
        self.check("BLOCKED")

    def test_duplicate_history(self):
        self.b["history_bars"][0] = self.b["history_bars"][1]
        self.check("BLOCKED")
