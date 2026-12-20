import unittest
from copy import deepcopy
from tests import test_research_champion_comparison as prior
from app import research_champion_diagnostics as m
from app.research_prospective_protocol import protocol_fingerprint as fp


class Diagnostics(unittest.TestCase):
    def setUp(self):
        f = prior.Comparison()
        f.setUp()
        self.design = f.design
        p = f.design["plan"]
        self.days = p["schedule"]
        for inventory in (p["opportunities"],p["champion_opportunities"]):
            for i, item in enumerate(inventory):
                item["security_ids"] = ["A","B","C","D"] if i == 0 else (
                    ["A"] if i >= 115 else [])
        self.design["expected_plan"] = fp(p)
        report = m.review_design(**self.design,fixture_mode=True)
        clocks = [dict(session=d, close_at=d+"T21:00:00Z", decision_at=d+"T21:02:00Z")
                  for d in self.days]
        self.s = [dict(session=o["session"],security_id=k,reason=None,
                       probability=dict(A=.9,B=.8,C=.4,D=.1)[k],
                       scored_at=o["session"]+"T21:01:00Z")
                  for o in p["opportunities"] for k in o["security_ids"]]
        self.p = dict(design=report["report_fingerprint"],model=m.CHAMPION,unit=m.SCORE_UNIT,
                      spec=fp(m.SPEC),sessions=clocks,scores=self.s)
        self.c = [dict(session=d,security_id=k,reason=None,
                       close=104 if i==5 and k in "AC" else 100)
                  for k in "ABCD" for i,d in enumerate(self.days[:6])]

    def run_case(self,**kw):
        out = dict(packet=fp(self.p), closes=self.c)
        args = dict(design=self.design, packet=self.p, expected_packet=fp(self.p),
                    outcomes=out, expected_outcomes=fp(out), fixture_mode=True)
        return m.review_predictions(**dict(args,**kw))

    def reject(self,**kw):
        with self.assertRaises(ValueError):
            self.run_case(**kw)

    def test_manual_metrics(self):
        r = self.run_case()["metrics"]
        self.assertEqual(r["prevalence"],.5)
        self.assertEqual(r["roc_auc"],.75)
        self.assertAlmostEqual(r["average_precision"],5/6)
        self.assertAlmostEqual(r["brier"],.255)

    def test_immature_inventory(self):
        r = self.run_case()
        self.assertEqual((r["opportunities"],r["paired_count"]),(9,4))
        self.assertEqual(r["immature"],[[d,"A"] for d in self.days[-5:]])

    def test_exact_terminal_boundary(self):
        self.c[5]["close"] = 103
        self.assertEqual(self.run_case()["metrics"]["prevalence"],.25)

    def test_exact_path_boundary(self):
        self.c[2]["close"] = 95
        self.assertEqual(self.run_case()["metrics"]["prevalence"],.25)

    def test_one_class(self):
        self.c[5]["close"] = self.c[17]["close"] = 100
        metrics = self.run_case()["metrics"]
        self.assertIsNone(metrics["roc_auc"])
        self.assertIsNone(metrics["average_precision"])
        self.assertIsNotNone(metrics["brier"])

    def test_ties(self):
        for row in self.s:
            row["probability"] = .5
        r = self.run_case()["metrics"]
        self.assertEqual((r["roc_auc"],r["average_precision"]),(.5,.5))
        self.assertEqual(r["calibration"][5]["count"],4)

    def test_endpoints_and_empty_bin(self):
        self.s[0]["probability"],self.s[3]["probability"] = 1,0
        bins = self.run_case()["metrics"]["calibration"]
        self.assertEqual((bins[9]["mean_score"],bins[0]["mean_score"]),(1,0))
        self.assertIsNone(bins[1]["frequency"])

    def test_explicit_absence(self):
        self.s[0].update(probability=None,scored_at=None,reason="NO_FEATURE")
        r = self.run_case()
        self.assertIsNone(r["metrics"])
        self.assertEqual(r["score_coverage"],8/9)

    def test_close_gap(self):
        self.c[1].update(close=None,reason="UNAVAILABLE")
        r = self.run_case()
        self.assertIsNone(r["metrics"])
        self.assertEqual(r["incomplete_labels"],[[self.days[0],"A"]])

    def test_slide_refused(self):
        self.c[1]["session"] = self.days[6]
        self.reject()

    def test_tail_refused(self):
        self.c.append(dict(self.c[0],session=self.days[-1]))
        self.reject()

    def test_duplicate_close(self):
        self.c[0] = self.c[1]
        self.reject()

    def test_identity(self):
        self.s[0]["security_id"] = "OTHER"
        self.reject()

    def test_invalid_score(self):
        for value in (True,-1,1.1,None):
            self.s[0]["probability"] = value
            self.reject()

    def test_clock(self):
        self.s[0]["scored_at"] = self.days[0]+"T21:03:00Z"
        self.reject()

    def test_missing_tail_score_row(self):
        self.s.pop()
        self.reject()

    def test_close_invalid(self):
        self.c[1]["close"] = 0
        self.reject()

    def test_spec(self):
        self.p["spec"] = "0"*64
        self.reject()

    def test_outcome_anchor(self):
        self.reject(expected_outcomes="1"*64)

    def test_packet_anchor(self):
        self.reject(expected_packet="2"*64)

    def test_guard(self):
        self.reject(fixture_mode=1)

    def test_reproducible_closed(self):
        before = deepcopy((self.p,self.c,self.design))
        r = self.run_case()
        self.assertEqual(r,self.run_case())
        self.assertEqual(before,(self.p,self.c,self.design))
        self.assertEqual(r.pop("report_fingerprint"),fp(r))
        for name in ("dataset_approved","prediction_authorized","training_authorized",
                     "operational_authorization","economic_acceptance","observation_clock_started"):
            self.assertIs(r[name],False)

    def add_signal(self,i):
        p = self.design["plan"]
        for inventory in (p["opportunities"],p["champion_opportunities"]):
            inventory[i]["security_ids"] = ["A"]
        self.design["expected_plan"] = fp(p)
        self.p["design"] = m.review_design(**self.design,fixture_mode=True)["report_fingerprint"]
        self.s.append(dict(self.s[0],session=self.days[i],scored_at=self.days[i]+"T21:01:00Z"))
        for d in self.days[i:i+6]:
            if d not in self.days[:6]:
                self.c.append(dict(self.c[0],session=d))

    def test_overlapping_gap(self):
        self.add_signal(1)
        self.c[2].update(close=None,reason="GAP")
        r = self.run_case()
        self.assertEqual(r["incomplete_labels"],[[d,"A"] for d in self.days[:2]])
        self.assertIsNone(r["metrics"])

    def test_last_mature(self):
        self.add_signal(114)
        self.c[-1]["close"] = 104
        r = self.run_case()
        self.assertEqual(r["paired_count"],5)
        self.assertEqual(r["metrics"]["prevalence"],.6)
