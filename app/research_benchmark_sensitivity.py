"""O6-C: synthetic benchmark and execution-cost sensitivity.

Reuses verified O5 evidence, portfolio execution and corporate
action accounting. No market-data acquisition, production
execution, model training or operational authorization.
"""

from collections import defaultdict
from copy import deepcopy
from dataclasses import replace
from decimal import Decimal
from statistics import median

from app.research_benchmark_integration import (
    _bar_rows,
    _complete_bar_panel,
    _flags,
    _market_prices,
    _portfolio_summary,
    _prepare_benchmarks,
)

from app.research_corporate_actions import (
    ActionLedger,
    CorporateAction,
    PositionBasis,
    apply_effective_action,
    canonical_date,
    receivable_value,
    settle_dividends,
)

from app.research_evidence_integration import (
    replay_research_evidence,
    verify_persisted_execution,
)

from app.research_execution_costs import (
    ExecutionCostConfig,
    affordable_shares,
    calculate_fill,
    positive_price,
)

from app.research_execution_integration import (
    PRICE_BASIS,
    _serialize,
)

from app.research_portfolio_scheduler import run_portfolio

from app.research_prospective_benchmarks import (
    RANDOM_ALGORITHM,
    _random_key,
)

from app.research_prospective_execution import (
    prepare_execution_inputs,
)

from app.research_prospective_protocol import (
    protocol_fingerprint,
)


SCOPE = "SYNTHETIC_FIXTURE_ONLY"

COST_SCENARIOS = (5, 10, 25, 50)

PRIMARY_COST_BPS = 10

PRIMARY_RANDOM_SEED = 42

RANDOM_SEEDS = tuple(range(42, 62))

MARKET_SYMBOLS = ("SPY", "QQQ")

MARKET_ACTION_STATUS = (
    "SYNTHETIC_COMPLETE_VERIFIED_ACTIONS"
)

PORTFOLIOS = (
    "MOMENTUM",
    "LIQUIDITY_RANKING",
    "RANDOM_SELECTION",
    "SPY",
    "QQQ",
    "CASH",
)


def _require_fixture(fixture_mode):

    if fixture_mode is not True:
        raise PermissionError(
            "Synthetic fixture mode required"
        )


def _sessions(values):

    sessions = tuple(values)

    if len(sessions) < 2:
        raise ValueError(
            "At least two evaluation sessions required"
        )

    for session in sessions:
        canonical_date(session)

    if tuple(sorted(set(sessions))) != sessions:
        raise ValueError(
            "Evaluation sessions must be unique and ordered"
        )

    return sessions


def scenario_costs(bps):

    if type(bps) is not int or bps not in COST_SCENARIOS:
        raise ValueError("Unapproved cost scenario")

    return ExecutionCostConfig(
        buy_slippage_bps=Decimal(bps),
        sell_slippage_bps=Decimal(bps),
    )


def _validate_actions(actions, symbols, sessions):

    actions = tuple(actions)

    event_ids = set()
    effective_keys = set()

    for action in actions:

        if not isinstance(action, CorporateAction):
            raise ValueError(
                "Verified corporate action object required"
            )

        if action.verified is not True:
            raise ValueError("Unverified corporate action")

        if action.symbol not in symbols:
            raise ValueError("Unexpected market action symbol")

        if action.effective_date not in sessions:
            raise ValueError(
                "Corporate action outside supplied calendar"
            )

        if action.event_id in event_ids:
            raise ValueError("Duplicate corporate action")

        key = (
            action.symbol,
            action.effective_date,
        )

        if key in effective_keys:
            raise ValueError(
                "Unresolved same-session action ordering"
            )

        event_ids.add(action.event_id)
        effective_keys.add(key)

    return tuple(sorted(
        actions,
        key=lambda item: (
            item.effective_date,
            item.symbol,
            item.event_id,
        ),
    ))


def market_reference(
    *,
    symbol,
    sessions,
    prices,
    starting_capital,
    costs,
    actions=(),
    price_basis=None,
    action_status=None,
    fixture_mode=False,
):

    _require_fixture(fixture_mode)

    sessions = _sessions(sessions)

    if symbol not in MARKET_SYMBOLS:
        raise ValueError("Unexpected market reference")

    if price_basis != PRICE_BASIS:
        raise ValueError("As-traded prices required")

    if action_status != MARKET_ACTION_STATUS:
        raise ValueError(
            "Complete synthetic corporate-action declaration required"
        )

    if set(prices) != set(sessions):
        raise ValueError("Market reference calendar mismatch")

    normalized = {
        session: positive_price(prices[session])
        for session in sessions
    }

    actions = _validate_actions(
        actions,
        {symbol},
        sessions,
    )

    initial = positive_price(starting_capital)

    ledger = ActionLedger()

    position = None
    cash = initial

    entry = None
    exit_fill = None

    curve = []

    for index, session in enumerate(sessions):

        price = normalized[session]

        # Effective actions apply to ownership carried
        # from the preceding session.
        for action in actions:

            if action.effective_date == session:

                ledger, position = apply_effective_action(
                    ledger,
                    action,
                    position,
                    session,
                )

        ledger, credit = settle_dividends(
            ledger,
            session,
        )

        cash += credit

        if index == 0:

            shares = affordable_shares(
                price,
                cash,
                cash,
                costs,
            )

            if shares < 1:
                raise ValueError(
                    "Unaffordable market reference"
                )

            entry = calculate_fill(
                "BUY",
                price,
                shares,
                costs,
            )

            cash += entry.cash_flow

            # Thresholds are accounting placeholders.
            # Passive references never evaluate stop
            # or target orders.
            position = PositionBasis(
                symbol=symbol,
                shares=shares,
                reference_price=price,
                stop_price=price / Decimal("2"),
                target_price=price * Decimal("2"),
                original_notional=entry.reference_notional,
            )

        if index == len(sessions) - 1:

            exit_fill = calculate_fill(
                "SELL",
                price,
                position.shares,
                costs,
            )

            cash += exit_fill.cash_flow
            position = None

        unpaid = receivable_value(ledger)

        market_value = (
            price * position.shares
            if position is not None
            else Decimal("0")
        )

        equity = cash + market_value + unpaid

        if cash < 0 or equity <= 0:
            raise ValueError(
                "Invalid market reference accounting"
            )

        curve.append({
            "Date": session,
            "Equity": float(equity),
            "Cash": float(cash),
            "DividendReceivable": float(unpaid),
            "Shares": (
                position.shares
                if position is not None
                else 0
            ),
        })

    final = cash + receivable_value(ledger)

    return {
        "symbol": symbol,
        "method": (
            "FIRST_CLOSE_BUY_LAST_CLOSE_SELL"
        ),
        "starting_capital": float(initial),
        "final_equity": float(final),
        "net_return_pct": float(
            (final / initial - 1) * 100
        ),
        "transaction_costs": float(
            entry.total_execution_cost
            + exit_fill.total_execution_cost
        ),
        "entry_fill": _serialize(entry),
        "exit_fill": _serialize(exit_fill),
        "dividend_cash_received": float(
            ledger.dividend_cash_received
        ),
        "dividend_receivable": float(
            receivable_value(ledger)
        ),
        "processed_event_ids": sorted(
            ledger.processed_event_ids
        ),
        "paid_event_ids": sorted(
            ledger.paid_event_ids
        ),
        "equity_curve": curve,
        "dividend_reinvestment": False,
        "scope": SCOPE,
    }


def fixture_input_fingerprint(
    *,
    bars,
    market_prices,
    market_actions,
    market_action_status,
    price_basis,
    market_price_basis,
    corporate_actions=(),
    fixture_mode=False,
):

    _require_fixture(fixture_mode)

    if (
        price_basis != PRICE_BASIS
        or market_price_basis != PRICE_BASIS
    ):
        raise ValueError("As-traded prices required")

    if market_action_status != MARKET_ACTION_STATUS:
        raise ValueError("Missing market action declaration")

    sessions = _sessions(
        sorted(market_prices["SPY"])
    )

    prices = _market_prices(
        market_prices,
        sessions,
    )

    actions = _validate_actions(
        market_actions,
        set(MARKET_SYMBOLS),
        sessions,
    )

    record = {
        "scope": SCOPE,
        "sessions": list(sessions),
        "bars": _bar_rows(bars),
        "market_prices": prices,
        "market_actions": _serialize(actions),
        "corporate_actions": _serialize(
            tuple(corporate_actions)
        ),
        "market_action_status": market_action_status,
        "price_basis": price_basis,
        "market_price_basis": market_price_basis,
    }

    return protocol_fingerprint(record)


def rerank_random_candidates(candidates, seed):

    if type(seed) is not int or seed not in RANDOM_SEEDS:
        raise ValueError("Unapproved random seed")

    grouped = defaultdict(list)
    seen = set()

    for candidate in candidates:

        identity = (
            candidate.signal_date,
            candidate.symbol,
        )

        if identity in seen:
            raise ValueError(
                "Duplicate random candidate"
            )

        seen.add(identity)

        grouped[candidate.signal_date].append(
            candidate
        )

    result = []

    for session, items in sorted(grouped.items()):

        ordered = sorted(
            items,
            key=lambda candidate: (
                _random_key(
                    seed,
                    session,
                    candidate.symbol,
                ),
                candidate.symbol,
            ),
        )

        result.extend(
            replace(candidate, rank=rank)
            for rank, candidate in enumerate(
                ordered,
                start=1,
            )
        )

    return tuple(result)


def _run_equivalent_portfolio(
    *,
    inputs,
    candidates,
    sessions,
    bars,
    actions,
    costs,
    price_basis,
):

    config = replace(
        inputs["config"],
        execution_costs=costs,
        round_trip_cost_pct=0.0,
    )

    original_identities = {
        (item.symbol, item.signal_date)
        for item in inputs["candidates"]
    }

    scenario_identities = {
        (item.symbol, item.signal_date)
        for item in candidates
    }

    if (
        original_identities != scenario_identities
        or len(candidates) != len(original_identities)
    ):
        raise ValueError(
            "Scenario candidate inventory changed"
        )

    symbols = {
        candidate.symbol
        for candidate in candidates
    }

    selected_bars = {
        key: value
        for key, value in bars.items()
        if key[0] in symbols
    }

    engine = run_portfolio(
        sessions,
        candidates,
        selected_bars,
        config,
        corporate_actions=actions,
        price_basis=price_basis,
        capital_limits=inputs["capital_limits"],
        candidate_sectors=inputs["candidate_sectors"],
        approved_candidates=inputs["approved_candidates"],
    )

    if engine["open_positions"]:
        raise ValueError(
            "Scenario ended with open positions"
        )

    net_return, curve = _portfolio_summary(
        engine,
        sessions,
        float(config.starting_capital),
    )

    return {
        "net_return_pct": net_return,
        "final_equity": float(
            engine["final_equity"]
        ),
        "transaction_costs": sum(
            float(trade["total_cost"])
            for trade in engine["completed"]
        ),
        "completed_trade_count": len(
            engine["completed"]
        ),
        "candidate_fingerprint": protocol_fingerprint(
            _serialize(candidates)
        ),
        "equity_curve": curve,
    }


def run_benchmark_sensitivity(
    *,
    capture_path,
    report_path,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    expected_report_sha256,
    expected_fixture_input_fingerprint,
    bars,
    market_prices,
    market_actions,
    market_action_status,
    price_basis,
    market_price_basis,
    corporate_actions=(),
    fixture_mode=False,
):

    _require_fixture(fixture_mode)

    bars = deepcopy(bars)

    market_prices = deepcopy(market_prices)

    market_actions = tuple(
        deepcopy(market_actions)
    )

    actions = tuple(
        deepcopy(corporate_actions)
    )

    actual_fingerprint = fixture_input_fingerprint(
        bars=bars,
        market_prices=market_prices,
        market_actions=market_actions,
        market_action_status=market_action_status,
        price_basis=price_basis,
        market_price_basis=market_price_basis,
        corporate_actions=actions,
        fixture_mode=True,
    )

    if (
        not expected_fixture_input_fingerprint
        or actual_fingerprint
        != expected_fixture_input_fingerprint
    ):
        raise ValueError(
            "Fixture input fingerprint mismatch"
        )

    verified = verify_persisted_execution(
        capture_path=capture_path,
        report_path=report_path,
        expected_snapshot_fingerprint=(
            expected_snapshot_fingerprint
        ),
        expected_head_fingerprint=(
            expected_head_fingerprint
        ),
        expected_report_sha256=(
            expected_report_sha256
        ),
        fixture_mode=True,
    )

    original = verified["report"]["execution"]

    if original["synthetic_execution_complete"] is not True:
        raise ValueError("Incomplete anchored execution")

    replay = replay_research_evidence(
        path=capture_path,
        expected_snapshot_fingerprint=(
            expected_snapshot_fingerprint
        ),
        expected_head_fingerprint=(
            expected_head_fingerprint
        ),
        fixture_mode=True,
    )

    prepared = _prepare_benchmarks(replay)

    if prepared["random_seed"] != PRIMARY_RANDOM_SEED:
        raise ValueError("Unexpected primary random seed")

    def prepare(records, head):

        return prepare_execution_inputs(
            snapshot=replay["snapshot"],
            records=records,
            expected_snapshot_fingerprint=(
                expected_snapshot_fingerprint
            ),
            expected_head_fingerprint=head,
            candidate_sectors=prepared["sectors"],
            fixture_mode=True,
        )

    inputs = {
        "MOMENTUM": prepare(
            replay["records"],
            expected_head_fingerprint,
        ),
    }

    for name in (
        "LIQUIDITY_RANKING",
        "RANDOM_SELECTION",
    ):

        inputs[name] = prepare(
            prepared["chains"][name],
            prepared["heads"][name],
        )

    strategy = inputs["MOMENTUM"]

    sessions = _sessions(
        strategy["execution_sessions"]
    )

    anchor = original["input_record"]

    configuration = original[
        "execution_configuration"
    ]

    if list(sessions) != anchor["execution_sessions"]:
        raise ValueError("Strategy calendar mismatch")

    if _serialize(actions) != anchor["corporate_actions"]:
        raise ValueError(
            "Strategy corporate-action evidence mismatch"
        )

    for item in inputs.values():

        if tuple(item["execution_sessions"]) != sessions:
            raise ValueError("Portfolio calendar mismatch")

        if (
            item["input_record"]["configuration"]
            != configuration
        ):
            raise ValueError(
                "Portfolio configuration mismatch"
            )

    panel = _complete_bar_panel(
        bars,
        prepared["common_symbols"],
        sessions,
    )

    strategy_symbols = {
        item.symbol
        for item in strategy["candidates"]
    }

    strategy_bars = {
        key: value
        for key, value in panel.items()
        if key[0] in strategy_symbols
    }

    if _bar_rows(strategy_bars) != anchor["bars"]:
        raise ValueError(
            "Anchored strategy price mismatch"
        )

    prices = _market_prices(
        market_prices,
        sessions,
    )

    market_actions = _validate_actions(
        market_actions,
        set(MARKET_SYMBOLS),
        sessions,
    )

    random_inputs = inputs["RANDOM_SELECTION"]

    random_candidates = {
        seed: rerank_random_candidates(
            random_inputs["candidates"],
            seed,
        )
        for seed in RANDOM_SEEDS
    }

    if (
        random_candidates[PRIMARY_RANDOM_SEED]
        != random_inputs["candidates"]
    ):
        raise ValueError("Primary random ranking mismatch")

    capital = float(
        strategy["config"].starting_capital
    )

    scenarios = {}

    for bps in COST_SCENARIOS:

        costs = scenario_costs(bps)

        portfolios = {}

        def execute(item, candidates):

            return _run_equivalent_portfolio(
                inputs=item,
                candidates=candidates,
                sessions=sessions,
                bars=panel,
                actions=actions,
                costs=costs,
                price_basis=price_basis,
            )

        for name in (
            "MOMENTUM",
            "LIQUIDITY_RANKING",
        ):

            portfolios[name] = execute(
                inputs[name],
                inputs[name]["candidates"],
            )

        ensemble = []

        for seed in RANDOM_SEEDS:

            result = execute(
                random_inputs,
                random_candidates[seed],
            )

            if seed == PRIMARY_RANDOM_SEED:

                portfolios["RANDOM_SELECTION"] = result

            ensemble.append({
                "seed": seed,
                "net_return_pct": result[
                    "net_return_pct"
                ],
                "transaction_costs": result[
                    "transaction_costs"
                ],
                "candidate_fingerprint": result[
                    "candidate_fingerprint"
                ],
                "result_fingerprint": protocol_fingerprint(
                    result
                ),
            })

        for symbol in MARKET_SYMBOLS:

            portfolios[symbol] = market_reference(
                symbol=symbol,
                sessions=sessions,
                prices=prices[symbol],
                starting_capital=capital,
                costs=costs,
                actions=[
                    action
                    for action in market_actions
                    if action.symbol == symbol
                ],
                price_basis=market_price_basis,
                action_status=market_action_status,
                fixture_mode=True,
            )

        portfolios["CASH"] = {
            "net_return_pct": 0.0,
            "final_equity": capital,
            "transaction_costs": 0.0,
            "equity_curve": [
                {
                    "Date": session,
                    "Equity": capital,
                }
                for session in sessions
            ],
        }

        returns = {
            name: item["net_return_pct"]
            for name, item in portfolios.items()
        }

        sample = [
            item["net_return_pct"]
            for item in ensemble
        ]

        scenarios[str(bps)] = {
            "slippage_bps_per_side": bps,
            "execution_cost_configuration": (
                _serialize(costs)
            ),
            "portfolios": portfolios,
            "portfolio_returns_pct": returns,
            "benchmark_excess_return_pp": {
                name: returns["MOMENTUM"] - value
                for name, value in returns.items()
                if name != "MOMENTUM"
            },
            "random_ensemble": {
                "algorithm": RANDOM_ALGORITHM,
                "primary_seed": PRIMARY_RANDOM_SEED,
                "seed_count": len(RANDOM_SEEDS),
                "members": ensemble,
                "median_net_return_pct": median(sample),
                "minimum_net_return_pct": min(sample),
                "maximum_net_return_pct": max(sample),
                "selection_policy": (
                    "NO_FAVORABLE_SEED_SELECTION"
                ),
            },
        }

    manifest = {
        "scope": SCOPE,
        "snapshot_fingerprint": (
            expected_snapshot_fingerprint
        ),
        "original_head_fingerprint": (
            expected_head_fingerprint
        ),
        "strategy_report_sha256": (
            expected_report_sha256
        ),
        "capture_replay_fingerprint": (
            replay["replay_fingerprint"]
        ),
        "fixture_input_fingerprint": actual_fingerprint,
        "execution_sessions": list(sessions),
        "original_execution_configuration": configuration,
        "common_symbols": sorted(
            prepared["common_symbols"]
        ),
        "derived_heads": prepared["heads"],
        "cost_scenarios": list(COST_SCENARIOS),
        "primary_cost_bps": PRIMARY_COST_BPS,
        "random_seeds": list(RANDOM_SEEDS),
        "regulatory_fee_schedule": None,
        "regulatory_fee_status": "UNRESOLVED",
        "evaluation_boundary": (
            "SYNTHETIC_TAIL_HORIZON_NOT_FINAL_WINDOW"
        ),
    }

    result = {
        "status": (
            "SYNTHETIC_COST_BENCHMARK_SENSITIVITY_COMPLETE"
        ),
        "scope": SCOPE,
        "manifest": manifest,
        "manifest_fingerprint": protocol_fingerprint(
            manifest
        ),
        "scenarios": scenarios,
        "primary_scenario": str(PRIMARY_COST_BPS),
        "market_reference_dividend_accounting": True,
        "random_ensemble_complete": True,
        "cost_sensitivity_complete": True,
        "actual_configuration_reconciled": False,
        "final_evaluation_boundary_approved": False,
        "regulatory_fees_calibrated": False,
        "empirical_slippage_calibrated": False,
        "independent_external_evidence_verified": False,
        "limitations": [
            "SYNTHETIC_FIXTURE_ONLY",
            "ORIGINAL_FIXTURE_PORTFOLIO_LIMITS_RETAINED",
            "COST_SCENARIOS_NOT_EMPIRICALLY_CALIBRATED",
            "REGULATORY_FEES_UNRESOLVED",
            "FINAL_EVALUATION_CALENDAR_PENDING",
            "NO_ECONOMIC_ACCEPTANCE",
        ],
        **_flags(),
    }

    result["result_fingerprint"] = protocol_fingerprint(
        result
    )

    return result
