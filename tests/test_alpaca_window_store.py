"""Offline integration. Build detached window anchors from the original transport fixture."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from app import research_alpaca_window_store as bridge
from app import research_provider_fixture_v2 as provider
from app import research_alpaca_window as audit

store = bridge.store
KEY = "0000_bars"


def detached(day, flat=True):
    wire = provider._wire(day, flat)
    pages = deepcopy(wire["responses_by_request"][KEY])
    bodies = [p.pop("body") for p in pages]
    for p, raw in zip(pages,bodies):
        p["body_sha256"] = sha256(raw).hexdigest()
    m = dict(day=day, symbols=["SIMA","SIMB"], pages=pages,
             decision_at=wire["roster_inputs"]["decision_at"].isoformat())
    result = audit.inspect_window(m,bodies,expected_manifest=audit.digest(m),fixture_mode=True)
    bundle = provider.workflow.assemble_research_acquisition(**wire)
    return dict(bundle=bundle, expected_source=bundle["report_fingerprint"],
                expected_windows={KEY:result["report_fingerprint"]})


class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a, cls.b = map(detached,provider.DAYS)
        cls.other = detached(provider.DAYS[1],False)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.p = Path(temp.name)/"window.alpaca.synthetic.sqlite3"
        self.head = store.create(self.p,fixture_mode=True)
        self.receipts = {}

    def add(self, case, **opts):
        args = dict(case,expected_head=self.head,fixture_mode=True)
        args.update(opts)
        r = bridge.append(self.p,**args)
        self.receipts[r["binding"]["day"]] = r
        self.head = r["head"]
        return r

    def view(self, **opts):
        args = dict(expected_head=self.head, expected_bindings=self.receipts,fixture_mode=True)
        args.update(opts)
        return bridge.replay(self.p,**args)

    def empty(self):
        self.assertEqual(store.verify(self.p,expected_head=store.EMPTY,fixture_mode=True)["unique_bars"],0)

    def test_reopen(self):
        r=self.add(self.a)
        self.assertEqual(self.view()["verified_bindings"],{provider.DAYS[0]:r["binding_fingerprint"]})
        self.assertEqual(r["binding"]["raw_count"],100)

    def test_increment(self):
        self.add(self.a)
        self.assertEqual(self.add(self.b)["added"],66)
        v=self.view()
        self.assertEqual((v["unique_bars"],v["sessions"],len(v["verified_bindings"])),(166,83,2))

    def test_retry(self):
        a=self.add(self.a)
        b=self.add(self.a)
        self.assertEqual((a["head"],0,a["binding"]),(b["head"],b["added"],b["binding"]))

    def test_rejected_overlap(self):
        self.add(self.a)
        before=self.view()
        with self.assertRaisesRegex(ValueError,"Conflicting"):
            self.add(self.other)
        self.assertEqual(before,self.view())

    def test_no_anchor(self):
        with self.assertRaises(ValueError): self.add(self.a,expected_windows={})
        self.empty()

    def test_substitution(self):
        with self.assertRaisesRegex(ValueError,"independent window"):
            self.add(self.a,expected_windows=self.b["expected_windows"])
        self.empty()

    def test_bad_source(self):
        with self.assertRaises(ValueError): self.add(self.a,expected_source="x")
        self.empty()

    def test_missing_page(self):
        b=deepcopy(self.a["bundle"])
        del b["artifacts"][b["report"]["reports"][KEY]["page_manifest"][0]["artifact_name"]]
        with self.assertRaisesRegex(ValueError,"Missing original"): self.add(self.a,bundle=b)
        self.empty()

    def test_incomplete(self):
        wire=provider._wire(provider.DAYS[0], True)
        p=wire["responses_by_request"][KEY][0]
        data=json.loads(p["body"])
        data["bars"]["SIMA"].pop()
        p["body"]=json.dumps(data).encode()
        b=provider.workflow.assemble_research_acquisition(**wire)
        with self.assertRaisesRegex(ValueError,"Incomplete window"):
            self.add(self.a,bundle=b,expected_source=b["report_fingerprint"])
        self.empty()

    def test_normalized_drift(self):
        b=deepcopy(self.a["bundle"])
        b["report"]["reports"][KEY]["by_symbol"]["SIMA"]["rows"][0]["volume"]+=1
        b["report_fingerprint"]=audit.digest(b["report"])
        with self.assertRaisesRegex(ValueError,"disagree"):
            self.add(self.a,bundle=b,expected_source=b["report_fingerprint"])
        self.empty()

    def test_stale(self):
        self.add(self.a)
        with self.assertRaises(ValueError): self.add(self.b,expected_head=store.EMPTY)
        self.assertEqual(self.view()["unique_bars"],100)

    def test_receipt_missing(self):
        self.add(self.a)
        with self.assertRaises(ValueError): self.view(expected_bindings={})

    def test_modified_receipt(self):
        r=self.add(self.a)
        r["binding"]["raw_count"]=99
        with self.assertRaises(ValueError): self.view()

    def test_rehashed_receipt(self):
        r=self.add(self.a)
        r["binding"]["windows"][KEY]="x"
        r["binding_fingerprint"]=audit.digest(r["binding"])
        with self.assertRaises(ValueError): self.view()

    def test_changed_storage(self):
        self.add(self.a)
        with store.db._connection(self.p,writable=True) as con:
            con.execute("UPDATE originals SET body=X'00'")
        with self.assertRaises(ValueError): self.view()

    def test_mode(self):
        with self.assertRaises(PermissionError): self.add(self.a,fixture_mode=1)
        with self.assertRaises(PermissionError): self.view(fixture_mode=False)

    def test_quarantine(self):
        self.add(self.a)
        r=self.view()
        self.assertEqual((r["eligible_symbols"],r["quarantine"]),([],"V1_QUARANTINED"))
        self.assertFalse(any(r[k] for k in ("operational_authorization","collection_authorized",
                                            "observation_clock_started","economic_session_valid")))
