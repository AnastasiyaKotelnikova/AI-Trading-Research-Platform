"""Q2-D2A: synthetic Option B calendar binding, not execution approval."""
from copy import deepcopy
from pathlib import Path
from app.research_independent_calendar_v1 import fingerprint
from app.research_independent_calendar_consumers_v1 import verify_consumers
from app.research_configuration_binding import build_configuration_binding, ROOT
from app.research_prospective_evidence import create_protocol_snapshot, verify_protocol_snapshot

FLAGS = ('operational_authorization', 'collection_authorized', 'observation_clock_started',
         'training_authorized', 'promotion_authorized', 'execution_authorized',
         'paper_trading_authorized', 'live_trading_authorized', 'operational_data_contract_verified',
         'independent_exchange_verified', 'shared_warmup_qualified', 'option_b_execution_integrated')


def build(candidate, candidate_pin, binding, binding_pin, consumers, consumers_pin, *, root, fixture_mode=False):
    if fixture_mode is not True:
        raise PermissionError('Synthetic fixtures only')
    if Path(root).resolve() != ROOT.resolve():
        raise ValueError('Configuration root mismatch')
    verify_consumers(consumers, consumers_pin, candidate, candidate_pin, binding, binding_pin, root=root, fixture_mode=True)
    parent = build_configuration_binding(fixture_mode=True)
    calendar = consumers['option_b_candidate_calendar']
    protocol = deepcopy(parent['snapshot']['payload']['protocol'])
    protocol['experiment_id'] = 'Q2_OPTION_B_SYNTHETIC_V2_' + candidate_pin
    protocol['evaluation'].update(start=candidate['o7_evaluation'][0], end=candidate['o7_evaluation'][-1])
    snapshot = create_protocol_snapshot(protocol, snapshot_at='2026-12-24T18:00:00+00:00', fixture_mode=True)
    verify_protocol_snapshot(snapshot, expected_snapshot_fingerprint=snapshot['snapshot_fingerprint'], fixture_mode=True)
    sessions = list(snapshot['payload']['evaluation_sessions'])
    if sessions != candidate['o7_evaluation'] or len(sessions) != 120:
        raise ValueError('Snapshot calendar mismatch')
    manifest = dict(version='Q2_OPTION_B_SYNTHETIC_BINDING_V2', synthetic_only=True,
                    parent_binding=parent['binding_fingerprint'], candidate=candidate_pin,
                    calendar_binding=binding_pin, consumers=consumers_pin,
                    calendar=calendar['calendar_fingerprint'], snapshot=snapshot['snapshot_fingerprint'],
                    protocol=snapshot['payload']['protocol_fingerprint'], evaluation_sessions=sessions,
                    warmup_sessions=list(candidate['o7_warmup']))
    for key in ('cost_scenarios', 'random_seeds', 'uncertainty_requirements'):
        manifest[key] = deepcopy(parent['manifest'][key])
    manifest.update({key: False for key in FLAGS})
    return dict(manifest=manifest, snapshot=snapshot, binding_fingerprint=fingerprint(manifest))


def verify(result, expected_pin, candidate, candidate_pin, binding, binding_pin, consumers, consumers_pin, *, root, fixture_mode=False):
    if fixture_mode is not True:
        raise PermissionError('Synthetic fixtures only')
    if result['binding_fingerprint'] != expected_pin or fingerprint(result['manifest']) != expected_pin:
        raise ValueError('Option B V2 fingerprint mismatch')
    if result != build(candidate, candidate_pin, binding, binding_pin, consumers, consumers_pin, root=root, fixture_mode=True):
        raise ValueError('Option B V2 reconstruction mismatch')
    return expected_pin
