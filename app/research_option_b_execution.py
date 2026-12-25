"""Option B fee-aware anchored synthetic fixed-window comparisons.

Consumes verified fixture evidence and caller-anchored
execution inputs. No operational collection or trading.
"""

from copy import deepcopy
from statistics import median

from app.research_configuration_binding import (
    _flags,
    load_configuration_records,
    verify_configuration_records,
)

from app.research_fixed_evaluation import (
    ACTION_STATUS,
    PRICE_BASIS,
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
    rerank_random_candidates,
)

from app.research_execution_integration import (
    _serialize,
)

from app.research_portfolio_scheduler import Candidate

from app.research_prospective_protocol import (
    protocol_fingerprint,
)


from app.research_bound_execution import (
    SCOPE, EXECUTED,
    _require_fixture, _candidate_inventory,
    _verify_signal_prices, _coverage_inputs, _cash_reference,
)
from app.research_fidelity_fixed_evaluation import market_reference
from app.research_fidelity_execution_costs import scenario_costs
from app.research_fidelity_configuration import verify_fee_configuration
from app.research_option_b_fidelity import (
    run_option_b_portfolio, BINDING as EXPECTED_BINDING,
    CALENDAR as EXPECTED_CALENDAR, SNAPSHOT as EXPECTED_SNAPSHOT, FEE,
)
from app.research_option_b_binding import build
from app.research_calendar_option_b import build as calendar
from app.research_option_b_history import review
from app.research_evidence_integration import replay_research_evidence

VERSION = "OPTION_B_O5D_FIDELITY_V1"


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


def _history(replay, labels, expected, bars):
    """Require one externally anchored classification per security and session."""
    if type(labels) is not dict or protocol_fingerprint(labels) != expected:
        raise ValueError("History anchor mismatch")
    requests = replay["signal_requests"]
    captured = [r["payload"]["session"] for r in replay["records"]
                if r["payload"]["status"] == "CAPTURED"]
    if not captured or set(labels) != set(captured) or set(requests) != set(captured):
        raise ValueError("History session inventory mismatch")
    for day in captured:
        req = requests[day]
        histories = req["observations_by_security"]
        identities = {s.security_id: s.ticker for s in req["securities"]}
        if (req["signal_session"].isoformat() != day or not histories
                or len(identities) != len(req["securities"])
                or type(labels[day]) is not dict
                or set(labels[day]) != set(histories) or set(histories) != set(identities)):
            raise ValueError("History identity mismatch")
        for security, observations in histories.items():
            flags = labels[day][security]
            if type(flags) is not dict or len(flags) != 50 or len(observations) != 50:
                raise ValueError("Expected 50 history declarations")
            rows = []
            for obs in observations:
                d = obs.session.isoformat()
                item = flags.get(d)
                if (obs.security_id != security or type(item) is not dict
                        or set(item) != {"independent", "holdout"}):
                    raise ValueError("Invalid security or history label")
                bar = bars.get((identities[security], d))
                if bar is not None and float(bar.close) != float(obs.raw_close):
                    raise ValueError("Historical close mismatch")
                rows.append(dict(session=d, available_at=obs.available_at.isoformat(), **item))
            review(day, req["decision_at"].isoformat(), rows,
                   purpose="INDICATOR_INITIALIZATION", fixture_mode=True)


def _execute(
    *,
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

    result = run_option_b_portfolio(
        expected_binding_fingerprint=EXPECTED_BINDING,
        expected_fee_configuration_fingerprint=FEE,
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

    result = result["execution"]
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

def run_bound_execution(
    *,
    capture_path,
    declarations,
    expected_history_fingerprint,
    expected_binding_fingerprint,
    expected_fee_configuration_fingerprint,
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
    if expected_fee_configuration_fingerprint != FEE:
        raise ValueError("Unexpected Fidelity anchor")
    fee_configuration = verify_fee_configuration(
        expected_fee_configuration_fingerprint, fixture_mode=True
    )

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

    binding = build(fixture_mode=True)
    plan = calendar(fixture_mode=True)
    sessions = tuple(plan["sessions"])
    if (len(sessions) != 120 or list(sessions) != binding["manifest"]["evaluation_sessions"]
            or plan["calendar_fingerprint"] != EXPECTED_CALENDAR
            or fee_configuration["parent_binding_fingerprint"] != binding["manifest"]["parent_binding"]
            or list(COST_SCENARIOS) != binding["manifest"]["cost_scenarios"]
            or list(RANDOM_SEEDS) != binding["manifest"]["random_seeds"]):
        raise ValueError("Option B configuration mismatch")
    replay = replay_research_evidence(
        path=capture_path, expected_snapshot_fingerprint=EXPECTED_SNAPSHOT,
        expected_head_fingerprint=expected_head_fingerprint, fixture_mode=True)
    if (replay["snapshot"] != binding["snapshot"]
            or replay["supplied_head_anchor_checked"] is not True
            or replay["supplied_snapshot_anchor_checked"] is not True
            or replay["replay_manifest"]["head_fingerprint"] != expected_head_fingerprint
            or protocol_fingerprint(replay["replay_manifest"]) != replay["replay_fingerprint"]):
        raise ValueError("Option B evidence mismatch")
    records = load_configuration_records(fixture_mode=True)
    verify_configuration_records(records, fixture_mode=True)
    _history(replay, deepcopy(declarations), expected_history_fingerprint, bars)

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
                "sell_side_assessment_usd": sum(t["exit_sell_side_assessment"] for t in engine["completed"]),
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
        "version": VERSION,
        "history_fingerprint": expected_history_fingerprint,
        "independent_evidence_verified": False,
        "scope": SCOPE,
        "fee_configuration_fingerprint": expected_fee_configuration_fingerprint,
        "fee_policy": fee_configuration["fee_policy"],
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
            "SYNTHETIC_OPTION_B_FIDELITY_EXECUTION_COMPLETE"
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
        "provisional_sell_side_assessment_applied": True,
        "regulatory_fee_schedule_resolved": False,
        "empirical_execution_costs_verified": False,
        "economic_assessment_complete": False,
        "limitations": [
            "SYNTHETIC_FIXTURE_ONLY",
            "FIDELITY_ASSESSMENT_PROXY_NOT_VERIFIED_ACTUAL_COSTS",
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
