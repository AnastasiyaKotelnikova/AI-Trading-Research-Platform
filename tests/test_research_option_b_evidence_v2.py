from copy import deepcopy
from pathlib import Path
import pytest
from app import research_option_b_evidence_v2 as mod
from app.research_prospective_protocol import protocol_fingerprint
from app.research_independent_calendar_v1 import build_candidate, fingerprint
from app.research_independent_calendar_binding_v1 import build_binding
from app.research_independent_calendar_consumers_v1 import build_consumers
from app.research_option_b_binding_v2 import build

ROOT = Path(__file__).resolve().parents[1]

@pytest.fixture(scope='module')
def inputs():
    c = build_candidate(start='2027-01-04', end='2029-11-29', o8_start='2028-01-04', fixture_mode=True)
    cp = fingerprint(c)
    b = build_binding(c, cp, root=ROOT, fixture_mode=True)
    bp = fingerprint(b)
    r = build_consumers(c, cp, b, bp, root=ROOT, fixture_mode=True)
    rp = fingerprint(r)
    v = build(c, cp, b, bp, r, rp, root=ROOT, fixture_mode=True)
    return dict(result=v, expected_pin=v['binding_fingerprint'], candidate=c, candidate_pin=cp,
        binding=b, binding_pin=bp, consumers=r, consumers_pin=rp, root=ROOT,
        capture_path='unused.synthetic.sqlite3', expected_snapshot_fingerprint=v['manifest']['snapshot'],
        expected_head_fingerprint='a'*64, fixture_mode=True)

@pytest.fixture
def replay(inputs, monkeypatch):
    sessions = inputs['result']['manifest']['evaluation_sessions']
    m = dict(head_fingerprint='a'*64)
    r = dict(snapshot=deepcopy(inputs['result']['snapshot']), supplied_head_anchor_checked=True,
        supplied_snapshot_anchor_checked=True, replay_manifest=m, replay_fingerprint=protocol_fingerprint(m),
        records=[dict(payload=dict(session=d, status='CAPTURED', corporate_action_status='FIXTURE_NO_ACTIONS_DECLARED')) for d in sessions],
        signal_requests={d: {} for d in sessions})
    def fake(**kwargs):
        assert kwargs['expected_snapshot_fingerprint'] == inputs['expected_snapshot_fingerprint']
        assert kwargs['expected_head_fingerprint'] == inputs['expected_head_fingerprint']
        assert kwargs['fixture_mode'] is True
        return r
    monkeypatch.setattr(mod, 'replay_research_evidence', fake)
    return r

def test_valid(inputs, replay):
    out = mod.bind_evidence(**inputs)
    assert len(out['manifest']['captured']) == 120
    assert out['evidence_fingerprint'] == protocol_fingerprint(out['manifest'])
    assert out['manifest']['execution_integrated'] is False
    assert out['manifest']['operational_authorization'] is False

@pytest.mark.parametrize('key,value', [('expected_pin','0'*64), ('expected_snapshot_fingerprint','0'*64), ('expected_head_fingerprint',None)])
def test_bad_anchor(inputs, replay, key, value):
    with pytest.raises(ValueError):
        mod.bind_evidence(**dict(inputs, **{key:value}))

@pytest.mark.parametrize('key,value', [('supplied_head_anchor_checked',False), ('supplied_snapshot_anchor_checked',False), ('replay_fingerprint','0'*64)])
def test_bad_replay(inputs, replay, key, value):
    replay[key] = value
    with pytest.raises(ValueError):
        mod.bind_evidence(**inputs)

def test_wrong_session(inputs, replay):
    replay['records'][0]['payload']['session'] = '2027-01-14'
    with pytest.raises(ValueError):
        mod.bind_evidence(**inputs)

def test_missing_request(inputs, replay):
    replay['signal_requests'].pop(next(iter(replay['signal_requests'])))
    with pytest.raises(ValueError):
        mod.bind_evidence(**inputs)

def test_gate(inputs, replay):
    with pytest.raises(PermissionError):
        mod.bind_evidence(**dict(inputs, fixture_mode=False))
