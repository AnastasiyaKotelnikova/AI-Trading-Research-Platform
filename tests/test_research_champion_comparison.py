"""Only generated values. Prior tests supply a factory, never a suite."""
import ast
from copy import deepcopy
from math import ceil, isfinite
from pathlib import Path
import unittest
import numpy as np

from tests import test_research_champion_design as previous
from app import research_champion_comparison as m
from app.research_prospective_protocol import protocol_fingerprint as fp


def source(name):
    path = Path(__file__).resolve().parents[1] / "app" / ("research_" + name + ".py")
    return ast.parse(path.read_text(encoding="utf-8-sig"))


class Comparison(unittest.TestCase):
    def setUp(self):
        f = previous.Review()
        f.setUp()
        b, p = f.base, f.plan
        b["strategy"].update(signal_formula=m.FORMULA, ranking_formula=m.BASE_ORDER,
                             tie_break_rule="SYMBOL_ASC")
        b["execution"].update(m.CONVENTIONS)
        p.update(baseline=fp(b), intervention=fp(m.INTERVENTION), analysis=fp(m.ANALYSIS))
        for inventory in (p["opportunities"], p["champion_opportunities"]):
            for item in inventory:
                item["security_ids"].append("FIX3")
            inventory[-1]["security_ids"] = []
        self.design = dict(baseline=b, plan=p, prior_uses=f.history, expected_baseline=fp(b),
                           expected_plan=fp(p), expected_history=fp(f.history))
        review = m.review_design(**self.design, fixture_mode=True)
        self.e = dict(design_report=review["report_fingerprint"], model=m.CHAMPION,
                      unit=m.SCORE_UNIT, signals=[])
        for arm in ("baseline", "champion"):
            self.e[arm] = dict(arm=arm, execution=fp(b["execution"]), returns=[])
        for i, item in enumerate(p["opportunities"]):
            d = item["session"]
            rows = [dict(security_id=k, symbol=s, momentum_20=v, probability=q,
                         scored_at=d+"T21:01:00Z") for k,s,v,q in
                    zip(item["security_ids"], ["ZZ","AA","BB"], [.2,.2,.1], [.6,.6,.7])]
            self.e["signals"].append(dict(session=d, close_at=d+"T21:00:00Z",
                                          decision_at=d+"T21:02:00Z", candidates=rows))
            for arm, order in (("baseline", ["FIX2","FIX1","FIX3"]),
                               ("champion", ["FIX3","FIX2","FIX1"])):
                self.e[arm]["returns"].append(dict(session=d, order=order if rows else [],
                                                    net_fraction=0.0))
        self.rows = self.e["signals"][0]["candidates"]
        self.ledger = self.e["champion"]["returns"]

    def compare(self, **kw):
        args = dict(design=self.design, evidence=self.e, fixture_mode=True,
                    expected_evidence=fp(self.e))
        return m.compare_fixture(**dict(args, **kw))

    def reject(self, **kw):
        with self.assertRaises(ValueError):
            self.compare(**kw)

    def test_stability_and_no_permissions(self):
        before = deepcopy((self.design,self.e))
        r = self.compare()
        self.assertEqual(self.compare(), r)
        self.assertEqual(before, (self.design,self.e))
        self.assertEqual(r.pop("report_fingerprint"), fp(r))
        for key in ("training_authorized", "execution_authorized", "prediction_authorized",
                    "economic_acceptance", "operational_authorization", "observation_clock_started"):
            self.assertIs(r[key], False)

    def test_orders_and_empty_session(self):
        r = self.compare()
        self.assertEqual((r["sessions"], r["changed_order_sessions"]), (120,119))
        self.assertEqual(r["orders"][-1]["champion"], [])
        self.assertEqual(r["orders"][0]["champion"], ["FIX3","FIX2","FIX1"])

    def test_native_baseline(self):
        expr, = [n.value for n in ast.walk(source("prospective_signals"))
                 if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                 and n.targets[0].id == "ranked"]
        rows = eval(compile(ast.Expression(expr), "baseline", "eval"),
                    {"eligible":self.rows, "__builtins__":{"sorted":sorted}})
        self.assertEqual([r["security_id"] for r in rows], self.compare()["orders"][0]["baseline"])

    def test_bootstrap_reference(self):
        env = dict(np=np, ceil=ceil, isfinite=isfinite)
        for n in source("economic_integration").body:
            if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name):
                key = n.targets[0].id
                if key in ("PORTFOLIOS","PRIMARY_BLOCK_LENGTH","BLOCK_LENGTHS",
                           "REPLICATIONS","CONFIDENCE_LEVEL","RANDOM_SEED"):
                    env[key] = ast.literal_eval(n.value)
            if isinstance(n, ast.FunctionDef) and n.name in (
                    "_require_fixture","_number","_return_matrix","moving_block_uncertainty"):
                exec(compile(ast.Module([n], []), "reference", "exec"), env)
        data = {name: [((i*(j+3))%17-8)/1000 for i in range(43)]
                for j,name in enumerate(env["PORTFOLIOS"])}
        ref = env["moving_block_uncertainty"](data, fixture_mode=True)["results"]
        delta = np.array(data["MOMENTUM"]) - np.array(data["SPY"])
        for k in (5,10,20):
            r = m._interval(delta,k)
            target = ref[str(k)]["intervals"]["MOMENTUM_MINUS_SPY"]
            for key in ("lower","upper"):
                self.assertAlmostEqual(r[key],target[key+"_bound"],places=14)
            self.assertEqual(r["replications"],10000)

    def test_all_tied_identical_returns(self):
        for s,r,b in zip(self.e["signals"],self.ledger,self.e["baseline"]["returns"]):
            for row in s["candidates"]:
                row["probability"] = 0
            r["order"] = b["order"].copy()
        report = self.compare()
        self.assertEqual(report["changed_order_sessions"],0)
        self.assertEqual(report["intervals"]["10"]["upper"],0)

    def test_unrounded_score(self):
        self.rows[0]["probability"] += 1e-10
        self.ledger[0]["order"] = ["FIX3","FIX1","FIX2"]
        self.assertEqual(self.compare()["orders"][0]["champion"][1],"FIX1")

    def test_cost_only_supplied_difference(self):
        self.ledger[1]["net_fraction"] = -.001
        self.assertAlmostEqual(self.compare()["mean_daily_net_difference"],-.001/120)

    def test_baseline_only_loss(self):
        self.e["baseline"]["returns"][2]["net_fraction"] = -.02
        self.assertAlmostEqual(self.compare()["mean_daily_net_difference"],.02/120)

    def test_short_sample(self):
        self.assertIsNone(m._interval(np.zeros(39),20)["lower"])

    def test_guard(self):
        self.reject(fixture_mode=1)

    def test_anchor(self):
        self.reject(expected_evidence="0"*64)

    def test_design_swap(self):
        self.e["design_report"] = "1"*64
        self.reject()

    def test_analysis_swap(self):
        p = self.design["plan"]
        p["analysis"] = "e"*64
        self.design["expected_plan"] = fp(p)
        with self.assertRaisesRegex(ValueError,"Unbound proposal"):
            self.compare()

    def test_model_swap(self):
        self.e["model"] = "a"*64
        self.reject()

    def test_mixed_units(self):
        self.e["unit"] = "PERCENT"
        self.reject()

    def test_missing_score(self):
        del self.rows[0]["probability"]
        self.reject()

    def test_bad_score(self):
        for q in (False,None,1.01,-.01,float("inf"),"0.5"):
            self.rows[0]["probability"] = q
            self.reject()

    def test_identity_substitution(self):
        self.rows[0]["security_id"] = "FIX4"
        self.reject()

    def test_duplicate_symbol(self):
        self.rows[0]["symbol"] = "AA"
        self.reject()

    def test_nonpositive(self):
        self.rows[2]["momentum_20"] = 0
        self.reject()

    def test_future_score(self):
        self.rows[0]["scored_at"] = self.e["signals"][1]["close_at"]
        self.reject()

    def test_preclose(self):
        self.rows[0]["scored_at"] = self.rows[0]["scored_at"].replace("21:01","20:59")
        self.reject()

    def test_cost_anchor(self):
        self.e["champion"]["execution"] = "1"*64
        self.reject()

    def test_swapped_arm(self):
        self.e["baseline"] = self.e["champion"]
        self.reject()

    def test_missing_valuation(self):
        self.ledger.pop()
        self.reject()

    def test_replaced_date(self):
        self.ledger[1]["session"] = self.ledger[0]["session"]
        self.reject()

    def test_order_mismatch(self):
        self.ledger[0]["order"].reverse()
        self.reject()

    def test_invalid_return(self):
        self.ledger[0]["net_fraction"] = -1
        self.reject()

    def test_extra_outcome(self):
        self.rows[0]["future_label"] = 1
        self.reject()
