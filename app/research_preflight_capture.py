"""O7-A synthetic capture and replay. Use a dedicated temporary O7 store."""
from app import research_prospective_capture as store
from app import research_evidence_integration as legacy
from app.research_data_contract_preflight import preflight_signals
from app.research_prospective_protocol import protocol_fingerprint

PROVIDER = "SYNTHETIC_O7_PREFLIGHT_V1"
REPORT = "o7_preflight"
PREFIX = "o7_source_"
ACTIONS = ("FIXTURE_NO_ACTIONS_DECLARED", "FIXTURE_ACTIONS_RECORDED")


def _flags():
    return {**legacy._flags(), "operational_data_contract_verified": False,
            "source_authenticity_verified": False, "adjustment_provenance_verified": False,
            "observation_clock_started": False, "operational_authorization": False}


def _check_history(current):
    for row in current["session_records"]:
        if row["status"] == "MISSING":
            if (row["provider_provenance"] != legacy.PROVIDER or row["source_artifacts"]
                    or row["candidates"] or row["corporate_action_status"] != "UNKNOWN"):
                raise ValueError("Invalid missing-session evidence")
        elif (row["provider_provenance"] != PROVIDER
              or row["corporate_action_status"] not in ACTIONS
              or REPORT not in row["source_artifacts"]):
            raise ValueError("Unvalidated capture in O7 store")


def _build(snapshot, encoded, sources, action):
    if action not in ACTIONS:
        raise ValueError("Explicit fixture action status required")
    request = legacy._decode_request(encoded)
    if legacy._encode_request(request) != encoded:
        raise ValueError("Noncanonical request")
    report = preflight_signals(**request, source_artifacts=sources, fixture_mode=True)
    signals = legacy.generate_research_signals(**request, fixture_mode=True)
    legacy._check_configuration(snapshot, signals)
    if report["signal_integration_fingerprint"] != signals["integration_fingerprint"]:
        raise ValueError("Preflight and signal results differ")
    artifacts = {legacy.REQUEST_ARTIFACT: encoded,
                 legacy.RESULT_ARTIFACT: legacy._encode(signals),
                 REPORT: legacy._encode(report),
                 **{PREFIX + key: value for key, value in sources.items()}}
    record = dict(session=signals["signal_session"], captured_at=signals["decision_at"],
                  status="CAPTURED", provider_provenance=PROVIDER,
                  candidates=signals["candidates"], corporate_action_status=action,
                  missing_reason=None, source_artifacts=store._artifact_hashes(artifacts))
    return record, artifacts, report["report_fingerprint"]


def capture_preflight_session(*, path, request, source_artifacts, corporate_action_status,
                              expected_snapshot_fingerprint, expected_head_fingerprint,
                              fixture_mode=False):
    legacy._require_fixture(fixture_mode)
    anchors = dict(path=path, expected_snapshot_fingerprint=expected_snapshot_fingerprint,
                   expected_head_fingerprint=expected_head_fingerprint, fixture_mode=True)
    current = store.verify_capture_store(**anchors)
    if current["head_fingerprint"] != expected_head_fingerprint:
        raise ValueError("Stale or missing head anchor")
    _check_history(current)
    sources = store._artifact_bytes(source_artifacts)
    record, artifacts, fingerprint = _build(
        current["snapshot"], legacy._encode_request(request), sources, corporate_action_status)
    saved = store.capture_session(**anchors, record=record, artifacts=artifacts)
    return {"status": "SYNTHETIC_PREFLIGHT_CAPTURED", "scope": legacy.SCOPE,
            "head_fingerprint": saved["head_fingerprint"],
            "snapshot_fingerprint": expected_snapshot_fingerprint,
            "record_count": saved["record_count"], "preflight_fingerprint": fingerprint,
            **_flags()}


def replay_preflight_evidence(*, path, expected_snapshot_fingerprint,
                              expected_head_fingerprint, fixture_mode=False):
    legacy._require_fixture(fixture_mode)
    if expected_head_fingerprint is None:
        raise ValueError("External head anchor required")
    replayed, missing = [], []
    # One read transaction covers both chain validation and artifact retrieval.
    with store._connection(store._path(path)) as db:
        current = store._load(db, expected_snapshot_fingerprint=expected_snapshot_fingerprint,
                              expected_head_fingerprint=expected_head_fingerprint)
        if current["head_fingerprint"] != expected_head_fingerprint:
            raise ValueError("Empty or stale capture store")
        _check_history(current)
        for sequence, row in enumerate(current["session_records"], 1):
            if row["status"] == "MISSING":
                missing.append(row["session"])
                continue
            raw = dict(db.execute("SELECT name, content FROM artifacts WHERE sequence = ?",
                                  (sequence,)).fetchall())
            if not {legacy.REQUEST_ARTIFACT, legacy.RESULT_ARTIFACT, REPORT} <= raw.keys():
                raise ValueError("Incomplete O7 inventory")
            sources = {k[len(PREFIX):]: v for k, v in raw.items() if k.startswith(PREFIX)}
            rebuilt, artifacts, digest = _build(current["snapshot"], raw[legacy.REQUEST_ARTIFACT],
                                                sources, row["corporate_action_status"])
            if artifacts != raw or legacy._encode(rebuilt) != legacy._encode(row):
                raise ValueError("O7 deterministic replay mismatch")
            replayed.append({"session": row["session"], "preflight_fingerprint": digest})
    manifest = {"snapshot_fingerprint": expected_snapshot_fingerprint,
                "head_fingerprint": expected_head_fingerprint, "scope": legacy.SCOPE,
                "record_count": current["record_count"], "replayed_sessions": replayed,
                "missing_sessions": missing}
    return {"status": "SYNTHETIC_PREFLIGHT_REPLAY_VERIFIED",
            "replay_manifest": manifest, "replay_fingerprint": protocol_fingerprint(manifest),
            **_flags()}
