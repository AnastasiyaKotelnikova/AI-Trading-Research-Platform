"""Boundary fixtures use the V1 assurance double. No live evidence."""
import unittest
from copy import deepcopy
from unittest.mock import patch
from app import research_q1_timing_v2 as q
from tests import test_q1_timing_v1 as old

S, T = old.S, old.T
fp = q.local.fp


def seal(d):
    d["expected_bundle"] = fp(dict(profile=q.PROFILE, purpose=q.PURPOSE, policy_sha256=q.SHA,
                                   evidence=d["v1_inputs"]["expected_evidence"],
                                   receipt=fp(d["record"]), clock=fp(d["envelope"])))
    return d


def bundle(v, capture, start, end, uncertainty):
    c = v["clock_inputs"]
    t = c["assurance_inputs"]["timing"]
    proof = c["assurance_inputs"]["qualified_freetsa_proof"]
    clock = {k: c["evidence"][k] for k in q.SAMPLES}
    clock.update(continuity_id="fixture-1", capture_utc_ns=capture, uncertainty_ns=uncertainty)
    offset = clock["start_monotonic_ns"] - clock["start_utc_ns"]
    record = dict(schema=q.local.SCHEMA, profile=q.PROFILE, policy_sha256=q.SHA,
                  capture_binding_sha256=t["binding_sha256"], query_sha256=t["query_sha256"],
                  reply_sha256=t["reply_sha256"], reply_byte_count=len(proof["reply.tsr"]),
                  clock_fingerprint=fp(clock), complete=True, continuity_id="fixture-1",
                  uncertainty_method="SYNTHETIC_FIXED_BOUND_V1", uncertainty_ns=uncertainty,
                  start_utc_ns=start, end_utc_ns=end, start_monotonic_ns=start+offset,
                  end_monotonic_ns=end+offset, lower_utc_ns=end-uncertainty,
                  upper_utc_ns=end+uncertainty)
    return seal(dict(v1_inputs=v, record=record, envelope=clock, profile=q.PROFILE,
                     purpose=q.PURPOSE, fixture_mode=True))


class Integrated(unittest.TestCase):
    def setUp(self):
        f = self.f = old.Timing("test_inclusive_limits")
        self.addCleanup(f.doCleanups)
        f.setUp()
        self.proof = {"query.tsq": b"query", "reply.tsr": b"reply"}
        for k, name in (("query_sha256", "query.tsq"), ("reply_sha256", "reply.tsr")):
            f.t[k] = f.bound["external_timestamp"][k] = q.local.sha(self.proof[name])
        f.e.update(end_utc_ns=T+120*S, end_monotonic_ns=122*S+50000000, last_sync_utc_ns=T-1680*S)

    def case(self, **kw):
        v = self.f.case(**kw)
        v["clock_inputs"]["assurance_inputs"]["qualified_freetsa_proof"] = self.proof
        return bundle(v, T, T+119*S, T+119*S+S//2, S//2)

    def check(self, d, decision="REJECT"):
        r = q.review(**d)
        self.assertEqual(r["fixture_decision"], decision, r)
        self.assertEqual(r.pop("report_fingerprint"), fp(r))
        self.assertIsNone(r["actual_assurance_level"])
        for k in ("independent_receipt_time_verified", "operational_authorization",
                  "eligible", "observation_clock_started", "level_2_qualified", "ranking_credit",
                  "native_qualification", "late_auto_acceptance", *q.parent.l1.AUTHORIZATION_FIELDS):
            self.assertIs(r[k], False)
        return r

    def test_limits_replay_and_immutability(self):
        d = self.case()
        snapshot = deepcopy(d)
        r = self.check(d, q.PASS)
        self.assertEqual(r["metrics"], q.policy()["limits"])
        self.assertEqual(r, self.check(d, q.PASS))
        self.assertEqual(d, snapshot)
        self.assertTrue(q.parent.policy()["independent_receipt_required"])

    def test_clock_limits(self):
        for k, delta in (("last_sync_utc_ns", -1), ("end_monotonic_ns", 1)):
            self.f.e[k] += delta
            self.check(self.case(), "QUARANTINE")
            self.f.e[k] -= delta
        for change in (dict(phase_offset_ns=-100000001), dict(phase_offset_ns=100000001),
                       dict(root_dispersion_ns=2*S+1)):
            self.check(self.case(**change), "QUARANTINE")

    def test_signature_time_limits(self):
        stamp = self.f.bound["external_timestamp"]
        stamp["signed_timestamp_utc"] = "2026-01-01T00:00:59.000001Z"
        self.check(self.case(), "QUARANTINE")
        stamp.update(signed_timestamp_utc="2026-01-01T00:00:58Z", conservative_uncertainty_ms=1001)
        self.check(self.case(), "QUARANTINE")

    def test_one_ns_late_and_retry(self):
        self.f.t["receipt_upper_utc"] = "2026-01-01T00:02:00.000001Z"
        d = self.case()
        for k in ("lower_utc_ns", "upper_utc_ns", "end_utc_ns", "end_monotonic_ns"):
            d["record"][k] += 1
        self.assertEqual(self.check(seal(d), "QUARANTINE"), self.check(d, "QUARANTINE"))

    def test_ocsp(self):
        self.f.age = 61
        self.check(self.case(), "QUARANTINE")
        for k in ("revocation_bytes", "revocation_evidence", "expected_revocation"):
            d = self.case()
            del d["v1_inputs"]["clock_inputs"]["assurance_inputs"][k]
            self.check(d)

    def test_parent_failure_propagation(self):
        for cause in ("signature", "nonce", "imprint", "signer", "OCSP"):
            with patch.object(q.parent.binding, "review_evidence_assurance_v1", side_effect=ValueError(cause)):
                self.check(self.case())

    def test_endpoint(self):
        def missing(**a):
            result = self.f.assurance(**a)
            result["trust_review"]["revocation_reports"].pop()
            del result["report_fingerprint"]
            result["report_fingerprint"] = q.parent.fp(result)
            return result
        with patch.object(q.parent.binding, "review_evidence_assurance_v1", side_effect=missing):
            self.check(self.case())

    def test_original_bytes(self):
        for k, raw in (("reply.tsr", b""), ("reply.tsr", b"repl"), ("reply.tsr", b"other"),
                       ("query.tsq", b"other")):
            d = deepcopy(self.case())
            d["v1_inputs"]["clock_inputs"]["assurance_inputs"]["qualified_freetsa_proof"][k] = raw
            self.check(d)

    def test_record(self):
        for k, value in dict(complete=False, capture_binding_sha256="0"*64, clock_fingerprint="0"*64,
                             continuity_id="other", policy_sha256="0"*64, uncertainty_ns=0,
                             end_utc_ns=T, end_monotonic_ns=S).items():
            d = self.case()
            d["record"][k] = value
            self.check(seal(d))
        for k in ("record", "envelope", "expected_bundle", "profile", "purpose"):
            d = self.case()
            del d[k]
            self.check(d)

    def test_cross_component(self):
        for k in ("capture_utc_ns", "end_utc_ns"):
            d = self.case()
            d["envelope"][k] += 1
            d["record"]["clock_fingerprint"] = fp(d["envelope"])
            self.check(seal(d))
        self.f.t["receipt_lower_utc"] = "2026-01-01T00:01:59.000001Z"
        self.check(self.case())

    def test_scope(self):
        with self.assertRaises(PermissionError):
            q.review(fixture_mode=1)
        self.check(dict(self.case(), purpose="COMMERCIAL"))
        self.check(dict(self.case(), profile="LEVEL_2"))
        self.f.r["level"] = "LEVEL_2"
        self.check(self.case())

    def test_guardrails(self):
        with patch.object(q, "SHA", "0"*64):
            self.check(self.case())
        for k in self.f.r["checks"]:
            self.f.r["checks"][k] = False
            self.check(self.case(), "QUARANTINE")
            self.f.r["checks"][k] = True
