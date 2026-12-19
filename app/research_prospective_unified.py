'''Isolated synthetic prospective workflow integration.

This module generates artificial execution prices internally.
It cannot accept external execution price artifacts.
'''

import csv

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)

from app.research_prospective_execution import (
    prepare_execution_inputs,
)

from app.research_backtest_engine import (
    PRICE_COLUMNS,
    ACTION_COLUMNS,
)

from app.research_data_provenance import (
    ArtifactFingerprint,
    DatasetProvenance,
)

from app.research_backtest_workflow import (
    run_research_workflow,
    preceding_session,
)


EVIDENCE_SCOPE = "SYNTHETIC_FIXTURE_ONLY"


def _artifact(path):

    return ArtifactFingerprint(
        path=str(path),
        sha256=sha256(path.read_bytes()).hexdigest(),
    )


def _write_csv(path, columns, rows):

    with path.open(
        "x",
        encoding="utf-8",
        newline="",
    ) as handle:

        writer = csv.writer(
            handle,
            lineterminator="\n",
        )

        writer.writerow(columns)
        writer.writerows(rows)

    return _artifact(path)


def _fixture_provenance(
    artifact,
    source,
    symbols,
    sessions,
    evidence,
    price_basis,
):

    return DatasetProvenance(
        artifact=artifact,
        source=source,
        coverage_start=sessions[0],
        coverage_end=sessions[-1],
        symbols=frozenset(symbols),
        price_basis=price_basis,
        evidence=(evidence,),
        point_in_time_verified=True,
        completeness_verified=True,
        price_basis_verified=True,
    )


def run_prospective_synthetic_integration(
    *,
    snapshot,
    records,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    candidate_sectors,
    fixture_mode=False,
):

    if fixture_mode is not True:
        raise PermissionError(
            "Synthetic integration mode required"
        )

    prepared = prepare_execution_inputs(
        snapshot=snapshot,
        records=records,
        expected_snapshot_fingerprint=
            expected_snapshot_fingerprint,
        expected_head_fingerprint=
            expected_head_fingerprint,
        candidate_sectors=candidate_sectors,
        fixture_mode=True,
    )

    if prepared["post_evaluation_tail_sessions"]:
        raise ValueError(
            "Execution extends beyond the planned "
            "evaluation window"
        )

    sessions = prepared["execution_sessions"]

    symbols = sorted({
        candidate.symbol
        for candidate in prepared["candidates"]
    })

    with TemporaryDirectory(
        prefix="prospective_fixture_"
    ) as directory:

        root = Path(directory)

        candidate_path = root / "candidates.csv"

        candidate_path.write_bytes(
            prepared["candidate_csv"]
        )

        candidate_artifact = _artifact(candidate_path)

        if (
            candidate_artifact.sha256
            != prepared["candidate_sha256"]
        ):
            raise RuntimeError(
                "Candidate artifact fingerprint mismatch"
            )

        evidence_path = root / "fixture_evidence.txt"

        evidence_path.write_text(
            "Internally generated synthetic fixture. "
            "No external market data. "
            "No historical certification.",
            encoding="utf-8",
        )

        evidence = _artifact(evidence_path)

        price_artifact = _write_csv(
            root / "prices.csv",
            PRICE_COLUMNS,
            [
                (symbol, session, 100, 100, 100, 100)
                for symbol in symbols
                for session in sessions
            ],
        )

        action_artifact = _write_csv(
            root / "actions.csv",
            ACTION_COLUMNS,
            [],
        )

        prices = _fixture_provenance(
            price_artifact,
            "SYNTHETIC_PRICE_PROVIDER",
            symbols,
            sessions,
            evidence,
            "AS_TRADED_UNADJUSTED",
        )

        actions = _fixture_provenance(
            action_artifact,
            "SYNTHETIC_ACTION_PROVIDER",
            symbols,
            sessions,
            evidence,
            "UNKNOWN",
        )

        baseline = preceding_session(sessions[0])

        benchmarks = {}

        for name in ("SPY", "QQQ"):

            benchmarks[name] = _write_csv(
                root / (name + ".csv"),
                ("Date", "Adjusted_Close"),
                [
                    (baseline, 100),
                    *[
                        (session, 100)
                        for session in sessions
                    ],
                ],
            )

        report = run_research_workflow(
            signal_start=prepared["signal_start"],
            signal_end=prepared["signal_end"],
            candidate_artifact=candidate_artifact,
            price_provenance=prices,
            action_provenance=actions,
            config=prepared["config"],
            benchmark_artifacts=benchmarks,
            strict=True,
            fixture_mode=True,
            capital_limits=prepared["capital_limits"],
            candidate_sectors=prepared["candidate_sectors"],
            approved_candidates=
                prepared["approved_candidates"],
        )

        if report.get("status") != (
            "RESEARCH_WORKFLOW_REPORT_COMPLETE"
        ):
            raise RuntimeError(
                "Synthetic workflow did not complete: "
                + str(report.get("status"))
            )

        engine = report["engine_result"]

        if engine.get("candidate_fingerprint") != (
            prepared["candidate_sha256"]
        ):
            raise RuntimeError(
                "Engine candidate fingerprint mismatch"
            )

        if engine.get("price_fingerprint") != (
            price_artifact.sha256
        ):
            raise RuntimeError(
                "Engine price fingerprint mismatch"
            )

        if engine.get("action_fingerprint") != (
            action_artifact.sha256
        ):
            raise RuntimeError(
                "Engine action fingerprint mismatch"
            )

        if report.get("research_only") is not True:
            raise RuntimeError("Research scope lost")

        if report.get("fixture_mode") is not True:
            raise RuntimeError("Fixture scope lost")

        for name in AUTHORIZATION_FIELDS:

            if report.get(name, False) is not False:
                raise RuntimeError(
                    "Unexpected authorization: " + name
                )

        artifact_fingerprints = {
            "candidates": candidate_artifact.sha256,
            "prices": price_artifact.sha256,
            "actions": action_artifact.sha256,
            "fixture_evidence": evidence.sha256,
            "benchmarks": {
                name: artifact.sha256
                for name, artifact in benchmarks.items()
            },
        }

    result = {
        "status":
            "SYNTHETIC_PROSPECTIVE_INTEGRATION_COMPLETE",
        "research_only": True,
        "fixture_mode": True,
        "evidence_scope": EVIDENCE_SCOPE,
        "synthetic_backtest_executed": True,
        "historical_backtest_executed": False,
        "operationally_ready": False,
        "evaluation_complete": False,
        "execution_authorized": False,
        "external_data_acquired": False,
        "temporary_artifacts_removed": not root.exists(),
        "candidate_count": prepared["candidate_count"],
        "execution_sessions": list(sessions),
        "adapter_input_fingerprint":
            prepared["input_fingerprint"],
        "artifact_fingerprints": artifact_fingerprints,
        "workflow_report": report,
        "authorization_gates": {
            gate: False for gate in "ABCDEFG"
        },
        "limitations": [
            "INTERNALLY_GENERATED_FLAT_PRICES",
            "SYNTHETIC_PROVENANCE_FLAGS_ONLY",
            "NO_ACTUAL_MOMENTUM_SIGNAL_GENERATION",
            "CAPTURED_SOURCE_ARTIFACTS_NOT_VERIFIED",
            "SECTOR_METADATA_NOT_INDEPENDENTLY_VERIFIED",
            "NO_LIQUIDITY_RANKING_BASELINE",
            "NO_RANDOM_SELECTION_BASELINE",
            "BENCHMARKS_ARE_DESCRIPTIVE_FIXTURES",
            "NO_ECONOMIC_ACCEPTANCE",
            "NO_OPERATIONAL_AUTHORIZATION",
            "CASH_RESERVE_NOT_INDEPENDENTLY_ENFORCED",
            "POST_EVALUATION_EXECUTION_TAIL_REJECTED",
        ],
    }

    result.update({
        name: False
        for name in AUTHORIZATION_FIELDS
    })

    return result
