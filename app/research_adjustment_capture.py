"""O7-A synthetic adjustment-aware evidence capture and replay."""

import json
from dataclasses import asdict
from datetime import date, timedelta

import exchange_calendars as xcals

from app import research_evidence_integration as legacy
from app import research_preflight_capture as preflight
from app import research_prospective_capture as store
from app import research_source_binding as source
from app import research_identity_continuity as identity

from app.research_adjustment_provenance import (
    ActionEvidence,
    ActionCoverage,
    validate_adjustments,
)

from app.research_corporate_actions import CorporateAction
from app.research_prospective_protocol import protocol_fingerprint


SCHEMA = "O7_SYNTHETIC_ADJUSTMENT_V1"
EVIDENCE = "o7_adjustment_evidence"
REPORT = "o7_adjustment_report"
MEMBERSHIP = "o7_universe_membership_source"
SECTORS = "o7_sector_classification_source"


def _validate(request, evidence_bytes):
    evidence = json.loads(evidence_bytes)

    if legacy._encode(evidence) != evidence_bytes:
        raise ValueError("Noncanonical adjustment evidence")

    if set(evidence) != {
        "schema", "publisher", "received_at",
        "signal_session", "coverage", "actions",
    }:
        raise ValueError("Invalid adjustment evidence fields")

    if evidence["schema"] != SCHEMA:
        raise ValueError("Invalid adjustment schema")

    publisher = evidence["publisher"]

    if (
        type(publisher) is not str
        or not publisher.strip()
        or publisher.strip() != publisher
    ):
        raise ValueError("Adjustment publisher required")

    day = request["signal_session"]
    decision = request["decision_at"]

    if evidence["signal_session"] != day.isoformat():
        raise ValueError("Adjustment session mismatch")

    received = legacy._timestamp(evidence["received_at"])

    if received > decision:
        raise ValueError("Late adjustment evidence receipt")

    calendar = xcals.get_calendar(
        "XNYS",
        start=(day - timedelta(days=180)).isoformat(),
        end=(day + timedelta(days=30)).isoformat(),
    )

    if not calendar.is_session(day.isoformat()):
        raise ValueError("Invalid adjustment signal session")

    close = calendar.session_close(
        day.isoformat()
    ).to_pydatetime()

    if received < close:
        raise ValueError("Premature adjustment evidence")

    digest = legacy._digest(evidence_bytes)

    securities = {
        s.security_id: s
        for s in request["securities"]
    }

    histories = request["observations_by_security"]

    if set(histories) - set(securities):
        raise ValueError("Unknown adjustment identity")

    required = {
        sid for sid, rows in histories.items()
        if rows
    }

    coverage = {}

    for item in evidence["coverage"]:
        if set(item) != {
            "security_id", "start_session", "end_session",
            "available_at", "complete",
        }:
            raise ValueError("Invalid coverage fields")

        sid = item["security_id"]

        if sid not in required or sid in coverage:
            raise ValueError("Invalid coverage identity")

        available = legacy._timestamp(item["available_at"])

        if not close <= available <= received:
            raise ValueError("Invalid coverage chronology")

        coverage[sid] = ActionCoverage(
            security_id=sid,
            start_session=date.fromisoformat(
                item["start_session"]
            ),
            end_session=date.fromisoformat(
                item["end_session"]
            ),
            available_at=available,
            source_fingerprint=digest,
            complete=item["complete"],
        )

    if set(coverage) != required:
        raise ValueError("Incomplete adjustment coverage")

    actions = {sid: [] for sid in required}
    seen = set()

    for item in evidence["actions"]:
        if set(item) != {
            "security_id", "available_at", "action",
        }:
            raise ValueError("Invalid action evidence fields")

        sid = item["security_id"]

        if sid not in required:
            raise ValueError("Unknown corporate action identity")

        available = legacy._timestamp(item["available_at"])

        if available > received:
            raise ValueError("Late corporate action evidence")

        action = CorporateAction(**item["action"])

        if action.symbol != securities[sid].ticker:
            raise ValueError("Corporate action ticker mismatch")

        key = (sid, action.event_id)

        if key in seen:
            raise ValueError("Duplicate corporate action")

        seen.add(key)

        effective = date.fromisoformat(
            action.effective_date
        )

        if effective > day:
            raise ValueError("Future action in decision evidence")

        security = securities[sid]

        if (
            effective < security.listing_date
            or (
                security.delisting_date is not None
                and effective >= security.delisting_date
            )
        ):
            raise ValueError("Action outside identity interval")

        if effective < coverage[sid].start_session:
            raise ValueError("Action outside coverage interval")

        if not calendar.is_session(effective.isoformat()):
            raise ValueError("Action outside exchange calendar")

        if available > coverage[sid].available_at:
            raise ValueError("Action newer than coverage")

        actions[sid].append(
            ActionEvidence(
                security_id=sid,
                action=action,
                available_at=available,
                source_fingerprint=digest,
            )
        )

    results = []

    for sid in sorted(required):
        rows = tuple(histories[sid])
        start = min(row.session for row in rows)

        sessions = tuple(
            session.date()
            for session in calendar.sessions_in_range(
                start.isoformat(),
                day.isoformat(),
            )
        )

        for row in rows:
            if not calendar.is_session(
                row.session.isoformat()
            ):
                raise ValueError("Invalid price session")

            row_close = calendar.session_close(
                row.session.isoformat()
            ).to_pydatetime()

            if row.available_at < row_close:
                raise ValueError("Price available before close")

        validated = validate_adjustments(
            security_id=sid,
            observations=rows,
            actions=actions[sid],
            coverage=coverage[sid],
            completed_sessions=sessions,
            signal_session=day,
            decision_at=decision,
            fixture_mode=True,
        )

        for result in validated:
            item = asdict(result)

            for key in (
                "raw_close", "adjusted_close", "factor",
            ):
                item[key] = str(item[key])

            item["session"] = result.session.isoformat()
            results.append(item)

    return {
        "schema": SCHEMA,
        "signal_session": day.isoformat(),
        "adjustment_source_fingerprint": digest,
        "validated_security_count": len(required),
        "validated_observation_count": len(results),
        "action_count": len(seen),
        "results": results,
        "provider_authenticity_verified": False,
        "operational_adjustment_provenance_verified": False,
    }


def _build(snapshot, encoded, sources, evidence_bytes,
           membership_evidence=None, sector_evidence=None):
    source_summary = source._verify(encoded, sources)

    request = legacy._decode_request(encoded)

    if legacy._encode_request(request) != encoded:
        raise ValueError("Noncanonical adjustment request")

    adjustment = _validate(request, evidence_bytes)

    roster = None
    if membership_evidence is not None or sector_evidence is not None:
        day = request["signal_session"]
        calendar = xcals.get_calendar(
            "XNYS",
            start=(day - timedelta(days=30)).isoformat(),
            end=(day + timedelta(days=30)).isoformat(),
        )
        roster = source.verify_universe_sector_sources(
            request=request, membership_evidence=membership_evidence,
            sector_evidence=sector_evidence,
            session_close=calendar.session_close(day.isoformat()).to_pydatetime(),
            fixture_mode=True,
        )

    action_status = (
        "FIXTURE_ACTIONS_RECORDED"
        if adjustment["action_count"]
        else "FIXTURE_NO_ACTIONS_DECLARED"
    )

    record, artifacts, fingerprint = preflight._build(
        snapshot, encoded, sources, action_status
    )

    report = {
        "adjustment": adjustment,
        "source_summary": source_summary,
        "preflight_fingerprint": fingerprint,
    }

    artifacts[EVIDENCE] = evidence_bytes
    if roster is not None:
        report["universe_sector"] = roster
        artifacts[MEMBERSHIP] = membership_evidence
        artifacts[SECTORS] = sector_evidence
    artifacts[REPORT] = legacy._encode(report)

    record["source_artifacts"] = store._artifact_hashes(
        artifacts
    )

    return record, artifacts, report


def _roster_contract(reports):
    contracts = set()
    for report in reports:
        roster = report.get("universe_sector")
        contracts.add(None if roster is None else (
            roster["membership_publisher"],
            roster["sector_publisher"],
            roster["taxonomy"],
        ))
    if len(contracts) > 1:
        raise ValueError("Mixed roster evidence modes or changed source contract")
    return next(iter(contracts), None)


def _read(path, anchors):
    requests = []
    reports = []
    missing = []

    with store._connection(store._path(path)) as db:
        current = store._load(db, **anchors)

        if (
            current["head_fingerprint"]
            != anchors["expected_head_fingerprint"]
        ):
            raise ValueError("Adjustment replay head mismatch")

        preflight._check_history(current)

        for sequence, row in enumerate(
            current["session_records"], 1
        ):
            if row["status"] == "MISSING":
                missing.append(row["session"])
                continue

            raw = dict(db.execute(
                "SELECT name, content FROM artifacts "
                "WHERE sequence=?",
                (sequence,),
            ).fetchall())

            if not {
                legacy.REQUEST_ARTIFACT,
                EVIDENCE,
                REPORT,
            } <= raw.keys():
                raise ValueError("Missing adjustment artifacts")

            sources = {
                key[len(preflight.PREFIX):]: value
                for key, value in raw.items()
                if key.startswith(preflight.PREFIX)
            }

            rebuilt, artifacts, report = _build(
                current["snapshot"],
                raw[legacy.REQUEST_ARTIFACT],
                sources,
                raw[EVIDENCE],
                raw.get(MEMBERSHIP),
                raw.get(SECTORS),
            )

            if (
                artifacts != raw
                or legacy._encode(rebuilt)
                != legacy._encode(row)
            ):
                raise ValueError("Adjustment replay mismatch")

            requests.append(
                legacy._decode_request(
                    raw[legacy.REQUEST_ARTIFACT]
                )
            )

            reports.append(report)

    _roster_contract(reports)
    timeline = identity._timeline(requests)

    return current, requests, reports, missing, timeline


def capture_adjustment_session(
    *,
    path,
    request,
    source_artifacts,
    adjustment_evidence,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    membership_evidence=None,
    sector_evidence=None,
    fixture_mode=False,
):
    legacy._require_fixture(fixture_mode)

    anchors = dict(
        expected_snapshot_fingerprint=
            expected_snapshot_fingerprint,
        expected_head_fingerprint=
            expected_head_fingerprint,
    )

    current, prior, prior_reports, _, _ = _read(path, anchors)

    encoded = legacy._encode_request(request)
    normalized = legacy._decode_request(encoded)

    identity._timeline([*prior, normalized])

    sources = store._artifact_bytes(source_artifacts)

    if type(adjustment_evidence) is not bytes:
        raise ValueError("Adjustment source bytes required")

    record, artifacts, report = _build(
        current["snapshot"],
        encoded,
        sources,
        adjustment_evidence,
        membership_evidence,
        sector_evidence,
    )

    _roster_contract([*prior_reports, report])

    saved = store.capture_session(
        path=path,
        **anchors,
        record=record,
        artifacts=artifacts,
        fixture_mode=True,
    )

    return {
        **saved,
        **preflight._flags(),
        "status": "SYNTHETIC_ADJUSTMENT_CAPTURED",
        "synthetic_adjustment_validated": True,
        "adjustment_report": report,
        "synthetic_universe_sector_bound": "universe_sector" in report,
        "adjustment_fingerprint":
            protocol_fingerprint(report),
    }


def replay_adjustment_evidence(
    *,
    path,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    require_universe_sector=False,
    fixture_mode=False,
):
    legacy._require_fixture(fixture_mode)

    if type(require_universe_sector) is not bool:
        raise ValueError("Explicit universe evidence requirement must be boolean")

    if expected_head_fingerprint is None:
        raise ValueError("External head anchor required")

    anchors = dict(
        expected_snapshot_fingerprint=
            expected_snapshot_fingerprint,
        expected_head_fingerprint=
            expected_head_fingerprint,
    )

    current, requests, reports, missing, timeline = _read(
        path, anchors
    )

    if not requests:
        raise ValueError("No captured adjustment evidence")

    roster_bound = _roster_contract(reports) is not None
    if require_universe_sector and not roster_bound:
        raise ValueError("Bound universe and sector evidence required")

    manifest = {
        "schema": SCHEMA,
        **anchors,
        "record_count": current["record_count"],
        "reports": reports,
        "missing_sessions": missing,
        "identity_timeline": timeline,
    }

    return {
        **preflight._flags(),
        "status": "SYNTHETIC_ADJUSTMENT_REPLAY_VERIFIED",
        "synthetic_adjustment_validated": True,
        "adjustment_manifest": manifest,
        "synthetic_universe_sector_bound": roster_bound,
        "adjustment_fingerprint":
            protocol_fingerprint(manifest),
    }
