
"""Isolated research-only portfolio correlation analysis."""

from dataclasses import dataclass
from datetime import date
from math import isfinite
from statistics import correlation


@dataclass(frozen=True)
class CorrelationConfig:

    lookback_sessions: int = 60
    min_observations: int = 40
    max_positive_correlation: float = 0.80

    def __post_init__(self):

        for value in (
            self.lookback_sessions,
            self.min_observations,
        ):
            if type(value) is not int or value < 3:
                raise ValueError("Invalid observation count")

        if self.min_observations > self.lookback_sessions:
            raise ValueError("Minimum exceeds lookback")

        threshold = self.max_positive_correlation

        if (
            isinstance(threshold, bool)
            or not isinstance(threshold, (int, float))
            or not isfinite(threshold)
            or not 0 <= threshold <= 1
        ):
            raise ValueError("Invalid correlation threshold")


def _session(value):

    if type(value) is not str:
        raise ValueError("Expected ISO session date")

    parsed = date.fromisoformat(value)

    if parsed.isoformat() != value:
        raise ValueError("Noncanonical session date")

    return value


def _symbol(value):

    if type(value) is not str or not value.strip():
        raise ValueError("Invalid symbol")

    return value.strip().upper()


def _returns(history, sessions):

    result = []

    for previous, current in zip(
        sessions[:-1],
        sessions[1:],
    ):

        if previous not in history or current not in history:
            return None, "MISSING_PRICE_OBSERVATION"

        values = (
            history[previous],
            history[current],
        )

        if any(
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not isfinite(value)
            or value <= 0
            for value in values
        ):
            return None, "INVALID_PRICE_OBSERVATION"

        change = values[1] / values[0] - 1.0

        if not isfinite(change):
            return None, "INVALID_RETURN"

        result.append(change)

    return result, None


def assess_portfolio_correlation(
    *,
    sessions,
    adjusted_closes,
    decision_date,
    candidate,
    holdings,
    price_basis,
    config=None,
):
    """Assess one candidate against explicitly supplied holdings.

    Sessions and adjusted prices must be supplied by the caller.
    The caller is responsible for their point-in-time provenance.
    This function does not certify historical market data.
    """

    if config is None:
        config = CorrelationConfig()

    if not isinstance(config, CorrelationConfig):
        raise TypeError("Expected CorrelationConfig")

    if price_basis != "POINT_IN_TIME_ADJUSTED_CLOSE":
        raise ValueError("Unsupported correlation price basis")

    decision_date = _session(decision_date)
    candidate = _symbol(candidate)

    holdings = tuple(
        sorted(_symbol(symbol) for symbol in holdings)
    )

    if len(set(holdings)) != len(holdings):
        raise ValueError("Duplicate holdings")

    if candidate in holdings:
        raise ValueError("Candidate already held")

    calendar = tuple(
        _session(session) for session in sessions
    )

    if calendar != tuple(sorted(set(calendar))):
        raise ValueError("Invalid session ordering")

    if decision_date not in calendar:
        raise ValueError("Decision date outside calendar")

    eligible = tuple(
        session
        for session in calendar
        if session <= decision_date
    )

    window = eligible[-(config.lookback_sessions + 1):]

    normalized = {}

    for symbol, history in adjusted_closes.items():

        key = _symbol(symbol)

        if key in normalized:
            raise ValueError("Duplicate price history")

        normalized[key] = history

    result = {
        "candidate": candidate,
        "holdings": list(holdings),
        "decision_date": decision_date,
        "window_start": window[0] if window else None,
        "window_end": window[-1] if window else None,
        "observations": max(0, len(window) - 1),
        "max_positive_correlation":
            config.max_positive_correlation,
        "comparisons": [],
        "correlation_gate_passed": False,
        "status": "BLOCKED",
        "reason": None,
        "research_only": True,
        "historical_data_certified": False,
        "economic_acceptance": False,
        "execution_authorized": False,
        "production_authorized": False,
        "paper_trading_authorized": False,
        "live_trading_authorized": False,
    }

    if result["observations"] < config.min_observations:

        result["reason"] = "INSUFFICIENT_OBSERVATIONS"
        return result

    returns = {}

    for symbol in (candidate,) + holdings:

        if symbol not in normalized:

            result["reason"] = "MISSING_SYMBOL_HISTORY"
            result["blocked_symbol"] = symbol
            return result

        values, error = _returns(
            normalized[symbol],
            window,
        )

        if error:

            result["reason"] = error
            result["blocked_symbol"] = symbol
            return result

        if len(set(values)) < 2:

            result["reason"] = "ZERO_RETURN_VARIANCE"
            result["blocked_symbol"] = symbol
            return result

        returns[symbol] = values

    excessive = False

    for symbol in holdings:

        coefficient = correlation(
            returns[candidate],
            returns[symbol],
        )

        if not isfinite(coefficient):

            result["reason"] = "UNDEFINED_CORRELATION"
            return result

        coefficient = max(
            -1.0,
            min(1.0, coefficient),
        )

        breached = (
            coefficient > config.max_positive_correlation
        )

        result["comparisons"].append({
            "symbol": symbol,
            "correlation": coefficient,
            "observations": result["observations"],
            "limit_breached": breached,
        })

        excessive = excessive or breached

    if excessive:

        result["status"] = "REJECTED"
        result["reason"] = "CORRELATION_LIMIT_EXCEEDED"

    else:

        result["status"] = "PASSED"
        result["reason"] = (
            "CORRELATION_LIMIT_SATISFIED"
            if holdings
            else "NO_EXISTING_HOLDINGS"
        )

        result["correlation_gate_passed"] = True

    return result
