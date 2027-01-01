"""Only the positive routing case simulates both trust boundaries."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from app import research_q2_q4_proof_v1 as mod
from app import research_timestamp_verification as tv

q = mod.q4
data = runpy.run_path(str(Path(__file__).with_name("test_research_evidence_integration_v2.py")))
day = data["DAY"]


def digest(b):
    return sha256(b).hexdigest()


class Proof(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Reuse only the fixture builder, never run the parent tests or their patches.
        source = data["Q4"]
        cls.addClassCleanup(source.doClassCleanups)
        source.setUpClass()
        full = source.inputs
        proof = full["proofs"][day]
        t = deepcopy(proof["timing"])
        a = t["v1_inputs"]["clock_inputs"]["assurance_inputs"]
        raw = a.pop("qualified_freetsa_proof")
        cls.kw = dict(path=full["path"], expected_head=full["expected_head"], context=full["context"],
                      plan=proof["plan"], expected_plan=proof["expected_plan"], timing=t,
                      expected_bundle=t["expected_bundle"], expected_binding=a["expected_binding_sha256"],
                      query=raw["query.tsq"], reply=raw["reply.tsr"], ocsp=a.pop("revocation_bytes"),
                      fixture_mode=True)
        path = full["path"].with_name("prefixonly.synthetic.sqlite3")
        snap = proof["plan"]["snapshot"]
        args = dict(path=path, expected_snapshot_fingerprint=snap, fixture_mode=True)
        q.db.initialize_capture_store(**args, snapshot=full["context"]["result"]["snapshot"])
        row, blobs, _ = q.prepare(**source.args)
        head = q.db.capture_session(**args, expected_head_fingerprint=None, record=row,
                                    artifacts=blobs)["head_fingerprint"]
        cls.pre = dict(path=path, snapshot=snap, head=head, plan=proof["plan"],
                       expected_plan=proof["expected_plan"], fixture_mode=True)
        cls.auth = a

    def test_prefix(self):
        self.assertEqual(digest(mod.prepare(**self.pre)), self.kw["expected_binding"])
        self.assertNotEqual(self.pre["head"], self.kw["expected_head"])

    def test_gate(self):
        for fn, args in ((mod.prepare, self.pre), (mod.replay, self.kw)):
            with self.assertRaises(PermissionError):
                fn(**dict(args, fixture_mode=1))

    def test_pins_and_bytes(self):
        for k in ("expected_bundle", "expected_binding", "expected_plan", "query", "reply", "ocsp"):
            with self.subTest(k=k), self.assertRaises(ValueError):
                mod.replay(**dict(self.kw, **{k: b"changed" if type(self.kw[k]) is bytes else "0"*64}))

    def test_other_plan_rehashed(self):
        p = dict(self.pre["plan"], cutoff_utc=day+"T20:06:00Z")
        with self.assertRaisesRegex(ValueError, "Decision mismatch"):
            mod.prepare(**dict(self.pre, plan=p, expected_plan=q.fp(p)))

    def test_conflicting_copy(self):
        args = deepcopy(self.kw)
        args["timing"]["v1_inputs"]["clock_inputs"]["assurance_inputs"]["revocation_bytes"] = b"other"
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            mod.replay(**args)

    def test_archive_signature_and_foreign_binding(self):
        with ZipFile(tv.PROOF) as z:
            args = dict(query=z.read("request.tsq"), reply=z.read("response.tsr"),
                        policy=self.auth["parent_policy"], fixture_mode=True)
            signed = digest(z.read("synthetic.bin"))
        r = tv.verify_qualified_timestamp_metadata(**args, expected_sha256=signed)
        self.assertIs(r["signed_metadata_verified"], True)
        self.assertIs(r["qualified_signer_verified"], True)
        with self.assertRaises(ValueError):
            tv.verify_qualified_timestamp_metadata(**args, expected_sha256=digest(mod.prepare(**self.pre)))

    def test_stale_archive_ocsp_rejected(self):
        with ZipFile(tv.PROOF.with_name("OCSP_QUALIFICATION_PROOF.zip")) as z:
            raw = z.read("response.der")
        args = dict(parent_policy=self.auth["parent_policy"], amendment=self.auth["amendment"],
                    response=raw, fixture_mode=True,
                    expected_response_sha256="8411cd295862cee3d189fb4deccffbe615cb46c7dcc70696c8acddd11d966489")
        verify = tv.verify_qualified_ocsp_without_next_update_v2
        self.assertEqual(digest(raw), args["expected_response_sha256"])
        # OpenSSL may reject this expired fixture before the policy age check.
        with self.assertRaisesRegex(ValueError, "OCSP identity or status mismatch|freshness limit exceeded|OCSP cryptographic verification failed"):
            verify(**args, reference_utc="2026-12-20T22:04:47Z")

    def test_native_rejects_fixture(self):
        with patch.object(tv, "verify_qualified_timestamp_metadata",
                          wraps=tv.verify_qualified_timestamp_metadata) as spy:
            with self.assertRaisesRegex(ValueError, "Timing rejected"):
                mod.replay(**self.kw)
            self.assertEqual(spy.call_args.kwargs["expected_sha256"], self.kw["expected_binding"])

    def signer(self):
        return patch.object(tv, "verify_qualified_timestamp_metadata",
            return_value=dict(query_sha256=digest(self.kw["query"]), reply_sha256=digest(self.kw["reply"]),
                              signed_timestamp_utc=day+"T20:01:01Z", conservative_uncertainty_ms=501))

    def test_native_ocsp_rejects_fixture(self):
        with self.signer(), patch.object(tv, "verify_qualified_ocsp_without_next_update_v2",
                                        wraps=tv.verify_qualified_ocsp_without_next_update_v2) as spy:
            with self.assertRaisesRegex(ValueError, "Timing rejected"):
                mod.replay(**self.kw)
            self.assertEqual(spy.call_args.kwargs["response"], self.kw["ocsp"])

    def test_route_only(self):
        original = self.kw["path"].read_bytes()
        def status(**k):
            return dict(certificate_status_at_reference_verified=True, trust_policy=tv.TRUST_POLICY_V2,
                reference_utc=k["reference_utc"], response_sha256=digest(self.kw["ocsp"]),
                signed_expiry_established=False, request_nonce_binding_established=False,
                status_age_seconds=1, produced_age_seconds=1, operational_authorization=False)
        with self.signer(), patch.object(tv, "verify_qualified_ocsp_without_next_update_v2",
                                         side_effect=status) as calls:
            out = mod.replay(**self.kw)
        self.assertEqual({c.kwargs["reference_utc"] for c in calls.call_args_list},
                         {day+"T20:01:01Z", day+"T20:01:03Z"})
        self.assertEqual(original, self.kw["path"].read_bytes())
        self.assertEqual(len(out["q4"]["report"]["missing"]), 119)
        self.assertEqual(q.fp(out["report"]), out["report_fingerprint"])
        for key in ("q2_closed", "operational_authorization", "native_qualification", "trading_authorized"):
            self.assertIs(out["report"][key], False)
