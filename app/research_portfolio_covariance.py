"""Research-only, point-in-time portfolio covariance controls."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from math import isfinite, sqrt, fsum
from statistics import mean


PRICE_BASIS = "POINT_IN_TIME_ADJUSTED_CLOSE"


def _number(value):

    if isinstance(value, bool):
        raise ValueError("Boolean is not numeric evidence")

    result = float(value)

    if not isfinite(result):
        raise ValueError("Nonfinite numeric evidence")

    return result


def _session(value):

    if not isinstance(value, str):
        raise ValueError("Expected ISO session string")

    parsed = date.fromisoformat(value)

    if parsed.isoformat() != value:
        raise ValueError("Noncanonical session")

    return value


def _symbol(value):

    if not isinstance(value, str) or not value.strip():
        raise ValueError("Invalid symbol")

    return value.strip().upper()


@dataclass(frozen=True)
class PortfolioCovarianceConfig:

    target_annual_volatility: float = 0.15
    lookback_sessions: int = 60
    min_observations: int = 40
    trading_days_per_year: int = 252

    def __post_init__(self):

        target = _number(
            self.target_annual_volatility
        )

        if not 0 < target <= 1:
            raise ValueError("Invalid volatility target")

        for name in (
            "lookback_sessions",
            "min_observations",
            "trading_days_per_year",
        ):

            if type(getattr(self, name)) is not int:
                raise ValueError(
                    "Expected integer: " + name
                )

        if self.lookback_sessions < 2:
            raise ValueError("Invalid lookback")

        if not (
            2 <= self.min_observations
            <= self.lookback_sessions
        ):
            raise ValueError(
                "Invalid minimum observations"
            )

        if self.trading_days_per_year < 1:
            raise ValueError("Invalid annualization")


def _variance(weights, matrix, symbols):

    value = fsum(
        weights.get(left, 0.0)
        * weights.get(right, 0.0)
        * matrix[left][right]
        for left in symbols
        for right in symbols
    )

    if not isfinite(value):
        raise ValueError("Nonfinite portfolio variance")

    if value < -1e-12:
        raise ValueError("Negative portfolio variance")

    return max(0.0, value)


def assess_portfolio_covariance(
    *,
    sessions,
    adjusted_closes,
    decision_date,
    holdings,
    candidate,
    requested_allocation,
    account_equity,
    price_basis,
    config=None,
):
    """Assess a proposed cash-funded long-only allocation.

    Holdings are current marked market values in account currency.
    Account equity includes cash. The candidate allocation is an
    incremental investment funded from existing cash.

    All covariance estimates use synchronized simple returns
    ending no later than the decision date.

    This foundation does not certify historical provenance,
    execute orders, rebalance holdings, or authorize trading.
    """

    if config is None:
        config = PortfolioCovarianceConfig()

    if not isinstance(
        config, PortfolioCovarianceConfig
    ):
        raise TypeError(
            "Expected PortfolioCovarianceConfig"
        )

    if price_basis != PRICE_BASIS:
        raise ValueError("Unsupported covariance price basis")

    equity = _number(account_equity)
    requested = _number(requested_allocation)

    if equity <= 0 or requested < 0:
        raise ValueError("Invalid account allocation")

    candidate = _symbol(candidate)
    decision_date = _session(decision_date)

    calendar = tuple(
        _session(session)
        for session in sessions
    )

    if (
        not calendar
        or calendar != tuple(sorted(set(calendar)))
    ):
        raise ValueError("Invalid covariance calendar")

    if decision_date not in calendar:
        raise ValueError(
            "Decision date absent from calendar"
        )

    if not isinstance(holdings, Mapping):
        raise TypeError("Expected holdings mapping")

    positions = {}

    for symbol, value in holdings.items():

        symbol = _symbol(symbol)

        if symbol in positions:
            raise ValueError("Duplicate holding")

        value = _number(value)

        if value < 0:
            raise ValueError(
                "Short positions are unsupported"
            )

        positions[symbol] = value

    positions = {
        symbol: value
        for symbol, value in positions.items()
        if value > 0
    }

    invested = fsum(positions.values())

    if invested > equity + 1e-9:
        raise ValueError(
            "Leveraged portfolio is unsupported"
        )

    cash = max(0.0, equity - invested)

    maximum_cash_allocation = min(
        requested, cash
    )

    if not isinstance(adjusted_closes, Mapping):
        raise TypeError("Expected adjusted close mapping")

    histories = {}

    for symbol, history in adjusted_closes.items():

        symbol = _symbol(symbol)

        if symbol in histories:
            raise ValueError("Duplicate symbol history")

        histories[symbol] = history

    symbols = sorted(
        set(positions) | {candidate}
    )

    window = tuple(
        session for session in calendar
        if session <= decision_date
    )[-(config.lookback_sessions + 1):]

    result = {
        "candidate": candidate,
        "decision_date": decision_date,
        "window_start": window[0],
        "window_end": window[-1],
        "observations": len(window) - 1,
        "symbols": symbols,
        "account_equity": equity,
        "current_cash": cash,
        "requested_allocation": requested,
        "cash_limited_allocation":
            maximum_cash_allocation,
        "adjusted_allocation": 0.0,
        "target_annual_volatility":
            float(config.target_annual_volatility),
        "current_annual_volatility": None,
        "requested_annual_volatility": None,
        "adjusted_annual_volatility": None,
        "covariance_matrix": None,
        "current_weights": {
            symbol: positions.get(symbol, 0.0) / equity
            for symbol in symbols
        },
        "adjusted_weights": None,
        "adjusted_cash_weight": None,
        "covariance_gate_passed": False,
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

        return blocked(
            "INSUFFICIENT_OBSERVATIONS"
        )

    returns = {}

    for symbol in symbols:

        if symbol not in histories:

            return blocked(
                "MISSING_SYMBOL_HISTORY"
            )

        history = histories[symbol]

        if not isinstance(history, Mapping):

            return blocked(
                "INVALID_SYMBOL_HISTORY"
            )

        prices = []

        for session in window:

            if session not in history:

                return blocked(
                    "MISSING_PRICE_OBSERVATION"
                )

            try:

                price = _number(history[session])

            except (TypeError, ValueError, OverflowError):

                return blocked(
                    "INVALID_PRICE_OBSERVATION"
                )

            if price <= 0:

                return blocked(
                    "INVALID_PRICE_OBSERVATION"
                )

            prices.append(price)

        series = [
            right / left - 1.0
            for left, right in zip(
                prices, prices[1:]
            )
        ]

        if not all(isfinite(x) for x in series):

            return blocked(
                "INVALID_RETURN_OBSERVATION"
            )

        returns[symbol] = series

    averages = {
        symbol: mean(series)
        for symbol, series in returns.items()
    }

    observations = len(window) - 1

    matrix = {
        symbol: {}
        for symbol in symbols
    }

    for i, left in enumerate(symbols):

        for right in symbols[i:]:

            covariance = fsum(
                (a - averages[left])
                * (b - averages[right])
                for a, b in zip(
                    returns[left],
                    returns[right],
                )
            )

            covariance *= (
                config.trading_days_per_year
                / (observations - 1)
            )

            if not isfinite(covariance):

                return blocked(
                    "INVALID_COVARIANCE"
                )

            matrix[left][right] = covariance
            matrix[right][left] = covariance

    result["covariance_matrix"] = matrix

    # Flat evidence cannot establish reliable asset risk.

    if any(
        matrix[symbol][symbol] <= 1e-24
        for symbol in symbols
    ):

        return blocked(
            "ZERO_ASSET_VOLATILITY"
        )

    weights = result["current_weights"]

    current_variance = _variance(
        weights, matrix, symbols
    )

    result["current_annual_volatility"] = sqrt(
        current_variance
    )

    maximum_weight = (
        maximum_cash_allocation / equity
    )

    def proposed_weights(increment):

        values = dict(weights)

        values[candidate] += increment

        return values

    def proposed_variance(increment):

        return _variance(
            proposed_weights(increment),
            matrix,
            symbols,
        )

    requested_variance = proposed_variance(
        maximum_weight
    )

    result["requested_annual_volatility"] = sqrt(
        requested_variance
    )

    if maximum_weight <= 0:

        return blocked(
            "NO_AVAILABLE_ALLOCATION"
        )

    target_variance = (
        float(config.target_annual_volatility) ** 2
    )

    # Adding candidate weight x gives:
    # variance(x) = current_variance + 2*b*x + a*x*x

    a = matrix[candidate][candidate]

    b = fsum(
        weights[symbol]
        * matrix[symbol][candidate]
        for symbol in symbols
    )

    tolerance = 1e-12

    if requested_variance <= target_variance:

        accepted_weight = maximum_weight

        reason = (
            "CASH_LIMITED_ALLOCATION"
            if maximum_cash_allocation < requested
            else "PORTFOLIO_TARGET_SATISFIED"
        )

    else:

        minimum_weight = min(
            maximum_weight,
            max(0.0, -b / a),
        )

        minimum_variance = proposed_variance(
            minimum_weight
        )

        if minimum_variance <= target_variance:

            # Search only the increasing side of the
            # convex variance function.

            lower = minimum_weight
            upper = maximum_weight

            for _ in range(80):

                midpoint = (lower + upper) / 2.0

                if (
                    proposed_variance(midpoint)
                    <= target_variance
                ):

                    lower = midpoint

                else:

                    upper = midpoint

            accepted_weight = lower

            reason = (
                "PORTFOLIO_VOLATILITY_ALLOCATION_REDUCED"
            )

        elif (
            current_variance > target_variance
            and minimum_weight > 0
            and minimum_variance
                < current_variance - tolerance
        ):

            # Existing risk is already above target.
            # Permit only an allocation that minimizes
            # risk within the available cash budget.

            accepted_weight = minimum_weight

            reason = (
                "RISK_REDUCING_ALLOCATION_ABOVE_TARGET"
            )

        else:

            return blocked(
                "PORTFOLIO_VOLATILITY_LIMIT"
            )

    accepted = min(
        maximum_cash_allocation,
        accepted_weight * equity,
    )

    if accepted <= 1e-9:

        return blocked(
            "PORTFOLIO_VOLATILITY_LIMIT"
        )

    final_weight = accepted / equity

    final_weights = proposed_weights(
        final_weight
    )

    final_variance = _variance(
        final_weights,
        matrix,
        symbols,
    )

    if final_variance > target_variance + tolerance:

        if not (
            current_variance > target_variance
            and final_variance
                < current_variance - tolerance
        ):

            return blocked(
                "PORTFOLIO_VOLATILITY_LIMIT"
            )

    result.update({
        "adjusted_allocation": accepted,
        "adjusted_annual_volatility":
            sqrt(final_variance),
        "adjusted_weights": final_weights,
        "adjusted_cash_weight":
            max(0.0, cash - accepted) / equity,
        "covariance_gate_passed": True,
        "status": "RESEARCH_ALLOCATION_ASSESSED",
        "reason": reason,
    })

    return result
