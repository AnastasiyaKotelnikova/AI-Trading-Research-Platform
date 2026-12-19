"""O6-D fixed evaluation calendar and synthetic execution.

No network requests, market-data acquisition, model loading,
operational execution or configuration authorization.
"""

from collections.abc import Mapping
from copy import deepcopy

import exchange_calendars as xcals

from app.position_sizing import CapitalProtectionLimits

from app.research_benchmark_sensitivity import scenario_costs

from app.research_exchange_calendar import (
    EXCHANGE,
    canonical_date,
    get_exchange_sessions,
)

from app.research_portfolio_scheduler import (
    Candidate,
    PortfolioConfig,
    run_portfolio,
)

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)


SCOPE = "SYNTHETIC_FIXTURE_ONLY"

INTERIM_SESSIONS = 60
FINAL_SESSIONS = 120

MINIMUM_INTERIM_CAPTURED = 57
MINIMUM_FINAL_CAPTURED = 114

WARMUP_SESSIONS = 50

PRICE_BASIS = "AS_TRADED_UNADJUSTED"

ACTION_STATUS = "SYNTHETIC_COMPLETE_VERIFIED_ACTIONS"


def _require_fixture(fixture_mode):

    if fixture_mode is not True:
        raise PermissionError(
            "Synthetic fixture mode required"
        )


def _flags():

    return {
        **{
            field: False
            for field in AUTHORIZATION_FIELDS
        },
        "fixture_mode": True,
        "research_only": True,
        "operational_authorization": False,
        "execution_authorized": False,
        "observation_clock_started": False,
        "evaluation_complete": False,
        "authorization_gates": {
            gate: False
            for gate in "ABCDEFG"
        },
    }


def build_fixed_evaluation_calendar(
    start,
    *,
    fixture_mode=False,
):

    _require_fixture(fixture_mode)

    canonical_date(start)

    calendar = xcals.get_calendar(EXCHANGE)

    if not calendar.is_session(start):
        raise ValueError(
            "Evaluation start must be an exchange session"
        )

    try:

        end = calendar.session_offset(
            start,
            FINAL_SESSIONS - 1,
        ).date().isoformat()

        warmup_start = calendar.session_offset(
            start,
            -WARMUP_SESSIONS,
        ).date().isoformat()

        warmup_end = calendar.session_offset(
            start,
            -1,
        ).date().isoformat()

    except (ValueError, IndexError) as exc:

        raise ValueError(
            "Insufficient local calendar coverage"
        ) from exc

    sessions = get_exchange_sessions(
        start,
        end,
    )

    warmup = get_exchange_sessions(
        warmup_start,
        warmup_end,
    )

    if len(sessions) != FINAL_SESSIONS:
        raise ValueError(
            "Unexpected evaluation calendar length"
        )

    if len(warmup) != WARMUP_SESSIONS:
        raise ValueError(
            "Unexpected warmup calendar length"
        )

    schedule = [
        {
            "session": session,
            "ordinal": index,
            "opens_at": calendar.session_open(
                session
            ).isoformat(),
            "closes_at": calendar.session_close(
                session
            ).isoformat(),
        }
        for index, session in enumerate(
            sessions,
            start=1,
        )
    ]

    result = {
        "schema_version": "1.0",
        "scope": SCOPE,
        "exchange": EXCHANGE,
        "calendar_package": "exchange_calendars",
        "calendar_package_version": xcals.__version__,
        "start_session": sessions[0],
        "interim_session": sessions[59],
        "final_session": sessions[-1],
        "sessions": list(sessions),
        "warmup_sessions": list(warmup),
        "schedule": schedule,
        "interim_session_count": INTERIM_SESSIONS,
        "final_session_count": FINAL_SESSIONS,
        "minimum_interim_captured": (
            MINIMUM_INTERIM_CAPTURED
        ),
        "minimum_final_captured": (
            MINIMUM_FINAL_CAPTURED
        ),
        "minimum_coverage_fraction": 0.95,
        "selective_extension_allowed": False,
        "favorable_early_stopping_allowed": False,
        "post_evaluation_tail_allowed": False,
        "final_session_new_entries_allowed": False,
        "final_session_liquidation": True,
        "forced_exit_outcome": "FORCED_FINAL_EXIT",
        "actual_evaluation_dates_approved": False,
        **_flags(),
    }

    result["calendar_fingerprint"] = (
        protocol_fingerprint(result)
    )

    return result


def verify_fixed_evaluation_calendar(
    plan,
    expected_fingerprint,
    *,
    fixture_mode=False,
):

    _require_fixture(fixture_mode)

    if not isinstance(plan, Mapping):
        raise ValueError("Calendar mapping required")

    supplied = deepcopy(dict(plan))

    fingerprint = supplied.pop(
        "calendar_fingerprint",
        None,
    )

    if (
        not expected_fingerprint
        or fingerprint != expected_fingerprint
        or protocol_fingerprint(supplied) != fingerprint
    ):
        raise ValueError("Calendar fingerprint mismatch")

    rebuilt = build_fixed_evaluation_calendar(
        plan["start_session"],
        fixture_mode=True,
    )

    if rebuilt != plan:
        raise ValueError(
            "Calendar reconstruction mismatch"
        )

    return tuple(rebuilt["sessions"])


def capture_coverage(
    plan,
    expected_fingerprint,
    captured_sessions,
    missing_reasons,
    *,
    fixture_mode=False,
):

    _require_fixture(fixture_mode)

    sessions = verify_fixed_evaluation_calendar(
        plan,
        expected_fingerprint,
        fixture_mode=True,
    )

    captured = tuple(captured_sessions)

    if len(set(captured)) != len(captured):
        raise ValueError(
            "Duplicate captured session"
        )

    if not set(captured).issubset(sessions):
        raise ValueError(
            "Captured session outside fixed calendar"
        )

    if not isinstance(missing_reasons, Mapping):
        raise ValueError("Missing reasons mapping required")

    missing = set(sessions) - set(captured)

    if set(missing_reasons) != missing:
        raise ValueError(
            "Incomplete capture/missing-session inventory"
        )

    if any(
        not isinstance(reason, str)
        or not reason.strip()
        for reason in missing_reasons.values()
    ):
        raise ValueError("Missing-session reason required")

    interim_count = len(
        set(captured) & set(sessions[:INTERIM_SESSIONS])
    )

    final_count = len(captured)

    return {
        "interim_captured": interim_count,
        "interim_planned": INTERIM_SESSIONS,
        "interim_coverage": interim_count / INTERIM_SESSIONS,
        "interim_coverage_met": (
            interim_count >= MINIMUM_INTERIM_CAPTURED
        ),
        "final_captured": final_count,
        "final_planned": FINAL_SESSIONS,
        "final_coverage": final_count / FINAL_SESSIONS,
        "final_coverage_met": (
            final_count >= MINIMUM_FINAL_CAPTURED
        ),
        "missing_sessions": [
            {
                "session": session,
                "reason": missing_reasons[session],
            }
            for session in sessions
            if session in missing
        ],
        "scope": SCOPE,
        **_flags(),
    }


def approved_fixture_portfolio_configuration(
    slippage_bps=10,
):

    config = PortfolioConfig(
        starting_capital=7000.0,
        max_positions=5,
        allocation_pct=20.0,
        hold_sessions=10,
        stop_pct=5.0,
        target_pct=10.0,
        round_trip_cost_pct=0.0,
        execution_costs=scenario_costs(slippage_bps),
    )

    limits = CapitalProtectionLimits(
        max_positions=5,
        max_position_pct=20.0,
        max_trade_risk_pct=1.0,
        max_portfolio_risk_pct=5.0,
        max_exposure_pct=90.0,
        max_sector_pct=40.0,
    )

    return config, limits


def run_fixed_evaluation_portfolio(
    *,
    plan,
    expected_calendar_fingerprint,
    candidates,
    bars,
    captured_sessions,
    missing_reasons,
    candidate_sectors,
    approved_candidates,
    corporate_actions=(),
    price_basis=None,
    corporate_action_status=None,
    slippage_bps=10,
    fixture_mode=False,
):

    _require_fixture(fixture_mode)

    if price_basis != PRICE_BASIS:
        raise ValueError(
            "As-traded unadjusted prices required"
        )

    if corporate_action_status != ACTION_STATUS:
        raise ValueError(
            "Complete synthetic action declaration required"
        )

    sessions = verify_fixed_evaluation_calendar(
        plan,
        expected_calendar_fingerprint,
        fixture_mode=True,
    )

    captured_sessions = tuple(captured_sessions)

    coverage = capture_coverage(
        plan,
        expected_calendar_fingerprint,
        captured_sessions,
        missing_reasons,
        fixture_mode=True,
    )

    candidates = tuple(candidates)

    for item in candidates:

        if not isinstance(item, Candidate):
            raise TypeError("Candidate required")

        if item.signal_date not in captured_sessions:
            raise ValueError(
                "Signal lacks contemporaneous fixture capture"
            )

    identities = {
        (item.symbol, item.signal_date)
        for item in candidates
    }

    if (
        not isinstance(approved_candidates, Mapping)
        or set(approved_candidates) != identities
    ):
        raise ValueError(
            "Candidate approval inventory mismatch"
        )

    if not isinstance(bars, Mapping):
        raise ValueError("Execution bar mapping required")

    for key in bars:

        if (
            not isinstance(key, tuple)
            or len(key) != 2
            or key[1] not in sessions
        ):
            raise ValueError(
                "Execution bar outside fixed calendar"
            )

    config, limits = (
        approved_fixture_portfolio_configuration(
            slippage_bps
        )
    )

    engine = run_portfolio(
        sessions,
        candidates,
        bars,
        config,
        corporate_actions=corporate_actions,
        price_basis=price_basis,
        capital_limits=limits,
        candidate_sectors=candidate_sectors,
        approved_candidates=approved_candidates,
        fixed_evaluation_boundary=True,
        boundary_fixture_mode=True,
    )

    complete = engine["status"] == "COMPLETE"

    if complete:

        if engine["open_positions"]:
            raise RuntimeError(
                "Final positions not liquidated"
            )

        if [
            row["Date"]
            for row in engine["equity_curve"]
        ] != list(sessions):
            raise RuntimeError(
                "Execution escaped fixed calendar"
            )

        if any(
            trade["entry_date"] >= sessions[-1]
            for trade in engine["completed"]
        ):
            raise RuntimeError(
                "Final-session entry violation"
            )

    return {
        "status": (
            "SYNTHETIC_FIXED_EXECUTION_COMPLETE"
            if complete
            else "SYNTHETIC_FIXED_EXECUTION_BLOCKED"
        ),
        "scope": SCOPE,
        "calendar_fingerprint": (
            expected_calendar_fingerprint
        ),
        "execution_sessions": list(sessions),
        "execution_complete": complete,
        "capture_coverage": coverage,
        "engine_result": engine,
        "approved_portfolio_parameter_values_used": True,
        "regulatory_fee_schedule_resolved": False,
        **_flags(),
    }
