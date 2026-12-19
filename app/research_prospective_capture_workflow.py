"""Synthetic signal capture, deterministic replay and evaluation."""

from hashlib import sha256
from datetime import datetime
import json

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)

from app.research_prospective_signals import (
    generate_prospective_signals,
    PRICE_BASIS,
    LIQUIDITY_BASIS,
)

from app.research_prospective_capture import (
    verify_capture_store,
    capture_session,
    read_capture_artifact,
)

from app.research_prospective_workflow import (
    prepare_prospective_evaluation,
)

from app.research_prospective_unified import (
    run_prospective_synthetic_integration,
)


PROVIDER = "SYNTHETIC_SIGNAL_CAPTURE_WORKFLOW"

ARTIFACT_NAMES = {
    "signal_inputs",
    "signal_result",
}


def _require_fixture(fixture_mode):
    if fixture_mode is not True:
        raise PermissionError("Synthetic fixture mode required")


def _encode(value):
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _flags():
    return {
        **{
            field: False
            for field in AUTHORIZATION_FIELDS
        },
        "execution_authorized": False,
        "immutable_storage_established": False,
        "trusted_timestamp_established": False,
        "provider_certified": False,
        "research_only": True,
        "fixture_mode": True,
    }


def _check_configuration(snapshot):

    execution = snapshot["payload"]["protocol"]["execution"]

    expected = {
        "minimum_price": 5,
        "minimum_average_dollar_volume": 1000000,
        "liquidity_lookback": 20,
        "entry_delay_sessions": 1,
    }

    for name, value in expected.items():
        if execution[name] != value:
            raise ValueError(
                "Signal configuration mismatch: " + name
            )


def _timestamp(value):

    if type(value) is not str:
        raise ValueError("Timestamp must be a string")

    result = datetime.fromisoformat(
        value.replace("Z", "+00:00")
    )

    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError("Timezone required")

    return result


def _generate(inputs):

    required = {
        "histories",
        "universe",
        "signal_session",
        "decision_at",
        "price_basis",
        "liquidity_basis",
    }

    if type(inputs) is not dict or set(inputs) != required:
        raise ValueError("Invalid signal input contract")

    cutoff = _timestamp(inputs["decision_at"])

    for rows in inputs["histories"].values():
        for row in rows:

            if row["session"] > inputs["signal_session"]:
                raise ValueError(
                    "Future observation in capture inputs"
                )

            if _timestamp(row["available_at"]) > cutoff:
                raise ValueError(
                    "Late observation in capture inputs"
                )

    return generate_prospective_signals(
        **inputs,
        fixture_mode=True,
    )


def capture_generated_session(
    *,
    path,
    histories,
    universe,
    signal_session,
    decision_at,
    corporate_action_status,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    fixture_mode=False,
):

    _require_fixture(fixture_mode)

    current = verify_capture_store(
        path=path,
        expected_snapshot_fingerprint=expected_snapshot_fingerprint,
        expected_head_fingerprint=expected_head_fingerprint,
        fixture_mode=True,
    )

    if current["head_fingerprint"] != expected_head_fingerprint:
        raise ValueError("Stale or missing head anchor")

    _check_configuration(current["snapshot"])

    inputs = {
        "histories": histories,
        "universe": universe,
        "signal_session": signal_session,
        "decision_at": decision_at,
        "price_basis": PRICE_BASIS,
        "liquidity_basis": LIQUIDITY_BASIS,
    }

    input_bytes = _encode(inputs)

    signals = _generate(json.loads(input_bytes))

    artifacts = {
        "signal_inputs": input_bytes,
        "signal_result": _encode(signals),
    }

    record = {
        "session": signals["signal_session"],
        "captured_at": signals["decision_at"],
        "status": "CAPTURED",
        "source_artifacts": {
            name: sha256(content).hexdigest()
            for name, content in artifacts.items()
        },
        "provider_provenance": PROVIDER,
        "candidates": signals["candidates"],
        "corporate_action_status": corporate_action_status,
        "missing_reason": None,
    }

    captured = capture_session(
        path=path,
        record=record,
        artifacts=artifacts,
        expected_snapshot_fingerprint=expected_snapshot_fingerprint,
        expected_head_fingerprint=expected_head_fingerprint,
        fixture_mode=True,
    )

    return {
        "status": "SYNTHETIC_GENERATED_SESSION_CAPTURED",
        "snapshot_fingerprint": expected_snapshot_fingerprint,
        "head_fingerprint": captured["head_fingerprint"],
        "record_count": captured["record_count"],
        "signals": signals,
        "signal_input_artifact_sha256":
            record["source_artifacts"]["signal_inputs"],
        "signal_result_artifact_sha256":
            record["source_artifacts"]["signal_result"],
        **_flags(),
    }


def capture_missing_session(
    *,
    path,
    signal_session,
    decision_at,
    missing_reason,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    fixture_mode=False,
):

    _require_fixture(fixture_mode)

    current = verify_capture_store(
        path=path,
        expected_snapshot_fingerprint=expected_snapshot_fingerprint,
        expected_head_fingerprint=expected_head_fingerprint,
        fixture_mode=True,
    )

    _check_configuration(current["snapshot"])

    record = {
        "session": signal_session,
        "captured_at": decision_at,
        "status": "MISSING",
        "source_artifacts": {},
        "provider_provenance": PROVIDER,
        "candidates": [],
        "corporate_action_status": "UNKNOWN",
        "missing_reason": missing_reason,
    }

    return capture_session(
        path=path,
        record=record,
        artifacts={},
        expected_snapshot_fingerprint=expected_snapshot_fingerprint,
        expected_head_fingerprint=expected_head_fingerprint,
        fixture_mode=True,
    )


def replay_capture_workflow(
    *,
    path,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    fixture_mode=False,
):

    _require_fixture(fixture_mode)

    if expected_head_fingerprint is None:
        raise ValueError("Nonempty externally anchored chain required")

    current = verify_capture_store(
        path=path,
        expected_snapshot_fingerprint=expected_snapshot_fingerprint,
        expected_head_fingerprint=expected_head_fingerprint,
        fixture_mode=True,
    )

    _check_configuration(current["snapshot"])

    replayed = []
    missing = []

    for record in current["session_records"]:

        session = record["session"]

        if record["provider_provenance"] != PROVIDER:
            raise ValueError("Unsupported capture workflow provenance")

        if record["status"] == "MISSING":

            if record["candidates"] or record["source_artifacts"]:
                raise ValueError("Invalid missing-session evidence")

            if record["corporate_action_status"] != "UNKNOWN":
                raise ValueError("Missing-session action status mismatch")

            missing.append(session)
            continue

        if set(record["source_artifacts"]) != ARTIFACT_NAMES:
            raise ValueError("Unexpected signal artifact inventory")

        artifacts = {}

        for name in sorted(ARTIFACT_NAMES):

            artifacts[name] = read_capture_artifact(
                path=path,
                session=session,
                name=name,
                expected_snapshot_fingerprint=expected_snapshot_fingerprint,
                expected_head_fingerprint=expected_head_fingerprint,
                fixture_mode=True,
            )

        inputs = json.loads(artifacts["signal_inputs"])
        stored = json.loads(artifacts["signal_result"])

        regenerated = _generate(inputs)

        if _encode(regenerated) != _encode(stored):
            raise ValueError("Deterministic signal replay mismatch")

        if regenerated["signal_session"] != session:
            raise ValueError("Signal session binding mismatch")

        if regenerated["decision_at"] != record["captured_at"]:
            raise ValueError("Signal timestamp binding mismatch")

        if regenerated["candidates"] != record["candidates"]:
            raise ValueError("Evidence candidate binding mismatch")

        replayed.append({
            "session": session,
            "input_fingerprint":
                regenerated["input_fingerprint"],
            "candidate_fingerprint":
                regenerated["candidate_fingerprint"],
            "result_sha256":
                sha256(_encode(regenerated)).hexdigest(),
        })

    manifest = {
        "snapshot_fingerprint": expected_snapshot_fingerprint,
        "head_fingerprint": expected_head_fingerprint,
        "replayed_sessions": replayed,
        "missing_sessions": missing,
    }

    return {
        "status": "SYNTHETIC_CAPTURE_REPLAY_VERIFIED",
        "snapshot": current["snapshot"],
        "records": current["records"],
        "snapshot_fingerprint": expected_snapshot_fingerprint,
        "head_fingerprint": expected_head_fingerprint,
        "record_count": current["record_count"],
        "replayed_session_count": len(replayed),
        "missing_session_count": len(missing),
        "replay_manifest": manifest,
        "replay_fingerprint": protocol_fingerprint(manifest),
        "signal_replay_verified": True,
        "limitations": [
            "SYNTHETIC_INPUTS_ONLY",
            "LOCAL_MUTABLE_STORAGE",
            "EXTERNAL_ANCHOR_TRUST_NOT_ESTABLISHED",
            "PROTOCOL_FORMULA_TEXT_NOT_MACHINE_CERTIFIED",
            "NO_INDEPENDENT_MARKET_DATA_CERTIFICATION",
            "NO_ECONOMIC_ACCEPTANCE",
        ],
        **_flags(),
    }


def prepare_captured_evaluation(
    *,
    path,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    fixture_mode=False,
):

    _require_fixture(fixture_mode)

    replay = replay_capture_workflow(
        path=path,
        expected_snapshot_fingerprint=expected_snapshot_fingerprint,
        expected_head_fingerprint=expected_head_fingerprint,
        fixture_mode=True,
    )

    preparation = prepare_prospective_evaluation(
        snapshot=replay["snapshot"],
        records=replay["records"],
        expected_snapshot_fingerprint=expected_snapshot_fingerprint,
        expected_head_fingerprint=expected_head_fingerprint,
        fixture_mode=True,
    )

    return {
        "status": "SYNTHETIC_CAPTURE_EVALUATION_PREPARED",
        "replay": replay,
        "preparation": preparation,
        "backtest_executed": False,
        **_flags(),
    }


def run_captured_synthetic_evaluation(
    *,
    path,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    candidate_sectors,
    fixture_mode=False,
):

    _require_fixture(fixture_mode)

    replay = replay_capture_workflow(
        path=path,
        expected_snapshot_fingerprint=expected_snapshot_fingerprint,
        expected_head_fingerprint=expected_head_fingerprint,
        fixture_mode=True,
    )

    execution = run_prospective_synthetic_integration(
        snapshot=replay["snapshot"],
        records=replay["records"],
        expected_snapshot_fingerprint=expected_snapshot_fingerprint,
        expected_head_fingerprint=expected_head_fingerprint,
        candidate_sectors=candidate_sectors,
        fixture_mode=True,
    )

    return {
        "status": "SYNTHETIC_CAPTURE_EXECUTION_COMPLETE",
        "replay_fingerprint": replay["replay_fingerprint"],
        "replay": replay,
        "execution": execution,
        "synthetic_backtest_executed":
            execution["synthetic_backtest_executed"],
        "historical_backtest_executed": False,
        **_flags(),
    }
