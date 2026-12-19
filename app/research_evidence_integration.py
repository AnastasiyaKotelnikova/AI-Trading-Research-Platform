"""O5-F: synthetic persistent research evidence integration."""

from dataclasses import asdict
from datetime import date, datetime
from hashlib import sha256
from pathlib import Path
import json
import os

from app.research_universe import (
    SecurityEvidence,
    SessionEvidence,
)

from app.research_signal_integration import (
    generate_research_signals,
)

from app.research_execution_integration import (
    simulate_research_execution,
    SIGNAL_FIELDS,
)

from app.research_prospective_capture import (
    capture_session,
    verify_capture_store,
    read_capture_artifact,
)

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)


SCOPE = "SYNTHETIC_FIXTURE_ONLY"
PROVIDER = "SYNTHETIC_O5_D_SIGNAL_CAPTURE"

REQUEST_ARTIFACT = "o5d_signal_request"
RESULT_ARTIFACT = "o5d_signal_result"

ARTIFACT_NAMES = {
    REQUEST_ARTIFACT,
    RESULT_ARTIFACT,
}


def _require_fixture(fixture_mode):

    if fixture_mode is not True:
        raise PermissionError(
            "Synthetic fixture mode required"
        )


def _flags():

    return {
        **{
            field: False
            for field in AUTHORIZATION_FIELDS
        },
        "authorization_gates": {
            gate: False for gate in "ABCDEFG"
        },
        "fixture_mode": True,
        "research_only": True,
        "execution_authorized": False,
        "operational_execution_authorized": False,
        "persistent_collection_authorized": False,
        "immutable_storage_established": False,
        "trusted_timestamp_established": False,
        "independent_anchor_trust_established": False,
        "source_artifacts_independently_verified": False,
        "evaluation_complete": False,
    }


def _json_default(value):

    if isinstance(value, (date, datetime)):
        return value.isoformat()

    raise TypeError(
        "Unsupported evidence value: "
        + type(value).__name__
    )


def _encode(value):

    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
        default=_json_default,
    ).encode("utf-8")


def _digest(content):

    return sha256(content).hexdigest()


def _timestamp(value):

    result = datetime.fromisoformat(
        value.replace("Z", "+00:00")
    )

    if result.tzinfo is None:
        raise ValueError("Timezone required")

    return result


def _encode_request(request):

    if set(request) != SIGNAL_FIELDS:
        raise ValueError("Invalid signal request fields")

    return _encode({
        "securities": [
            asdict(item)
            for item in request["securities"]
        ],
        "observations_by_security": {
            identity: [
                asdict(item) for item in rows
            ]
            for identity, rows
            in request["observations_by_security"].items()
        },
        "signal_session":
            request["signal_session"],
        "decision_at":
            request["decision_at"],
        "allowed_exchanges":
            sorted(request["allowed_exchanges"]),
    })


def _decode_request(content):

    value = json.loads(content)

    if type(value) is not dict:
        raise ValueError("Invalid stored signal request")

    if set(value) != SIGNAL_FIELDS:
        raise ValueError("Invalid stored request fields")

    securities = []

    for item in value["securities"]:

        item = dict(item)

        for field in (
            "listing_date",
            "delisting_date",
            "membership_date",
        ):
            if item[field] is not None:
                item[field] = date.fromisoformat(
                    item[field]
                )

        item["available_at"] = _timestamp(
            item["available_at"]
        )

        securities.append(
            SecurityEvidence(**item)
        )

    observations = {}

    for identity, rows in value[
        "observations_by_security"
    ].items():

        observations[identity] = []

        for item in rows:

            item = dict(item)

            item["session"] = date.fromisoformat(
                item["session"]
            )

            item["available_at"] = _timestamp(
                item["available_at"]
            )

            observations[identity].append(
                SessionEvidence(**item)
            )

    return {
        "securities": securities,
        "observations_by_security": observations,
        "signal_session": date.fromisoformat(
            value["signal_session"]
        ),
        "decision_at": _timestamp(
            value["decision_at"]
        ),
        "allowed_exchanges": set(
            value["allowed_exchanges"]
        ),
    }


def _check_configuration(snapshot, signals):

    execution = snapshot[
        "payload"
    ]["protocol"]["execution"]

    configuration = signals["configuration"]

    expected = {
        "minimum_price":
            configuration["minimum_price"],
        "minimum_average_dollar_volume":
            configuration[
                "minimum_average_dollar_volume"
            ],
        "liquidity_lookback":
            configuration["liquidity_sessions"],
        "entry_delay_sessions": 1,
    }

    for name, value in expected.items():

        if execution[name] != value:
            raise ValueError(
                "Signal configuration mismatch: "
                + name
            )


def capture_research_session(
    *,
    path,
    request,
    corporate_action_status,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    fixture_mode=False,
):
    """Persist O5-D inputs and results in the accepted store."""

    _require_fixture(fixture_mode)

    current = verify_capture_store(
        path=path,
        expected_snapshot_fingerprint=
            expected_snapshot_fingerprint,
        expected_head_fingerprint=
            expected_head_fingerprint,
        fixture_mode=True,
    )

    if (
        current["head_fingerprint"]
        != expected_head_fingerprint
    ):
        raise ValueError("Stale or missing head anchor")

    request_bytes = _encode_request(request)

    signals = generate_research_signals(
        **_decode_request(request_bytes),
        fixture_mode=True,
    )

    _check_configuration(
        current["snapshot"],
        signals,
    )

    artifacts = {
        REQUEST_ARTIFACT: request_bytes,
        RESULT_ARTIFACT: _encode(signals),
    }

    record = {
        "session": signals["signal_session"],
        "captured_at": signals["decision_at"],
        "status": "CAPTURED",
        "source_artifacts": {
            name: _digest(content)
            for name, content in artifacts.items()
        },
        "provider_provenance": PROVIDER,
        "candidates": signals["candidates"],
        "corporate_action_status":
            corporate_action_status,
        "missing_reason": None,
    }

    stored = capture_session(
        path=path,
        record=record,
        artifacts=artifacts,
        expected_snapshot_fingerprint=
            expected_snapshot_fingerprint,
        expected_head_fingerprint=
            expected_head_fingerprint,
        fixture_mode=True,
    )

    return {
        "status": "SYNTHETIC_O5D_SESSION_CAPTURED",
        "snapshot_fingerprint":
            expected_snapshot_fingerprint,
        "head_fingerprint":
            stored["head_fingerprint"],
        "record_count":
            stored["record_count"],
        "signal_integration_fingerprint":
            signals["integration_fingerprint"],
        **_flags(),
    }


def capture_missing_research_session(
    *,
    path,
    session,
    captured_at,
    missing_reason,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    fixture_mode=False,
):

    _require_fixture(fixture_mode)

    record = {
        "session": session,
        "captured_at": captured_at,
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
        expected_snapshot_fingerprint=
            expected_snapshot_fingerprint,
        expected_head_fingerprint=
            expected_head_fingerprint,
        fixture_mode=True,
    )


def replay_research_evidence(
    *,
    path,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    fixture_mode=False,
):
    """Verify supplied anchors and regenerate stored signals."""

    _require_fixture(fixture_mode)

    if expected_head_fingerprint is None:
        raise ValueError("External head anchor required")

    current = verify_capture_store(
        path=path,
        expected_snapshot_fingerprint=
            expected_snapshot_fingerprint,
        expected_head_fingerprint=
            expected_head_fingerprint,
        fixture_mode=True,
    )

    requests = {}
    replayed = []
    missing = []

    for record in current["session_records"]:

        session = record["session"]

        if record["provider_provenance"] != PROVIDER:
            raise ValueError("Unexpected capture provenance")

        if record["status"] == "MISSING":

            if (
                record["candidates"]
                or record["source_artifacts"]
                or record["corporate_action_status"]
                    != "UNKNOWN"
            ):
                raise ValueError(
                    "Invalid missing-session evidence"
                )

            missing.append(session)
            continue

        if (
            set(record["source_artifacts"])
            != ARTIFACT_NAMES
        ):
            raise ValueError(
                "Unexpected signal artifact inventory"
            )

        artifacts = {
            name: read_capture_artifact(
                path=path,
                session=session,
                name=name,
                expected_snapshot_fingerprint=
                    expected_snapshot_fingerprint,
                expected_head_fingerprint=
                    expected_head_fingerprint,
                fixture_mode=True,
            )
            for name in sorted(ARTIFACT_NAMES)
        }

        request = _decode_request(
            artifacts[REQUEST_ARTIFACT]
        )

        if (
            _encode_request(request)
            != artifacts[REQUEST_ARTIFACT]
        ):
            raise ValueError(
                "Noncanonical stored signal request"
            )

        regenerated = generate_research_signals(
            **request,
            fixture_mode=True,
        )

        _check_configuration(
            current["snapshot"],
            regenerated,
        )

        if (
            _encode(regenerated)
            != artifacts[RESULT_ARTIFACT]
        ):
            raise ValueError(
                "Deterministic O5-D replay mismatch"
            )

        if regenerated["signal_session"] != session:
            raise ValueError("Signal session mismatch")

        if (
            _timestamp(regenerated["decision_at"])
            != _timestamp(record["captured_at"])
        ):
            raise ValueError("Signal timestamp mismatch")

        if (
            regenerated["candidates"]
            != record["candidates"]
        ):
            raise ValueError("Evidence candidate mismatch")

        requests[session] = request

        replayed.append({
            "session": session,
            "integration_fingerprint":
                regenerated["integration_fingerprint"],
            "candidate_fingerprint":
                regenerated["candidate_fingerprint"],
        })

    manifest = {
        "snapshot_fingerprint":
            expected_snapshot_fingerprint,
        "head_fingerprint":
            expected_head_fingerprint,
        "record_count": current["record_count"],
        "replayed_sessions": replayed,
        "missing_sessions": missing,
        "scope": SCOPE,
    }

    return {
        "status": "SYNTHETIC_O5D_EVIDENCE_REPLAY_VERIFIED",
        "snapshot": current["snapshot"],
        "records": current["records"],
        "signal_requests": requests,
        "replay_manifest": manifest,
        "replay_fingerprint":
            protocol_fingerprint(manifest),
        "supplied_snapshot_anchor_checked": True,
        "supplied_head_anchor_checked": True,
        **_flags(),
    }


def _report_path(value):

    path = Path(value).resolve()

    if not path.name.endswith(".synthetic.json"):
        raise ValueError("Synthetic report suffix required")

    project = Path(__file__).resolve().parents[1]

    if path == project or project in path.parents:
        raise ValueError(
            "Report must be outside project directory"
        )

    if not path.parent.is_dir():
        raise ValueError(
            "Report parent directory must exist"
        )

    return path


def persist_research_execution(
    *,
    capture_path,
    report_path,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    bars,
    price_basis,
    corporate_actions=(),
    fixture_mode=False,
):
    """Replay stored signals and persist an O5-E report."""

    _require_fixture(fixture_mode)

    path = _report_path(report_path)

    if path.exists():
        raise FileExistsError(
            "Execution report already exists"
        )

    replay = replay_research_evidence(
        path=capture_path,
        expected_snapshot_fingerprint=
            expected_snapshot_fingerprint,
        expected_head_fingerprint=
            expected_head_fingerprint,
        fixture_mode=True,
    )

    execution = simulate_research_execution(
        snapshot=replay["snapshot"],
        records=replay["records"],
        signal_requests=replay["signal_requests"],
        expected_snapshot_fingerprint=
            expected_snapshot_fingerprint,
        expected_head_fingerprint=
            expected_head_fingerprint,
        bars=bars,
        price_basis=price_basis,
        corporate_actions=corporate_actions,
        fixture_mode=True,
    )

    report = {
        "schema_version": 1,
        "status":
            "SYNTHETIC_EXECUTION_EVIDENCE_RECORDED",
        "scope": SCOPE,
        "replay_manifest":
            replay["replay_manifest"],
        "replay_fingerprint":
            replay["replay_fingerprint"],
        "execution": execution,
        "limitations": [
            "LOCAL_MUTABLE_STORAGE",
            "CALLER_RETAINED_FINGERPRINT_ANCHORS",
            "NO_TRUSTED_EXTERNAL_TIMESTAMP",
            "NO_IMMUTABLE_STORAGE",
            "NO_INDEPENDENT_PROVIDER_CERTIFICATION",
            "NO_ECONOMIC_ACCEPTANCE",
        ],
        **_flags(),
    }

    content = _encode(report)

    descriptor = os.open(
        path,
        os.O_CREAT | os.O_EXCL | os.O_WRONLY,
        0o600,
    )

    try:

        with os.fdopen(descriptor, "wb") as stream:

            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())

    except BaseException:

        path.unlink(missing_ok=True)
        raise

    return {
        "report": report,
        "report_sha256": _digest(content),
        "anchor_retention_required": True,
        **_flags(),
    }


def verify_persisted_execution(
    *,
    capture_path,
    report_path,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    expected_report_sha256,
    fixture_mode=False,
):
    """Verify persisted bytes against caller-supplied anchors."""

    _require_fixture(fixture_mode)

    if (
        type(expected_report_sha256) is not str
        or len(expected_report_sha256) != 64
    ):
        raise ValueError("External report anchor required")

    path = _report_path(report_path)
    content = path.read_bytes()

    if _digest(content) != expected_report_sha256:
        raise ValueError("Execution report anchor mismatch")

    report = json.loads(content)

    if _encode(report) != content:
        raise ValueError("Noncanonical execution report")

    if (
        report["schema_version"] != 1
        or report["scope"] != SCOPE
    ):
        raise ValueError("Invalid execution report scope")

    for field, expected in _flags().items():

        if report.get(field) != expected:
            raise ValueError(
                "Invalid authorization safeguard: "
                + field
            )

    replay = replay_research_evidence(
        path=capture_path,
        expected_snapshot_fingerprint=
            expected_snapshot_fingerprint,
        expected_head_fingerprint=
            expected_head_fingerprint,
        fixture_mode=True,
    )

    if (
        report["replay_manifest"]
        != replay["replay_manifest"]
        or report["replay_fingerprint"]
        != replay["replay_fingerprint"]
    ):
        raise ValueError("Execution evidence binding mismatch")

    execution = dict(report["execution"])

    expected_result = execution.pop(
        "result_fingerprint"
    )

    if protocol_fingerprint(execution) != expected_result:
        raise ValueError("Execution result fingerprint mismatch")

    if (
        protocol_fingerprint(execution["input_record"])
        != execution["input_fingerprint"]
    ):
        raise ValueError("Execution input fingerprint mismatch")

    if (
        execution["input_record"]["signal_evidence"]
        != replay["replay_manifest"]["replayed_sessions"]
    ):
        raise ValueError("Execution signal binding mismatch")

    return {
        "status":
            "SYNTHETIC_EXECUTION_EVIDENCE_VERIFIED",
        "report": report,
        "report_sha256": expected_report_sha256,
        "supplied_report_anchor_checked": True,
        "supplied_snapshot_anchor_checked": True,
        "supplied_head_anchor_checked": True,
        **_flags(),
    }
