"""Synthetic action persistence tests, using the accepted fixture builder only."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from test_alpaca_adjustments import case
from app import research_alpaca_action_store as actions

store = actions.store


class ActionStore(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = case()
        cls.split = case("forward_splits")
        cls.reverse = case("reverse_splits")
        cls.cash = case("cash_dividends")
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"base.alpaca.synthetic.sqlite3"
            b = cls.base
            cls.receipt = actions.adjustments.bridge.append(p, b["bundle"],
                expected_head=store.create(p, fixture_mode=True), expected_source=b["expected_source"],
                expected_windows=b["expected_windows"], fixture_mode=True)
            cls.initial = p.read_bytes()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"events.alpaca.synthetic.sqlite3"
        self.path.write_bytes(self.initial)
        self.args = dict(expected_head=self.receipt["head"], receipt=self.receipt, fixture_mode=True)

    def add(self, value=None, **kw):
        return actions.append(self.path, **{**self.args, **(value or self.split), **kw})

    def read(self, r, **kw):
        return actions.replay(self.path, **{**self.args,"expected_scenario":r["scenario_anchor"],**kw})

    def run_event(self, value):
        r = self.add(value)
        before = self.path.read_bytes()
        replay = self.read(r)
        self.assertEqual(before,self.path.read_bytes())
        self.assertEqual(replay["review"], actions.adjustments.review(**value))
        self.assertNotEqual(replay["action_source"], replay["base_source"])
        self.assertFalse(replay["operational_authorization"])
        self.assertEqual(replay["review"]["report"]["eligible_symbols"],[])
        self.assertEqual(replay["quarantine"],"V1_QUARANTINED")

    def test_split(self): self.run_event(self.split)
    def test_reverse(self): self.run_event(self.reverse)
    def test_cash(self): self.run_event(self.cash)

    def test_base(self):
        self.add()
        self.assertEqual(actions.adjustments.replay(self.path, **self.args, ledger=self.base["ledger"],
            expected_ledger=self.base["expected_ledger"]), actions.adjustments.review(**self.base))

    def test_original(self):
        self.add()
        with store.db._connection(self.path) as con:
            b = con.execute("SELECT body FROM action_scenarios").fetchone()[0]
            self.assertEqual(b,self.split["bundle"]["artifacts"][actions._page(self.split["bundle"]["report"])])
            self.assertEqual(dict(con.execute("SELECT name,body FROM originals")),self.base["bundle"]["artifacts"])

    def test_retry(self):
        first=self.add()
        self.assertTrue(first["inserted"])
        self.assertFalse(self.add()["inserted"])
        self.read(first)

    def test_conflict(self):
        first=self.add()
        with self.assertRaises(ValueError): self.add(self.cash)
        self.assertEqual(self.read(first)["review"],first["review"])

    def test_rollback(self):
        with patch.object(actions,"_read",side_effect=RuntimeError("failure after insert")):
            with self.assertRaises(RuntimeError): self.add()
        self.assertTrue(self.add(self.cash)["inserted"])

    def test_empty(self):
        with self.assertRaises(ValueError): self.add(self.base)

    def test_stale(self):
        with self.assertRaises(ValueError): self.add(expected_head=store.EMPTY)

    def test_lock(self):
        with self.assertRaises(PermissionError): self.add(fixture_mode=1)

    def test_receipt(self):
        with self.assertRaises(ValueError): self.add(receipt=dict(self.receipt,binding_fingerprint="bad"))

    def test_ledger(self):
        with self.assertRaises(ValueError): self.add(expected_ledger="wrong")

    def test_window(self):
        with self.assertRaises(ValueError): self.add(expected_windows={})

    def test_changed_bars(self):
        b=deepcopy(self.split["bundle"])
        b["artifacts"]["roster_other"]+=b"x"
        with self.assertRaises(ValueError): self.add(bundle=b)

    def test_bad_anchor(self):
        with self.assertRaises(ValueError): self.read(self.add(),expected_scenario="bad")

    def tamper(self, sql):
        saved=self.add()
        with store.db._connection(self.path,writable=True) as c:
            c.execute(sql)
        with self.assertRaises(ValueError): self.read(saved)


for k,sql in dict(missing="DELETE FROM action_scenarios",body="UPDATE action_scenarios SET body=X'00'",
                  ledger="UPDATE action_scenarios SET evidence='invalid'",
                  index="UPDATE bars SET data='[]'").items():
    setattr(ActionStore,"test_"+k+"_tamper",lambda self,s=sql:self.tamper(s))
