"""O9-J synthetic interruption and refusal cases."""
import json
from pathlib import Path
import runpy
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from app import research_o9_j as j

ROOT = Path(__file__).resolve().parents[1]


class Recovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.desk = runpy.run_path(str(ROOT / "scripts/scanner_desk.py"))
        cfg = cls.cfg = json.loads((ROOT / cls.desk["CAL"]).read_bytes())
        cfg["desk_policy"] = cls.desk["policy"]([
            json.loads((ROOT / "docs" / ("O6_" + k + ".json")).read_bytes())
            for k in ("STRATEGY_PORTFOLIO_CONFIGURATION", "FINAL_RESEARCH_CONFIGURATION_CANDIDATE",
                      "RESEARCH_CONFIGURATION_FREEZE")])
        _, _, cls.e = cls.desk["native"](cfg)
        with tempfile.TemporaryDirectory() as d:
            cls.reference = j.h.cycle(cfg, cls.e, Path(d)/"ref.synthetic.sqlite3", fixture_mode=True)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)/"restart.synthetic.sqlite3"

    def cycle(self, **kwargs):
        return j.cycle(self.cfg, self.e, self.path, fixture_mode=True, **kwargs)

    def stop(self, n):
        with self.assertRaises(j.Interrupted) as caught:
            self.cycle(interrupt_after=n)
        self.assertEqual(caught.exception.count, n)
        return caught.exception.head

    def boundary(self, n):
        head = self.stop(n)
        calls = []
        original = j.g.SyntheticPaperJournal.apply

        def record(obj, **kwargs):
            calls.append(kwargs["command_id"])
            return original(obj, **kwargs)

        with patch.object(j.g.SyntheticPaperJournal, "apply", record):
            result = self.cycle(expected_head=head)
        self.assertEqual(len(calls), 13-n)
        self.assertEqual(result, self.reference)
        self.assertEqual(len(result["net"]["transactions"]), 6)
        self.assertEqual(result["net"]["equity"], "7064.0748")

    def test_desk(self):
        report = j.desk_cycle(self.cfg, self.e, self.path, fixture_mode=True)
        self.assertEqual(report, self.reference)
        self.assertIn("No duplicate fills", self.desk["cycle_panel"](report, self.e))

    def test_wrong_head(self):
        self.stop(2)
        with self.assertRaisesRegex(ValueError, "Checkpoint mismatch"):
            self.cycle(expected_head=j.HEADS[1])

    def test_corruption(self):
        head = self.stop(3)
        db = sqlite3.connect(self.path)
        try:
            db.execute("UPDATE journal SET fingerprint='invalid' WHERE sequence=2")
            db.commit()
        finally:
            db.close()
        with self.assertRaises(ValueError):
            self.cycle(expected_head=head)

    def test_truncation(self):
        head = self.stop(3)
        db = sqlite3.connect(self.path)
        try:
            db.execute("DELETE FROM journal WHERE sequence=3")
            db.commit()
        finally:
            db.close()
        with self.assertRaisesRegex(ValueError, "Checkpoint mismatch"):
            self.cycle(expected_head=head)

    def test_missing(self):
        with self.assertRaises(ValueError):
            self.cycle(expected_head=j.HEADS[6])
        self.assertFalse(self.path.exists())

    def test_locked(self):
        with self.assertRaises(PermissionError):
            j.cycle(self.cfg, self.e, self.path, fixture_mode=1)
        self.assertFalse(self.path.exists())

    def test_input_drift(self):
        head = self.stop(1)
        with self.assertRaises(ValueError):
            j.cycle(self.cfg, dict(self.e, scanner={}), self.path,
                    fixture_mode=True, expected_head=head)
        self.assertEqual(j.g.SyntheticPaperJournal(self.path, fixture_mode=True)
                         .recover()["command_count"], 1)


for i in range(1, 14):
    setattr(Recovery, f"test_resume_{i:02}", lambda self, n=i: self.boundary(n))

if __name__ == "__main__":
    unittest.main()
