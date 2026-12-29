from copy import deepcopy
from hashlib import sha256
import unittest
from test_acquisition_coverage import sample, provider
from app import research_dated_classification as dc


class Dated(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle, cls.inv = sample("2027-03-04")

    def setUp(self):
        self.inventory = deepcopy(self.inv)
        self.docs = {}
        self.rows = []
        for entry in self.inventory["rows"]:
            row = {k: entry[k] for k in ("symbol", "session", "asset", "exchange", "cik")}
            row["received_at"] = row["session"] + "T20:00:00+00:00"
            self.rows.append(row)
            self.document(row)

    def document(self, row, **changes):
        symbol = row["symbol"]
        _, cik, exchange, sic, _ = provider.LISTINGS[symbol]
        item = dict(cik=cik, tickers=[symbol], exchanges=[exchange], sic=sic)
        item.update(changes)
        body = provider.v2._encode(item)
        row["sha256"] = sha256(body).hexdigest()
        self.docs[row["sha256"]] = body

    def run_review(self, **kwargs):
        anchor = dc.digest(self.inventory)
        manifest = dict(inventory=anchor, rows=self.rows, taxonomy=dc.universe.FF12_TAXONOMY)
        args = dict(expected_source=self.inv["source"], inventory=self.inventory,
                    expected_inventory=anchor, manifest=manifest, expected_manifest=dc.digest(manifest),
                    documents=self.docs, fixture_mode=True)
        args.update(kwargs)
        r = dc.review(self.bundle, **args)
        self.assertEqual(dc.digest(r["report"]), r["report_fingerprint"])
        report = r["report"]
        self.assertEqual(report["operational_decision"], "BLOCKED")
        self.assertFalse(report["eligible_symbols"] or report["historical_identity_verified"])
        self.assertIsNone(report["ranking"])
        return report

    def test_complete(self):
        r = self.run_review()
        self.assertEqual(r["fixture_status"], "DATED_DECLARATIONS_MATCH_ONLY")
        self.assertEqual(r["checked_rows"], 100)

    def test_same_group(self):
        row = next(r for r in self.rows if r["symbol"] == "SIMA")
        self.document(row, sic="2002")
        report = self.run_review()
        self.assertEqual(report["fixture_status"], "REVIEW_REQUIRED")
        self.assertEqual(len(report["differences"]), 1)
        self.assertEqual(report["differences"][0]["session"], row["session"])

    def test_holdout(self):
        self.inventory["rows"][0]["holdout"] = True
        self.assertEqual(self.run_review()["fixture_status"], "REVIEW_REQUIRED")

    def test_mode(self):
        with self.assertRaises(PermissionError):
            self.run_review(fixture_mode=False)

    def test_anchor(self):
        with self.assertRaises(ValueError):
            self.run_review(expected_manifest="0"*64)


def rejection(change):
    def test(self):
        change(self, self.rows[0])
        with self.assertRaises(ValueError):
            self.run_review()
    return test


for name, change in {
    "missing": lambda s,r: s.rows.pop(),
    "duplicate": lambda s,r: s.rows.append(r),
    "asset": lambda s,r: r.update(asset="unrelated"),
    "exchange": lambda s,r: r.update(exchange="OTHER"),
    "issuer": lambda s,r: r.update(cik="0000000001"),
    "doc_issuer": lambda s,r: s.document(r, cik=999),
    "ticker": lambda s,r: s.document(r, tickers=["SIMX"]),
    "sic": lambda s,r: s.document(r, sic="6011"),
    "late": lambda s,r: r.update(received_at="2027-03-05T00:00:00Z"),
    "after_decision": lambda s,r: s.rows[-1].update(received_at="2027-03-04T23:00:00Z"),
    "naive": lambda s,r: r.update(received_at=r["session"]+"T20:00:00"),
    "tamper": lambda s,r: s.docs.update({r["sha256"]: b"{}"}),
    "extra": lambda s,r: s.docs.update({"extra": b"{}"}),
}.items():
    setattr(Dated, "test_"+name, rejection(change))
