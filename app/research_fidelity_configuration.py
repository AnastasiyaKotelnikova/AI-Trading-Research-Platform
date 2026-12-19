"""Verify a separate, explicitly anchored synthetic fee configuration.

All prior O6-A through O6-E records and their fingerprints stay unchanged.
This verifies the provisional cost overlay; it grants no authorization.
"""
from hashlib import sha256
import json
from pathlib import Path

from app.research_fidelity_execution_costs import FEE_POLICY
from app.research_prospective_protocol import protocol_fingerprint
from app.research_bound_execution import EXPECTED_BINDING, EXPECTED_SNAPSHOT

ROOT = Path(__file__).resolve().parents[1]
ECONOMIC_RULES = "docs/O6_ECONOMIC_DECISION_RULES.json"
EXPECTED_RULES = "adbea2b1f80b46a316fa8616ceaa338d254ba17fe72ab988c0b58809d1737176"
RECORD = "docs/O6_FIDELITY_COST_CONFIGURATION.json"
PARENT_IMPLEMENTATION = {
    "app/research_execution_costs.py",
    "app/research_portfolio_scheduler.py",
    "app/research_fixed_evaluation.py",
    "app/research_benchmark_sensitivity.py",
    "app/research_configuration_binding.py",
    "app/research_bound_execution.py",
    "app/research_bound_economic_assessment.py",
}
IMPLEMENTATION = {
    "app/research_fidelity_execution_costs.py",
    "app/research_fidelity_portfolio_scheduler.py",
    "app/research_fidelity_fixed_evaluation.py",
    "app/research_fidelity_configuration.py",
    "app/research_fidelity_bound_execution.py",
    "app/research_fidelity_bound_economic_assessment.py",
}


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate configuration key: " + key)
        result[key] = value
    return result


def _read(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8-sig"),
                      object_pairs_hook=_unique)


def verify_fee_configuration(expected_fingerprint, *, fixture_mode=False):
    if fixture_mode is not True:
        raise PermissionError("Synthetic fee configuration required")
    if (type(expected_fingerprint) is not str or len(expected_fingerprint) != 64
            or any(ch not in "0123456789abcdef" for ch in expected_fingerprint)):
        raise ValueError("Explicit fee configuration anchor required")

    record = _read(RECORD)
    payload = dict(record)
    embedded = payload.pop("record_fingerprint", None)
    if embedded != expected_fingerprint or protocol_fingerprint(payload) != expected_fingerprint:
        raise ValueError("Fee configuration fingerprint mismatch")

    if (payload["segment"] != "O6-E"
            or payload["status"] != "APPROVED_PROVISIONAL_SYNTHETIC_COST_OVERLAY"
            or payload["parent_binding_fingerprint"] != EXPECTED_BINDING
            or payload["parent_snapshot_fingerprint"] != EXPECTED_SNAPSHOT
            or payload["economic_decision_rules_fingerprint"] != EXPECTED_RULES
            or payload["fee_policy"] != FEE_POLICY
            or payload["fee_policy_fingerprint"] != protocol_fingerprint(FEE_POLICY)):
        raise ValueError("Fee configuration policy mismatch")
    economic = _read(ECONOMIC_RULES)
    if (economic.pop("record_fingerprint", None) != EXPECTED_RULES
            or protocol_fingerprint(economic) != EXPECTED_RULES):
        raise ValueError("Approved economic rules changed")
    flags = ("configuration_frozen", "economic_acceptance",
             "empirical_execution_costs_verified", "regulatory_fee_schedule_resolved",
             "observation_clock_started", "operational_authorization",
             "collection_authorized", "execution_authorized", "training_authorized",
             "paper_trading_authorized", "live_trading_authorized")
    if any(payload.get(field) is not False for field in flags):
        raise ValueError("Unexpected authorization or readiness")
    implementation = payload["implementation_files"]
    if set(implementation) != IMPLEMENTATION:
        raise ValueError("Fee implementation inventory mismatch")
    parents = payload["parent_implementation_files"]
    if set(parents) != PARENT_IMPLEMENTATION:
        raise ValueError("Parent implementation inventory mismatch")
    for filename, expected in {**implementation, **parents}.items():
        normalized = (ROOT / filename).read_text(encoding="utf-8-sig")
        if sha256(normalized.encode("utf-8")).hexdigest() != expected:
            raise ValueError("Fee or parent implementation fingerprint mismatch: " + filename)
    return record
