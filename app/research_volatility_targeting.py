"""Research-only candidate volatility allocation control."""

from dataclasses import dataclass
from datetime import date
from math import isfinite, sqrt
from statistics import stdev, StatisticsError
from collections.abc import Mapping


@dataclass(frozen=True)
class VolatilityTargetConfig:

    target_annual_volatility: float = 0.15
    lookback_sessions: int = 60
    min_observations: int = 40
    trading_days_per_year: int = 252

    def __post_init__(self):

        for name in (
            "lookback_sessions",
            "min_observations",
            "trading_days_per_year",
        ):

            value = getattr(self, name)

            if type(value) is not int:
                raise ValueError("Invalid integer: " + name)

        if self.lookback_sessions < 2:
            raise ValueError("Invalid lookback")

        if not 2 <= self.min_observations <= self.lookback_sessions:
            raise ValueError("Invalid minimum observations")

        if self.trading_days_per_year < 1:
            raise ValueError("Invalid annualization factor")

        target = _number(self.target_annual_volatility)

        if not 0 < target <= 1:
            raise ValueError("Invalid target volatility")

        object.__setattr__(
            self,
            "target_annual_volatility",
            target,
        )


def _number(value):

    if isinstance(value, bool):
        raise ValueError("Boolean numeric input")

    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("Invalid numeric input") from None

    if not isfinite(result):
        raise ValueError("Nonfinite numeric input")

    return result


def _session(value):

    if not isinstance(value, str):
        raise ValueError("Invalid session")

    parsed = date.fromisoformat(value)

    if parsed.isoformat() != value:
        raise ValueError("Noncanonical session")

    return value


def _symbol(value):

    if (
        not isinstance(value, str)
        or not value
        or value.strip() != value
    ):
        raise ValueError("Invalid symbol")

    return value.upper()


def assess_volatility_target(
    *,
    sessions,
    adjusted_closes,
    decision_date,
    candidate,
    requested_allocation,
    price_basis,
    config=None,
):
    """Reduce candidate allocation using trailing realized volatility.

    Volatility and target are decimal fractions, not percentages.
    Allocation uses caller-supplied currency units.
    The caller must establish genuine point-in-time provenance.
    No portfolio covariance estimation or leverage is performed.
    """

    if config is None:
        config = VolatilityTargetConfig()

    if not isinstance(config, VolatilityTargetConfig):
        raise TypeError("Invalid volatility configuration")

    if price_basis != "POINT_IN_TIME_ADJUSTED_CLOSE":
        raise ValueError("Unsupported volatility price basis")

    candidate = _symbol(candidate)
    decision_date = _session(decision_date)

    requested = _number(requested_allocation)

    if requested < 0:
        raise ValueError("Negative requested allocation")

    calendar = tuple(
        _session(item) for item in sessions
    )

    if calendar != tuple(sorted(set(calendar))):
        raise ValueError("Invalid chronological calendar")

    if decision_date not in calendar:
        raise ValueError("Decision date missing from calendar")

    if not isinstance(adjusted_closes, Mapping):
        raise TypeError("Invalid adjusted-close evidence")

    histories = {}

    for symbol, history in adjusted_closes.items():

        normalized = _symbol(symbol)

        if normalized in histories:
            raise ValueError("Duplicate symbol history")

        histories[normalized] = history

    eligible = tuple(
        session for session in calendar
        if session <= decision_date
    )

    window = eligible[
        -(config.lookback_sessions + 1):
    ]

    result = {
        "candidate": candidate,
        "decision_date": decision_date,
        "window_start": window[0] if window else None,
        "window_end": window[-1] if window else None,
        "observations": 0,
        "requested_allocation": requested,
        "adjusted_allocation": 0.0,
        "target_annual_volatility":
            config.target_annual_volatility,
        "realized_annual_volatility": None,
        "allocation_multiplier": 0.0,
        "volatility_gate_passed": False,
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

    def blocked(reason):

        result["reason"] = reason
        return result

    if len(window) - 1 < config.min_observations:
        return blocked("INSUFFICIENT_OBSERVATIONS")

    if candidate not in histories:
        return blocked("MISSING_SYMBOL_HISTORY")

    history = histories[candidate]

    if not isinstance(history, Mapping):
        return blocked("INVALID_SYMBOL_HISTORY")

    prices = []

    for session in window:

        if session not in history:
            return blocked("MISSING_PRICE_OBSERVATION")

        try:
            price = _number(history[session])
        except ValueError:
            return blocked("INVALID_PRICE_OBSERVATION")

        if price <= 0:
            return blocked("INVALID_PRICE_OBSERVATION")

        prices.append(price)

    returns = []

    for previous, current in zip(prices, prices[1:]):

        value = current / previous - 1.0

        if not isfinite(value):
            return blocked("INVALID_RETURN_OBSERVATION")

        returns.append(value)

    result["observations"] = len(returns)

    try:
        volatility = (
            stdev(returns)
            * sqrt(config.trading_days_per_year)
        )
    except (StatisticsError, OverflowError, ValueError):
        return blocked("UNDEFINED_VOLATILITY")

    if not isfinite(volatility):
        return blocked("UNDEFINED_VOLATILITY")

    result["realized_annual_volatility"] = volatility

    # Flat or effectively flat evidence cannot establish
    # a meaningful volatility estimate.
    if volatility <= 1e-12:
        return blocked("ZERO_REALIZED_VOLATILITY")

    if requested == 0:
        return blocked("ZERO_REQUESTED_ALLOCATION")

    multiplier = min(
        1.0,
        config.target_annual_volatility / volatility,
    )

    adjusted = min(
        requested,
        requested * multiplier,
    )

    if not isfinite(adjusted) or adjusted <= 0:
        return blocked("INVALID_ADJUSTED_ALLOCATION")

    result.update({
        "adjusted_allocation": adjusted,
        "allocation_multiplier": multiplier,
        "volatility_gate_passed": True,
        "status": "RESEARCH_ALLOCATION_ASSESSED",
        "reason": (
            "VOLATILITY_ALLOCATION_REDUCED"
            if multiplier < 1.0
            else "VOLATILITY_TARGET_SATISFIED"
        ),
    })

    return result
