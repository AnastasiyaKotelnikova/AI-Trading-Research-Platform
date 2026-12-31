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

from app.research_option_b_fidelity_v2 import run_option_b_portfolio, FEE, SCENARIOS
from app.research_fixed_evaluation import ACTION_STATUS, PRICE_BASIS, xcals
from app.research_portfolio_scheduler import Candidate
from app.research_trade_execution import Bar
from decimal import Decimal

@pytest.fixture
def args(chain, result):
    c, cp, b, bp, r, rp = chain
    m = result['manifest']
    sessions = m['evaluation_sessions']
    day = sessions[-3]
    ex = xcals.get_calendar('XNYS')
    i = sessions.index(day)
    rows = [dict(session=d, available_at=ex.session_close(d).isoformat(), holdout=False, independent=True)
            for d in (m['warmup_sessions'] + sessions)[i+1:i+51]]
    return dict(binding_result=result, candidate=c, candidate_pin=cp, binding=b, binding_pin=bp,
                consumers=r, consumers_pin=rp, root=ROOT,
                historical_declarations={day: dict(decision=ex.session_close(day).isoformat(), rows=rows)},
                expected_binding_fingerprint=result['binding_fingerprint'], expected_calendar_fingerprint=m['calendar'],
                expected_fee_configuration_fingerprint=FEE, candidates=[Candidate('A', day, 1)],
                bars={('A', d): Bar(d,100,100,100,100) for d in sessions}, captured_sessions=sessions,
                missing_reasons={}, candidate_sectors={'A':'Technology'}, approved_candidates={('A',day):True},
                corporate_action_status=ACTION_STATUS, price_basis=PRICE_BASIS, fixture_mode=True)

@pytest.mark.parametrize('bps,notional', [(5,'1299.35'),(10,'1298.70'),(25,'1197.00'),(50,'1094.50')])
def test_execution(args,bps,notional):
    report = run_option_b_portfolio(**args,slippage_bps=bps)
    summary = report['summary']
    engine = report['execution']['engine_result']
    assert summary['session_count'] == 120
    assert summary['completed_trades'] == 1
    assert summary['operational_authorization'] is False
    assert summary['independent_evidence_verified'] is False
    assert len(summary['history_fingerprints']) == 1
    assert not engine['open_positions']
    assert Decimal(str(engine['completed'][0]['exit_executed_notional'])) == Decimal(notional)
    assert Decimal(summary['sell_assessment_usd']) == Decimal('0.04')

@pytest.mark.parametrize('key,value', [('expected_binding_fingerprint','0'*64),('expected_calendar_fingerprint','cabfe197447212432ca067f0d04fbc6f56d5a584861a369996921b9c40bba90d'),('expected_fee_configuration_fingerprint','0'*64),('historical_declarations',{}),('slippage_bps',15),('fixture_mode',False)])
def test_reject(args,key,value):
    args[key] = value
    with pytest.raises((ValueError,PermissionError)):
        run_option_b_portfolio(**args)

def test_history_reject(args):
    next(iter(args['historical_declarations'].values()))['rows'][0]['holdout'] = True
    with pytest.raises(ValueError):
        run_option_b_portfolio(**args)
