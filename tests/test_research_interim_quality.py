"""O7-C pure session accounting tests."""
import json
from pathlib import Path
import unittest

from app.research_interim_review import _summarize


class QualityTests(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[1] / "docs/O6_EVALUATION_CALENDAR_CONFIGURATION.json"
        plan = json.loads(path.read_text(encoding="utf-8-sig"))["verified_synthetic_calendar"]
        self.days = plan["sessions"][:60]
        self.rows = [dict(session=d, classification="LEGACY_SYNTHETIC",
                          recorded=True, economically_valid=False, missing_reason=None)
                     for d in self.days]

    def summary(self):
        return _summarize(self.rows, self.days, 57)

    def missing(self, index):
        self.rows[index].update(classification="MISSING", missing_reason="OUTAGE")

    def test_exact_threshold_is_descriptive(self):
        for i in range(3):
            self.missing(i)
        q = self.summary()
        self.assertEqual(q["raw_capture_fraction"], 0.95)
        self.assertTrue(q["raw_count_only_met"])
        self.assertFalse(q["economic_coverage_met"])
        self.assertEqual(q["missing_reasons"][self.days[1]], "OUTAGE")

    def test_one_short(self):
        for i in range(4):
            self.missing(i)
        q = self.summary()
        self.assertEqual(q["raw_count_shortfall"], 1)
        self.assertFalse(q["raw_count_only_met"])

    def test_full_quarantine(self):
        for r in self.rows:
            r["classification"] = "QUARANTINED"
        q = self.summary()
        self.assertEqual(q["raw_captures"], 60)
        self.assertEqual(q["valid_economic_sessions"], 0)
        self.assertFalse(q["economic_coverage_met"])

    def test_gap_across_weekend(self):
        self.missing(4)
        self.rows[5].update(classification="UNRECORDED", recorded=False)
        self.missing(9)
        q = self.summary()
        self.assertEqual(q["longest_capture_gap_sessions"], 2)
        self.assertEqual(q["recorded"], 59)
        self.assertEqual(q["unexplained_sessions"], [self.days[5]])

    def test_blank_reason(self):
        self.missing(0)
        self.rows[0]["missing_reason"] = " "
        with self.assertRaisesRegex(ValueError, "reason"):
            self.summary()

    def test_duplicate_day(self):
        self.rows[1] = self.rows[0]
        with self.assertRaisesRegex(ValueError, "alignment"):
            self.summary()

    def test_economic_override(self):
        self.rows[2]["economically_valid"] = True
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            self.summary()

    def test_future_in_prefix(self):
        self.rows[59]["classification"] = "FUTURE"
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            self.summary()
