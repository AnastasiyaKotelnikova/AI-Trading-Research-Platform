from copy import deepcopy
import pytest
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


from app.research_option_b_history_v2 import review, xcals

@pytest.fixture
def args(chain, result):
    c, cp, b, bp, r, rp = chain
    m = result['manifest']
    day = m['evaluation_sessions'][0]
    ex = xcals.get_calendar('XNYS')
    rows = [dict(session=d, available_at=ex.session_close(d).isoformat(), holdout=False, independent=True)
            for d in (m['warmup_sessions'] + [day])[1:]]
    return dict(day=day, decision=ex.session_close(day).isoformat(), rows=rows,
                result=result, expected_pin=result['binding_fingerprint'], candidate=c,
                candidate_pin=cp, binding=b, binding_pin=bp, consumers=r, consumers_pin=rp,
                root=ROOT, purpose='INDICATOR_INITIALIZATION', fixture_mode=True)

def test_valid(args):
    report = review(**args)['report']
    assert report['session'] == args['day']
    assert report['independent_evidence_verified'] is False
    assert report['capture_integrated'] is False
    assert report['operational_authorization'] is False

@pytest.mark.parametrize('field,value', [('holdout', True), ('independent', False), ('session', '2026-11-02'), ('available_at', '2099-01-01T00:00:00+00:00')])
def test_bad_declaration(args, field, value):
    args['rows'][0][field] = value
    with pytest.raises(ValueError):
        review(**args)

def test_old_calendar(args):
    args['day'] = '2027-01-14'
    with pytest.raises(ValueError):
        review(**args)

def test_wrong_pin(args):
    args['expected_pin'] = '0'*64
    with pytest.raises(ValueError):
        review(**args)

def test_gate(args):
    args['fixture_mode'] = False
    with pytest.raises(PermissionError):
        review(**args)
