"""Isolated chronological research portfolio scheduler.

No model loading, network access, file writes, broker connections,
or production integration.

The caller supplies exchange sessions, ranked candidates and bars.
Verified corporate actions are optionally supported. Trade settlement delays are not modeled.
"""

from dataclasses import dataclass, replace
from datetime import date
from math import floor, isfinite
from decimal import Decimal

from app.position_sizing import (
    CapitalProtectionLimits,
    CapitalPosition,
    CapitalCandidate,
    assess_portfolio_capital,
)

from app.research_execution_costs import (
    ExecutionCostConfig,
    calculate_fill,
    affordable_shares,
    reconcile_round_trip,
)

from app.research_corporate_actions import (
    CorporateAction,
    PositionBasis,
    ActionLedger,
    UnsupportedCorporateAction,
    apply_effective_action,
    settle_dividends,
    receivable_value,
)

from app.research_trade_execution import (
    Bar,
    validate_bar,
    evaluate_session_exit,
)


@dataclass(frozen=True)
class PortfolioConfig:
    starting_capital: float = 7000.0
    max_positions: int = 5
    allocation_pct: float = 20.0
    hold_sessions: int = 5
    stop_pct: float = 5.0
    target_pct: float = 8.0
    round_trip_cost_pct: float = 0.5
    execution_costs: ExecutionCostConfig | None = None

    def __post_init__(self):
        values = (
            self.starting_capital,
            self.allocation_pct,
            self.stop_pct,
            self.target_pct,
            self.round_trip_cost_pct,
        )

        if any(
            isinstance(v, bool) or not isfinite(v)
            for v in values
        ):
            raise ValueError("Invalid numeric configuration")

        if self.starting_capital <= 0:
            raise ValueError("Invalid starting capital")

        if not 0 < self.allocation_pct <= 100:
            raise ValueError("Invalid allocation")

        if not 0 < self.stop_pct < 100:
            raise ValueError("Invalid stop")

        if self.target_pct <= 0:
            raise ValueError("Invalid target")

        if not 0 <= self.round_trip_cost_pct < 100:
            raise ValueError("Invalid transaction cost")

        if self.execution_costs is not None:
            if not isinstance(
                self.execution_costs, ExecutionCostConfig
            ):
                raise TypeError("Expected ExecutionCostConfig")

            if self.round_trip_cost_pct != 0:
                raise ValueError(
                    "Explicit execution costs require "
                    "round_trip_cost_pct=0"
                )

        for value in (
            self.max_positions,
            self.hold_sessions,
        ):
            if (
                not isinstance(value, int)
                or isinstance(value, bool)
                or value < 1
            ):
                raise ValueError("Invalid integer configuration")


@dataclass(frozen=True)
class Candidate:
    symbol: str
    signal_date: str
    rank: int

    def __post_init__(self):
        if (
            not isinstance(self.symbol, str)
            or not self.symbol
            or self.symbol.strip() != self.symbol
        ):
            raise ValueError("Invalid symbol")

        date.fromisoformat(self.signal_date)

        if (
            not isinstance(self.rank, int)
            or isinstance(self.rank, bool)
            or self.rank < 1
        ):
            raise ValueError("Invalid candidate rank")


def run_portfolio(
    sessions,
    candidates,
    bars,
    config=None,
    *,
    corporate_actions=(),
    price_basis=None,
    capital_limits=None,
    candidate_sectors=None,
    approved_candidates=None,
    correlation_config=None,
    correlation_sessions=None,
    correlation_adjusted_closes=None,
    correlation_price_basis=None,
    volatility_config=None,
    volatility_sessions=None,
    volatility_adjusted_closes=None,
    volatility_price_basis=None,
    covariance_config=None,
    covariance_sessions=None,
    covariance_adjusted_closes=None,
    covariance_price_basis=None,
    optimization_config=None,
    optimization_evidence=None,
    optimization_fixture_mode=False,
    multi_strategy_config=None,
    candidate_strategies=None,
    strategy_budget_evidence=None,
    multi_strategy_fixture_mode=False,
    fixed_evaluation_boundary=False,
    boundary_fixture_mode=False,
):
    """Execute a research portfolio chronologically.

    sessions: ordered, unique ISO exchange-session dates.
    candidates: iterable of Candidate objects.
    bars: mapping (symbol, session_date) -> Bar.

    Legacy costs use half the configured round-trip
    percentage applied to original entry notional.

    Explicit execution costs use modeled fill prices,
    commissions and fee-inclusive whole-share sizing.

    Stop and target triggers retain the market-open
    reference basis, adjusted for verified stock splits.
    Modeled execution slippage affects cash accounting,
    not the underlying trigger reference.

    Profit-target exits use a sell-limit price floor.
    Explicit execution costs replace legacy charges.

    New entries precede all exits within each session.
    Allocation uses previous closing equity.
    Missing entry bars cause explicit candidate rejection.
    Missing active-position bars block the entire window.
    """

    if (
        type(fixed_evaluation_boundary) is not bool
        or type(boundary_fixture_mode) is not bool
    ):
        raise ValueError("Boundary flags must be boolean")

    if fixed_evaluation_boundary and not boundary_fixture_mode:
        raise PermissionError(
            "Synthetic boundary fixture mode required"
        )

    if boundary_fixture_mode and not fixed_evaluation_boundary:
        raise ValueError(
            "Boundary fixture mode requires fixed boundary"
        )

    if config is None:
        config = PortfolioConfig()

    if not isinstance(config, PortfolioConfig):
        raise TypeError("Expected PortfolioConfig")

    from app.research_portfolio_correlation import (
        CorrelationConfig,
        assess_portfolio_correlation,
    )

    correlation_mode = correlation_config is not None
    correlation_decisions = []

    from app.research_volatility_targeting import (
        VolatilityTargetConfig,
        assess_volatility_target,
    )

    from datetime import date as volatility_date
    from collections.abc import Mapping as VolatilityMapping

    volatility_mode = volatility_config is not None
    volatility_decisions = []

    if volatility_mode:

        if not isinstance(
            volatility_config, VolatilityTargetConfig
        ):
            raise TypeError("Invalid volatility configuration")

        if capital_limits is None:
            raise ValueError(
                "Volatility targeting requires capital protection"
            )

        if (
            volatility_sessions is None
            or volatility_adjusted_closes is None
        ):
            raise ValueError("Missing volatility evidence")

        if volatility_price_basis != "POINT_IN_TIME_ADJUSTED_CLOSE":
            raise ValueError("Invalid volatility price basis")

        volatility_sessions = tuple(volatility_sessions)

        if not volatility_sessions:
            raise ValueError("Empty volatility calendar")

        for value in volatility_sessions:

            if (
                not isinstance(value, str)
                or volatility_date.fromisoformat(value).isoformat()
                != value
            ):
                raise ValueError("Invalid volatility session")

        if volatility_sessions != tuple(
            sorted(set(volatility_sessions))
        ):
            raise ValueError("Invalid volatility calendar")

        if not isinstance(
            volatility_adjusted_closes, VolatilityMapping
        ):
            raise TypeError("Invalid volatility price evidence")

        volatility_adjusted_closes = {
            symbol: dict(history)
            if isinstance(history, VolatilityMapping)
            else history
            for symbol, history
            in volatility_adjusted_closes.items()
        }

    elif any(
        value is not None
        for value in (
            volatility_sessions,
            volatility_adjusted_closes,
            volatility_price_basis,
        )
    ):
        raise ValueError("Missing volatility configuration")

    if correlation_mode:

        if not isinstance(
            correlation_config, CorrelationConfig
        ):
            raise TypeError("Expected CorrelationConfig")

        if capital_limits is None:
            raise ValueError(
                "Correlation protection requires capital protection"
            )

        if (
            correlation_sessions is None
            or correlation_adjusted_closes is None
        ):
            raise ValueError("Correlation evidence required")

        if (
            correlation_price_basis
            != "POINT_IN_TIME_ADJUSTED_CLOSE"
        ):
            raise ValueError("Unsupported correlation price basis")

        correlation_sessions = tuple(correlation_sessions)

        if (
            not correlation_sessions
            or correlation_sessions
            != tuple(sorted(set(correlation_sessions)))
        ):
            raise ValueError("Invalid correlation calendar")

        for day in correlation_sessions:
            if date.fromisoformat(day).isoformat() != day:
                raise ValueError("Invalid correlation session")

        correlation_adjusted_closes = {
            symbol: dict(history)
            for symbol, history
            in correlation_adjusted_closes.items()
        }

    elif any(
        value is not None
        for value in (
            correlation_sessions,
            correlation_adjusted_closes,
            correlation_price_basis,
        )
    ):
        raise ValueError("Correlation configuration required")

    from app.research_portfolio_covariance import (
        PortfolioCovarianceConfig,
        assess_portfolio_covariance,
    )
    from math import fsum, sqrt

    from collections.abc import Mapping as OptimizationMapping
    from copy import deepcopy
    from app.research_portfolio_optimizer import (
        PortfolioOptimizationConfig,
        _validate_covariance as validate_optimization_covariance,
        _metrics as optimization_metrics,
    )
    from app.research_optimization_execution import (
        plan_optimized_allocation,
    )


    from collections.abc import Mapping
    from datetime import date as strategy_date
    from copy import deepcopy as strategy_copy

    from app.research_multi_strategy_allocation import (
        MultiStrategyAllocationConfig,
        StrategyCandidate,
        allocate_multi_strategy_capital,
    )

    multi_strategy_mode = multi_strategy_config is not None

    multi_strategy_decisions = []

    strategy_inputs = (
        candidate_strategies,
        strategy_budget_evidence,
    )

    if not multi_strategy_mode:
        if (
            any(value is not None for value in strategy_inputs)
            or multi_strategy_fixture_mode is not False
        ):
            raise ValueError(
                "Multi-strategy configuration required"
            )

    if multi_strategy_mode:

        if multi_strategy_fixture_mode is not True:
            raise PermissionError(
                "Multi-strategy execution requires synthetic fixtures"
            )

        if capital_limits is None:
            raise ValueError(
                "Multi-strategy allocation requires capital protection"
            )

        if not isinstance(
            multi_strategy_config,
            MultiStrategyAllocationConfig,
        ):
            raise ValueError(
                "Invalid multi-strategy configuration"
            )

        if not isinstance(candidate_strategies, Mapping):
            raise ValueError("Candidate strategy ownership required")

        if (
            not isinstance(strategy_budget_evidence, Mapping)
            or not strategy_budget_evidence
        ):
            raise ValueError("Strategy budget evidence required")

        candidate_strategies = dict(candidate_strategies)

        strategy_budget_evidence = strategy_copy(
            dict(strategy_budget_evidence)
        )

        for identity, owner in candidate_strategies.items():

            if (
                not isinstance(identity, tuple)
                or len(identity) != 2
                or not isinstance(owner, str)
                or not owner
                or owner.strip() != owner
            ):
                raise ValueError("Invalid candidate strategy ownership")

        for day, budgets in strategy_budget_evidence.items():

            if (
                not isinstance(day, str)
                or strategy_date.fromisoformat(day).isoformat() != day
            ):
                raise ValueError("Invalid strategy evidence date")

            if not isinstance(budgets, Mapping):
                raise ValueError("Invalid strategy budget snapshot")

            strategy_budget_evidence[day] = dict(budgets)

            # Validate every supplied budget snapshot without
            # making any candidate allocation.
            allocate_multi_strategy_capital(
                candidates=[],
                strategy_budgets=budgets,
                existing_positions={},
                available_cash=1.0,
                decision_date=day,
                budget_as_of=day,
                config=multi_strategy_config,
                fixture_mode=True,
            )


    optimization_mode = optimization_config is not None
    optimization_decisions = []

    if type(optimization_fixture_mode) is not bool:
        raise ValueError("Invalid optimization fixture flag")

    if optimization_mode:

        if optimization_fixture_mode is not True:
            raise PermissionError(
                "Optimization requires synthetic fixtures"
            )

        if not isinstance(
            optimization_config,
            PortfolioOptimizationConfig,
        ):
            raise TypeError(
                "Invalid optimization configuration"
            )

        if capital_limits is None:
            raise ValueError(
                "Optimization requires capital protection"
            )

        if not isinstance(
            optimization_evidence,
            OptimizationMapping,
        ):
            raise ValueError(
                "Dated optimization evidence required"
            )

        optimization_evidence = deepcopy(
            dict(optimization_evidence)
        )

        for evidence_day, evidence in (
            optimization_evidence.items()
        ):

            if (
                not isinstance(evidence_day, str)
                or date.fromisoformat(
                    evidence_day
                ).isoformat() != evidence_day
            ):
                raise ValueError(
                    "Invalid optimization evidence date"
                )

            if not isinstance(
                evidence, OptimizationMapping
            ):
                raise ValueError(
                    "Invalid optimization evidence snapshot"
                )

            if set(evidence) != {
                "expected_returns",
                "covariance",
            }:
                raise ValueError(
                    "Invalid optimization evidence fields"
                )

    elif (
        optimization_evidence is not None
        or optimization_fixture_mode
    ):
        raise ValueError(
            "Missing optimization configuration"
        )

    covariance_mode = covariance_config is not None
    covariance_decisions = []

    if covariance_mode:

        if not isinstance(
            covariance_config, PortfolioCovarianceConfig
        ):
            raise TypeError("Invalid covariance configuration")

        if capital_limits is None:
            raise ValueError(
                "Covariance protection requires capital protection"
            )

        if (
            covariance_sessions is None
            or covariance_adjusted_closes is None
        ):
            raise ValueError("Missing covariance evidence")

        if (
            covariance_price_basis
            != "POINT_IN_TIME_ADJUSTED_CLOSE"
        ):
            raise ValueError("Invalid covariance price basis")

        covariance_sessions = tuple(covariance_sessions)

        if not covariance_sessions:
            raise ValueError("Empty covariance calendar")

        for day in covariance_sessions:
            if (
                not isinstance(day, str)
                or date.fromisoformat(day).isoformat() != day
            ):
                raise ValueError("Invalid covariance session")

        if covariance_sessions != tuple(
            sorted(set(covariance_sessions))
        ):
            raise ValueError("Invalid covariance calendar")

        if not isinstance(
            covariance_adjusted_closes, VolatilityMapping
        ):
            raise TypeError("Invalid covariance evidence")

        covariance_adjusted_closes = {
            symbol: dict(history)
            if isinstance(history, VolatilityMapping)
            else history
            for symbol, history
            in covariance_adjusted_closes.items()
        }

    elif any(
        value is not None
        for value in (
            covariance_sessions,
            covariance_adjusted_closes,
            covariance_price_basis,
        )
    ):
        raise ValueError("Missing covariance configuration")

    protected_mode = capital_limits is not None

    if protected_mode:
        if not isinstance(
            capital_limits, CapitalProtectionLimits
        ):
            raise TypeError("Explicit capital limits required")

        if candidate_sectors is None:
            raise ValueError("Sector classifications required")

        if approved_candidates is None:
            raise ValueError("Explicit candidate approvals required")

        candidate_sectors = dict(candidate_sectors)
        approved_candidates = dict(approved_candidates)

        if any(
            type(value) is not bool
            for value in approved_candidates.values()
        ):
            raise ValueError("Approval must be explicit boolean")

        for symbol, sector in candidate_sectors.items():
            CapitalPosition(
                symbol=symbol,
                sector=sector,
                market_value=1,
                remaining_stop_risk=0,
            )

    elif (
        candidate_sectors is not None
        or approved_candidates is not None
    ):
        raise ValueError("Capital limits required")

    sessions = tuple(sessions)
    candidates = tuple(candidates)

    if covariance_mode:

        covariance_calendar = set(covariance_sessions)

        if any(
            candidate.signal_date not in covariance_calendar
            for candidate in candidates
        ):
            raise ValueError(
                "Signal date missing from covariance calendar"
            )

    if volatility_mode:

        volatility_calendar = set(volatility_sessions)

        if any(
            candidate.signal_date not in volatility_calendar
            for candidate in candidates
        ):
            raise ValueError(
                "Signal date missing from volatility calendar"
            )

    if correlation_mode:

        correlation_calendar = set(correlation_sessions)

        for candidate in candidates:
            if candidate.signal_date not in correlation_calendar:
                raise ValueError(
                    "Signal date outside correlation calendar"
                )

    if not sessions:
        raise ValueError("Empty exchange calendar")

    for session in sessions:
        if date.fromisoformat(session).isoformat() != session:
            raise ValueError("Noncanonical session date")

    if sessions != tuple(sorted(set(sessions))):
        raise ValueError("Calendar must be sorted and unique")

    session_index = {
        session: i
        for i, session in enumerate(sessions)
    }

    corporate_actions = tuple(corporate_actions)
    action_schedule = {}
    action_ids = set()
    action_slots = set()

    if corporate_actions and price_basis != "AS_TRADED_UNADJUSTED":
        raise ValueError(
            "Corporate actions require verified as-traded prices"
        )

    for action in corporate_actions:
        if not isinstance(action, CorporateAction):
            raise TypeError("Expected CorporateAction")

        if action.event_id in action_ids:
            raise ValueError("Duplicate corporate action identity")

        if action.effective_date not in session_index:
            raise ValueError(
                "Corporate action outside execution calendar"
            )

        slot = (action.symbol, action.effective_date)

        if slot in action_slots:
            raise UnsupportedCorporateAction(
                "Simultaneous actions require verified ordering"
            )

        action_ids.add(action.event_id)
        action_slots.add(slot)

        action_schedule.setdefault(
            action.effective_date, []
        ).append(action)

    ledger = ActionLedger()
    action_records = []
    payment_records = []

    scheduled = {}
    terminal_candidates = []
    identities = set()
    ranks = set()

    for candidate in candidates:
        if not isinstance(candidate, Candidate):
            raise TypeError("Expected Candidate")

        if candidate.signal_date not in session_index:
            raise ValueError("Signal outside exchange calendar")

        identity = (
            candidate.symbol,
            candidate.signal_date,
        )

        rank_identity = (
            candidate.signal_date,
            candidate.rank,
        )

        if identity in identities:
            raise ValueError("Duplicate candidate identity")

        if rank_identity in ranks:
            raise ValueError("Duplicate daily candidate rank")

        identities.add(identity)
        ranks.add(rank_identity)

        entry_index = (
            session_index[candidate.signal_date] + 1
        )

        if entry_index >= len(sessions):

            if fixed_evaluation_boundary:
                terminal_candidates.append((
                    candidate,
                    None,
                    "SIGNAL_NO_ENTRY_WITHIN_EVALUATION_WINDOW",
                ))
                continue

            raise ValueError("Calendar lacks next entry session")

        if (
            fixed_evaluation_boundary
            and entry_index == len(sessions) - 1
        ):
            terminal_candidates.append((
                candidate,
                sessions[entry_index],
                "FINAL_SESSION_ENTRY_PROHIBITED",
            ))
            continue

        scheduled.setdefault(
            sessions[entry_index], []
        ).append(candidate)

    cash = float(config.starting_capital)
    previous_equity = cash
    cost_rate = config.round_trip_cost_pct / 200.0
    execution_costs = config.execution_costs
    explicit_cost_mode = execution_costs is not None

    entry_fills = {}
    capital_decisions = []

    def decimal(value):
        return Decimal(str(value))

    def stop_reference(reference):
        return decimal(reference) * (
            Decimal("1") - decimal(config.stop_pct) / 100
        )

    def remaining_risk(position, opening_price):
        quantity = position["shares"]
        market_value = decimal(opening_price) * quantity

        # Use opening information only.
        # If already below the stop, model an opening exit.
        exit_reference = min(
            decimal(opening_price),
            stop_reference(position["reference_price"]),
        )

        if explicit_cost_mode:
            expected_exit = calculate_fill(
                "SELL",
                exit_reference,
                quantity,
                execution_costs,
            ).cash_flow
        else:
            expected_exit = (
                exit_reference * quantity
                - decimal(position["notional"])
                * decimal(cost_rate)
            )

        return max(
            Decimal("0"),
            market_value - expected_exit,
        )

    def assess_entry(candidate, session, reference_price,
                     allocation, current_bars):

        sector = candidate_sectors.get(candidate.symbol)

        if sector is None:
            return None, "SECTOR_CLASSIFICATION_UNAVAILABLE"

        if approved_candidates.get(
            (candidate.symbol, candidate.signal_date)
        ) is not True:
            return None, "CANDIDATE_NOT_APPROVED"

        positions = []

        for symbol, position in active.items():
            opening = decimal(current_bars[symbol].open)
            value = opening * position["shares"]

            risk = remaining_risk(position, opening)

            # Existing sizing contract cannot represent
            # stop risk exceeding the full market value.
            # Fail closed rather than truncate the risk.
            if risk > value:
                return None, "EXISTING_EXIT_FUNDING_RISK"

            positions.append(CapitalPosition(
                symbol=symbol,
                sector=candidate_sectors[symbol],
                market_value=value,
                remaining_stop_risk=risk,
            ))

        # Unpaid dividends are excluded from the conservative
        # risk denominator and never become spendable cash.
        account_cash = decimal(cash)

        account_equity = account_cash + sum(
            (p.market_value for p in positions),
            Decimal("0"),
        )

        if account_equity <= 0:
            return None, "INVALID_RISK_CAPITAL"

        reference = decimal(reference_price)
        stop = stop_reference(reference)

        if explicit_cost_mode:
            # One-share fees conservatively bound average
            # per-share fees for every larger order.
            buy = calculate_fill(
                "BUY", reference, 1, execution_costs
            )
            sell = calculate_fill(
                "SELL", stop, 1, execution_costs
            )

            entry_cost_estimate = buy.total_execution_cost
            exit_cost_estimate = sell.total_execution_cost

        else:
            entry_cost_estimate = (
                reference * decimal(cost_rate)
            )
            exit_cost_estimate = entry_cost_estimate

        requested_pct = min(
            decimal(config.allocation_pct),
            decimal(allocation) / account_equity * 100,
        )

        assessment = assess_portfolio_capital(
            cash=account_cash,
            equity=account_equity,
            positions=positions,
            candidates=[CapitalCandidate(
                symbol=candidate.symbol,
                sector=sector,
                rank=candidate.rank,
                entry=reference,
                stop=stop,
                requested_allocation_pct=requested_pct,
                approved=True,
                entry_cost_per_share=entry_cost_estimate,
                exit_cost_per_share=exit_cost_estimate,
            )],
            limits=capital_limits,
        )

        decision = assessment["decisions"][0]

        capital_decisions.append({
            "symbol": candidate.symbol,
            "signal_date": candidate.signal_date,
            "entry_date": session,
            "rank": candidate.rank,
            "status": decision["status"],
            "reason": decision["reason"],
            "shares": decision["shares"],
            "risk_equity": float(account_equity),
            "reserved_cash": float(decision["reserved_cash"]),
            "modeled_stop_risk": float(
                decision["modeled_stop_risk"]
            ),
            "portfolio_stop_risk": float(
                assessment["portfolio_stop_risk"]
            ),
            "execution_authorized": False,
        })

        if decision["shares"] < 1:
            return None, decision["reason"]

        return decision, None

    active = {}
    completed = []
    rejected = []
    equity_curve = []
    blockers = []
    processed = 0

    def read_bar(symbol, session):
        bar = bars.get((symbol, session))

        if bar is None:
            return None

        if not isinstance(bar, Bar):
            raise ValueError("Invalid bar object")

        if str(bar.date) != session:
            raise ValueError("Bar date mismatch")

        validate_bar(bar)
        return bar

    def reject(candidate, session, reason):
        rejected.append({
            "symbol": candidate.symbol,
            "signal_date": candidate.signal_date,
            "entry_date": session,
            "rank": candidate.rank,
            "reason": reason,
        })

    def result(status):
        complete = status == "COMPLETE"

        return {
            "status": status,
            "completed": completed,
            "rejected": rejected,
            "equity_curve": equity_curve,
            "blockers": blockers,
            "selected_candidates": len(candidates),
            "processed_candidates": processed,
            "unprocessed_candidates": (
                len(candidates) - processed
            ),
            "open_positions": {
                symbol: dict(position)
                for symbol, position in active.items()
            },
            "cash_at_stop": cash,
            "ending_cash": cash if complete else None,
            "final_equity": (
                previous_equity if complete else None
            ),
            "net_profit": (
                previous_equity - config.starting_capital
                if complete else None
            ),
            "economic_acceptance": False,
            **({
                "fixed_evaluation_boundary": True,
                "boundary_scope": "SYNTHETIC_FIXTURE_ONLY",
                "final_session": sessions[-1],
                "forced_exit_count": sum(
                    trade["outcome"] == "FORCED_FINAL_EXIT"
                    for trade in completed
                ),
                "forced_exit_trades": [
                    {
                        "symbol": trade["symbol"],
                        "entry_date": trade["entry_date"],
                        "exit_date": trade["exit_date"],
                        "exit_price": trade["exit_price"],
                        "outcome": trade["outcome"],
                    }
                    for trade in completed
                    if trade["outcome"] == "FORCED_FINAL_EXIT"
                ],
                "execution_authorized": False,
                "production_authorized": False,
                "paper_trading_authorized": False,
                "live_trading_authorized": False,
            } if fixed_evaluation_boundary else {}),
            **({
                "capital_protection_enabled": True,
                "capital_protection_decisions": capital_decisions,
                "production_authorized": False,
                "paper_trading_authorized": False,
                "live_trading_authorized": False,
            } if protected_mode else {}),
            **({
                "correlation_protection_enabled": True,
                "correlation_decisions": correlation_decisions,
            } if correlation_mode else {}),
            **({
                "volatility_targeting_enabled": True,
                "volatility_decisions": volatility_decisions,
            } if volatility_mode else {}),
            **({
                "covariance_protection_enabled": True,
                "covariance_decisions": covariance_decisions,
            } if covariance_mode else {}),
            **({
                "portfolio_optimization_enabled": True,
                "optimization_decisions":
                    optimization_decisions,
                "optimization_evidence_scope":
                    "SYNTHETIC_FIXTURE_ONLY",
                "historical_data_certified": False,
                "execution_authorized": False,
            } if optimization_mode else {}),
            **({
                "multi_strategy_allocation_enabled": True,
                "multi_strategy_decisions": multi_strategy_decisions,
                "multi_strategy_evidence_scope": "SYNTHETIC_FIXTURE_ONLY",
                "historical_data_certified": False,
                "execution_authorized": False,
            } if multi_strategy_mode else {}),
            "execution_cost_mode": (
                "EXPLICIT_EXECUTION_COSTS"
                if explicit_cost_mode
                else "LEGACY_PERCENTAGE"
            ),
            "corporate_action_records": action_records,
            "dividend_payment_records": payment_records,
            "dividend_cash_received": float(
                ledger.dividend_cash_received
            ),
            "dividend_receivable": float(
                receivable_value(ledger)
            ),
            "unpaid_dividends": [
                {
                    "event_id": item.event_id,
                    "symbol": item.symbol,
                    "payment_date": item.payment_date,
                    "amount": float(item.amount),
                }
                for item in ledger.receivables
            ],
            "corporate_action_price_basis": price_basis,
        }

    for index, session in enumerate(sessions):

        # Validate current-session data for existing positions
        # before changing the portfolio state.

        current_bars = {}

        for symbol in sorted(active):
            try:
                bar = read_bar(symbol, session)
            except (ValueError, TypeError) as exc:
                blockers.append({
                    "symbol": symbol,
                    "date": session,
                    "reason": "INVALID_ACTIVE_POSITION_BAR",
                    "detail": str(exc),
                })
                return result("BLOCKED_DATA_GAP")

            if bar is None:
                blockers.append({
                    "symbol": symbol,
                    "date": session,
                    "reason": "ACTIVE_POSITION_BAR_UNAVAILABLE",
                })
                return result("BLOCKED_DATA_GAP")

            current_bars[symbol] = bar

        # Effective actions precede new entries.
        # Stage changes so unsupported events do not partially
        # mutate the portfolio for the current session.

        staged_ledger = ledger
        staged_active = {
            symbol: dict(position)
            for symbol, position in active.items()
        }
        staged_records = []

        for action in sorted(
            action_schedule.get(session, []),
            key=lambda item: (item.symbol, item.event_id),
        ):
            position = staged_active.get(action.symbol)
            basis = None

            if position is not None:
                reference = Decimal(
                    str(position["reference_price"])
                )

                basis = PositionBasis(
                    symbol=action.symbol,
                    shares=position["shares"],
                    reference_price=reference,
                    stop_price=reference * (
                        Decimal("1")
                        - Decimal(str(config.stop_pct)) / 100
                    ),
                    target_price=reference * (
                        Decimal("1")
                        + Decimal(str(config.target_pct)) / 100
                    ),
                    original_notional=Decimal(
                        str(position["notional"])
                    ),
                )

            try:
                staged_ledger, updated = apply_effective_action(
                    staged_ledger,
                    action,
                    basis,
                    session,
                )

            except UnsupportedCorporateAction as exc:
                blockers.append({
                    "symbol": action.symbol,
                    "date": session,
                    "reason": "UNSUPPORTED_CORPORATE_ACTION",
                    "detail": str(exc),
                })

                return result("BLOCKED_CORPORATE_ACTION")

            if position is not None:
                position["shares"] = updated.shares
                position["reference_price"] = float(
                    updated.reference_price
                )

            staged_records.append({
                "event_id": action.event_id,
                "symbol": action.symbol,
                "date": session,
                "kind": action.kind,
                "prior_shares": (
                    basis.shares if basis is not None else 0
                ),
                "updated_shares": (
                    updated.shares if updated is not None else 0
                ),
                "receivable_after_event": float(
                    receivable_value(staged_ledger)
                ),
            })

        ledger = staged_ledger
        active = staged_active
        action_records.extend(staged_records)

        allocation = (
            previous_equity
            * config.allocation_pct / 100.0
        )

        daily_candidates = sorted(
            scheduled.get(session, []),
            key=lambda c: (c.rank, c.symbol),
        )

        if (
            fixed_evaluation_boundary
            and index == len(sessions) - 1
        ):

            for item, attempted_entry, reason in sorted(
                terminal_candidates,
                key=lambda row: (
                    row[0].signal_date,
                    row[0].rank,
                    row[0].symbol,
                ),
            ):
                processed += 1
                reject(item, attempted_entry, reason)

        optimization_share_limits = {}
        optimization_snapshot = None
        optimization_record = None

        if optimization_mode and daily_candidates:

            eligible = {}

            for item in daily_candidates:

                if item.symbol in active:
                    continue

                if approved_candidates.get(
                    (item.symbol, item.signal_date)
                ) is not True:
                    continue

                if item.symbol not in candidate_sectors:
                    continue

                try:
                    item_bar = read_bar(
                        item.symbol, session
                    )
                except (ValueError, TypeError):
                    continue

                if item_bar is None:
                    continue

                if item.symbol not in eligible:
                    eligible[item.symbol] = (
                        item,
                        item_bar,
                    )

            if eligible:

                cutoff = min(
                    item.signal_date
                    for item, item_bar
                    in eligible.values()
                )

                available_dates = sorted(
                    day
                    for day in optimization_evidence
                    if day <= cutoff
                )

                optimization_record = {
                    "entry_date": session,
                    "signal_cutoff": cutoff,
                    "evidence_date": None,
                    "candidate_symbols":
                        sorted(eligible),
                    "existing_symbols":
                        sorted(active),
                    "status": "MISSING_POINT_IN_TIME_EVIDENCE",
                    "plan": None,
                    "final_validations": [],
                    "execution_authorized": False,
                }

                optimization_decisions.append(
                    optimization_record
                )

                if available_dates:

                    evidence_date = available_dates[-1]

                    evidence = optimization_evidence[
                        evidence_date
                    ]

                    optimization_record[
                        "evidence_date"
                    ] = evidence_date

                    universe = sorted(
                        set(active) | set(eligible)
                    )

                    try:

                        returns = {
                            name: evidence[
                                "expected_returns"
                            ][name]
                            for name in universe
                        }

                        covariance = {
                            left: {
                                right: evidence[
                                    "covariance"
                                ][left][right]
                                for right in universe
                            }
                            for left in universe
                        }

                        sectors = {
                            name: candidate_sectors[name]
                            for name in universe
                        }

                        marks = {
                            name: float(
                                current_bars[name].open
                            )
                            if name in active
                            else float(
                                eligible[name][1].open
                            )
                            for name in universe
                        }

                        # Existing holdings are included
                        # in risk accounting but cannot
                        # receive additional purchases.

                        plan = plan_optimized_allocation(
                            expected_returns=returns,
                            covariance=covariance,
                            sectors=sectors,
                            prices=marks,
                            existing_shares={
                                name: position["shares"]
                                for name, position
                                in active.items()
                            },
                            available_cash=cash,
                            approved_candidates={
                                name: name in eligible
                                for name in universe
                            },
                            config=optimization_config,
                            fixture_mode=True,
                        )

                        optimization_record[
                            "plan"
                        ] = plan

                        optimization_record[
                            "status"
                        ] = plan["status"]

                        if plan["allocation_validated"]:

                            optimization_share_limits = {
                                item["symbol"]:
                                    item["shares"]
                                for item in plan[
                                    "purchases"
                                ]
                            }

                            optimization_snapshot = {
                                "symbols": universe,
                                "returns": [
                                    float(returns[name])
                                    for name in universe
                                ],
                                "matrix":
                                    validate_optimization_covariance(
                                        universe,
                                        covariance,
                                    ),
                                "sectors": sectors,
                                "marks": marks,
                                "targets": plan[
                                    "optimizer_result"
                                ]["weights"],
                            }

                    except (
                        ValueError,
                        TypeError,
                        KeyError,
                        OverflowError,
                        ArithmeticError,
                    ) as exc:

                        optimization_record[
                            "status"
                        ] = "INVALID_OPTIMIZATION_EVIDENCE"

                        optimization_record[
                            "detail"
                        ] = str(exc)

        # Entries are processed before any exit proceeds
        # become available.


        strategy_plan = None
        strategy_snapshot = None
        strategy_ceilings = {}

        if multi_strategy_mode and daily_candidates:

            cutoff = min(
                item.signal_date
                for item in daily_candidates
            )

            eligible_days = [
                day
                for day in strategy_budget_evidence
                if day <= cutoff
            ]

            strategy_plan = {
                "entry_date": session,
                "signal_cutoff": cutoff,
                "budget_as_of": None,
                "allocation": None,
                "final_validations": [],
                "reason": None,
                "execution_authorized": False,
            }

            multi_strategy_decisions.append(strategy_plan)

            if not eligible_days:

                strategy_plan["reason"] = (
                    "STRATEGY_BUDGET_EVIDENCE_UNAVAILABLE"
                )

            else:

                budget_day = max(eligible_days)

                strategy_snapshot = strategy_budget_evidence[
                    budget_day
                ]

                strategy_plan["budget_as_of"] = budget_day

                try:

                    marked_positions = {
                        name: {
                            "strategy": position["strategy"],
                            "market_value": (
                                position["shares"]
                                * float(current_bars[name].open)
                            ),
                        }
                        for name, position in active.items()
                    }

                    strategy_candidates = []

                    for item in daily_candidates:

                        identity = (
                            item.symbol,
                            item.signal_date,
                        )

                        if (
                            item.symbol in active
                            or approved_candidates.get(identity)
                                is not True
                            or identity not in candidate_strategies
                        ):
                            continue

                        try:
                            entry_bar = read_bar(
                                item.symbol, session
                            )
                        except (ValueError, TypeError):
                            continue

                        if entry_bar is None:
                            continue

                        if allocation <= 0:
                            continue

                        strategy_candidates.append(
                            StrategyCandidate(
                                symbol=item.symbol,
                                strategy=candidate_strategies[
                                    identity
                                ],
                                signal_date=item.signal_date,
                                rank=item.rank,
                                requested_allocation=allocation,
                                approved=True,
                            )
                        )

                    allocation_plan = (
                        allocate_multi_strategy_capital(
                            candidates=strategy_candidates,
                            strategy_budgets=strategy_snapshot,
                            existing_positions=marked_positions,
                            available_cash=cash,
                            decision_date=cutoff,
                            budget_as_of=budget_day,
                            config=multi_strategy_config,
                            fixture_mode=True,
                        )
                    )

                    strategy_plan["allocation"] = allocation_plan

                    strategy_plan["reason"] = (
                        allocation_plan["status"]
                    )

                    if allocation_plan["allocation_validated"]:

                        strategy_ceilings = {
                            (
                                item["symbol"],
                                item["signal_date"],
                            ): item["allocation_ceiling"]
                            for item in allocation_plan[
                                "proposals"
                            ]
                        }

                except (
                    ValueError,
                    TypeError,
                    KeyError,
                    ArithmeticError,
                ) as exc:

                    strategy_plan["reason"] = (
                        "INVALID_STRATEGY_ALLOCATION_EVIDENCE"
                    )

                    strategy_plan["detail"] = str(exc)


        for candidate in daily_candidates:
            processed += 1
            symbol = candidate.symbol

            if symbol in active:
                reject(
                    candidate,
                    session,
                    "DUPLICATE_OPEN_POSITION",
                )
                continue

            if len(active) >= config.max_positions:
                reject(
                    candidate,
                    session,
                    "POSITION_LIMIT",
                )
                continue

            try:
                bar = read_bar(symbol, session)
            except (ValueError, TypeError):
                reject(
                    candidate,
                    session,
                    "INVALID_ENTRY_BAR",
                )
                continue

            if bar is None:
                reject(
                    candidate,
                    session,
                    "ENTRY_BAR_UNAVAILABLE",
                )
                continue

            reference_price = float(bar.open)
            candidate_allocation = allocation
            budget = min(candidate_allocation, cash)
            capital_decision = None

            if protected_mode:
                capital_decision, reason = assess_entry(
                    candidate,
                    session,
                    reference_price,
                    allocation,
                    current_bars,
                )

                if capital_decision is None:
                    reject(candidate, session, reason)
                    continue

            if optimization_mode:

                proposed_shares = (
                    optimization_share_limits.get(
                        symbol, 0
                    )
                )

                if (
                    optimization_snapshot is None
                    or proposed_shares < 1
                ):

                    reject(
                        candidate,
                        session,
                        "OPTIMIZATION_ALLOCATION_UNAVAILABLE",
                    )

                    continue

                candidate_allocation = min(
                    candidate_allocation,
                    proposed_shares * reference_price,
                )

                budget = min(
                    candidate_allocation, cash
                )


            if multi_strategy_mode:

                strategy_identity = (
                    symbol,
                    candidate.signal_date,
                )

                if strategy_identity not in candidate_strategies:

                    reject(
                        candidate,
                        session,
                        "STRATEGY_OWNERSHIP_UNAVAILABLE",
                    )

                    continue

                strategy_ceiling = strategy_ceilings.get(
                    strategy_identity, 0.0
                )

                if strategy_ceiling <= 0:

                    reject(
                        candidate,
                        session,
                        "STRATEGY_ALLOCATION_UNAVAILABLE",
                    )

                    continue

                candidate_allocation = min(
                    candidate_allocation,
                    strategy_ceiling,
                )

                budget = min(
                    candidate_allocation, cash
                )


            if correlation_mode:

                assessment = assess_portfolio_correlation(
                    sessions=correlation_sessions,
                    adjusted_closes=correlation_adjusted_closes,
                    decision_date=candidate.signal_date,
                    candidate=symbol,
                    holdings=tuple(active),
                    price_basis=correlation_price_basis,
                    config=correlation_config,
                )

                correlation_decisions.append({
                    "symbol": symbol,
                    "signal_date": candidate.signal_date,
                    "entry_date": session,
                    "rank": candidate.rank,
                    "assessment": assessment,
                })

                if not assessment["correlation_gate_passed"]:

                    reject(
                        candidate,
                        session,
                        assessment["reason"],
                    )

                    continue

            if volatility_mode:

                assessment = assess_volatility_target(
                    sessions=volatility_sessions,
                    adjusted_closes=volatility_adjusted_closes,
                    decision_date=candidate.signal_date,
                    candidate=symbol,
                    requested_allocation=candidate_allocation,
                    price_basis=volatility_price_basis,
                    config=volatility_config,
                )

                volatility_decisions.append({
                    "symbol": candidate.symbol,
                    "signal_date": candidate.signal_date,
                    "entry_date": session,
                    "rank": candidate.rank,
                    "assessment": assessment,
                })

                if not assessment["volatility_gate_passed"]:

                    reject(
                        candidate,
                        session,
                        assessment["reason"],
                    )

                    continue

                candidate_allocation = min(
                    candidate_allocation,
                    assessment["adjusted_allocation"],
                )

                budget = min(candidate_allocation, cash)


            covariance_record = None

            if covariance_mode:

                covariance_holdings = {
                    name: float(current_bars[name].open)
                    * position["shares"]
                    for name, position in active.items()
                }

                covariance_equity = cash + fsum(
                    covariance_holdings.values()
                )

                covariance_requested = min(
                    candidate_allocation,
                    cash,
                    capital_decision["shares"] * reference_price,
                )

                assessment = assess_portfolio_covariance(
                    sessions=covariance_sessions,
                    adjusted_closes=covariance_adjusted_closes,
                    decision_date=candidate.signal_date,
                    holdings=covariance_holdings,
                    candidate=symbol,
                    requested_allocation=covariance_requested,
                    account_equity=covariance_equity,
                    price_basis=covariance_price_basis,
                    config=covariance_config,
                )

                covariance_record = {
                    "symbol": symbol,
                    "signal_date": candidate.signal_date,
                    "entry_date": session,
                    "rank": candidate.rank,
                    "assessment": assessment,
                    "final_validation": None,
                }

                covariance_decisions.append(covariance_record)

                if not assessment["covariance_gate_passed"]:
                    reject(candidate, session, assessment["reason"])
                    continue

                candidate_allocation = min(
                    candidate_allocation,
                    assessment["adjusted_allocation"],
                )

                budget = min(candidate_allocation, cash)

            if explicit_cost_mode:
                shares = affordable_shares(
                    reference_price,
                    cash,
                    candidate_allocation,
                    execution_costs,
                )

                if capital_decision is not None:
                    shares = min(
                        shares, capital_decision["shares"]
                    )

                if shares < 1:
                    reject(
                        candidate,
                        session,
                        "INSUFFICIENT_WHOLE_SHARE_CAPITAL",
                    )
                    continue

                fill = calculate_fill(
                    "BUY",
                    reference_price,
                    shares,
                    execution_costs,
                )

                entry_price = float(fill.execution_price)
                notional = float(fill.execution_notional)
                entry_cost = float(fill.commission)
                debit = float(-fill.cash_flow)

                extra_fields = {
                    "entry_reference_price": reference_price,
                    "entry_slippage_cost": float(
                        fill.slippage_cost
                    ),
                    "entry_commission": entry_cost,
                    "invested_cash": debit,
                }

            else:
                entry_price = reference_price

                unit_cost = entry_price * (1 + cost_rate)
                shares = floor(budget / unit_cost)

                if capital_decision is not None:
                    shares = min(
                        shares, capital_decision["shares"]
                    )

                if shares < 1:
                    reject(
                        candidate,
                        session,
                        "INSUFFICIENT_WHOLE_SHARE_CAPITAL",
                    )
                    continue

                notional = shares * entry_price
                entry_cost = notional * cost_rate
                debit = notional + entry_cost

                if debit > cash or debit > candidate_allocation:
                    shares -= 1
                    notional = shares * entry_price
                    entry_cost = notional * cost_rate
                    debit = notional + entry_cost

                extra_fields = {}

            if shares < 1:
                reject(
                    candidate,
                    session,
                    "INSUFFICIENT_WHOLE_SHARE_CAPITAL",
                )
                continue

            if debit > cash or debit > candidate_allocation:
                raise RuntimeError("Entry funding violation")

            if capital_decision is not None:
                if decimal(debit) > (
                    capital_decision["reserved_cash"]
                    + Decimal("0.0000001")
                ):
                    raise RuntimeError(
                        "Capital reservation exceeded"
                    )

                if explicit_cost_mode:
                    expected_stop_proceeds = calculate_fill(
                        "SELL",
                        stop_reference(reference_price),
                        shares,
                        execution_costs,
                    ).cash_flow
                else:
                    expected_stop_proceeds = (
                        stop_reference(reference_price) * shares
                        - decimal(notional) * decimal(cost_rate)
                    )

                actual_modeled_risk = (
                    decimal(debit) - expected_stop_proceeds
                )

                if actual_modeled_risk > (
                    capital_decision["modeled_stop_risk"]
                    + Decimal("0.0000001")
                ):
                    raise RuntimeError(
                        "Modeled risk reservation exceeded"
                    )

            if covariance_mode:

                candidate_value = shares * reference_price

                post_cash = cash - debit

                post_equity = (
                    post_cash
                    + fsum(covariance_holdings.values())
                    + candidate_value
                )

                final_validation = {
                    "shares": shares,
                    "candidate_market_value": candidate_value,
                    "cash_debit": debit,
                    "post_entry_cash": post_cash,
                    "post_entry_equity": post_equity,
                    "post_entry_annual_volatility": None,
                    "covariance_gate_passed": False,
                    "reason": None,
                    "execution_authorized": False,
                }

                covariance_record["final_validation"] = (
                    final_validation
                )

                if (
                    not isfinite(post_equity)
                    or post_equity <= 0
                    or post_cash < 0
                ):
                    final_validation["reason"] = (
                        "INVALID_POST_COST_RISK_CAPITAL"
                    )
                    reject(
                        candidate,
                        session,
                        final_validation["reason"],
                    )
                    continue

                covariance_assessment = (
                    covariance_record["assessment"]
                )

                matrix = covariance_assessment["covariance_matrix"]

                marked_values = {
                    name.strip().upper(): value
                    for name, value in covariance_holdings.items()
                }

                normalized_symbol = symbol.strip().upper()

                marked_values[normalized_symbol] = (
                    marked_values.get(normalized_symbol, 0.0)
                    + candidate_value
                )

                weights = {
                    name: marked_values.get(name, 0.0)
                    / post_equity
                    for name in covariance_assessment["symbols"]
                }

                final_variance = fsum(
                    weights[left]
                    * weights[right]
                    * matrix[left][right]
                    for left in weights
                    for right in weights
                )

                if (
                    not isfinite(final_variance)
                    or final_variance < -1e-12
                ):
                    final_validation["reason"] = (
                        "INVALID_POST_COST_VARIANCE"
                    )
                    reject(
                        candidate,
                        session,
                        final_validation["reason"],
                    )
                    continue

                final_variance = max(0.0, final_variance)

                target_variance = (
                    float(
                        covariance_config.target_annual_volatility
                    ) ** 2
                )

                current_variance = (
                    covariance_assessment[
                        "current_annual_volatility"
                    ] ** 2
                )

                within_target = (
                    final_variance <= target_variance + 1e-12
                )

                reduces_existing_risk = (
                    current_variance > target_variance
                    and final_variance < current_variance - 1e-12
                )

                final_validation.update({
                    "post_entry_annual_volatility":
                        sqrt(final_variance),
                    "current_annual_volatility":
                        sqrt(current_variance),
                    "target_annual_volatility":
                        float(
                            covariance_config.target_annual_volatility
                        ),
                    "post_entry_weights": weights,
                    "post_entry_cash_weight":
                        post_cash / post_equity,
                    "covariance_gate_passed":
                        within_target or reduces_existing_risk,
                })

                if not final_validation["covariance_gate_passed"]:
                    final_validation["reason"] = (
                        "POST_COST_PORTFOLIO_VOLATILITY_LIMIT"
                    )
                    reject(
                        candidate,
                        session,
                        final_validation["reason"],
                    )
                    continue

                final_validation["reason"] = (
                    "POST_COST_TARGET_SATISFIED"
                    if within_target
                    else "POST_COST_EXISTING_RISK_REDUCED"
                )

            if optimization_mode:

                snapshot = optimization_snapshot

                values = {
                    name: (
                        active[name]["shares"]
                        * snapshot["marks"][name]
                        if name in active
                        else 0.0
                    )
                    for name in snapshot["symbols"]
                }

                values[symbol] += (
                    shares * reference_price
                )

                remaining_cash = cash - debit

                equity = (
                    remaining_cash
                    + sum(values.values())
                )

                validation = {
                    "symbol": symbol,
                    "shares": shares,
                    "cash_debit": debit,
                    "post_entry_cash": remaining_cash,
                    "post_entry_equity": equity,
                    "optimization_gate_passed": False,
                    "execution_authorized": False,
                }

                optimization_record[
                    "final_validations"
                ].append(validation)

                if (
                    not isfinite(equity)
                    or equity <= 0
                    or remaining_cash < 0
                ):

                    validation["reason"] = (
                        "INVALID_OPTIMIZATION_POST_COST_EQUITY"
                    )

                    reject(
                        candidate,
                        session,
                        validation["reason"],
                    )

                    continue

                weights = {
                    name: value / equity
                    for name, value in values.items()
                }

                sector_weights = {}

                for name, weight in weights.items():

                    sector = snapshot[
                        "sectors"
                    ][name].upper()

                    sector_weights[sector] = (
                        sector_weights.get(
                            sector, 0.0
                        )
                        + weight
                    )

                _, variance, objective = (
                    optimization_metrics(
                        [
                            weights[name]
                            for name in snapshot[
                                "symbols"
                            ]
                        ],
                        snapshot["returns"],
                        snapshot["matrix"],
                        optimization_config.risk_aversion,
                    )
                )

                tolerance = 1e-10

                checks = {
                    "planned_share_ceiling": (
                        shares
                        <= optimization_share_limits[
                            symbol
                        ]
                    ),
                    "cash_reserve": (
                        remaining_cash / equity
                        >= optimization_config.minimum_cash_weight
                        - tolerance
                    ),
                    "position_limit": all(
                        weight
                        <= optimization_config.max_position_weight
                        + tolerance
                        for weight in weights.values()
                    ),
                    "sector_limit": all(
                        weight
                        <= optimization_config.max_sector_weight
                        + tolerance
                        for weight
                        in sector_weights.values()
                    ),
                    "position_count": (
                        sum(
                            value > 0
                            for value in values.values()
                        )
                        <= optimization_config.max_positions
                    ),
                    "portfolio_volatility": (
                        variance
                        <= optimization_config.target_annual_volatility ** 2
                        + tolerance
                    ),
                    "optimizer_targets": all(
                        weights[name]
                        <= snapshot["targets"][name]
                        + tolerance
                        for name in weights
                        if name not in
                        optimization_record[
                            "existing_symbols"
                        ]
                    ),
                    "allocation_reconciliation": (
                        abs(
                            sum(weights.values())
                            + remaining_cash / equity
                            - 1.0
                        ) <= tolerance
                    ),
                }

                validation.update({
                    "post_entry_weights": weights,
                    "post_entry_sector_weights":
                        sector_weights,
                    "post_entry_cash_weight":
                        remaining_cash / equity,
                    "post_entry_annual_volatility":
                        variance ** 0.5,
                    "post_entry_objective": objective,
                    "constraint_checks": checks,
                    "optimization_gate_passed":
                        all(checks.values()),
                })

                if not validation[
                    "optimization_gate_passed"
                ]:

                    validation["reason"] = (
                        "POST_COST_OPTIMIZATION_LIMIT"
                    )

                    reject(
                        candidate,
                        session,
                        validation["reason"],
                    )

                    continue

                validation["reason"] = (
                    "OPTIMIZATION_CONSTRAINTS_SATISFIED"
                )


            if multi_strategy_mode:

                strategy_owner = candidate_strategies[
                    (symbol, candidate.signal_date)
                ]

                strategy_values = {
                    name: (
                        position["strategy"],
                        position["shares"]
                        * float(current_bars[name].open),
                    )
                    for name, position in active.items()
                }

                strategy_values[symbol] = (
                    strategy_owner,
                    shares * reference_price,
                )

                strategy_post_cash = cash - debit

                strategy_post_exposure = sum(
                    value
                    for owner, value in strategy_values.values()
                )

                strategy_post_equity = (
                    strategy_post_cash
                    + strategy_post_exposure
                )

                strategy_validation = {
                    "symbol": symbol,
                    "strategy": strategy_owner,
                    "signal_date": candidate.signal_date,
                    "shares": shares,
                    "cash_debit": debit,
                    "allocation_ceiling": strategy_ceiling,
                    "post_entry_cash": strategy_post_cash,
                    "post_entry_equity": strategy_post_equity,
                    "strategy_gate_passed": False,
                    "execution_authorized": False,
                }

                strategy_plan["final_validations"].append(
                    strategy_validation
                )

                if (
                    not isfinite(strategy_post_equity)
                    or strategy_post_equity <= 0
                    or strategy_post_cash < 0
                ):

                    strategy_validation["reason"] = (
                        "INVALID_POST_COST_STRATEGY_CAPITAL"
                    )

                    reject(
                        candidate,
                        session,
                        strategy_validation["reason"],
                    )

                    continue

                strategy_weights = {
                    name: 0.0
                    for name in strategy_snapshot
                }

                ownership_valid = True

                for owner, value in strategy_values.values():

                    if owner not in strategy_weights:
                        ownership_valid = False
                        break

                    strategy_weights[owner] += (
                        value / strategy_post_equity
                    )

                strategy_tolerance = 1e-10

                strategy_checks = {
                    "valid_ownership": ownership_valid,

                    "allocation_ceiling": (
                        debit <= strategy_ceiling
                        + strategy_post_equity
                        * strategy_tolerance
                    ),

                    "cash_reserve": (
                        strategy_post_cash
                        / strategy_post_equity
                        >= multi_strategy_config.minimum_cash_weight
                        - strategy_tolerance
                    ),

                    "total_exposure": (
                        strategy_post_exposure
                        / strategy_post_equity
                        <= multi_strategy_config.max_total_exposure
                        + strategy_tolerance
                    ),

                    "strategy_limits": all(
                        weight <= min(
                            strategy_snapshot[name],
                            multi_strategy_config.max_strategy_weight,
                        ) + strategy_tolerance
                        for name, weight in strategy_weights.items()
                    ),

                    "position_limits": all(
                        value / strategy_post_equity
                        <= multi_strategy_config.max_position_weight
                        + strategy_tolerance
                        for owner, value in strategy_values.values()
                    ),

                    "position_count": (
                        len(strategy_values)
                        <= multi_strategy_config.max_positions
                    ),

                    "equity_reconciliation": (
                        abs(
                            sum(strategy_weights.values())
                            + strategy_post_cash
                            / strategy_post_equity
                            - 1.0
                        ) <= strategy_tolerance
                    ),

                    "approved_candidate": (
                        approved_candidates.get(
                            (symbol, candidate.signal_date)
                        ) is True
                    ),
                }

                strategy_validation.update({
                    "post_entry_strategy_weights":
                        strategy_weights,

                    "post_entry_cash_weight": (
                        strategy_post_cash
                        / strategy_post_equity
                    ),

                    "constraint_checks": strategy_checks,

                    "strategy_gate_passed": all(
                        strategy_checks.values()
                    ),
                })

                if not strategy_validation[
                    "strategy_gate_passed"
                ]:

                    strategy_validation["reason"] = (
                        "POST_COST_STRATEGY_LIMIT"
                    )

                    reject(
                        candidate,
                        session,
                        strategy_validation["reason"],
                    )

                    continue

                strategy_validation["reason"] = (
                    "STRATEGY_CONSTRAINTS_SATISFIED"
                )


            cash -= debit

            if explicit_cost_mode:
                entry_fills[symbol] = fill

            active[symbol] = {
                "symbol": symbol,
                **({
                    "strategy": strategy_owner,
                    "strategy_budget_as_of":
                        strategy_plan["budget_as_of"],
                    "strategy_allocation_ceiling":
                        strategy_ceiling,
                } if multi_strategy_mode else {}),
                "signal_date": candidate.signal_date,
                "rank": candidate.rank,
                "entry_date": session,
                "entry_index": index,
                "entry_price": entry_price,
                "original_shares": shares,
                "reference_price": reference_price,
                "shares": shares,
                "notional": notional,
                "entry_cost": entry_cost,
                "allocation_budget": allocation,
                **extra_fields,
            }

            current_bars[symbol] = bar

        if len(active) > config.max_positions:
            raise RuntimeError("Position limit violation")

        # Evaluate only the current session for each position.

        for symbol in sorted(tuple(active)):
            position = active[symbol]
            bar = current_bars[symbol]

            holding_session = (
                index - position["entry_index"] + 1
            )

            exit_event = evaluate_session_exit(
                bar,
                position["reference_price"],
                holding_session,
                hold_sessions=config.hold_sessions,
                stop_pct=config.stop_pct,
                target_pct=config.target_pct,
            )

            if (
                exit_event is None
                and fixed_evaluation_boundary
                and index == len(sessions) - 1
            ):
                exit_event = {
                    "exit_date": session,
                    "exit_price": float(bar.close),
                    "outcome": "FORCED_FINAL_EXIT",
                    "holding_session": holding_session,
                }

            if exit_event is None:
                continue

            exit_price = exit_event["exit_price"]

            if explicit_cost_mode:
                exit_reference = exit_price

                if exit_event["outcome"] in (
                    "TARGET",
                    "TARGET_GAP",
                ):
                    limit_price = (
                        Decimal(
                            str(position["reference_price"])
                        )
                        * (
                            Decimal("1")
                            + Decimal(str(config.target_pct))
                            / 100
                        )
                    )

                    # Use the greater of the modeled adverse
                    # execution price and the sell-limit floor.
                    # Preserve the original market reference
                    # for transaction cost attribution.

                    reference = max(
                        Decimal(str(exit_reference)),
                        limit_price,
                    )

                    modeled_price = reference * (
                        Decimal("1")
                        - execution_costs.sell_slippage_bps
                        / 10000
                    )

                    execution_price = max(
                        modeled_price,
                        limit_price,
                    )

                    effective_bps = (
                        (reference - execution_price)
                        / reference * 10000
                    )

                    exit_config = replace(
                        execution_costs,
                        sell_slippage_bps=effective_bps,
                    )

                    fill = calculate_fill(
                        "SELL",
                        reference,
                        position["shares"],
                        exit_config,
                    )

                    if fill.execution_price < limit_price:
                        # Protect the limit against decimal
                        # arithmetic boundary effects.
                        fill = calculate_fill(
                            "SELL",
                            reference,
                            position["shares"],
                            replace(
                                execution_costs,
                                sell_slippage_bps=0,
                            ),
                        )

                else:
                    fill = calculate_fill(
                        "SELL",
                        exit_reference,
                        position["shares"],
                        execution_costs,
                    )

                accounting = reconcile_round_trip(
                    entry_fills[symbol],
                    fill,
                )

                proceeds = float(fill.cash_flow)
                exit_cost = float(fill.commission)
                profit = float(accounting.net_profit)

                total_cost = float(
                    accounting.total_execution_cost
                )

                net_return_pct = float(
                    accounting.net_return_pct
                )

                extra_fields = {
                    "exit_reference_price": exit_reference,
                    "exit_price": float(
                        fill.execution_price
                    ),
                    "exit_slippage_cost": float(
                        fill.slippage_cost
                    ),
                    "exit_commission": exit_cost,
                    "total_slippage": float(
                        accounting.total_slippage
                    ),
                    "total_commission": float(
                        accounting.total_commission
                    ),
                    "reference_profit": float(
                        accounting.reference_profit
                    ),
                    "sale_cash_flow": proceeds,
                }

            else:
                exit_cost = (
                    position["notional"] * cost_rate
                )

                proceeds = (
                    position["shares"] * exit_price
                    - exit_cost
                )

                profit = (
                    proceeds
                    - position["notional"]
                    - position["entry_cost"]
                )

                total_cost = (
                    position["entry_cost"] + exit_cost
                )

                net_return_pct = (
                    profit / position["notional"] * 100
                )

                extra_fields = {}

            if cash + proceeds < 0:
                blockers.append({
                    "symbol": symbol,
                    "date": session,
                    "reason": "EXIT_FUNDING_SHORTFALL",
                    "required_cash": max(
                        0.0, -proceeds
                    ),
                    "available_cash": cash,
                })

                return result("BLOCKED_EXECUTION_FUNDING")

            cash += proceeds

            completed.append({
                **position,
                **exit_event,
                "exit_cost": exit_cost,
                "total_cost": total_cost,
                "profit_loss": profit,
                "net_return_pct": net_return_pct,
                **extra_fields,
            })

            if explicit_cost_mode:
                del entry_fills[symbol]

            del active[symbol]

        # Settle payments after entries and exits.
        # Cash is available for the following session.

        ledger, dividend_credit = settle_dividends(
            ledger,
            session,
        )

        if dividend_credit:
            cash += float(dividend_credit)

            payment_records.append({
                "date": session,
                "cash_credit": float(dividend_credit),
            })

        dividend_asset = float(receivable_value(ledger))

        market_value = sum(
            position["shares"]
            * current_bars[symbol].close
            for symbol, position in active.items()
        )

        equity = cash + market_value + dividend_asset

        if (
            not isfinite(cash)
            or not isfinite(equity)
            or cash < -1e-8
            or equity <= 0
        ):
            raise RuntimeError("Portfolio accounting violation")

        equity_curve.append({
            "Date": session,
            "Cash": cash,
            "Market_Value": market_value,
            "Dividend_Receivable": dividend_asset,
            "Dividend_Cash_Received": float(
                ledger.dividend_cash_received
            ),
            "Equity": equity,
            "Open_Positions": len(active),
            "Exposure_Pct": (
                market_value / equity * 100
            ),
        })

        previous_equity = equity

    if active:
        blockers.append({
            "date": sessions[-1],
            "reason": "CALENDAR_ENDED_WITH_OPEN_POSITIONS",
            "symbols": sorted(active),
        })

        return result("BLOCKED_INCOMPLETE_HORIZON")

    if processed != len(candidates):
        raise RuntimeError("Candidate processing mismatch")

    if len(completed) + len(rejected) != len(candidates):
        raise RuntimeError("Candidate accounting mismatch")

    expected_cash = (
        config.starting_capital
        + sum(t["profit_loss"] for t in completed)
        + float(ledger.dividend_cash_received)
    )

    tolerance = max(
        1e-7,
        abs(expected_cash) * 1e-12,
    )

    if abs(cash - expected_cash) > tolerance:
        raise RuntimeError("Final cash reconciliation failed")

    expected_equity = (
        expected_cash + float(receivable_value(ledger))
    )

    if abs(previous_equity - expected_equity) > tolerance:
        raise RuntimeError(
            "Final equity reconciliation failed"
        )

    return result("COMPLETE")
