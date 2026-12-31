import pytest
from app.research_independent_calendar_v1 import build_candidate, validate_candidate, fingerprint

ARGS = dict(start='2027-01-04', end='2029-11-29', o8_start='2028-01-04')


def test_requires_fixture():
    with pytest.raises(PermissionError):
        build_candidate(**ARGS)


def test_candidate():
    c = build_candidate(**ARGS, fixture_mode=True)
    assert len(c['o7_warmup']) == 50
    assert len(c['o7_evaluation']) == 120
    assert len(c['o8_warmup']) == 252
    assert len(c['o8_evaluation']) == 480
    assert not set(c['o7_evaluation']) & set(c['o8_evaluation'])
    assert c['o8_contained_label_counts'] == {'120':115,'240':235,'480':475}
    assert not c['shared_warmup_qualified']
    assert not c['operational_authorization']
    assert validate_candidate(c, fingerprint(c), fixture_mode=True)['synthetic_calendar_valid']


def test_tamper():
    c = build_candidate(**ARGS, fixture_mode=True)
    anchor = fingerprint(c)
    c['operational_authorization'] = True
    with pytest.raises(ValueError):
        validate_candidate(c, anchor, fixture_mode=True)
    with pytest.raises(ValueError):
        validate_candidate(c, fingerprint(c), fixture_mode=True)


def test_wrong_end():
    with pytest.raises(ValueError):
        build_candidate(**{**ARGS,'end':'2029-11-28'}, fixture_mode=True)
