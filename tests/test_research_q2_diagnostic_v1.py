"""Diagnostic only. Positive routing uses simulated external evidence."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import runpy
import time

from app import research_q2_diagnostic_v1 as d

here = Path(__file__).resolve().parent
data = runpy.run_path(str(here / "test_research_evidence_integration_v2.py"))
sha, fp, N = d.local.sha, d.local.fp, d.N


class Diagnostic(TestCase):
    @classmethod
    def setUpClass(cls):
        ctx = runpy.run_path(str(here / "test_research_option_b_prestart_v2.py"))["example"]()
        inputs, _ = data["fixture"](ctx)
        p = Path(cls.enterClassContext(TemporaryDirectory())) / "technical.synthetic.sqlite3"
        cls.start = time.time_ns()
        event, key = d.capture(path=p, inputs=inputs, fixture_mode=True)
        cls.finish = time.time_ns()
        cls.base = dict(path=p, inputs=inputs, event=event, expected_event=key, fixture_mode=True)

    def setUp(self):
        self.a = deepcopy(self.base)
        ev = self.a["event"]
        s, e, m = ev["start"], ev["end"], ev["m0"]
        query, reply, status = b"test query", b"test reply", b"test ocsp"
        end = e+2*N
        u = N//10
        clock = dict(continuity_id=ev["run"], capture_utc_ns=s, uncertainty_ns=u,
            start_utc_ns=s-N, end_utc_ns=end+N, start_monotonic_ns=m-N, end_monotonic_ns=m+end+N-s)
        r = dict(schema=d.local.SCHEMA, profile=d.q1.PROFILE, policy_sha256=d.q1.SHA,
            capture_binding_sha256=self.a["expected_event"], query_sha256=sha(query),
            reply_sha256=sha(reply), reply_byte_count=len(reply), clock_fingerprint=fp(clock),
            complete=True, uncertainty_method="SYNTHETIC_FIXED_BOUND_V1", continuity_id=ev["run"],
            start_utc_ns=e+N, end_utc_ns=end, start_monotonic_ns=m+e+N-s,
            end_monotonic_ns=m+end-s, uncertainty_ns=u, lower_utc_ns=end-u, upper_utc_ns=end+u)
        b = dict(source="time.windows.com,0x9", running=True, leap=0, stratum=5,
                 service_error=0, peer_error=0, sync_age_ns=N, phase_ns=-1000, dispersion_ns=N)
        self.ev = dict(clock=clock, receipt=r, before=b, after=dict(b, sync_age_ns=6*N), ocsp_sha256=sha(status))
        self.kw = dict(self.a, evidence=self.ev, expected_evidence=fp(self.ev),
                       query=query, reply=reply, ocsp=status)
        self.meta = dict(sha256=self.a["expected_event"], signed_timestamp_utc=d._iso(e+N),
            query_sha256=sha(query), reply_sha256=sha(reply), signed_metadata_verified=True,
            qualified_signer_verified=True, external_timestamp_verified=True,
            archived_revocation_checked_at_signed_time=True, conservative_uncertainty_ms=501,
            trust_policy=d.trust.TRUST_POLICY_V1)

    def route(self):
        def status(**k):
            return dict(trust_policy=d.trust.TRUST_POLICY_V2, reference_utc=k["reference_utc"],
                certificate_status_at_reference_verified=True, response_sha256=sha(self.kw["ocsp"]),
                signed_expiry_established=False, request_nonce_binding_established=False,
                operational_authorization=False, status_age_seconds=2, produced_age_seconds=2)
        with patch.object(d.trust, "verify_qualified_timestamp_metadata", return_value=self.meta) as sign, \
             patch.object(d.trust, "verify_qualified_ocsp_without_next_update_v2", side_effect=status) as calls:
            out = d.review(**self.kw)
        self.assertEqual(sign.call_args.kwargs["expected_sha256"], self.a["expected_event"])
        self.assertEqual(len({c.kwargs["reference_utc"] for c in calls.call_args_list}), 2)
        self.assertEqual(d.fp(out["report"]), out["report_fingerprint"])
        return out["report"]

    def test_host_bracket(self):
        ev = self.a["event"]
        self.assertLessEqual(self.start//1000*1000, ev["start"])
        self.assertLessEqual(ev["end"], self.finish+999)
        self.assertNotEqual(ev["prefix"], fp(ev))
        self.assertEqual(d.verify_capture(**self.a), fp(ev))

    def test_disjoint_runs(self):
        p = self.a["path"].with_name("another.synthetic.sqlite3")
        event, pin = d.capture(path=p, inputs=self.a["inputs"], fixture_mode=True)
        self.assertEqual(event["prefix"], self.a["event"]["prefix"])
        self.assertNotEqual(pin, self.a["expected_event"])

    def test_no_overwrite(self):
        p = self.a["path"]
        old = p.read_bytes()
        with self.assertRaises(FileExistsError):
            d.capture(path=p, inputs=self.a["inputs"], fixture_mode=True)
        self.assertEqual(old, p.read_bytes())

    def test_fixture_gate(self):
        with self.assertRaises(PermissionError):
            d.review(**dict(self.kw, fixture_mode=1))

    def test_immutable_anchors(self):
        for k in ("expected_event", "expected_evidence"):
            with self.subTest(k=k), self.assertRaises(ValueError):
                d.review(**dict(self.kw, **{k: "0"*64}))

    def test_rehashed_wrong_prefix(self):
        ev = dict(self.a["event"], prefix="1"*64)
        with self.assertRaisesRegex(ValueError, "Different prefix"):
            d.verify_capture(**dict(self.a, event=ev, expected_event=fp(ev)))

    def test_holdout(self):
        self.a["inputs"]["context"]["first"]["rows"]["SIMB"][-1]["holdout"] = True
        with self.assertRaises(ValueError):
            d.verify_capture(**self.a)

    def test_late_fixture_decision(self):
        args = self.a["inputs"]
        args["plan"]["cutoff_utc"] = args["request"]["decision_at"].isoformat()
        args["expected_plan"] = d.fp(args["plan"])
        with self.assertRaisesRegex(ValueError, "Invalid fixture order"):
            d._build(args)

    def test_eight_limits(self):
        limits = d.q1.policy()["limits"]
        self.assertEqual(len(limits), 8)
        self.assertEqual(d._check_limits(limits), [])
        for key in limits:
            self.assertEqual(d._check_limits(dict(limits, **{key: limits[key]+1})), [key])

    def test_route_only(self):
        out = self.route()
        self.assertEqual(out["decision"], "SYNTHETIC_DIAGNOSTIC_PASS")
        self.assertEqual(out["observation_count"], 0)
        for k in ("native_qualification","q2_closed","operational_authorization","ranking_credit",
                  "observation_clock_started","trading_authorized","independent_utc_verified"):
            self.assertIs(out[k], False)

    def test_signed_before_capture(self):
        self.meta["signed_timestamp_utc"] = d._iso(self.a["event"]["start"])
        with self.assertRaisesRegex(ValueError, "timing window"):
            self.route()

    def test_ocsp_failure(self):
        with patch.object(d.trust, "verify_qualified_timestamp_metadata", return_value=self.meta), \
             patch.object(d.trust, "verify_qualified_ocsp_without_next_update_v2",
                          wraps=d.trust.verify_qualified_ocsp_without_next_update_v2) as verifier:
            with self.assertRaises(ValueError):
                d.review(**self.kw)
            self.assertTrue(verifier.called)

    def test_real_verifier_rejects_fake(self):
        with patch.object(d.trust, "verify_qualified_timestamp_metadata",
                          wraps=d.trust.verify_qualified_timestamp_metadata) as verifier:
            with self.assertRaises(ValueError):
                d.review(**self.kw)
            self.assertEqual(verifier.call_args.kwargs["expected_sha256"], self.a["expected_event"])

    def test_quarantine(self):
        self.ev["after"]["dispersion_ns"] = 2*N+1
        self.kw["expected_evidence"] = fp(self.ev)
        self.assertEqual(self.route()["decision"], "QUARANTINE")

    def test_receipt_substitution(self):
        self.kw["reply"] = b"replacement"
        with self.assertRaisesRegex(ValueError, "Invalid component review"):
            d.review(**self.kw)
