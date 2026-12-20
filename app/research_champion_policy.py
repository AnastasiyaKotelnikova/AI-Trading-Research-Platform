"""Offline O8-C v1. No model, market, file, order or holdout access."""
from fractions import Fraction

from app.research_champion_comparison import (
    ANALYSIS, INTERVENTION, CHAMPION, compare_fixture, fp, _keys, _require, _number,
)
from app.research_champion_diagnostics import SPEC, review_predictions
from app.research_champion_design import AUTHORIZATION_FIELDS

POLICY = "941d8095c619089669ff99925f79b530d9b66d36e5dd2655f9b93d62ff3550d1"
GATES = ("independent post_o7_review unused sealed_october eligible history_verified "
         "approved_common_costs capital_protected no_early_stop no_tuning simulated_permission").split()


def _drawdown(rows):
    wealth = peak = Fraction(1)
    worst = Fraction(0)
    for row in rows:
        wealth *= 1 + Fraction(str(row["net_fraction"]))
        peak = max(peak, wealth)
        worst = max(worst, 1 - wealth / peak)
    return worst


def _decision(p, counts, interval, extra_dd, baseline, champion, adequate):
    breaches = []
    if extra_dd > Fraction(p["additional_drawdown_pp"],100):
        breaches.append("DRAWDOWN")
    if baseline and 100*champion > baseline*(100+p["relative_turnover_increase_pct"]):
        breaches.append("TURNOVER")
    if breaches:
        return "REJECT", breaches
    gaps = [key for key,limit in (
        ("scheduled",p["minimum_sessions"]), ("captured",p["minimum_captured"]),
        ("mature",p["minimum_mature"]), ("positive",p["minimum_per_class"]),
        ("negative",p["minimum_per_class"])) if counts[key] < limit]
    if counts["captured"]*p["minimum_sessions"] < counts["scheduled"]*p["minimum_captured"] and "captured" not in gaps:
        gaps.append("CAPTURE_RATIO")
    if not adequate:
        gaps.append("ADEQUACY")
    if not baseline:
        gaps.append("UNDEFINED_RELATIVE_TURNOVER")
    if interval["lower"] is None or interval["upper"] is None:
        gaps.append("INTERVAL")
    if gaps:
        return "INSUFFICIENT_EVIDENCE", gaps
    # Suppress floating-point averaging noise at the exact 2 bp boundary.
    lo, hi = (round(_number(interval[k]),15) for k in ("lower","upper"))
    _require(lo <= hi, "Invalid bounds")
    margin = p["margin_bps_per_session"]/10000
    if lo > margin:
        return "ACCEPT", ["LOWER_ABOVE_MARGIN"]
    if hi <= margin:
        return "REJECT", ["UPPER_AT_OR_BELOW_MARGIN"]
    return "INCONCLUSIVE", ["INTERVAL_SPANS_MARGIN"]


def _evaluate(p, bundle, anchor, audit):
    _require(fp(p) == POLICY and fp(ANALYSIS) == fp(p["analysis"]) and
             fp(INTERVENTION) == p["intervention"] and fp(SPEC) == p["diagnostics"]
             and CHAMPION == p["champion"], "Policy mismatch")
    _keys(bundle,"policy design gates adequate_before_freeze history_bars sessions packet outcomes evidence")
    _require(bundle["policy"] == POLICY and fp(bundle) == anchor, "Bundle mismatch")
    gates = bundle["gates"]
    _keys(gates," ".join(GATES))
    failed = [name for name in GATES if gates[name] is not True]
    if failed:
        return "BLOCKED", failed
    adequate = bundle["adequate_before_freeze"]
    _require(type(adequate) is bool, "Invalid adequacy declaration")
    design, packet = bundle["design"], bundle["packet"]
    outcomes, evidence = bundle["outcomes"], bundle["evidence"]
    diag = review_predictions(design=design, packet=packet, expected_packet=fp(packet),
                              outcomes=outcomes, expected_outcomes=fp(outcomes),fixture_mode=True)
    audit["diagnostics"] = diag["report_fingerprint"]
    days = design["plan"]["schedule"]
    sessions = bundle["sessions"]
    _require(type(sessions) is list and len(sessions)==len(days), "Session inventory")
    trades = {"baseline":Fraction(0), "champion":Fraction(0)}
    captured = 0
    for day, item, inv in zip(days,sessions,design["plan"]["opportunities"]):
        _keys(item,"session captured reason baseline champion")
        _require(item["session"] == day and type(item["captured"]) is bool, "Capture record")
        reason = item["reason"]
        if item["captured"]:
            _require(reason is None,"Unexpected reason")
            captured += 1
        else:
            _require(type(reason) is str and reason.strip() and not inv["security_ids"],
                     "Missing capture must be explicit and empty")
        for arm in trades:
            trades[arm] += Fraction(str(_number(item[arm])))
            _require(item[arm]>=0,"Negative turnover")
    _keys(evidence,"design_report model unit signals baseline champion")
    _require(evidence["design_report"]==diag["design"] and evidence["model"]==packet["model"]
             and evidence["unit"]==packet["unit"], "Comparison source mismatch")
    scores = {(r["session"],r["security_id"]):r for r in packet["scores"]}
    history = bundle["history_bars"]
    _require(type(history) is list and len(history)==len(scores),"Missing feature history")
    seen = set()
    for item in history:
        _keys(item,"session security_id bars")
        key = item["session"],item["security_id"]
        _require(key in scores and key not in seen and type(item["bars"]) is int
                 and item["bars"] >= p["feature_bars"],"Feature history mismatch")
        seen.add(key)
    signals = evidence["signals"]
    _require(type(signals) is list and len(signals)==len(days),"Signal inventory")
    for signal,clock,inv in zip(signals,packet["sessions"],design["plan"]["opportunities"]):
        _keys(signal,"session close_at decision_at candidates")
        _require(all(signal[k]==v for k,v in clock.items()),"Decision clock mismatch")
        rows = signal["candidates"]
        _require(type(rows) is list and sorted(r["security_id"] for r in rows)==inv["security_ids"],
                 "Candidate mismatch")
        for row in rows:
            _keys(row,"security_id symbol momentum_20 probability scored_at")
            score = scores[clock["session"],row["security_id"]]
            _require(fp([row["probability"],row["scored_at"]]) ==
                     fp([score["probability"],score["scored_at"]]),"Score mismatch")
    incomplete = False
    for arm in trades:
        ledger = evidence[arm]
        _keys(ledger,"arm execution returns")
        _require(ledger["execution"]==fp(design["baseline"]["execution"]) and ledger["arm"]==arm,
                 "Ledger mismatch")
        rows = ledger["returns"]
        _require(type(rows) is list,"Invalid valuations")
        dates = [r["session"] for r in rows]
        _require(dates==sorted(set(dates)) and set(dates)<=set(days),"Invalid valuation dates")
        incomplete |= dates!=days
    if diag["missing_scores"]:
        return "INSUFFICIENT_EVIDENCE", ["MISSING_SCORES"]
    if incomplete:
        return "INSUFFICIENT_EVIDENCE", ["MISSING_VALUATIONS"]
    cmp = compare_fixture(design=design,evidence=evidence,
                          expected_evidence=fp(evidence),fixture_mode=True)
    audit["comparison"] = cmp["report_fingerprint"]
    dd = {arm:_drawdown(evidence[arm]["returns"]) for arm in trades}
    n = diag["paired_count"]
    positive = round(n*diag["metrics"]["prevalence"]) if diag["metrics"] else 0
    counts = dict(scheduled=len(days),captured=captured,mature=n,positive=positive,negative=n-positive)
    interval = cmp["intervals"][str(p["analysis"]["primary"])]
    audit.update(drawdown={k:float(v) for k,v in dd.items()},
                 turnover={k:float(v) for k,v in trades.items()},intervals=cmp["intervals"],
                 counts=counts, mean_daily_net_difference=cmp["mean_daily_net_difference"])
    decision,reasons = _decision(p,counts,interval,dd["champion"]-dd["baseline"],
                                 trades["baseline"],trades["champion"],adequate)
    if diag["incomplete_labels"] or diag["metrics"] is None:
        counts.update(positive=None,negative=None)
        if decision!="REJECT" or reasons==["UPPER_AT_OR_BELOW_MARGIN"]:
            return "INSUFFICIENT_EVIDENCE", ["MISSING_LABELS"]
    return decision,reasons


def review_policy(*, policy, bundle, expected_bundle, fixture_mode=False):
    """All gates describe simulations. No operational decision is produced."""
    _require(fixture_mode is True,"Synthetic fixtures only")
    audit = {}
    try:
        decision,reasons = _evaluate(policy,bundle,expected_bundle,audit)
        audit["bundle"] = expected_bundle
        fp(audit)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,PermissionError):
        decision,reasons,audit = "BLOCKED",["INVALID_OR_UNBOUND_EVIDENCE"],{}
    result = dict(scope="SYNTHETIC_ONLY",policy=POLICY,fixture_decision=decision,
                  reasons=reasons,audit=audit,operational_verdict=None,
                  authorization_gates={k:False for k in AUTHORIZATION_FIELDS},
                  dataset_approved=False,access_authorized=False,training_authorized=False,
                  promotion_authorized=False,execution_authorized=False,prediction_authorized=False,
                  operational_authorization=False,observation_clock_started=False,
                  economic_acceptance=False)
    result["report_fingerprint"] = fp(result)
    return result
