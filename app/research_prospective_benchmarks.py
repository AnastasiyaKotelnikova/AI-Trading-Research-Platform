"""Synthetic prospective benchmark candidate selection.

Reuses the accepted signal generator for point-in-time
validation and common eligibility calculations.

No market data acquisition, portfolio execution, model
training or operational authorization is performed.
"""

from collections.abc import Mapping
from hashlib import sha256

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)

from app.research_prospective_signals import (
    generate_prospective_signals,
    PRICE_BASIS,
    LIQUIDITY_BASIS,
    MINIMUM_PRICE,
    MINIMUM_DOLLAR_VOLUME,
    WARMUP_SESSIONS,
    LIQUIDITY_SESSIONS,
    _day,
    _timestamp,
)


BENCHMARK_NAMES = (
    "LIQUIDITY_RANKING",
    "RANDOM_SELECTION",
)

RANDOM_ALGORITHM = "SHA256_SEED_SESSION_SYMBOL_V1"

EVIDENCE_SCOPE = "SYNTHETIC_FIXTURE_ONLY"


def _validate_seed(seed):

    if type(seed) is not int:
        raise ValueError("Integer random seed required")

    if not 0 <= seed <= 2**64 - 1:
        raise ValueError("Random seed outside uint64 range")

    return seed


def _reject_unavailable_observations(
    histories,
    signal_session,
    decision_at,
):

    if not isinstance(histories, Mapping):
        raise ValueError("Histories must be a mapping")

    session = _day(signal_session)
    decision = _timestamp(decision_at)

    for rows in histories.values():

        if type(rows) is not list:
            raise ValueError("History must be a list")

        for row in rows:

            if not isinstance(row, Mapping):
                raise ValueError("Invalid history row")

            if "session" not in row:
                raise ValueError("Missing history session")

            if _day(row["session"]) > session:
                raise ValueError(
                    "Future observation prohibited"
                )

            if "available_at" not in row:
                raise ValueError(
                    "Missing availability timestamp"
                )

            if _timestamp(row["available_at"]) > decision:
                raise ValueError(
                    "Late observation prohibited"
                )


def _random_key(seed, session, symbol):

    payload = (
        f"{RANDOM_ALGORITHM}|"
        f"{seed}|{session}|{symbol}"
    ).encode("utf-8")

    return sha256(payload).hexdigest()


def _flags():

    return {
        **{
            name: False
            for name in AUTHORIZATION_FIELDS
        },
        "authorization_gates": {
            gate: False for gate in "ABCDEFG"
        },
        "execution_authorized": False,
        "backtest_executed": False,
        "historical_backtest_executed": False,
        "external_data_acquired": False,
    }


def generate_prospective_benchmarks(
    *,
    histories,
    universe,
    signal_session,
    decision_at,
    random_seed,
    price_basis=PRICE_BASIS,
    liquidity_basis=LIQUIDITY_BASIS,
    fixture_mode=False,
):
    """Generate comparable synthetic benchmark rankings."""

    if fixture_mode is not True:
        raise PermissionError(
            "Synthetic benchmark mode required"
        )

    seed = _validate_seed(random_seed)

    _reject_unavailable_observations(
        histories,
        signal_session,
        decision_at,
    )

    signals = generate_prospective_signals(
        histories=histories,
        universe=universe,
        signal_session=signal_session,
        decision_at=decision_at,
        price_basis=price_basis,
        liquidity_basis=liquidity_basis,
        fixture_mode=True,
    )

    common_pool = []
    assessments = []

    for item in signals["assessments"]:

        symbol = item["symbol"]

        assessment = {
            "symbol": symbol,
            "eligible": False,
            "reason": item["reason"],
        }

        if item["reason"] in (
            "INCOMPLETE_SESSION_HISTORY",
            "DATA_NOT_AVAILABLE_AT_DECISION",
        ):
            assessments.append(assessment)
            continue

        raw_price = item["raw_close"]

        dollar_volume = item[
            "average_dollar_volume_20"
        ]

        assessment.update({
            "raw_close": raw_price,
            "average_dollar_volume_20":
                dollar_volume,
        })

        if raw_price < MINIMUM_PRICE:

            assessment["reason"] = (
                "PRICE_BELOW_MINIMUM"
            )

        elif dollar_volume < MINIMUM_DOLLAR_VOLUME:

            assessment["reason"] = (
                "INSUFFICIENT_LIQUIDITY"
            )

        else:

            assessment["eligible"] = True

            assessment["reason"] = (
                "COMMON_BENCHMARK_ELIGIBLE"
            )

            common_pool.append({
                "symbol": symbol,
                "raw_close": raw_price,
                "average_dollar_volume_20":
                    dollar_volume,
            })

        assessments.append(assessment)

    common_pool.sort(
        key=lambda item: item["symbol"]
    )

    common_symbols = {
        item["symbol"]
        for item in common_pool
    }

    if any(
        item["symbol"] not in common_symbols
        for item in signals["candidates"]
    ):
        raise RuntimeError(
            "Strategy and benchmark eligibility mismatch"
        )

    liquidity_order = sorted(
        common_pool,
        key=lambda item: (
            -item["average_dollar_volume_20"],
            item["symbol"],
        ),
    )

    liquidity_candidates = [
        {
            "symbol": item["symbol"],
            "rank": index,
            "score": item[
                "average_dollar_volume_20"
            ],
            "approved": True,
        }
        for index, item in enumerate(
            liquidity_order,
            start=1,
        )
    ]

    random_keys = {
        item["symbol"]: _random_key(
            seed,
            signal_session,
            item["symbol"],
        )
        for item in common_pool
    }

    random_order = sorted(
        common_symbols,
        key=lambda symbol: (
            random_keys[symbol],
            symbol,
        ),
    )

    random_candidates = [
        {
            "symbol": symbol,
            "rank": index,
            "score": float(
                len(random_order) - index + 1
            ),
            "approved": True,
        }
        for index, symbol in enumerate(
            random_order,
            start=1,
        )
    ]

    configuration = {
        "minimum_price": MINIMUM_PRICE,
        "minimum_average_dollar_volume":
            MINIMUM_DOLLAR_VOLUME,
        "warmup_sessions": WARMUP_SESSIONS,
        "liquidity_sessions": LIQUIDITY_SESSIONS,
        "price_basis": PRICE_BASIS,
        "liquidity_basis": LIQUIDITY_BASIS,
        "liquidity_ranking":
            "AVERAGE_DOLLAR_VOLUME_DESC_SYMBOL_ASC",
        "random_algorithm": RANDOM_ALGORITHM,
        "random_seed": seed,
        "random_ranking":
            "HASH_ASC_SYMBOL_ASC",
        "candidate_policy":
            "ALL_COMMON_ELIGIBLE_CANDIDATES",
        "momentum_filter_applied": False,
        "trend_filter_applied": False,
    }

    benchmarks = {
        "LIQUIDITY_RANKING": {
            "candidates": liquidity_candidates,
            "candidate_fingerprint":
                protocol_fingerprint(
                    liquidity_candidates
                ),
        },
        "RANDOM_SELECTION": {
            "candidates": random_candidates,
            "candidate_fingerprint":
                protocol_fingerprint(
                    random_candidates
                ),
            "random_keys": random_keys,
        },
    }

    manifest = {
        "signal_session":
            signals["signal_session"],
        "decision_at":
            signals["decision_at"],
        "earliest_entry_session":
            signals["earliest_entry_session"],
        "signal_input_fingerprint":
            signals["input_fingerprint"],
        "strategy_candidate_fingerprint":
            signals["candidate_fingerprint"],
        "configuration": configuration,
        "common_pool": common_pool,
        "assessments": assessments,
        "benchmarks": benchmarks,
        "evidence_scope": EVIDENCE_SCOPE,
    }

    return {
        "status":
            "SYNTHETIC_BENCHMARKS_GENERATED",
        "signal_session":
            signals["signal_session"],
        "decision_at":
            signals["decision_at"],
        "earliest_entry_session":
            signals["earliest_entry_session"],
        "configuration": configuration,
        "configuration_fingerprint":
            protocol_fingerprint(configuration),
        "signal_input_fingerprint":
            signals["input_fingerprint"],
        "strategy_candidates":
            signals["candidates"],
        "strategy_candidate_fingerprint":
            signals["candidate_fingerprint"],
        "common_pool": common_pool,
        "common_pool_fingerprint":
            protocol_fingerprint(common_pool),
        "common_eligible_count":
            len(common_pool),
        "universe_count":
            signals["universe_count"],
        "excluded_count":
            signals["universe_count"]
            - len(common_pool),
        "assessments": assessments,
        "benchmarks": benchmarks,
        "manifest": manifest,
        "benchmark_fingerprint":
            protocol_fingerprint(manifest),
        "research_only": True,
        "fixture_mode": True,
        "evidence_scope": EVIDENCE_SCOPE,
        "limitations": [
            "SYNTHETIC_INPUTS_ONLY",
            "DECLARED_AVAILABILITY_NOT_CERTIFIED",
            "NO_INDEPENDENT_PROVIDER_CERTIFICATION",
            "SEED_NOT_OPERATIONALLY_FROZEN",
            "NO_BENCHMARK_EXECUTION",
            "NO_ECONOMIC_ACCEPTANCE",
            "CANDIDATE_APPROVAL_IS_FIXTURE_ONLY",
        ],
        **_flags(),
    }
