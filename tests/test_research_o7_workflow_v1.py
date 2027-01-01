"""Offline synthetic exceptions. No market observations or live trust services."""
import json
import runpy
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from app import research_o7_workflow_v1 as w
from app.research_prospective_evidence import EVIDENCE_SCOPE

here = Path(__file__).resolve().parent
old = runpy.run_path(str(here/"test_research_alpaca_q4_v2.py"))
base = old["base"]
fp, db = w.fp, w.q4.db


def detached(bundle, listing):
    report = bundle["report"]
    pin = bundle["report_fingerprint"]
    records = {}
    for symbol, sid in report["plan"]["planned_asset_ids"].items():
        rows = report["reports"]["0000_bars"]["by_symbol"][symbol]["rows"]
        records[symbol] = dict(asset=sid, complete=True, listing=listing, delisting=None,
            available_at=report["plan"]["roster"]["decision_at"], events=[],
            closes={x["session"]: x["raw_close"] for x in rows})
    ledger = dict(schema=w.VERSION, source=pin, records=records)
    return dict(bundle=bundle, pin=pin, ledger=ledger, expected_ledger=fp(ledger))


def change(days, seq, ex, *, rename=False, replace=False, action=None, remove=False):
    raw = base["wire"](days, seq, ex)
    roster = raw["roster_inputs"]
    if rename:
        for k in ("nasdaq_bytes", "alpaca_assets_bytes", "sec_directory_bytes"):
            roster[k] = roster[k].replace(b"SIMA", b"SIMC")
        for x in roster["sec_submissions"].values():
            x["content"] = x["content"].replace(b"SIMA", b"SIMC")
    if replace:
        roster["alpaca_assets_bytes"] = roster["alpaca_assets_bytes"].replace(
            base["LISTINGS"]["SIMA"][0].encode(), b"00000000-0000-0000-0000-000000000009")
    if remove:
        for k in ("other_bytes", "alpaca_assets_bytes", "sec_directory_bytes"):
            roster[k] = roster[k].replace(b"SIMB", b"SIMD")
        roster["alpaca_assets_bytes"] = roster["alpaca_assets_bytes"].replace(
            base["LISTINGS"]["SIMB"][0].encode(), b"00000000-0000-0000-0000-000000000004")
        for x in roster["sec_submissions"].values():
            x["content"] = x["content"].replace(b"SIMB", b"SIMD")
    plan = base["workflow"].prepare_research_acquisition_plan(roster_inputs=roster, fixture_mode=True)
    for key, spec in plan["requests"].items():
        page = raw["responses_by_request"][key][0]
        page["params"] = spec["params"]
        if rename:
            page["body"] = page["body"].replace(b"SIMA", b"SIMC")
        if remove:
            page["body"] = page["body"].replace(b"SIMB", b"SIMD")
    day = days[seq+49]
    if action:
        event = dict(symbol="SIMB", id="EV1", ex_date=day, cusip="SYNTHETIC")
        if action == "STOCK_SPLIT":
            event.update(old_rate=1, new_rate=2)
            category = "forward_splits"
        else:
            event.update(rate=1, payable_date=day, currency="USD")
            category = "cash_dividends"
        raw["responses_by_request"]["0000_actions"][0]["body"] = w.q4.legacy._encode(
            dict(corporate_actions={category:[event]}, next_page_token=None))
    src = detached(base["workflow"].assemble_research_acquisition(**raw), days[0])
    if action:
        split = action == "STOCK_SPLIT"
        item = src["ledger"]["records"]["SIMB"]
        item["events"] = [dict(event_id="EV1", symbol="SIMB", kind=action, effective_date=day,
            value="2" if split else "1", payment_date=None if split else day, verified=True)]
        for d in list(item["closes"])[:-1]:
            item["closes"][d] = 37.5 if split else 74
        src["expected_ledger"] = fp(src["ledger"])
    return src


class Workflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = ctx = runpy.run_path(str(here/"test_research_option_b_prestart_v2.py"))["example"]()
        cls.initial, _ = base["setup"](ctx)
        m = ctx["result"]["manifest"]
        cls.days = m["warmup_sessions"] + m["evaluation_sessions"]
        cls.warm, cls.a, cls.b = cls.days[49:52]
        cls.ex = w.q4.pre.xcals.get_calendar("XNYS")
        cls.pre = detached(cls.initial["bundles"]["prestart"],cls.days[0])
        cls.first = detached(cls.initial["bundles"]["first"],cls.days[0])
        cls.split = change(cls.days,1,cls.ex,action="STOCK_SPLIT")
        cls.snap = m["snapshot"]

    def source(self, seq=1, **kw):
        return change(self.days, seq, self.ex, **kw)

    def review(self, one, two=None):
        src = {self.warm:self.pre, self.a:one}
        if two is not None:
            src[self.b] = two
        return w.reconcile(context=self.ctx, sources=src, fixture_mode=True)["report"]

    def test_gate(self):
        with self.assertRaises(PermissionError):
            w.reconcile(context=self.ctx, sources={})

    def test_rename(self):
        r = self.review(self.source(rename=True))
        self.assertEqual(r["timeline"]["events"][0]["kind"],"TICKER_CHANGE_OBSERVED")
        self.assertEqual(r["changes"][self.a]["changed"],[base["LISTINGS"]["SIMA"][0]])

    def test_declared_release(self):
        prev = deepcopy(self.pre)
        prev["ledger"]["records"]["SIMA"]["delisting"] = self.a
        prev["expected_ledger"] = fp(prev["ledger"])
        r = w.reconcile(context=self.ctx, sources={self.warm:prev, self.a:self.source(replace=True)},
                        fixture_mode=True)["report"]
        self.assertEqual([e["kind"] for e in r["timeline"]["events"]],
                         ["DELISTING_DECLARED","TICKER_REUSE_OBSERVED"])
        self.assertFalse(r["ranking_credit"])

    def test_reassignment(self):
        with self.assertRaisesRegex(ValueError,"documented release"):
            self.review(self.source(replace=True))

    def test_remove_return(self):
        r = self.review(self.source(remove=True), self.source(2))
        self.assertEqual(r["changes"][self.a]["absent"],[base["LISTINGS"]["SIMB"][0]])
        self.assertEqual(r["changes"][self.b]["added"],r["changes"][self.a]["absent"])

    def test_dividend(self):
        r = self.review(self.source(action="CASH_DIVIDEND"))
        rows = r["windows"][self.a]["adjustments"][base["LISTINGS"]["SIMB"][0]]
        self.assertAlmostEqual(float(rows[0]["adjusted"]),74)
        self.assertEqual(rows[-1]["events"],[])

    def test_disappearing_event(self):
        with self.assertRaisesRegex(ValueError,"Changed event history"):
            self.review(self.split, self.source(2))

    def test_original_bytes(self):
        src = deepcopy(self.split)
        src["bundle"]["artifacts"]["roster_nasdaq"] += b" "
        with self.assertRaisesRegex(ValueError,"original-byte"):
            self.review(src)

    def test_bad_ledger(self):
        src = deepcopy(self.split)
        src["ledger"]["records"]["SIMB"]["events"] = []
        with self.assertRaisesRegex(ValueError,"anchor"):
            self.review(src)

    def test_rehashed(self):
        cases = [
            (lambda x:x.update(complete=False), "coverage"),
            (lambda x:x.update(available_at=self.a+"T22:01:00Z"), "availability"),
            (lambda x:x.update(events=[]), "Action inventory"),
            (lambda x:x["events"][0].update(value="3"), "Action mismatch"),
            (lambda x:x["closes"].update({self.warm:75}), "Adjusted price mismatch")]
        for mutate, reason in cases:
            with self.subTest(reason=reason):
                src = deepcopy(self.split)
                mutate(src["ledger"]["records"]["SIMB"])
                src["expected_ledger"] = fp(src["ledger"])
                with self.assertRaisesRegex(ValueError,reason):
                    self.review(src)

    def store(self):
        path = Path(self.enterContext(TemporaryDirectory()))/"chain.synthetic.sqlite3"
        db.initialize_capture_store(path=path, snapshot=self.ctx["result"]["snapshot"],
            expected_snapshot_fingerprint=self.snap, fixture_mode=True)
        return path

    def append(self,path,row,blobs,head):
        return db.capture_session(path=path,record=row,artifacts=blobs,expected_snapshot_fingerprint=self.snap,
            expected_head_fingerprint=head,fixture_mode=True)["head_fingerprint"]

    def start(self, first, ctx):
        src = {self.warm:self.pre}
        if first:
            src[self.a] = first
        review = w.reconcile(context=ctx,sources=src,fixture_mode=True)
        path = self.store()
        row = w.missing(session=self.a,captured_at=self.a+"T21:01:00+00:00",
            link=review["report"]["windows"].get(self.a),fixture_mode=True)
        head = self.append(path,row,{},None)
        return dict(path=path, context=ctx, sources=src, expected_head=head, expected_review=fp(review["report"]),
                    initial=None,later={},proofs={},expected_links={},fixture_mode=True)

    def test_no_first_window(self):
        args = self.start(None,dict(self.ctx,first=None,first_pin=None))
        result = w.replay(**args)["report"]
        self.assertEqual(result["disposition"],"NO_DECISIONS")
        self.assertIsNone(result["q4"])
        self.assertTrue(result["first_missing"])

    def test_split_quarantine(self):
        args = self.start(self.split,self.ctx)
        r = w.replay(**args)["report"]
        self.assertEqual(r["holds"],[self.a])
        self.assertFalse(r["ranking_credit"])
        self.assertEqual(r["disposition"],"REVIEW_REQUIRED")
        with self.assertRaisesRegex(ValueError,"Execution blocked"):
            w.replay(**args,execution_inputs={})

    def test_late_gap(self):
        link = self.review(self.first)["windows"][self.a]
        with self.assertRaisesRegex(ValueError,"chronology"):
            w.missing(session=self.a, captured_at=self.a+"T20:01:00Z", link=link, fixture_mode=True)

    def test_gap_substitution(self):
        args = self.start(self.split,self.ctx)
        args["sources"][self.a] = self.first
        args["expected_review"] = fp(self.review(self.first))
        with self.assertRaisesRegex(ValueError,"Detached gap"):
            w.replay(**args)

    def test_later_after_missing(self):
        print("Replaying a missing first decision and anchored second decision...",flush=True)
        old["Rolling"].trust(self)
        args = self.start(self.first,self.ctx)
        src = old["later"](self.ctx,2,self.ex)
        built = w.rolling.prepare_later(context=self.ctx,source=src,fixture_mode=True)
        path = args["path"]
        head = self.append(path,built["record"],built["artifacts"],args["expected_head"])
        proof = dict(plan=src["plan"],expected_plan=src["expected_plan"],
                     timing=old["inputs"](self.snap,head,path,self.b,2))
        args["sources"][self.b] = detached(src["bundle"], self.days[0])
        third = self.days[52]
        args["sources"][third] = self.source(3,rename=True,action="STOCK_SPLIT")
        audit = w.reconcile(context=self.ctx,sources=args["sources"],fixture_mode=True)
        with db._connection(path,writable=True) as con:
            for seq, day in enumerate(self.days[52:],3):
                link = audit["report"]["windows"].get(day)
                stamp = link["decision_at"] if link else self.ex.session_close(day).isoformat()
                row = w.missing(session=day,captured_at=stamp,link=link,fixture_mode=True)
                payload = dict(row, sequence=seq, snapshot_fingerprint=self.snap, previous_hash=head,
                               evidence_scope=EVIDENCE_SCOPE)
                head = fp(payload)
                w.q4._insert(con,row,dict(payload=payload,record_fingerprint=head),{})
        args.update(expected_head=head,expected_review=audit["report_fingerprint"],
                    later={self.b:src},proofs={self.b:proof},expected_links={self.b:built["link_pin"]})
        before = path.read_bytes()
        r = w.replay(**args)["report"]
        self.assertTrue(r["first_missing"])
        self.assertEqual(set(r["q4"]["links"]),{self.b})
        self.assertEqual(len(r["gaps"]),119)
        self.assertEqual(r["holds"],[third])
        self.assertEqual(r["disposition"],"REVIEW_REQUIRED")
        self.assertIsNone(r["q4"]["execution"])
        self.assertEqual(r["observation_count"],0)
        self.assertEqual(before,path.read_bytes())
