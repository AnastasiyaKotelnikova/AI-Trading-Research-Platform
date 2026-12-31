from copy import deepcopy
from pathlib import Path
import pytest
from app.research_independent_calendar_v1 import build_candidate, fingerprint
from app.research_independent_calendar_binding_v1 import build_binding
from app.research_independent_calendar_consumers_v1 import build_consumers
from app.research_option_b_binding_v2 import build, verify, FLAGS
from app.research_configuration_binding import build_configuration_binding

ROOT = Path(__file__).resolve().parents[1]

@pytest.fixture(scope='module')
def chain():
    c = build_candidate(start='2027-01-04', end='2029-11-29', o8_start='2028-01-04', fixture_mode=True)
    cp = fingerprint(c)
    b = build_binding(c, cp, root=ROOT, fixture_mode=True)
    bp = fingerprint(b)
    r = build_consumers(c, cp, b, bp, root=ROOT, fixture_mode=True)
    return c, cp, b, bp, r, fingerprint(r)

@pytest.fixture(scope='module')
def result(chain):
    return build(*chain, root=ROOT, fixture_mode=True)

def test_calendar(chain, result):
    assert result['manifest']['evaluation_sessions'] == chain[0]['o7_evaluation']
    assert result['manifest']['warmup_sessions'] == chain[0]['o7_warmup']
    assert len(result['manifest']['evaluation_sessions']) == 120

def test_parent_inheritance(result):
    p = build_configuration_binding(fixture_mode=True)
    assert result['manifest']['parent_binding'] == p['binding_fingerprint']
    for k in ('cost_scenarios', 'random_seeds', 'uncertainty_requirements'):
        assert result['manifest'][k] == p['manifest'][k]
    a = deepcopy(result['snapshot']['payload']['protocol'])
    b = deepcopy(p['snapshot']['payload']['protocol'])
    for k in ('experiment_id', 'evaluation'):
        a.pop(k); b.pop(k)
    assert a == b

def test_verify(chain, result):
    assert verify(result, result['binding_fingerprint'], *chain, root=ROOT, fixture_mode=True) == result['binding_fingerprint']

def test_wrong_pin(chain, result):
    with pytest.raises(ValueError, match='fingerprint'):
        verify(result, '0'*64, *chain, root=ROOT, fixture_mode=True)

def test_rehashed_manifest(chain, result):
    x = deepcopy(result)
    x['manifest']['execution_authorized'] = True
    x['binding_fingerprint'] = fingerprint(x['manifest'])
    with pytest.raises(ValueError, match='reconstruction'):
        verify(x, x['binding_fingerprint'], *chain, root=ROOT, fixture_mode=True)

def test_snapshot_substitution(chain, result):
    x = deepcopy(result)
    x['snapshot']['snapshot_fingerprint'] = '0'*64
    with pytest.raises(ValueError, match='reconstruction'):
        verify(x, x['binding_fingerprint'], *chain, root=ROOT, fixture_mode=True)

def test_fixture_gate(chain):
    with pytest.raises(PermissionError):
        build(*chain, root=ROOT)

def test_closed_flags(result):
    assert all(result['manifest'][k] is False for k in FLAGS)
