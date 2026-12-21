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

def prepare_research_acquisition_plan(*, roster_inputs, fixture_mode=False):
    """Reconcile exact raw roster evidence, then plan bounded provider GET batches."""
    from datetime import timedelta, timezone
    import exchange_calendars as xcals
    from app.providers import alpaca
    from app.research_universe import reconcile_research_sources, MIN_WARMUP

    _require_fixture(fixture_mode)
    alpaca._acquisition_guard(True)
    roster = reconcile_research_sources(**roster_inputs)
    day = roster_inputs["signal_session"]
    close = roster_inputs["session_close"]
    decision = roster_inputs["decision_at"]
    calendar = xcals.get_calendar("XNYS", start=day - timedelta(days=365),
                                  end=day + timedelta(days=14))
    if not calendar.is_session(day.isoformat()) or close != calendar.session_close(day.isoformat()).to_pydatetime():
        raise ValueError("Acquisition exchange close mismatch")
    sessions = calendar.sessions_in_range(calendar.first_session, day.isoformat())
    if len(sessions) < MIN_WARMUP:
        raise ValueError("Incomplete acquisition warmup calendar")
    first = sessions[-MIN_WARMUP].date()
    history_start = datetime.combine(first, datetime.min.time(), tzinfo=alpaca.NY)
    receipts = [_timestamp(item["received_at"]) for inventory in (
        roster["source_manifest"], roster["submission_manifest"]) for item in inventory.values()]
    earliest = max(close + timedelta(minutes=alpaca.SAFETY_DELAY_MINUTES), *receipts)
    if earliest >= decision:
        raise ValueError("No remaining acquisition decision window")
    candidates, unplanned = {}, []
    for row in roster["directory_rows"]:
        if not row["exact_three_source_match"]:
            continue
        ticker = row["symbol"]
        try:
            if alpaca._symbol(ticker) != ticker:
                raise ValueError("Noncanonical provider ticker")
        except ValueError:
            unplanned.append({"symbol": ticker, "reason": "UNSUPPORTED_PROVIDER_SYMBOL"})
            continue
        if ticker in candidates:
            raise ValueError("Ambiguous acquisition ticker")
        candidates[ticker] = row["matched_asset_id"]
    symbols = sorted(candidates)
    requests = {}
    for offset in range(0, len(symbols), alpaca._RESEARCH_BATCH_SIZE):
        batch = symbols[offset:offset + alpaca._RESEARCH_BATCH_SIZE]
        for spec in alpaca.build_research_batch_requests(
            batch, start=history_start, end=close, request_at=earliest,
            signal_session=day, fixture_mode=True,
        ):
            requests[f"{offset // alpaca._RESEARCH_BATCH_SIZE:04d}_{spec['kind']}"] = spec
    return json.loads(_encode({
        "schema": "O7_ACQUISITION_PLAN_V1", "roster": roster,
        "warmup_start_session": first.isoformat(), "required_sessions": MIN_WARMUP,
        "earliest_request_at": earliest.astimezone(timezone.utc).isoformat(),
        "planned_asset_ids": candidates, "unplanned_exact_matches": unplanned,
        "requests": requests, "signal_eligibility_certified": False, **_flags(),
    }))


def assemble_research_acquisition(*, roster_inputs, responses_by_request, fixture_mode=False):
    """Build one original-byte evidence package, with deterministic normalized reports.

    No network, SQLite append, credentials, signals, model access or operational
    authority. This is the ingress before the existing O7 evidence validators.
    """
    from app.providers import alpaca

    _require_fixture(fixture_mode)
    plan = prepare_research_acquisition_plan(roster_inputs=roster_inputs, fixture_mode=True)
    if type(responses_by_request) is not dict or set(responses_by_request) != set(plan["requests"]):
        raise ValueError("Incomplete acquisition request inventory")
    artifacts = {
        "roster_nasdaq": roster_inputs["nasdaq_bytes"],
        "roster_other": roster_inputs["other_bytes"],
        "roster_alpaca_assets": roster_inputs["alpaca_assets_bytes"],
        "roster_sec_directory": roster_inputs["sec_directory_bytes"],
    }
    for cik, evidence in roster_inputs["sec_submissions"].items():
        artifacts["roster_sec_" + cik] = evidence["content"]
    reports, starts = {}, []
    for request_id, spec in sorted(plan["requests"].items()):
        pages = responses_by_request[request_id]
        report = alpaca.validate_research_batch_pages(
            spec, pages, earliest_request_at=plan["earliest_request_at"],
            decision_at=plan["roster"]["decision_at"], fixture_mode=True,
        )
        for manifest, page in zip(report["page_manifest"], pages):
            name = f"acquisition_{request_id}_{manifest['index']:04d}"
            artifacts[name] = page["body"]
            manifest["artifact_name"] = name
            starts.append(_timestamp(manifest["requested_at"]))
        reports[request_id] = report
    budget = alpaca.RequestBudget()
    for moment in sorted(starts):
        budget.reserve(moment)
    report = json.loads(_encode({
        "schema": "O7_ACQUISITION_EVIDENCE_V1", "plan": plan, "reports": reports,
        "artifact_sha256": {name: sha256(content).hexdigest()
                            for name, content in sorted(artifacts.items())},
        "market_data_request_count": len(starts), "request_inventory_complete": True,
        "corporate_action_completeness_verified": False, "no_actions_certified": False,
        "provider_authenticity_verified": False, "independent_receipt_time_verified": False,
        "signal_eligibility_certified": False, "persistent_collection_authorized": False,
        "operational_authorization": False, "observation_clock_started": False,
        **_flags(),
    }))
    return {"report": report, "artifacts": artifacts, "report_fingerprint": protocol_fingerprint(report)}


def replay_research_acquisition(bundle, *, expected_fingerprint, fixture_mode=False):
    """Rebuild raw acquisition evidence from original bytes and an explicit anchor."""
    from datetime import date

    _require_fixture(fixture_mode)
    if (type(bundle) is not dict or set(bundle) != {"report", "artifacts", "report_fingerprint"}
            or type(expected_fingerprint) is not str
            or protocol_fingerprint(bundle["report"]) != expected_fingerprint
            or bundle["report_fingerprint"] != expected_fingerprint):
        raise ValueError("Acquisition evidence anchor mismatch")
    report, artifacts = bundle["report"], bundle["artifacts"]
    if (type(artifacts) is not dict or any(type(blob) is not bytes for blob in artifacts.values())
            or {name: sha256(blob).hexdigest() for name, blob in artifacts.items()}
            != report["artifact_sha256"]):
        raise ValueError("Acquisition original-byte inventory mismatch")
    roster = report["plan"]["roster"]
    inputs = {
        "nasdaq_bytes": artifacts["roster_nasdaq"], "other_bytes": artifacts["roster_other"],
        "alpaca_assets_bytes": artifacts["roster_alpaca_assets"],
        "sec_directory_bytes": artifacts["roster_sec_directory"],
        "source_receipts": {key: _timestamp(value["received_at"])
                            for key, value in roster["source_manifest"].items()},
        "sec_submissions": {cik: {"content": artifacts["roster_sec_" + cik],
                                "received_at": _timestamp(value["received_at"]),
                                **({"content_encoding": value["content_encoding"]}
                                   if "content_encoding" in value else {})}
                            for cik, value in roster["submission_manifest"].items()},
        "signal_session": date.fromisoformat(roster["signal_session"]),
        "session_close": _timestamp(roster["session_close"]), "decision_at": _timestamp(roster["decision_at"]),
    }
    pages = {}
    for request_id, item in report["reports"].items():
        pages[request_id] = [{**{key: page[key] for key in (
            "method", "url", "params", "requested_at", "received_at", "http_status")},
            "body": artifacts[page["artifact_name"]]} for page in item["page_manifest"]]
    rebuilt = assemble_research_acquisition(roster_inputs=inputs, responses_by_request=pages,
                                           fixture_mode=True)
    if rebuilt != bundle:
        raise ValueError("Deterministic acquisition replay mismatch")
    return {"report_fingerprint": expected_fingerprint, "acquisition_replay_verified": True,
            "operational_authorization": False, "observation_clock_started": False, **_flags()}


def replay_capture_with_assurance_v1(*, path, expected_snapshot_fingerprint,
        expected_head_fingerprint, assurance_inputs, fixture_mode=False):
    """Offline replay and assurance review using identical capture anchors."""
    _require_fixture(fixture_mode)
    from app.research_timestamp_binding import review_evidence_assurance_v1
    if type(assurance_inputs) is not dict or set(assurance_inputs) & {
        "path", "expected_snapshot_fingerprint", "expected_head_fingerprint", "fixture_mode"
    }:
        raise ValueError("Assurance inputs must not override replay anchors")
    anchors = dict(path=path, expected_snapshot_fingerprint=expected_snapshot_fingerprint,
                   expected_head_fingerprint=expected_head_fingerprint, fixture_mode=True)
    replay = replay_capture_workflow(**anchors)
    assurance = review_evidence_assurance_v1(**anchors, **assurance_inputs)
    manifest = assurance["trust_review"]["binding_report"]["manifest"]
    if (manifest["snapshot_fingerprint"] != expected_snapshot_fingerprint
            or manifest["head_fingerprint"] != expected_head_fingerprint
            or replay["snapshot_fingerprint"] != expected_snapshot_fingerprint
            or replay["head_fingerprint"] != expected_head_fingerprint):
        raise ValueError("Capture assurance anchor mismatch")
    result = {**_flags(), "scope": "SYNTHETIC_CAPTURE_ASSURANCE_ONLY",
              "snapshot_fingerprint": expected_snapshot_fingerprint,
              "head_fingerprint": expected_head_fingerprint,
              "replay_fingerprint": replay["replay_fingerprint"],
              "assurance_report": assurance,
              "fixture_decision": assurance["fixture_decision"],
              "actual_assurance_level": None,
              "independent_receipt_time_verified": False,
              "provider_authenticity_verified": False,
              "operational_authorization": False,
              "observation_clock_started": False}
    result["report_fingerprint"] = protocol_fingerprint(result)
    return result
