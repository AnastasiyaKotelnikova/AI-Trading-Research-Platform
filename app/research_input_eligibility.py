"""O8-B fixture-only prediction input review. Never loads or calls a model."""
import hashlib
import json
import math
from datetime import date, datetime, timedelta, timezone
from numbers import Real
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

FIELDS = (
    "Volume", "Return_5D", "Return_10D", "Return_20D", "RSI", "RSI_Change",
    "SMA20", "SMA50", "Above_SMA20", "Above_SMA50", "SMA_Gap",
    "Momentum_Acceleration", "Average_Volume", "RVOL", "Volatility_20D",
    "ATR", "ATR_Percent", "Range_Position", "Distance_From_52W_High", "Volume_Trend",
)
FLAGS = {"Above_SMA20", "Above_SMA50"}
NY = ZoneInfo("America/New_York")


def _require(ok, reason):
    if not ok:
        raise ValueError(reason)


def _number(value, name):
    if isinstance(value, (bool, np.bool_)):
        _require(name in FLAGS, "Boolean in " + name)
        return int(value)
    _require(isinstance(value, Real) and math.isfinite(value), "Invalid " + name)
    if name in FLAGS:
        _require(value in (0, 1), "Invalid binary flag")
    if name == "Volume":
        _require(0 <= value <= 2**53 and int(value) == value, "Invalid volume")
    return float(value)


def _day(text):
    _require(type(text) is str, "Expected ISO session")
    day = date.fromisoformat(text)
    _require(text == day.isoformat() and day.weekday() < 5 and text < "2026-10-01",
             "Invalid or reserved fixture session")
    return day


def _utc(text):
    _require(type(text) is str and text.endswith("Z"), "Expected UTC timestamp")
    dt = datetime.fromisoformat(text)
    _require(dt.isoformat(timespec="seconds").replace("+00:00", "Z") == text,
             "Expected canonical UTC seconds")
    return dt


def _frame(frame, fields):
    _require(isinstance(frame, pd.DataFrame) and not frame.empty and
             frame.columns.is_unique and set(fields) <= set(frame.columns),
             "Missing or duplicate columns")
    return frame.loc[:, list(fields)]


def _vectors(frame):
    result = {}
    for symbol, *values in _frame(frame, ("Symbol", *FIELDS)).itertuples(index=False, name=None):
        _require(type(symbol) is str and symbol and symbol == symbol.strip().upper()
                 and symbol not in result, "Invalid or duplicate symbol")
        result[symbol] = {k: _number(v, k) for k, v in zip(FIELDS, values)}
    return result


def _check_snapshot(snapshot, symbol, reference, decision):
    keys = {"Symbol", "Volume", "Average_Volume", "RVOL", "Yahoo_Close",
            "Yahoo_Bar_Date", "Finnhub_Quote_Date", "Finnhub_Quote_Timestamp",
            "Snapshot_Collected_UTC"}
    _require(type(snapshot) is dict and keys <= snapshot.keys(), "Incomplete snapshot")
    _require(snapshot["Symbol"] == symbol and _day(snapshot["Yahoo_Bar_Date"]) == reference,
             "Snapshot identity mismatch")
    ts = snapshot["Finnhub_Quote_Timestamp"]
    _require(type(ts) is int and 0 < ts < 2**32, "Invalid quote timestamp")
    quote = datetime.fromtimestamp(ts, timezone.utc)
    collected = _utc(snapshot["Snapshot_Collected_UTC"])
    # This offline audit requires causal ordering even within production clock tolerances.
    _require(quote <= collected <= decision and collected - quote <= timedelta(minutes=20)
             and decision - collected <= timedelta(hours=3), "Timing mismatch")
    day = _day(snapshot["Finnhub_Quote_Date"])
    _require(all(t.astimezone(NY).date() == day for t in (quote, collected, decision))
             and 1 <= (day - reference).days <= 5, "Source dates disagree")
    return {k: snapshot[k] for k in keys}


def review_inputs(*, before, after, histories, snapshots, sessions, decision_utc,
                  fixture_mode=False):
    """Supply a trusted synthetic schedule through the expected completed bar.

    DataFrames before/after are scanner rows surrounding ranking. Histories
    have ISO Date, Symbol, Volume and Close. Reject the entire batch on error.
    """
    _require(fixture_mode is True, "Synthetic fixtures required")
    days = tuple(_day(x) for x in sessions)
    _require(len(days) >= 252 and days == tuple(sorted(set(days))), "Invalid schedule")
    decision = _utc(decision_utc)
    inputs = _vectors(before)
    final = _vectors(after)
    _require(final == inputs, "Prediction input changed")
    _require(type(histories) is dict and type(snapshots) is dict and
             histories.keys() == snapshots.keys() == inputs.keys(), "Unmatched inventory")
    records = []
    for symbol in sorted(inputs):
        snap = _check_snapshot(snapshots[symbol], symbol, days[-1], decision)
        bars = _frame(histories[symbol], ("Symbol", "Date", "Volume", "Close"))
        _require(tuple(_day(x) for x in bars.Date) == days, "History schedule mismatch")
        _require(all(type(s) is str and s == symbol for s in bars.Symbol), "Wrong history")
        volumes = [_number(x, "Volume") for x in bars.Volume]
        closes = [_number(x, "Close") for x in bars.Close]
        _require(min(closes) > 0 and volumes[-1] > 0, "Invalid completed bar")
        mean = math.fsum(volumes[-20:]) / 20
        expected = dict(Volume=volumes[-1], Average_Volume=mean,
                        RVOL=volumes[-1] / mean, Yahoo_Close=closes[-1])
        for key, value in expected.items():
            observed = _number(snap[key], key)
            _require(observed == value if key == "Volume" else
                     math.isclose(observed, value, rel_tol=1e-12, abs_tol=0),
                     "Snapshot disagreement in " + key)
            snap[key] = observed
        vector = final[symbol]
        _require(vector["Volume"] == snap["Volume"] and vector["RVOL"] == snap["RVOL"]
                 and vector["Average_Volume"] == round(mean, 2), "Liquidity input mismatch")
        records.append(dict(snapshot=snap, inputs=vector, volumes=volumes, closes=closes))
    payload = dict(schedule=[d.isoformat() for d in days], decision=decision_utc,
                   records=records, fields=FIELDS, version=1)
    encoded = json.dumps(payload, sort_keys=True, allow_nan=False, separators=(",", ":"))
    return dict(status="SYNTHETIC_INPUTS_RECONCILED", symbols=tuple(sorted(inputs)),
                feature_count=len(FIELDS), session=days[-1].isoformat(),
                input_fingerprint=hashlib.sha256(encoded.encode()).hexdigest(),
                dataset_approved=False, prediction_authorized=False,
                training_authorized=False, operational_authorization=False,
                observation_clock_started=False)
