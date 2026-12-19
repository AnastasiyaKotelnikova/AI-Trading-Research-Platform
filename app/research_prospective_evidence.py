'''Synthetic prospective protocol and evidence-chain contracts.

No operational collection, strategy execution, model fitting,
production deployment or trading authorization is provided.

Hash chains provide tamper evidence, not immutable storage,
trusted timestamps or independently authenticated provenance.
'''

from collections.abc import Mapping
from datetime import date, datetime, timezone
from math import isfinite
import json
import re

import exchange_calendars as xcals

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
    validate_prospective_protocol,
)


SCHEMA_VERSION = "1.0"
EVIDENCE_SCOPE = "SYNTHETIC_FIXTURE_ONLY"

SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")


def _require_fixture(fixture_mode):
    if fixture_mode is not True:
        raise ValueError("Synthetic fixture mode required")


def _fields(value, expected, name):
    if not isinstance(value, Mapping):
        raise ValueError(name + ": expected mapping")

    if set(value) != set(expected):
        raise ValueError(name + ": invalid field inventory")

    return value


def _text(value, name):
    if (
        type(value) is not str
        or not value.strip()
        or value != value.strip()
    ):
        raise ValueError(name + ": invalid text")

    return value


def _hash(value, name):
    if type(value) is not str:
        raise ValueError(name + ": invalid fingerprint")

    if SHA256_PATTERN.fullmatch(value) is None:
        raise ValueError(name + ": invalid fingerprint")

    return value


def _date(value):
    value = _text(value, "session")

    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        raise ValueError("Invalid session date") from None

    if parsed.isoformat() != value:
        raise ValueError("Noncanonical session date")

    return parsed


def _timestamp(value):
    value = _text(value, "timestamp")

    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        raise ValueError("Invalid timestamp") from None

    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("Timezone required")

    return parsed.astimezone(timezone.utc)


def _utc_text(value):
    return _timestamp(value).isoformat()


def _copy(value):
    return json.loads(
        json.dumps(
            value,
            sort_keys=True,
            allow_nan=False,
        )
    )


def _authorization():
    result = {
        name: False
        for name in AUTHORIZATION_FIELDS
    }

    result["authorization_gates"] = {
        gate: False for gate in "ABCDEFG"
    }

    return result


def _calendar(protocol):
    evaluation = protocol["evaluation"]

    calendar = xcals.get_calendar(
        "XNYS",
        start=evaluation["start"],
        end=evaluation["end"],
    )

    sessions = calendar.sessions_in_range(
        evaluation["start"],
        evaluation["end"],
    )

    return calendar, [
        session.date().isoformat()
        for session in sessions
    ]


def create_protocol_snapshot(
    protocol,
    *,
    snapshot_at,
    fixture_mode=False,
):
    _require_fixture(fixture_mode)

    validated = validate_prospective_protocol(
        protocol,
        fixture_mode=True,
    )

    canonical = validated["canonical_protocol"]

    timestamp = _timestamp(snapshot_at)

    if timestamp < _timestamp(canonical["prepared_at"]):
        raise ValueError("Snapshot predates preparation")

    calendar, sessions = _calendar(canonical)

    evaluation = canonical["evaluation"]

    if len(sessions) < evaluation["extended_sessions"]:
        raise ValueError(
            "Insufficient exchange sessions for declared window"
        )

    first_open = calendar.session_open(
        sessions[0]
    ).to_pydatetime()

    if timestamp >= first_open:
        raise ValueError(
            "Snapshot must precede first evaluation session"
        )

    if timestamp.date() >= _date(evaluation["start"]):
        raise ValueError(
            "Snapshot must precede evaluation start date"
        )

    payload = {
        "schema_version": SCHEMA_VERSION,
        "experiment_id": canonical["experiment_id"],
        "protocol": canonical,
        "protocol_fingerprint": validated["protocol_fingerprint"],
        "snapshot_at": timestamp.isoformat(),
        "exchange_calendar": "XNYS",
        "calendar_version": xcals.__version__,
        "evaluation_sessions": sessions,
        "minimum_sessions": evaluation["minimum_sessions"],
        "extended_sessions": evaluation["extended_sessions"],
        "evidence_scope": EVIDENCE_SCOPE,
        "fixture_mode": True,
    }

    return {
        "payload": payload,
        "snapshot_fingerprint": protocol_fingerprint(payload),
    }


def verify_protocol_snapshot(
    snapshot,
    *,
    expected_snapshot_fingerprint=None,
    fixture_mode=False,
):
    _require_fixture(fixture_mode)

    snapshot = _fields(
        snapshot,
        ("payload", "snapshot_fingerprint"),
        "snapshot",
    )

    payload = _fields(
        snapshot["payload"],
        (
            "schema_version",
            "experiment_id",
            "protocol",
            "protocol_fingerprint",
            "snapshot_at",
            "exchange_calendar",
            "calendar_version",
            "evaluation_sessions",
            "minimum_sessions",
            "extended_sessions",
            "evidence_scope",
            "fixture_mode",
        ),
        "snapshot payload",
    )

    fingerprint = _hash(
        snapshot["snapshot_fingerprint"],
        "snapshot fingerprint",
    )

    if protocol_fingerprint(payload) != fingerprint:
        raise ValueError("Snapshot fingerprint mismatch")

    if expected_snapshot_fingerprint is not None:

        expected = _hash(
            expected_snapshot_fingerprint,
            "expected snapshot fingerprint",
        )

        if fingerprint != expected:
            raise ValueError("Snapshot anchor mismatch")

    rebuilt = create_protocol_snapshot(
        payload["protocol"],
        snapshot_at=payload["snapshot_at"],
        fixture_mode=True,
    )

    if rebuilt != snapshot:
        raise ValueError("Snapshot reconstruction mismatch")

    result = {
        "status": "SYNTHETIC_SNAPSHOT_VERIFIED",
        "snapshot_verified": True,
        "snapshot_fingerprint": fingerprint,
        "protocol_fingerprint": payload["protocol_fingerprint"],
        "exchange_session_count": len(
            payload["evaluation_sessions"]
        ),
        "external_anchor_checked":
            expected_snapshot_fingerprint is not None,
        "immutable_storage_established": False,
        "trusted_timestamp_established": False,
        "evidence_scope": EVIDENCE_SCOPE,
    }

    result.update(_authorization())

    return result


def _artifacts(value, required):
    if not isinstance(value, Mapping):
        raise ValueError("Artifacts must be a mapping")

    if required and not value:
        raise ValueError("Source artifacts required")

    output = {}

    for name, fingerprint in value.items():

        name = _text(name, "artifact name")

        output[name] = _hash(
            fingerprint,
            "artifact fingerprint",
        )

    return dict(sorted(output.items()))


def _candidates(value):
    if type(value) is not list:
        raise ValueError("Candidates must be a list")

    output = []
    symbols = set()

    for index, item in enumerate(value, start=1):

        item = _fields(
            item,
            (
                "symbol",
                "rank",
                "score",
                "approved",
            ),
            "candidate",
        )

        symbol = _text(item["symbol"], "symbol")

        if symbol != symbol.upper():
            raise ValueError("Noncanonical symbol")

        if symbol in symbols:
            raise ValueError("Duplicate candidate symbol")

        symbols.add(symbol)

        if (
            type(item["rank"]) is not int
            or item["rank"] != index
        ):
            raise ValueError("Nonsequential candidate rank")

        score = item["score"]

        if (
            type(score) not in (int, float)
            or not isfinite(score)
        ):
            raise ValueError("Invalid candidate score")

        if type(item["approved"]) is not bool:
            raise ValueError("Invalid candidate approval")

        output.append(dict(item))

    return output


def _normalize_record(
    snapshot,
    record,
    *,
    sequence,
    previous_hash,
    previous_timestamp=None,
):
    payload = snapshot["payload"]

    record = _fields(
        record,
        (
            "session",
            "captured_at",
            "status",
            "source_artifacts",
            "provider_provenance",
            "candidates",
            "corporate_action_status",
            "missing_reason",
        ),
        "evidence record",
    )

    session = _date(record["session"]).isoformat()

    sessions = payload["evaluation_sessions"]

    if sequence > len(sessions):
        raise ValueError("Evaluation window exhausted")

    if session != sessions[sequence - 1]:
        raise ValueError(
            "Session missing, duplicated or out of sequence"
        )

    timestamp = _timestamp(record["captured_at"])

    if timestamp <= _timestamp(payload["snapshot_at"]):
        raise ValueError("Evidence predates snapshot")

    if previous_timestamp is not None:

        if timestamp <= _timestamp(previous_timestamp):
            raise ValueError("Nonincreasing evidence timestamp")

    calendar, _ = _calendar(payload["protocol"])

    close = calendar.session_close(
        session
    ).to_pydatetime()

    if timestamp < close:
        raise ValueError("Evidence captured before session close")

    if sequence < len(sessions):

        next_open = calendar.session_open(
            sessions[sequence]
        ).to_pydatetime()

    else:

        extended_calendar = xcals.get_calendar(
            "XNYS",
            start=session,
            end=(
                _date(session).replace(
                    year=_date(session).year + 1
                ).isoformat()
                if not session.endswith("02-29")
                else str(_date(session).year + 1) + "-03-01"
            ),
        )

        next_session = extended_calendar.next_session(
            session
        )

        next_open = extended_calendar.session_open(
            next_session
        ).to_pydatetime()

    if timestamp >= next_open:
        raise ValueError("Evidence captured after entry boundary")

    status = record["status"]

    if status not in ("CAPTURED", "MISSING"):
        raise ValueError("Invalid evidence status")

    artifacts = _artifacts(
        record["source_artifacts"],
        required=status == "CAPTURED",
    )

    candidates = _candidates(record["candidates"])

    provider = _text(
        record["provider_provenance"],
        "provider provenance",
    )

    corporate_actions = record["corporate_action_status"]

    if corporate_actions not in (
        "FIXTURE_ACTIONS_RECORDED",
        "FIXTURE_NO_ACTIONS_DECLARED",
        "UNKNOWN",
    ):
        raise ValueError("Invalid corporate action status")

    if status == "CAPTURED":

        if record["missing_reason"] is not None:
            raise ValueError("Unexpected missing reason")

    else:

        _text(record["missing_reason"], "missing reason")

        if candidates:
            raise ValueError(
                "Missing session cannot contain candidates"
            )

    return {
        "sequence": sequence,
        "snapshot_fingerprint":
            snapshot["snapshot_fingerprint"],
        "previous_hash": previous_hash,
        "session": session,
        "captured_at": timestamp.isoformat(),
        "status": status,
        "source_artifacts": artifacts,
        "provider_provenance": provider,
        "candidates": candidates,
        "corporate_action_status": corporate_actions,
        "missing_reason": record["missing_reason"],
        "evidence_scope": EVIDENCE_SCOPE,
    }


def verify_evidence_chain(
    snapshot,
    records,
    *,
    expected_snapshot_fingerprint=None,
    expected_head_fingerprint=None,
    fixture_mode=False,
):
    _require_fixture(fixture_mode)

    verify_protocol_snapshot(
        snapshot,
        expected_snapshot_fingerprint=
            expected_snapshot_fingerprint,
        fixture_mode=True,
    )

    if type(records) is not list:
        raise ValueError("Evidence chain must be a list")

    previous_hash = snapshot["snapshot_fingerprint"]
    previous_timestamp = None
    captured = 0
    missing = 0

    raw_fields = (
        "session",
        "captured_at",
        "status",
        "source_artifacts",
        "provider_provenance",
        "candidates",
        "corporate_action_status",
        "missing_reason",
    )

    for sequence, envelope in enumerate(records, start=1):

        envelope = _fields(
            envelope,
            ("payload", "record_fingerprint"),
            "evidence envelope",
        )

        payload = _fields(
            envelope["payload"],
            raw_fields + (
                "sequence",
                "snapshot_fingerprint",
                "previous_hash",
                "evidence_scope",
            ),
            "record payload",
        )

        normalized = _normalize_record(
            snapshot,
            {
                name: payload[name]
                for name in raw_fields
            },
            sequence=sequence,
            previous_hash=previous_hash,
            previous_timestamp=previous_timestamp,
        )

        if normalized != payload:
            raise ValueError("Evidence reconstruction mismatch")

        fingerprint = _hash(
            envelope["record_fingerprint"],
            "record fingerprint",
        )

        if protocol_fingerprint(payload) != fingerprint:
            raise ValueError("Evidence fingerprint mismatch")

        previous_hash = fingerprint
        previous_timestamp = payload["captured_at"]

        if payload["status"] == "CAPTURED":
            captured += 1
        else:
            missing += 1

    if expected_head_fingerprint is not None:

        expected = _hash(
            expected_head_fingerprint,
            "expected head fingerprint",
        )

        if previous_hash != expected:
            raise ValueError("Evidence head anchor mismatch")

    planned = len(
        snapshot["payload"]["evaluation_sessions"]
    )

    result = {
        "status": "SYNTHETIC_EVIDENCE_CHAIN_VERIFIED",
        "chain_verified": True,
        "record_count": len(records),
        "captured_sessions": captured,
        "missing_sessions": missing,
        "unrecorded_sessions": planned - len(records),
        "planned_sessions": planned,
        "head_fingerprint": previous_hash,
        "recorded_coverage":
            captured / len(records) if records else 0.0,
        "planned_coverage": captured / planned,
        "minimum_capture_count_reached":
            captured >= snapshot["payload"]["minimum_sessions"],
        "extended_capture_count_reached":
            captured >= snapshot["payload"]["extended_sessions"],
        "evaluation_complete": False,
        "external_snapshot_anchor_checked":
            expected_snapshot_fingerprint is not None,
        "external_head_anchor_checked":
            expected_head_fingerprint is not None,
        "immutable_storage_established": False,
        "trusted_timestamp_established": False,
        "source_artifacts_independently_verified": False,
        "evidence_scope": EVIDENCE_SCOPE,
    }

    result.update(_authorization())

    return result


def append_evidence_record(
    snapshot,
    records,
    record,
    *,
    fixture_mode=False,
):
    _require_fixture(fixture_mode)

    verified = verify_evidence_chain(
        snapshot,
        records,
        fixture_mode=True,
    )

    previous_timestamp = (
        records[-1]["payload"]["captured_at"]
        if records else None
    )

    payload = _normalize_record(
        snapshot,
        record,
        sequence=len(records) + 1,
        previous_hash=verified["head_fingerprint"],
        previous_timestamp=previous_timestamp,
    )

    output = _copy(records)

    output.append({
        "payload": payload,
        "record_fingerprint": protocol_fingerprint(payload),
    })

    return output
