"""O5-F: synthetic persistent evidence acceptance."""

from contextlib import closing
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import timedelta

import json
import sqlite3
import exchange_calendars as xcals
import pytest

from app.research_prospective_capture import (
    initialize_capture_store,
    verify_capture_store,
    capture_session,
    read_capture_artifact,
)

from app.research_evidence_integration import (
    capture_research_session,
    capture_missing_research_session,
    replay_research_evidence,
    persist_research_execution,
    verify_persisted_execution,
    REQUEST_ARTIFACT,
    RESULT_ARTIFACT,
)

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
)

from tests.test_research_execution_integration import (
    scenario,
)


@pytest.fixture
def stored(scenario):

    arguments, prepared = scenario

    with TemporaryDirectory() as directory:

        directory = Path(directory)

        path = directory / "evidence.synthetic.sqlite3"

        anchor = arguments[
            "expected_snapshot_fingerprint"
        ]

        initialize_capture_store(
            path=path,
            snapshot=arguments["snapshot"],
            expected_snapshot_fingerprint=anchor,
            fixture_mode=True,
        )

        request = next(
            iter(arguments["signal_requests"].values())
        )

        captured = capture_research_session(
            path=path,
            request=request,
            corporate_action_status=
                "FIXTURE_NO_ACTIONS_DECLARED",
            expected_snapshot_fingerprint=anchor,
            expected_head_fingerprint=None,
            fixture_mode=True,
        )

        yield {
            "directory": directory,
            "path": path,
            "snapshot": arguments["snapshot"],
            "snapshot_anchor": anchor,
            "head": captured["head_fingerprint"],
            "request": request,
            "bars": arguments["bars"],
        }


def replay(stored, **changes):

    arguments = {
        "path": stored["path"],
        "expected_snapshot_fingerprint":
            stored["snapshot_anchor"],
        "expected_head_fingerprint":
            stored["head"],
        "fixture_mode": True,
    }

    arguments.update(changes)

    return replay_research_evidence(**arguments)


def persist(stored, **changes):

    arguments = {
        "capture_path": stored["path"],
        "report_path":
            stored["directory"] / "result.synthetic.json",
        "expected_snapshot_fingerprint":
            stored["snapshot_anchor"],
        "expected_head_fingerprint":
            stored["head"],
        "bars": stored["bars"],
        "price_basis": "AS_TRADED_UNADJUSTED",
        "fixture_mode": True,
    }

    arguments.update(changes)

    return persist_research_execution(**arguments)


def verify(stored, anchor, **changes):

    arguments = {
        "capture_path": stored["path"],
        "report_path":
            stored["directory"] / "result.synthetic.json",
        "expected_snapshot_fingerprint":
            stored["snapshot_anchor"],
        "expected_head_fingerprint":
            stored["head"],
        "expected_report_sha256": anchor,
        "fixture_mode": True,
    }

    arguments.update(changes)

    return verify_persisted_execution(**arguments)


def modify(stored, statement):

    with closing(
        sqlite3.connect(stored["path"])
    ) as connection:

        with connection:
            connection.execute(statement)


def test_persistent_signal_replay(stored):

    result = replay(stored)

    assert result["status"] == (
        "SYNTHETIC_O5D_EVIDENCE_REPLAY_VERIFIED"
    )

    assert result["replay_manifest"]["record_count"] == 1

    assert result["supplied_head_anchor_checked"]

    request = next(
        iter(result["signal_requests"].values())
    )

    assert request == stored["request"]


def test_replay_determinism(stored):

    first = replay(stored)
    second = replay(stored)

    assert first["replay_manifest"] == (
        second["replay_manifest"]
    )

    assert first["replay_fingerprint"] == (
        second["replay_fingerprint"]
    )


def test_missing_head_rejected(stored):

    with pytest.raises(ValueError):

        replay(
            stored,
            expected_head_fingerprint=None,
        )


def test_wrong_head_rejected(stored):

    with pytest.raises(ValueError):

        replay(
            stored,
            expected_head_fingerprint="b" * 64,
        )


def test_stale_capture_anchor_rejected(stored):

    with pytest.raises(ValueError):

        capture_research_session(
            path=stored["path"],
            request=stored["request"],
            corporate_action_status=
                "FIXTURE_NO_ACTIONS_DECLARED",
            expected_snapshot_fingerprint=
                stored["snapshot_anchor"],
            expected_head_fingerprint=None,
            fixture_mode=True,
        )

    assert replay(stored)[
        "replay_manifest"
    ]["record_count"] == 1


def test_missing_session_preserved(stored):

    session = stored["snapshot"][
        "payload"
    ]["evaluation_sessions"][1]

    calendar = xcals.get_calendar(
        "XNYS",
        start="2026-07-01",
        end="2027-12-31",
    )

    timestamp = (
        calendar.session_close(session)
        .to_pydatetime()
        + timedelta(minutes=5)
    ).isoformat()

    captured = capture_missing_research_session(
        path=stored["path"],
        session=session,
        captured_at=timestamp,
        missing_reason="SYNTHETIC_MISSING_DATA",
        expected_snapshot_fingerprint=
            stored["snapshot_anchor"],
        expected_head_fingerprint=
            stored["head"],
        fixture_mode=True,
    )

    result = replay(
        stored,
        expected_head_fingerprint=
            captured["head_fingerprint"],
    )

    assert result["replay_manifest"][
        "missing_sessions"
    ] == [session]

    assert len(result["signal_requests"]) == 1


def test_artifact_mutation_detected(stored):

    modify(
        stored,
        "UPDATE artifacts SET content = X'00'",
    )

    with pytest.raises(ValueError):
        replay(stored)


def test_truncated_chain_detected(stored):

    modify(stored, "DELETE FROM artifacts")
    modify(stored, "DELETE FROM sessions")

    with pytest.raises(ValueError):
        replay(stored)


def test_rechained_signal_forgery_detected(stored):

    current = verify_capture_store(
        path=stored["path"],
        expected_snapshot_fingerprint=
            stored["snapshot_anchor"],
        expected_head_fingerprint=stored["head"],
        fixture_mode=True,
    )

    record = deepcopy(
        current["session_records"][0]
    )

    artifacts = {
        name: read_capture_artifact(
            path=stored["path"],
            session=record["session"],
            name=name,
            expected_snapshot_fingerprint=
                stored["snapshot_anchor"],
            expected_head_fingerprint=stored["head"],
            fixture_mode=True,
        )
        for name in (
            REQUEST_ARTIFACT,
            RESULT_ARTIFACT,
        )
    }

    forged = json.loads(
        artifacts[RESULT_ARTIFACT]
    )

    forged["integration_fingerprint"] = "0" * 64

    artifacts[RESULT_ARTIFACT] = json.dumps(
        forged,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")

    record["source_artifacts"] = {
        name: sha256(content).hexdigest()
        for name, content in artifacts.items()
    }

    path = (
        stored["directory"]
        / "forged.synthetic.sqlite3"
    )

    initialize_capture_store(
        path=path,
        snapshot=stored["snapshot"],
        expected_snapshot_fingerprint=
            stored["snapshot_anchor"],
        fixture_mode=True,
    )

    forged_capture = capture_session(
        path=path,
        record=record,
        artifacts=artifacts,
        expected_snapshot_fingerprint=
            stored["snapshot_anchor"],
        expected_head_fingerprint=None,
        fixture_mode=True,
    )

    with pytest.raises(
        ValueError,
        match="Deterministic O5-D replay mismatch",
    ):

        replay(
            stored,
            path=path,
            expected_head_fingerprint=
                forged_capture["head_fingerprint"],
        )


def test_execution_report_roundtrip(stored):

    created = persist(stored)

    result = verify(
        stored,
        created["report_sha256"],
    )

    assert result["status"] == (
        "SYNTHETIC_EXECUTION_EVIDENCE_VERIFIED"
    )

    assert result["report"] == created["report"]

    assert result["report"]["execution"][
        "synthetic_execution_complete"
    ]

    assert result["supplied_report_anchor_checked"]


def test_execution_report_reproducibility(stored):

    first = persist(stored)

    second = persist(
        stored,
        report_path=(
            stored["directory"]
            / "second.synthetic.json"
        ),
    )

    assert first["report_sha256"] == (
        second["report_sha256"]
    )


def test_report_overwrite_prohibited(stored):

    created = persist(stored)

    with pytest.raises(FileExistsError):
        persist(stored)

    assert verify(
        stored,
        created["report_sha256"],
    )["supplied_report_anchor_checked"]


def test_report_mutation_detected(stored):

    created = persist(stored)

    path = (
        stored["directory"]
        / "result.synthetic.json"
    )

    path.write_bytes(
        path.read_bytes() + b" "
    )

    with pytest.raises(ValueError):

        verify(
            stored,
            created["report_sha256"],
        )


def test_report_anchor_required(stored):

    persist(stored)

    with pytest.raises(ValueError):
        verify(stored, None)


def test_fixture_mode_required(stored):

    with pytest.raises(PermissionError):
        replay(stored, fixture_mode=False)

    with pytest.raises(PermissionError):
        persist(stored, fixture_mode=False)


def test_report_scope_restriction(stored):

    with pytest.raises(ValueError):

        persist(
            stored,
            report_path=(
                stored["directory"]
                / "production.json"
            ),
        )


def test_authorization_gates_closed(stored):

    created = persist(stored)

    result = verify(
        stored,
        created["report_sha256"],
    )

    for output in (
        created,
        created["report"],
        result,
    ):

        for field in AUTHORIZATION_FIELDS:
            assert output[field] is False

        assert output["execution_authorized"] is False

        assert output[
            "trusted_timestamp_established"
        ] is False

        assert output[
            "immutable_storage_established"
        ] is False

        assert output[
            "independent_anchor_trust_established"
        ] is False

        assert output[
            "persistent_collection_authorized"
        ] is False
