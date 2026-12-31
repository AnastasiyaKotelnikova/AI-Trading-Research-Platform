"""Q4 synthetic bridge. Retain the complete chain. Replay a derived O5-D view."""
import json
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from app import research_evidence_integration as legacy
from app import research_o7_timing_v1 as timing
from app import research_option_b_prestart_v2 as pre
from app import research_prospective_capture as db
from app.research_option_b_evidence_v2 import bind_evidence
from app.research_option_b_execution_v2 import run_bound_execution
from app.research_prospective_protocol import protocol_fingerprint as fp

PACK = "q4_sources_v2.json"
NAMES = sorted(legacy.ARTIFACT_NAMES | {PACK})
KEYS = ("result", "expected_pin", "candidate", "candidate_pin", "binding", "binding_pin",
        "consumers", "consumers_pin", "root", "fixture_mode")
check = pre.require


def _pin_fields(obj):
    return fp({k: v for k, v in obj.items() if k != "source_fingerprint"})


def _documents(row, originals, sec, obs):
    # Fixed synthetic roster only. A change requires reconciliation outside this adapter.
    docs = {}
    for name, ref in row["sources"].items():
        check(type(originals[ref]) is str, "Invalid source bytes")
        raw = originals[ref].encode("utf-8")
        check(legacy._digest(raw) == ref, "Source byte mismatch")
        value = json.loads(raw)
        check(legacy._encode(value) == raw, "Noncanonical source")
        docs[name] = value
    identity = dict(sec, membership_date=row["session"], available_at=row["available_at"])
    del identity["source_fingerprint"]
    price = {k: value for k, value in obs.items() if k != "source_fingerprint"}
    base = dict(security=row["security"], session=row["session"], available_at=row["available_at"])
    expected = dict(identity=identity, raw_price=price,
        membership=dict(base, ticker=sec["ticker"], exchange=sec["exchange"],
                        pagination_complete=True, delistings_retained=True, member=True),
        classification=dict(base, sector=sec["sector"], security_type=sec["security_type"]),
        revision=dict(base, original=row["sources"]["raw_price"], revision=0),
        actions=dict(base, coverage="COMPLETE_FIXTURE", ticker=sec["ticker"]),
        adjustment=dict(base, raw_close=obs["raw_close"], adjusted_close=obs["adjusted_close"],
                        actions=row["sources"]["actions"], reconciled=True),
        availability=dict(base, permitted=True, retained=True))
    check(fp(docs) == fp(expected), "Source content mismatch")


def _sources(request, bundle, context, seq, seen):
    pre.fields(bundle, ("window", "originals"))
    pack, originals = bundle["window"], bundle["originals"]
    scope = context["scope"]
    ids = scope["roster"]
    day = request["signal_session"]
    at = pre.instant(request["decision_at"])
    securities = {s["security_id"]: s for s in request["securities"]}
    check(len(securities) == len(request["securities"]) == len(ids)
          and len({s["ticker"] for s in securities.values()}) == len(ids)
          and set(securities) == set(ids) == set(request["observations_by_security"]), "Roster mismatch")
    m = context["result"]["manifest"]
    days = (m["warmup_sessions"] + m["evaluation_sessions"])[seq:seq+50]
    check(len(days) == 50 and day == days[-1], "Wrong session")
    ex = pre.xcals.get_calendar("XNYS")
    check(pack["as_of"] == request["decision_at"], "Decision time mismatch")
    pre.window(pack, pre.fingerprint(pack), scope, days, ex.session_close(day).to_pydatetime(),
               ex.session_open(ex.next_session(day)).to_pydatetime(), set(scope["archive"].values()), ex)
    refs = [ref for rows in pack["rows"].values() for r in rows for ref in r["sources"].values()]
    check(type(originals) is dict and set(originals) == set(refs) and len(refs) == len(originals),
          "Source inventory mismatch")
    for key in ids:
        sec = securities[key]
        check(sec["membership_date"] == day and pre.instant(sec["available_at"]) <= at
              and all(sec[k] is True for k in ("identity_verified", "sector_verified",
                  "corporate_actions_verified", "membership_verified")), "Security evidence")
        check(sec["source_fingerprint"] == _pin_fields(sec), "Security fingerprint")
        obs = request["observations_by_security"][key]
        check(len(obs) == 50, "Observation count")
        for row, item in zip(pack["rows"][key], obs, strict=True):
            d = row["session"]
            check(item["security_id"] == key and item["session"] == d
                  and item["available_at"] == row["available_at"], "Observation mismatch")
            check(item["source_fingerprint"] == _pin_fields(item)
                  == row["sources"]["raw_price"], "Price fingerprint")
            if d == day:
                check(sec["source_fingerprint"] == row["sources"]["identity"], "Identity fingerprint")
            token = (key, d)
            check(seen.setdefault(token, row) == row, "Changed shared declaration")
            _documents(row, originals, sec, item)


def prepare(*, request, pack, plan, expected_plan, context, action_status, fixture_mode=False):
    """Build inputs for the existing capture_session. Caller retains independent anchors."""
    legacy._require_fixture(fixture_mode)
    check(type(plan["sequence"]) is int and 1 <= plan["sequence"] <= 120, "Sequence mismatch")
    check(context["fixture_mode"] is True and fp(plan) == expected_plan
          and plan["profile"] == timing.PROFILE and plan["required_sources"] == NAMES
          and plan["scope_pin"] == context["scope_pin"]
          and plan["snapshot"] == context["result"]["manifest"]["snapshot"]
          and plan["binding"] == context["expected_pin"], "Plan mismatch")
    check(action_status in ("FIXTURE_ACTIONS_RECORDED", "FIXTURE_NO_ACTIONS_DECLARED"),
          "Unknown corporate actions")
    raw = legacy._encode_request(request)
    normalized = legacy._decode_request(raw)
    check(legacy._encode_request(normalized) == raw, "Noncanonical request")
    obj = json.loads(raw)
    check(plan["session"] == obj["signal_session"], "Wrong plan session")
    prior = {(key, r["session"]): r for key, rows in context["first"]["rows"].items() for r in rows}
    _sources(obj, pack, context, plan["sequence"], prior)
    signals = legacy.generate_research_signals(**normalized, fixture_mode=True)
    legacy._check_configuration(context["result"]["snapshot"], signals)
    blobs = {legacy.REQUEST_ARTIFACT: raw, legacy.RESULT_ARTIFACT: legacy._encode(signals),
             PACK: legacy._encode(pack)}
    at = signals["decision_at"]
    check(at == obj["decision_at"], "UTC decision required")
    decision = dict(plan=expected_plan, decided_at=at, candidates=signals["candidates"],
                    sources={k: dict(sha256=legacy._digest(v), available_at=at) for k, v in blobs.items()})
    blobs[timing.ARTIFACT] = legacy._encode(decision)
    record = dict(session=plan["session"], captured_at=at, status="CAPTURED",
                  source_artifacts=db._artifact_hashes(blobs), provider_provenance=legacy.PROVIDER,
                  candidates=signals["candidates"], corporate_action_status=action_status, missing_reason=None)
    return record, blobs, decision


def _insert(connection, record, envelope, blobs):
    # Private temporary stores use the existing schema and are fully reverified by each consumer.
    p = envelope["payload"]
    i = p["sequence"]
    connection.execute("INSERT INTO sessions VALUES(?,?,?,?,?)",
        (i, p["session"], db._encode(record), db._encode(envelope), envelope["record_fingerprint"]))
    connection.executemany("INSERT INTO artifacts VALUES(?,?,?,?)",
        [(i, name, legacy._digest(b), b) for name, b in blobs.items()])


def _project(source, prefix, view, snapshot, head, context, proofs):
    pre.digest(head)
    for path in (prefix, view):
        db.initialize_capture_store(path=path, snapshot=context["result"]["snapshot"],
                                    expected_snapshot_fingerprint=snapshot, fixture_mode=True)
    links, seen, labels = {}, {}, {}
    previous = snapshot
    with db._connection(db._path(source)) as src, db._connection(view, writable=True) as dest:
        store = db._load(src, expected_snapshot_fingerprint=snapshot, expected_head_fingerprint=head)
        check(store["snapshot"] == context["result"]["snapshot"], "Different snapshot")
        captured = {r["session"] for r in store["session_records"] if r["status"] == "CAPTURED"}
        check(captured and set(proofs) == captured, "Proof inventory")
        for row, envelope in zip(store["session_records"], store["records"], strict=True):
            day, payload = row["session"], envelope["payload"]
            seq = payload["sequence"]
            blobs = dict(src.execute("SELECT name, content FROM artifacts WHERE sequence=?", (seq,)))
            check(db._artifact_hashes(blobs) == row["source_artifacts"], "Artifact drift")
            with db._connection(prefix, writable=True) as dst:
                _insert(dst, row, envelope, blobs)
            if day in captured:
                check(set(blobs) == set(NAMES) | {timing.ARTIFACT}, "Unexpected Q4 artifacts")
                proof = proofs[day]
                pack = json.loads(blobs[PACK])
                raw = blobs[legacy.REQUEST_ARTIFACT]
                rebuilt, expected, decision = prepare(request=legacy._decode_request(raw), pack=pack,
                    plan=proof["plan"], expected_plan=proof["expected_plan"], context=context,
                    action_status=row["corporate_action_status"], fixture_mode=True)
                check(expected == blobs and fp(rebuilt) == fp(row), "Q4 deterministic replay mismatch")
                for key, rows in pack["window"]["rows"].items():
                    for item in rows:
                        check(seen.setdefault((key, item["session"]), item) == item,
                              "Changed shared declaration")
                args = deepcopy(proof["timing"])
                a = args["v1_inputs"]["clock_inputs"]["assurance_inputs"]
                check(a["expected_head_fingerprint"] == envelope["record_fingerprint"], "Timing head mismatch")
                a["path"] = prefix
                result = timing.review(plan=proof["plan"], expected_plan=proof["expected_plan"],
                    decision=decision, timing=args, context=context, fixture_mode=True)
                review = result["report"]
                check(review["fixture_decision"] == timing.PASS and fp(review) == result["report_fingerprint"]
                      and review["operational_authorization"] is False and review["q2_closed"] is False,
                      "Timing rejected or quarantined")
                links[day] = dict(full=envelope["record_fingerprint"], timing=result["report_fingerprint"],
                                  decision=fp(decision), sources=fp(pack))
                labels[day] = {key: {r["session"]: dict(independent=r["independent"], holdout=r["holdout"])
                                     for r in rows} for key, rows in pack["window"]["rows"].items()}
                blobs = {k: blobs[k] for k in legacy.ARTIFACT_NAMES}
            else:
                check(not blobs, "Missing session has artifacts")
            hashes = db._artifact_hashes(blobs)
            projected = dict(payload, previous_hash=previous, source_artifacts=hashes)
            previous = fp(projected)
            _insert(dest, dict(row, source_artifacts=hashes),
                    dict(payload=projected, record_fingerprint=previous), blobs)
            if day in captured:
                links[day]["derived"] = previous
    return previous, links, labels


def replay(*, path, expected_head, proofs, context, execution_inputs=None, fixture_mode=False):
    """Verify every captured prefix before handing the temporary view to unmodified Option B."""
    legacy._require_fixture(fixture_mode)
    check(context["fixture_mode"] is True, "Synthetic only")
    base = {k: context[k] for k in KEYS}
    snap = context["result"]["manifest"]["snapshot"]
    if execution_inputs is not None:
        check(type(execution_inputs) is dict and "declarations" not in execution_inputs,
              "Execution inputs cannot override bound history")
    with TemporaryDirectory(prefix="q4_fixture_") as tmp:
        prefix = Path(tmp)/"prefix.synthetic.sqlite3"
        view = Path(tmp)/"option.synthetic.sqlite3"
        head, links, labels = _project(path, prefix, view, snap, expected_head, context, proofs)
        pins = dict(capture_path=view, expected_snapshot_fingerprint=snap, expected_head_fingerprint=head)
        bound = bind_evidence(**base, **pins)
        m = bound["manifest"]
        check(m["head"] == head and set(m["captured"]) == set(links)
              and fp(m) == bound["evidence_fingerprint"], "Invalid derived replay")
        report = dict(version="Q4_EVIDENCE_BINDING_V2", full_head=expected_head, derived_head=head,
                      binding=context["expected_pin"], snapshot=snap, links=links, missing=m["missing"],
                      scope=context["scope_pin"], first=context["first_pin"], prestart=context["prestart_pin"],
                      evidence=fp(m), history=fp(labels), execution=None, synthetic_only=True,
                      operational_authorization=False, native_qualification=False, q4_qualified=False,
                      quarantine_released=False, observation_count=0, trading_authorized=False,
                      independent_receipt_verified=False, independent_utc_verified=False,
                      native_ranking_eligible=False, actual_availability_verified=False, budget_usd=0)
        if execution_inputs is not None:
            args = dict(base)
            args["binding_result"] = args.pop("result")
            args["expected_binding_fingerprint"] = args.pop("expected_pin")
            run = run_bound_execution(**args, **pins, declarations=labels,
                expected_history_fingerprint=fp(labels), expected_calendar_fingerprint=m["calendar"],
                **execution_inputs)
            r = run["manifest"]
            check(r["head_fingerprint"] == head and r["evidence_fingerprint"] == fp(m)
                  and r["history_fingerprint"] == fp(labels) and run["manifest_fingerprint"] == fp(r)
                  and run["result_fingerprint"] == fp({k: x for k, x in run.items() if k != "result_fingerprint"})
                  and run["synthetic_execution_complete"] is True and run["operational_authorization"] is False,
                  "Execution mismatch")
            report.update(execution=run["result_fingerprint"], coverage=run["coverage_requirements_met"])
        return dict(report=report, report_fingerprint=fp(report))
