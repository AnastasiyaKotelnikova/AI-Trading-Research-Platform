"""Offline candidate calendar coordination; never authorizes operations."""
import hashlib
import json
from importlib.metadata import version


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def build_candidate(*, start, end, o8_start, fixture_mode=False):
    if fixture_mode is not True:
        raise PermissionError('Synthetic fixture mode required')
    from app.research_exchange_calendar import get_bounded_exchange_schedule
    rows = list(get_bounded_exchange_schedule(start, end))
    sessions = [r['session'] for r in rows]
    if len(sessions) < 252 or o8_start not in sessions:
        raise ValueError('Insufficient calendar coverage')
    i = sessions.index(o8_start)
    if i < 252 or len(sessions) != i + 480:
        raise ValueError('Require 252 warmup and exactly 480 evaluation sessions')
    o7w, o7e = sessions[:50], sessions[50:170]
    o8w, o8e = sessions[i-252:i], sessions[i:]
    if o8e[0] <= o7e[-1]:
        raise ValueError('Evaluation overlap')
    if any('2026-10-01' <= d <= '2026-10-31' or '2026-11-02' <= d <= '2026-11-12' for d in o7w+o7e+o8w+o8e):
        raise ValueError('Protected period')
    result = {'scope':'SYNTHETIC_CANDIDATE_ONLY', 'exchange':'XNYS', 'package_version':version('exchange_calendars'), 'rows':rows, 'o7_warmup':o7w, 'o7_evaluation':o7e, 'o7_interim':o7e[59], 'o8_warmup':o8w, 'o8_evaluation':o8e, 'o8_checkpoints':{str(n):o8e[n-1] for n in (120,240,480)}, 'shared_warmup':sorted(set(o8w)&set(o7w+o7e)), 'o8_contained_label_counts':{str(n):n-5 for n in (120,240,480)}, 'shared_warmup_qualified':False, 'independent_exchange_verified':False, 'o7_completion_verified':False, 'operational_authorization':False, 'observation_clock_started':False, 'trading_authorized':False}
    return result


def validate_candidate(candidate, expected_fingerprint, *, fixture_mode=False):
    if fixture_mode is not True:
        raise PermissionError('Synthetic fixture mode required')
    if fingerprint(candidate) != expected_fingerprint:
        raise ValueError('Candidate fingerprint mismatch')
    rows = candidate['rows']
    expected = build_candidate(start=rows[0]['session'], end=rows[-1]['session'], o8_start=candidate['o8_evaluation'][0], fixture_mode=True)
    if candidate != expected:
        raise ValueError('Candidate reconstruction mismatch')
    return {'candidate_fingerprint':expected_fingerprint, 'synthetic_calendar_valid':True, 'operational_authorization':False, 'observation_clock_started':False}
