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

ROSTER_SCHEMA = "O7_SYNTHETIC_ROSTER_V1"
SECTOR_SCHEMA = "O7_SYNTHETIC_SECTOR_V1"


def verify_universe_sector_sources(
    *,
    request,
    membership_evidence,
    sector_evidence,
    session_close,
    fixture_mode=False,
):
    """Bind two separately supplied, dated synthetic source snapshots.

    Declared completeness is not independent provider completeness.
    A current undated ticker cache cannot satisfy this contract.
    """
    legacy._require_fixture(fixture_mode)
    day = request["signal_session"]
    decision = request["decision_at"]
    if (type(day) is not date or session_close.tzinfo is None
            or decision.tzinfo is None or session_close > decision):
        raise ValueError("Invalid universe decision chronology")

    def snapshot(blob, schema, extra, rows_key):
        if type(blob) is not bytes:
            raise ValueError("Original universe and sector source bytes required")
        obj = json.loads(blob)
        if type(obj) is not dict or legacy._encode(obj) != blob:
            raise ValueError("Noncanonical universe or sector evidence")
        common = {
            "schema", "publisher", "signal_session", "observed_at",
            "received_at", "complete", "row_count", rows_key,
        }
        if set(obj) != common | extra or obj["schema"] != schema:
            raise ValueError("Invalid universe or sector schema")
        if (type(obj["publisher"]) is not str
                or not obj["publisher"].strip()
                or obj["publisher"].strip() != obj["publisher"]):
            raise ValueError("Universe or sector publisher required")
        if obj["signal_session"] != day.isoformat():
            raise ValueError("Noncontemporaneous universe or sector snapshot")
        if (type(obj["observed_at"]) is not str
                or type(obj["received_at"]) is not str):
            raise ValueError("Snapshot timestamps required")
        observed = legacy._timestamp(obj["observed_at"])
        received = legacy._timestamp(obj["received_at"])
        if not session_close <= observed <= received <= decision:
            raise ValueError("Invalid universe or sector snapshot chronology")
        rows = obj[rows_key]
        if (obj["complete"] is not True or type(rows) is not list
                or type(obj["row_count"]) is not int
                or obj["row_count"] != len(rows) or not rows):
            raise ValueError("Incomplete declared source inventory")
        return obj, received

    roster, roster_received = snapshot(
        membership_evidence, ROSTER_SCHEMA, {"covered_exchanges"}, "members",
    )
    sectors, sector_received = snapshot(
        sector_evidence, SECTOR_SCHEMA, {"taxonomy"}, "classifications",
    )
    exchanges = sorted(request["allowed_exchanges"])
    if not exchanges or legacy._encode(roster["covered_exchanges"]) != legacy._encode(exchanges):
        raise ValueError("Roster exchange coverage mismatch")
    taxonomy = sectors["taxonomy"]
    if type(taxonomy) is not str or not taxonomy.strip() or taxonomy.strip() != taxonomy:
        raise ValueError("Explicit sector taxonomy required")

    members, classifications = [], []
    identities, tickers = set(), set()
    for security in sorted(request["securities"], key=lambda s: s.security_id):
        sid, ticker = security.security_id, security.ticker
        if (type(sid) is not str or not sid or type(ticker) is not str or not ticker
                or sid in identities or ticker in tickers):
            raise ValueError("Ambiguous universe identity")
        identities.add(sid)
        tickers.add(ticker)
        if (security.membership_date != day or security.membership_verified is not True
                or security.identity_verified is not True
                or security.sector_verified is not True
                or type(security.sector) is not str
                or not security.sector.strip()
                or security.sector != security.sector.strip()
                or security.sector.casefold() in {"unknown", "n/a", "none", "unclassified"}):
            raise ValueError("Unverified universe or sector classification")
        if (security.available_at.tzinfo is None
                or not max(roster_received, sector_received) <= security.available_at <= decision):
            raise ValueError("Security evidence precedes its source receipt")
        members.append({
            "security_id": sid, "ticker": ticker,
            "security_type": security.security_type, "exchange": security.exchange,
            "listing_date": security.listing_date.isoformat(),
            "delisting_date": (security.delisting_date.isoformat()
                                if security.delisting_date is not None else None),
            "membership_date": day.isoformat(), "test_issue": security.test_issue,
        })
        classifications.append({
            "security_id": sid, "ticker": ticker, "sector": security.sector,
            "sector_as_of": day.isoformat(),
        })
    if not identities or legacy._encode(roster["members"]) != legacy._encode(members):
        raise ValueError("Roster membership inventory or fields mismatch")
    if legacy._encode(sectors["classifications"]) != legacy._encode(classifications):
        raise ValueError("Sector classification inventory or fields mismatch")
    return {
        "signal_session": day.isoformat(),
        "membership_source_fingerprint": sha256(membership_evidence).hexdigest(),
        "sector_source_fingerprint": sha256(sector_evidence).hexdigest(),
        "membership_publisher": roster["publisher"],
        "sector_publisher": sectors["publisher"],
        "taxonomy": taxonomy,
        "security_count": len(identities),
        "covered_exchanges": exchanges,
        "synthetic_roster_bound": True,
        "synthetic_classification_bound": True,
        "provider_authenticity_verified": False,
        "operational_roster_completeness_verified": False,
        "operational_classification_verified": False,
    }
