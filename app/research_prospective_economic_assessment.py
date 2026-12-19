"""Synthetic economic threshold assessment.

No operational or economic authorization is granted.
"""

from math import isfinite
from operator import ge, le
from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)


RULES = (
    ("net_return", "minimum_net_return", ge),
    ("drawdown", "maximum_drawdown", le),
    ("profit_factor", "minimum_profit_factor", ge),
    ("trade_count", "minimum_trade_count", ge),
    ("spy_excess_return", "minimum_spy_excess_return", ge),
    ("qqq_excess_return", "minimum_qqq_excess_return", ge),
    ("profit_concentration", "maximum_profit_concentration", le),
    ("data_coverage", "minimum_data_coverage", ge),
)


def _number(value):
    if type(value) not in (int, float):
        raise ValueError("Numeric value required")
    if not isfinite(value):
        raise ValueError("Finite value required")
    return value


def assess_economic_thresholds(
    *,
    metrics,
    thresholds,
    fixture_mode=False,
):
    """Compare normalized metrics against supplied thresholds.

    Returns, drawdown, coverage and concentration use fractions.
    Profit factor uses a ratio.
    Trade count uses a nonnegative integer.

    This function does not verify source evidence or approve
    the supplied thresholds.
    """

    if fixture_mode is not True:
        raise PermissionError("Synthetic assessment only")

    checks = {}

    for metric, threshold, compare in RULES:
        limit = _number(thresholds[threshold])
        value = metrics.get(metric)

        if metric in (
            "drawdown",
            "profit_factor",
            "trade_count",
            "profit_concentration",
            "data_coverage",
        ) and limit < 0:
            raise ValueError("Negative threshold: " + threshold)

        if metric in (
            "profit_concentration",
            "data_coverage",
        ) and limit > 1:
            raise ValueError("Invalid fractional threshold")

        if metric == "trade_count" and type(limit) is not int:
            raise ValueError("Integer trade threshold required")

        if value is None:
            status = "UNAVAILABLE"

        else:
            value = _number(value)

            if metric in (
                "drawdown",
                "profit_factor",
                "trade_count",
                "profit_concentration",
                "data_coverage",
            ) and value < 0:
                raise ValueError("Negative metric: " + metric)

            if metric in (
                "profit_concentration",
                "data_coverage",
            ) and value > 1:
                raise ValueError("Invalid fractional metric")

            if metric == "trade_count" and type(value) is not int:
                raise ValueError("Integer trade count required")

            status = "PASS" if compare(value, limit) else "FAIL"

        checks[metric] = {
            "value": value,
            "threshold": limit,
            "operator": ">=" if compare is ge else "<=",
            "status": status,
        }

    statuses = [item["status"] for item in checks.values()]

    if "FAIL" in statuses:
        assessment = "FAIL"
    elif "UNAVAILABLE" in statuses:
        assessment = "INSUFFICIENT_EVIDENCE"
    else:
        assessment = "NUMERICAL_THRESHOLDS_MET"

    result = {
        "status": assessment,
        "checks": checks,
        "research_only": True,
        "fixture_mode": True,
        "thresholds_approved": False,
        "source_evidence_verified": False,
        "uncertainty_assessed": False,
        "evaluation_complete": False,
        "operationally_ready": False,
        "execution_authorized": False,
        "authorization_gates": {
            gate: False for gate in "ABCDEFG"
        },
        **{
            name: False
            for name in AUTHORIZATION_FIELDS
        },
        "limitations": [
            "SYNTHETIC_ASSESSMENT_ONLY",
            "CALLER_SUPPLIED_METRICS",
            "THRESHOLDS_NOT_APPROVED",
            "UNCERTAINTY_NOT_ESTABLISHED",
            "NO_ECONOMIC_ACCEPTANCE",
        ],
    }

    result["assessment_fingerprint"] = protocol_fingerprint(result)

    return result
