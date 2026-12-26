"""Targeted offline policy cases. The V2 stand-in does not certify a timestamp."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from app import research_restricted_level_1 as gate

fp = gate.fp


def request_for(inputs):
    return dict(scope="PERSONAL_NONCOMMERCIAL", purpose="PERSONAL_RESEARCH",
                level="LEVEL_1", budget_usd=0, policy_sha256=gate.POLICY_SHA,
                binding_sha256=inputs["expected_binding_sha256"],
                declarations_fingerprint=inputs["expected_declarations"],
                checks=dict.fromkeys(gate.policy()["additional_checks"], True))


class RestrictedTest(unittest.TestCase):
    def setUp(self):
        base = json.loads((gate.DOCS / "O7_A_EVIDENCE_ASSURANCE_V1.json").read_text(encoding="utf8"))
        self.common = base["common_requirements"]
        flags = dict.fromkeys(self.common, True)
        flags.update(dict.fromkeys(base["level_2_additional_requirements"], False))
        self.d = dict(scope="SYNTHETIC_ASSURANCE_DECLARATIONS_ONLY", requested_level="LEVEL_1",
                      binding_sha256="a"*64, policy_fingerprint=fp(base), checks=flags)
        self.i = dict(requested_level="LEVEL_1", fixture_mode=True, declarations=self.d,
                      expected_declarations=fp(self.d), expected_binding_sha256="a"*64)
        self.r = request_for(self.i)
        self.trust = dict(fixture_decision="SYNTHETIC_ELIGIBLE", trust_policy=gate.TRUST_POLICY_V2,
                          binding_report={"binding_sha256":"a"*64},
                          operational_authorization=False, observation_clock_started=False)
        mock = patch.object(gate.binding, "review_trust_bound_capture_v2", return_value=self.trust)
        mock.start()
        self.addCleanup(mock.stop)

    def check(self, fixture=True, anchor=None):
        return gate.review(request=self.r, expected_request=anchor or fp(self.r),
                           assurance_inputs=self.i, fixture_mode=fixture)

    def test_both_research_purposes_never_authorize(self):
        for purpose in ("PERSONAL_RESEARCH","PROSPECTIVE_ECONOMIC_EVALUATION"):
            self.r["purpose"]=purpose
            out=self.check()
            self.assertEqual(out["fixture_decision"],"SYNTHETIC_CHECKS_PASSED")
            self.assertIsNone(out["actual_assurance_level"])
            for k in ("operational_authorization","observation_clock_started",
                      "external_audit_verified","independent_receipt_time_verified",
                      *[n for n in out if n.endswith("_authorized")]):
                self.assertIs(out[k],False)
            self.assertEqual(out.pop("report_fingerprint"),fp(out))

    def test_audit_boundaries(self):
        for name in ("CHAMPION_PROMOTION","OPERATIONAL_PAPER_TRADING","PRODUCTION_AUTOMATION","LIVE_TRADING"):
            self.r["purpose"]=name
            with self.assertRaisesRegex(PermissionError,"audit"):
                self.check()

    def test_other_uses_denied(self):
        for name in ("DEPLOYMENT","TRAINING","COLLECTION","SUBMISSION","UNLISTED"):
            self.r["purpose"]=name
            with self.assertRaises(PermissionError):
                self.check()

    def test_scope_level_cost(self):
        for key,value in (("scope","COMMERCIAL"),("level","LEVEL_2"),("budget_usd",1),("budget_usd",False)):
            with patch.dict(self.r,{key:value}), self.assertRaises(PermissionError):
                self.check()

    def test_no_automatic_downgrade(self):
        self.i["requested_level"]="LEVEL_2"
        with self.assertRaises(ValueError):
            self.check()

    def test_fixture_only(self):
        for value in (False,None,1):
            with self.assertRaises(PermissionError):
                self.check(value)

    def test_each_extra_requirement(self):
        for k in self.r["checks"]:
            with patch.dict(self.r["checks"],{k:False}):
                self.assertEqual(self.check()["reasons"],[k])

    def test_each_parent_requirement(self):
        for k in self.common:
            with patch.dict(self.d["checks"],{k:False}):
                self.i["expected_declarations"]=self.r["declarations_fingerprint"]=fp(self.d)
                self.assertIn(k,self.check()["reasons"])

    def test_missing_or_nonboolean(self):
        k=next(iter(self.r["checks"]))
        self.r["checks"][k]=1
        with self.assertRaises(ValueError):
            self.check()
        del self.r["checks"][k]
        with self.assertRaises(ValueError):
            self.check()

    def test_stale_request(self):
        anchor=fp(self.r)
        self.r["purpose"]="PROSPECTIVE_ECONOMIC_EVALUATION"
        with self.assertRaises(ValueError):
            self.check(anchor=anchor)

    def test_substitution(self):
        for k in ("policy_sha256","binding_sha256","declarations_fingerprint"):
            with patch.dict(self.r,{k:"b"*64}), self.assertRaises(ValueError):
                self.check()

    def test_injected_permission(self):
        self.r["collection_authorized"]=True
        with self.assertRaises(ValueError):
            self.check()

    def test_trust_blocked(self):
        self.trust["fixture_decision"]="BLOCKED"
        self.assertEqual(self.check()["fixture_decision"],"BLOCKED")

    def test_trust_authorization_conflict(self):
        self.trust["operational_authorization"]=True
        with self.assertRaises(ValueError):
            self.check()

    def test_policy_edit(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(gate,"DOCS",Path(tmp)):
            (Path(tmp)/"O7_A_RESTRICTED_LEVEL_1_V1.json").write_text("{}")
            with self.assertRaisesRegex(ValueError,"amendment"):
                gate.policy()
