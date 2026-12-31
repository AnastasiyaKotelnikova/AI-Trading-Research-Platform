"""Cross-component synthetic calendar checks; no execution or data collection."""
from copy import deepcopy
from pathlib import Path
import pytest
from app.research_independent_calendar_v1 import build_candidate, fingerprint
from app.research_independent_calendar_binding_v1 import build_binding
from app.research_independent_calendar_consumers_v1 import build_consumers, verify_consumers
from app.research_champion_policy_v3 import fp

ROOT = Path(__file__).resolve().parents[1]

@pytest.fixture(scope='module')
def chain():
    c = build_candidate(start='2027-01-04', end='2029-11-29', o8_start='2028-01-04', fixture_mode=True)
    cp = fingerprint(c)
    b = build_binding(c, cp, root=ROOT, fixture_mode=True)
    bp = fingerprint(b)
    r = build_consumers(c, cp, b, bp, root=ROOT, fixture_mode=True)
    return c, cp, b, bp, r


def test_cross_layer_schedule_anchors(chain):
    c, cp, b, bp, r = chain
    assert b['candidate'] == r['candidate'] == cp
    assert r['binding'] == bp
    assert r['o8_calendar_binding']['schedule'] == fp(c['o8_evaluation'])
    evidence = dict(exchange=c['exchange'], package_version=c['package_version'], rows=[row for row in c['rows'] if row['session'] in set(c['o8_evaluation'])])
    assert r['o8_calendar_binding']['calendar_evidence'] == fp(evidence)


def test_independent_windows_and_shared_inventory(chain):
    c, _, b, _, r = chain
    w7, e7, w8, e8 = (c[k] for k in ('o7_warmup','o7_evaluation','o8_warmup','o8_evaluation'))
    assert list(map(len, (w7,e7,w8,e8))) == [50,120,252,480]
    assert w7[-1] < e7[0] <= e7[-1] < e8[0]
    assert w8[-1] < e8[0]
    assert not set(e7) & set(e8)
    assert c['shared_warmup'] == b['shared_warmup'] == r['shared_warmup'] == sorted(set(w8) & set(w7+e7))
    assert all(x['shared_warmup_qualified'] is False for x in (c,b,r))


def test_checkpoint_label_arithmetic(chain):
    c, _, b, _, r = chain
    assert c['o7_interim'] == c['o7_evaluation'][59]
    for n in (120,240,480):
        window = c['o8_evaluation'][:n]
        endpoints = [(window[i],window[i+5]) for i in range(n-5)]
        assert endpoints[-1][1] == window[-1]
        assert len(endpoints) == c['o8_contained_label_counts'][str(n)] == b['contained_labels'][str(n)] == r['contained_labels'][str(n)]
        assert c['o8_checkpoints'][str(n)] == b['o8_checkpoints'][str(n)] == r['o8_checkpoints'][str(n)] == window[-1]


def test_rehashed_nested_schedule_substitution(chain):
    c, cp, b, bp, r = chain
    altered = deepcopy(r)
    altered['o8_calendar_binding']['schedule'] = '0'*64
    with pytest.raises(ValueError, match='reconstruction'):
        verify_consumers(altered, fingerprint(altered), c, cp, b, bp, root=ROOT, fixture_mode=True)


def test_cross_layer_candidate_substitution(chain):
    c, cp, b, bp, r = chain
    altered = deepcopy(c)
    altered['o7_interim'] = c['o7_evaluation'][60]
    with pytest.raises(ValueError, match='reconstruction'):
        build_consumers(altered, fingerprint(altered), b, bp, root=ROOT, fixture_mode=True)


def test_all_layers_remain_closed(chain):
    c, _, b, _, r = chain
    for layer in (c,b,r):
        for flag in ('o7_completion_verified','shared_warmup_qualified','independent_exchange_verified','operational_authorization','observation_clock_started','trading_authorized'):
            assert layer[flag] is False
    for layer in (b,r):
        assert layer['option_b_execution_integrated'] is False
        assert layer['o8_execution_integrated'] is False
