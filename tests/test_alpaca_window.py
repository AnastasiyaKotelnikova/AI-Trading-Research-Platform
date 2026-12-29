"""Fabricated Alpaca-format responses. No disk or network acquisition."""
import json
from copy import deepcopy
from hashlib import sha256
import unittest
from app import research_provider_fixture_v2 as fixture
from app import research_alpaca_window as audit


class Batch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        wire = fixture._wire("2027-01-14", False)
        cls.page = wire["responses_by_request"]["0000_bars"][0]

    def setUp(self):
        page = deepcopy(self.page)
        self.payload = json.loads(page.pop("body"))
        self.m = dict(day="2027-01-14", decision_at="2027-01-14T22:00:00Z",
                      symbols=["SIMA","SIMB"], pages=[page])

    def run_case(self, payloads=None, **changes):
        bodies = [json.dumps(p).encode() for p in (payloads or [self.payload])]
        for meta, body in zip(self.m["pages"], bodies):
            meta["body_sha256"] = sha256(body).hexdigest()
        args = dict(bodies=bodies,expected_manifest=audit.digest(self.m),fixture_mode=True)
        args.update(changes)
        out = audit.inspect_window(self.m, **args)
        r = out["report"]
        self.assertEqual(out["report_fingerprint"], audit.digest(r))
        self.assertEqual(r["eligible_symbols"], [])
        self.assertFalse(any(v for k,v in r.items() if k.endswith("_authorized")))
        return r

    def test_complete(self):
        r = self.run_case()
        self.assertTrue(r["raw_batch_complete"])
        self.assertEqual(sum(map(len,r["raw_rows"].values())),100)
        self.assertEqual(r["sessions"][0],"2026-11-03")

    def test_other_symbols(self):
        self.m["symbols"] = ["FIXA","FIXB"]
        self.m["pages"][0]["params"]["symbols"]="FIXA,FIXB"
        self.payload["bars"] = dict(zip(self.m["symbols"], self.payload["bars"].values()))
        self.assertTrue(self.run_case()["raw_batch_complete"])

    def test_split(self):
        a,b = deepcopy(self.payload),deepcopy(self.payload)
        a["next_page_token"]="NEXT"
        a["bars"].pop("SIMB")
        b["bars"].pop("SIMA")
        p = deepcopy(self.m["pages"][0])
        p["params"]["page_token"]="NEXT"
        p["requested_at"]=p["received_at"]
        self.m["pages"].append(p)
        r=self.run_case([a,b])
        self.assertEqual(r["page_count"],2)
        self.assertNotEqual(r["raw_rows"]["SIMA"][0]["source_sha256"],
                            r["raw_rows"]["SIMB"][0]["source_sha256"])

    def test_gap(self):
        for rows in self.payload["bars"].values():
            rows[:] = [r for r in rows if not r["t"].startswith("2026-11-12")]
        r=self.run_case()
        self.assertEqual(r["missing_dates"],["2026-11-12"])
        self.assertEqual(r["raw_rows"],{})

    def test_absent(self):
        del self.payload["bars"]["SIMB"]
        r=self.run_case()
        self.assertEqual(len(r["coverage"]["SIMB"]["missing"]),50)
        self.assertEqual(r["raw_rows"],{})

    def test_duplicate(self):
        bars=self.payload["bars"]["SIMA"]
        bars.append(bars[-1])
        self.assertEqual(self.run_case()["coverage"]["SIMA"]["duplicates"],["2027-01-14"])

    def test_invalid_price(self):
        self.payload["bars"]["SIMA"][0]["c"]=-1
        r=self.run_case()
        self.assertFalse(r["raw_batch_complete"])
        self.assertEqual(r["missing_dates"],[])

    def test_unfinished(self):
        self.payload["next_page_token"]="NEXT"
        with self.assertRaises(ValueError): self.run_case()

    def test_bytes(self):
        with self.assertRaises(ValueError): self.run_case(bodies=[b"{}"])

    def test_manifest(self):
        with self.assertRaises(ValueError): self.run_case(expected_manifest="0"*64)

    def test_late(self):
        self.m["pages"][0]["received_at"]="2027-01-14T22:01:00Z"
        with self.assertRaises(ValueError): self.run_case()

    def test_delay(self):
        self.m["pages"][0]["requested_at"]="2027-01-14T21:19:59Z"
        with self.assertRaises(ValueError): self.run_case()

    def test_future(self):
        self.m["decision_at"]="2027-01-15T14:30:00Z"
        with self.assertRaises(ValueError): self.run_case()

    def test_feed(self):
        self.m["pages"][0]["params"]["feed"]="iex"
        with self.assertRaises(ValueError): self.run_case()

    def test_adjustment(self):
        self.m["pages"][0]["params"]["adjustment"]="all"
        with self.assertRaises(ValueError): self.run_case()

    def test_credentials_field(self):
        self.m["pages"][0]["headers"]={}
        with self.assertRaises(ValueError): self.run_case()

    def test_lock(self):
        with self.assertRaises(PermissionError): self.run_case(fixture_mode=1)

    def test_replay(self):
        self.assertEqual(self.run_case(),self.run_case())
