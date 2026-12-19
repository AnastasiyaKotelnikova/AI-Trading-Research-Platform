"""Transactional persistence for synthetic prospective evidence."""

from collections.abc import Mapping
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import json
import os
import sqlite3

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)

from app.research_prospective_evidence import (
    verify_protocol_snapshot,
    append_evidence_record,
    verify_evidence_chain,
)


SCHEMA_VERSION = 1

STORE_SCOPE = "SYNTHETIC_PROSPECTIVE_EVIDENCE_ONLY"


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
    )


def _decode(value):
    return json.loads(value)


def _digest(value):
    return sha256(value).hexdigest()


def _path(value):
    path = Path(value).resolve()

    if not path.name.endswith(".synthetic.sqlite3"):
        raise ValueError("Synthetic database suffix required")

    project = Path(__file__).resolve().parents[1]

    if path == project or project in path.parents:
        raise ValueError("Store must be outside project directory")

    if not path.parent.is_dir():
        raise ValueError("Store parent directory must exist")

    return path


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


@contextmanager
def _connection(path, *, writable=False):
    mode = "rw" if writable else "ro"

    connection = sqlite3.connect(
        path.as_uri() + "?mode=" + mode,
        uri=True,
        timeout=10.0,
        isolation_level=None,
    )

    try:
        connection.execute("PRAGMA foreign_keys=ON")

        if writable:
            connection.execute("PRAGMA synchronous=FULL")
            connection.execute("BEGIN IMMEDIATE")
        else:
            connection.execute("BEGIN")

        yield connection

        connection.commit()

    except BaseException:
        connection.rollback()
        raise

    finally:
        connection.close()


def initialize_capture_store(
    *,
    path,
    snapshot,
    expected_snapshot_fingerprint,
    fixture_mode=False,
):
    """Create a new synthetic store without replacing any file."""

    _require_fixture(fixture_mode)

    path = _path(path)

    if expected_snapshot_fingerprint is None:
        raise ValueError("Snapshot anchor required")

    verify_protocol_snapshot(
        snapshot,
        expected_snapshot_fingerprint=expected_snapshot_fingerprint,
        fixture_mode=True,
    )

    snapshot_json = _encode(snapshot)

    descriptor = os.open(
        path,
        os.O_CREAT | os.O_EXCL | os.O_WRONLY,
        0o600,
    )

    os.close(descriptor)

    try:
        with _connection(path, writable=True) as connection:

            connection.execute(
                """
                CREATE TABLE metadata (
                    id INTEGER PRIMARY KEY CHECK(id = 1),
                    schema_version INTEGER NOT NULL,
                    scope TEXT NOT NULL,
                    snapshot_json TEXT NOT NULL,
                    snapshot_fingerprint TEXT NOT NULL
                )
                """
            )

            connection.execute(
                """
                CREATE TABLE sessions (
                    sequence INTEGER PRIMARY KEY,
                    session TEXT NOT NULL UNIQUE,
                    record_json TEXT NOT NULL,
                    chain_record_json TEXT NOT NULL,
                    record_fingerprint TEXT NOT NULL UNIQUE
                )
                """
            )

            connection.execute(
                """
                CREATE TABLE artifacts (
                    sequence INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    sha256 TEXT NOT NULL,
                    content BLOB NOT NULL,
                    PRIMARY KEY(sequence, name),
                    FOREIGN KEY(sequence)
                        REFERENCES sessions(sequence)
                )
                """
            )

            connection.execute(
                """
                INSERT INTO metadata VALUES (?, ?, ?, ?, ?)
                """,
                (
                    1,
                    SCHEMA_VERSION,
                    STORE_SCOPE,
                    snapshot_json,
                    expected_snapshot_fingerprint,
                ),
            )

    except BaseException:
        path.unlink(missing_ok=True)
        raise

    return {
        "status": "SYNTHETIC_CAPTURE_STORE_INITIALIZED",
        "snapshot_fingerprint": expected_snapshot_fingerprint,
        "record_count": 0,
        **_flags(),
    }


def _artifact_bytes(artifacts):
    if not isinstance(artifacts, Mapping):
        raise ValueError("Artifacts must be a mapping")

    output = {}

    for name, content in artifacts.items():

        if (
            type(name) is not str
            or not name
            or name != name.strip()
        ):
            raise ValueError("Invalid artifact name")

        if type(content) is not bytes:
            raise ValueError("Original artifact bytes required")

        output[name] = content

    return dict(sorted(output.items()))


def _artifact_hashes(artifacts):
    return {
        name: _digest(content)
        for name, content in artifacts.items()
    }


def _load(
    connection,
    *,
    expected_snapshot_fingerprint,
    expected_head_fingerprint=None,
):
    if expected_snapshot_fingerprint is None:
        raise ValueError("Snapshot anchor required")

    integrity = connection.execute(
        "PRAGMA integrity_check"
    ).fetchall()

    if integrity != [("ok",)]:
        raise ValueError("Database integrity failure")

    if connection.execute(
        "PRAGMA foreign_key_check"
    ).fetchall():
        raise ValueError("Orphaned artifact detected")

    metadata = connection.execute(
        """
        SELECT schema_version, scope, snapshot_json,
               snapshot_fingerprint
        FROM metadata WHERE id = 1
        """
    ).fetchone()

    if metadata is None:
        raise ValueError("Store metadata missing")

    version, scope, snapshot_json, stored_anchor = metadata

    if version != SCHEMA_VERSION or scope != STORE_SCOPE:
        raise ValueError("Unsupported capture store")

    if stored_anchor != expected_snapshot_fingerprint:
        raise ValueError("Snapshot anchor mismatch")

    snapshot = _decode(snapshot_json)

    verify_protocol_snapshot(
        snapshot,
        expected_snapshot_fingerprint=expected_snapshot_fingerprint,
        fixture_mode=True,
    )

    records = []
    session_records = []
    checked_artifacts = 0

    rows = connection.execute(
        """
        SELECT sequence, session, record_json,
               chain_record_json, record_fingerprint
        FROM sessions ORDER BY sequence
        """
    ).fetchall()

    for expected_sequence, row in enumerate(rows, start=1):

        sequence, session, record_json, chain_json, fingerprint = row

        if sequence != expected_sequence:
            raise ValueError("Nonsequential stored record")

        record = _decode(record_json)
        chain_record = _decode(chain_json)

        if record["session"] != session:
            raise ValueError("Stored session mismatch")

        artifacts = connection.execute(
            """
            SELECT name, sha256, content
            FROM artifacts
            WHERE sequence = ?
            ORDER BY name
            """,
            (sequence,),
        ).fetchall()

        actual_hashes = {}

        for name, stored_hash, content in artifacts:

            actual = _digest(content)

            if actual != stored_hash:
                raise ValueError("Artifact content mismatch: " + name)

            actual_hashes[name] = actual
            checked_artifacts += 1

        if actual_hashes != record["source_artifacts"]:
            raise ValueError("Artifact inventory mismatch")

        if chain_record["record_fingerprint"] != fingerprint:
            raise ValueError("Stored record fingerprint mismatch")

        rebuilt = append_evidence_record(
            snapshot,
            records,
            record,
            fixture_mode=True,
        )

        if rebuilt[-1] != chain_record:
            raise ValueError("Stored evidence reconstruction mismatch")

        records = rebuilt
        session_records.append(record)

    verified = verify_evidence_chain(
        snapshot,
        records,
        expected_snapshot_fingerprint=expected_snapshot_fingerprint,
        expected_head_fingerprint=expected_head_fingerprint,
        fixture_mode=True,
    )

    head = (
        records[-1]["record_fingerprint"]
        if records
        else None
    )

    return {
        "status": "SYNTHETIC_CAPTURE_STORE_VERIFIED",
        "snapshot": snapshot,
        "snapshot_fingerprint": expected_snapshot_fingerprint,
        "records": records,
        "session_records": session_records,
        "record_count": len(records),
        "artifact_count": checked_artifacts,
        "head_fingerprint": head,
        "head_anchor_checked":
            expected_head_fingerprint is not None,
        "evidence_verification": verified,
        "limitations": [
            "LOCAL_MUTABLE_STORAGE",
            "NO_TRUSTED_TIMESTAMP",
            "NO_INDEPENDENT_PROVIDER_CERTIFICATION",
            "EXTERNAL_HEAD_ANCHOR_REQUIRED_TO_DETECT_TRUNCATION",
            "ARTIFACT_CONTENT_NOT_INDEPENDENTLY_CERTIFIED",
        ],
        **_flags(),
    }


def verify_capture_store(
    *,
    path,
    expected_snapshot_fingerprint,
    expected_head_fingerprint=None,
    fixture_mode=False,
):
    """Read and verify stored evidence without modifying it."""

    _require_fixture(fixture_mode)

    path = _path(path)

    with _connection(path) as connection:

        return _load(
            connection,
            expected_snapshot_fingerprint=expected_snapshot_fingerprint,
            expected_head_fingerprint=expected_head_fingerprint,
        )


def capture_session(
    *,
    path,
    record,
    artifacts,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    fixture_mode=False,
):
    """Append one session and its artifacts in one transaction."""

    _require_fixture(fixture_mode)

    path = _path(path)

    if not isinstance(record, Mapping):
        raise ValueError("Evidence record must be a mapping")

    record = _decode(_encode(record))
    artifacts = _artifact_bytes(artifacts)

    if record.get("source_artifacts") != _artifact_hashes(artifacts):
        raise ValueError("Declared artifact fingerprints do not match bytes")

    with _connection(path, writable=True) as connection:

        current = _load(
            connection,
            expected_snapshot_fingerprint=expected_snapshot_fingerprint,
            expected_head_fingerprint=expected_head_fingerprint,
        )

        if current["head_fingerprint"] != expected_head_fingerprint:
            raise ValueError("Stale or missing head anchor")

        records = append_evidence_record(
            current["snapshot"],
            current["records"],
            record,
            fixture_mode=True,
        )

        new_record = records[-1]
        sequence = len(records)

        fingerprint = new_record["record_fingerprint"]

        connection.execute(
            """
            INSERT INTO sessions VALUES (?, ?, ?, ?, ?)
            """,
            (
                sequence,
                record["session"],
                _encode(record),
                _encode(new_record),
                fingerprint,
            ),
        )

        for name, content in artifacts.items():

            connection.execute(
                """
                INSERT INTO artifacts VALUES (?, ?, ?, ?)
                """,
                (
                    sequence,
                    name,
                    _digest(content),
                    content,
                ),
            )

        result = _load(
            connection,
            expected_snapshot_fingerprint=expected_snapshot_fingerprint,
            expected_head_fingerprint=fingerprint,
        )

    result["status"] = "SYNTHETIC_SESSION_CAPTURED"

    return result


def read_capture_artifact(
    *,
    path,
    session,
    name,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    fixture_mode=False,
):
    """Return original artifact bytes after complete verification."""

    _require_fixture(fixture_mode)

    if expected_head_fingerprint is None:
        raise ValueError("Head anchor required")

    path = _path(path)

    with _connection(path) as connection:

        _load(
            connection,
            expected_snapshot_fingerprint=expected_snapshot_fingerprint,
            expected_head_fingerprint=expected_head_fingerprint,
        )

        row = connection.execute(
            """
            SELECT artifacts.content
            FROM artifacts
            JOIN sessions
            ON artifacts.sequence = sessions.sequence
            WHERE sessions.session = ?
              AND artifacts.name = ?
            """,
            (session, name),
        ).fetchone()

        if row is None:
            raise KeyError("Artifact not found")

        return row[0]
