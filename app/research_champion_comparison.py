"""O8-C offline proposal. No models, providers, holdings or execution."""
from math import ceil, isfinite
import numpy as np

from app.research_champion_design import review_design, CHAMPION, _stamp
from app.research_prospective_protocol import protocol_fingerprint as fp

STRATEGY = "5130e10dba01e684792d0b642f798aeae187b0105ae649cfdac505c3f2309dd7"
FORMULA = "adjusted_close_t / adjusted_close_t_minus_20 - 1"
BASE_ORDER = "MOMENTUM_DESC_SYMBOL_ASC"
SCORE_UNIT = "RAW_POSITIVE_CLASS_PROBABILITY"
INTERVENTION = dict(strategy_record=STRATEGY, champion=CHAMPION, unit=SCORE_UNIT,
                    baseline=BASE_ORDER, order="PROBABILITY_DESC_MOMENTUM_DESC_SYMBOL_ASC",
                    missing="BLOCK_COMPARISON", stage="BEFORE_CAPACITY")
ANALYSIS = dict(measure="CHAMPION_MINUS_BASELINE_DAILY_NET_FRACTION",
                method="NONCIRCULAR_MOVING_BLOCK_PERCENTILE", primary=10,
                sensitivities=[5, 20], confidence=0.95, replications=10000, seed=42,
                minimum="TWO_BLOCKS_ENGINEERING_ONLY")
CONVENTIONS = dict(allocation_rule="REQUEST_20_PERCENT_PREVIOUS_CLOSING_EQUITY_SUBJECT_TO_ALL_CAPS",
                   starting_capital=7000, max_positions=5, max_position_weight=.2,
                   max_total_exposure=.9, minimum_cash_weight=.1, max_sector_weight=.4,
                   max_trade_risk_weight=.01, max_portfolio_risk_weight=.05,
                   holding_sessions=10, entry_delay_sessions=1, stop_pct=5, target_pct=10,
                   minimum_price=5, minimum_average_dollar_volume=1000000,
                   liquidity_lookback=20, leverage=False)


def _require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _keys(row, names):
    _require(type(row) is dict and set(row) == set(names.split()), "Invalid field inventory")


def _number(value):
    _require(type(value) in (int, float) and abs(value) <= np.finfo(float).max and isfinite(value), "Finite number required")
    return value


def _rank(item, expected):
    _keys(item, "session close_at decision_at candidates")
    day = expected["session"]
    _require(item["session"] == day, "Signal session mismatch")
    close, decision = _stamp(item["close_at"]), _stamp(item["decision_at"])
    _require(close.date().isoformat() == day and close <= decision and
             decision.date() == close.date(), "Invalid fixture decision")
    rows = item["candidates"]
    _require(type(rows) is list, "Expected candidates")
    ids, symbols = set(), set()
    for row in rows:
        _keys(row, "security_id symbol momentum_20 probability scored_at")
        identity, symbol = row["security_id"], row["symbol"]
        _require(type(identity) is str and identity not in ids and type(symbol) is str
                 and symbol and symbol == symbol.strip().upper() and symbol not in symbols,
                 "Ambiguous candidate")
        ids.add(identity)
        symbols.add(symbol)
        _require(_number(row["momentum_20"]) > 0, "Ineligible momentum")
        _require(0 <= _number(row["probability"]) <= 1, "Invalid probability")
        _require(close <= _stamp(row["scored_at"]) <= decision, "Score unavailable at decision")
    _require(sorted(ids) == expected["security_ids"], "Opportunity mismatch")
    base = sorted(rows, key=lambda r: (-r["momentum_20"], r["symbol"]))
    model = sorted(rows, key=lambda r: (-r["probability"], -r["momentum_20"], r["symbol"]))
    return dict(session=day, baseline=[r["security_id"] for r in base],
                champion=[r["security_id"] for r in model])


def _interval(differences, length):
    # Resample the paired differences in contiguous blocks. A partial last
    # block uses a start drawn from the same full-block population.
    n = len(differences)
    if n < 2 * length:
        return dict(status="INSUFFICIENT_SAMPLE", lower=None, upper=None, replications=0)
    generator = np.random.default_rng(ANALYSIS["seed"])
    blocks = ceil(n / length)
    samples = np.empty(ANALYSIS["replications"])
    for offset in range(0, len(samples), 256):
        count = min(256, len(samples) - offset)
        starts = generator.integers(0, n - length + 1, size=(count, blocks))
        indices = (starts[:, :, None] + np.arange(length)).reshape(count, -1)[:, :n]
        samples[offset:offset+count] = differences[indices].mean(axis=1)
    _require(np.isfinite(samples).all(), "Invalid bootstrap sample")
    alpha = (1 - ANALYSIS["confidence"]) / 2
    lo, hi = np.quantile(samples, [alpha, 1 - alpha])
    return dict(status="SYNTHETIC_ONLY", lower=float(lo), upper=float(hi),
                replications=len(samples))


def compare_fixture(*, design, evidence, expected_evidence, fixture_mode=False):
    """Check declared paired fixtures. Returns are supplied, never inferred from orders."""
    _require(fixture_mode is True, "Synthetic fixtures only")
    _keys(design, "baseline plan prior_uses expected_baseline expected_plan expected_history")
    review = review_design(**design, fixture_mode=True)
    plan, base = design["plan"], design["baseline"]
    _require(plan["intervention"] == fp(INTERVENTION) and plan["analysis"] == fp(ANALYSIS),
             "Unbound proposal")
    _require(base["strategy"]["signal_formula"] == FORMULA and
             base["strategy"]["ranking_formula"] == BASE_ORDER and
             base["strategy"]["tie_break_rule"] == "SYMBOL_ASC" and
             all(base["execution"][k] == v for k, v in CONVENTIONS.items()),
             "Baseline convention mismatch")
    _keys(evidence, "design_report model unit signals baseline champion")
    _require(fp(evidence) == expected_evidence, "Evidence anchor mismatch")
    _require(evidence["design_report"] == review["report_fingerprint"]
             and evidence["model"] == CHAMPION and evidence["unit"] == SCORE_UNIT,
             "Wrong score source or design")
    days = plan["schedule"]
    signals = evidence["signals"]
    _require(type(signals) is list and len(signals) == len(days), "Signal coverage mismatch")
    ranks = [_rank(s, o) for s, o in zip(signals, plan["opportunities"])]
    returns = {}
    for arm in ("baseline", "champion"):
        ledger = evidence[arm]
        _keys(ledger, "arm execution returns")
        _require(ledger["arm"] == arm and ledger["execution"] == fp(base["execution"]),
                 "Ledger binding mismatch")
        rows = ledger["returns"]
        _require(type(rows) is list and len(rows) == len(days), "Incomplete valuations")
        values = []
        for row, day, ranking in zip(rows, days, ranks):
            _keys(row, "session order net_fraction")
            _require(row["session"] == day and row["order"] == ranking[arm],
                     "Valuation session or order mismatch")
            value = _number(row["net_fraction"])
            _require(value > -1, "Invalid daily net return")
            values.append(value)
        returns[arm] = np.asarray(values, dtype=float)
    delta = returns["champion"] - returns["baseline"]
    _require(np.isfinite(delta).all() and isfinite(delta.mean()), "Invalid differences")
    intervals = {str(k): _interval(delta, k) for k in
                 [ANALYSIS["primary"], *ANALYSIS["sensitivities"]]}
    result = dict(status="SYNTHETIC_COMPARISON_ONLY", design=review["report_fingerprint"],
                  evidence=expected_evidence, orders=ranks, sessions=len(days),
                  changed_order_sessions=sum(r["baseline"] != r["champion"] for r in ranks),
                  mean_daily_net_difference=float(delta.mean()), intervals=intervals,
                  primary_block=ANALYSIS["primary"], return_unit="FRACTION_PER_SESSION",
                  limitations=["SUPPLIED_RETURNS_NOT_EXECUTION_VERIFIED",
                               "NO_REAL_MODEL_OR_SCORE_PROVENANCE_VERIFICATION",
                               "NO_SAMPLE_ADEQUACY_OR_DECISION_THRESHOLD_APPROVED"],
                  economic_decision="NOT_EVALUABLE_OPERATIONALLY", economic_acceptance=False,
                  training_authorized=False, prediction_authorized=False,
                  execution_authorized=False, operational_authorization=False,
                  observation_clock_started=False)
    result["report_fingerprint"] = fp(result)
    return result
