from copy import deepcopy
import pytest
from app import research_o10_offline as parent
from app import research_o11_offline as engine
from tests import test_research_o10_offline as prior

@pytest.fixture(scope="module")
def seed():
    prior.Automation.setUpClass()
    f = prior.Automation()
    f.setUp()
    yield deepcopy(f.history)
    prior.Automation.tearDownClass()


def inputs(seed):
    h = deepcopy(seed)
    archive, head = parent.backup_fixture(**h)
    history = parent.replay_history(**h)
    h.pop("fixture_mode")
    d = dict(scope="SYNTHETIC_ONLY", recovery_head=head, checks={k: True for keys in engine.REQUIREMENTS.values() for k in keys})
    return dict(recovery=dict(h, archive=archive, expected_head=head), expected_recovery=parent.digest(history), declarations=d, expected_declarations=parent.digest(d), fixture_mode=True)


def test_positive_never_authorizes(seed):
    a = inputs(seed)
    r = engine.review_readiness(**a)
    assert r["fixture_status"] == "SYNTHETIC_COMPLETE"
    assert r["operational_decision"] == "BLOCKED"
    assert r["operational_authorization"] is False
    assert r["live_trading_authorized"] is False
    assert r["independent_audit_verified"] is False
    assert all(v["operational_unverified"] for v in r["segments"].values())
    assert r == engine.review_readiness(**a)
    assert r.pop("report_fingerprint") == parent.digest(r)

@pytest.mark.parametrize("key", [k for keys in engine.REQUIREMENTS.values() for k in keys])
def test_missing_requirement(seed, key):
    a = inputs(seed)
    a["declarations"]["checks"][key] = False
    a["expected_declarations"] = parent.digest(a["declarations"])
    r = engine.review_readiness(**a)
    assert r["fixture_status"] == "REVIEW_REQUIRED"
    assert r["operational_decision"] == "BLOCKED"
    assert any(key in v["synthetic_missing"] for v in r["segments"].values())

@pytest.mark.parametrize("case", ["mode", "digest", "missing", "numeric", "scope", "head", "archive", "nested", "recovery"])
def test_invalid(seed, case):
    a = inputs(seed)
    d = a["declarations"]
    if case == "mode": a["fixture_mode"] = 1
    elif case == "digest": a["expected_declarations"] = "0"*64
    elif case == "missing": d["checks"].pop("broker_permissions")
    elif case == "numeric": d["checks"]["broker_permissions"] = 1
    elif case == "scope": d["scope"] = "OPERATIONAL"
    elif case == "head": d["recovery_head"] = "0"*64
    elif case == "archive": a["recovery"]["archive"] += b"x"
    elif case == "nested": a["recovery"]["fixture_mode"] = True
    elif case == "recovery": a["expected_recovery"] = "0"*64
    if case != "digest": a["expected_declarations"] = parent.digest(d)
    with pytest.raises((ValueError, PermissionError)):
        engine.review_readiness(**a)
