"""Synthetic historical declaration validation for a verified V2 binding."""
from datetime import datetime
from app.research_option_b_binding_v2 import verify
from app.research_independent_calendar_v1 import fingerprint
from app.research_fixed_evaluation import xcals


def review(day, decision, rows, *, result, expected_pin, candidate, candidate_pin,
           binding, binding_pin, consumers, consumers_pin, root, purpose,
           fixture_mode=False):
    if fixture_mode is not True or purpose != 'INDICATOR_INITIALIZATION':
        raise PermissionError('Synthetic indicator initialization only')
    verify(result, expected_pin, candidate, candidate_pin, binding, binding_pin,
           consumers, consumers_pin, root=root, fixture_mode=True)
    m = result['manifest']
    sessions = m['evaluation_sessions']
    if day not in sessions:
        raise ValueError('Session outside V2 calendar')
    i = sessions.index(day)
    window = (m['warmup_sessions'] + sessions)[i+1:i+51]
    if len(window) != 50 or window[-1] != day or type(rows) is not list or len(rows) != 50:
        raise ValueError('Require exact 50-session window')
    ex = xcals.get_calendar('XNYS')
    def stamp(value):
        if type(value) is not str:
            raise ValueError('Timestamp required')
        t = datetime.fromisoformat(value)
        if t.utcoffset() is None:
            raise ValueError('Time zone required')
        return t
    at = stamp(decision)
    if not ex.session_close(day).to_pydatetime() <= at < ex.session_open(ex.next_session(day)).to_pydatetime():
        raise ValueError('Outside decision window')
    for d, r in zip(window, rows):
        if type(r) is not dict or set(r) != {'session', 'available_at', 'holdout', 'independent'}:
            raise ValueError('Expected synthetic metadata only')
        if r['session'] != d or r['holdout'] is not False or r['independent'] is not True:
            raise ValueError('Ineligible declaration')
        if '2026-11-02' <= d <= '2026-11-12':
            raise ValueError('Protected historical window')
        if not ex.session_close(d).to_pydatetime() <= stamp(r['available_at']) <= at:
            raise ValueError('Invalid availability')
    report = dict(binding=expected_pin, calendar=m['calendar'], snapshot=m['snapshot'],
                  session=day, decision=decision, declarations=rows, purpose=purpose,
                  synthetic_only=True, independent_evidence_verified=False,
                  shared_warmup_qualified=False, access_authorized=False,
                  capture_integrated=False, operational_authorization=False)
    return dict(report=report, history_fingerprint=fingerprint(report))
