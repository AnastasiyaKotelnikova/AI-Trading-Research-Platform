"""
Research-only historical trade execution.

Assumptions:
- Signal is generated after the signal bar closes.
- Entry occurs at the next bar's opening price.
- Stops and targets are checked from the entry bar onward.
- Ambiguous intrabar outcomes use stop-first treatment.
- Later-bar opening gaps execute at the opening price.
- Transaction costs are modeled as a fixed round-trip percentage.

Not connected to live trading or the production pipeline.
"""

from dataclasses import dataclass
from datetime import date
from math import isfinite


@dataclass(frozen=True)
class Bar:
    date: str
    open: float
    high: float
    low: float
    close: float


def validate_bar(bar):
    prices = (bar.open, bar.high, bar.low, bar.close)

    if not all(isfinite(p) and p > 0 for p in prices):
        raise ValueError("Invalid OHLC price")

    if bar.high < max(bar.open, bar.close):
        raise ValueError("High below open or close")

    if bar.low > min(bar.open, bar.close):
        raise ValueError("Low above open or close")

    if bar.low > bar.high:
        raise ValueError("Low exceeds high")


def simulate_trade(
    bars,
    signal_index=0,
    hold_bars=5,
    stop_pct=5.0,
    target_pct=8.0,
    round_trip_cost_pct=0.2,
):
    if not isinstance(signal_index, int) or isinstance(signal_index, bool):
        raise ValueError("Invalid signal index")

    if signal_index < 0 or signal_index + 1 >= len(bars):
        raise ValueError("Next-bar entry unavailable")

    if not isinstance(hold_bars, int) or isinstance(hold_bars, bool):
        raise ValueError("Invalid holding period")

    if hold_bars < 1:
        raise ValueError("Invalid holding period")

    for value in (stop_pct, target_pct, round_trip_cost_pct):
        if not isfinite(value):
            raise ValueError("Non-finite parameter")

    if not (0 < stop_pct < 100):
        raise ValueError("Invalid stop percentage")

    if target_pct <= 0 or round_trip_cost_pct < 0:
        raise ValueError("Invalid target or cost")

    entry_index = signal_index + 1
    last_index = min(entry_index + hold_bars - 1, len(bars) - 1)

    previous_date = None

    for bar in bars[signal_index:last_index + 1]:
        validate_bar(bar)
        current_date = date.fromisoformat(str(bar.date))

        if previous_date is not None and current_date <= previous_date:
            raise ValueError("Dates must be strictly increasing")

        previous_date = current_date

    entry_price = bars[entry_index].open
    stop = entry_price * (1 - stop_pct / 100)
    target = entry_price * (1 + target_pct / 100)

    for i in range(entry_index, last_index + 1):
        bar = bars[i]

        if i > entry_index:
            if bar.open <= stop:
                exit_price = bar.open
                outcome = "STOP_GAP"
                break

            if bar.open >= target:
                exit_price = bar.open
                outcome = "TARGET_GAP"
                break

        if bar.low <= stop and bar.high >= target:
            exit_price = stop
            outcome = "AMBIGUOUS_STOP_FIRST"
            break

        if bar.low <= stop:
            exit_price = stop
            outcome = "STOP"
            break

        if bar.high >= target:
            exit_price = target
            outcome = "TARGET"
            break

    else:
        i = last_index
        exit_price = bars[i].close
        outcome = "TIME_EXIT"

    gross_return = (exit_price / entry_price - 1) * 100
    net_return = gross_return - round_trip_cost_pct

    return {
        "signal_date": bars[signal_index].date,
        "entry_date": bars[entry_index].date,
        "exit_date": bars[i].date,
        "entry_price": round(entry_price, 4),
        "exit_price": round(exit_price, 4),
        "gross_return_pct": round(gross_return, 4),
        "assumed_cost_pct": round(round_trip_cost_pct, 4),
        "net_return_pct": round(net_return, 4),
        "outcome": outcome,
    }


def run_self_tests():
    def b(day, op, hi, lo, cl):
        return Bar(day, op, hi, lo, cl)

    cases = [
        (
            "TARGET",
            [
                b("2026-01-05", 100, 100, 100, 100),
                b("2026-01-06", 100, 110, 99, 109),
            ],
            "TARGET",
            8.0,
        ),
        (
            "STOP",
            [
                b("2026-01-05", 100, 100, 100, 100),
                b("2026-01-06", 100, 102, 94, 95),
            ],
            "STOP",
            -5.0,
        ),
        (
            "AMBIGUOUS",
            [
                b("2026-01-05", 100, 100, 100, 100),
                b("2026-01-06", 100, 110, 90, 100),
            ],
            "AMBIGUOUS_STOP_FIRST",
            -5.0,
        ),
        (
            "STOP_GAP",
            [
                b("2026-01-05", 100, 100, 100, 100),
                b("2026-01-06", 100, 102, 99, 101),
                b("2026-01-07", 90, 93, 88, 91),
            ],
            "STOP_GAP",
            -10.0,
        ),
        (
            "TARGET_GAP",
            [
                b("2026-01-05", 100, 100, 100, 100),
                b("2026-01-06", 100, 102, 99, 101),
                b("2026-01-07", 112, 114, 111, 113),
            ],
            "TARGET_GAP",
            12.0,
        ),
        (
            "TIME_EXIT",
            [
                b("2026-01-05", 100, 100, 100, 100),
                b("2026-01-06", 100, 103, 98, 102),
            ],
            "TIME_EXIT",
            2.0,
        ),
    ]

    for name, bars, expected_outcome, expected_return in cases:
        result = simulate_trade(bars)

        assert result["outcome"] == expected_outcome, name
        assert abs(
            result["gross_return_pct"] - expected_return
        ) < 1e-9, name

        assert abs(
            result["net_return_pct"] - (expected_return - 0.2)
        ) < 1e-9, name

        assert result["entry_date"] != result["signal_date"], name

        print("PASS:", name)

    invalid = [
        [
            b("2026-01-05", 100, 100, 100, 100),
            b("2026-01-06", 100, 99, 98, 100),
        ],
        [
            b("2026-01-05", 100, 100, 100, 100),
            b("2026-01-06", -1, 100, 1, 50),
        ],
        [
            b("2026-01-05", 100, 100, 100, 100),
            b("2026-01-05", 100, 101, 99, 100),
        ],
    ]

    for index, bars in enumerate(invalid, 1):
        try:
            simulate_trade(bars)
        except ValueError:
            print("PASS: Invalid case", index)
        else:
            raise AssertionError(f"Invalid case {index} accepted")

    print("PASS: All nine self-tests")


if __name__ == "__main__":
    run_self_tests()



# Reusable chronological research execution primitive.
def evaluate_session_exit(
    bar,
    entry_price,
    holding_session,
    hold_sessions=5,
    stop_pct=5.0,
    target_pct=8.0,
):
    """Evaluate one session without accessing future market data.

    holding_session is one-based: 1 is the entry session.
    Returns None while the position remains open.
    Exit prices retain full floating-point precision.
    Portfolio costs and corporate actions are handled separately.
    """

    validate_bar(bar)
    date.fromisoformat(str(bar.date))

    if (
        not isinstance(holding_session, int)
        or isinstance(holding_session, bool)
        or not isinstance(hold_sessions, int)
        or isinstance(hold_sessions, bool)
    ):
        raise ValueError("Holding sessions must be integers")

    if not 1 <= holding_session <= hold_sessions:
        raise ValueError("Invalid holding session")

    for value in (entry_price, stop_pct, target_pct):
        if isinstance(value, bool) or not isfinite(value):
            raise ValueError("Invalid execution parameter")

    if entry_price <= 0:
        raise ValueError("Invalid entry price")

    if not 0 < stop_pct < 100:
        raise ValueError("Invalid stop percentage")

    if target_pct <= 0:
        raise ValueError("Invalid target percentage")

    if holding_session == 1 and entry_price != bar.open:
        raise ValueError("Entry price must equal entry-session open")

    stop = entry_price * (1 - stop_pct / 100)
    target = entry_price * (1 + target_pct / 100)

    if not isfinite(stop) or not isfinite(target):
        raise ValueError("Invalid execution threshold")

    def exit_result(price, outcome):
        return {
            "exit_date": str(bar.date),
            "exit_price": price,
            "outcome": outcome,
            "holding_session": holding_session,
        }

    if holding_session > 1:
        if bar.open <= stop:
            return exit_result(bar.open, "STOP_GAP")

        if bar.open >= target:
            return exit_result(bar.open, "TARGET_GAP")

    if bar.low <= stop and bar.high >= target:
        return exit_result(stop, "AMBIGUOUS_STOP_FIRST")

    if bar.low <= stop:
        return exit_result(stop, "STOP")

    if bar.high >= target:
        return exit_result(target, "TARGET")

    if holding_session == hold_sessions:
        return exit_result(bar.close, "TIME_EXIT")

    return None
