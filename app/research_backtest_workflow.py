"""Reproducible research-only backtesting orchestration.

Reuses the accepted execution engine and analytics.

No network access, model fitting, signal generation,
production deployment or order submission.

Historical execution requires separate authorization.
"""

import io
import json
import math

from dataclasses import asdict, is_dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd

from app.research_backtest_engine import (
    run_research_backtest,
    read_verified_rows,
)

from app.research_data_provenance import (
    ArtifactFingerprint,
    DatasetProvenance,
    file_sha256,
)

from app.research_exchange_calendar import (
    build_execution_sessions,
    get_exchange_sessions,
)

from app.research_portfolio_scheduler import (
    PortfolioConfig,
)

from app.backtest_performance_report import (
    calculate_performance,
)

from app.backtest_benchmark import (
    compare_with_benchmark,
)


def json_value(value):
    """Convert supported research values without silent coercion."""

    if value is None or isinstance(
        value, (str, bool, int)
    ):
        return value

    if isinstance(value, float):

        if not math.isfinite(value):
            raise ValueError("Nonfinite report value")

        return value

    if isinstance(value, Decimal):

        if not value.is_finite():
            raise ValueError("Nonfinite decimal value")

        return str(value)

    if isinstance(value, np.generic):
        return json_value(value.item())

    if isinstance(value, (date, datetime)):
        return value.isoformat()

    if isinstance(value, Path):
        return str(value)

    if is_dataclass(value):
        return json_value(asdict(value))

    if isinstance(value, pd.DataFrame):
        return json_value(
            value.to_dict(orient="records")
        )

    if isinstance(value, dict):

        if not all(
            isinstance(key, str)
            for key in value
        ):
            raise ValueError(
                "Report mapping keys must be strings"
            )

        return {
            key: json_value(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [
            json_value(item)
            for item in value
        ]

    if isinstance(value, (set, frozenset)):

        return [
            json_value(item)
            for item in sorted(value)
        ]

    raise TypeError(
        f"Unsupported report type: {type(value).__name__}"
    )


def canonical_bytes(value):

    return json.dumps(
        json_value(value),
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def fingerprint(value):

    return sha256(
        canonical_bytes(value)
    ).hexdigest()


def validate_equity_curve(
    records,
    expected_sessions,
):

    frame = pd.DataFrame(records).copy()

    if not {"Date", "Equity"}.issubset(
        frame.columns
    ):
        raise ValueError(
            "Missing portfolio equity columns"
        )

    frame["Date"] = pd.to_datetime(
        frame["Date"],
        errors="raise",
    )

    if frame["Date"].isna().any():
        raise ValueError("Missing equity dates")

    actual = tuple(
        frame["Date"].dt.strftime(
            "%Y-%m-%d"
        )
    )

    if actual != tuple(expected_sessions):

        raise ValueError(
            "Equity curve does not match "
            "required execution sessions"
        )

    frame["Equity"] = pd.to_numeric(
        frame["Equity"],
        errors="raise",
    )

    if (
        not np.isfinite(
            frame["Equity"]
        ).all()
        or (frame["Equity"] <= 0).any()
    ):
        raise ValueError("Invalid equity values")

    return frame


def preceding_session(first_session):

    first = date.fromisoformat(first_session)

    previous = get_exchange_sessions(
        (first - timedelta(days=30)).isoformat(),
        (first - timedelta(days=1)).isoformat(),
    )

    if not previous:
        raise ValueError(
            "Previous exchange session unavailable"
        )

    return previous[-1]


def load_benchmark(artifact):

    rows = read_verified_rows(
        artifact,
        ("Date", "Adjusted_Close"),
    )

    frame = pd.DataFrame(rows)

    if frame.empty:
        raise ValueError("Empty benchmark input")

    frame = frame[
        ["Date", "Adjusted_Close"]
    ].copy()

    frame["Date"] = pd.to_datetime(
        frame["Date"],
        errors="raise",
    )

    frame["Adjusted_Close"] = pd.to_numeric(
        frame["Adjusted_Close"],
        errors="raise",
    )

    if frame["Date"].isna().any():
        raise ValueError("Missing benchmark dates")

    if frame["Date"].duplicated().any():
        raise ValueError("Duplicate benchmark dates")

    if (
        not np.isfinite(
            frame["Adjusted_Close"]
        ).all()
        or (frame["Adjusted_Close"] <= 0).any()
    ):
        raise ValueError("Invalid benchmark prices")

    return frame


def compare_from_initial_capital(
    equity_curve,
    benchmark_prices,
    initial_cash,
    baseline_date,
    benchmark_name,
):

    portfolio = equity_curve[
        ["Date", "Equity"]
    ].copy()

    baseline = pd.Timestamp(baseline_date)

    if baseline >= pd.Timestamp(
        portfolio["Date"].iloc[0]
    ):
        raise ValueError(
            "Benchmark baseline must precede execution"
        )

    portfolio = pd.concat(
        [
            pd.DataFrame([{
                "Date": baseline,
                "Equity": float(initial_cash),
            }]),
            portfolio,
        ],
        ignore_index=True,
    )

    result = compare_with_benchmark(
        portfolio,
        benchmark_prices,
        initial_cash,
        benchmark_name,
    )

    result["Comparison_Method"] = (
        "PRE_EXECUTION_CLOSE_TO_FINAL_CLOSE"
    )

    result["Benchmark_Costs_Included"] = False

    result["Benchmark_Data_Certified"] = False

    return result


def build_research_report(
    *,
    engine_result,
    config,
    sessions,
    benchmark_artifacts,
    input_fingerprint,
):

    if engine_result.get("research_only") is not True:
        raise ValueError(
            "Expected research-only engine result"
        )

    for flag in (
        "historical_data_certified",
        "economic_acceptance",
        "production_approved",
        "paper_trading_approved",
        "live_trading_approved",
    ):

        if engine_result.get(flag) is not False:
            raise ValueError(
                f"Unexpected authorization: {flag}"
            )

    report = {
        "research_only": True,
        "input_fingerprint": input_fingerprint,
        "provenance_status":
            engine_result["provenance_status"],
        "provenance_limitations":
            engine_result["provenance_limitations"],
        "input_contract_accepted":
            engine_result["input_contract_accepted"],
        "execution_configuration":
            engine_result["execution_configuration"],
        "engine_result": engine_result,
        "performance": None,
        "benchmarks": {},
        "historical_data_certified": False,
        "economic_acceptance": False,
        "production_approved": False,
        "paper_trading_approved": False,
        "live_trading_approved": False,
    }

    # An incomplete or blocked execution must not
    # receive final-window performance metrics.

    records = engine_result.get(
        "equity_curve"
    )

    if records is None:

        report["status"] = (
            "ENGINE_EQUITY_UNAVAILABLE"
        )

        return json_value(report)

    frame = pd.DataFrame(records)

    if len(frame) != len(sessions):

        report["status"] = (
            "INCOMPLETE_EXECUTION_NO_FINAL_METRICS"
        )

        return json_value(report)

    # Preserve any explicit engine failure status.

    engine_status = str(
        engine_result.get("status", "")
    ).upper()

    if any(
        token in engine_status
        for token in (
            "BLOCKED",
            "FAILED",
            "INCOMPLETE",
            "ERROR",
        )
    ):

        report["status"] = (
            "BLOCKED_EXECUTION_NO_FINAL_METRICS"
        )

        return json_value(report)

    if engine_result.get("blockers"):

        report["status"] = (
            "BLOCKED_EXECUTION_NO_FINAL_METRICS"
        )

        return json_value(report)

    if engine_result.get("completed") is False:

        report["status"] = (
            "INCOMPLETE_EXECUTION_NO_FINAL_METRICS"
        )

        return json_value(report)

    frame = validate_equity_curve(
        frame,
        sessions,
    )

    performance = calculate_performance(
        frame,
        config.starting_capital,
    )

    report["performance"] = performance

    report["cash_baseline"] = {
        "Return_Pct": 0.0,
        "Final_Equity": float(
            config.starting_capital
        ),
        "Excess_Return_Pct":
            performance["Total_Return_Pct"],
    }

    baseline_date = preceding_session(
        sessions[0]
    )

    for name, artifact in sorted(
        benchmark_artifacts.items()
    ):

        prices = load_benchmark(artifact)

        comparison = compare_from_initial_capital(
            frame,
            prices,
            config.starting_capital,
            baseline_date,
            name,
        )

        if not math.isclose(
            comparison["Portfolio_Return_Pct"],
            performance["Total_Return_Pct"],
            rel_tol=1e-10,
            abs_tol=1e-10,
        ):

            raise RuntimeError(
                "Benchmark portfolio baseline mismatch"
            )

        report["benchmarks"][name] = {
            "artifact_sha256": artifact.sha256,
            **comparison,
        }

    report["status"] = (
        "RESEARCH_WORKFLOW_REPORT_COMPLETE"
    )

    report["limitations"] = [
        "Technical execution is not economic acceptance.",
        "Benchmark returns exclude execution costs.",
        "Benchmark prices are caller-supplied.",
        "Annualized metrics can be unstable in short windows.",
        "No independent historical certification is granted.",
    ]

    return json_value(report)


def run_research_workflow(
    *,
    signal_start,
    signal_end,
    candidate_artifact,
    price_provenance,
    action_provenance,
    config,
    benchmark_artifacts,
    strict=True,
    fixture_mode=False,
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
    multi_strategy_config=None,
    candidate_strategies=None,
    strategy_budget_evidence=None,
):

    if type(fixture_mode) is not bool:
        raise TypeError("Expected Boolean fixture flag")

    # Historical execution remains deliberately locked.
    # Synthetic fixtures are the only accepted use
    # of this development-stage entry point.

    if fixture_mode is not True:
        raise PermissionError(
            "Historical research execution is locked"
        )

    if type(strict) is not bool:
        raise TypeError("Expected Boolean strict flag")

    if not isinstance(config, PortfolioConfig):
        raise TypeError("Expected PortfolioConfig")

    if not isinstance(
        candidate_artifact,
        ArtifactFingerprint,
    ):
        raise TypeError(
            "Expected candidate fingerprint"
        )

    if not isinstance(
        price_provenance,
        DatasetProvenance,
    ):
        raise TypeError(
            "Expected price provenance"
        )

    if (
        action_provenance is not None
        and not isinstance(
            action_provenance,
            DatasetProvenance,
        )
    ):
        raise TypeError(
            "Expected action provenance"
        )

    if (
        not isinstance(benchmark_artifacts, dict)
        or not benchmark_artifacts
    ):
        raise ValueError(
            "Explicit benchmark inputs required"
        )

    if price_provenance.source != (
        "SYNTHETIC_PRICE_PROVIDER"
    ):
        raise PermissionError(
            "Only synthetic price fixtures accepted"
        )

    if (
        action_provenance is not None
        and action_provenance.source
        != "SYNTHETIC_ACTION_PROVIDER"
    ):
        raise PermissionError(
            "Only synthetic action fixtures accepted"
        )

    for name, artifact in (
        benchmark_artifacts.items()
    ):

        if (
            not isinstance(name, str)
            or not name.strip()
        ):
            raise ValueError(
                "Invalid benchmark identifier"
            )

        if not isinstance(
            artifact,
            ArtifactFingerprint,
        ):
            raise TypeError(
                "Expected benchmark fingerprint"
            )

        # Verify benchmark bytes before engine execution.
        load_benchmark(artifact)

    sessions = tuple(
        build_execution_sessions(
            signal_start,
            signal_end,
            config.hold_sessions,
        )
    )

    inputs = {
        "signal_start": signal_start,
        "signal_end": signal_end,
        "candidate_artifact":
            candidate_artifact,
        "price_provenance":
            price_provenance,
        "action_provenance":
            action_provenance,
        "config": config,
        "benchmark_artifacts":
            benchmark_artifacts,
        "strict": strict,
        "fixture_mode": fixture_mode,
    }

    if (
        capital_limits is not None
        or candidate_sectors is not None
        or approved_candidates is not None
    ):
        inputs["capital_protection"] = {
            "limits": capital_limits,
            "candidate_sectors": candidate_sectors,
            "approved_candidates": (
                [
                    {
                        "symbol": symbol,
                        "signal_date": signal_date,
                        "approved": approved,
                    }
                    for (symbol, signal_date), approved
                    in sorted(approved_candidates.items())
                ]
                if approved_candidates is not None
                else None
            ),
        }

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

        from app.research_portfolio_correlation import (
            CorrelationConfig,
        )

        from app.research_exchange_calendar import (
            get_exchange_sessions,
        )

        if not isinstance(
            correlation_config, CorrelationConfig
        ):
            raise ValueError("Correlation configuration required")

        if capital_limits is None:
            raise ValueError(
                "Correlation requires capital protection"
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

        if not correlation_sessions:
            raise ValueError("Empty correlation calendar")

        verified_sessions = tuple(
            get_exchange_sessions(
                correlation_sessions[0],
                correlation_sessions[-1],
            )
        )

        if correlation_sessions != verified_sessions:
            raise ValueError(
                "Correlation calendar does not match XNYS sessions"
            )

        correlation_adjusted_closes = {
            symbol: dict(history)
            for symbol, history
            in correlation_adjusted_closes.items()
        }

        evidence = {
            "sessions": list(correlation_sessions),
            "adjusted_closes": correlation_adjusted_closes,
            "price_basis": correlation_price_basis,
            "evidence_scope": "SYNTHETIC_FIXTURE_ONLY",
        }

        inputs["correlation_protection"] = {
            "config": correlation_config,
            "evidence": evidence,
            "evidence_fingerprint": fingerprint(evidence),
            "historical_data_certified": False,
        }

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

        from app.research_volatility_targeting import (
            VolatilityTargetConfig,
        )

        from app.research_exchange_calendar import (
            get_exchange_sessions,
        )

        if not isinstance(
            volatility_config, VolatilityTargetConfig
        ):
            raise ValueError("Volatility configuration required")

        if capital_limits is None:
            raise ValueError(
                "Volatility requires capital protection"
            )

        if (
            volatility_sessions is None
            or volatility_adjusted_closes is None
        ):
            raise ValueError("Volatility evidence required")

        if (
            volatility_price_basis
            != "POINT_IN_TIME_ADJUSTED_CLOSE"
        ):
            raise ValueError("Unsupported volatility price basis")

        volatility_sessions = tuple(volatility_sessions)

        if not volatility_sessions:
            raise ValueError("Empty volatility calendar")

        verified_sessions = tuple(
            get_exchange_sessions(
                volatility_sessions[0],
                volatility_sessions[-1],
            )
        )

        if volatility_sessions != verified_sessions:
            raise ValueError(
                "Volatility calendar does not match XNYS sessions"
            )

        volatility_adjusted_closes = {
            symbol: dict(history)
            for symbol, history
            in volatility_adjusted_closes.items()
        }

        evidence = {
            "sessions": list(volatility_sessions),
            "adjusted_closes": volatility_adjusted_closes,
            "price_basis": volatility_price_basis,
            "evidence_scope": "SYNTHETIC_FIXTURE_ONLY",
        }

        inputs["volatility_targeting"] = {
            "config": volatility_config,
            "evidence": evidence,
            "evidence_fingerprint": fingerprint(evidence),
            "historical_data_certified": False,
        }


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

        from app.research_portfolio_covariance import (
            PortfolioCovarianceConfig,
        )

        from app.research_exchange_calendar import (
            get_exchange_sessions,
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

        verified_sessions = tuple(
            get_exchange_sessions(
                covariance_sessions[0],
                covariance_sessions[-1],
            )
        )

        if covariance_sessions != verified_sessions:
            raise ValueError(
                "Covariance calendar does not match XNYS sessions"
            )

        covariance_adjusted_closes = {
            symbol: dict(history)
            for symbol, history
            in covariance_adjusted_closes.items()
        }

        evidence = {
            "sessions": list(covariance_sessions),
            "adjusted_closes": covariance_adjusted_closes,
            "price_basis": covariance_price_basis,
            "evidence_scope": "SYNTHETIC_FIXTURE_ONLY",
        }

        inputs["covariance_protection"] = {
            "config": covariance_config,
            "evidence": evidence,
            "evidence_fingerprint": fingerprint(evidence),
            "historical_data_certified": False,
        }


    optimization_requested = (
        optimization_config is not None
        or optimization_evidence is not None
    )

    if optimization_requested:

        from copy import deepcopy
        from collections.abc import Mapping
        from app.research_portfolio_optimizer import (
            PortfolioOptimizationConfig,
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

        evidence = {
            "snapshots": optimization_evidence,
            "evidence_scope": "SYNTHETIC_FIXTURE_ONLY",
        }

        inputs["portfolio_optimization"] = {
            "config": optimization_config,
            "evidence": evidence,
            "evidence_fingerprint": fingerprint(evidence),
            "historical_data_certified": False,
        }


    multi_strategy_requested = any(
        value is not None
        for value in (
            multi_strategy_config,
            candidate_strategies,
            strategy_budget_evidence,
        )
    )

    if multi_strategy_requested:

        from collections.abc import Mapping
        from copy import deepcopy
        from app.research_multi_strategy_allocation import (
            MultiStrategyAllocationConfig,
            allocate_multi_strategy_capital,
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

        if (
            action_provenance is None
            or action_provenance.source
                != "SYNTHETIC_ACTION_PROVIDER"
        ):
            raise PermissionError(
                "Synthetic action provenance required"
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

        ownership_records = []

        for identity, owner in candidate_strategies.items():

            if (
                not isinstance(identity, tuple)
                or len(identity) != 2
                or not isinstance(identity[0], str)
                or not identity[0]
                or identity[0].strip().upper() != identity[0]
                or not isinstance(identity[1], str)
                or date.fromisoformat(
                    identity[1]
                ).isoformat() != identity[1]
                or not isinstance(owner, str)
                or not owner
                or owner.strip() != owner
            ):
                raise ValueError(
                    "Invalid candidate strategy identity"
                )

            ownership_records.append({
                "symbol": identity[0],
                "signal_date": identity[1],
                "strategy": owner,
            })

        ownership_records.sort(
            key=lambda item: (
                item["symbol"],
                item["signal_date"],
                item["strategy"],
            )
        )

        for day, budgets in strategy_budget_evidence.items():

            if (
                not isinstance(day, str)
                or date.fromisoformat(day).isoformat() != day
            ):
                raise ValueError(
                    "Invalid strategy budget evidence date"
                )

            if not isinstance(budgets, Mapping):
                raise ValueError(
                    "Invalid strategy budget snapshot"
                )

            strategy_budget_evidence[day] = dict(budgets)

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

        strategy_evidence = {
            "candidate_strategies": ownership_records,

            "strategy_budget_evidence":
                strategy_budget_evidence,

            "evidence_scope": "SYNTHETIC_FIXTURE_ONLY",
        }

        inputs["multi_strategy_allocation"] = {
            "config": multi_strategy_config,

            "evidence": strategy_evidence,

            "evidence_fingerprint":
                fingerprint(strategy_evidence),

            "historical_data_certified": False,
        }


    input_fingerprint = fingerprint(inputs)

    result = run_research_backtest(
        signal_start=signal_start,
        signal_end=signal_end,
        candidate_artifact=candidate_artifact,
        price_provenance=price_provenance,
        action_provenance=action_provenance,
        config=config,
        strict=strict,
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
        correlation_fixture_mode=fixture_mode,
        volatility_fixture_mode=fixture_mode,
        covariance_fixture_mode=fixture_mode,
        optimization_config=optimization_config,
        optimization_evidence=optimization_evidence,
        optimization_fixture_mode=optimization_requested,
        multi_strategy_config=multi_strategy_config,
        candidate_strategies=candidate_strategies,
        strategy_budget_evidence=strategy_budget_evidence,
        multi_strategy_fixture_mode=multi_strategy_requested,
    )

    report = build_research_report(
        engine_result=result,
        config=config,
        sessions=sessions,
        benchmark_artifacts=benchmark_artifacts,
        input_fingerprint=input_fingerprint,
    )

    report["fixture_mode"] = True

    report["input_configuration"] = (
        json_value(inputs)
    )

    report["result_fingerprint"] = (
        fingerprint(report)
    )

    return report


def save_research_report(report, destination):

    if report.get("research_only") is not True:
        raise ValueError("Research report required")

    if report.get("fixture_mode") is not True:
        raise PermissionError(
            "Only fixture reports may be saved"
        )

    for flag in (
        "historical_data_certified",
        "economic_acceptance",
        "production_approved",
        "paper_trading_approved",
        "live_trading_approved",
    ):

        if report.get(flag) is not False:
            raise ValueError(
                f"Unexpected report authorization: {flag}"
            )

    unsigned = dict(report)

    expected = unsigned.pop(
        "result_fingerprint",
        None,
    )

    if expected != fingerprint(unsigned):
        raise ValueError(
            "Report fingerprint mismatch"
        )

    path = Path(destination)

    payload = canonical_bytes(report) + b"\n"

    with path.open("xb") as handle:
        handle.write(payload)

    return ArtifactFingerprint(
        str(path),
        file_sha256(path),
    )


if __name__ == "__main__":

    print(
        "LOCKED: research workflow requires "
        "explicit synthetic fixture inputs."
    )

    raise SystemExit(1)
