"""New synthetic cases only. No historical observations or network clients."""
from copy import deepcopy
from pathlib import Path
from unittest import TestCase

from app import research_option_b_prestart_v2 as mod
from app.research_independent_calendar_v1 import build_candidate, fingerprint as fp
from app.research_independent_calendar_binding_v1 import build_binding
from app.research_independent_calendar_consumers_v1 import build_consumers
from app.research_option_b_binding_v2 import build


def context():
    root = Path(__file__).resolve().parents[1]
    c = build_candidate(start="2027-01-04", end="2029-11-29",
                        o8_start="2028-01-04", fixture_mode=True)
    b = build_binding(c, fp(c), root=root, fixture_mode=True)
    r = build_consumers(c, fp(c), b, fp(b), root=root, fixture_mode=True)
    result = build(c, fp(c), b, fp(b), r, fp(r), root=root, fixture_mode=True)
    return dict(result=result, expected_pin=result["binding_fingerprint"],
                candidate=c, candidate_pin=fp(c), binding=b, binding_pin=fp(b),
                consumers=r, consumers_pin=fp(r), root=root, fixture_mode=True)


def example():
    args = context()
    m = args["result"]["manifest"]
    days = m["warmup_sessions"] + m["evaluation_sessions"][:1]
    ex = mod.xcals.get_calendar("XNYS")
    roster = ["SIMA", "SIMB"]
    archive = {"prior": fp("archive")}
    checks = dict(prior=dict(source=archive["prior"], calendar=m["calendar"],
        by_security={k: {name: dict(finding="ABSENT", evidence=fp([k, name]))
                         for name in mod.CHECKS} for k in roster}))
    scope = dict(binding=args["expected_pin"], cutoff="2026-12-19", roster=roster,
                 archive=archive, checks=checks, inventory_complete=True)

    def snapshot(dates):
        rows = {}
        for key in roster:
            rows[key] = [dict(session=d, security=key,
                available_at=ex.session_close(d).isoformat(), holdout=False, independent=True,
                prior_use="UNUSED", quarantined=False, coverage=dict.fromkeys(mod.COVERAGE, True),
                sources={field: fp([key, d, field]) for field in mod.SOURCES}) for d in dates]
        return dict(scope=fp(scope), rows=rows, as_of=ex.session_close(dates[-1]).isoformat())

    pre, first = snapshot(days[:-1]), snapshot(days[1:])
    return dict(**args, scope=scope, scope_pin=fp(scope), prestart=pre, prestart_pin=fp(pre),
                first=first, first_pin=fp(first))


class FutureOnly(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.template = example()

    def setUp(self):
        self.a = deepcopy(self.template)
        self.s = self.a["scope"]
        self.p = self.a["prestart"]["rows"]["SIMB"]
        self.f = self.a["first"]["rows"]["SIMB"]

    def reject(self, message):
        self.a["scope_pin"] = fp(self.s)
        for name in ("prestart", "first"):
            self.a[name]["scope"] = fp(self.s)
            self.a[name+"_pin"] = fp(self.a[name])
        with self.assertRaisesRegex(ValueError, message):
            mod.review_prestart(**self.a)

    def test_continuity(self):
        out = mod.review_prestart(**self.a)
        report = out["report"]
        self.assertEqual(out["report_fingerprint"], fp(report))
        self.assertEqual(report["fixture_status"], "SYNTHETIC_CONTINUITY_MATCH")
        self.assertEqual((report["overlap"], report["distinct_sessions"]), (49, 51))
        self.assertEqual(set(report["history_pins"]), {"SIMA", "SIMB"})
        self.assertEqual(self.a, self.template)
        for k in (*mod.FLAGS, "q2_closed", "q3_qualified", "q4_qualified", "q5_qualified",
                  "native_ranking_eligible", "actual_remediation_excluded", "quarantine_released",
                  "trading_authorized", "calendar_approved", "historical_independence_verified"):
            self.assertIs(report[k], False)

    def test_prestart_only(self):
        self.a.update(first=None, first_pin=None)
        r = mod.review_prestart(**self.a)["report"]
        self.assertEqual(r["fixture_status"], "FIRST_SIGNAL_PENDING")
        self.assertIsNone(r["overlap"])
        self.assertIs(r["q5_qualified"], False)

    def test_fixture_gate(self):
        self.a["fixture_mode"] = 1
        with self.assertRaises(PermissionError):
            mod.review_prestart(**self.a)

    def test_binding_substitution(self):
        self.a["expected_pin"] = fp("different")
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            mod.review_prestart(**self.a)

    def test_scope_anchor(self):
        self.s["inventory_complete"] = False
        with self.assertRaisesRegex(ValueError, "Scope anchor"):
            mod.review_prestart(**self.a)

    def test_new_cutoff(self):
        self.s["cutoff"] = self.p[0]["session"]
        self.reject("cutoff")

    def test_cutoff_rollback(self):
        self.s["cutoff"] = "2026-01-01"
        self.reject("cutoff")

    def test_incomplete_inventory(self):
        self.s["inventory_complete"] = False
        self.reject("Incomplete dependency")

    def test_omitted_archive(self):
        self.s["archive"]["other"] = fp("other")
        self.reject("fields")

    def test_direct_use(self):
        self.s["checks"]["prior"]["by_security"]["SIMB"]["direct"]["finding"] = "PRESENT"
        self.reject("dependency unresolved")

    def test_unknown_indirect_use(self):
        self.s["checks"]["prior"]["by_security"]["SIMB"]["indirect"]["finding"] = "UNKNOWN"
        self.reject("dependency unresolved")

    def test_forward_five(self):
        self.s["checks"]["prior"]["by_security"]["SIMA"]["label_5"]["finding"] = "PRESENT"
        self.reject("dependency unresolved")

    def test_forward_twenty(self):
        del self.s["checks"]["prior"]["by_security"]["SIMB"]["label_20"]
        self.reject("fields")

    def test_excluded_source(self):
        self.f[-1]["sources"]["revision"] = self.s["archive"]["prior"]
        self.reject("Excluded source")

    def test_roster(self):
        del self.a["first"]["rows"]["SIMB"]
        self.reject("fields")

    def test_holdout(self):
        self.p[0]["holdout"] = True
        self.reject("Ineligible")

    def test_unknown_use(self):
        self.p[0]["prior_use"] = "UNKNOWN"
        self.reject("Ineligible")

    def test_quarantine(self):
        self.f[-1]["quarantined"] = True
        self.reject("Ineligible")

    def test_action_gap(self):
        self.p[0]["coverage"]["actions_complete"] = False
        self.reject("Incomplete Q4")

    def test_missing_mapping(self):
        del self.f[-1]["sources"]["identity"]
        self.reject("fields")

    def test_late(self):
        self.p[0]["available_at"] = self.a["first"]["as_of"]
        self.reject("Unavailable")

    def test_prestart_deadline(self):
        self.a["prestart"]["as_of"] = self.a["first"]["as_of"]
        self.reject("Decision outside")

    def test_wrong_day(self):
        self.f[-1]["session"] = self.f[-2]["session"]
        self.reject("Row identity")

    def test_shared_revision(self):
        self.f[48]["sources"]["raw_price"] = fp("revised")
        self.reject("Shared history")

    def test_missing_row(self):
        self.p.pop(0)
        self.reject("Expected 50")

    def test_window_tamper(self):
        self.f[-1]["sources"]["membership"] = fp("other")
        with self.assertRaisesRegex(ValueError, "Window anchor"):
            mod.review_prestart(**self.a)
