"""O6-E anchored synthetic fixed-window portfolio comparisons.

Consumes verified fixture evidence and caller-anchored
execution inputs. No operational collection or trading.
"""

from copy import deepcopy
from statistics import median

from app.research_configuration_binding import (
    EXPECTED_CALENDAR,
    _flags,
    load_configuration_records,
    replay_bound_evidence,
    verify_configuration_records,
)

from app.research_fixed_evaluation import (
    ACTION_STATUS,
    PRICE_BASIS,
    run_fixed_evaluation_portfolio,
)

from app.research_benchmark_integration import (
    _complete_bar_panel,
    _market_prices,
    _portfolio_summary,
    _prepare_benchmarks,
)

from app.research_benchmark_sensitivity import (
    COST_SCENARIOS,
    MARKET_SYMBOLS,
    PRIMARY_COST_BPS,
    PRIMARY_RANDOM_SEED,
    RANDOM_SEEDS,
    fixture_input_fingerprint,
    market_reference,
    rerank_random_candidates,
    scenario_costs,
)

from app.research_execution_integration import (
    _serialize,
)

from app.research_portfolio_scheduler import Candidate

from app.research_prospective_protocol import (
    protocol_fingerprint,
)


SCOPE = "SYNTHETIC_FIXTURE_ONLY"

EXPECTED_BINDING = (
    "02d67633f63e0b93db604e26792444be"
    "7adf845f6fa6e1239a0d8ca1169a458f"
)

EXPECTED_SNAPSHOT = (
    "6b25a7e0e30c82169b7276efd9e8c74d"
    "873be9fe9004fe0153bd5134a5038979"
)

EXECUTED = (
    "MOMENTUM",
    "LIQUIDITY_RANKING",
    "RANDOM_SELECTION",
)


def _require_fixture(value):

    if value is not True:
        raise PermissionError(
            "Synthetic bound execution required"
        )


def _require_anchors(binding, snapshot, head, inputs):

    if binding != EXPECTED_BINDING:
        raise ValueError(
            "Configuration binding anchor mismatch"
        )

    if snapshot != EXPECTED_SNAPSHOT:
        raise ValueError(
            "Protocol snapshot anchor mismatch"
        )

    for name, value in (
        ("Evidence head", head),
        ("Execution inputs", inputs),
    ):

        if (
            type(value) is not str
            or len(value) != 64
            or any(
                ch not in "0123456789abcdef"
                for ch in value
            )
        ):
            raise ValueError(name + " anchor required")


def _candidate_inventory(records):

    result = []

    for envelope in records:

        record = envelope["payload"]

        if record["status"] == "MISSING":
            continue

        if record["status"] != "CAPTURED":
            raise ValueError("Unexpected evidence status")

        if record["corporate_action_status"] not in (
            "FIXTURE_NO_ACTIONS_DECLARED",
            "FIXTURE_ACTIONS_RECORDED",
        ):
            raise ValueError(
                "Unresolved corporate-action evidence"
            )

        for item in record["candidates"]:

            if item["approved"] is not True:
                continue

            result.append(
                Candidate(
                    symbol=item["symbol"],
                    signal_date=record["session"],
                    rank=item["rank"],
                )
            )

    result.sort(
        key=lambda item: (
            item.signal_date,
            item.rank,
            item.symbol,
        )
    )

    identities = {
        (item.symbol, item.signal_date)
        for item in result
    }

    if len(identities) != len(result):
        raise ValueError(
            "Duplicate candidate identity"
        )

    return tuple(result)


def _verify_signal_prices(prepared, bars):

    checked = 0

    for manifest in prepared["session_manifests"]:

        if manifest["status"] == "MISSING":
            continue

        session = manifest["session"]

        for row in manifest["common_pool"]:

            key = (
                row["symbol"],
                session,
            )

            if key not in bars:
                raise ValueError(
                    "Missing common signal close"
                )

            if (
                float(bars[key].close)
                != float(row["raw_close"])
            ):
                raise ValueError(
                    "Signal and execution close mismatch"
                )

            checked += 1

    if checked == 0:
        raise ValueError("No common signal prices verified")

    return checked


def _coverage_inputs(records, sessions):

    if len(records) != len(sessions):
        raise ValueError(
            "Complete fixed-window evidence inventory required"
        )

    captured = []
    missing = {}

    for expected, envelope in zip(
        sessions,
        records,
    ):

        record = envelope["payload"]

        if record["session"] != expected:
            raise ValueError(
                "Evidence session alignment mismatch"
            )

        if record["status"] == "CAPTURED":

            if record["corporate_action_status"] == "UNKNOWN":
                raise ValueError(
                    "Unresolved corporate-action evidence"
                )

            captured.append(expected)

        elif record["status"] == "MISSING":

            reason = record["missing_reason"]

            if not isinstance(reason, str) or not reason.strip():
                raise ValueError("Missing reason required")

            missing[expected] = reason

        else:
            raise ValueError("Unknown session status")

    return tuple(captured), missing


def _execute(
    *,
    plan,
    candidates,
    bars,
    captured,
    missing,
    sectors,
    actions,
    bps,
):

    approvals = {
        (item.symbol, item.signal_date): True
        for item in candidates
    }

    result = run_fixed_evaluation_portfolio(
        plan=plan,
        expected_calendar_fingerprint=EXPECTED_CALENDAR,
        candidates=candidates,
        bars=bars,
        captured_sessions=captured,
        missing_reasons=missing,
        candidate_sectors=sectors,
        approved_candidates=approvals,
        corporate_actions=actions,
        price_basis=PRICE_BASIS,
        corporate_action_status=ACTION_STATUS,
        slippage_bps=bps,
        fixture_mode=True,
    )

    engine = result["engine_result"]

    if (
        result["execution_complete"] is not True
        or engine["status"] != "COMPLETE"
    ):
        raise ValueError(
            "Bound portfolio execution blocked: "
            + engine["status"]
        )

    if engine["open_positions"]:
        raise ValueError("Unliquidated final positions")

    return result


def _cash_reference(sessions, capital):

    return {
        "method": "ZERO_INTEREST_CASH",
        "starting_capital": capital,
        "final_equity": capital,
        "net_return_pct": 0.0,
        "transaction_costs": 0.0,
        "equity_curve": [
            {
                "Date": session,
                "Equity": capital,
            }
            for session in sessions
        ],
    }


def run_bound_execution(
    *,
    capture_path,
    expected_binding_fingerprint,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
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

    _require_anchors(
        expected_binding_fingerprint,
        expected_snapshot_fingerprint,
        expected_head_fingerprint,
        expected_fixture_input_fingerprint,
    )

    bars = deepcopy(dict(bars))
    market_prices = deepcopy(market_prices)
    actions = tuple(deepcopy(corporate_actions))
    market_actions = tuple(deepcopy(market_actions))

    actual_inputs = fixture_input_fingerprint(
        bars=bars,
        market_prices=market_prices,
        market_actions=market_actions,
        market_action_status=market_action_status,
        price_basis=price_basis,
        market_price_basis=market_price_basis,
        corporate_actions=actions,
        fixture_mode=True,
    )

    if actual_inputs != expected_fixture_input_fingerprint:
        raise ValueError(
            "Execution input fingerprint mismatch"
        )

    bound = replay_bound_evidence(
        capture_path=capture_path,
        expected_binding_fingerprint=(
            expected_binding_fingerprint
        ),
        expected_snapshot_fingerprint=(
            expected_snapshot_fingerprint
        ),
        expected_head_fingerprint=(
            expected_head_fingerprint
        ),
        fixture_mode=True,
    )

    if bound["complete_session_inventory"] is not True:
        raise ValueError(
            "Complete 120-session inventory required"
        )

    replay = bound["replay"]

    binding = bound["binding"]

    records = load_configuration_records(
        fixture_mode=True
    )

    verification = verify_configuration_records(
        records,
        fixture_mode=True,
    )

    plan = records["O6-D"][
        "verified_synthetic_calendar"
    ]

    sessions = tuple(
        verification["evaluation_sessions"]
    )

    if (
        len(sessions) != 120
        or list(sessions)
        != binding["manifest"]["evaluation_sessions"]
    ):
        raise ValueError("Fixed calendar mismatch")

    captured, missing = _coverage_inputs(
        replay["records"],
        sessions,
    )

    declared_action_dates = {
        item["payload"]["session"]
        for item in replay["records"]
        if item["payload"]["status"] == "CAPTURED"
        and item["payload"]["corporate_action_status"]
        == "FIXTURE_ACTIONS_RECORDED"
    }

    actual_action_dates = {
        item.effective_date
        for item in actions
    }

    if actual_action_dates != declared_action_dates:
        raise ValueError(
            "Equity corporate-action declaration mismatch"
        )

    prepared = _prepare_benchmarks(replay)

    if prepared["random_seed"] != PRIMARY_RANDOM_SEED:
        raise ValueError("Bound random seed mismatch")

    if any(
        item.symbol not in prepared["common_symbols"]
        for item in actions
    ):
        raise ValueError(
            "Corporate action outside common universe"
        )

    panel = _complete_bar_panel(
        bars,
        prepared["common_symbols"],
        sessions,
    )

    prices = _market_prices(
        market_prices,
        sessions,
    )

    checked_prices = _verify_signal_prices(
        prepared,
        panel,
    )

    candidates = {
        "MOMENTUM": _candidate_inventory(
            replay["records"]
        ),
    }

    for name in (
        "LIQUIDITY_RANKING",
        "RANDOM_SELECTION",
    ):

        candidates[name] = _candidate_inventory(
            prepared["chains"][name]
        )

    random_base = candidates["RANDOM_SELECTION"]

    random_candidates = {
        seed: rerank_random_candidates(
            random_base,
            seed,
        )
        for seed in RANDOM_SEEDS
    }

    if random_candidates[PRIMARY_RANDOM_SEED] != random_base:
        raise ValueError(
            "Primary random candidate mismatch"
        )

    if {
        (item.symbol, item.signal_date)
        for item in candidates["LIQUIDITY_RANKING"]
    } != {
        (item.symbol, item.signal_date)
        for item in random_base
    }:
        raise ValueError(
            "Benchmark candidate universes differ"
        )

    capital = float(
        records["O6-A"]["portfolio"]["starting_capital"]
    )

    scenarios = {}
    coverage = None

    for bps in COST_SCENARIOS:

        executions = {}
        references = {}
        returns = {}
        curves = {}
        ensemble = []

        def execute(items):

            return _execute(
                plan=plan,
                candidates=items,
                bars=panel,
                captured=captured,
                missing=missing,
                sectors=prepared["sectors"],
                actions=actions,
                bps=bps,
            )

        for name in (
            "MOMENTUM",
            "LIQUIDITY_RANKING",
        ):

            output = execute(candidates[name])

            if coverage is None:
                coverage = output["capture_coverage"]

            elif output["capture_coverage"] != coverage:
                raise ValueError("Coverage mismatch")

            executions[name] = output["engine_result"]

        for seed in RANDOM_SEEDS:

            output = execute(
                random_candidates[seed]
            )

            if output["capture_coverage"] != coverage:
                raise ValueError(
                    "Random benchmark coverage mismatch"
                )

            engine = output["engine_result"]

            net, curve = _portfolio_summary(
                engine,
                sessions,
                capital,
            )

            ensemble.append({
                "seed": seed,
                "net_return_pct": net,
                "completed_trades": len(
                    engine["completed"]
                ),
                "forced_exit_count": engine[
                    "forced_exit_count"
                ],
                "candidate_fingerprint": (
                    protocol_fingerprint(
                        _serialize(
                            random_candidates[seed]
                        )
                    )
                ),
                "equity_fingerprint": (
                    protocol_fingerprint(curve)
                ),
            })

            if seed == PRIMARY_RANDOM_SEED:
                executions["RANDOM_SELECTION"] = engine

        for name, engine in executions.items():

            returns[name], curves[name] = (
                _portfolio_summary(
                    engine,
                    sessions,
                    capital,
                )
            )

        for symbol in MARKET_SYMBOLS:

            reference = market_reference(
                symbol=symbol,
                sessions=sessions,
                prices=prices[symbol],
                starting_capital=capital,
                costs=scenario_costs(bps),
                actions=[
                    action
                    for action in market_actions
                    if action.symbol == symbol
                ],
                price_basis=market_price_basis,
                action_status=market_action_status,
                fixture_mode=True,
            )

            references[symbol] = reference

        references["CASH"] = _cash_reference(
            sessions,
            capital,
        )

        for name, reference in references.items():

            returns[name] = reference["net_return_pct"]

            curves[name] = reference["equity_curve"]

        for name, curve in curves.items():

            if [
                row["Date"]
                for row in curve
            ] != list(sessions):

                raise ValueError(
                    "Portfolio calendar mismatch: " + name
                )

        values = [
            item["net_return_pct"]
            for item in ensemble
        ]

        scenario = {
            "slippage_bps_per_side": bps,
            "execution_cost_configuration": (
                _serialize(scenario_costs(bps))
            ),
            "portfolio_returns_pct": returns,
            "benchmark_excess_return_pp": {
                name: returns["MOMENTUM"] - value
                for name, value in returns.items()
                if name != "MOMENTUM"
            },
            "equity_curves": curves,
            "executions": _serialize(executions),
            "market_references": references,
            "random_ensemble": {
                "primary_seed": PRIMARY_RANDOM_SEED,
                "seed_count": len(ensemble),
                "members": ensemble,
                "median_net_return_pct": median(values),
                "minimum_net_return_pct": min(values),
                "maximum_net_return_pct": max(values),
                "descriptive_only": True,
                "favorable_seed_selection_allowed": False,
            },
        }

        scenario["scenario_fingerprint"] = (
            protocol_fingerprint(scenario)
        )

        scenarios[str(bps)] = scenario

    manifest = {
        "scope": SCOPE,
        "binding_fingerprint": (
            expected_binding_fingerprint
        ),
        "snapshot_fingerprint": (
            expected_snapshot_fingerprint
        ),
        "head_fingerprint": expected_head_fingerprint,
        "fixture_input_fingerprint": actual_inputs,
        "replay_fingerprint": replay[
            "replay_fingerprint"
        ],
        "calendar_fingerprint": EXPECTED_CALENDAR,
        "execution_sessions": list(sessions),
        "starting_capital": capital,
        "common_symbols": sorted(
            prepared["common_symbols"]
        ),
        "verified_signal_prices": checked_prices,
        "captured_sessions": list(captured),
        "missing_sessions": missing,
        "derived_heads": prepared["heads"],
        "candidate_fingerprints": {
            name: protocol_fingerprint(
                _serialize(items)
            )
            for name, items in candidates.items()
        },
        "cost_scenarios": list(COST_SCENARIOS),
        "primary_cost_bps": PRIMARY_COST_BPS,
        "random_seeds": list(RANDOM_SEEDS),
        "post_evaluation_tail_sessions": 0,
        "fixed_evaluation_boundary": True,
    }

    result = {
        "status": (
            "SYNTHETIC_BOUND_EXECUTION_COMPLETE"
        ),
        "scope": SCOPE,
        "manifest": manifest,
        "manifest_fingerprint": protocol_fingerprint(
            manifest
        ),
        "scenarios": scenarios,
        "primary_scenario": str(PRIMARY_COST_BPS),
        "capture_coverage": coverage,
        "coverage_requirements_met": (
            coverage["interim_coverage_met"]
            and coverage["final_coverage_met"]
        ),
        "synthetic_execution_complete": True,
        "regulatory_fee_schedule_resolved": False,
        "empirical_execution_costs_verified": False,
        "economic_assessment_complete": False,
        "limitations": [
            "SYNTHETIC_FIXTURE_ONLY",
            "REGULATORY_FEES_UNRESOLVED",
            "EMPIRICAL_SLIPPAGE_UNCALIBRATED",
            "STATISTICAL_DECISION_RULES_PENDING",
            "NO_OPERATIONAL_AUTHORIZATION",
        ],
        **_flags(),
    }

    result["result_fingerprint"] = (
        protocol_fingerprint(result)
    )

    return result
