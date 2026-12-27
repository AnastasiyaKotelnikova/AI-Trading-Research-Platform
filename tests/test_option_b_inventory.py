import json
import unittest
from unittest.mock import patch
from app import research_option_b_inventory as inv

dates = inv.dates


class InventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = dates.history.build(fixture_mode=True)
        cls.ex = dates.history.xcals.get_calendar("XNYS")

    def sample(self, day="2027-01-14"):
        i = self.plan["sessions"].index(day)
        days = (list(self.plan["warmup_sessions"]) + list(self.plan["sessions"]))[i+1:i+51]
        rows = [dict(session=d, available_at=self.ex.session_close(d).isoformat(),
                     independent=True, holdout=False) for d in days]
        ctx = dict(day=day, security="SIMA", decision=day+"T22:00:00Z",
                   purpose="INDICATOR_INITIALIZATION")
        entries = [dict(session=r["session"], prior_use="UNUSED",
                        row_hash=dates._hash(dict(security="SIMA", row=r))) for r in rows]
        m = dict(ctx, scope=inv.SCOPE, owner=inv.PIN, entries=entries)
        return dict(ctx, rows=rows, manifest=m, expected_manifest=dates._hash(m), fixture_mode=True)

    def anchored(self, s):
        s["expected_manifest"] = dates._hash(s["manifest"])
        return inv.review(**s)

    def test_first(self):
        r = inv.review(**self.sample())
        self.assertEqual(r["pending_sessions"], 33)
        self.assertEqual(sum("INSPECTED_RANGE" in x["reasons"] for x in r["pending"]), 8)
        self.assertEqual([x["session"] for x in r["pending"]
                          if "INCOMPLETE_NOV_12_INVENTORY" in x["reasons"]], ["2026-11-12"])
        self.assertEqual(r.pop("report_fingerprint"), dates._hash(r))

    def test_no_clearance(self):
        r = inv.review(**self.sample("2027-03-04"))
        self.assertEqual(r["pending_sessions"], 0)
        self.assertTrue(r["launch_reconfirmation_required"])
        for key in r:
            if key.endswith(("_verified","_authorized","_authorization","_started")):
                self.assertIs(r[key], False)

    def test_unknown(self):
        s = self.sample("2027-03-04")
        s["manifest"]["entries"][0]["prior_use"] = "UNKNOWN"
        self.assertEqual(self.anchored(s)["pending_sessions"], 1)

    def test_later_use(self):
        s = self.sample()
        s["manifest"]["entries"][-1]["prior_use"] = "DEVELOPMENT"
        self.assertIn("REASSESS_DEVELOPMENT_HISTORY", self.anchored(s)["pending"][-1]["reasons"])

    def test_changed_owner(self):
        a = json.loads(inv.OWNER.read_text(encoding="utf-8-sig"))
        del a["record_fingerprint"]
        a["launch_reconfirmation_required"] = False
        a["record_fingerprint"] = dates._hash(a)
        with patch.object(inv, "OWNER") as p:
            p.read_text.return_value = json.dumps(a)
            with self.assertRaisesRegex(ValueError, "Owner record"):
                inv.review(**self.sample())

    def test_duplicate_key(self):
        with patch.object(inv, "OWNER") as p:
            p.read_text.return_value = '{"scope":1,"scope":2}'
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                inv.review(**self.sample())

    def test_report_rehash(self):
        r = dates.assess(fixture_mode=True)
        del r["report_fingerprint"]
        r["cutoff"] = "2026-12-20"
        r["report_fingerprint"] = dates._hash(r)
        with self.assertRaisesRegex(ValueError, "disagree"):
            inv._attestation(r)

    def test_cross_security(self):
        s = self.sample()
        s["security"] = s["manifest"]["security"] = "SIMB"
        with self.assertRaisesRegex(ValueError, "row mismatch"):
            self.anchored(s)

    def test_changed_row(self):
        s = self.sample()
        s["rows"][0]["available_at"] = "2026-11-03T22:00:00Z"
        with self.assertRaisesRegex(ValueError, "row mismatch"):
            inv.review(**s)

    def test_stale_anchor(self):
        s = self.sample()
        s["manifest"]["entries"][0]["prior_use"] = "UNKNOWN"
        with self.assertRaisesRegex(ValueError, "anchor"):
            inv.review(**s)

    def test_duplicate(self):
        s = self.sample()
        e = s["manifest"]["entries"]
        e[1] = e[0]
        with self.assertRaisesRegex(ValueError, "row mismatch"):
            self.anchored(s)

    def test_missing(self):
        s = self.sample()
        s["manifest"]["entries"].pop()
        with self.assertRaisesRegex(ValueError, "size"):
            self.anchored(s)

    def test_native_holdout(self):
        s = self.sample()
        s["rows"][0]["holdout"] = True
        with self.assertRaisesRegex(ValueError, "Ineligible"):
            inv.review(**s)

    def test_native_availability(self):
        s = self.sample()
        s["rows"][0]["available_at"] = "2027-01-14T22:00:01Z"
        with self.assertRaisesRegex(ValueError, "availability"):
            inv.review(**s)

    def test_training(self):
        s = self.sample()
        s["purpose"] = "TRAINING"
        with self.assertRaises(PermissionError):
            inv.review(**s)

    def test_live(self):
        s = self.sample()
        s["fixture_mode"] = 1
        with self.assertRaises(PermissionError):
            inv.review(**s)
