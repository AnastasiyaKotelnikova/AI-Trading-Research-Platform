"""Generate the offline Desk snapshot from dated classification and coverage."""
from hashlib import sha256
import json
from pathlib import Path
import unittest
from test_acquisition_coverage import sample, provider
from app import research_dated_classification as dc


def scenario(day, changed=False):
    bundle, inv = sample(day)
    docs, rows = {}, []
    for entry in inv["rows"]:
        row = {k: entry[k] for k in ("symbol", "asset", "session", "cik", "exchange")}
        symbol = row["symbol"]
        _, cik, venue, sic, _ = provider.LISTINGS[symbol]
        if changed and symbol == "SIMA" and row["session"] == day:
            sic = "2002"
        b = provider.v2._encode(dict(cik=cik, tickers=[symbol], exchanges=[venue], sic=sic))
        h = sha256(b).hexdigest()
        docs[h] = b
        rows.append(dict(row, received_at=row["session"]+"T20:00:00+00:00", sha256=h))
    anchor = dc.digest(inv)
    manifest = dict(inventory=anchor, taxonomy=dc.universe.FF12_TAXONOMY, rows=rows)
    result = dc.review(bundle, inventory=inv, expected_source=inv["source"],
                       expected_inventory=anchor, manifest=manifest, documents=docs,
                       expected_manifest=dc.digest(manifest), fixture_mode=True)
    return result


def snapshot():
    return {k: scenario(d, k=="revision") for k,d in (
        ("opening","2027-01-14"), ("comparison","2027-03-04"), ("revision","2027-03-04"))}


def encode(cases):
    return json.dumps(cases, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


class HistoryPanel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import runpy
        cls.ns = runpy.run_path("scripts/scanner_desk.py")
        cls.raw = Path(cls.ns["HISTORY_FILE"]).read_bytes()
        cls.marker = '<div id="o7-history-gap"></div>'

    def test_snapshot(self):
        self.assertEqual(self.raw, encode(snapshot()))
        for case in json.loads(self.raw).values():
            self.assertEqual(dc.digest(case["report"]), case["report_fingerprint"])

    def test_placement(self):
        page = self.ns["insert_history"](self.marker, self.raw)
        self.assertTrue(page.endswith(self.marker))
        self.assertEqual(page.count('id="o7-dated-history"'), 1)
        for v in ("33 dates", "SIC 2002", "2001", "100 dated", "BLOCKED", "V1 QUARANTINED"):
            self.assertIn(v, page)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            self.ns["insert_history"](self.marker*2, self.raw)

    def test_missing(self):
        with self.assertRaises(ValueError):
            self.ns["insert_history"]("", self.raw)

    def test_tamper(self):
        with self.assertRaises(ValueError):
            self.ns["history_panel"](self.raw+b" ")

    def forged(self, modify):
        cases = json.loads(self.raw)
        modify(cases)
        raw = encode(cases)
        from unittest.mock import patch
        fn = self.ns["history_panel"]
        with patch.dict(fn.__globals__, HISTORY_PIN=sha256(raw).hexdigest()):
            with self.assertRaises(ValueError):
                fn(raw)

    def test_ranking(self):
        self.forged(lambda c: c["opening"]["report"].update(ranking=["SIMA"]))

    def test_authority(self):
        self.forged(lambda c: c["comparison"]["report"].update(collection_authorized=True))

    def test_swap(self):
        self.forged(lambda c: c.update(revision=c["comparison"]))

    def test_cutoff(self):
        self.forged(lambda c: c["opening"]["report"]["pending_dates"].pop())
