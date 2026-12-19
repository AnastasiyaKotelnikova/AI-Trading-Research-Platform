"""Comparable synthetic prospective benchmark execution.

Original persistent evidence is read-only. Benchmark
chains are derived in memory from verified captured inputs.

No external data acquisition or operational authorization.
"""

from copy import deepcopy
from hashlib import sha256
from math import isfinite
import json

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)

from app.research_prospective_capture import (
    verify_capture_store,
    read_capture_artifact,
)

from app.research_prospective_capture_workflow import (
    replay_capture_workflow,
)

from app.research_prospective_evidence import (
    append_evidence_record,
    verify_evidence_chain,
)

from app.research_prospective_benchmarks import (
    generate_prospective_benchmarks,
    BENCHMARK_NAMES,
)

from app.research_prospective_unified import (
    run_prospective_synthetic_integration,
)


PORTFOLIO_NAMES = (
    "MOMENTUM",
    "LIQUIDITY_RANKING",
    "RANDOM_SELECTION",
)


def _require_fixture(fixture_mode):

    if fixture_mode is not True:
        raise PermissionError(
            "Synthetic benchmark execution required"
        )


def _flags():

    return {
        **{
            name: False
            for name in AUTHORIZATION_FIELDS
        },
        "authorization_gates": {
            gate: False for gate in "ABCDEFG"
        },
        "research_only": True,
        "fixture_mode": True,
        "execution_authorized": False,
        "historical_backtest_executed": False,
        "external_data_acquired": False,
        "operationally_ready": False,
        "evaluation_complete": False,
    }


def _seed_from_snapshot(snapshot):

    specifications = snapshot[
        "payload"
    ]["protocol"]["benchmarks"]

    if isinstance(specifications, dict):

        specification = specifications[
            "RANDOM_SELECTION"
        ]

    elif isinstance(specifications, list):

        matches = [
            item
            for item in specifications
            if (
                item.get("name")
                == "RANDOM_SELECTION"
                or item.get("benchmark")
                == "RANDOM_SELECTION"
            )
        ]

        if len(matches) != 1:
            raise ValueError(
                "Random benchmark specification required"
            )

        specification = matches[0]

    else:
        raise ValueError(
            "Unsupported benchmark configuration"
        )

    seed = specification["seed"]

    if (
        type(seed) is not int
        or not 0 <= seed <= 2**64 - 1
    ):
        raise ValueError(
            "Invalid snapshot random seed"
        )

    return seed


def prepare_comparable_benchmarks(
    *,
    path,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    fixture_mode=False,
):
    """Replay captured inputs and derive benchmark chains."""

    _require_fixture(fixture_mode)

    anchors = {
        "path": path,
        "expected_snapshot_fingerprint":
            expected_snapshot_fingerprint,
        "expected_head_fingerprint":
            expected_head_fingerprint,
        "fixture_mode": True,
    }

    replay = replay_capture_workflow(
        **anchors
    )

    current = verify_capture_store(
        **anchors
    )

    snapshot = replay["snapshot"]

    seed = _seed_from_snapshot(snapshot)

    chains = {
        "MOMENTUM": deepcopy(
            replay["records"]
        ),
        "LIQUIDITY_RANKING": [],
        "RANDOM_SELECTION": [],
    }

    session_manifests = []

    for original in current["session_records"]:

        session = original["session"]

        if original["status"] == "MISSING":

            for name in BENCHMARK_NAMES:

                chains[name] = append_evidence_record(
                    snapshot,
                    chains[name],
                    deepcopy(original),
                    fixture_mode=True,
                )

            session_manifests.append({
                "session": session,
                "status": "MISSING",
                "missing_reason":
                    original["missing_reason"],
            })

            continue

        if original["status"] != "CAPTURED":
            raise ValueError(
                "Unsupported capture status"
            )

        content = read_capture_artifact(
            session=session,
            name="signal_inputs",
            **anchors,
        )

        if sha256(content).hexdigest() != (
            original["source_artifacts"][
                "signal_inputs"
            ]
        ):
            raise ValueError(
                "Captured input fingerprint mismatch"
            )

        inputs = json.loads(content)

        generated = generate_prospective_benchmarks(
            **inputs,
            random_seed=seed,
            fixture_mode=True,
        )

        if generated["signal_session"] != session:
            raise ValueError(
                "Benchmark session mismatch"
            )

        if generated["decision_at"] != (
            original["captured_at"]
        ):
            raise ValueError(
                "Benchmark timestamp mismatch"
            )

        if generated["strategy_candidates"] != (
            original["candidates"]
        ):
            raise ValueError(
                "Original strategy candidate mismatch"
            )

        benchmark_hashes = {}

        for name in BENCHMARK_NAMES:

            selected = generated["benchmarks"][name]

            derived = deepcopy(original)

            derived["candidates"] = deepcopy(
                selected["candidates"]
            )

            derived["provider_provenance"] = (
                "SYNTHETIC_DERIVED_" + name
            )

            derived["source_artifacts"] = {
                "signal_inputs":
                    sha256(content).hexdigest(),
                "benchmark_manifest":
                    generated["benchmark_fingerprint"],
                "benchmark_candidates":
                    selected["candidate_fingerprint"],
            }

            chains[name] = append_evidence_record(
                snapshot,
                chains[name],
                derived,
                fixture_mode=True,
            )

            benchmark_hashes[name] = (
                selected["candidate_fingerprint"]
            )

        session_manifests.append({
            "session": session,
            "status": "CAPTURED",
            "captured_input_sha256":
                sha256(content).hexdigest(),
            "strategy_candidate_fingerprint":
                generated[
                    "strategy_candidate_fingerprint"
                ],
            "benchmark_fingerprint":
                generated["benchmark_fingerprint"],
            "common_pool_fingerprint":
                generated["common_pool_fingerprint"],
            "benchmark_candidate_fingerprints":
                benchmark_hashes,
            "corporate_action_status":
                original["corporate_action_status"],
        })

    heads = {}

    for name, records in chains.items():

        if len(records) != current["record_count"]:
            raise RuntimeError(
                "Benchmark session coverage mismatch"
            )

        if not records:
            raise ValueError(
                "Nonempty evidence required"
            )

        chain_head = records[-1][
            "record_fingerprint"
        ]

        verified = verify_evidence_chain(
            snapshot,
            records,
            expected_snapshot_fingerprint=
                expected_snapshot_fingerprint,
            expected_head_fingerprint=chain_head,
            fixture_mode=True,
        )

        if verified["head_fingerprint"] != chain_head:
            raise RuntimeError(
                "Derived evidence verification failed"
            )

        heads[name] = chain_head

    if heads["MOMENTUM"] != (
        expected_head_fingerprint
    ):
        raise RuntimeError(
            "Original evidence head changed"
        )

    manifest = {
        "snapshot_fingerprint":
            expected_snapshot_fingerprint,
        "original_head_fingerprint":
            expected_head_fingerprint,
        "capture_replay_fingerprint":
            replay["replay_fingerprint"],
        "random_seed": seed,
        "session_manifests": session_manifests,
        "portfolio_heads": heads,
        "execution_configuration":
            deepcopy(
                snapshot["payload"][
                    "protocol"
                ]["execution"]
            ),
    }

    return {
        "status":
            "SYNTHETIC_BENCHMARK_CHAINS_PREPARED",
        "snapshot": snapshot,
        "chains": chains,
        "heads": heads,
        "manifest": manifest,
        "comparison_input_fingerprint":
            protocol_fingerprint(manifest),
        "backtest_executed": False,
        **_flags(),
    }


def _net_return(execution):

    performance = execution[
        "workflow_report"
    ]["performance"]

    value = float(
        performance["Total_Return_Pct"]
    )

    if not isfinite(value):
        raise ValueError(
            "Nonfinite portfolio return"
        )

    return value


def run_comparable_benchmark_execution(
    *,
    path,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    candidate_sectors,
    fixture_mode=False,
):
    """Run three independent synthetic portfolios."""

    _require_fixture(fixture_mode)

    anchors = {
        "path": path,
        "expected_snapshot_fingerprint":
            expected_snapshot_fingerprint,
        "expected_head_fingerprint":
            expected_head_fingerprint,
        "fixture_mode": True,
    }

    prepared = prepare_comparable_benchmarks(
        **anchors
    )

    executions = {}
    returns = {}

    for name in PORTFOLIO_NAMES:

        execution = run_prospective_synthetic_integration(
            snapshot=deepcopy(
                prepared["snapshot"]
            ),
            records=deepcopy(
                prepared["chains"][name]
            ),
            expected_snapshot_fingerprint=
                expected_snapshot_fingerprint,
            expected_head_fingerprint=
                prepared["heads"][name],
            candidate_sectors=deepcopy(
                candidate_sectors
            ),
            fixture_mode=True,
        )

        if execution["status"] != (
            "SYNTHETIC_PROSPECTIVE_INTEGRATION_COMPLETE"
        ):
            raise RuntimeError(
                "Incomplete benchmark execution: " + name
            )

        if execution["synthetic_backtest_executed"] is not True:
            raise RuntimeError(
                "Synthetic execution not established"
            )

        if execution["temporary_artifacts_removed"] is not True:
            raise RuntimeError(
                "Temporary artifacts remain"
            )

        for field in AUTHORIZATION_FIELDS:

            if execution.get(field) is not False:
                raise RuntimeError(
                    "Unexpected authorization: " + field
                )

        if execution["historical_backtest_executed"] is not False:
            raise RuntimeError(
                "Historical execution prohibited"
            )

        executions[name] = execution
        returns[name] = _net_return(execution)

    reference = executions["MOMENTUM"]

    for name, execution in executions.items():

        if execution["execution_sessions"] != (
            reference["execution_sessions"]
        ):
            raise RuntimeError(
                "Execution window mismatch: " + name
            )

        if execution["artifact_fingerprints"][
            "benchmarks"
        ] != reference["artifact_fingerprints"][
            "benchmarks"
        ]:
            raise RuntimeError(
                "Market reference mismatch: " + name
            )

    excess_returns = {
        name: returns["MOMENTUM"] - returns[name]
        for name in BENCHMARK_NAMES
    }

    verified = verify_capture_store(
        **anchors
    )

    if verified["head_fingerprint"] != (
        expected_head_fingerprint
    ):
        raise RuntimeError(
            "Original evidence store changed"
        )

    manifest = {
        "comparison_input_fingerprint":
            prepared["comparison_input_fingerprint"],
        "execution_sessions":
            reference["execution_sessions"],
        "portfolio_returns_pct": returns,
        "momentum_excess_return_pp":
            excess_returns,
        "portfolio_artifact_fingerprints": {
            name: result["artifact_fingerprints"]
            for name, result in executions.items()
        },
        "price_policy":
            "FLAT_SYNTHETIC_100_PER_SYMBOL",
        "corporate_action_policy":
            "SYNTHETIC_EMPTY_ACTION_ARTIFACT",
        "original_head_fingerprint":
            expected_head_fingerprint,
    }

    return {
        "status":
            "SYNTHETIC_BENCHMARK_COMPARISON_COMPLETE",
        "preparation": prepared,
        "executions": executions,
        "portfolio_returns_pct": returns,
        "momentum_excess_return_pp":
            excess_returns,
        "manifest": manifest,
        "comparison_fingerprint":
            protocol_fingerprint(manifest),
        "synthetic_backtest_executed": True,
        "original_evidence_preserved": True,
        "limitations": [
            "SYNTHETIC_FLAT_EXECUTION_PRICES",
            "NO_EXTERNAL_MARKET_DATA",
            "DERIVED_CHAINS_NOT_ORIGINAL_CAPTURES",
            "BENCHMARK_MANIFEST_HASHES_NOT_PERSISTED",
            "SINGLE_SNAPSHOT_RANDOM_SEED",
            "NO_RANDOM_ENSEMBLE_UNCERTAINTY",
            "SECTOR_METADATA_NOT_CERTIFIED",
            "MARKET_REFERENCES_DESCRIPTIVE_ONLY",
            "NO_ECONOMIC_ACCEPTANCE",
        ],
        **_flags(),
    }
