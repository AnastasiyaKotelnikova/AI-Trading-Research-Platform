"""O8-B characterization of synthetic bar features and scanner row assembly."""
import ast
import math
from pathlib import Path
import unittest

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1] / "app"


def source(name):
    return ast.parse((ROOT / name).read_text(encoding="utf-8-sig"))


def function(name, method):
    node, = [n for n in source(name).body if isinstance(n, ast.FunctionDef)
             and n.name == method]
    return node


def extract(name, method, *, indicators=False):
    # Only these local pure computation bodies are evaluated. Scanner imports,
    # models, providers, the breakout rule and module entry points stay outside.
    node = function(name, method)
    env = {"pd": pd, "math": math}
    if indicators:
        import ta
        env["ta"] = ta
    if method == "add_features":
        stop, = [i for i, n in enumerate(node.body) if isinstance(n, ast.Assign)
                 and ast.unparse(n.targets[0]) == "breakout"]
        node.body = node.body[:stop] + [ast.Return(value=ast.Name(id="result", ctx=ast.Load()))]
    tree = ast.fix_missing_locations(ast.Module(body=[node], type_ignores=[]))
    exec(compile(tree, name, "exec"), env)
    return env[method]


def columns(name):
    value, = [ast.literal_eval(n.value) for n in source(name).body
              if isinstance(n, ast.Assign) and ast.unparse(n.targets[0]) == "FEATURE_COLUMNS"]
    return value


FIELDS = columns("features.py")
ASOF = extract("integrated_scanner.py", "_history_asof_snapshot")


def bars():
    i = np.arange(340)
    close = 60.123 + i * 0.021 + np.sin(i * 0.37) * 2.3
    return pd.DataFrame(dict(Date=pd.bdate_range("2024-01-02", periods=len(i)),
                             Close=close, Adjusted_Close=close, Open=close - 0.1,
                             High=close + 0.67, Low=close - 0.51,
                             Volume=100003 + (i * 719) % 30011))


def stamp(df, index):
    return df.Date.iloc[index].date().isoformat()


def mapping():
    run = function("integrated_scanner.py", "run")
    record, = [n.args[0] for n in ast.walk(run) if isinstance(n, ast.Call)
               and ast.unparse(n.func) == "results.append" and isinstance(n.args[0], ast.Dict)]
    result = {}
    for key, expr in zip(record.keys, record.values):
        if isinstance(key, ast.Constant) and key.value in FIELDS:
            if key.value in result or not isinstance(expr, ast.Subscript):
                raise ValueError("Ambiguous feature source")
            result[key.value] = (ast.unparse(expr.value), ast.literal_eval(expr.slice))
    return result


class SourceReview(unittest.TestCase):
    def test_historical_and_scanner_momentum_on_nonzero_returns(self):
        for name, method in [("features.py", "build_features"),
                             ("feature_engineering.py", "add_features")]:
            expr, = [n.value for n in function(name, method).body if isinstance(n, ast.Assign)
                     and ast.unparse(n.targets[0]) == "df['Momentum_Acceleration']"]
            self.assertEqual(ast.unparse(expr), "df['Return_5D'] - df['Return_20D']")
            self.assertEqual(eval(compile(ast.Expression(expr), name, "eval"),
                                  {"df": {"Return_5D": 7, "Return_20D": 12}}), -5)

    def test_assembly_by_feature_origin(self):
        self.assertEqual(mapping(), {k: ("row" if k in {"RVOL", "Volume"} else "features", k)
                                     for k in FIELDS})

    def test_distinct_volume_inputs_survive_assembly(self):
        values = {"row": {"Volume": 234567, "RVOL": 2.75},
                  "features": dict.fromkeys(FIELDS, 1)}
        assembled = {k: values[src][col] for k, (src, col) in mapping().items()}
        self.assertEqual({k for k in FIELDS if assembled[k] != 1}, {"Volume", "RVOL"})

    def test_predictor_selects_twenty_ordered_columns(self):
        self.assertEqual(columns("ml_predictor.py"), FIELDS)
        self.assertEqual(len(set(FIELDS)), 20)
        node = function("ml_predictor.py", "add_ml_predictions")
        self.assertIn("X = df[FEATURE_COLUMNS]", ast.unparse(node))

    def test_asof_ignores_later_shock(self):
        df = bars()
        original = df.iloc[:275].copy()
        df.loc[275:, "Close"] = 9999.0
        pd.testing.assert_frame_equal(ASOF(df, stamp(df, 274)), original)

    def test_252_bar_minimum(self):
        df = bars()
        with self.assertRaises(ValueError):
            ASOF(df, stamp(df, 250))
        self.assertEqual(len(ASOF(df, stamp(df, 251))), 252)

    def test_missing_reference_refused(self):
        df = bars()
        with self.assertRaises(ValueError):
            ASOF(df.drop(index=278), stamp(df, 278))

    def test_duplicate_date_refused(self):
        df = bars()
        df.loc[2, "Date"] = df.Date.iloc[1]
        with self.assertRaises(ValueError):
            ASOF(df, stamp(df, 290))

    def test_unordered_refused(self):
        df = bars()
        with self.assertRaises(ValueError):
            ASOF(df.iloc[::-1], stamp(df, 290))

    def test_nonfinite_refused(self):
        df = bars()
        df.loc[260, "Close"] = np.inf
        with self.assertRaises(ValueError):
            ASOF(df, stamp(df, 290))

    def test_interior_gap_is_not_checked_by_bar_count(self):
        df = bars()
        result = ASOF(df.drop(index=256), stamp(df, 260))
        self.assertEqual(len(result), 260)
        self.assertNotIn(df.Date.iloc[256], set(result.Date))


class IndicatorReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build = staticmethod(extract("features.py", "build_features", indicators=True))
        cls.latest = staticmethod(extract("feature_engineering.py", "add_features", indicators=True))

    def test_prefix_and_future_mutation_all_features(self):
        df = bars()
        full = self.build(df)
        for size in (252, 277, 313):
            prefix = self.build(df.iloc[:size].copy())
            changed = df.copy()
            changed.loc[size:, ["Close", "Open", "Adjusted_Close", "High", "Low", "Volume"]] *= 3
            shock = self.build(changed)
            for other in (full, shock):
                pd.testing.assert_frame_equal(prefix[FIELDS], other[FIELDS].iloc[:size],
                                              check_exact=False, rtol=1e-12, atol=1e-12)

    def test_twenty_builder_values_at_scanner_precision(self):
        df = bars()
        for size in (252, 277, 313, 340):
            history = ASOF(df, stamp(df, size - 1))
            ref = self.build(history).iloc[-1]
            scanner = self.latest(history)
            for k in FIELDS:
                v = float(ref[k])
                self.assertTrue(math.isfinite(v), k)
                self.assertEqual(scanner[k], round(v, 2), (size, k))

    def test_rounding_changes_precision(self):
        df = bars()
        ref = self.build(df).iloc[-1]
        values = self.latest(df)
        self.assertNotEqual(values["Return_5D"], ref["Return_5D"])
        self.assertEqual(values["Return_5D"], round(float(ref["Return_5D"]), 2))

    def test_snapshot_deltas_vs_bar_features(self):
        df = bars()
        features = self.latest(df)
        snapshot = {"Volume": 919191, "RVOL": 9.5}
        origins = {"row": snapshot, "features": features}
        row = {k: origins[src][col] for k, (src, col) in mapping().items()}
        self.assertEqual({k for k in FIELDS if row[k] != features[k]}, set(snapshot))

    def test_zero_volume_denominators(self):
        df = bars()
        df.loc[len(df) - 20:, "Volume"] = 0
        ref = self.build(df).iloc[-1]
        latest = self.latest(ASOF(df, stamp(df, -1)))
        for key in ("RVOL", "Volume_Trend"):
            self.assertTrue(pd.isna(ref[key]) and pd.isna(latest[key]))

    def test_flat_range_undefined(self):
        df = bars()
        df.loc[len(df) - 20:, ["Close", "Adjusted_Close", "High", "Low", "Open"]] = 60.0
        self.assertTrue(pd.isna(self.build(df).iloc[-1]["Range_Position"]))
        self.assertTrue(pd.isna(self.latest(ASOF(df, stamp(df, -1)))["Range_Position"]))
