"""O8-B. Compare synthetic candidate labels with an independent fixture schedule.

Inputs are scoped to the same review slice. Supply expected (symbol, ISO date)
pairs before outcome filtering, observed (symbol, ISO date, binary label) rows,
and unfiltered (symbol, ISO date, close) histories. No files or model access.
"""
from datetime import date
from fractions import Fraction


def _day(value):
    if type(value) is not str or date.fromisoformat(value).isoformat() != value:
        raise ValueError("Expected an ISO session date")
    if value >= "2026-10-01":
        raise ValueError("Fixture ends before reserved October 2026")
    return value


def _index(rows, sessions, kind):
    result = {}
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) != (2 if kind == "expected" else 3):
            raise ValueError("Invalid " + kind + " row")
        symbol, day = row[:2]
        if type(symbol) is not str or not symbol or symbol != symbol.strip():
            raise ValueError("Invalid symbol")
        key = symbol, _day(day)
        if day not in sessions or key in result:
            raise ValueError("Off-calendar or duplicate " + kind + " key")
        value = None
        if kind == "candidate":
            value = row[2]
            if type(value) is not int or value not in (0, 1):
                raise ValueError("Invalid label")
        elif kind != "expected":
            if type(row[2]) not in (int, float, str):
                raise ValueError("Invalid close")
            value = Fraction(str(row[2]))
            if value <= 0:
                raise ValueError("Nonpositive close")
        result[key] = value
    return result


def _partition(day):
    if day <= "2026-03-31":
        return "TRAIN"
    if "2026-04-09" <= day <= "2026-05-07":
        return "VALIDATION"
    if day >= "2026-05-15":
        return "TEST"
    return "PURGED"


def reconcile_labels(*, sessions, expected, prices, feature_closes, candidates,
                     fixture_mode=False):
    """Audit supplied synthetic sessions only. Never certify a calendar or dataset."""
    if fixture_mode is not True:
        raise ValueError("Synthetic fixtures required")
    days = tuple(_day(day) for day in sessions)
    if not days or tuple(sorted(set(days))) != days or any(
        date.fromisoformat(day).weekday() >= 5 for day in days
    ):
        raise ValueError("Invalid fixture calendar")
    positions = {day: i for i, day in enumerate(days)}
    inputs = _index(expected, positions, "expected")
    if not inputs:
        raise ValueError("Empty expected inventory")
    raw = _index(prices, positions, "price")
    features = _index(feature_closes, positions, "feature")
    labels = _index(candidates, positions, "candidate")
    if labels.keys() - inputs.keys():
        raise ValueError("Unexpected candidate identity")

    rows = []
    for symbol, day in sorted(inputs):
        i = positions[day]
        window = days[i:i + 6]
        keys = [(symbol, d) for d in window]
        part = _partition(day)
        issues = []
        actual = labels.get((symbol, day))
        if actual is None:
            issues.append("CANDIDATE_ABSENT")
        if part == "PURGED":
            issues.append("PURGED_DATE")
        elif any(_partition(d) != part for d in window):
            issues.append("PARTITION_CROSSING")
        if len(window) != 6:
            issues.append("INCOMPLETE_SCHEDULE")
        if any(k not in raw for k in keys):
            issues.append("PRICE_GAP")
        if any(k not in features for k in keys):
            issues.append("FEATURE_GAP")
        if any(raw[k] != features[k] for k in keys if k in raw and k in features):
            issues.append("CLOSE_DISAGREEMENT")

        reference = None
        extreme = None
        if len(window) == 6 and all(k in raw for k in keys):
            base, *future = [raw[k] for k in keys]
            # Exact decimal inequalities avoid rounding at +3% and -5%.
            reference = int(100 * future[-1] > 103 * base and
                            100 * min(future) > 95 * base)
            extreme = future[-1] >= 2 * base
            if actual is not None and actual != reference:
                issues.append("LABEL_DISAGREEMENT")
        rows.append(dict(symbol=symbol, session=day, partition=part,
                         horizon_end=window[-1] if len(window) == 6 else None,
                         observed_label=actual, reference_label=reference,
                         meets_legacy_exclusion=extreme, issues=tuple(issues)))

    return dict(scope="SYNTHETIC_LABEL_RECONCILIATION", rows=tuple(rows),
                expected_count=len(inputs), observed_count=len(labels),
                issue_row_count=sum(bool(r["issues"]) for r in rows),
                dataset_approved=False, training_authorized=False,
                operational_authorization=False, observation_clock_started=False)
