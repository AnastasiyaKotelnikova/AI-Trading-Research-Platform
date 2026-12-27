import pytest
from unittest.mock import patch
from tests.test_research_evidence_assurance_v1 import inputs,args,material
from tests.test_clock_evidence import case
from app import research_l1_costs_v1 as gate

def sample(inputs,purpose="PROSPECTIVE_ECONOMIC_EVALUATION",**changes):
    c=case(inputs)
    c["request"]["purpose"]=purpose
    c["request"]["checks"].update(changes)
    c["expected_request"]=gate.clock.fp(c["request"])
    c["evidence"]["request_fingerprint"]=c["expected_request"]
    c["expected_clock"]=gate.clock.fp(c["evidence"])
    return c

def test_provisional(inputs):
    r=gate.review(**sample(inputs))
    assert r["cost_disposition"]=="PROVISIONAL_ONLY"
    assert len(r["deferred_checks"])==2
    assert len(r["required_before"])==5
    assert r["fee_policy"]["sensitivity_bps_per_side"]==[5,10,25,50]
    assert r["fee_policy"]["primary_slippage_bps_per_side"]==10
    assert r["actual_assurance_level"] is None
    assert r["budget_usd"]==0

    for k in gate.DEFER+[
        "economic_acceptance",
        "personal_brokerage_records_allowed",
        "observation_clock_started",
        "operational_authorization"
    ]:
        assert r[k] is False

    assert all(v is False for k,v in r.items()
               if k.endswith("_authorized"))

    assert r.pop("report_fingerprint")==gate.clock.fp(r)

@pytest.mark.parametrize("purpose",gate.STOPS+["PERSONAL_RESEARCH"])
def test_scope(inputs,purpose):
    with pytest.raises(PermissionError):
        gate.review(**sample(inputs,purpose))

@pytest.mark.parametrize("key",[
    "history_independence_verified",
    "provider_retention_confirmed",
    "economic_rules_preserved",
    "statistical_rules_preserved",
    "operational_technical_acceptance_verified"
])
def test_other_gates(inputs,key):
    r=gate.review(**sample(inputs,**{key:False}))
    assert r["cost_disposition"]=="BLOCKED"
    assert key in r["reasons"]
    assert not r["deferred_checks"]

def test_clock(inputs):
    c=sample(inputs)
    c["evidence"]["service_error"]=2
    c["expected_clock"]=gate.clock.fp(c["evidence"])
    assert gate.review(**c)["cost_disposition"]=="BLOCKED"

def test_fee_anchor(inputs):
    with patch.object(gate,"PIN","0"*64),pytest.raises(ValueError):
        gate.review(**sample(inputs))

def test_live(inputs):
    c=sample(inputs)
    c["fixture_mode"]=False

    with pytest.raises(PermissionError):
        gate.review(**c)

def test_personal_input(inputs):
    with pytest.raises(TypeError):
        gate.review(**sample(inputs),brokerage_records=[])
