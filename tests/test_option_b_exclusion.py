import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from app import research_option_b_exclusion as audit


class ExclusionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = audit.assess(fixture_mode=True)
        cls.plan = audit.history.build(fixture_mode=True)

    def test_original_period_not_transferred(self):
        self.assertEqual(self.report["source_period"], ["2027-01-04","2027-06-25"])
        self.assertEqual(self.report["option_b_period"], ["2027-01-14","2027-07-08"])
        self.assertTrue(self.report["launch_reconfirmation_required"])

    def test_evaluation_dates(self):
        self.assertEqual(self.report["evaluation_sessions"],120)
        self.assertEqual(self.report["evaluation_dates_at_or_before_cutoff"],0)

    def test_warmup_and_inclusive(self):
        for name,counts in [("pre_start",(34,9,0)),("first_inclusive",(33,8,0))]:
            s=self.report[name]
            self.assertEqual((s["at_or_before_cutoff"],s["inspected_november"],s["october_2026"]),counts)

    def test_distinct_boundaries(self):
        self.assertEqual(self.report["first_without_inspected_november"],"2027-01-27")
        self.assertEqual(self.report["first_entirely_after_cutoff"],"2027-03-04")
        self.assertEqual(self.report["windows_requiring_cutoff_review"],33)

    def test_no_calendar_based_approval(self):
        for key in ("history_independence_verified","calendar_eligibility_verified",
                    "holdout_exclusions_verified","independent_external_verification",
                    "complete_historical_inventory_verified","operational_authorization",
                    "observation_clock_started","collection_authorized","execution_authorized"):
            self.assertIs(self.report[key],False)

    def test_nonfixture(self):
        with self.assertRaises(PermissionError):
            audit.assess(fixture_mode=1)

    def test_changed_record_even_if_rehashed(self):
        record=json.loads(audit.FILE.read_text(encoding="utf8"))
        record.pop("record_fingerprint")
        record["launch_reconfirmation_required"]=False
        record["record_fingerprint"]=audit._hash(record)
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"changed.json"
            p.write_text(json.dumps(record))
            with patch.object(audit,"FILE",p),self.assertRaisesRegex(ValueError,"record changed"):
                audit.assess(fixture_mode=True)

    def test_calendar_mutation(self):
        altered=dict(self.plan,sessions=list(self.plan["sessions"])[1:])
        with patch.object(audit.history,"build",return_value=altered),self.assertRaisesRegex(ValueError,"schedule changed"):
            audit.assess(fixture_mode=True)

    def sample(self):
        c=self.plan
        ex=audit.history.xcals.get_calendar("XNYS")
        day=c["sessions"][0]
        rows=[dict(session=d,available_at=ex.session_close(d).isoformat(),independent=True,holdout=False)
              for d in list(c["warmup_sessions"])[1:]+[day]]
        return dict(day=day,decision=day+"T22:00:00Z",rows=rows,
                    purpose="INDICATOR_INITIALIZATION",fixture_mode=True)

    def test_native_success_remains_unverified(self):
        result=audit.review_history(**self.sample())
        self.assertEqual(result["inclusive_window"]["at_or_before_cutoff"],33)
        self.assertIs(result["history_independence_verified"],False)
        self.assertIs(result["operational_authorization"],False)

    def test_native_holdout_rejected(self):
        s=self.sample()
        s["rows"][0]["holdout"]=True
        with self.assertRaisesRegex(ValueError,"Ineligible"):
            audit.review_history(**s)

    def test_native_unknown_independence_rejected(self):
        s=self.sample()
        s["rows"][0]["independent"]=None
        with self.assertRaisesRegex(ValueError,"Ineligible"):
            audit.review_history(**s)

    def test_non_indicator_use_rejected(self):
        s=self.sample()
        s["purpose"]="TRAINING"
        with self.assertRaises(PermissionError):
            audit.review_history(**s)
