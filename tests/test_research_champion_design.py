"""New O8-C tests. Reuse the baseline fixture factory without running its tests."""
from copy import deepcopy
from datetime import date, timedelta
import unittest

from app import research_champion_design as design
from app.research_prospective_protocol import protocol_fingerprint as fp
from tests import test_research_prospective_protocol as baseline_cases


def weekdays(start, count):
    result = []
    while len(result) < count:
        if start.weekday() < 5:
            result.append(start.isoformat())
        start += timedelta(days=1)
    return result


class Review(unittest.TestCase):
    def setUp(self):
        fixture = baseline_cases.ProspectiveProtocolAcceptance()
        fixture.setUp()
        self.base = fixture.protocol
        sessions = weekdays(date(2029, 1, 8), 120)
        self.base.update(experiment_id="SYNTHETIC_O8_C", prepared_at="2028-12-01T15:00:00Z")
        self.base["evaluation"].update(start=sessions[0], end=sessions[-1])
        self.base["development_periods"] = {
            k: [dict(start="2026-01-01", end="2026-05-15")]
            for k in design.DEVELOPMENT_CATEGORIES}
        inventory = [dict(session=d, security_ids=["FIX1", "FIX2"]) for d in sessions]
        self.plan = dict(
            baseline=fp(self.base), champion=design.CHAMPION, registry=design.REGISTRY,
            model_id="model_v33", exclusion=design.EXCLUSION, schedule=sessions,
            warmup=weekdays(date(2028, 1, 3), 252), freeze="2028-12-21T12:00:00Z",
            reconfirmed="2029-01-05T12:00:00Z", opportunities=inventory,
            champion_opportunities=deepcopy(inventory),
            exposures={k: dict(cutoff="2028-12-19", last_available="2028-12-20T17:00:00Z")
                       for k in design.DEVELOPMENT_CATEGORIES})
        for name in ("analysis", "features", "intervention", "dataset_spec", "environment"):
            self.plan[name] = fp({"synthetic": name})
        self.history = [dict(experiment_id="PRIOR", start="2027-07-02", end="2027-07-30")]

    def check(self, **overrides):
        params = dict(baseline=self.base, plan=self.plan, prior_uses=self.history,
                      expected_baseline=fp(self.base), expected_plan=fp(self.plan),
                      expected_history=fp(self.history), fixture_mode=True)
        params.update(overrides)
        return design.review_design(**params)

    def reject(self, reason, **kw):
        with self.assertRaisesRegex(ValueError, reason):
            self.check(**kw)

    def test_complete_report_and_no_authorizations(self):
        r = self.check()
        self.assertFalse(any(r["authorization_gates"].values()))
        for name in (*design.AUTHORIZATION_FIELDS, "access_authorized", "dataset_approved",
                     "prediction_authorized", "operational_authorization", "observation_clock_started"):
            self.assertIs(r[name], False)

    def test_deterministic_no_mutation(self):
        old = deepcopy(self.plan)
        r = self.check()
        self.assertEqual(r, self.check())
        self.assertEqual(self.plan, old)
        digest = r.pop("report_fingerprint")
        self.assertEqual(digest, fp(r))

    def test_no_tail(self):
        report = self.check()
        rows = report["horizons"]
        self.assertEqual(report["contained_signal_dates"], 115)
        self.assertEqual(rows[114]["label_end"], self.plan["schedule"][-1])
        self.assertEqual([r["label_end"] for r in rows[-5:]], [None]*5)

    def test_absence_never_compresses_schedule(self):
        for key in ("opportunities", "champion_opportunities"):
            self.plan[key][1]["security_ids"] = []
        self.assertEqual(self.check()["horizons"][0]["label_end"], self.plan["schedule"][5])

    def test_fixture_guard(self):
        self.reject("fixture", fixture_mode=1)

    def test_no_evaluation_override(self):
        self.plan["execution_authorized"] = True
        self.reject("fields")

    def test_preserve_model_independent_baseline(self):
        self.base["strategy"]["model_usage"] = "model_v33"
        self.reject("Model-independent")

    def test_changed_execution_costs(self):
        self.base["execution"]["slippage_bps"] += 1
        self.reject("identity")

    def test_wrong_baseline_anchor(self):
        self.reject("Baseline anchor", expected_baseline="a"*64)

    def test_change_after_freeze(self):
        old = fp(self.plan)
        self.plan["intervention"] = "b"*64
        self.reject("Plan anchor", expected_plan=old)

    def test_deleted_previous_use(self):
        old = fp(self.history)
        self.history.clear()
        self.reject("History anchor", expected_history=old)

    def test_altered_protected_identity(self):
        for k in ("champion", "registry", "exclusion", "model_id"):
            old = self.plan[k]
            self.plan[k] = "f"*64
            self.reject("identity")
            self.plan[k] = old

    def test_missing_analysis(self):
        self.plan["analysis"] = ""
        self.reject("fingerprint")

    def test_o7_window_excluded(self):
        self.plan["schedule"] = weekdays(date(2027, 1, 4), 120)
        self.base["prepared_at"] = "2026-12-22T10:00:00Z"
        self.base["evaluation"].update(start=self.plan["schedule"][0], end=self.plan["schedule"][-1])
        self.plan["baseline"] = fp(self.base)
        self.reject("post-O7")

    def test_october_warmup(self):
        self.plan["warmup"][0] = "2026-10-05"
        self.reject("reserved")

    def test_future_warmup(self):
        self.plan["warmup"][-1] = self.plan["schedule"][0]
        self.reject("warm-up")

    def test_short_history(self):
        self.plan["warmup"].pop()
        self.reject("warm-up")

    def test_duplicate_day(self):
        self.plan["schedule"][2] = self.plan["schedule"][1]
        self.reject("order")

    def test_short_window(self):
        self.plan["schedule"].pop(10)
        self.reject("Schedule")

    def test_freeze_before_preparation(self):
        self.plan["freeze"] = "2028-11-30T12:00:00Z"
        self.reject("chronology")

    def test_reconfirmation_too_late(self):
        self.plan["reconfirmed"] = "2029-01-08T00:00:00Z"
        self.reject("chronology")

    def test_stale_reconfirmation(self):
        self.plan["reconfirmed"] = "2028-12-20T00:00:00Z"
        self.reject("chronology")

    def test_missing_development_category(self):
        del self.plan["exposures"]["feature_development"]
        self.reject("inventory")

    def test_empty_ranges(self):
        self.base["development_periods"]["model_selection"] = []
        self.plan["baseline"] = fp(self.base)
        self.reject("ranges")

    def test_attestation_alone_insufficient(self):
        self.plan["exposures"]["previously_inspected_outcomes"]["cutoff"] = "2026-12-19"
        self.reject("Post-O7")

    def test_stale_cutoff(self):
        self.plan["exposures"]["model_selection"]["cutoff"] = "2026-12-18"
        self.reject("Stale")

    def test_delayed_outcome(self):
        self.plan["exposures"]["model_selection"]["last_available"] = "2028-12-21T12:00:01Z"
        self.reject("post-freeze")

    def test_reused_id(self):
        self.history[0]["experiment_id"] = self.base["experiment_id"]
        self.reject("Reused")

    def test_partial_reveal_under_different_id(self):
        self.history[0]["end"] = self.plan["schedule"][0]
        self.reject("Reused")

    def test_unrecorded_exposure(self):
        self.history[0]["end"] = "2028-12-20"
        self.reject("Undeclared")

    def test_different_security_same_count(self):
        self.plan["champion_opportunities"][4]["security_ids"][1] = "OTHER"
        self.reject("mismatch")

    def test_duplicate_identity(self):
        self.plan["opportunities"][0]["security_ids"] = ["A", "A"]
        self.reject("inventory")

    def test_missing_session(self):
        self.plan["champion_opportunities"].pop()
        self.reject("Missing paired")

    def test_tail_only(self):
        for row in self.plan["opportunities"][:-5]:
            row["security_ids"] = []
        self.reject("mature")
