"""
Professional portfolio performance metrics.

Input: chronological portfolio equity curve.
Research only; does not load models or place trades.

Assumptions:
- Equity is marked once per trading session.
- Annualization uses 252 trading sessions.
- Risk-free rate is annualized.
- CAGR uses actual elapsed calendar time.
"""

import numpy as np
import pandas as pd


def calculate_performance(
    equity_curve,
    initial_cash,
    annual_risk_free_rate=0.0,
    trading_days_per_year=252,
):
    required = {"Date", "Equity"}

    if not required.issubset(equity_curve.columns):
        raise ValueError("Missing equity-curve columns.")

    if equity_curve.empty:
        raise ValueError("Empty equity curve.")

    if not np.isfinite(initial_cash) or initial_cash <= 0:
        raise ValueError("Invalid initial cash.")

    if not np.isfinite(annual_risk_free_rate):
        raise ValueError("Invalid risk-free rate.")

    if trading_days_per_year <= 0:
        raise ValueError("Invalid annualization factor.")

    df = equity_curve[["Date", "Equity"]].copy()

    df["Date"] = pd.to_datetime(
        df["Date"],
        errors="raise",
    )

    df["Equity"] = pd.to_numeric(
        df["Equity"],
        errors="raise",
    )

    if df.isna().any().any():
        raise ValueError("Missing equity data.")

    if df["Date"].duplicated().any():
        raise ValueError("Duplicate equity dates.")

    if not df["Date"].is_monotonic_increasing:
        raise ValueError("Equity dates are not chronological.")

    equity = df["Equity"].to_numpy(dtype=float)

    if not np.isfinite(equity).all():
        raise ValueError("Nonfinite equity.")

    if (equity <= 0).any():
        raise ValueError(
            "Nonpositive equity; logarithmic growth undefined."
        )

    # Include initial capital as the baseline for
    # first-session performance.
    baseline = np.concatenate(
        ([float(initial_cash)], equity)
    )

    daily_returns = (
        baseline[1:] / baseline[:-1] - 1.0
    )

    total_return = equity[-1] / initial_cash - 1.0

    peaks = np.maximum.accumulate(baseline)
    drawdowns = baseline / peaks - 1.0
    max_drawdown = float(drawdowns.min())

    # CAGR is not meaningful for a zero-duration sample.
    elapsed_days = (
        df["Date"].iloc[-1] - df["Date"].iloc[0]
    ).days

    if elapsed_days > 0:
        years = elapsed_days / 365.25
        cagr = float(
            (equity[-1] / initial_cash) ** (1 / years) - 1
        )
    else:
        cagr = None

    if len(daily_returns) >= 2:
        volatility = float(
            np.std(daily_returns, ddof=1)
            * np.sqrt(trading_days_per_year)
        )
    else:
        volatility = None

    daily_rf = (
        (1 + annual_risk_free_rate)
        ** (1 / trading_days_per_year)
        - 1
    )

    excess_returns = daily_returns - daily_rf

    if len(excess_returns) >= 2:
        excess_std = np.std(excess_returns, ddof=1)

        sharpe = (
            float(
                np.mean(excess_returns)
                / excess_std
                * np.sqrt(trading_days_per_year)
            )
            if excess_std > 0
            else None
        )
    else:
        sharpe = None

    downside = np.minimum(excess_returns, 0.0)

    downside_deviation = np.sqrt(
        np.mean(downside ** 2)
    )

    sortino = (
        float(
            np.mean(excess_returns)
            / downside_deviation
            * np.sqrt(trading_days_per_year)
        )
        if downside_deviation > 0
        else None
    )

    return {
        "Trading_Sessions": int(len(df)),
        "Initial_Capital": float(initial_cash),
        "Final_Equity": float(equity[-1]),
        "Total_Return_Pct": float(total_return * 100),
        "CAGR_Pct": (
            float(cagr * 100)
            if cagr is not None
            else None
        ),
        "Max_Drawdown_Pct": float(max_drawdown * 100),
        "Annualized_Volatility_Pct": (
            float(volatility * 100)
            if volatility is not None
            else None
        ),
        "Sharpe_Ratio": sharpe,
        "Sortino_Ratio": sortino,
    }
