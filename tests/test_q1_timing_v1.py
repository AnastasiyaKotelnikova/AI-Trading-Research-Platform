"""Synthetic boundary tests using the existing clock, restricted L1 and V2 window."""
import unittest
import json
from unittest.mock import patch
from app import research_q1_timing_v1 as q

S = 10**9
T = q._ns("2026-01-01T00:00:00Z")
fp = q.fp
B = "a"*64


class Timing(unittest.TestCase):
    def setUp(self):
        p = json.loads((q.l1.DOCS / "O7_A_RESTRICTED_LEVEL_1_V1.json").read_text())
        self.p = p
        self.enterContext(patch.object(q.l1, "policy", return_value=p))
        self.enterContext(patch.object(q.binding, "review_evidence_assurance_v1", side_effect=self.assurance))
        self.age = 60
        self.bound = dict(binding_sha256=B, manifest=dict(captured_at="2026-01-01T00:00:00Z"),
                          external_timestamp=dict(query_sha256=B, reply_sha256=B,
                          signed_timestamp_utc="2026-01-01T00:00:59Z", conservative_uncertainty_ms=1000))
        self.t = dict(scope="SYNTHETIC_TIMING_DECLARATION_ONLY", binding_sha256=B,
                      query_sha256=B, reply_sha256=B, capture_upper_utc="2026-01-01T00:00:00Z",
                      receipt_lower_utc="2026-01-01T00:01:59Z", receipt_upper_utc="2026-01-01T00:02:00Z",
                      deadline_utc="2026-01-01T00:03:00Z")
        self.r = dict(scope=p["scope"], purpose="PERSONAL_RESEARCH", level="LEVEL_1",
                      policy_sha256=q.l1.POLICY_SHA, binding_sha256=B, declarations_fingerprint=B,
                      checks=dict.fromkeys(p["additional_checks"], True), budget_usd=0)
        self.e = dict(scope=q.clock.SCOPE, source="time.windows.com,0x9", running=True,
                      service_error=0, peer_error=0, stratum=5, leap=0, binding_sha256=B,
                      start_utc_ns=T-S, end_utc_ns=T, last_sync_utc_ns=T-1800*S,
                      start_monotonic_ns=S, end_monotonic_ns=2*S+50000000)

    def assurance(self, **a):
        w = q.binding._synthetic_timing_window(self.bound, self.t, a["expected_timing"])
        reports = [dict(reference_utc=k, status_age_seconds=self.age, produced_age_seconds=60)
                   for k in w["reference_instants"]]
        trust = dict(trust_policy=self.p["trust_policy_v2"], binding_report=self.bound,
                     fixture_decision="SYNTHETIC_ELIGIBLE", timing=w, timing_evidence=a["expected_timing"],
                     revocation_reports=reports, revocation_evidence=B,
                     operational_authorization=False, observation_clock_started=False)
        report = dict.fromkeys(q.l1.AUTHORIZATION_FIELDS, False)
        report.update(scope="SYNTHETIC_ASSURANCE_REVIEW_ONLY", trust_review=trust,
                      policy_fingerprint=self.p["parent_assurance"], requested_level="LEVEL_1",
                      actual_assurance_level=None, declarations_fingerprint=B, reasons=[],
                      operational_authorization=False, observation_clock_started=False,
                      fixture_decision="SYNTHETIC_LEVEL_1")
        report["report_fingerprint"] = fp(report)
        return report

    def case(self, **kw):
        self.e["request_fingerprint"] = fp(self.r)
        a = dict(requested_level="LEVEL_1", expected_binding_sha256=B, expected_declarations=B,
                 timing=self.t, expected_timing=fp(self.t), expected_revocation=B,
                 revocation_evidence={"fixture": True}, revocation_bytes=b"fixture", fixture_mode=True)
        c = dict(evidence=self.e, expected_clock=fp(self.e), request=self.r, expected_request=fp(self.r),
                 assurance_inputs=a, fixture_mode=True)
        x = dict(schema=q.SCHEMA, policy_sha256=q.SHA, clock_fingerprint=fp(self.e),
                 request_fingerprint=fp(self.r), binding_sha256=B, timing_fingerprint=fp(self.t),
                 revocation_fingerprint=B, phase_offset_ns=-100000000, root_dispersion_ns=2*S)
        x.update(kw)
        return dict(clock_inputs=c, evidence=x, expected_evidence=fp(x), fixture_mode=True)

    def check(self, decision, case):
        r = q.review(**case)
        self.assertEqual(r["fixture_decision"], decision, r)
        self.assertEqual(r.pop("report_fingerprint"), fp(r))
        for k in ("eligible","ranking_credit","operational_authorization","observation_clock_started",
                  "late_auto_acceptance","independent_receipt_time_verified","actual_clock_verified"):
            self.assertIs(r[k], False)
        return r

    def test_inclusive_limits(self):
        self.assertEqual(self.check("SYNTHETIC_TIMING_PASS", self.case())["metrics"], q.policy()["limits"])

    def test_age(self):
        self.e["last_sync_utc_ns"] -= 1
        self.check("QUARANTINE", self.case())

    def test_phase(self):
        for n in (-100000001,100000001):
            self.check("QUARANTINE", self.case(phase_offset_ns=n))

    def test_dispersion(self):
        self.check("QUARANTINE", self.case(root_dispersion_ns=2*S+1))

    def test_monotonic(self):
        self.e["end_monotonic_ns"] += 1
        self.check("QUARANTINE", self.case())

    def test_uncertainty(self):
        self.bound["external_timestamp"].update(conservative_uncertainty_ms=1001,
                                                signed_timestamp_utc="2026-01-01T00:00:58Z")
        self.check("QUARANTINE", self.case())

    def test_timestamp(self):
        self.bound["external_timestamp"]["signed_timestamp_utc"]="2026-01-01T00:00:59.000001Z"
        self.check("QUARANTINE", self.case())

    def test_receipt(self):
        self.t["receipt_upper_utc"]="2026-01-01T00:02:00.000001Z"
        self.check("QUARANTINE", self.case())

    def test_ocsp(self):
        self.age = 61
        self.check("QUARANTINE", self.case())

    def test_missing(self):
        self.check("REJECT", dict(fixture_mode=True))
        for k in ("timing","revocation_evidence","revocation_bytes","expected_timing"):
            c = self.case()
            del c["clock_inputs"]["assurance_inputs"][k]
            self.check("REJECT", c)

    def test_types(self):
        for n in (-1, False, 0.0, None, 2**63):
            self.check("REJECT", self.case(root_dispersion_ns=n))

    def test_rebinding(self):
        self.check("REJECT", self.case(binding_sha256="b"*64))
        c = self.case()
        c["evidence"]["phase_offset_ns"] = 0
        self.check("REJECT", c)

    def test_window(self):
        self.bound["manifest"]["captured_at"]="2025-12-31T23:59:58Z"
        self.check("REJECT", self.case())

    def test_parent(self):
        self.r["checks"]["history_independence_verified"]=False
        self.check("QUARANTINE", self.case())

    def test_downgrade(self):
        self.r["level"]="LEVEL_2"
        self.check("REJECT", self.case())

    def test_mode(self):
        with self.assertRaises(PermissionError):
            q.review(fixture_mode=1)

    def test_policy(self):
        with patch.object(q,"SHA","0"*64):
            self.check("REJECT", self.case())
