"""New offline cases only. Simulated signer and OCSP boundaries."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from app import research_o7_timing_v1 as mod
from app import research_timestamp_verification as tv

q = mod.q1
local = q.local
binding = q.parent.binding
fp = mod.fp
ns = mod.ns
ROOT = Path(__file__).resolve().parents[1]
DAY = "2027-03-17"
CLOSE = DAY + "T20:00:00+00:00"
CAP = DAY + "T20:01:00+00:00"
N = 10**9


def doc(name):
    return json.loads((ROOT / "docs" / name).read_bytes())


def inputs(snap, head, path):
    key = fp(dict(schema="O7A_SYNTHETIC_CHAIN_V1", snapshot_fingerprint=snap, head_fingerprint=head,
                  sequence=1, session=DAY, status="CAPTURED", captured_at=CAP))
    raw = {"query.tsq": b"synthetic-query", "reply.tsr": b"synthetic-reply"}
    query, reply = map(local.sha, raw.values())
    t = dict(scope="SYNTHETIC_TIMING_DECLARATION_ONLY", binding_sha256=key, query_sha256=query,
             reply_sha256=reply, capture_upper_utc=CAP, receipt_lower_utc=DAY+"T20:01:01.900Z",
             receipt_upper_utc=DAY+"T20:01:02.100Z", deadline_utc=DAY+"T20:03:00Z")
    ocsp = dict(method="OCSP_WITHOUT_NEXT_UPDATE_V2", trust_policy=tv.TRUST_POLICY_V2,
                binding_sha256=key, reply_sha256=reply, proof_sha256=local.sha(b"ocsp"))
    p = doc("O7_A_EVIDENCE_ASSURANCE_V1.json")
    d = dict(scope="SYNTHETIC_ASSURANCE_DECLARATIONS_ONLY", requested_level="LEVEL_1",
             binding_sha256=key, policy_fingerprint=fp(p),
             checks={**dict.fromkeys(p["common_requirements"], True),
                     **dict.fromkeys(p["level_2_additional_requirements"], False)})
    a = dict(requested_level="LEVEL_1", declarations=d, expected_declarations=fp(d),
             parent_policy=doc("O7_FREETSA_TRUST_POLICY_V1.json"),
             amendment=doc("O7_FREETSA_TRUST_POLICY_V2.json"), path=path,
             expected_snapshot_fingerprint=snap, expected_head_fingerprint=head,
             expected_binding_sha256=key, qualified_freetsa_proof=raw, timing=t, expected_timing=fp(t),
             revocation_evidence=ocsp, expected_revocation=fp(ocsp), revocation_bytes=b"ocsp", fixture_mode=True)
    l1 = q.parent.l1
    req = dict(scope=q.PURPOSE, purpose="PERSONAL_RESEARCH", level="LEVEL_1",
               policy_sha256=l1.POLICY_SHA, binding_sha256=key, declarations_fingerprint=fp(d),
               checks=dict.fromkeys(l1.policy()["additional_checks"], True), budget_usd=0)
    c = ns(CAP)
    sample = dict(start_utc_ns=c-N, end_utc_ns=c+3*N, start_monotonic_ns=N, end_monotonic_ns=5*N)
    ev = dict(**sample, scope=q.parent.clock.SCOPE, last_sync_utc_ns=c-10*N, stratum=5,
              leap=0, service_error=0, peer_error=0, running=True, source="time.windows.com,0x9",
              request_fingerprint=fp(req), binding_sha256=key)
    clock = dict(evidence=ev, expected_clock=fp(ev), request=req, expected_request=fp(req),
                 assurance_inputs=a, fixture_mode=True)
    e = dict(schema=q.parent.SCHEMA, policy_sha256=q.parent.SHA, clock_fingerprint=fp(ev),
             request_fingerprint=fp(req), binding_sha256=key, timing_fingerprint=fp(t),
             revocation_fingerprint=fp(ocsp), phase_offset_ns=1000, root_dispersion_ns=2*N)
    v = dict(clock_inputs=clock, evidence=e, expected_evidence=fp(e), fixture_mode=True)
    u = N//10
    env = dict(**sample, continuity_id="sim", capture_utc_ns=c, uncertainty_ns=u)
    r = dict(schema=local.SCHEMA, profile=q.PROFILE, policy_sha256=q.SHA,
             capture_binding_sha256=key, query_sha256=query, reply_sha256=reply,
             reply_byte_count=len(raw["reply.tsr"]), clock_fingerprint=local.fp(env), complete=True,
             uncertainty_method="SYNTHETIC_FIXED_BOUND_V1", continuity_id="sim",
             start_utc_ns=c, end_utc_ns=c+2*N, start_monotonic_ns=2*N, end_monotonic_ns=4*N,
             uncertainty_ns=u, lower_utc_ns=c+2*N-u, upper_utc_ns=c+2*N+u)
    result = dict(profile=q.PROFILE, purpose=q.PURPOSE, v1_inputs=v, record=r, envelope=env, fixture_mode=True)
    anchor(result)
    return result


def anchor(t):
    e = t["v1_inputs"]["evidence"]
    t["v1_inputs"]["expected_evidence"] = fp(e)
    t["expected_bundle"] = local.fp(dict(profile=q.PROFILE, purpose=q.PURPOSE, policy_sha256=q.SHA,
        evidence=fp(e), receipt=local.fp(t["record"]), clock=local.fp(t["envelope"])))


class Restricted(TestCase):
    def setUp(self):
        self.plan = dict(profile=mod.PROFILE, binding=fp("option"), snapshot=fp("snapshot"),
                         session=DAY, sequence=1, close_utc=CLOSE, cutoff_utc=DAY+"T20:05:00Z",
                         next_open_utc="2027-03-18T13:30:00Z", required_sources=["SIM"],
                         scope_pin=fp("future-only"))
        self.d = dict(plan=fp(self.plan), decided_at=DAY+"T20:00:59Z", candidates=[],
                      sources={"SIM": dict(sha256=local.sha(b"source"), available_at=CLOSE)})
        self.signer = self.enterContext(patch.object(tv, "verify_qualified_timestamp_metadata",
            return_value=dict(query_sha256=local.sha(b"synthetic-query"), reply_sha256=local.sha(b"synthetic-reply"),
                              signed_timestamp_utc=DAY+"T20:01:01Z", conservative_uncertainty_ms=501)))
        self.ocsp = self.enterContext(patch.object(tv, "verify_qualified_ocsp_without_next_update_v2",
            side_effect=lambda **k: dict(certificate_status_at_reference_verified=True,
                trust_policy=tv.TRUST_POLICY_V2, reference_utc=k["reference_utc"],
                response_sha256=local.sha(b"ocsp"), signed_expiry_established=False,
                request_nonce_binding_established=False, status_age_seconds=1, produced_age_seconds=1,
                operational_authorization=False)))
        if self._testMethodName == "test_sqlite_prestart":
            return
        self.store = self.enterContext(patch.object(binding, "_store"))
        self.schedule = self.enterContext(patch.object(mod, "_schedule"))
        self.prepare()

    def prepare(self):
        self.d["plan"] = fp(self.plan)
        snap = self.plan["snapshot"]
        row = dict(session=DAY, captured_at=CAP, status="CAPTURED", sequence=1, snapshot_fingerprint=snap,
                   corporate_action_status="FIXTURE_NO_ACTIONS_DECLARED", candidates=[],
                   source_artifacts={"SIM": local.sha(b"source"), mod.ARTIFACT: fp(self.d)})
        head = fp(row)
        self.store.return_value = dict(records=[dict(payload=row, record_fingerprint=head)],
            status="SYNTHETIC_CAPTURE_STORE_VERIFIED", fixture_mode=True, snapshot_fingerprint=snap,
            head_fingerprint=head, record_count=1, evidence_verification=dict(chain_verified=True,
            external_snapshot_anchor_checked=True, external_head_anchor_checked=True,
            head_fingerprint=head, record_count=1))
        self.t = inputs(snap, head, "unused.synthetic.sqlite3")
        self.args = dict(plan=self.plan, expected_plan=fp(self.plan), decision=self.d,
                         timing=self.t, fixture_mode=True)

    def result(self, status="REJECT"):
        out = mod.review(**self.args)
        r = out["report"]
        self.assertEqual(fp(r), out["report_fingerprint"])
        self.assertEqual(r["fixture_decision"], status, r)
        for k in (*mod.AUTHORIZATION_FIELDS, "independent_utc_verified", "independent_receipt_time_verified",
                  "operational_authorization", "observation_clock_started", "native_qualification",
                  "q2_closed", "quarantine_released", "actual_availability_verified", "eligible"):
            self.assertIs(r[k], False)
        return r

    def test_valid(self):
        r = self.result(mod.PASS)
        self.assertEqual(len(r["metrics"]), 8)
        self.assertEqual(r["signed_upper_ns"], ns(CAP)+1501000000)
        self.assertTrue(self.signer.called)
        self.assertEqual({call.kwargs["reference_utc"] for call in self.ocsp.call_args_list},
                         {DAY+"T20:01:01Z", DAY+"T20:01:03Z"})

    def test_gate(self):
        self.args["fixture_mode"] = 1
        with self.assertRaises(PermissionError):
            mod.review(**self.args)

    def test_wrong_level(self):
        self.t["profile"] = "LEVEL_2"
        self.result()

    def test_deadline_substitution(self):
        self.plan["cutoff_utc"] = DAY+"T21:00:00Z"
        self.result()

    def test_exact_cutoff(self):
        self.plan["cutoff_utc"] = DAY+"T20:01:01.501Z"
        self.prepare()
        self.result("QUARANTINE")

    def test_late_data(self):
        self.d["sources"]["SIM"]["available_at"] = DAY+"T20:00:59.000001Z"
        self.prepare()
        self.result("QUARANTINE")

    def test_early_decision(self):
        self.d["decided_at"] = DAY+"T19:59:59Z"
        self.prepare()
        self.result("QUARANTINE")

    def test_missing_input(self):
        self.d["sources"] = {}
        self.prepare()
        self.result()

    def test_changed_decision(self):
        self.d["decided_at"] = DAY+"T20:00:58Z"
        self.result()

    def test_wrong_candidates(self):
        self.d["candidates"] = ["OTHER"]
        self.prepare()
        self.result()

    def test_changed_reply(self):
        self.t["v1_inputs"]["clock_inputs"]["assurance_inputs"]["qualified_freetsa_proof"]["reply.tsr"] = b"x"
        self.result()

    def test_failed_signer(self):
        self.signer.side_effect = ValueError("signer")
        self.result()

    def test_failed_ocsp(self):
        self.ocsp.side_effect = ValueError("revoked")
        self.result()

    def test_quarantine_survives(self):
        self.t["v1_inputs"]["evidence"]["root_dispersion_ns"] = 3829475300
        anchor(self.t)
        self.assertIn("root_dispersion_ns", self.result("QUARANTINE")["reasons"])

    def test_eight_limits(self):
        original = q.review(**self.t)
        self.assertEqual(original["fixture_decision"], q.PASS)
        for key, limit in q.policy()["limits"].items():
            with self.subTest(metric=key):
                r = dict(original, metrics=dict(original["metrics"], **{key: limit+1}))
                del r["report_fingerprint"]
                r["report_fingerprint"] = local.fp(r)
                with patch.object(q, "review", return_value=r):
                    self.assertIn(key, self.result("QUARANTINE")["reasons"])

    def test_sqlite_prestart(self):
        import runpy
        from app import research_prospective_capture as db
        # Use the accepted fixture factory only. No previous tests run.
        context = runpy.run_path(str(ROOT / "tests/test_research_option_b_prestart_v2.py"))["example"]()
        snap = context["result"]["snapshot"]
        pin = snap["snapshot_fingerprint"]
        self.plan.update(binding=context["expected_pin"], snapshot=pin, scope_pin=context["scope_pin"])
        self.d["plan"] = fp(self.plan)
        artifacts = {"SIM": b"source", mod.ARTIFACT: json.dumps(
            self.d, sort_keys=True, separators=(",", ":")).encode()}
        record = dict(session=DAY, captured_at=CAP, status="CAPTURED",
                      source_artifacts={k: local.sha(v) for k, v in artifacts.items()},
                      provider_provenance="SYNTHETIC_ONLY", candidates=[],
                      corporate_action_status="FIXTURE_NO_ACTIONS_DECLARED", missing_reason=None)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "o7.synthetic.sqlite3"
            options = dict(path=path, expected_snapshot_fingerprint=pin, fixture_mode=True)
            db.initialize_capture_store(snapshot=snap, **options)
            row = db.capture_session(record=record, artifacts=artifacts, expected_head_fingerprint=None, **options)
            self.args = dict(context=context, expected_plan=fp(self.plan), fixture_mode=True,
                             plan=self.plan, decision=self.d,
                             timing=inputs(pin, row["head_fingerprint"], path))
            self.result(mod.PASS)
