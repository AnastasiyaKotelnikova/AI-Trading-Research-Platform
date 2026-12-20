"""O7-A amendment-bound offline quarantine capture and replay."""

import json
from hashlib import sha256

from app.research_quarantine_configuration import (
    verify_quarantine_configuration,
)

from app.research_quarantined_signals import (
    generate_quarantined_signals,
)

from app.research_configuration_binding import (
    build_configuration_binding,
)

from app.research_prospective_capture import (
    capture_session,
    verify_capture_store,
    read_capture_artifact,
)

from app.research_prospective_capture_workflow import (
    protocol_fingerprint,
    _timestamp,
)

PROVIDER = "SYNTHETIC_QUARANTINE_CAPTURE_V1"

PREFIX = "acquisition_raw_"


def _encode(value):
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _require_fixture(fixture_mode):
    if fixture_mode is not True:
        raise PermissionError("Offline fixture mode required")


def _verify_binding(snapshot, expected_amendment_fingerprint):
    amendment = verify_quarantine_configuration(
        expected_amendment_fingerprint=expected_amendment_fingerprint,
        fixture_mode=True,
    )

    binding = build_configuration_binding(fixture_mode=True)

    if snapshot != binding["snapshot"]:
        raise ValueError("Approved configuration snapshot mismatch")

    return amendment


def _build_artifacts(
    *,
    acquisition_bundle,
    expected_acquisition_fingerprint,
    signal_inputs,
    benchmark_symbols,
    open_positions,
    expected_amendment_fingerprint,
):
    roster = acquisition_bundle["report"]["plan"]["roster"]

    if signal_inputs["signal_session"] != roster["signal_session"]:
        raise ValueError("Acquisition session binding mismatch")

    if (
        _timestamp(signal_inputs["decision_at"])
        != _timestamp(roster["decision_at"])
    ):
        raise ValueError("Acquisition decision timestamp mismatch")

    result = generate_quarantined_signals(
        acquisition_bundle=acquisition_bundle,
        expected_acquisition_fingerprint=expected_acquisition_fingerprint,
        signal_inputs=signal_inputs,
        benchmark_symbols=benchmark_symbols,
        open_positions=open_positions,
        fixture_mode=True,
    )

    report = result["report"]

    if report["candidates"] or report["eligible_count"]:
        raise PermissionError("Quarantine eligibility bypass")

    restrictions = report["quarantine"]["report"]["restriction_inputs"]

    manifest = {
        "schema": "O7_QUARANTINE_CAPTURE_V1",
        "amendment_fingerprint": expected_amendment_fingerprint,
        "acquisition_fingerprint": expected_acquisition_fingerprint,
        "quarantine_result_fingerprint": result["report_fingerprint"],
        "restriction_inputs": restrictions,
        "economic_evaluation_authorized": False,
        "portfolio_execution_authorized": False,
        "operational_authorization": False,
        "observation_clock_started": False,
    }

    artifacts = {
        "quarantine_manifest": _encode(manifest),
        "acquisition_report": _encode(acquisition_bundle["report"]),
        "signal_inputs": _encode(signal_inputs),
        "quarantine_result": _encode(result),
    }

    for name, content in acquisition_bundle["artifacts"].items():
        artifacts[PREFIX + name] = content

    record = {
        "session": signal_inputs["signal_session"],
        "captured_at": signal_inputs["decision_at"],
        "status": "CAPTURED",
        "source_artifacts": {
            name: sha256(content).hexdigest()
            for name, content in artifacts.items()
        },
        "provider_provenance": PROVIDER,
        "candidates": [],
        "corporate_action_status": "UNKNOWN",
        "missing_reason": None,
    }

    return record, artifacts, result


def capture_quarantined_session(
    *,
    path,
    acquisition_bundle,
    expected_acquisition_fingerprint,
    signal_inputs,
    expected_amendment_fingerprint,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    benchmark_symbols=("SPY", "QQQ"),
    open_positions=None,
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

    _verify_binding(
        current["snapshot"],
        expected_amendment_fingerprint,
    )

    if not {"SPY", "QQQ"}.issubset(set(benchmark_symbols)):
        raise ValueError("Required benchmark inventory missing")

    if current["record_count"]:
        replay_quarantine_capture(
            path=path,
            expected_amendment_fingerprint=expected_amendment_fingerprint,
            expected_snapshot_fingerprint=expected_snapshot_fingerprint,
            expected_head_fingerprint=expected_head_fingerprint,
            fixture_mode=True,
        )

    record, artifacts, result = _build_artifacts(
        acquisition_bundle=acquisition_bundle,
        expected_acquisition_fingerprint=expected_acquisition_fingerprint,
        signal_inputs=signal_inputs,
        benchmark_symbols=benchmark_symbols,
        open_positions=open_positions,
        expected_amendment_fingerprint=expected_amendment_fingerprint,
    )

    captured = capture_session(
        path=path,
        record=record,
        artifacts=artifacts,
        expected_snapshot_fingerprint=expected_snapshot_fingerprint,
        expected_head_fingerprint=expected_head_fingerprint,
        fixture_mode=True,
    )

    return {
        "status": "SYNTHETIC_QUARANTINE_SESSION_CAPTURED",
        "head_fingerprint": captured["head_fingerprint"],
        "record_count": captured["record_count"],
        "quarantine_result": result,
        "economic_evaluation_authorized": False,
        "operational_authorization": False,
        "observation_clock_started": False,
    }


def replay_quarantine_capture(
    *,
    path,
    expected_amendment_fingerprint,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    fixture_mode=False,
):
    _require_fixture(fixture_mode)

    if not expected_head_fingerprint:
        raise ValueError("External head anchor required")

    current = verify_capture_store(
        path=path,
        expected_snapshot_fingerprint=expected_snapshot_fingerprint,
        expected_head_fingerprint=expected_head_fingerprint,
        fixture_mode=True,
    )

    _verify_binding(
        current["snapshot"],
        expected_amendment_fingerprint,
    )

    replayed = []

    for record in current["session_records"]:

        if record["provider_provenance"] != PROVIDER:
            raise ValueError("Unsupported quarantine capture provenance")

        if record["status"] != "CAPTURED":
            raise ValueError("Unsupported quarantine capture status")

        artifacts = {
            name: read_capture_artifact(
                path=path,
                session=record["session"],
                name=name,
                expected_snapshot_fingerprint=expected_snapshot_fingerprint,
                expected_head_fingerprint=expected_head_fingerprint,
                fixture_mode=True,
            )
            for name in record["source_artifacts"]
        }

        manifest = json.loads(artifacts["quarantine_manifest"])

        if manifest["amendment_fingerprint"] != expected_amendment_fingerprint:
            raise ValueError("Captured amendment mismatch")

        restrictions = manifest["restriction_inputs"]

        if not {"SPY", "QQQ"}.issubset(
            restrictions["benchmark_symbols"]
        ):
            raise ValueError("Required benchmark inventory missing")

        bundle = {
            "report": json.loads(artifacts["acquisition_report"]),
            "report_fingerprint": manifest["acquisition_fingerprint"],
            "artifacts": {
                name[len(PREFIX):]: content
                for name, content in artifacts.items()
                if name.startswith(PREFIX)
            },
        }

        rebuilt_record, rebuilt_artifacts, result = _build_artifacts(
            acquisition_bundle=bundle,
            expected_acquisition_fingerprint=manifest["acquisition_fingerprint"],
            signal_inputs=json.loads(artifacts["signal_inputs"]),
            benchmark_symbols=restrictions["benchmark_symbols"],
            open_positions=restrictions["open_positions"],
            expected_amendment_fingerprint=expected_amendment_fingerprint,
        )

        if rebuilt_record != record or rebuilt_artifacts != artifacts:
            raise ValueError("Deterministic quarantine replay mismatch")

        replayed.append({
            "session": record["session"],
            "acquisition_fingerprint": manifest["acquisition_fingerprint"],
            "quarantine_result_fingerprint": result["report_fingerprint"],
            "economic_evaluation_authorized": False,
        })

    if not replayed:
        raise ValueError("Empty quarantine evidence chain")

    manifest = {
        "schema": "O7_QUARANTINE_REPLAY_V1",
        "amendment_fingerprint": expected_amendment_fingerprint,
        "snapshot_fingerprint": expected_snapshot_fingerprint,
        "head_fingerprint": expected_head_fingerprint,
        "sessions": replayed,
        "economic_evaluation_authorized": False,
    }

    return {
        "status": "SYNTHETIC_QUARANTINE_REPLAY_VERIFIED",
        "manifest": manifest,
        "replay_fingerprint": protocol_fingerprint(manifest),
        "replayed_session_count": len(replayed),
        "economic_evaluation_authorized": False,
        "portfolio_execution_authorized": False,
        "operational_authorization": False,
        "observation_clock_started": False,
    }
