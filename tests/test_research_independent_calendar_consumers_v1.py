from pathlib import Path
import pytest
from app.research_independent_calendar_v1 import build_candidate, fingerprint
from app.research_independent_calendar_binding_v1 import build_binding
from app.research_independent_calendar_consumers_v1 import build_consumers, verify_consumers

ROOT = Path(__file__).resolve().parents[1]

@pytest.fixture(scope='module')
def material():
    c = build_candidate(start='2027-01-04', end='2029-11-29', o8_start='2028-01-04', fixture_mode=True)
    p = fingerprint(c)
    b = build_binding(c, p, root=ROOT, fixture_mode=True)
    return c, p, b, fingerprint(b)


def test_native_calendar_consumers(material):
    r = build_consumers(*material, root=ROOT, fixture_mode=True)
    assert r['option_b_candidate_calendar']['sessions'] == material[0]['o7_evaluation']
    assert r['o8_calendar_binding']['sessions'] == 480
    assert r['o8_calendar_binding']['checkpoints'] == [120,240,480]
    assert r['o7_expected_final'] < r['o8_candidate_start']
    assert r['contained_labels'] == {'120':115,'240':235,'480':475}
    assert verify_consumers(r, fingerprint(r), *material, root=ROOT, fixture_mode=True) == fingerprint(r)


def test_fixture_gate(material):
    with pytest.raises(PermissionError):
        build_consumers(*material, root=ROOT)


@pytest.mark.parametrize('flag', ['o7_completion_verified','shared_warmup_qualified','operational_authorization','option_b_execution_integrated','o8_execution_integrated'])
def test_forged_consumer(material, flag):
    r = build_consumers(*material, root=ROOT, fixture_mode=True)
    assert r[flag] is False
    r[flag] = True
    with pytest.raises(ValueError, match='reconstruction'):
        verify_consumers(r, fingerprint(r), *material, root=ROOT, fixture_mode=True)
