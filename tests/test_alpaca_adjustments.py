"""Fictional provider pages and independently specified adjustment expectations."""
from copy import deepcopy
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from app import research_alpaca_adjustments as mod
from app import research_provider_fixture_v2 as f
from app import research_alpaca_window as window

DAY = "2027-03-04"
EX = "2027-03-03"
BARS = "0000_bars"
ACTIONS = "0000_actions"


def case(kind=None):
    wire=f._wire(DAY, True)
    pages=wire["responses_by_request"]
    page=deepcopy(pages[BARS][0])
    raw=page.pop("body")
    page["body_sha256"]=sha256(raw).hexdigest()
    m=dict(day=DAY,symbols=["SIMA","SIMB"],decision_at=DAY+"T22:00:00+00:00",pages=[page])
    checked=window.inspect_window(m,[raw],expected_manifest=mod.digest(m),fixture_mode=True)
    records={}
    for s, asset in f.LISTINGS.items():
        records[s]=dict(asset=asset[0],complete=True,available_at=DAY+"T21:45:00Z",events=[],
                        closes={d:"20" for d in checked["report"]["sessions"]})
    if kind:
        src=dict(symbol="SIMA",id="E1",ex_date=EX)
        action=dict(event_id="E1",symbol="SIMA",effective_date=EX,verified=True,payment_date=None)
        if kind=="cash_dividends":
            src.update(rate="1",payable_date="2027-03-10",currency="USD",cusip="SIM01")
            action.update(kind="CASH_DIVIDEND",value="1",payment_date="2027-03-10")
            price="19"
        elif kind=="reverse_splits":
            src.update(old_rate=5,new_rate=1,old_cusip="SIM01",new_cusip="SIM02")
            action.update(kind="STOCK_SPLIT",value="0.2")
            price="100"
        else:
            src.update(old_rate=1,new_rate=2,cusip="SIM01")
            action.update(kind="STOCK_SPLIT",value="2")
            price="10"
        pages[ACTIONS][0]["body"]=json.dumps(dict(corporate_actions={kind:[src]},
                                                  next_page_token=None)).encode()
        records["SIMA"]["events"].append(action)
        for d in records["SIMA"]["closes"]:
            if d<EX:
                records["SIMA"]["closes"][d]=price
    bundle=f.workflow.assemble_research_acquisition(**wire)
    source=bundle["report_fingerprint"]
    ledger=dict(scope="SYNTHETIC_ADJUSTMENTS_ONLY",source=source,records=records)
    return dict(bundle=bundle,expected_source=source,expected_windows={BARS:checked["report_fingerprint"]},
                ledger=ledger,expected_ledger=mod.digest(ledger),fixture_mode=True)


class Adjustments(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.no=case()
        cls.split=case("forward_splits")

    def check_prices(self, args, price):
        r=mod.review(**args)["report"]
        a=r["adjustments"]["SIMA"]
        self.assertEqual(len(a),50)
        self.assertEqual(Decimal(a[0]["adjusted"]),price)
        self.assertEqual(a[-2]["session"],EX)
        self.assertEqual(Decimal(a[-2]["adjusted"]),20)
        self.assertEqual(Decimal(r["adjustments"]["SIMB"][0]["adjusted"]),20)
        self.assertFalse(r["operational_authorization"])
        self.assertFalse(r["corporate_action_completeness_verified"])
        self.assertEqual(r["eligible_symbols"],[])

    def test_forward(self): self.check_prices(self.split,10)
    def test_reverse(self): self.check_prices(case("reverse_splits"),100)
    def test_dividend(self): self.check_prices(case("cash_dividends"),19)
    def test_no_event(self): self.check_prices(self.no,20)

    def test_sqlite(self):
        store=mod.bridge.store
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"actions.alpaca.synthetic.sqlite3"
            head=store.create(path,fixture_mode=True)
            a=self.no
            receipt=mod.bridge.append(path,a["bundle"],expected_source=a["expected_source"],
                expected_windows=a["expected_windows"],expected_head=head,fixture_mode=True)
            before=path.read_bytes()
            kwargs=dict(expected_head=receipt["head"],receipt=receipt,ledger=a["ledger"],
                        expected_ledger=a["expected_ledger"],fixture_mode=True)
            self.assertEqual(mod.replay(path,**kwargs),mod.review(**a))
            with self.assertRaises(ValueError):
                mod.replay(path,**dict(kwargs,expected_head=head))
            self.assertEqual(before,path.read_bytes())

    def test_unsupported(self):
        with self.assertRaises(ValueError): mod.review(**case("spinoffs"))

    def test_detached(self):
        with self.assertRaises(ValueError): mod.review(**dict(self.split,expected_ledger="0"*64))

    def test_guard(self):
        with self.assertRaises(PermissionError): mod.review(**dict(self.no,fixture_mode=1))

    def test_empty_page_no_coverage(self):
        a=deepcopy(self.no)
        a["ledger"]["records"]["SIMA"]["complete"]=False
        with self.assertRaises(ValueError):
            mod.review(**dict(a,expected_ledger=mod.digest(a["ledger"])))

    def fault(self, change):
        a=deepcopy(self.split)
        change(a["ledger"]["records"]["SIMA"])
        a["expected_ledger"]=mod.digest(a["ledger"])
        with self.assertRaises(ValueError): mod.review(**a)


for name, change in {
    "identity":lambda x:x.update(asset="other"),
    "late":lambda x:x.update(available_at=DAY+"T22:01:00Z"),
    "premature":lambda x:x.update(available_at=DAY+"T21:00:00Z"),
    "missing_event":lambda x:x.update(events=[]),
    "duplicate":lambda x:x["events"].append(x["events"][0]),
    "wrong_ratio":lambda x:x["events"][0].update(value="3"),
    "wrong_symbol":lambda x:x["events"][0].update(symbol="SIMB"),
    "unverified":lambda x:x["events"][0].update(verified=False),
    "wrong_ex_date":lambda x:x["events"][0].update(effective_date=DAY),
    "missing_close":lambda x:x["closes"].pop(EX),
    "ex_date_adjusted":lambda x:x["closes"].update({EX:"10"}),
}.items():
    setattr(Adjustments,"test_"+name,lambda self,fn=change:self.fault(fn))
