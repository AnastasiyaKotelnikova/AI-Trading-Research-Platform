"""Offline consumer calendar adapters. No execution or eligibility approval."""
from app.research_independent_calendar_v1 import fingerprint
from app.research_independent_calendar_binding_v1 import verify_binding


def build_consumers(candidate, candidate_pin, binding, binding_pin, *, root, fixture_mode=False):
    if fixture_mode is not True:
        raise PermissionError('Synthetic fixtures only')
    verify_binding(binding, binding_pin, candidate, candidate_pin, root=root, fixture_mode=True)
    from app.research_fixed_evaluation import build_fixed_evaluation_calendar, verify_fixed_evaluation_calendar
    from app.research_champion_policy_v3 import calendar_binding_v3, fp
    o7 = build_fixed_evaluation_calendar(candidate['o7_evaluation'][0], fixture_mode=True)
    sessions = list(verify_fixed_evaluation_calendar(o7, o7['calendar_fingerprint'], fixture_mode=True))
    if sessions != candidate['o7_evaluation'] or o7['warmup_sessions'] != candidate['o7_warmup']:
        raise ValueError('O7 consumer calendar mismatch')
    schedule = list(candidate['o8_evaluation'])
    evidence = dict(exchange=candidate['exchange'], package_version=candidate['package_version'], rows=[dict(r) for r in candidate['rows'] if r['session'] in set(schedule)])
    o8 = calendar_binding_v3(schedule=schedule, expected_schedule=fp(schedule), calendar_evidence=evidence, expected_calendar=fp(evidence), fixture_mode=True)
    return dict(scope='SYNTHETIC_CONSUMER_CALENDAR_ONLY', candidate=candidate_pin, binding=binding_pin,
                option_b_candidate_calendar=o7, o8_calendar_binding=o8,
                o7_expected_final=sessions[-1], o8_candidate_start=schedule[0],
                o8_checkpoints=dict(candidate['o8_checkpoints']), contained_labels=dict(binding['contained_labels']),
                shared_warmup=list(binding['shared_warmup']), o7_completion_verified=False,
                shared_warmup_qualified=False, independent_exchange_verified=False,
                option_b_execution_integrated=False, o8_execution_integrated=False,
                operational_authorization=False, observation_clock_started=False, trading_authorized=False)


def verify_consumers(report, report_pin, candidate, candidate_pin, binding, binding_pin, *, root, fixture_mode=False):
    if fixture_mode is not True:
        raise PermissionError('Synthetic fixtures only')
    if fingerprint(report) != report_pin:
        raise ValueError('Consumer fingerprint mismatch')
    if report != build_consumers(candidate, candidate_pin, binding, binding_pin, root=root, fixture_mode=True):
        raise ValueError('Consumer reconstruction mismatch')
    return report_pin
