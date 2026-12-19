"""
Date-aligned benchmark comparison for historical research.

Uses adjusted closing prices supplied by the caller.
Does not download data, load models, or execute trades.
"""

import numpy as np
import pandas as pd


def compare_with_benchmark(
    equity_curve,
    benchmark_prices,
    initial_cash,
    benchmark_name="SPY",
):
    if not np.isfinite(initial_cash) or initial_cash <= 0:
        raise ValueError("Invalid initial capital.")

    if not {"Date", "Equity"}.issubset(equity_curve.columns):
        raise ValueError("Missing portfolio columns.")

    if not {"Date", "Adjusted_Close"}.issubset(
        benchmark_prices.columns
    ):
        raise ValueError("Missing benchmark columns.")

    portfolio = equity_curve[
        ["Date", "Equity"]
    ].copy()

    benchmark = benchmark_prices[
        ["Date", "Adjusted_Close"]
    ].copy()

    for frame in (portfolio, benchmark):
        frame["Date"] = pd.to_datetime(
            frame["Date"], errors="raise"
        )

        if frame["Date"].isna().any():
            raise ValueError("Missing dates.")

        if frame["Date"].duplicated().any():
            raise ValueError("Duplicate dates.")

    portfolio["Equity"] = pd.to_numeric(
        portfolio["Equity"], errors="raise"
    )

    benchmark["Adjusted_Close"] = pd.to_numeric(
        benchmark["Adjusted_Close"], errors="raise"
    )

    if portfolio.empty or benchmark.empty:
        raise ValueError("Empty input data.")

    if not portfolio["Date"].is_monotonic_increasing:
        raise ValueError("Portfolio dates not chronological.")

    for values in (
        portfolio["Equity"],
        benchmark["Adjusted_Close"],
    ):
        if not np.isfinite(values).all() or (values <= 0).any():
            raise ValueError("Invalid portfolio or benchmark values.")

    aligned = portfolio.merge(
        benchmark,
        on="Date",
        how="left",
        validate="one_to_one",
    )

    if aligned["Adjusted_Close"].isna().any():
        missing = aligned.loc[
            aligned["Adjusted_Close"].isna(), "Date"
        ]

        raise ValueError(
            f"Missing benchmark prices for "
            f"{len(missing)} portfolio dates."
        )

    # First observation is the shared comparison baseline.
    start_equity = float(aligned["Equity"].iloc[0])
    start_price = float(aligned["Adjusted_Close"].iloc[0])

    aligned["Portfolio_Normalized"] = (
        initial_cash * aligned["Equity"] / start_equity
    )

    aligned["Benchmark_Normalized"] = (
        initial_cash
        * aligned["Adjusted_Close"]
        / start_price
    )

    portfolio_return = (
        aligned["Equity"].iloc[-1] / start_equity - 1
    )

    benchmark_return = (
        aligned["Adjusted_Close"].iloc[-1]
        / start_price - 1
    )

    return {
        "Benchmark": benchmark_name,
        "Start_Date": aligned["Date"].iloc[0],
        "End_Date": aligned["Date"].iloc[-1],
        "Matched_Sessions": len(aligned),
        "Portfolio_Return_Pct": float(
            portfolio_return * 100
        ),
        "Benchmark_Return_Pct": float(
            benchmark_return * 100
        ),
        "Excess_Return_Pct": float(
            (portfolio_return - benchmark_return) * 100
        ),
        "Comparison_Curve": aligned,
    }
