"""No external inputs, credentials or historical archive access."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from app import research_alpaca_history_store as store


class Windows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a, cls.b = [store.provider.fixture(d, "flat", fixture_mode=True)["bundle"]
                        for d in store.provider.DAYS]
        cls.changed = store.provider.fixture(store.provider.DAYS[-1], "clean",
                                             fixture_mode=True)["bundle"]

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p = Path(tmp.name)/"test.alpaca.synthetic.sqlite3"
        self.head = store.create(self.p, fixture_mode=True)

    def add(self, b, **kw):
        args = dict(expected_head=self.head, expected_source=b["report_fingerprint"], fixture_mode=True)
        args.update(kw)
        result = store.append(self.p, b, **args)
        self.head = result["head"]
        return result

    def read(self):
        return store.verify(self.p, expected_head=self.head, fixture_mode=True)

    def test_empty(self):
        self.assertEqual(self.read()["unique_bars"], 0)

    def test_first(self):
        self.assertEqual(self.add(self.a)["added"], 100)
        self.assertEqual(self.read()["sessions"], 50)

    def test_increment(self):
        self.add(self.a)
        r = self.add(self.b)
        self.assertEqual((r["unique_bars"], r["added"], r["sessions"]), (166, 66, 83))
        self.assertEqual(len(self.read()["sources"]), 2)

    def test_original_bytes(self):
        self.add(self.a)
        self.add(self.b)
        with store.db._connection(self.p) as con:
            for day, bundle in zip(store.provider.DAYS, [self.a, self.b]):
                self.assertEqual(dict(con.execute("SELECT name,body FROM originals WHERE day=?",
                                                  (day,))), bundle["artifacts"])

    def test_retry(self):
        self.add(self.a)
        prior = self.read()
        self.assertEqual(prior, self.add(self.a))

    def test_conflict_atomic(self):
        self.add(self.a)
        prior = self.read()
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            self.add(self.changed)
        self.assertEqual(prior, self.read())
        self.assertEqual(self.add(self.b)["added"], 66)

    def test_replacement(self):
        self.add(self.b)
        with self.assertRaisesRegex(ValueError, "Replacement"):
            self.add(self.changed)

    def test_reverse(self):
        self.add(self.b)
        with self.assertRaisesRegex(ValueError, "out-of-order"):
            self.add(self.a)

    def test_stale(self):
        self.add(self.a)
        with self.assertRaisesRegex(ValueError, "external head"):
            self.add(self.b, expected_head=store.EMPTY)

    def test_wrong_source(self):
        with self.assertRaises(ValueError):
            self.add(self.a, expected_source="0"*64)
        self.assertEqual(self.read()["unique_bars"], 0)

    def test_substitution(self):
        b = deepcopy(self.a)
        b["artifacts"]["roster_other"] += b"x"
        with self.assertRaises(ValueError):
            self.add(b)

    def test_exclusive(self):
        with self.assertRaises(FileExistsError):
            store.create(self.p, fixture_mode=True)

    def test_path(self):
        with self.assertRaises(ValueError):
            store.create(self.p.with_name("other.synthetic.sqlite3"), fixture_mode=True)

    def test_fixture_required(self):
        with self.assertRaises(PermissionError):
            self.add(self.a, fixture_mode=1)
        with self.assertRaises(PermissionError):
            store.verify(self.p, expected_head=self.head)

    def test_locked(self):
        self.add(self.a)
        r = self.read()
        self.assertEqual(r["eligible_symbols"], [])
        self.assertEqual(r["quarantine"], "V1_QUARANTINED")
        for key in ("operational_authorization","collection_authorized",
                    "observation_clock_started","economic_session_valid"):
            self.assertIs(r[key], False)

    def tamper(self, sql):
        self.add(self.a)
        with store.db._connection(self.p, writable=True) as con:
            con.execute(sql)
        with self.assertRaises(ValueError):
            self.read()


for name, sql in {
    "index": "UPDATE bars SET data='[]'",
    "missing_row": "DELETE FROM bars WHERE symbol='SIMA'",
    "bytes": "UPDATE originals SET body=X'00'",
    "chain": "UPDATE windows SET head='invalid'",
    "report": "UPDATE windows SET report='invalid'",
}.items():
    setattr(Windows, "test_tampered_"+name, lambda self, s=sql: self.tamper(s))
