"""Time the creation of a synthetic Q4 prefix. Never retime an O7 session."""
from datetime import datetime, timezone, timedelta
import json
import secrets
import time

from app import research_q2_q4_proof_v1 as bridge
from app import research_timestamp_verification as trust

q4, binding = bridge.q4, bridge.binding
o7, db, fp = q4.timing, q4.db, q4.fp
q1 = o7.q1
local = q1.local
need = bridge._require
SCHEMA = "Q2_DIAGNOSTIC_CAPTURE_V1"
N = 10**9


def _iso(n):
    return (datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(microseconds=n//1000)).isoformat()


def _build(inputs):
    row, blobs, decision = q4.prepare(**inputs)
    p = inputs["plan"]
    o7._schedule(p, inputs["context"], decision)
    at = o7.ns(decision["decided_at"])
    need(type(p["sequence"]) is int and p["sequence"] == 1
         and o7.ns(p["close_utc"]) <= at < o7.ns(p["cutoff_utc"]) <= o7.ns(p["next_open_utc"])
         and all(o7.ns(s["available_at"]) <= at for s in decision["sources"].values()),
         "Invalid fixture order")
    return row, blobs


def _prefix(path, inputs, head):
    p = inputs["plan"]
    return local.sha(bridge.prepare(path=path, snapshot=p["snapshot"], head=head,
        plan=p, expected_plan=inputs["expected_plan"], fixture_mode=True))


def capture(*, path, inputs, fixture_mode=False):
    """Fresh SQLite only. There is deliberately no date or clock override."""
    bridge._gate(fixture_mode)
    q1.policy()
    row, blobs = _build(inputs)
    run = secrets.token_hex(32)
    args = dict(path=path, expected_snapshot_fingerprint=inputs["plan"]["snapshot"], fixture_mode=True)
    db.initialize_capture_store(**args, snapshot=inputs["context"]["result"]["snapshot"])
    m0 = time.monotonic_ns()
    start = time.time_ns()//1000*1000
    head = db.capture_session(**args, record=row, artifacts=blobs,
                              expected_head_fingerprint=None)["head_fingerprint"]
    end = (time.time_ns()+999)//1000*1000
    m1 = time.monotonic_ns()
    event = dict(schema=SCHEMA, run=run, policy=q1.SHA, plan=inputs["expected_plan"],
                 head=head, prefix=_prefix(path, inputs, head), start=start, end=end, m0=m0, m1=m1)
    _interval(event)
    return event, local.fp(event)


def _interval(e):
    for k in ("start", "end", "m0", "m1"):
        local.integer(e[k])
    need(0 < e["start"] <= e["end"] and e["m0"] < e["m1"]
         and e["start"] % 1000 == e["end"] % 1000 == 0, "Capture interval")
    return abs(e["end"]-e["start"]-(e["m1"]-e["m0"]))


def verify_capture(*, path, inputs, event, expected_event, fixture_mode=False):
    bridge._gate(fixture_mode)
    need(set(event) == set("schema run policy plan head prefix start end m0 m1".split())
         and event["schema"] == SCHEMA and event["policy"] == q1.SHA
         and event["plan"] == inputs["expected_plan"] and local.fp(event) == expected_event,
         "Diagnostic event mismatch")
    q4.pre.digest(event["run"])
    _interval(event)
    row, blobs = _build(inputs)
    need(_prefix(path, inputs, event["head"]) == event["prefix"], "Different prefix")
    store = db.verify_capture_store(path=path, expected_snapshot_fingerprint=inputs["plan"]["snapshot"],
                                  expected_head_fingerprint=event["head"], fixture_mode=True)
    need(store["session_records"] == [row] and db._artifact_hashes(blobs) == row["source_artifacts"],
         "Q4 reconstruction mismatch")
    return expected_event


def _check_limits(metrics):
    limits = q1.policy()["limits"]
    need(len(limits) == 8 and set(metrics) == set(limits), "Timing inventory")
    return sorted(k for k in limits if local.integer(metrics[k]) > limits[k])


def review(*, path, inputs, event, expected_event, evidence, expected_evidence,
           query, reply, ocsp, fixture_mode=False):
    """Read-only verification. Exceptions block review. No transport or O7 credit."""
    bridge._gate(fixture_mode)
    need(local.fp(evidence) == expected_evidence and set(evidence) ==
         {"clock", "receipt", "before", "after", "ocsp_sha256"}, "Evidence anchor")
    key = verify_capture(path=path, inputs=inputs, event=event, expected_event=expected_event,
                         fixture_mode=True)
    c, r = evidence["clock"], evidence["receipt"]
    s, e = event["start"], event["end"]
    need(c["capture_utc_ns"] == s and c["continuity_id"] == event["run"]
         and c["start_monotonic_ns"] <= event["m0"] < event["m1"] <= r["start_monotonic_ns"]
         and e <= r["start_utc_ns"] < r["end_utc_ns"]
         and r["start_monotonic_ns"] < r["end_monotonic_ns"] and r["uncertainty_ns"] > 0,
         "Clock order")
    receipt = local.review(record=r, expected_receipt=local.fp(r), expected_capture=key,
        query_bytes=query, reply_bytes=reply, expected_query=r["query_sha256"],
        expected_reply=r["reply_sha256"], clock=c, expected_clock=local.fp(c), fixture_mode=True)
    q1._check(receipt, ("SYNTHETIC_RECEIPT_CHECKS_PASSED", "QUARANTINE"), local.fp)
    samples = [evidence["before"], evidence["after"]]
    for b in samples:
        need(set(b) == set("source running leap stratum service_error peer_error sync_age_ns phase_ns dispersion_ns".split())
             and b["source"] == "time.windows.com,0x9" and b["running"] is True
             and 1 <= local.integer(b["stratum"]) <= 15 and type(b["phase_ns"]) is int
             and all(local.integer(b[k]) == 0 for k in ("leap", "service_error", "peer_error")),
             "Clock health")
    l1 = q1.parent.l1
    l1.policy()
    def policy(n):
        return json.loads((l1.DOCS / f"O7_FREETSA_TRUST_POLICY_V{n}.json").read_bytes())
    parent, amendment = policy(1), policy(2)
    meta = trust.verify_qualified_timestamp_metadata(policy=parent, expected_sha256=key,
        query=query, reply=reply, fixture_mode=True)
    need(all(meta[k] is True for k in ("signed_metadata_verified", "qualified_signer_verified",
         "external_timestamp_verified", "archived_revocation_checked_at_signed_time"))
         and meta["sha256"] == key and meta["trust_policy"] == trust.TRUST_POLICY_V1,
         "Timestamp trust")
    t = dict(scope="SYNTHETIC_TIMING_DECLARATION_ONLY", binding_sha256=key,
             query_sha256=r["query_sha256"], reply_sha256=r["reply_sha256"],
             capture_upper_utc=_iso(e), receipt_lower_utc=_iso(r["lower_utc_ns"]),
             receipt_upper_utc=_iso(r["upper_utc_ns"]+999),
             deadline_utc=_iso(s+q1.policy()["limits"]["capture_to_receipt_upper_ns"]))
    bound = dict(manifest=dict(captured_at=_iso(s)), binding_sha256=key, external_timestamp=meta)
    window = binding._synthetic_timing_window(bound, t, fp(t))
    need(local.sha(ocsp) == evidence["ocsp_sha256"], "OCSP anchor")
    ages = []
    for ref in window["reference_instants"]:
        status = trust.verify_qualified_ocsp_without_next_update_v2(parent_policy=parent,
            amendment=amendment, response=ocsp, expected_response_sha256=evidence["ocsp_sha256"],
            reference_utc=ref, fixture_mode=True)
        need(status["certificate_status_at_reference_verified"] is True
             and status["trust_policy"] == trust.TRUST_POLICY_V2 and status["reference_utc"] == ref
             and status["response_sha256"] == evidence["ocsp_sha256"]
             and all(status[k] is False for k in ("signed_expiry_established",
                 "request_nonce_binding_established", "operational_authorization")), "OCSP trust")
        ages.extend(local.integer(status[k]) for k in ("status_age_seconds", "produced_age_seconds"))
    wall = c["end_utc_ns"]-c["start_utc_ns"]
    elapsed = c["end_monotonic_ns"]-c["start_monotonic_ns"]
    delta = max(_interval(event), abs(wall-elapsed),
                abs(s-c["start_utc_ns"]-(event["m0"]-c["start_monotonic_ns"])),
                abs(e-c["start_utc_ns"]-(event["m1"]-c["start_monotonic_ns"])))
    metrics = dict(sync_age_ns=max(local.integer(samples[0]["sync_age_ns"])+wall,
                                   local.integer(samples[1]["sync_age_ns"])),
        absolute_phase_offset_ns=max(abs(b["phase_ns"]) for b in samples),
        root_dispersion_ns=max(local.integer(b["dispersion_ns"]) for b in samples),
        elapsed_difference_ns=delta, conservative_uncertainty_ms=meta["conservative_uncertainty_ms"],
        capture_to_signed_upper_ns=o7.ns(window["signed_upper_utc"])-s,
        capture_to_receipt_upper_ns=o7.ns(t["receipt_upper_utc"])-s, ocsp_age_seconds=max(ages))
    reasons = _check_limits(metrics) + receipt["reasons"]
    if receipt["fixture_decision"] == "QUARANTINE":
        reasons.append("RECEIPT_QUARANTINE")
    out = dict(scope=SCHEMA, event=key, evidence=expected_evidence, metrics=metrics, reasons=reasons,
        decision="QUARANTINE" if reasons else "SYNTHETIC_DIAGNOSTIC_PASS", q2_closed=False,
        native_qualification=False, independent_receipt_verified=False, independent_utc_verified=False,
        operational_authorization=False, observation_clock_started=False, observation_count=0,
        ranking_credit=False, trading_authorized=False, budget_usd=0)
    return dict(report=out, report_fingerprint=fp(out))
