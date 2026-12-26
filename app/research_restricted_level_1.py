"""O7-A restricted research policy. Offline evaluation only, never execution."""
from hashlib import sha256
import json
from pathlib import Path
from app import research_timestamp_binding as binding
from app.research_prospective_protocol import AUTHORIZATION_FIELDS, protocol_fingerprint as fp
from app.research_timestamp_verification import TRUST_POLICY_V2

DOCS = Path(__file__).resolve().parents[1] / "docs"
POLICY_SHA = "9fdd8b7481406b5eb20c2c5b898abaa922fe86153035f2ca6b3c30539c0ace77"


def policy():
    raw = (DOCS / "O7_A_RESTRICTED_LEVEL_1_V1.json").read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != POLICY_SHA:
        raise ValueError("Changed Level 1 amendment")
    p = json.loads(raw)
    base = json.loads((DOCS / "O7_A_EVIDENCE_ASSURANCE_V1.json").read_text(encoding="utf-8"))
    if not (fp(base) == p["parent_assurance"] == binding.ASSURANCE_POLICY_V1_FINGERPRINT
            and p["trust_policy_v2"] == TRUST_POLICY_V2
            and base["parent_contract_sha256"] == p["parent_contract_sha256"]
            == sha256((DOCS / "OPERATIONAL_RESEARCH_CONTRACT.md").read_bytes()).hexdigest()):
        raise ValueError("Parent evidence contract or policy mismatch")
    return p


def review(*, request, expected_request, assurance_inputs, fixture_mode=False):
    """Evaluate one separately anchored synthetic request using native V1 and V2 checks."""
    if fixture_mode is not True:
        raise PermissionError("Offline synthetic review only")
    p = policy()
    if (type(request) is not dict or set(request) != {
            "scope", "purpose", "level", "policy_sha256", "binding_sha256",
            "declarations_fingerprint", "checks", "budget_usd"}
            or type(expected_request) is not str or fp(request) != expected_request
            or request["policy_sha256"] != POLICY_SHA):
        raise ValueError("Invalid request or anchor")
    purpose = request["purpose"]
    if purpose in p["external_audit_required_before"]:
        raise PermissionError("Mandatory independent external audit and separate authorization")
    if (purpose not in p["purposes"] or request["scope"] != p["scope"]
            or request["level"] != p["assurance"]
            or type(request["budget_usd"]) is not int or request["budget_usd"] != p["budget_usd"]):
        raise PermissionError("Outside approved Level 1 scope")
    flags = request["checks"]
    if (type(flags) is not dict or set(flags) != set(p["additional_checks"])
            or any(type(v) is not bool for v in flags.values())):
        raise ValueError("Invalid checklist")
    if (type(assurance_inputs) is not dict or assurance_inputs.get("fixture_mode") is not True
            or assurance_inputs.get("requested_level") != "LEVEL_1"
            or assurance_inputs.get("expected_binding_sha256") != request["binding_sha256"]
            or assurance_inputs.get("expected_declarations") != request["declarations_fingerprint"]):
        raise ValueError("Different evidence or assurance level")
    a = binding.review_evidence_assurance_v1(**assurance_inputs)
    trust = a["trust_review"]
    if (a["report_fingerprint"] != fp({k:v for k,v in a.items() if k != "report_fingerprint"})
            or a["scope"] != "SYNTHETIC_ASSURANCE_REVIEW_ONLY"
            or a["policy_fingerprint"] != p["parent_assurance"]
            or a["requested_level"] != "LEVEL_1" or a["actual_assurance_level"] is not None
            or a["declarations_fingerprint"] != request["declarations_fingerprint"]
            or trust["trust_policy"] != p["trust_policy_v2"]
            or trust["binding_report"]["binding_sha256"] != request["binding_sha256"]
            or any(a.get(k) is not False for k in AUTHORIZATION_FIELDS)
            or any(t.get(k) is not False for t in (a, trust)
                   for k in ("operational_authorization", "observation_clock_started"))):
        raise ValueError("Inconsistent assurance report")
    reasons = [k for k in p["additional_checks"] if not flags[k]]
    reasons.extend(a["reasons"])
    if (a["fixture_decision"] != "SYNTHETIC_LEVEL_1"
            or trust["fixture_decision"] != "SYNTHETIC_ELIGIBLE"):
        reasons.append("PARENT_REVIEW_BLOCKED")
    result = {
        **dict.fromkeys(AUTHORIZATION_FIELDS, False),
        "scope": p["implementation_scope"], "purpose": purpose,
        "policy_sha256": POLICY_SHA, "request_fingerprint": expected_request,
        "assurance_fingerprint": a["report_fingerprint"],
        "binding_sha256": request["binding_sha256"],
        "fixture_decision": "BLOCKED" if reasons else "SYNTHETIC_CHECKS_PASSED",
        "reasons": reasons, "actual_assurance_level": None,
        "external_audit_verified": False, "independent_receipt_time_verified": False,
        "separate_operational_approval_required": True,
        "operational_authorization": False, "observation_clock_started": False,
        "collection_authorized": False, "execution_authorized": False,
        "external_submission_authorized": False, "training_authorized": False,
        "promotion_authorized": False, "deployment_authorized": False,
        "broker_access_authorized": False, "paper_trading_authorized": False,
        "production_automation_authorized": False, "live_trading_authorized": False,
        "budget_usd": 0
    }
    result["report_fingerprint"] = fp(result)
    return result
