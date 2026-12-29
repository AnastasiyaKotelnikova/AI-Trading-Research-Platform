"""Targeted offline acceptance for the fixed O9-G Scanner Desk sample."""
import json
from pathlib import Path
import runpy
import tempfile
import unittest

from app import research_o9_g as g

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    return json.loads((ROOT / name).read_bytes())


class DeskReservations(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "g.synthetic.sqlite3"
        desk = runpy.run_path(str(ROOT / "scripts/scanner_desk.py"))
        cfg = self.cfg = load(desk["CAL"])
        cfg["desk_policy"] = desk["policy"]([load("docs/O6_" + k + ".json") for k in (
            "STRATEGY_PORTFOLIO_CONFIGURATION", "FINAL_RESEARCH_CONFIGURATION_CANDIDATE",
            "RESEARCH_CONFIGURATION_FREEZE")])
        _, _, self.e = desk["native"](cfg)

    def run_fixture(self):
        return g.reserve(self.cfg, self.e, self.path, fixture_mode=True)

    def reject(self):
        with self.assertRaises(ValueError):
            self.run_fixture()
        self.assertFalse(self.path.exists())

    def test_reservations_and_restart(self):
        response, report, book = self.run_fixture()
        orders = response["result"]["snapshot"]["order_book"]["orders"]
        self.assertEqual([(o["symbol"], o["quantity"]) for o in orders],
                         [("SIMA", 32), ("SIMB", 20), ("SIMC", 48)])
        self.assertTrue(all(o["status"] == "ACCEPTED" and o["side"] == "BUY"
                            and o["filled_quantity"] == 0 and
                            o["created_at"] == "2027-03-17T13:30:00.000000Z" for o in orders))
        self.assertTrue(all(r["modeled_stop_risk"] <= 70 for r in book["decisions"]))
        self.assertEqual(report["command_count"], 3)
        self.assertEqual(report["metrics"]["reserved_cash"], "3965.962")
        self.assertEqual(report["metrics"]["available_cash"], "3034.038")
        self.assertFalse(report["observation_clock_started"])
        self.assertFalse(report["operational_authorization"])
        self.assertFalse(response["external_orders_submitted"])
        print("O9-G reconciled", report["metrics"])

    def test_fixture_gate(self):
        with self.assertRaises(PermissionError):
            g.reserve(self.cfg, self.e, self.path)
        self.assertFalse(self.path.exists())

    def test_rank_substitution(self):
        self.e["scanner"]["candidates"][0]["symbol"] = "SIMD"
        self.reject()

    def test_permission_injection(self):
        self.e["scanner"]["paper_trading_authorized"] = True
        self.reject()

    def test_wrong_open(self):
        self.cfg["verified_synthetic_calendar"]["schedule"][50]["opens_at"] = self.e["decision"]
        self.reject()

    def test_missing_price(self):
        with self.assertRaises(ValueError):
            g.prepare(self.cfg, self.e, g.OPEN[:-1])

    def test_policy_change(self):
        self.cfg["desk_policy"][0]["max_trade_risk_weight"] = 0.02
        self.reject()

    def test_input_drift(self):
        self.e["histories"]["SIMA"][-1]["volume"] += 1
        self.reject()

    def test_restart_mid_batch(self):
        setup, commands, _ = g.prepare(self.cfg, self.e)
        j = g.SyntheticPaperJournal.create(self.path, **setup)
        profile = g.offline_profile(fixture_mode=True)
        old = j.recover()["journal_head"]
        g.gateway(j, profile).dispatch(commands[0], expected_head=old)
        saved = j.recover()
        j = g.SyntheticPaperJournal(self.path, fixture_mode=True)
        gw = g.gateway(j, profile)
        with self.assertRaises(ValueError):
            gw.dispatch(commands[1], expected_head=old)
        duplicate = gw.dispatch(commands[0], expected_head=saved["journal_head"])
        self.assertEqual(duplicate["result"]["status"], "ALREADY_COMMITTED")
        self.assertEqual(j.recover(), saved)
        for cmd in commands[1:]:
            gw.dispatch(cmd, expected_head=j.recover()["journal_head"])
        self.assertEqual(j.recover()["command_count"], 3)
        self.assertEqual(len(j.recover()["snapshot"]["reservations"]), 3)
