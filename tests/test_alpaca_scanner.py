"""SQLite to prospective scanner, using only the new integration cases."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_alpaca_adjustments import case
from test_alpaca_window_store import detached
from app import research_alpaca_scanner as scanner

provider = scanner.provider
store = scanner.store
bridge = scanner.actions.adjustments.bridge


class Scanner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.samples = {}
        for name, day, flat in [("first",provider.DAYS[0],False),
                                ("clean",provider.DAYS[1],False),("flat",provider.DAYS[1],True)]:
            path = cls.root/(name+".alpaca.synthetic.sqlite3")
            head = store.create(path,fixture_mode=True)
            receipt = bridge.append(path, **detached(day,flat),expected_head=head,fixture_mode=True)
            data = provider.fixture(day, "flat" if flat else "clean", fixture_mode=True)
            args = dict(expected_head=receipt["head"], receipt=receipt, expected_scenario=None,
                        ledger=data["ledger"], expected_ledger=data["expected_ledger"],fixture_mode=True)
            cls.samples[name] = (path.read_bytes(),args)
        for event in ("forward_splits","reverse_splits","cash_dividends"):
            path=cls.root/(event+".alpaca.synthetic.sqlite3")
            raw,args=cls.samples["flat"]
            path.write_bytes(raw)
            saved=scanner.actions.append(path,expected_head=args["expected_head"],
                                         receipt=args["receipt"],**case(event))
            cls.samples[event]=(path.read_bytes(),dict(expected_head=args["expected_head"],
                receipt=args["receipt"],expected_scenario=saved["scenario_anchor"],fixture_mode=True))

    def load(self, name):
        raw, args = self.samples[name]
        path = self.root/"review.alpaca.synthetic.sqlite3"
        path.write_bytes(raw)
        return path, deepcopy(args)

    def result(self, name):
        p,args=self.load(name)
        r=scanner.scan(p,**args)["report"]
        self.assertEqual(p.read_bytes(),self.samples[name][0])
        self.assertEqual(r["native_eligible_symbols"],[])
        self.assertFalse(any(v for k,v in r.items() if k.endswith(("_authorized","_authorization"))))
        self.assertFalse(r["observation_clock_started"])
        self.assertFalse(r["economic_session_valid"])
        self.assertNotIn("candidates",r)
        return r

    def test_first_window(self):
        with patch.object(provider.v2,"_generate",side_effect=AssertionError):
            r=self.result("first")
        self.assertEqual(r["status"],"SESSION_BLOCKED")
        self.assertEqual(len(r["pending_dates"]),33)
        self.assertIn("2026-11-12",r["pending_dates"])

    def test_order(self):
        r=self.result("clean")
        self.assertEqual(r["ranked_symbols"],["SIMB","SIMA"])
        self.assertEqual(r["status"],"SYNTHETIC_RANKED")

    def test_indicators(self):
        rows={x["symbol"]:x for x in self.result("clean")["indicators"]}
        self.assertAlmostEqual(rows["SIMA"]["momentum_20"],69/49-1)
        self.assertAlmostEqual(rows["SIMA"]["sma20"],59.5)
        self.assertAlmostEqual(rows["SIMA"]["sma50"],44.5)
        self.assertEqual(rows["SIMA"]["average_dollar_volume_20"],11900000)

    def test_flat(self):
        r=self.result("flat")
        self.assertEqual(r["status"],"NO_CANDIDATES")
        self.assertEqual(r["ranked_symbols"],[])

    def check_event(self,event):
        with patch.object(provider,"review",side_effect=AssertionError), patch.object(
                provider.v2,"_generate",side_effect=AssertionError):
            r=self.result(event)
        self.assertEqual(r["status"],"SESSION_BLOCKED")
        self.assertEqual(r["adjustments"]["SIMA"]["changed_sessions"],48)
        self.assertEqual(r["adjustments"]["SIMB"]["changed_sessions"],0)
        self.assertEqual(r["ranked_symbols"],[])
        self.assertEqual(r["indicators"],[])

    def test_split(self): self.check_event("forward_splits")
    def test_reverse(self): self.check_event("reverse_splits")
    def test_cash(self): self.check_event("cash_dividends")

    def test_hidden_scenario(self):
        p,_=self.load("forward_splits")
        with self.assertRaisesRegex(ValueError,"inventory"): scanner.scan(p,**self.samples["flat"][1])

    def test_missing_scenario(self):
        p,_=self.load("flat")
        with self.assertRaisesRegex(ValueError,"inventory"): scanner.scan(p,**self.samples["forward_splits"][1])

    def test_wrong_event_anchor(self):
        p,a=self.load("cash_dividends")
        a["expected_scenario"]="bad"
        with self.assertRaises(ValueError): scanner.scan(p,**a)

    def test_mixed(self):
        p,a=self.load("cash_dividends")
        with self.assertRaises(ValueError): scanner.scan(p,ledger=b"x",**a)

    def test_ledger_substitution(self):
        p,a=self.load("clean")
        b=self.samples["flat"][1]
        a.update(ledger=b["ledger"],expected_ledger=b["expected_ledger"])
        with self.assertRaises(ValueError): scanner.scan(p,**a)

    def test_stale(self):
        p,a=self.load("clean")
        a["expected_head"]=store.EMPTY
        with self.assertRaises(ValueError): scanner.scan(p,**a)

    def test_index(self):
        p,a=self.load("clean")
        with store.db._connection(p,writable=True) as c:
            c.execute("UPDATE bars SET data='[]'")
        with self.assertRaises(ValueError): scanner.scan(p,**a)

    def test_lock(self):
        p,a=self.load("clean")
        a["fixture_mode"]=1
        with self.assertRaises(PermissionError): scanner.scan(p,**a)

    def test_replay(self):
        p,a=self.load("clean")
        r=scanner.scan(p,**a)
        self.assertEqual(scanner.replay(p,expected_report=r["report_fingerprint"],**a),r)

    def test_bad_replay(self):
        p,a=self.load("flat")
        with self.assertRaisesRegex(ValueError,"Scanner replay"):
            scanner.replay(p,expected_report="wrong",**a)
