"""O5-G: comparable synthetic benchmark integration."""

from collections.abc import Mapping
from copy import deepcopy
from decimal import Decimal
from math import isfinite

import pandas as pd

from app.research_evidence_integration import (
    replay_research_evidence,
    verify_persisted_execution,
)

from app.research_execution_integration import (
    _serialize,
    PRICE_BASIS,
)

from app.research_signal_integration import (
    generate_research_signals,
)

from app.research_prospective_signals import (
    PRICE_BASIS as SIGNAL_PRICE_BASIS,
    LIQUIDITY_BASIS,
    WARMUP_SESSIONS,
)

from app.research_prospective_benchmarks import (
    generate_prospective_benchmarks,
    BENCHMARK_NAMES,
)

from app.research_prospective_evidence import (
    append_evidence_record,
)

from app.research_prospective_execution import (
    prepare_execution_inputs,
)

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)

from app.research_portfolio_scheduler import (
    run_portfolio,
)

from app.research_execution_costs import (
    affordable_shares,
    calculate_fill,
)

from app.research_trade_execution import (
    Bar,
    validate_bar,
)

from app.backtest_benchmark import (
    compare_with_benchmark,
)


SCOPE = "SYNTHETIC_FIXTURE_ONLY"

MARKET_NAMES = ("SPY", "QQQ")

MARKET_PRICE_BASIS = (
    "SYNTHETIC_NO_ACTIONS_CLOSE"
)

RAW_FIELDS = (
    "session",
    "captured_at",
    "status",
    "source_artifacts",
    "provider_provenance",
    "candidates",
    "corporate_action_status",
    "missing_reason",
)


def _flags():

    return {
        **{
            field: False
            for field in AUTHORIZATION_FIELDS
        },
        "authorization_gates": {
            gate: False for gate in "ABCDEFG"
        },
        "fixture_mode": True,
        "research_only": True,
        "execution_authorized": False,
        "operational_execution_authorized": False,
        "historical_backtest_executed": False,
        "persistent_collection_authorized": False,
        "benchmark_policy_operationally_approved": False,
        "external_data_acquired": False,
        "evaluation_complete": False,
    }


def _prepare_benchmarks(replay):

    snapshot = replay["snapshot"]

    seed = snapshot["payload"]["protocol"][
        "benchmarks"
    ]["RANDOM_SELECTION"]["seed"]

    chains = {
        name: []
        for name in BENCHMARK_NAMES
    }

    identities = {}
    symbols_by_identity = {}
    sectors = {}
    common_symbols = set()
    manifests = []

    for envelope in replay["records"]:

        original = envelope["payload"]
        session = original["session"]

        raw = {
            field: deepcopy(original[field])
            for field in RAW_FIELDS
        }

        if original["status"] == "MISSING":

            for name in BENCHMARK_NAMES:

                chains[name] = append_evidence_record(
                    snapshot,
                    chains[name],
                    deepcopy(raw),
                    fixture_mode=True,
                )

            manifests.append({
                "session": session,
                "status": "MISSING",
                "missing_reason":
                    original["missing_reason"],
            })

            continue

        request = replay["signal_requests"][session]

        signals = generate_research_signals(
            **request,
            fixture_mode=True,
        )

        accepted = signals[
            "eligible_security_identity"
        ]

        histories = {}

        for symbol, identity in sorted(
            accepted.items()
        ):

            rows = sorted(
                request["observations_by_security"][
                    identity["security_id"]
                ],
                key=lambda row: row.session,
            )[-WARMUP_SESSIONS:]

            histories[symbol] = [
                {
                    "session": row.session.isoformat(),
                    "raw_close": row.raw_close,
                    "adjusted_close": row.adjusted_close,
                    "volume": row.volume,
                    "available_at":
                        row.available_at.isoformat(),
                }
                for row in rows
            ]

        generated = generate_prospective_benchmarks(
            histories=histories,
            universe={
                "as_of": session,
                "available_at": signals["decision_at"],
                "symbols": sorted(histories),
            },
            signal_session=session,
            decision_at=signals["decision_at"],
            random_seed=seed,
            price_basis=SIGNAL_PRICE_BASIS,
            liquidity_basis=LIQUIDITY_BASIS,
            fixture_mode=True,
        )

        if (
            generated["signal_input_fingerprint"]
            != signals["input_fingerprint"]
        ):
            raise ValueError(
                "Benchmark signal-input mismatch"
            )

        if (
            generated["strategy_candidates"]
            != original["candidates"]
        ):
            raise ValueError(
                "Benchmark strategy candidate mismatch"
            )

        for item in generated["common_pool"]:

            symbol = item["symbol"]
            common_symbols.add(symbol)

            identity = accepted[symbol]
            security_id = identity["security_id"]

            sector = identity["sector"].strip().upper()

            relationship = (security_id, sector)

            if (
                symbol in identities
                and identities[symbol] != relationship
            ):
                raise ValueError(
                    "Inconsistent benchmark security identity"
                )

            if (
                security_id in symbols_by_identity
                and symbols_by_identity[security_id] != symbol
            ):
                raise ValueError(
                    "Benchmark ticker changed within fixture"
                )

            identities[symbol] = relationship
            symbols_by_identity[security_id] = symbol
            sectors[symbol] = sector

        selected_candidates = {}

        for name in BENCHMARK_NAMES:

            selected = generated["benchmarks"][name]

            derived = deepcopy(raw)

            derived["candidates"] = deepcopy(
                selected["candidates"]
            )

            derived["provider_provenance"] = (
                "SYNTHETIC_DERIVED_" + name
            )

            derived["source_artifacts"] = {
                "original_record":
                    envelope["record_fingerprint"],
                "benchmark_manifest":
                    generated["benchmark_fingerprint"],
                "benchmark_candidates":
                    selected["candidate_fingerprint"],
            }

            chains[name] = append_evidence_record(
                snapshot,
                chains[name],
                derived,
                fixture_mode=True,
            )

            selected_candidates[name] = (
                selected["candidates"]
            )

        manifests.append({
            "session": session,
            "status": "CAPTURED",
            "strategy_candidates":
                signals["candidates"],
            "common_pool":
                generated["common_pool"],
            "common_pool_fingerprint":
                generated["common_pool_fingerprint"],
            "benchmark_fingerprint":
                generated["benchmark_fingerprint"],
            "benchmark_candidates":
                selected_candidates,
        })

    if not common_symbols:
        raise ValueError("Empty common benchmark universe")

    original_count = len(replay["records"])

    if any(
        len(records) != original_count
        for records in chains.values()
    ):
        raise ValueError(
            "Benchmark session coverage mismatch"
        )

    heads = {
        name: records[-1]["record_fingerprint"]
        for name, records in chains.items()
    }

    return {
        "chains": chains,
        "heads": heads,
        "sectors": sectors,
        "common_symbols": common_symbols,
        "session_manifests": manifests,
        "random_seed": seed,
    }


def _bar_rows(bars):

    return [
        {
            "symbol": symbol,
            "session": session,
            "open": float(bar.open),
            "high": float(bar.high),
            "low": float(bar.low),
            "close": float(bar.close),
        }
        for (symbol, session), bar
        in sorted(bars.items())
    ]


def _complete_bar_panel(bars, symbols, sessions):

    if not isinstance(bars, Mapping):
        raise ValueError("Execution bar mapping required")

    required = {
        (symbol, session)
        for symbol in symbols
        for session in sessions
    }

    if set(bars) != required:
        raise ValueError(
            "Incomplete or unexpected common bar panel"
        )

    result = deepcopy(dict(bars))

    for (symbol, session), bar in result.items():

        if not isinstance(bar, Bar):
            raise ValueError("Invalid benchmark bar")

        if str(bar.date) != session:
            raise ValueError("Benchmark bar date mismatch")

        validate_bar(bar)

    return result


def _market_prices(values, sessions):

    if not isinstance(values, Mapping):
        raise ValueError("Market price mapping required")

    if set(values) != set(MARKET_NAMES):
        raise ValueError(
            "SPY and QQQ price series required"
        )

    normalized = {}

    for symbol in MARKET_NAMES:

        prices = values[symbol]

        if (
            not isinstance(prices, Mapping)
            or set(prices) != set(sessions)
        ):
            raise ValueError(
                "Market benchmark calendar mismatch"
            )

        normalized[symbol] = {}

        for session in sessions:

            price = prices[session]

            if (
                type(price) not in (int, float)
                or not isfinite(price)
                or price <= 0
            ):
                raise ValueError(
                    "Invalid market benchmark price"
                )

            normalized[symbol][session] = float(price)

    return normalized


def _portfolio_summary(engine, sessions, capital):

    if engine["status"] != "COMPLETE":
        raise ValueError("Incomplete portfolio execution")

    curve = engine["equity_curve"]

    if [row["Date"] for row in curve] != list(sessions):
        raise ValueError("Portfolio calendar mismatch")

    if abs(float(curve[0]["Equity"]) - capital) > 1e-7:
        raise ValueError("Starting capital mismatch")

    final = float(engine["final_equity"])

    if not isfinite(final) or final <= 0:
        raise ValueError("Invalid final portfolio equity")

    if abs(float(curve[-1]["Equity"]) - final) > 1e-7:
        raise ValueError("Final equity reconciliation failed")

    return (
        (final / capital - 1) * 100,
        _serialize(curve),
    )


def _market_reference(
    *,
    symbol,
    prices,
    sessions,
    strategy_curve,
    capital,
    costs,
):

    frame = pd.DataFrame([
        {
            "Date": session,
            "Adjusted_Close": prices[session],
        }
        for session in sessions
    ])

    gross = compare_with_benchmark(
        pd.DataFrame(strategy_curve),
        frame,
        capital,
        benchmark_name=symbol,
    )

    initial = Decimal(str(capital))

    first = Decimal(str(prices[sessions[0]]))
    last = Decimal(str(prices[sessions[-1]]))

    shares = affordable_shares(
        first,
        initial,
        initial,
        costs,
    )

    if shares < 1:
        raise ValueError(
            "Unaffordable synthetic market reference"
        )

    entry = calculate_fill(
        "BUY",
        first,
        shares,
        costs,
    )

    exit_fill = calculate_fill(
        "SELL",
        last,
        shares,
        costs,
    )

    cash = initial + entry.cash_flow
    final = cash + exit_fill.cash_flow

    if cash < 0 or final <= 0:
        raise ValueError(
            "Invalid market reference accounting"
        )

    curve = [
        {
            "Date": session,
            "Equity": float(
                cash
                + shares * Decimal(
                    str(prices[session])
                )
            ),
        }
        for session in sessions
    ]

    curve[-1]["Equity"] = float(final)

    return {
        "method": "SYNTHETIC_BUY_HOLD_WITH_COSTS",
        "shares": shares,
        "gross_return_pct":
            gross["Benchmark_Return_Pct"],
        "net_return_pct":
            float((final / initial - 1) * 100),
        "starting_capital": capital,
        "final_equity": float(final),
        "transaction_costs": float(
            entry.total_execution_cost
            + exit_fill.total_execution_cost
        ),
        "matched_sessions":
            gross["Matched_Sessions"],
        "entry_fill": _serialize(entry),
        "exit_fill": _serialize(exit_fill),
        "equity_curve": curve,
    }


def run_research_benchmark_comparison(
    *,
    capture_path,
    report_path,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    expected_report_sha256,
    bars,
    market_prices,
    price_basis,
    market_price_basis,
    corporate_actions=(),
    fixture_mode=False,
):
    """Compare six portfolios using verified synthetic evidence."""

    if fixture_mode is not True:
        raise PermissionError(
            "Synthetic benchmark mode required"
        )

    if price_basis != PRICE_BASIS:
        raise ValueError("As-traded prices required")

    if market_price_basis != MARKET_PRICE_BASIS:
        raise ValueError(
            "Synthetic no-action market prices required"
        )

    verified = verify_persisted_execution(
        capture_path=capture_path,
        report_path=report_path,
        expected_snapshot_fingerprint=
            expected_snapshot_fingerprint,
        expected_head_fingerprint=
            expected_head_fingerprint,
        expected_report_sha256=
            expected_report_sha256,
        fixture_mode=True,
    )

    strategy = verified["report"]["execution"]

    if strategy["synthetic_execution_complete"] is not True:
        raise ValueError("Incomplete strategy execution")

    replay = replay_research_evidence(
        path=capture_path,
        expected_snapshot_fingerprint=
            expected_snapshot_fingerprint,
        expected_head_fingerprint=
            expected_head_fingerprint,
        fixture_mode=True,
    )

    prepared = _prepare_benchmarks(replay)

    strategy_inputs = prepare_execution_inputs(
        snapshot=replay["snapshot"],
        records=replay["records"],
        expected_snapshot_fingerprint=
            expected_snapshot_fingerprint,
        expected_head_fingerprint=
            expected_head_fingerprint,
        candidate_sectors=prepared["sectors"],
        fixture_mode=True,
    )

    sessions = tuple(
        strategy_inputs["execution_sessions"]
    )

    anchor = strategy["input_record"]

    if list(sessions) != anchor["execution_sessions"]:
        raise ValueError("Strategy execution calendar mismatch")

    configuration = strategy[
        "execution_configuration"
    ]

    if (
        strategy_inputs["input_record"]["configuration"]
        != configuration
    ):
        raise ValueError("Strategy configuration mismatch")

    config = strategy_inputs["config"]
    capital = float(config.starting_capital)

    actions = tuple(deepcopy(corporate_actions))

    if _serialize(actions) != anchor["corporate_actions"]:
        raise ValueError("Corporate-action evidence mismatch")

    normalized_bars = _complete_bar_panel(
        bars,
        prepared["common_symbols"],
        sessions,
    )

    strategy_symbols = {
        candidate.symbol
        for candidate in strategy_inputs["candidates"]
    }

    strategy_bars = {
        key: value
        for key, value in normalized_bars.items()
        if key[0] in strategy_symbols
    }

    if _bar_rows(strategy_bars) != anchor["bars"]:
        raise ValueError("Strategy bar evidence mismatch")

    market = _market_prices(
        market_prices,
        sessions,
    )

    returns = {}
    curves = {}
    executions = {
        "MOMENTUM": strategy["engine_result"],
    }

    returns["MOMENTUM"], curves["MOMENTUM"] = (
        _portfolio_summary(
            executions["MOMENTUM"],
            sessions,
            capital,
        )
    )

    for name in BENCHMARK_NAMES:

        inputs = prepare_execution_inputs(
            snapshot=replay["snapshot"],
            records=prepared["chains"][name],
            expected_snapshot_fingerprint=
                expected_snapshot_fingerprint,
            expected_head_fingerprint=
                prepared["heads"][name],
            candidate_sectors=prepared["sectors"],
            fixture_mode=True,
        )

        if tuple(inputs["execution_sessions"]) != sessions:
            raise ValueError(
                "Derived benchmark calendar mismatch"
            )

        if (
            inputs["input_record"]["configuration"]
            != configuration
        ):
            raise ValueError(
                "Derived benchmark configuration mismatch"
            )

        symbols = {
            candidate.symbol
            for candidate in inputs["candidates"]
        }

        selected_bars = {
            key: value
            for key, value in normalized_bars.items()
            if key[0] in symbols
        }

        engine = run_portfolio(
            sessions,
            inputs["candidates"],
            selected_bars,
            inputs["config"],
            corporate_actions=actions,
            price_basis=price_basis,
            capital_limits=inputs["capital_limits"],
            candidate_sectors=inputs["candidate_sectors"],
            approved_candidates=inputs["approved_candidates"],
        )

        returns[name], curves[name] = (
            _portfolio_summary(
                engine, sessions, capital
            )
        )

        executions[name] = _serialize(engine)

    references = {}

    for symbol in MARKET_NAMES:

        reference = _market_reference(
            symbol=symbol,
            prices=market[symbol],
            sessions=sessions,
            strategy_curve=curves["MOMENTUM"],
            capital=capital,
            costs=config.execution_costs,
        )

        references[symbol] = reference

        returns[symbol] = reference["net_return_pct"]

        curves[symbol] = reference["equity_curve"]

    returns["CASH"] = 0.0

    curves["CASH"] = [
        {
            "Date": session,
            "Equity": capital,
        }
        for session in sessions
    ]

    references["CASH"] = {
        "method": "SYNTHETIC_ZERO_INTEREST_CASH",
        "starting_capital": capital,
        "final_equity": capital,
        "net_return_pct": 0.0,
        "transaction_costs": 0.0,
    }

    excess = {
        name: returns["MOMENTUM"] - value
        for name, value in returns.items()
        if name != "MOMENTUM"
    }

    manifest = {
        "snapshot_fingerprint":
            expected_snapshot_fingerprint,
        "original_head_fingerprint":
            expected_head_fingerprint,
        "strategy_report_sha256":
            expected_report_sha256,
        "capture_replay_fingerprint":
            replay["replay_fingerprint"],
        "random_seed":
            prepared["random_seed"],
        "session_manifests":
            prepared["session_manifests"],
        "derived_heads":
            prepared["heads"],
        "execution_sessions": list(sessions),
        "execution_configuration": configuration,
        "common_symbols":
            sorted(prepared["common_symbols"]),
        "execution_bars":
            _bar_rows(normalized_bars),
        "corporate_actions": _serialize(actions),
        "market_prices": market,
        "execution_price_basis": price_basis,
        "market_price_basis": market_price_basis,
        "market_reference_policy":
            "FIRST_CLOSE_BUY_LAST_CLOSE_SELL",
        "cash_policy": "ZERO_INTEREST_FIXTURE",
    }

    result = {
        "status":
            "SYNTHETIC_BENCHMARK_COMPARISON_COMPLETE",
        "scope": SCOPE,
        "manifest": manifest,
        "comparison_input_fingerprint":
            protocol_fingerprint(manifest),
        "portfolio_returns_pct": returns,
        "benchmark_excess_return_pp": excess,
        "equity_curves": curves,
        "executions": executions,
        "market_references": references,
        "synthetic_execution_complete": True,
        "limitations": [
            "SYNTHETIC_DATA_ONLY",
            "COMPLETE_COMMON_BAR_FIXTURE_REQUIRED",
            "MARKET_REFERENCE_FULL_INVESTMENT",
            "MARKET_REFERENCE_NO_CORPORATE_ACTIONS",
            "SINGLE_SNAPSHOT_RANDOM_SEED",
            "EXECUTION_COSTS_NOT_EMPIRICALLY_CALIBRATED",
            "FINAL_EVALUATION_TAIL_POLICY_NOT_APPROVED",
            "BENCHMARK_POLICY_NOT_OPERATIONALLY_APPROVED",
            "NO_ECONOMIC_ACCEPTANCE",
        ],
        **_flags(),
    }

    result["comparison_fingerprint"] = (
        protocol_fingerprint(result)
    )

    return result
