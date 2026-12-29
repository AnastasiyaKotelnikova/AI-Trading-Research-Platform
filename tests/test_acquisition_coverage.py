"""Only fabricated provider messages and declarations."""
import unittest
from copy import deepcopy
from app import research_provider_fixture_v2 as provider
from app import research_acquisition_coverage as coverage


def sample(day):
    src = provider.fixture(day, fixture_mode=True)
    bundle = src["bundle"]
    report = bundle["report"]
    rows = []
    for part in report["reports"].values():
        if part["kind"] != "bars":
            continue
        for s, raw in part["by_symbol"].items():
            asset, cik, exchange, _, sector = provider.LISTINGS[s]
            for bar in raw["rows"]:
                rows.append(dict(symbol=s, session=bar["session"], asset=asset,
                                 exchange=exchange, cik=str(cik).zfill(10), sector=sector,
                                 bar_hash=coverage.v2.digest(bar), available_at=bar["received_at"],
                                 actions=[], prior_use="UNUSED", holdout=False, adjustment_factor="1"))
    return bundle, dict(source=src["expected_acquisition"], rows=rows)


class Coverage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.clean = sample("2027-03-04")

    def setUp(self):
        self.bundle, self.inv = deepcopy(self.clean)

    def inspect(self, **overrides):
        args = dict(expected_source=self.inv["source"], inventory=self.inv,
                    expected_inventory=coverage.v2.digest(self.inv), fixture_mode=True)
        args.update(overrides)
        result = coverage.review(self.bundle, **args)
        r = result["report"]
        self.assertEqual(coverage.v2.digest(r), result["report_fingerprint"])
        self.assertEqual(r["eligible_symbols"], [])
        self.assertIsNone(r["ranking"])
        self.assertEqual(r["operational_decision"], "BLOCKED")
        self.assertFalse(any(v for k,v in r.items() if k.endswith("_authorized")))
        return r

    def test_consistent(self):
        r = self.inspect()
        self.assertEqual(r["fixture_status"], "DECLARATIONS_MATCH_ONLY")
        self.assertEqual(r["supplied_rows"], 100)
        self.assertFalse(r["corporate_action_completeness_verified"])

    def test_first_window(self):
        self.bundle, self.inv = sample("2027-01-14")
        r = self.inspect()
        self.assertEqual(len(r["pending_dates"]), 33)
        self.assertIn("INCOMPLETE_NOV_12_INVENTORY", r["by_symbol"]["SIMA"]["2026-11-12"])

    def test_empty_pages_insufficient(self):
        self.inv["rows"].clear()
        r = self.inspect()
        self.assertEqual(len(r["pending_dates"]), 50)
        self.assertEqual(r["fixture_status"], "REVIEW_REQUIRED")

    def test_duplicate(self):
        self.inv["rows"].append(self.inv["rows"][0])
        with self.assertRaises(ValueError):
            self.inspect()

    def test_uncovered_benchmark(self):
        self.assertIn("UNCOVERED_RESTRICTIONS", self.inspect(benchmark_symbols=["SIMZ"])["issues"])

    def test_uncovered_position(self):
        self.assertIn("UNCOVERED_RESTRICTIONS", self.inspect(open_positions={"P":["SIMZ"]})["issues"])

    def test_offline(self):
        with self.assertRaises(PermissionError):
            self.inspect(fixture_mode=1)

    def test_replay(self):
        self.assertEqual(self.inspect(), self.inspect())

    def test_changed_bundle(self):
        self.bundle["report"]["plan"]["roster"]["directory_rows"][0]["symbol"]="SIMZ"
        with self.assertRaises(ValueError):
            self.inspect()

    def test_changed_anchor(self):
        with self.assertRaises(ValueError):
            self.inspect(expected_inventory="0"*64)

    def test_extra(self):
        self.inv["rows"][0]["symbol"]="SIMZ"
        with self.assertRaises(ValueError):
            self.inspect()

    def mismatch(self, key, value, reason):
        item = self.inv["rows"][0]
        item[key] = value
        r = self.inspect()
        self.assertEqual(r["fixture_status"], "REVIEW_REQUIRED")
        self.assertIn(reason, r["by_symbol"][item["symbol"]][item["session"]])


for k, v, reason in (
    ("asset","other","LISTING_CHANGE"), ("exchange","other","LISTING_CHANGE"),
    ("bar_hash","other","BAR_BINDING"), ("sector",None,"CLASSIFICATION_CHANGE"),
    ("cik","other","CLASSIFICATION_CHANGE"), ("actions",None,"ACTION_COVERAGE"),
    ("adjustment_factor","2","ADJUSTMENT_REVIEW"), ("prior_use","UNKNOWN","HISTORY_REVIEW"),
    ("holdout",True,"HISTORY_REVIEW"), ("available_at","2027-03-04T22:01:00Z","AVAILABILITY")):
    setattr(Coverage,"test_"+k,lambda self,key=k,x=v,r=reason:self.mismatch(key,x,r))
