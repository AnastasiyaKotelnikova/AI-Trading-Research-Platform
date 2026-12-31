from pathlib import Path
import pytest
from app.research_independent_calendar_v1 import build_candidate, fingerprint
from app.research_independent_calendar_binding_v1 import build_binding, verify_binding, PARENT_PINS

ROOT = Path(__file__).resolve().parents[1]

@pytest.fixture(scope='module')
def candidate():
    return build_candidate(start='2027-01-04', end='2029-11-29', o8_start='2028-01-04', fixture_mode=True)


def test_binding(candidate):
    anchor = fingerprint(candidate)
    b = build_binding(candidate, anchor, root=ROOT, fixture_mode=True)
    assert b['o7_expected_final'] < b['o8_candidate_start']
    assert b['contained_labels'] == {'120':115,'240':235,'480':475}
    assert not any(b[k] for k in ('o7_completion_verified','shared_warmup_qualified','operational_authorization','option_b_execution_integrated','o8_execution_integrated'))
    assert verify_binding(b, fingerprint(b), candidate, anchor, root=ROOT, fixture_mode=True) == fingerprint(b)


def test_fixture_gate(candidate):
    with pytest.raises(PermissionError):
        build_binding(candidate, fingerprint(candidate), root=ROOT)


def test_parent_drift(candidate, tmp_path):
    for name in PARENT_PINS:
        p = tmp_path/name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes((ROOT/name).read_bytes())
    p = tmp_path/next(iter(PARENT_PINS))
    p.write_bytes(p.read_bytes()+b' ')
    with pytest.raises(ValueError, match='Parent drift'):
        build_binding(candidate, fingerprint(candidate), root=tmp_path, fixture_mode=True)


def test_rehashed_forgery(candidate):
    anchor = fingerprint(candidate)
    b = build_binding(candidate, anchor, root=ROOT, fixture_mode=True)
    b['o7_completion_verified'] = True
    with pytest.raises(ValueError, match='reconstruction'):
        verify_binding(b, fingerprint(b), candidate, anchor, root=ROOT, fixture_mode=True)
