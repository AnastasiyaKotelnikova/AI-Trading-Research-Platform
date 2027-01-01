"""Offline first-signal proof handoff. No transport, signing or qualification."""
from copy import deepcopy
from hashlib import sha256
import json

from app import research_evidence_integration_v2 as q4
from app import research_timestamp_binding as binding


def _gate(mode):
    if mode is not True:
        raise PermissionError("Synthetic fixtures only")


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def prepare(*, path, snapshot, head, plan, expected_plan, fixture_mode=False):
    """Use the original Q4 prefix immediately after the first capture."""
    _gate(fixture_mode)
    _require(q4.fp(plan) == expected_plan and plan["profile"] == q4.timing.PROFILE
             and plan["snapshot"] == snapshot and plan["required_sources"] == list(q4.NAMES)
             and type(plan["sequence"]) is int and plan["sequence"] == 1, "Plan mismatch")
    args = dict(path=path, expected_snapshot_fingerprint=snapshot,
                expected_head_fingerprint=head, fixture_mode=True)
    raw = binding.prepare_binding(**args)
    m = json.loads(raw)
    _require(m["status"] == "CAPTURED" and m["sequence"] == 1
             and m["session"] == plan["session"], "First capture required")
    row = q4.db.verify_capture_store(**args)["records"][0]["payload"]
    artifacts = row["source_artifacts"]
    _require(set(artifacts) == set(q4.NAMES) | {q4.timing.ARTIFACT}, "Q4 inventory")
    decision = json.loads(q4.db.read_capture_artifact(
        **args, session=m["session"], name=q4.timing.ARTIFACT))
    _require(decision["plan"] == expected_plan and q4.fp(decision) == artifacts[q4.timing.ARTIFACT],
             "Decision mismatch")
    return raw


def replay(*, path, expected_head, context, plan, expected_plan, timing,
           expected_bundle, expected_binding, query, reply, ocsp, fixture_mode=False):
    """Rehydrate raw bytes against retained pins. Never repair or regenerate a pin."""
    _gate(fixture_mode)
    _require(context["fixture_mode"] is True and q4.fp(plan) == expected_plan
             and type(plan["sequence"]) is int and plan["sequence"] == 1
             and plan["session"] == context["result"]["manifest"]["evaluation_sessions"][0],
             "First plan required")
    t = deepcopy(timing)
    a = t["v1_inputs"]["clock_inputs"]["assurance_inputs"]
    _require(t["expected_bundle"] == binding._digest(expected_bundle)
             and a["expected_binding_sha256"] == binding._digest(expected_binding)
             and a["expected_snapshot_fingerprint"] == plan["snapshot"], "Anchor mismatch")
    pins = {}
    for name, blob, pin in (("query", query, a["timing"]["query_sha256"]),
                            ("reply", reply, a["timing"]["reply_sha256"]),
                            ("ocsp", ocsp, a["revocation_evidence"]["proof_sha256"])):
        _require(type(blob) is bytes and 0 < len(blob) <= 1048576
                 and sha256(blob).hexdigest() == pin, name + " mismatch")
        pins[name] = pin
    proof = {"query.tsq": query, "reply.tsr": reply}
    _require(a.get("qualified_freetsa_proof", proof) == proof
             and a.get("revocation_bytes", ocsp) == ocsp, "Conflicting proof bytes")
    a.update(qualified_freetsa_proof=proof, revocation_bytes=ocsp)
    day = plan["session"]
    # Q4 rebuilds the original prefix and invokes O7/Q1 before projecting to Option B.
    result = q4.replay(path=path, expected_head=expected_head, context=context,
                       proofs={day: dict(plan=plan, expected_plan=expected_plan, timing=t)},
                       fixture_mode=True)
    r = result["report"]
    _require(q4.fp(r) == result["report_fingerprint"] and r["full_head"] == expected_head
             and set(r["links"]) == {day} and r["links"][day]["full"] == a["expected_head_fingerprint"]
             and r["synthetic_only"] is True and r["operational_authorization"] is False
             and r["native_qualification"] is False and r["observation_count"] == 0,
             "Q4 report mismatch")
    report = dict(version="Q2_Q4_PROOF_V1", q4=result["report_fingerprint"],
                  plan=expected_plan, binding=expected_binding, bundle=expected_bundle,
                  proofs=pins, synthetic_only=True, native_qualification=False,
                  q2_closed=False, operational_authorization=False, trading_authorized=False,
                  observation_count=0, independent_receipt_verified=False, independent_utc_verified=False)
    return dict(report=report, report_fingerprint=q4.fp(report), q4=result)
