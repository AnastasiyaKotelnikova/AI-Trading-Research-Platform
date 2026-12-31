from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace as NS
import pytest
from app import research_option_b_security_history_v2 as mod

@pytest.fixture
def args(monkeypatch):
    day = date(2027, 3, 17)
    obs = [NS(session=day-timedelta(days=49-i), security_id='A', raw_close=10,
              available_at=datetime(2027,3,17,22,tzinfo=timezone.utc)) for i in range(50)]
    d = day.isoformat()
    labels = {d:{'A':{o.session.isoformat():dict(independent=True,holdout=False) for o in obs}}}
    req = dict(signal_session=day, securities=[NS(security_id='A',ticker='AAA')],
               observations_by_security={'A':obs}, decision_at=obs[0].available_at)
    monkeypatch.setattr(mod,'review',lambda *a,**k: {'history_fingerprint':'fixture'})
    return dict(replay=dict(records=[dict(payload=dict(session=d,status='CAPTURED'))],signal_requests={d:req}),
                labels=labels,expected=mod.protocol_fingerprint(labels),bars={},result={},expected_pin='1'*64,
                candidate={},candidate_pin='',binding={},binding_pin='',consumers={},consumers_pin='',root=None,fixture_mode=True)

def test_valid(args, monkeypatch):
    calls = []

    def checked_review(*a, **k):
        for key in (
            'result', 'expected_pin', 'candidate',
            'candidate_pin', 'binding', 'binding_pin',
            'consumers', 'consumers_pin', 'root'
        ):
            assert k[key] == args[key]
        assert k['fixture_mode'] is True
        assert k['purpose'] == 'INDICATOR_INITIALIZATION'
        assert len(a[2]) == 50
        calls.append(a[0])
        return {'history_fingerprint': 'fixture'}

    monkeypatch.setattr(mod, 'review', checked_review)
    output = mod.review_security_history(**args)
    manifest = output['manifest']
    day = next(iter(args['labels']))

    assert calls == [day]
    assert manifest['reports'][day]['A'] == {
        'history_fingerprint': 'fixture'
    }
    assert manifest['operational_authorization'] is False
    assert manifest['actual_historical_eligibility_verified'] is False
    assert manifest['trading_authorized'] is False
    assert output['history_fingerprint'] == (
        mod.protocol_fingerprint(manifest)
    )

@pytest.mark.parametrize('case',['anchor','inventory','identity','count','price','duplicate','gate'])
def test_reject(args,case):
    day=next(iter(args['labels']))
    req=args['replay']['signal_requests'][day]
    obs=req['observations_by_security']['A']
    if case=='anchor': args['expected']='0'*64
    if case=='inventory': args['replay']['signal_requests']={}
    if case=='identity': obs[0].security_id='B'
    if case=='count': obs.pop()
    if case=='price': args['bars'][('AAA',obs[0].session.isoformat())]=NS(close=11)
    if case=='duplicate': args['replay']['records']*=2
    if case=='gate': args['fixture_mode']=False
    with pytest.raises(PermissionError if case=='gate' else ValueError):
        mod.review_security_history(**args)
