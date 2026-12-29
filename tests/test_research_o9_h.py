"""O9-H targeted synthetic cycle acceptance."""
from copy import deepcopy
from decimal import Decimal as D
from pathlib import Path
import json
import runpy
import tempfile
import unittest

from app import research_o9_h as h

ROOT = Path(__file__).resolve().parents[1]


class Cycle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.path = Path(tmp.name) / "cycle.synthetic.sqlite3"
        desk = runpy.run_path(str(ROOT / "scripts/scanner_desk.py"))
        cfg = cls.cfg = json.loads((ROOT / desk["CAL"]).read_bytes())
        cfg["desk_policy"] = desk["policy"]([
            json.loads((ROOT / "docs" / ("O6_" + k + ".json")).read_bytes())
            for k in ("STRATEGY_PORTFOLIO_CONFIGURATION", "FINAL_RESEARCH_CONFIGURATION_CANDIDATE",
                      "RESEARCH_CONFIGURATION_FREEZE")])
        _, _, cls.e = desk["native"](cfg)
        cls.r = h.cycle(cfg, cls.e, cls.path, fixture_mode=True)
        cls.raw = cls.r["gateway_before_sell_assessment"]["result"]["snapshot"]
        cls.net = cls.r["net"]
        print("O9-H", cls.r["status"], {k:v for k,v in cls.net.items() if k != "transactions"})

    def test_closed(self):
        with self.assertRaises(PermissionError):
            h.cycle(self.cfg, self.e, self.path, fixture_mode=1)
        for k in ("operational_authorization", "economic_acceptance", "observation_clock_started",
                  "broker_connected", "paper_trading_authorized", "live_trading_authorized"):
            self.assertIs(self.r[k], False)

    def test_entry(self):
        e = self.r["entry"]
        self.assertEqual(e["open_positions"], 3)
        self.assertEqual(D(e["cash"]), D("3529.533"))
        self.assertEqual(D(e["unrealized_pnl"]), D("-3.467"))
        self.assertEqual([t["quantity"] for t in e["transactions"]], [32, 20, 30])

    def test_partial_cancel(self):
        o = next(o for o in self.raw["order_book"]["orders"] if o["order_id"] == "GSIMC")
        self.assertEqual((o["status"], o["quantity"]-o["filled_quantity"]), ("CANCELED", 18))
        self.assertFalse(self.raw["reservations"])

    def test_exits(self):
        self.assertEqual([(x["symbol"], x["reason"], x["session"], D(x["reference"]))
                          for x in self.r["exits"]], [
            ("SIMA", "TARGET", 1, D("45.1")), ("SIMB", "STOP_GAP", 2, D("62")),
            ("SIMC", "TIME_EXIT", 10, D("28.5"))])

    def test_marks(self):
        daily = self.r["daily"]
        self.assertEqual([x["open_positions"] for x in daily], [2]+[1]*8+[0])
        self.assertEqual(D(daily[0]["unrealized_pnl"]), D("22.845"))
        for x in daily:
            self.assertEqual(D(x["equity"]), 7000+D(x["realized_pnl"])+D(x["unrealized_pnl"]))

    def test_fees(self):
        self.assertEqual([D(t["assessment"]) for t in self.net["transactions"]],
                         [0, 0, 0, D(".05"), D(".04"), D(".03")])
        self.assertEqual(D(self.net["slippage"]), D("7.0052"))
        self.assertEqual(D(self.raw["ledger"]["cash"])-D(self.net["cash"]), D(".12"))

    def test_pnl(self):
        self.assertEqual(D(self.net["cash"]), D("7064.0748"))
        self.assertEqual(D(self.net["realized_pnl"]), D("64.0748"))
        self.assertEqual(D(self.net["unrealized_pnl"]), 0)
        self.assertEqual([D(t["net_realized"]) for t in self.net["transactions"][3:]],
                         [D("128.3948"), D("-92.61"), D("28.29")])

    def test_reopen(self):
        state = h.g.SyntheticPaperJournal(self.path, fixture_mode=True).recover()
        self.assertEqual(state["command_count"], 13)
        self.assertEqual(state["journal_head"], self.r["journal_head"])
        self.assertEqual(h._net(state["snapshot"]["ledger"]), self.net)

    def test_tampered_cash(self):
        bad = deepcopy(self.raw["ledger"])
        bad["transactions"][-1]["cash_after"] = "7000"
        with self.assertRaises(ValueError):
            h._net(bad)

    def test_duplicate_fee(self):
        bad = deepcopy(self.raw["ledger"])
        bad["transactions"][-1]["commission"] = "0.03"
        with self.assertRaises(ValueError):
            h._net(bad)

    def test_partial_sell_rejected(self):
        bad = deepcopy(self.raw["ledger"])
        bad["transactions"][-1]["position_quantity_after"] = 1
        with self.assertRaises(ValueError):
            h._net(bad)

    def test_ambiguous(self):
        bar = h.Bar("2027-03-17", 41, 46, 38, 41)
        self.assertEqual(h._exit(bar, D(41), 1, self.cfg["desk_policy"][0]),
                         ("AMBIGUOUS_STOP_FIRST", D("38.95")))

    def test_stop_before_time_exit(self):
        bar = h.Bar("2027-03-31", 28, 29, 26, 28)
        self.assertEqual(h._exit(bar, D("27.5"), 10, self.cfg["desk_policy"][0]),
                         ("STOP", D("26.125")))

    def test_bad_scanner(self):
        bad = deepcopy(self.e)
        bad["scanner"]["candidates"].reverse()
        other = self.path.with_name("bad.synthetic.sqlite3")
        with self.assertRaises(ValueError):
            h.cycle(self.cfg, bad, other, fixture_mode=True)
        self.assertFalse(other.exists())
