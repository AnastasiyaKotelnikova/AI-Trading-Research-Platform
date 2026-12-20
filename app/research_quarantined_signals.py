"""Offline acquisition-bound pre-ranking eligibility gateway."""

from copy import deepcopy

from app.research_acquisition_quarantine import (
    evaluate_acquisition_quarantine,
)

from app.research_prospective_capture_workflow import (
    _generate,
    protocol_fingerprint,
)


def generate_quarantined_signals(
    *,
    acquisition_bundle,
    expected_acquisition_fingerprint,
    signal_inputs,
    benchmark_symbols=(),
    open_positions=None,
    fixture_mode=False,
):
    if fixture_mode is not True:
        raise PermissionError("Offline fixture mode required")

    required = {
        "histories",
        "universe",
        "signal_session",
        "decision_at",
        "price_basis",
        "liquidity_basis",
    }

    if type(signal_inputs) is not dict or set(signal_inputs) != required:
        raise ValueError("Invalid signal input contract")

    quarantine = evaluate_acquisition_quarantine(
        acquisition_bundle,
        expected_fingerprint=expected_acquisition_fingerprint,
        benchmark_symbols=benchmark_symbols,
        open_positions=open_positions,
        fixture_mode=True,
    )

    report = quarantine["report"]

    original = deepcopy(signal_inputs)
    universe = original["universe"]

    if type(universe) is not dict or set(universe) != {
        "as_of", "available_at", "symbols"
    }:
        raise ValueError("Invalid universe contract")

    symbols = universe["symbols"]

    if type(symbols) is not list:
        raise ValueError("Invalid universe symbols")

    if any(type(s) is not str or not s.strip()
           or s != s.strip() for s in symbols):
        raise ValueError("Invalid universe symbol")

    if len(symbols) != len(set(symbols)):
        raise ValueError("Duplicate universe symbol")

    histories = original["histories"]

    if type(histories) is not dict:
        raise ValueError("Invalid histories")

    if set(histories) - set(symbols):
        raise ValueError("History outside declared universe")

    if report["eligible_symbols"]:
        raise PermissionError("Verified eligibility not implemented")

    blocked = set(report["decision"]["blocked_symbols"])

    assessments = [
        {
            "symbol": symbol,
            "eligible": False,
            "reason": (
                "CORPORATE_ACTION_QUARANTINE"
                if symbol in blocked
                else "NO_VERIFIED_ACQUISITION_ELIGIBILITY"
            ),
        }
        for symbol in sorted(symbols)
    ]

    filtered = deepcopy(original)
    filtered["universe"]["symbols"] = []
    filtered["histories"] = {}

    generated = _generate(filtered)

    if generated["candidates"] or generated["eligible_count"]:
        raise RuntimeError("Quarantine ranking bypass detected")

    result = {
        "schema": "O7_QUARANTINED_SIGNALS_V1",
        "acquisition_fingerprint": expected_acquisition_fingerprint,
        "quarantine": quarantine,
        "original_signal_inputs": original,
        "original_input_fingerprint": protocol_fingerprint(original),
        "ranking_result": generated,
        "candidates": [],
        "assessments": assessments,
        "universe_count": len(symbols),
        "eligible_count": 0,
        "excluded_count": len(symbols),
        "signal_eligibility_certified": False,
        "operational_authorization": False,
        "observation_clock_started": False,
    }

    return {
        "report": result,
        "report_fingerprint": protocol_fingerprint(result),
    }
