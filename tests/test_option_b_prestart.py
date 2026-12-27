from copy import deepcopy
import unittest
from app import research_option_b_prestart as pre
from tests import test_option_b_inventory as fixtures


class PrestartTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixtures.InventoryTests.setUpClass()
        cls.first = fixtures.InventoryTests().sample()
        cls.warm = fixtures.InventoryTests.plan["warmup_sessions"]

    def setUp(self):
        self.f = deepcopy(self.first)
        start = dict(session=self.warm[0], available_at="2026-11-02T21:00:00Z",
                     holdout=False, independent=True)
        self.p = dict(scope=pre.SCOPE, owner=pre.inv.PIN, security="SIMA",
                      purpose=self.f["purpose"], as_of="2027-01-13T22:00:00Z",
                      rows=[start]+deepcopy(self.f["rows"][:-1]), prior_use=["UNUSED"]*50)

    def check(self, mode=True, anchor=None):
        return pre.review(prestart=self.p, first=self.f, fixture_mode=mode,
                          expected_prestart=anchor or pre.dates._hash(self.p))

    def test_windows(self):
        r = self.check()
        self.assertEqual((r["overlap"],r["distinct_sessions"]), (49,51))
        self.assertEqual((r["prestart_only"],r["signal_only"]), ("2026-11-02","2027-01-14"))
        for key, count, n in [("prestart_pending",34,9),("first_pending",33,8)]:
            self.assertEqual(len(r[key]),count)
            self.assertEqual(sum("INSPECTED_RANGE" in x["reasons"] for x in r[key]),n)
            self.assertTrue(any("INCOMPLETE_NOV_12_INVENTORY" in x["reasons"] for x in r[key]))
        self.assertEqual(r["fixture_decision"], "REVIEW_REQUIRED")
        self.assertTrue(r["launch_reconfirmation_required"])
        for k in r:
            if k.endswith(("_verified","_authorized","_authorization","_started")):
                self.assertIs(r[k],False)
        self.assertEqual(r.pop("report_fingerprint"),pre.dates._hash(r))

    def test_unresolved(self):
        self.p["prior_use"][0]="UNKNOWN"
        self.assertIn("UNRESOLVED_USE",self.check()["prestart_pending"][0]["reasons"])

    def test_anchor(self):
        anchor=pre.dates._hash(self.p)
        self.p["prior_use"][0]="INSPECTED"
        with self.assertRaisesRegex(ValueError,"anchor"): self.check(anchor=anchor)

    def test_holdout(self):
        self.p["rows"][0]["holdout"]=True
        with self.assertRaisesRegex(ValueError,"declaration"): self.check()

    def test_unknown_independence(self):
        self.p["rows"][0]["independent"]=1
        with self.assertRaisesRegex(ValueError,"declaration"): self.check()

    def test_missing(self):
        self.p["rows"].pop(0)
        with self.assertRaisesRegex(ValueError,"Incomplete"): self.check()

    def test_repeated_session(self):
        self.p["rows"][0]=self.p["rows"][1]
        with self.assertRaisesRegex(ValueError,"declaration"): self.check()

    def test_changed_use(self):
        self.p["prior_use"][1]="UNKNOWN"
        with self.assertRaisesRegex(ValueError,"Overlapping"): self.check()

    def test_changed_time(self):
        self.p["rows"][1]["available_at"]="2026-11-03T22:00:00Z"
        with self.assertRaisesRegex(ValueError,"Overlapping"): self.check()

    def test_too_late(self):
        self.p["rows"][0]["available_at"]="2027-01-13T22:00:01Z"
        with self.assertRaisesRegex(ValueError,"availability"): self.check()

    def test_before_close(self):
        self.p["rows"][0]["available_at"]="2026-11-02T20:59:59Z"
        with self.assertRaisesRegex(ValueError,"availability"): self.check()

    def test_open(self):
        self.p["as_of"]="2027-01-14T14:30:00Z"
        with self.assertRaisesRegex(ValueError,"interval"): self.check()

    def test_security(self):
        self.p["security"]="SIMB"
        with self.assertRaisesRegex(ValueError,"context"): self.check()

    def test_wrong_signal(self):
        self.f["day"]="2027-01-15"
        with self.assertRaisesRegex(ValueError,"First signal"): self.check()

    def test_live(self):
        with self.assertRaises(PermissionError): self.check(mode=False)
