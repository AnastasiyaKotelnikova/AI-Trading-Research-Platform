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

from datetime import datetime

from app.research_prospective_protocol import (
    protocol_fingerprint,
)


from app.research_bound_execution import (
    SCOPE,
    _require_fixture, _candidate_inventory,
    _verify_signal_prices, _coverage_inputs, _cash_reference,
)
from app.research_fidelity_fixed_evaluation import market_reference
from app.research_fidelity_execution_costs import scenario_costs
from app.research_fidelity_configuration import verify_fee_configuration
from app.research_option_b_fidelity_v2 import run_option_b_portfolio, FEE
from app.research_option_b_binding_v2 import FLAGS
from app.research_option_b_evidence_v2 import bind_evidence, _anchor
from app.research_option_b_security_history_v2 import review_security_history
from app.research_independent_calendar_v1 import fingerprint

VERSION = "OPTION_B_O5D_FIDELITY_V2"


def _project(replay, history, context):
    """Collapse only reviewed, aligned windows using the latest availability."""
    manifest = history["manifest"]
    parent = context["result"]["manifest"]
    requests = replay["signal_requests"]
    if (protocol_fingerprint(manifest) != history["history_fingerprint"]
            or manifest["binding"] != context["expected_pin"]
            or set(manifest["reports"]) != set(requests)):
        raise ValueError("Security report inventory mismatch")
    projected, symbols = {}, {}
    for day, req in requests.items():
        reports = manifest["reports"][day]
        ids = {s.security_id: s.ticker for s in req["securities"]}
        if (not ids or set(ids) != set(reports) or len(ids) != len(req["securities"])
                or len(set(ids.values())) != len(ids)):
            raise ValueError("Ambiguous security inventory")
        decision = req["decision_at"].isoformat()
        i = parent["evaluation_sessions"].index(day)
        window = (parent["warmup_sessions"] + parent["evaluation_sessions"])[i+1:i+51]
        merged = []
        for key in sorted(ids):
            item = reports[key]
            report = item["report"]
            rows = report["declarations"]
            if (fingerprint(report) != item["history_fingerprint"]
                    or report["binding"] != context["expected_pin"]
                    or report["calendar"] != parent["calendar"]
                    or report["snapshot"] != parent["snapshot"]
                    or report["session"] != day or report["decision"] != decision
                    or report["purpose"] != "INDICATOR_INITIALIZATION"
                    or report["operational_authorization"] is not False
                    or report["shared_warmup_qualified"] is not False
                    or len(rows) != 50 or [row["session"] for row in rows] != window):
                raise ValueError("Misaligned security report")
            for j, row in enumerate(rows):
                stamp = datetime.fromisoformat(row["available_at"])
                if (row["independent"] is not True or row["holdout"] is not False
                        or stamp.utcoffset() is None or stamp > req["decision_at"]):
                    raise ValueError("Ineligible security report")
                if j == len(merged):
                    merged.append(dict(row))
                elif stamp > datetime.fromisoformat(merged[j]["available_at"]):
                    merged[j] = dict(row)
        projected[day] = dict(decision=decision, rows=merged)
        symbols[day] = set(ids.values())
    return projected, symbols


def _execute(
    *,
    context, projected, symbols,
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

    if any(c.symbol not in symbols.get(c.signal_date, ()) for c in candidates):
        raise ValueError("Candidate without reviewed history")
    declarations = {c.signal_date: projected[c.signal_date] for c in candidates}
    result = run_option_b_portfolio(
        **context,
        historical_declarations=deepcopy(declarations),
        expected_fee_configuration_fingerprint=FEE,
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

    summary = result["summary"]
    if (protocol_fingerprint(summary) != result["summary_fingerprint"]
            or summary["binding_fingerprint"] != context["expected_binding_fingerprint"]
            or summary["calendar_fingerprint"] != context["expected_calendar_fingerprint"]
            or summary["slippage_bps"] != bps
            or summary["operational_authorization"] is not False
            or set(summary["history_fingerprints"]) != set(declarations)):
        raise ValueError("Fidelity summary mismatch")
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
    binding_result, candidate, candidate_pin, binding, binding_pin,
    consumers, consumers_pin, root, expected_calendar_fingerprint,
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

    for pin in (candidate_pin, binding_pin, consumers_pin, expected_calendar_fingerprint,
                expected_binding_fingerprint, expected_history_fingerprint,
                expected_snapshot_fingerprint, expected_head_fingerprint,
                expected_fixture_input_fingerprint):
        _anchor(pin)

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

    shared = dict(candidate=candidate, candidate_pin=candidate_pin, binding=binding,
                  binding_pin=binding_pin, consumers=consumers, consumers_pin=consumers_pin,
                  root=root)
    context = dict(**shared, result=binding_result, expected_pin=expected_binding_fingerprint,
                   fixture_mode=True)
    evidence = bind_evidence(**context, capture_path=capture_path,
                             expected_snapshot_fingerprint=expected_snapshot_fingerprint,
                             expected_head_fingerprint=expected_head_fingerprint)
    parent = binding_result["manifest"]
    plan = consumers["option_b_candidate_calendar"]
    sessions = tuple(plan["sessions"])
    if (len(sessions) != 120 or list(sessions) != parent["evaluation_sessions"]
            or list(sessions) != candidate["o7_evaluation"]
            or parent["synthetic_only"] is not True
            or any(parent.get(k) is not False for k in FLAGS)
            or plan["calendar_fingerprint"] != expected_calendar_fingerprint
            or parent["calendar"] != expected_calendar_fingerprint
            or fee_configuration["parent_binding_fingerprint"] != parent["parent_binding"]
            or list(COST_SCENARIOS) != parent["cost_scenarios"]
            or list(RANDOM_SEEDS) != parent["random_seeds"]):
        raise ValueError("Option B configuration mismatch")
    replay = evidence["replay"]
    records = load_configuration_records(fixture_mode=True)
    verify_configuration_records(records, fixture_mode=True)
    history = review_security_history(replay, deepcopy(declarations),
                                      expected_history_fingerprint, bars, **context)
    projected, symbols = _project(replay, history, context)
    portfolio = dict(**shared, binding_result=binding_result,
                     expected_binding_fingerprint=expected_binding_fingerprint,
                     expected_calendar_fingerprint=expected_calendar_fingerprint)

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
                context=portfolio, projected=projected, symbols=symbols,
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
        "calendar_fingerprint": expected_calendar_fingerprint,
        "evidence_fingerprint": evidence["evidence_fingerprint"],
        "security_history_fingerprint": history["history_fingerprint"],
        "projected_history_fingerprint": protocol_fingerprint(projected),
        "actual_historical_eligibility_verified": False,
        "shared_warmup_qualified": False,
        "synthetic_only": True,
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
