"""Fixture-only acquisition-bound quarantine decisions."""

from dataclasses import asdict
from copy import deepcopy

from app.research_action_quarantine import (
    classify_action_quarantine,
)
from app.research_prospective_capture_workflow import (
    replay_research_acquisition,
    protocol_fingerprint,
)


def evaluate_acquisition_quarantine(
    bundle,
    *,
    expected_fingerprint,
    benchmark_symbols=(),
    open_positions=None,
    fixture_mode=False,
):
    if fixture_mode is not True:
        raise PermissionError("Offline fixture mode required")

    replay = replay_research_acquisition(
        bundle,
        expected_fingerprint=expected_fingerprint,
        fixture_mode=True,
    )

    if replay["acquisition_replay_verified"] is not True:
        raise ValueError("Acquisition replay required")

    report = bundle["report"]
    batches = {}
    events = []
    inventory = []

    for request_id, item in sorted(report["reports"].items()):
        if item["kind"] != "actions":
            continue

        batches[request_id] = tuple(item["symbols"])

        for original in item["events"]:
            candidate = original.get("candidate") or {}

            events.append({
                "batch": request_id,
                "symbol": original.get("symbol"),
                "event_id": original.get("event_id"),
                "issue": original.get("issue"),
                "kind": candidate.get("kind"),
                "verified": False,
                "identity_verified": False,
            })

            inventory.append({
                "request_id": request_id,
                "event": deepcopy(original),
            })

    if not batches:
        raise ValueError("Missing corporate-action inventory")

    def validated_symbols(values):
        if not isinstance(values, (list, tuple, set, frozenset)):
            raise ValueError("Invalid symbol collection")

        if any(type(s) is not str or not s.strip()
               or s != s.strip() for s in values):
            raise ValueError("Invalid restriction symbol")

        return tuple(sorted(set(values)))

    benchmarks = validated_symbols(benchmark_symbols)

    if open_positions is None:
        open_positions = {}

    if type(open_positions) is not dict:
        raise ValueError("Invalid open-position inventory")

    positions = {}

    for portfolio, symbols in open_positions.items():
        if type(portfolio) is not str or not portfolio.strip():
            raise ValueError("Invalid portfolio identifier")

        positions[portfolio] = validated_symbols(symbols)

    acquired = set().union(*map(set, batches.values()))

    required = set(benchmarks)

    for symbols in positions.values():
        required.update(symbols)

    uncovered = required - acquired

    if uncovered:
        if "UNACQUIRED_RESTRICTIONS" in batches:
            raise ValueError("Reserved restriction batch identifier")

        batches["UNACQUIRED_RESTRICTIONS"] = tuple(sorted(uncovered))

    decision = classify_action_quarantine(
        events,
        batch_symbols=batches,
        benchmark_symbols=benchmarks,
        open_positions=positions,
        coverage_verified=False,
        fixture_mode=True,
    )

    result = {
        "schema": "O7_ACQUISITION_QUARANTINE_V1",
        "acquisition_fingerprint": expected_fingerprint,
        "action_inventory": inventory,
        "action_event_count": len(inventory),
        "decision": asdict(decision),
        "restriction_inputs": {
            "benchmark_symbols": benchmarks,
            "open_positions": positions,
        },
        "unacquired_restriction_symbols": tuple(sorted(uncovered)),
        "comparative_evaluation_authorized": False,
        "portfolio_valuation_authorized": False,
        "portfolio_execution_authorized": False,
        "eligible_symbols": [],
        "identity_verified": False,
        "corporate_action_completeness_verified": False,
        "signal_eligibility_certified": False,
        "operational_authorization": False,
        "observation_clock_started": False,
    }

    return {
        "report": result,
        "report_fingerprint": protocol_fingerprint(result),
    }
