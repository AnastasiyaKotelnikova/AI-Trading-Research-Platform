'''Synthetic prospective execution input adapter.

Reuses accepted prospective evidence verification and
existing research execution configuration.

Does not execute backtests or authorize operational use.
'''

import csv
import io

from collections.abc import Mapping
from decimal import Decimal
from hashlib import sha256

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)

from app.research_prospective_workflow import (
    prepare_prospective_evaluation,
)

from app.research_portfolio_scheduler import (
    PortfolioConfig,
    Candidate,
)

from app.position_sizing import CapitalProtectionLimits

from app.research_execution_costs import ExecutionCostConfig

from app.research_exchange_calendar import (
    build_execution_sessions,
)


EVIDENCE_SCOPE = "SYNTHETIC_FIXTURE_ONLY"


def percentage(value):
    return float(Decimal(str(value)) * Decimal("100"))


def prepare_execution_inputs(
    *,
    snapshot,
    records,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    candidate_sectors,
    fixture_mode=False,
):
    '''Return engine-compatible inputs without execution.'''

    if fixture_mode is not True:
        raise ValueError("Synthetic fixture mode required")

    preparation = prepare_prospective_evaluation(
        snapshot=snapshot,
        records=records,
        expected_snapshot_fingerprint=
            expected_snapshot_fingerprint,
        expected_head_fingerprint=
            expected_head_fingerprint,
        fixture_mode=True,
    )

    manifest = preparation["manifest"]

    execution = manifest["execution_configuration"]

    if execution["entry_delay_sessions"] != 1:
        raise ValueError(
            "Existing engine requires next-session entry"
        )

    if execution["leverage"] is not False:
        raise ValueError("Leverage prohibited")

    if not isinstance(candidate_sectors, Mapping):
        raise ValueError("Candidate sector mapping required")

    sectors = {}

    for symbol, sector in candidate_sectors.items():

        if (
            not isinstance(symbol, str)
            or not symbol
            or symbol != symbol.strip().upper()
        ):
            raise ValueError("Invalid sector symbol")

        if (
            not isinstance(sector, str)
            or not sector.strip()
        ):
            raise ValueError("Invalid sector classification")

        sectors[symbol] = sector.strip().upper()

    rows = manifest["candidate_manifest"]

    if not rows:
        raise ValueError("No eligible candidate records")

    required_symbols = {
        row["symbol"]
        for row in rows
    }

    missing_sectors = required_symbols - set(sectors)

    if missing_sectors:
        raise ValueError(
            "Missing candidate sectors: "
            + ", ".join(sorted(missing_sectors))
        )

    sectors = {
        symbol: sectors[symbol]
        for symbol in sorted(required_symbols)
    }

    costs = ExecutionCostConfig(
        buy_slippage_bps=Decimal(
            str(execution["slippage_bps"])
        ),
        sell_slippage_bps=Decimal(
            str(execution["slippage_bps"])
        ),
        fixed_order_fee=Decimal(
            str(execution["commission_per_order"])
        ),
    )

    config = PortfolioConfig(
        starting_capital=execution["starting_capital"],
        max_positions=execution["max_positions"],
        allocation_pct=percentage(
            execution["max_position_weight"]
        ),
        hold_sessions=execution["holding_sessions"],
        stop_pct=execution["stop_pct"],
        target_pct=execution["target_pct"],
        round_trip_cost_pct=0.0,
        execution_costs=costs,
    )

    exposure_weight = min(
        Decimal(str(execution["max_total_exposure"])),
        Decimal("1") - Decimal(
            str(execution["minimum_cash_weight"])
        ),
    )

    limits = CapitalProtectionLimits(
        max_positions=execution["max_positions"],
        max_position_pct=percentage(
            execution["max_position_weight"]
        ),
        max_trade_risk_pct=percentage(
            execution["max_trade_risk_weight"]
        ),
        max_portfolio_risk_pct=percentage(
            execution["max_portfolio_risk_weight"]
        ),
        max_exposure_pct=percentage(exposure_weight),
        max_sector_pct=percentage(
            execution["max_sector_weight"]
        ),
    )

    planned_sessions = manifest["planned_sessions"]

    session_manifest = manifest["session_manifest"]

    signal_start = planned_sessions[0]
    signal_end = session_manifest[-1]["session"]

    execution_sessions = tuple(
        build_execution_sessions(
            signal_start,
            signal_end,
            config.hold_sessions,
        )
    )

    session_index = {
        session: index
        for index, session in enumerate(execution_sessions)
    }

    candidates = []
    approvals = {}
    identities = set()

    ordered_rows = sorted(
        rows,
        key=lambda row: (
            row["signal_date"],
            row["rank"],
            row["symbol"],
        ),
    )

    for row in ordered_rows:

        candidate = Candidate(
            symbol=row["symbol"],
            signal_date=row["signal_date"],
            rank=row["rank"],
        )

        identity = (
            candidate.symbol,
            candidate.signal_date,
        )

        if identity in identities:
            raise ValueError("Duplicate candidate identity")

        identities.add(identity)

        if row["approved"] is not True:
            raise ValueError("Unapproved candidate")

        entry_index = (
            session_index[candidate.signal_date] + 1
        )

        if (
            execution_sessions[entry_index]
            != row["earliest_entry_session"]
        ):
            raise ValueError("Entry calendar mismatch")

        approvals[identity] = True

        candidates.append(candidate)

    stream = io.StringIO(newline="")

    writer = csv.writer(
        stream,
        lineterminator="\n",
    )

    writer.writerow(["Symbol", "Date", "Rank"])

    for candidate in candidates:

        writer.writerow([
            candidate.symbol,
            candidate.signal_date,
            candidate.rank,
        ])

    candidate_csv = stream.getvalue().encode("utf-8")

    candidate_sha256 = sha256(
        candidate_csv
    ).hexdigest()

    tail_sessions = [
        session
        for session in execution_sessions
        if session > planned_sessions[-1]
    ]

    configuration_record = {
        "starting_capital": config.starting_capital,
        "max_positions": config.max_positions,
        "allocation_pct": config.allocation_pct,
        "hold_sessions": config.hold_sessions,
        "stop_pct": config.stop_pct,
        "target_pct": config.target_pct,
        "round_trip_cost_pct":
            config.round_trip_cost_pct,
        "buy_slippage_bps":
            str(costs.buy_slippage_bps),
        "sell_slippage_bps":
            str(costs.sell_slippage_bps),
        "fixed_order_fee":
            str(costs.fixed_order_fee),
        "max_position_pct":
            str(limits.max_position_pct),
        "max_trade_risk_pct":
            str(limits.max_trade_risk_pct),
        "max_portfolio_risk_pct":
            str(limits.max_portfolio_risk_pct),
        "max_exposure_pct":
            str(limits.max_exposure_pct),
        "max_sector_pct":
            str(limits.max_sector_pct),
        "minimum_cash_weight":
            execution["minimum_cash_weight"],
    }

    input_record = {
        "manifest_fingerprint":
            preparation["manifest_fingerprint"],
        "snapshot_fingerprint":
            manifest["snapshot_fingerprint"],
        "evidence_head_fingerprint":
            manifest["evidence_head_fingerprint"],
        "candidate_sha256": candidate_sha256,
        "signal_start": signal_start,
        "signal_end": signal_end,
        "execution_sessions":
            list(execution_sessions),
        "candidate_sectors": sectors,
        "approved_candidates": [
            {
                "symbol": symbol,
                "signal_date": session,
                "approved": approved,
            }
            for (symbol, session), approved
            in sorted(approvals.items())
        ],
        "configuration": configuration_record,
        "evidence_scope": EVIDENCE_SCOPE,
    }

    result = {
        "status": "SYNTHETIC_EXECUTION_INPUTS_PREPARED",
        "evidence_scope": EVIDENCE_SCOPE,
        "fixture_mode": True,
        "research_only": True,
        "candidate_count": len(candidates),
        "candidates": tuple(candidates),
        "candidate_csv": candidate_csv,
        "candidate_sha256": candidate_sha256,
        "config": config,
        "capital_limits": limits,
        "candidate_sectors": sectors,
        "approved_candidates": approvals,
        "signal_start": signal_start,
        "signal_end": signal_end,
        "execution_sessions": execution_sessions,
        "post_evaluation_tail_sessions": tail_sessions,
        "input_record": input_record,
        "input_fingerprint":
            protocol_fingerprint(input_record),
        "preparation": preparation,
        "engine_inputs_prepared": True,
        "execution_authorized": False,
        "backtest_executed": False,
        "operationally_ready": False,
        "evaluation_complete": False,
        "authorization_gates": {
            gate: False for gate in "ABCDEFG"
        },
        "limitations": [
            "SYNTHETIC_EVIDENCE_ONLY",
            "PRICE_PROVENANCE_NOT_SUPPLIED",
            "ACTION_PROVENANCE_NOT_SUPPLIED",
            "BENCHMARK_ARTIFACTS_NOT_SUPPLIED",
            "SECTOR_METADATA_NOT_INDEPENDENTLY_VERIFIED",
            "CASH_RESERVE_REPRESENTED_BY_EXPOSURE_LIMIT",
            "STOP_TARGET_USE_ENGINE_REFERENCE_PRICE",
            "FINAL_EVALUATION_TAIL_POLICY_NOT_APPROVED",
            "EXECUTION_COSTS_NOT_EMPIRICALLY_CALIBRATED",
            "OPERATIONAL_EXECUTION_NOT_AUTHORIZED",
        ],
    }

    result.update({
        name: False
        for name in AUTHORIZATION_FIELDS
    })

    return result
