"""Adapter tests for the two independent raw capture thresholds."""
import json
from pathlib import Path
import unittest

from app.research_extended_review import _reconcile


class ExtendedQuality(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[1] / "docs/O6_EVALUATION_CALENDAR_CONFIGURATION.json"
        self.plan = json.loads(path.read_text(encoding="utf-8-sig"))["verified_synthetic_calendar"]
        self.rows = [dict(session=d, economically_valid=False, recorded=True,
                          classification="LEGACY_SYNTHETIC", missing_reason=None)
                     for d in self.plan["sessions"]]

    def check_rows(self, missing=()):
        for index in missing:
            self.rows[index].update(classification="MISSING", missing_reason="FIXTURE_GAP")
        return _reconcile(self.rows, self.plan, self.plan["calendar_fingerprint"])

    def test_both_boundaries_and_reasons(self):
        q = self.check_rows([0, 1, 59, 60, 61, 119])
        self.assertTrue(q["both_raw_thresholds_met"])
        self.assertEqual(q["interim_prefix"]["raw_captures"], 57)
        self.assertEqual(q["full_window"]["raw_captures"], 114)
        self.assertEqual(q["full_window"]["longest_capture_gap_sessions"], 3)
        self.assertEqual(q["full_window"]["missing_reasons"]["2027-06-25"], "FIXTURE_GAP")
        self.assertFalse(q["full_window"]["economic_coverage_met"])

    def test_final_count_cannot_repair_interim(self):
        q = self.check_rows([0, 1, 2, 3, 60, 61])
        self.assertTrue(q["full_window"]["raw_count_only_met"])
        self.assertFalse(q["both_raw_thresholds_met"])

    def test_final_shortfall(self):
        q = self.check_rows(range(60, 67))
        self.assertTrue(q["interim_prefix"]["raw_count_only_met"])
        self.assertEqual(q["full_window"]["raw_count_shortfall"], 1)
        self.assertFalse(q["both_raw_thresholds_met"])

    def test_quarantine_never_earns_economic_credit(self):
        for row in self.rows:
            row["classification"] = "QUARANTINED"
        q = self.check_rows()
        self.assertTrue(q["both_raw_thresholds_met"])
        self.assertEqual(q["full_window"]["valid_economic_sessions"], 0)
        self.assertFalse(q["interim_prefix"]["economic_coverage_met"])

    def test_incomplete_never_invents_reason(self):
        self.rows[-1].update(classification="UNRECORDED", recorded=False)
        q = self.check_rows()
        self.assertIsNone(q["both_raw_thresholds_met"])
        self.assertFalse(q["inventory_complete"])
        self.assertEqual(q["full_window"]["missing_reasons"], {})
        self.assertEqual(q["full_window"]["unexplained_sessions"], ["2027-06-25"])

    def test_reject_tail(self):
        self.rows.append(dict(self.rows[-1], session="2027-06-28"))
        with self.assertRaisesRegex(ValueError, "alignment"):
            self.check_rows()
