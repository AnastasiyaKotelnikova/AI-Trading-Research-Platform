"""Unified research-only backtesting entry point.

Consumes fingerprint-checked CSV artifacts and frozen
candidate assignments.

No model fitting, prediction generation, network access,
production deployment or order submission.

A successful input contract is not independent certification
of historical data or economic strategy acceptance.
"""

import csv
import io

from hashlib import sha256
from pathlib import Path

from app.research_trade_execution import (
    Bar,
    validate_bar,
)

from app.research_portfolio_scheduler import (
    Candidate,
    PortfolioConfig,
)

from app.research_exchange_calendar import (
    build_execution_sessions,
    run_exchange_portfolio,
)

from app.research_corporate_actions import CorporateAction

from app.research_data_provenance import (
    ArtifactFingerprint,
    assess_execution_inputs,
    require_verified_input_contract,
    BLOCKED,
)


PRICE_COLUMNS = (
    "Symbol",
    "Date",
    "Open",
    "High",
    "Low",
    "Close",
)

ACTION_COLUMNS = (
    "Event_ID",
    "Symbol",
    "Kind",
    "Effective_Date",
    "Value",
    "Payment_Date",
    "Verified",
)

CANDIDATE_COLUMNS = (
    "Symbol",
    "Date",
    "Rank",
)


def read_verified_rows(artifact, columns):
    """Hash and parse the same immutable byte snapshot."""

    if not isinstance(artifact, ArtifactFingerprint):
        raise TypeError("Expected ArtifactFingerprint")

    raw = Path(artifact.path).read_bytes()

    if sha256(raw).hexdigest() != artifact.sha256:
        raise ValueError(
            f"Artifact fingerprint mismatch: {artifact.path}"
        )

    reader = csv.DictReader(
        io.StringIO(
            raw.decode("utf-8-sig"),
            newline="",
        )
    )

    fields = reader.fieldnames

    if (
        fields is None
        or len(fields) != len(set(fields))
        or not set(columns).issubset(fields)
    ):
        raise ValueError(
            f"Invalid CSV schema: {artifact.path}"
        )

    rows = []

    for row in reader:
        if None in row or any(
            row.get(column) is None
            for column in columns
        ):
            raise ValueError(
                f"Malformed CSV row: {artifact.path}"
            )

        rows.append(row)

    return rows


def load_candidates(artifact):
    rows = read_verified_rows(
        artifact,
        CANDIDATE_COLUMNS,
    )

    return tuple(
        Candidate(
            row["Symbol"],
            row["Date"],
            int(row["Rank"]),
        )
        for row in rows
    )


def load_prices(artifact, symbols, sessions):
    rows = read_verified_rows(
        artifact,
        PRICE_COLUMNS,
    )

    bars = {}
    seen = set()
    sessions = set(sessions)

    for row in rows:
        symbol = row["Symbol"]
        session = row["Date"]
        key = (symbol, session)

        if key in seen:
            raise ValueError(
                f"Duplicate price identity: {key}"
            )

        seen.add(key)

        if symbol not in symbols:
            continue

        if session not in sessions:
            continue

        bar = Bar(
            session,
            float(row["Open"]),
            float(row["High"]),
            float(row["Low"]),
            float(row["Close"]),
        )

        # The accepted scheduler validates bars when they
        # become relevant to chronological execution.
        bars[key] = bar

    return bars


def load_actions(artifact, symbols, sessions):
    rows = read_verified_rows(
        artifact,
        ACTION_COLUMNS,
    )

    sessions = set(sessions)
    actions = []
    identities = set()

    for row in rows:
        event_id = row["Event_ID"]

        if event_id in identities:
            raise ValueError(
                f"Duplicate corporate action: {event_id}"
            )

        identities.add(event_id)

        if row["Symbol"] not in symbols:
            continue

        if row["Effective_Date"] not in sessions:
            continue

        if row["Verified"] != "true":
            raise ValueError(
                f"Unverified corporate action: {event_id}"
            )

        actions.append(
            CorporateAction(
                event_id=event_id,
                symbol=row["Symbol"],
                kind=row["Kind"],
                effective_date=row["Effective_Date"],
                value=row["Value"],
                payment_date=(
                    row["Payment_Date"] or None
                ),
                verified=True,
            )
        )

    return tuple(actions)


def run_research_backtest(
    *,
    signal_start,
    signal_end,
    candidate_artifact,
    price_provenance,
    action_provenance,
    config,
    strict=True,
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
    correlation_fixture_mode=False,
    volatility_fixture_mode=False,
    covariance_fixture_mode=False,
    optimization_config=None,
    optimization_evidence=None,
    optimization_fixture_mode=False,
    multi_strategy_config=None,
    candidate_strategies=None,
    strategy_budget_evidence=None,
    multi_strategy_fixture_mode=False,
):
    """Execute a research portfolio from declared artifacts.

    Strict mode requires the accepted provenance contract
    and explicit execution cost configuration.

    Exploratory mode permits provisional inputs, but never
    permits a BLOCKED provenance assessment.
    """

    correlation_requested = any(
        value is not None
        for value in (
            correlation_config,
            correlation_sessions,
            correlation_adjusted_closes,
            correlation_price_basis,
        )
    )

    if correlation_requested:

        if correlation_fixture_mode is not True:
            raise PermissionError(
                "Correlation execution requires synthetic fixtures"
            )

        if (
            price_provenance is None
            or action_provenance is None
            or price_provenance.source
            != "SYNTHETIC_PRICE_PROVIDER"
            or action_provenance.source
            != "SYNTHETIC_ACTION_PROVIDER"
        ):
            raise PermissionError(
                "Historical correlation evidence is not certified"
            )


    volatility_requested = any(
        value is not None
        for value in (
            volatility_config,
            volatility_sessions,
            volatility_adjusted_closes,
            volatility_price_basis,
        )
    )

    if volatility_requested:

        if volatility_fixture_mode is not True:
            raise PermissionError(
                "Volatility execution requires synthetic fixtures"
            )

        if (
            price_provenance is None
            or action_provenance is None
            or price_provenance.source
            != "SYNTHETIC_PRICE_PROVIDER"
            or action_provenance.source
            != "SYNTHETIC_ACTION_PROVIDER"
        ):
            raise PermissionError(
                "Historical volatility evidence is not certified"
            )



    covariance_requested = any(
        value is not None
        for value in (
            covariance_config,
            covariance_sessions,
            covariance_adjusted_closes,
            covariance_price_basis,
        )
    )

    if covariance_requested:

        if covariance_fixture_mode is not True:
            raise PermissionError(
                "Covariance execution requires synthetic fixtures"
            )

        if (
            price_provenance is None
            or action_provenance is None
            or price_provenance.source
            != "SYNTHETIC_PRICE_PROVIDER"
            or action_provenance.source
            != "SYNTHETIC_ACTION_PROVIDER"
        ):
            raise PermissionError(
                "Historical covariance evidence is not certified"
            )



    if covariance_requested:

        from app.research_exchange_calendar import (
            get_exchange_sessions,
        )

        from app.research_portfolio_covariance import (
            PortfolioCovarianceConfig,
        )

        if not isinstance(
            covariance_config, PortfolioCovarianceConfig
        ):
            raise ValueError("Covariance configuration required")

        if capital_limits is None:
            raise ValueError(
                "Covariance requires capital protection"
            )

        if (
            covariance_sessions is None
            or covariance_adjusted_closes is None
        ):
            raise ValueError("Covariance evidence required")

        if (
            covariance_price_basis
            != "POINT_IN_TIME_ADJUSTED_CLOSE"
        ):
            raise ValueError("Unsupported covariance price basis")

        covariance_sessions = tuple(covariance_sessions)

        if not covariance_sessions:
            raise ValueError("Empty covariance calendar")

        verified_covariance_sessions = tuple(
            get_exchange_sessions(
                covariance_sessions[0],
                covariance_sessions[-1],
            )
        )

        if covariance_sessions != verified_covariance_sessions:
            raise ValueError(
                "Covariance calendar does not match XNYS sessions"
            )

        covariance_adjusted_closes = {
            symbol: dict(history)
            for symbol, history
            in covariance_adjusted_closes.items()
        }

    optimization_requested = (
        optimization_config is not None
        or optimization_evidence is not None
        or optimization_fixture_mode is not False
    )

    if optimization_requested:

        from copy import deepcopy
        from collections.abc import Mapping
        from app.research_portfolio_optimizer import (
            PortfolioOptimizationConfig,
        )

        if optimization_fixture_mode is not True:
            raise PermissionError(
                "Optimization requires synthetic fixtures"
            )

        if (
            price_provenance is None
            or action_provenance is None
            or price_provenance.source
                != "SYNTHETIC_PRICE_PROVIDER"
            or action_provenance.source
                != "SYNTHETIC_ACTION_PROVIDER"
        ):
            raise PermissionError(
                "Historical optimization evidence is not certified"
            )

        if not isinstance(
            optimization_config,
            PortfolioOptimizationConfig,
        ):
            raise ValueError(
                "Optimization configuration required"
            )

        if capital_limits is None:
            raise ValueError(
                "Optimization requires capital protection"
            )

        if not isinstance(
            optimization_evidence, Mapping
        ):
            raise ValueError(
                "Dated optimization evidence required"
            )

        optimization_evidence = deepcopy(
            dict(optimization_evidence)
        )


    multi_strategy_requested = (
        any(
            value is not None
            for value in (
                multi_strategy_config,
                candidate_strategies,
                strategy_budget_evidence,
            )
        )
        or multi_strategy_fixture_mode is not False
    )

    if multi_strategy_requested:

        from collections.abc import Mapping
        from copy import deepcopy
        from app.research_multi_strategy_allocation import (
            MultiStrategyAllocationConfig,
        )

        if multi_strategy_fixture_mode is not True:
            raise PermissionError(
                "Multi-strategy execution requires synthetic fixtures"
            )

        if (
            price_provenance is None
            or action_provenance is None
            or price_provenance.source
                != "SYNTHETIC_PRICE_PROVIDER"
            or action_provenance.source
                != "SYNTHETIC_ACTION_PROVIDER"
        ):
            raise PermissionError(
                "Historical strategy allocation evidence is not certified"
            )

        if not isinstance(
            multi_strategy_config,
            MultiStrategyAllocationConfig,
        ):
            raise ValueError(
                "Invalid multi-strategy configuration"
            )

        if capital_limits is None:
            raise ValueError(
                "Multi-strategy allocation requires capital protection"
            )

        if not isinstance(candidate_strategies, Mapping):
            raise ValueError(
                "Candidate strategy ownership required"
            )

        if (
            not isinstance(strategy_budget_evidence, Mapping)
            or not strategy_budget_evidence
        ):
            raise ValueError(
                "Strategy budget evidence required"
            )

        candidate_strategies = deepcopy(
            dict(candidate_strategies)
        )

        strategy_budget_evidence = deepcopy(
            dict(strategy_budget_evidence)
        )


    if type(strict) is not bool:
        raise TypeError("Expected Boolean strict flag")

    if not isinstance(config, PortfolioConfig):
        raise TypeError("Expected PortfolioConfig")

    if config.execution_costs is None:
        raise ValueError(
            "Unified backtesting requires explicit costs"
        )

    if config.round_trip_cost_pct != 0:
        raise ValueError(
            "Legacy percentage costs must be disabled"
        )

    candidates = load_candidates(candidate_artifact)

    if not candidates:
        raise ValueError(
            "Unified backtesting requires frozen candidates"
        )

    symbols = frozenset(
        candidate.symbol for candidate in candidates
    )

    sessions = build_execution_sessions(
        signal_start,
        signal_end,
        config.hold_sessions,
    )

    assessment = assess_execution_inputs(
        prices=price_provenance,
        actions=action_provenance,
        required_symbols=symbols,
        required_start=sessions[0],
        required_end=sessions[-1],
    )

    if assessment.status == BLOCKED:
        raise ValueError(
            "Blocked execution inputs: "
            + "; ".join(assessment.blockers)
        )

    if strict:
        require_verified_input_contract(assessment)

    bars = load_prices(
        price_provenance.artifact,
        symbols,
        sessions,
    )

    actions = (
        load_actions(
            action_provenance.artifact,
            symbols,
            sessions,
        )
        if action_provenance is not None
        else ()
    )

    result = run_exchange_portfolio(
        signal_start,
        signal_end,
        candidates,
        bars,
        config,
        corporate_actions=actions,
        price_basis=price_provenance.price_basis,
        capital_limits=capital_limits,
        candidate_sectors=candidate_sectors,
        approved_candidates=approved_candidates,
        correlation_config=correlation_config,
        correlation_sessions=correlation_sessions,
        correlation_adjusted_closes=correlation_adjusted_closes,
        correlation_price_basis=correlation_price_basis,
        volatility_config=volatility_config,
        volatility_sessions=volatility_sessions,
        volatility_adjusted_closes=volatility_adjusted_closes,
        volatility_price_basis=volatility_price_basis,
        covariance_config=covariance_config,
        covariance_sessions=covariance_sessions,
        covariance_adjusted_closes=covariance_adjusted_closes,
        covariance_price_basis=covariance_price_basis,
        optimization_config=optimization_config,
        optimization_evidence=optimization_evidence,
        optimization_fixture_mode=optimization_fixture_mode,
        multi_strategy_config=multi_strategy_config,
        candidate_strategies=candidate_strategies,
        strategy_budget_evidence=strategy_budget_evidence,
        multi_strategy_fixture_mode=multi_strategy_fixture_mode,
    )

    result["research_only"] = True
    result["strict_input_mode"] = strict

    result["provenance_status"] = assessment.status
    result["provenance_limitations"] = (
        assessment.limitations
    )

    result["input_contract_accepted"] = (
        assessment.input_contract_accepted
    )

    result["candidate_fingerprint"] = (
        candidate_artifact.sha256
    )

    result["price_fingerprint"] = (
        price_provenance.artifact.sha256
    )

    result["action_fingerprint"] = (
        action_provenance.artifact.sha256
        if action_provenance is not None
        else None
    )

    result["execution_configuration"] = {
        "starting_capital": config.starting_capital,
        "max_positions": config.max_positions,
        "allocation_pct": config.allocation_pct,
        "hold_sessions": config.hold_sessions,
        "stop_pct": config.stop_pct,
        "target_pct": config.target_pct,
        "round_trip_cost_pct": config.round_trip_cost_pct,
        "explicit_costs": {
            name: str(
                getattr(config.execution_costs, name)
            )
            for name in (
                "buy_slippage_bps",
                "sell_slippage_bps",
                "commission_bps",
                "commission_per_share",
                "fixed_order_fee",
                "minimum_order_fee",
            )
        },
    }

    if capital_limits is not None:
        from dataclasses import asdict

        result["execution_configuration"][
            "capital_protection"
        ] = {
            "limits": asdict(capital_limits),
            "candidate_sectors": dict(candidate_sectors),
            "approved_candidates": [
                {
                    "symbol": symbol,
                    "signal_date": signal_date,
                    "approved": approved,
                }
                for (symbol, signal_date), approved
                in sorted(approved_candidates.items())
            ],
        }

    if correlation_config is not None:

        from dataclasses import asdict

        result["execution_configuration"][
            "correlation_protection"
        ] = {
            "config": asdict(correlation_config),
            "sessions": list(correlation_sessions),
            "price_basis": correlation_price_basis,
            "evidence_scope": "SYNTHETIC_FIXTURE_ONLY",
            "historical_data_certified": False,
        }

    if volatility_config is not None:

        from dataclasses import asdict

        result["execution_configuration"][
            "volatility_targeting"
        ] = {
            "config": asdict(volatility_config),
            "sessions": list(volatility_sessions),
            "price_basis": volatility_price_basis,
            "evidence_scope": "SYNTHETIC_FIXTURE_ONLY",
            "historical_data_certified": False,
        }


    if covariance_config is not None:

        from dataclasses import asdict

        result["execution_configuration"][
            "covariance_protection"
        ] = {
            "config": asdict(covariance_config),
            "sessions": list(covariance_sessions),
            "price_basis": covariance_price_basis,
            "evidence_scope": "SYNTHETIC_FIXTURE_ONLY",
            "historical_data_certified": False,
        }


    if optimization_config is not None:

        from dataclasses import asdict

        result["execution_configuration"][
            "portfolio_optimization"
        ] = {
            "config": asdict(optimization_config),
            "evidence": optimization_evidence,
            "evidence_scope": "SYNTHETIC_FIXTURE_ONLY",
            "historical_data_certified": False,
        }


    if multi_strategy_requested:

        from dataclasses import asdict

        result["execution_configuration"][
            "multi_strategy_allocation"
        ] = {
            "config": asdict(multi_strategy_config),

            "candidate_strategies": [
                {
                    "symbol": symbol,
                    "signal_date": signal_date,
                    "strategy": owner,
                }
                for (symbol, signal_date), owner
                in sorted(candidate_strategies.items())
            ],

            "strategy_budget_evidence":
                strategy_budget_evidence,

            "evidence_scope": "SYNTHETIC_FIXTURE_ONLY",

            "historical_data_certified": False,
        }


    result["historical_data_certified"] = False
    result["economic_acceptance"] = False
    result["production_approved"] = False
    result["paper_trading_approved"] = False
    result["live_trading_approved"] = False

    return result
