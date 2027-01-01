"""Only new integration cases. Reuse V1 fixture builders and simulated trust."""
import runpy
import unittest
from pathlib import Path
from app import research_o10_o7_v1 as bridge

parent = runpy.run_path(str(Path(__file__).with_name("test_research_o7_workflow_v1.py")))
w, old, db, fp, detached, EVIDENCE_SCOPE = (parent[k] for k in
    ("w", "old", "db", "fp", "detached", "EVIDENCE_SCOPE"))
fixture = parent["Workflow"]


class Integration(unittest.TestCase):
    setUpClass = classmethod(fixture.setUpClass.__func__)
    start, append, store, source = fixture.start, fixture.append, fixture.store, fixture.source

    def test_closed(self):
        for value in (False, None, 1):
            with self.assertRaises(PermissionError):
                bridge.replay_history(inputs={}, fixture_mode=value)

    def test_execution_override(self):
        with self.assertRaises(ValueError):
            bridge.replay_history(inputs={"execution_inputs": {}}, fixture_mode=True)

    def prepare(self, **changes):
        args = parent["base"]["wire"](self.days, 0, self.ex)
        args.update({k: self.pre[k] for k in ("pin", "ledger", "expected_ledger")})
        args.update(changes)
        return bridge.prepare_source(**args)

    def test_source_pin(self):
        with self.assertRaisesRegex(ValueError, "substitution"):
            self.prepare(pin="0"*64)

    def test_ledger_pin(self):
        with self.assertRaisesRegex(ValueError, "substitution"):
            self.prepare(expected_ledger="0"*64)

    def test_restore_missing_window(self):
        args = self.start(None, dict(self.ctx, first=None, first_pin=None))
        args.pop("fixture_mode")
        args["sources"][self.warm] = self.prepare()
        before = args["path"].read_bytes()
        blob, head = bridge.backup_fixture(inputs=args, fixture_mode=True)
        def restore(data, anchor):
            return bridge.restore_fixture(archive=data, expected_head=anchor, inputs=args, fixture_mode=True)
        r = restore(blob, head)
        self.assertEqual(r["records"][0]["missing_reason"], w.PREFIX+"NO_DECISION")
        self.assertTrue(r["records"][0]["review_required"])
        self.assertEqual(r["operational_decision"], "BLOCKED")
        with self.assertRaisesRegex(ValueError, "restore mismatch"):
            restore(blob+b" ", head)
        with self.assertRaisesRegex(ValueError, "restore mismatch"):
            restore(blob, "0"*64)
        self.assertEqual(args["path"].read_bytes(), before)

    def test_mixed_history(self):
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
        args.pop("fixture_mode")
        r = bridge.replay_history(inputs=args, fixture_mode=True)
        rows = r["records"]
        self.assertEqual(len(rows), 120)
        self.assertEqual([x["session"] for x in rows if x["status"] == "CAPTURED"], [self.b])
        self.assertTrue(rows[0]["review_required"])
        self.assertEqual(rows[1]["link"], built["link_pin"])
        self.assertFalse(rows[1]["held"])
        self.assertTrue(all(x["held"] for x in rows[2:]))
        self.assertEqual(r["holds"], [third])
        self.assertEqual(r["observation_count"], 0)
        self.assertFalse(r["ranking_credit"])
        self.assertFalse(r["operational_authorization"])
        self.assertEqual(path.read_bytes(), before)


del fixture
