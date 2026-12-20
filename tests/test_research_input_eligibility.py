"""Offline tests with local data substitutes for every external dependency."""
import ast
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
import unittest
from zoneinfo import ZoneInfo

import pandas as pd

from app.research_input_eligibility import FIELDS, review_inputs

ROOT = Path(__file__).resolve().parents[1] / "app"


def tree(name):
    return ast.parse((ROOT / name).read_text(encoding="utf-8-sig"))


def isolated(path, method, **deps):
    node, = [n for n in tree(path).body if isinstance(n, ast.FunctionDef) and n.name == method]
    env = dict(datetime=datetime, timedelta=timedelta, timezone=timezone, ZoneInfo=ZoneInfo)
    env.update(deps)
    exec(compile(ast.Module(body=[node], type_ignores=[]), path, "exec"), env)
    return env[method]


def fixture():
    sessions = list(pd.bdate_range(end="2025-06-06", periods=252).strftime("%Y-%m-%d"))
    history = pd.DataFrame(dict(Symbol="FIX", Date=sessions, Volume=[100]*251 + [173], Close=50.0))
    avg = 2073 / 20
    stamp = int(datetime(2025, 6, 9, 14, tzinfo=timezone.utc).timestamp())
    snap = dict(Symbol="FIX", Yahoo_Bar_Date=sessions[-1], Finnhub_Quote_Date="2025-06-09",
                Finnhub_Quote_Timestamp=stamp, Snapshot_Collected_UTC="2025-06-09T14:01:00Z",
                Volume=173, Average_Volume=avg, RVOL=173/avg, Yahoo_Close=50.0)
    values = dict.fromkeys(FIELDS, 1.0)
    values.update(Symbol="FIX", Volume=173, Average_Volume=round(avg, 2), RVOL=173/avg,
                  Above_SMA20=True, Above_SMA50=False, Dollar_Volume=8650, Setup_Quality=80,
                  Risk_Reward=2.0, Overextended=False, Market_Regime="Bullish")
    before = pd.DataFrame([values])
    return dict(before=before, after=before.copy(), snapshots={"FIX": snap},
                histories={"FIX": history}, sessions=sessions,
                decision_utc="2025-06-09T14:03:00Z", fixture_mode=True)


class InputReview(unittest.TestCase):
    def setUp(self):
        self.data = fixture()
        self.snap = self.data["snapshots"]["FIX"]
        self.hist = self.data["histories"]["FIX"]

    def reject(self, message):
        with self.assertRaisesRegex(ValueError, message):
            review_inputs(**self.data)

    def test_report_is_stable_and_closed(self):
        original = self.hist.copy()
        first = review_inputs(**self.data)
        self.assertEqual(first, review_inputs(**self.data))
        pd.testing.assert_frame_equal(self.hist, original)
        self.assertEqual(first["feature_count"], 20)
        for key in ("dataset_approved", "training_authorized", "prediction_authorized",
                    "operational_authorization", "observation_clock_started"):
            self.assertIs(first[key], False)

    def test_predictor_field_order(self):
        node, = [n for n in tree("ml_predictor.py").body if isinstance(n, ast.Assign)
                 and ast.unparse(n.targets[0]) == "FEATURE_COLUMNS"]
        self.assertEqual(tuple(ast.literal_eval(node.value)), FIELDS)

    def test_daily_and_collection_contract(self):
        history = self.hist.copy()
        history["Date"] = pd.to_datetime(history["Date"])
        daily = isolated("providers/yahoo.py", "get_daily_data", pd=pd,
                         get_history=lambda symbol: history)("FIX")
        self.assertEqual(daily, {key: self.snap[key] for key in daily})
        validate = isolated("market_data.py", "_validate_provenance")
        actual = validate(self.snap, daily, datetime.fromisoformat(self.snap["Snapshot_Collected_UTC"]))
        self.assertEqual(actual, {key: self.snap[key] for key in actual})
        review_inputs(**self.data)

    def run_ranking(self, spy):
        strength = isolated("relative_strength.py", "calculate_relative_strength",
                            yf=SimpleNamespace(download=lambda *a, **kw: spy))
        rank = isolated("ranking.py", "calculate_rank_score", pd=pd)
        with redirect_stdout(StringIO()):
            ranked = rank(strength(self.data["before"]))
        self.data["after"] = ranked
        review_inputs(**self.data)
        return ranked

    def test_ranking_preserves_model_values(self):
        ranked = self.run_ranking(pd.DataFrame({"Close": range(100, 121)}))
        self.assertAlmostEqual(ranked["Relative_Strength"].iloc[0], -19)
        self.assertIn("Rank_Score", ranked)

    def test_empty_benchmark_fallback_preserves_inputs(self):
        ranked = self.run_ranking(pd.DataFrame())
        self.assertEqual(ranked["Relative_Strength"].iloc[0], 0)

    def test_no_implicit_fixture(self):
        del self.data["fixture_mode"]
        self.reject("Synthetic")

    def test_missing_feature(self):
        self.data["before"].pop("ATR")
        self.reject("Missing")

    def test_duplicate_feature(self):
        df = self.data["after"]
        self.data["after"] = pd.concat([df, df[["ATR"]]], axis=1)
        self.reject("duplicate columns")

    def test_duplicate_security(self):
        self.data["after"] = pd.concat([self.data["after"]]*2)
        self.reject("duplicate symbol")

    def test_nonfinite_every_field(self):
        for field in FIELDS:
            for bad in (float("nan"), float("inf"), float("-inf")):
                with self.subTest(field=field, bad=bad):
                    self.data["after"][field] = bad
                    self.reject("Invalid")
                    self.data["after"] = self.data["before"].copy()

    def test_non_numeric(self):
        self.data["after"]["RSI"] = "1"
        self.reject("Invalid")

    def test_invalid_flag(self):
        self.data["after"]["Above_SMA20"] = 2
        self.reject("binary")

    def test_feature_mutation(self):
        self.data["after"]["SMA20"] = 1.00001
        self.reject("changed")

    def test_unmatched_snapshot(self):
        self.data["snapshots"]["EXTRA"] = self.snap
        self.reject("inventory")

    def test_wrong_snapshot_symbol(self):
        self.snap["Symbol"] = "OTHER"
        self.reject("identity")

    def test_wrong_history(self):
        self.hist.loc[1, "Symbol"] = "OTHER"
        self.reject("Wrong history")

    def test_interior_gap(self):
        self.hist.drop(index=140, inplace=True)
        self.reject("schedule")

    def test_short_schedule(self):
        self.data["sessions"].pop()
        self.reject("schedule")

    def test_wrong_bar_date(self):
        self.snap["Yahoo_Bar_Date"] = "2025-06-05"
        self.reject("identity")

    def test_reserved_session(self):
        self.data["sessions"][-1] = "2026-10-01"
        self.reject("reserved")

    def test_quote_after_collection(self):
        self.snap["Finnhub_Quote_Timestamp"] += 61
        self.reject("Timing")

    def test_stale_quote(self):
        self.snap["Finnhub_Quote_Timestamp"] -= 1200
        self.reject("Timing")

    def test_stale_snapshot(self):
        self.data["decision_utc"] = "2025-06-09T17:01:01Z"
        self.reject("Timing")

    def test_future_snapshot(self):
        self.data["decision_utc"] = "2025-06-09T14:00:30Z"
        self.reject("Timing")

    def test_quote_ny_date(self):
        self.snap["Finnhub_Quote_Date"] = "2025-06-10"
        self.reject("dates")

    def test_wrong_close(self):
        self.snap["Yahoo_Close"] = 51
        self.reject("Yahoo_Close")

    def test_wrong_average(self):
        self.snap["Average_Volume"] = 100
        self.reject("Average_Volume")

    def test_wrong_rvol(self):
        self.snap["RVOL"] = round(self.snap["RVOL"], 2)
        self.reject("RVOL")

    def test_history_volume_mismatch(self):
        self.hist.loc[251, "Volume"] = 175
        self.reject("Volume")

    def test_assembled_volume_mismatch(self):
        for stage in ("before", "after"):
            self.data[stage]["Volume"] = 100
        self.reject("Liquidity")

    def test_prior_bar_outside_window_changes_evidence_only(self):
        first = review_inputs(**self.data)
        self.hist.loc[231, "Volume"] = 12345
        self.assertNotEqual(first["input_fingerprint"], review_inputs(**self.data)["input_fingerprint"])

    def test_row_order_independent_symbol_binding(self):
        self.data["snapshots"]["TWO"] = dict(self.snap, Symbol="TWO")
        self.data["histories"]["TWO"] = self.hist.assign(Symbol="TWO")
        base = self.data["before"]
        self.data["before"] = pd.concat([base, base.assign(Symbol="TWO", RSI=22)])
        self.data["after"] = self.data["before"].iloc[::-1].copy()
        self.assertEqual(review_inputs(**self.data)["symbols"], ("FIX", "TWO"))
        self.data["after"]["RSI"] = [1, 22]
        self.reject("changed")
