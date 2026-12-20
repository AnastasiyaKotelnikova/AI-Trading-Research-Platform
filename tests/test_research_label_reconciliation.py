"""New O8-B fixtures. No production datasets or model artifacts."""
import unittest
import tempfile
from pathlib import Path
import pandas as pd

from app.research_label_reconciliation import reconcile_labels
from app.historical_ml_builder import REQUIRED_COLUMNS
from app.historical_ml_candidate_builder import process_stock

DAYS = ("2026-03-20", "2026-03-23", "2026-03-24", "2026-03-25",
        "2026-03-26", "2026-03-27", "2026-03-30", "2026-03-31")


def sample(days=DAYS, close=(100, 101, 102, 101, 102, 104, 105, 105)):
    series = [("FIX", d, p) for d, p in zip(days, close)]
    return dict(sessions=days, expected=[("FIX", days[0])], prices=series,
                feature_closes=series.copy(), candidates=[("FIX", days[0], 1)],
                fixture_mode=True)


def row(data):
    return reconcile_labels(**data)["rows"][0]


def legacy(tmp_path, count, changes):
    # Weekdays are synthetic fixtures, not an exchange calendar.
    dates = list(pd.bdate_range("2026-01-05", periods=count).strftime("%Y-%m-%d"))
    df = pd.DataFrame({k: [1.] * count for k in REQUIRED_COLUMNS
                       if not k.startswith("Future_")})
    df["Date"] = dates
    df["Close"] = 100.
    for i, value in changes.items():
        df.loc[i, "Close"] = float(value)
    path = tmp_path / "FIX_features.csv"
    df.to_csv(path, index=False)
    output = process_stock(path)
    if output.empty:
        return dates, df["Close"].tolist(), {}
    return dates, df["Close"].tolist(), dict(zip(output["Date"], output["Successful_Trade"].map(int)))


class LabelAudit(unittest.TestCase):

    def test_weekend_and_closed_permissions(self):
        result = reconcile_labels(**sample())
        assert result["issue_row_count"] == 0
        assert result["rows"][0]["horizon_end"] == DAYS[5]
        assert all(result[k] is False for k in (
            "dataset_approved", "training_authorized", "operational_authorization",
            "observation_clock_started"))

    def test_exact_thresholds_1(self):
        self._test_exact_thresholds(95, 110, 0)

    def test_exact_thresholds_2(self):
        self._test_exact_thresholds(96, 103, 0)

    def test_exact_thresholds_3(self):
        self._test_exact_thresholds(95.01, 103.01, 1)

    def test_exact_thresholds_4(self):
        self._test_exact_thresholds(94, 105, 0)

    def _test_exact_thresholds(self, low, end, expected):
        result = row(sample(close=[100, low, 102, 103, 102, end]))
        assert result["reference_label"] == expected
        assert ("LABEL_DISAGREEMENT" in result["issues"]) == (expected == 0)

    def test_missing_day_cannot_slide_to_later_close_1(self):
        self._test_missing_day_cannot_slide_to_later_close('prices', 'PRICE_GAP')

    def test_missing_day_cannot_slide_to_later_close_2(self):
        self._test_missing_day_cannot_slide_to_later_close('feature_closes', 'FEATURE_GAP')

    def _test_missing_day_cannot_slide_to_later_close(self, source, issue):
        data = sample()
        data[source].pop(2)
        data[source].append(("OTHER", DAYS[2], 102))
        result = row(data)
        assert issue in result["issues"]
        assert result["horizon_end"] == DAYS[5]
        if source == "prices":
            assert result["reference_label"] is None

    def test_close_mismatch(self):
        data = sample()
        data["feature_closes"][3] = ("FIX", DAYS[3], 80)
        assert "CLOSE_DISAGREEMENT" in row(data)["issues"]

    def test_truncated_window_has_no_label(self):
        result = row(sample(DAYS[:5]))
        assert result["reference_label"] is None
        assert "INCOMPLETE_SCHEDULE" in result["issues"]

    def test_purge_crossing_1(self):
        self._test_purge_crossing('2026-03-26')

    def test_purge_crossing_2(self):
        self._test_purge_crossing('2026-05-04')

    def _test_purge_crossing(self, start):
        days = tuple(pd.bdate_range(start, periods=6).strftime("%Y-%m-%d"))
        assert "PARTITION_CROSSING" in row(sample(days))["issues"]

    def test_purged_signal(self):
        assert "PURGED_DATE" in row(sample(["2026-05-08"]))["issues"]

    def test_duplicate_across_input_batches_1(self):
        self._test_duplicate_across_input_batches('prices')

    def test_duplicate_across_input_batches_2(self):
        self._test_duplicate_across_input_batches('feature_closes')

    def test_duplicate_across_input_batches_3(self):
        self._test_duplicate_across_input_batches('candidates')

    def test_duplicate_across_input_batches_4(self):
        self._test_duplicate_across_input_batches('expected')

    def _test_duplicate_across_input_batches(self, field):
        data = sample()
        data[field] += data[field][:1]
        with self.assertRaisesRegex(ValueError, "duplicate"):
            reconcile_labels(**data)

    def test_refuse_invalid_evidence_1(self):
        self._test_refuse_invalid_evidence('sessions', ['2026-10-01'])

    def test_refuse_invalid_evidence_2(self):
        self._test_refuse_invalid_evidence('sessions', ('2026-03-31', '2026-03-30', '2026-03-27', '2026-03-26', '2026-03-25', '2026-03-24', '2026-03-23', '2026-03-20'))

    def test_refuse_invalid_evidence_3(self):
        self._test_refuse_invalid_evidence('sessions', ['2026-03-21'])

    def test_refuse_invalid_evidence_4(self):
        self._test_refuse_invalid_evidence('fixture_mode', 1)

    def test_refuse_invalid_evidence_5(self):
        self._test_refuse_invalid_evidence('candidates', [('FIX', '2026-03-20', True)])

    def test_refuse_invalid_evidence_6(self):
        self._test_refuse_invalid_evidence('candidates', [('OTHER', '2026-03-20', 1)])

    def test_refuse_invalid_evidence_7(self):
        self._test_refuse_invalid_evidence('prices', [('FIX', '2026-03-20', float("nan"))])

    def test_refuse_invalid_evidence_8(self):
        self._test_refuse_invalid_evidence('prices', [('FIX', '2026-03-20', 0)])

    def _test_refuse_invalid_evidence(self, field, value):
        data = sample()
        data[field] = value
        with self.assertRaises(ValueError):
            reconcile_labels(**data)

    def test_actual_builder_path_condition(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        tmp_path = Path(temp.name)
        dates, _, labels = legacy(tmp_path, 55, {2: 94, 5: 110})
        assert labels[dates[0]] == 0

    def test_actual_builder_return_roundoff(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        tmp_path = Path(temp.name)
        dates, close, labels = legacy(tmp_path, 55, {5: 103})
        data = sample(dates, close)
        data["candidates"] = [("FIX", dates[0], int(labels[dates[0]]))]
        assert row(data)["issues"] == ("LABEL_DISAGREEMENT",)

    def test_actual_builder_extreme_exclusion(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        tmp_path = Path(temp.name)
        dates, close, labels = legacy(tmp_path, 55, {5: 200})
        assert dates[0] not in labels and dates[1] in labels
        data = sample(dates, close)
        data["candidates"] = []
        result = row(data)
        assert result["meets_legacy_exclusion"] is True
        assert result["issues"] == ("CANDIDATE_ABSENT",)

    def test_actual_builder_future_20_dependency(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        tmp_path = Path(temp.name)
        dates, _, labels = legacy(tmp_path, 55, {})
        assert dates[34] in labels and dates[35] not in labels
        assert dates[40] < dates[-1]

    def test_actual_builder_full_history_minimum(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        tmp_path = Path(temp.name)
        assert not legacy(tmp_path, 49, {})[2]
        assert len(legacy(tmp_path, 50, {})[2]) == 30

    def test_actual_builder_missing_session_slides_horizon(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        dates, close, _ = legacy(root, 60, {5: 104, 6: 99})
        path = root / "FIX_features.csv"
        pd.read_csv(path).drop(index=2).to_csv(path, index=False)
        first = process_stock(path).iloc[0]
        data = sample(dates, close)
        data["feature_closes"].pop(2)
        data["candidates"] = [("FIX", dates[0], int(first["Successful_Trade"]))]
        result = row(data)
        assert result["reference_label"] == 1
        assert result["issues"] == ("FEATURE_GAP", "LABEL_DISAGREEMENT")

    def test_positive_negative_and_absent_rows_reconcile(self):
        data = sample()
        for name in ("prices", "feature_closes"):
            data[name].extend(("SECOND", day, 100) for day in DAYS)
        data["expected"].extend([("SECOND", DAYS[0]), ("SECOND", DAYS[1])])
        data["candidates"].append(("SECOND", DAYS[0], 0))
        report = reconcile_labels(**data)
        assert [r["observed_label"] for r in report["rows"]] == [1, 0, None]
        assert report["issue_row_count"] == 1
        assert report["expected_count"] == 3 and report["observed_count"] == 2
