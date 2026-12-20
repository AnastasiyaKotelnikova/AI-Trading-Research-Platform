"""Offline corporate-action quarantine policy.

Classification only. Does not authorize signals, collection,
portfolio execution or changes to the frozen configuration.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class QuarantineDecision:
    blocked_symbols: tuple
    blocked_batches: tuple
    blocked_benchmarks: tuple
    blocked_portfolios: tuple
    evidence: tuple
    operational_authorized: bool = False
    completeness_certified: bool = False


def classify_action_quarantine(
    events,
    *,
    batch_symbols,
    benchmark_symbols=(),
    open_positions=None,
    coverage_verified=False,
    fixture_mode=False,
):
    if fixture_mode is not True:
        raise PermissionError("Offline fixture mode required")

    if type(coverage_verified) is not bool:
        raise ValueError("Explicit coverage status required")

    if open_positions is None:
        open_positions = {}

    batches = {}

    for batch, symbols in batch_symbols.items():
        if not isinstance(batch, str) or not batch:
            raise ValueError("Invalid batch identifier")

        if isinstance(symbols, str):
            raise ValueError("Expected symbol collection")

        members = frozenset(symbols)

        if not members or any(
            not isinstance(s, str) or not s
            for s in members
        ):
            raise ValueError("Invalid batch membership")

        batches[batch] = members

    benchmarks = frozenset(benchmark_symbols)

    blocked_symbols = set()
    blocked_batches = set()
    evidence = []

    for event in events:
        batch = event["batch"]

        if batch not in batches:
            raise ValueError("Unknown action batch")

        symbol = event.get("symbol")
        issue = event.get("issue")
        verified = event.get("verified") is True

        if (
            isinstance(symbol, str)
            and symbol in batches[batch]
            and issue is None
            and verified
            and event.get("identity_verified") is True
            and event.get("kind") in (
                "CASH_DIVIDEND", "STOCK_SPLIT"
            )
        ):
            continue

        reason = issue or "UNVERIFIED_OR_UNSUPPORTED_ACTION"

        if (
            isinstance(symbol, str)
            and symbol in batches[batch]
            and event.get("identity_verified") is True
            and issue != "UNRESOLVED_ACTION_SYMBOL"
        ):
            blocked_symbols.add(symbol)
            scope = "SECURITY"
        else:
            blocked_batches.add(batch)
            blocked_symbols.update(batches[batch])
            scope = "BATCH"

        evidence.append((
            batch,
            event.get("event_id"),
            symbol,
            reason,
            scope,
        ))

    if not coverage_verified:
        for batch, symbols in batches.items():
            blocked_batches.add(batch)
            blocked_symbols.update(symbols)
            evidence.append((
                batch, None, None,
                "COVERAGE_UNVERIFIED", "BATCH"
            ))

    blocked_portfolios = {
        portfolio
        for portfolio, positions in open_positions.items()
        if blocked_symbols.intersection(positions)
    }

    return QuarantineDecision(
        blocked_symbols=tuple(sorted(blocked_symbols)),
        blocked_batches=tuple(sorted(blocked_batches)),
        blocked_benchmarks=tuple(sorted(
            benchmarks.intersection(blocked_symbols)
        )),
        blocked_portfolios=tuple(sorted(blocked_portfolios)),
        evidence=tuple(evidence),
    )
