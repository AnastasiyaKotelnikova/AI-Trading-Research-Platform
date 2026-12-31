"""Synthetic V2 evidence replay binding; no execution or operational approval."""
from app.research_option_b_binding_v2 import verify
from app.research_evidence_integration import replay_research_evidence
from app.research_bound_execution import _coverage_inputs
from app.research_prospective_protocol import protocol_fingerprint


def _anchor(value):
    if type(value) is not str or len(value) != 64 or any(c not in '0123456789abcdef' for c in value):
        raise ValueError('External fingerprint required')


def bind_evidence(*, result, expected_pin, candidate, candidate_pin, binding,
                  binding_pin, consumers, consumers_pin, root, capture_path,
                  expected_snapshot_fingerprint, expected_head_fingerprint,
                  fixture_mode=False):
    if fixture_mode is not True:
        raise PermissionError('Synthetic fixtures only')
    for pin in (expected_pin, expected_snapshot_fingerprint, expected_head_fingerprint):
        _anchor(pin)
    verify(result, expected_pin, candidate, candidate_pin, binding, binding_pin,
           consumers, consumers_pin, root=root, fixture_mode=True)
    m = result['manifest']
    if m['snapshot'] != expected_snapshot_fingerprint:
        raise ValueError('Snapshot anchor mismatch')
    replay = replay_research_evidence(path=capture_path,
        expected_snapshot_fingerprint=expected_snapshot_fingerprint,
        expected_head_fingerprint=expected_head_fingerprint, fixture_mode=True)
    if (replay['snapshot'] != result['snapshot']
            or replay['supplied_head_anchor_checked'] is not True
            or replay['supplied_snapshot_anchor_checked'] is not True
            or replay['replay_manifest']['head_fingerprint'] != expected_head_fingerprint
            or protocol_fingerprint(replay['replay_manifest']) != replay['replay_fingerprint']):
        raise ValueError('Evidence replay mismatch')
    captured, missing = _coverage_inputs(replay['records'], tuple(m['evaluation_sessions']))
    if not captured or set(replay['signal_requests']) != set(captured):
        raise ValueError('Captured request inventory mismatch')
    manifest = dict(version='Q2_OPTION_B_EVIDENCE_V2', binding=expected_pin,
        calendar=m['calendar'], snapshot=expected_snapshot_fingerprint,
        head=expected_head_fingerprint, replay=replay['replay_fingerprint'],
        captured=list(captured), missing=missing, synthetic_only=True,
        historical_eligibility_verified=False, execution_integrated=False,
        operational_authorization=False, observation_clock_started=False,
        trading_authorized=False)
    return dict(manifest=manifest, evidence_fingerprint=protocol_fingerprint(manifest), replay=replay)
