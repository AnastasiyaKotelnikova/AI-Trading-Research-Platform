"""Opt-in synthetic source field checks for the O7 preflight store.

Each digest names canonical UTF-8 JSON (legacy._encode). The object contains
schema, publisher, received_at, signal_session, securities and bars. Arrays
follow request order within each digest (history keys sorted). Rows carry
all request fields except the enclosing digest. Security rows additionally
carry sector_as_of for the signal date. Times are declared fixture evidence.
"""
import json
from datetime import date
from hashlib import sha256

from app import research_evidence_integration as legacy
from app import research_preflight_capture as capture
from app import research_prospective_capture as store
from app.research_prospective_protocol import protocol_fingerprint

SCHEMA = "O7_SYNTHETIC_SOURCE_V1"


def _verify(encoded, sources):
    request = json.loads(encoded)
    session = request["signal_session"]
    decision = legacy._timestamp(request["decision_at"])
    groups = {}
    identities, observations = set(), set()

    def add(kind, row):
        key = row.pop("source_fingerprint")
        group = groups.setdefault(key, {"securities": [], "bars": []})
        group[kind].append(row)

    for security in request["securities"]:
        sid = security["security_id"]
        if sid in identities:
            raise ValueError("Duplicate security")
        identities.add(sid)
        security["sector_as_of"] = session
        add("securities", security)
    for sid, rows in sorted(request["observations_by_security"].items()):
        if sid not in identities:
            raise ValueError("Unknown history identity")
        for bar in rows:
            identity = (sid, bar["session"])
            if (bar["security_id"] != sid or identity in observations
                    or date.fromisoformat(bar["session"]) > date.fromisoformat(session)):
                raise ValueError("Invalid source bar identity or date")
            observations.add(identity)
            add("bars", bar)

    if not identities or groups.keys() != sources.keys():
        raise ValueError("Source inventory mismatch")
    for key, group in groups.items():
        blob = sources[key]
        if sha256(blob).hexdigest() != key:
            raise ValueError("Source digest mismatch")
        obj = json.loads(blob.decode("utf-8"))
        if not isinstance(obj, dict):
            raise ValueError("Source object required")
        publisher, stamp = obj.get("publisher"), obj.get("received_at")
        if (type(publisher) is not str or not publisher.strip()
                or publisher.strip() != publisher or type(stamp) is not str):
            raise ValueError("Source attribution and receipt required")
        received = legacy._timestamp(stamp)
        if received > decision or any(
                legacy._timestamp(row["available_at"]) > received
                for rows in group.values() for row in rows):
            raise ValueError("Invalid source receipt chronology")
        expected = dict(schema=SCHEMA, publisher=publisher, received_at=stamp,
                        signal_session=session, **group)
        # Byte equality also rejects duplicate JSON keys and true/1 substitution.
        if legacy._encode(expected) != blob:
            raise ValueError("Source fields or canonical encoding mismatch")
    return {"session": session, "source_digests": sorted(groups),
            "security_count": len(identities), "bar_count": len(observations)}


def capture_source_session(*, path, request, source_artifacts, corporate_action_status,
                           expected_snapshot_fingerprint, expected_head_fingerprint,
                           fixture_mode=False):
    legacy._require_fixture(fixture_mode)
    anchors = dict(path=path, expected_snapshot_fingerprint=expected_snapshot_fingerprint,
                   expected_head_fingerprint=expected_head_fingerprint, fixture_mode=True)
    sources = store._artifact_bytes(source_artifacts)
    encoded = legacy._encode_request(request)
    summary = _verify(encoded, sources)
    normalized = legacy._decode_request(encoded)
    if legacy._encode_request(normalized) != encoded:
        raise ValueError("Noncanonical source request")
    if expected_head_fingerprint is not None:
        replay_source_evidence(**anchors)
    saved = capture.capture_preflight_session(
        **anchors, request=normalized, source_artifacts=sources,
        corporate_action_status=corporate_action_status)
    return {**saved, "source_schema": SCHEMA, "matched_source_rows": summary}


def replay_source_evidence(*, path, expected_snapshot_fingerprint,
                           expected_head_fingerprint, fixture_mode=False):
    legacy._require_fixture(fixture_mode)
    anchors = dict(expected_snapshot_fingerprint=expected_snapshot_fingerprint,
                   expected_head_fingerprint=expected_head_fingerprint)
    replay = capture.replay_preflight_evidence(path=path, **anchors, fixture_mode=True)
    summaries = []
    # Recheck the same pinned chain in the transaction used to read source bytes.
    with store._connection(store._path(path)) as db:
        current = store._load(db, **anchors)
        if current["head_fingerprint"] != expected_head_fingerprint:
            raise ValueError("Source replay head changed")
        for seq, row in enumerate(current["session_records"], 1):
            if row["status"] == "MISSING":
                continue
            raw = dict(db.execute("SELECT name,content FROM artifacts WHERE sequence=?",
                                  (seq,)).fetchall())
            sources = {k[len(capture.PREFIX):]: v for k, v in raw.items()
                       if k.startswith(capture.PREFIX)}
            summaries.append(_verify(raw[legacy.REQUEST_ARTIFACT], sources))
    manifest = {"schema": SCHEMA, "preflight_replay": replay["replay_fingerprint"],
                "matched_sessions": summaries, **anchors}
    return {**replay, "source_manifest": manifest,
            "source_manifest_fingerprint": protocol_fingerprint(manifest)}
