'''Prospective research protocol validation.

Structural validation and deterministic fingerprints only.

This module cannot approve a research experiment, certify data,
freeze an operational configuration, collect observations,
execute strategies, train models or authorize trading.
'''

from collections.abc import Mapping
from datetime import date, datetime
from hashlib import sha256
from math import isfinite
import json


SCHEMA_VERSION = "1.0"

RESERVED_START = date(2026, 10, 1)
RESERVED_END = date(2026, 10, 31)

DESIGN_DATE = date(2026, 11, 26)

DEVELOPMENT_CATEGORIES = (
    "model_development",
    "feature_development",
    "model_selection",
    "strategy_development",
    "historical_validation",
    "previously_inspected_outcomes",
)

DATA_REQUIREMENTS = (
    "universe_construction",
    "security_identity",
    "ticker_changes",
    "delisted_securities",
    "corporate_actions",
    "execution_price_basis",
    "signal_price_basis",
    "missing_data_policy",
    "point_in_time_availability",
    "provider_licensing",
    "permitted_usage",
    "artifact_fingerprints",
    "source_provenance",
)

REQUIRED_BENCHMARKS = frozenset({
    "CASH",
    "SPY",
    "QQQ",
    "LIQUIDITY_RANKING",
    "RANDOM_SELECTION",
})

AUTHORIZATION_FIELDS = (
    "hypothesis_approved",
    "data_contract_approved",
    "configuration_frozen",
    "collection_authorized",
    "strategy_execution_authorized",
    "historical_execution_authorized",
    "training_authorized",
    "technical_execution_accepted",
    "economic_acceptance",
    "historical_data_certified",
    "champion_promotion_authorized",
    "production_pipeline_authorized",
    "paper_trading_authorized",
    "live_trading_authorized",
)

REQUIRED_REPORT_METRICS = frozenset({
    "net_portfolio_return",
    "dollar_profit_loss",
    "maximum_drawdown",
    "dollar_profit_factor",
    "trade_count",
    "exposure",
    "transaction_costs",
    "window_performance",
    "benchmark_excess_returns",
    "profit_concentration",
    "missing_data_limitations",
    "corporate_action_limitations",
    "uncertainty",
    "sample_size_limitations",
})


def _mapping(value, name):
    if not isinstance(value, Mapping):
        raise ValueError(name + ": expected mapping")
    return value


def _fields(value, required, name):
    value = _mapping(value, name)

    if set(value) != set(required):
        raise ValueError(name + ": invalid field inventory")

    return value


def _text(value, name):
    if (
        not isinstance(value, str)
        or not value.strip()
        or value != value.strip()
    ):
        raise ValueError(name + ": invalid text")

    return value


def _date(value, name):
    value = _text(value, name)

    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        raise ValueError(name + ": invalid date") from None

    if parsed.isoformat() != value:
        raise ValueError(name + ": noncanonical date")

    return parsed


def _timestamp(value):
    value = _text(value, "prepared_at")

    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        raise ValueError("Invalid preparation timestamp") from None

    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("Preparation timestamp requires timezone")

    return parsed


def _number(value, name, minimum=None, maximum=None):
    if type(value) not in (int, float):
        raise ValueError(name + ": expected numeric value")

    if not isfinite(value):
        raise ValueError(name + ": nonfinite value")

    if minimum is not None and value < minimum:
        raise ValueError(name + ": below minimum")

    if maximum is not None and value > maximum:
        raise ValueError(name + ": above maximum")

    return value


def _integer(value, name, minimum=1):
    if type(value) is not int or value < minimum:
        raise ValueError(name + ": invalid integer")

    return value


def _range(value, name):
    value = _fields(value, ("start", "end"), name)

    start = _date(value["start"], name + ".start")
    end = _date(value["end"], name + ".end")

    if start > end:
        raise ValueError(name + ": reversed dates")

    return start, end


def _overlap(a, b, c, d):
    return a <= d and c <= b


def _canonical(value):
    if isinstance(value, Mapping):
        if any(type(key) is not str for key in value):
            raise ValueError("Non-string configuration key")

        return {
            key: _canonical(value[key])
            for key in sorted(value)
        }

    if isinstance(value, (list, tuple)):
        return [_canonical(item) for item in value]

    if type(value) is float:
        if not isfinite(value):
            raise ValueError("Nonfinite configuration value")
        return value

    if value is None or type(value) in (str, int, bool):
        return value

    raise ValueError("Unsupported configuration value")


def protocol_fingerprint(protocol):
    canonical = _canonical(protocol)

    encoded = json.dumps(
        canonical,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")

    return sha256(encoded).hexdigest()


def validate_prospective_protocol(
    protocol,
    *,
    fixture_mode=False,
):
    '''Validate a proposed protocol without granting approval.'''

    if fixture_mode is not True:
        raise ValueError("Synthetic fixture mode required")

    protocol = _canonical(protocol)

    _fields(
        protocol,
        (
            "schema_version",
            "experiment_id",
            "prepared_at",
            "hypothesis",
            "strategy",
            "evaluation",
            "development_periods",
            "data_contract",
            "execution",
            "benchmarks",
            "economic_thresholds",
            "report_metrics",
        ),
        "protocol",
    )

    if protocol["schema_version"] != SCHEMA_VERSION:
        raise ValueError("Unsupported protocol schema")

    _text(protocol["experiment_id"], "experiment_id")
    _text(protocol["hypothesis"], "hypothesis")

    prepared = _timestamp(protocol["prepared_at"])

    strategy = _fields(
        protocol["strategy"],
        (
            "name",
            "universe",
            "signal_formula",
            "ranking_formula",
            "tie_break_rule",
            "signal_timing",
            "direction",
            "model_usage",
        ),
        "strategy",
    )

    for name in strategy:
        _text(strategy[name], "strategy." + name)

    if strategy["direction"] != "LONG_ONLY":
        raise ValueError("Only long-only research supported")

    if strategy["model_usage"] != "MODEL_INDEPENDENT":
        raise ValueError("Model-independent protocol required")

    if strategy["signal_timing"] != "AFTER_SESSION_CLOSE":
        raise ValueError("Invalid signal timing")

    evaluation = _fields(
        protocol["evaluation"],
        (
            "start",
            "end",
            "minimum_sessions",
            "extended_sessions",
            "window_policy",
        ),
        "evaluation",
    )

    start = _date(evaluation["start"], "evaluation.start")
    end = _date(evaluation["end"], "evaluation.end")

    if start > end:
        raise ValueError("Reversed evaluation dates")

    if _overlap(start, end, RESERVED_START, RESERVED_END):
        raise ValueError("Reserved October window overlap")

    if start <= DESIGN_DATE:
        raise ValueError("Evaluation must follow design date")

    if start <= prepared.date():
        raise ValueError("Evaluation must follow preparation")

    minimum = _integer(
        evaluation["minimum_sessions"],
        "minimum_sessions",
    )

    extended = _integer(
        evaluation["extended_sessions"],
        "extended_sessions",
    )

    if extended < minimum:
        raise ValueError("Extended observation below minimum")

    if (end - start).days + 1 < minimum:
        raise ValueError("Evaluation window too short")

    _text(evaluation["window_policy"], "window_policy")

    periods = _fields(
        protocol["development_periods"],
        DEVELOPMENT_CATEGORIES,
        "development_periods",
    )

    for name, ranges in periods.items():

        if not isinstance(ranges, list):
            raise ValueError(name + ": expected date-range list")

        for item in ranges:

            left, right = _range(item, name)

            if _overlap(start, end, left, right):
                raise ValueError(
                    "Evaluation independence violation: " + name
                )

            if right >= start:
                raise ValueError(
                    "Development period not prior to evaluation"
                )

    data = _fields(
        protocol["data_contract"],
        DATA_REQUIREMENTS,
        "data_contract",
    )

    for name, value in data.items():
        _text(value, "data_contract." + name)

    if data["execution_price_basis"] != "AS_TRADED_UNADJUSTED":
        raise ValueError("Invalid execution price basis")

    if data["signal_price_basis"] != "POINT_IN_TIME_ADJUSTED_CLOSE":
        raise ValueError("Invalid signal price basis")

    execution = _fields(
        protocol["execution"],
        (
            "starting_capital",
            "max_positions",
            "max_position_weight",
            "max_total_exposure",
            "minimum_cash_weight",
            "minimum_price",
            "minimum_average_dollar_volume",
            "liquidity_lookback",
            "entry_delay_sessions",
            "holding_sessions",
            "stop_pct",
            "target_pct",
            "commission_per_order",
            "slippage_bps",
            "cost_rationale",
            "allocation_rule",
            "corporate_action_policy",
            "missing_execution_policy",
            "max_trade_risk_weight",
            "max_portfolio_risk_weight",
            "max_sector_weight",
            "leverage",
        ),
        "execution",
    )

    for name in (
        "starting_capital",
        "minimum_price",
        "minimum_average_dollar_volume",
    ):
        _number(execution[name], name, minimum=0.000001)

    for name in (
        "max_positions",
        "liquidity_lookback",
        "entry_delay_sessions",
        "holding_sessions",
    ):
        _integer(execution[name], name)

    for name in (
        "max_position_weight",
        "max_total_exposure",
        "max_trade_risk_weight",
        "max_portfolio_risk_weight",
        "max_sector_weight",
    ):
        _number(execution[name], name, 0.000001, 1)

    _number(
        execution["minimum_cash_weight"],
        "minimum_cash_weight",
        0,
        1,
    )

    if execution["max_position_weight"] > execution["max_total_exposure"]:
        raise ValueError("Position exceeds exposure limit")

    if execution["max_total_exposure"] + execution["minimum_cash_weight"] > 1 + 1e-10:
        raise ValueError("Exposure and cash reserve incompatible")

    if execution["max_trade_risk_weight"] > execution["max_portfolio_risk_weight"]:
        raise ValueError("Trade risk exceeds portfolio risk")

    _number(execution["stop_pct"], "stop_pct", 0.000001, 99.999999)
    _number(execution["target_pct"], "target_pct", 0.000001)
    _number(execution["commission_per_order"], "commission", 0)
    _number(execution["slippage_bps"], "slippage", 0, 9999)

    for name in (
        "cost_rationale",
        "allocation_rule",
        "corporate_action_policy",
        "missing_execution_policy",
    ):
        _text(execution[name], name)

    if execution["leverage"] is not False:
        raise ValueError("Leverage prohibited")

    benchmarks = _mapping(protocol["benchmarks"], "benchmarks")

    if not REQUIRED_BENCHMARKS.issubset(benchmarks):
        raise ValueError("Required benchmark missing")

    for name, specification in benchmarks.items():

        _text(name, "benchmark name")

        required = [
            "method",
            "cost_policy",
            "window_policy",
        ]

        if name == "RANDOM_SELECTION":
            required.append("seed")

        specification = _fields(
            specification,
            required,
            "benchmark." + name,
        )

        for field in (
            "method",
            "cost_policy",
            "window_policy",
        ):
            _text(specification[field], field)

        if name == "RANDOM_SELECTION":
            _integer(specification["seed"], "random seed", 0)

    thresholds = _fields(
        protocol["economic_thresholds"],
        (
            "minimum_net_return",
            "maximum_drawdown",
            "minimum_profit_factor",
            "minimum_trade_count",
            "minimum_spy_excess_return",
            "minimum_qqq_excess_return",
            "maximum_profit_concentration",
            "minimum_data_coverage",
            "uncertainty_method",
            "decision_rule",
        ),
        "economic_thresholds",
    )

    for name in (
        "minimum_net_return",
        "minimum_spy_excess_return",
        "minimum_qqq_excess_return",
    ):
        _number(thresholds[name], name)

    _number(
        thresholds["maximum_drawdown"],
        "maximum_drawdown",
        0,
        1,
    )

    _number(
        thresholds["minimum_profit_factor"],
        "minimum_profit_factor",
        0.000001,
    )

    _integer(
        thresholds["minimum_trade_count"],
        "minimum_trade_count",
    )

    for name in (
        "maximum_profit_concentration",
        "minimum_data_coverage",
    ):
        _number(thresholds[name], name, 0.000001, 1)

    _text(thresholds["uncertainty_method"], "uncertainty_method")
    _text(thresholds["decision_rule"], "decision_rule")

    metrics = protocol["report_metrics"]

    if not isinstance(metrics, list):
        raise ValueError("Invalid report metric inventory")

    for name in metrics:
        _text(name, "report metric")

    if len(metrics) != len(set(metrics)):
        raise ValueError("Duplicate report metric")

    if not REQUIRED_REPORT_METRICS.issubset(metrics):
        raise ValueError("Required report metric missing")

    result = {
        "status": "FIXTURE_PROTOCOL_STRUCTURALLY_VALID",
        "schema_version": SCHEMA_VERSION,
        "experiment_id": protocol["experiment_id"],
        "protocol_fingerprint": protocol_fingerprint(protocol),
        "canonical_protocol": protocol,
        "fixture_mode": True,
        "research_only": True,
        "structurally_valid": True,
        "evidence_scope": "SYNTHETIC_FIXTURE_ONLY",
        "reserved_october_preserved": True,
        "authorization_gates": {
            gate: False for gate in "ABCDEFG"
        },
        "limitations": [
            "DECLARED_DEVELOPMENT_HISTORY_NOT_INDEPENDENTLY_VERIFIED",
            "DATA_CONTRACT_CONTENT_NOT_CERTIFIED",
            "EXCHANGE_SESSION_COUNT_NOT_VERIFIED",
            "STRATEGY_FORMULAS_NOT_EXECUTED_OR_VERIFIED",
            "COST_ASSUMPTIONS_NOT_EMPIRICALLY_CALIBRATED",
            "ECONOMIC_THRESHOLDS_NOT_APPROVED",
            "FINGERPRINT_DOES_NOT_ESTABLISH_IMMUTABLE_STORAGE",
            "PREPARATION_TIMESTAMP_NOT_INDEPENDENTLY_VERIFIED",
        ],
    }

    result.update({
        name: False
        for name in AUTHORIZATION_FIELDS
    })

    return result
