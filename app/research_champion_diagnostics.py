"""Draft O8-C diagnostics for supplied synthetic scores and scheduled closes."""
from fractions import Fraction
from math import isfinite
from sklearn.metrics import average_precision_score, roc_auc_score

from app.research_champion_design import HORIZON, review_design, _stamp
from app.research_champion_comparison import (
    CHAMPION, SCORE_UNIT, INTERVENTION, ANALYSIS, _keys, _require, fp,
)

SPEC = dict(analysis=fp(ANALYSIS), target="FIFTH_GT_103PCT_ALL_FIVE_GT_95PCT",
            horizon=5, precision="DECIMAL_TEXT_RATIO", bins=10,
            weighting="ONE_PER_MATURE_SECURITY_SESSION", incomplete="WITHHOLD_METRICS",
            metrics=["ROC_AUC", "AVERAGE_PRECISION", "BRIER", "PREVALENCE", "CALIBRATION"])


def _index(rows, expected, names):
    _require(type(rows) is list, "List required")
    result = {}
    for row in rows:
        _keys(row, "session security_id reason " + names)
        key = row["session"], row["security_id"]
        _require(key in expected and key not in result, "Unexpected or duplicate key")
        result[key] = row
    _require(result.keys() == expected, "Incomplete inventory")
    return result


def _value(row, field):
    value, reason = row[field], row["reason"]
    if value is None:
        _require(type(reason) is str and reason.strip(), "Missing reason")
    else:
        _require(reason is None and type(value) in (float, int) and
                 abs(value) <= 1.7976931348623157e308 and isfinite(value), "Invalid number")
    return value


def _summary(pairs):
    scores, labels = zip(*pairs)
    n = len(scores)
    both = len(set(labels)) == 2
    bins = [[] for _ in range(10)]
    for p, y in pairs:
        bins[min(int(Fraction(str(p))*10), 9)].append((p,y))
    return dict(prevalence=sum(labels)/n,
                roc_auc=float(roc_auc_score(labels,scores)) if both else None,
                average_precision=float(average_precision_score(labels,scores)) if both else None,
                brier=sum((p-y)**2 for p,y in pairs)/n,
                calibration=[dict(lower=i/10, upper=(i+1)/10, count=len(b),
                                  mean_score=sum(p for p,y in b)/len(b) if b else None,
                                  frequency=sum(y for p,y in b)/len(b) if b else None)
                             for i,b in enumerate(bins)])


def review_predictions(*, design, packet, expected_packet, outcomes, expected_outcomes,
                       fixture_mode=False):
    """Require separately anchored pre-outcome and outcome declarations."""
    _require(fixture_mode is True, "Synthetic only")
    _keys(design, "baseline plan prior_uses expected_baseline expected_plan expected_history")
    report = review_design(**design, fixture_mode=True)
    plan = design["plan"]
    _require(HORIZON == 5 and plan["analysis"] == fp(ANALYSIS)
             and plan["intervention"] == fp(INTERVENTION), "Wrong comparison proposal")
    _keys(packet, "design model unit spec sessions scores")
    _require(fp(packet) == expected_packet and packet["design"] == report["report_fingerprint"]
             and packet["spec"] == fp(SPEC) and packet["model"] == CHAMPION
             and packet["unit"] == SCORE_UNIT, "Score packet mismatch")
    days = plan["schedule"]
    clocks = packet["sessions"]
    _require(type(clocks) is list and len(clocks) == len(days), "Clock coverage")
    times = {}
    for d, clock in zip(days, clocks):
        _keys(clock, "session close_at decision_at")
        close, decision = _stamp(clock["close_at"]), _stamp(clock["decision_at"])
        _require(clock["session"] == close.date().isoformat() == decision.date().isoformat() == d
                 and close <= decision, "Clock mismatch")
        times[d] = close, decision
    windows = {}
    needed = set()
    for i, item in enumerate(plan["opportunities"]):
        for k in item["security_ids"]:
            window = [(day,k) for day in days[i:i+6]]
            windows[days[i],k] = window
            if len(window) == 6:
                needed.update(window)
    scores = _index(packet["scores"], windows.keys(), "probability scored_at")
    missing = []
    for (day,k), row in scores.items():
        p = _value(row,"probability")
        if p is None:
            _require(row["scored_at"] is None, "Absent score timestamp")
            missing.append([day,k,row["reason"]])
        else:
            _require(0 <= p <= 1 and times[day][0] <= _stamp(row["scored_at"]) <= times[day][1],
                     "Invalid or unavailable score")
    _keys(outcomes, "packet closes")
    _require(outcomes["packet"] == expected_packet and fp(outcomes) == expected_outcomes,
             "Outcome binding mismatch")
    rows = _index(outcomes["closes"], needed, "close")
    prices, gaps = {}, []
    for key,row in rows.items():
        value = _value(row,"close")
        if value is None:
            gaps.append([*key,row["reason"]])
        else:
            _require(value > 0, "Invalid close")
            prices[key] = Fraction(str(value))
    pairs, immature, incomplete = [], [], []
    for key,window in windows.items():
        if len(window) < 6:
            immature.append(list(key))
        elif any(w not in prices for w in window):
            incomplete.append(list(key))
        elif scores[key]["probability"] is not None:
            base,*future = [prices[w] for w in window]
            label = int(100*future[-1] > 103*base and 100*min(future) > 95*base)
            pairs.append((scores[key]["probability"],label))
    result = dict(scope="SYNTHETIC_DIAGNOSTICS_ONLY", packet=expected_packet,
                  outcomes=expected_outcomes, design=report["report_fingerprint"],
                  opportunities=len(windows), score_coverage=(len(windows)-len(missing))/len(windows),
                  missing_scores=sorted(missing), missing_closes=sorted(gaps),
                  immature=immature, incomplete_labels=incomplete, paired_count=len(pairs),
                  metrics=_summary(pairs) if pairs and not missing and not gaps else None,
                  dataset_approved=False, prediction_authorized=False, training_authorized=False,
                  operational_authorization=False, economic_acceptance=False,
                  observation_clock_started=False)
    result["report_fingerprint"] = fp(result)
    return result
