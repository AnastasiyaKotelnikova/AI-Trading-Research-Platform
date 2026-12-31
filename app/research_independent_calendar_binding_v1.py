"""Synthetic dependency envelope; not an execution adapter or approval."""
import hashlib
from pathlib import Path
from app.research_independent_calendar_v1 import fingerprint, validate_candidate

PARENT_PINS = {'docs/O6_D_OPTION_B_V1.json': 'f44d2fc1b7081939078443225fed6f86abd476a1982f1b3684d7901550981f5c', 'docs/O6_STRATEGY_PORTFOLIO_CONFIGURATION.json': 'eeb0ab985b1c31f84d7d32b0f106a8a9aa74a21033143a8861c52289977dc7a9', 'docs/O8_D_VALIDATION_POLICY_V3.json': '9e318d2e93c44744254968b39103ef60959eb9011f0e78bb022d838ce2eb1ad8', 'app/research_option_b_binding.py': '2bc5862df7e9e8bcfa7d74004a96000f007aefaa0a41384c3c6ee63add7ec677', 'app/research_champion_design.py': 'a345c6582ecebd93e2d20ce95580b79c0ca82bcfd73da4fa956fdfd7b5608110', 'app/research_champion_policy_v3.py': '1493d942243038ef7d116e82e7a5f303c93b559d3dc098dfcd2b2a3c66bddfdb'}


def build_binding(candidate, expected_candidate, *, root, fixture_mode=False):
    if fixture_mode is not True:
        raise PermissionError('Synthetic fixtures only')
    validate_candidate(candidate, expected_candidate, fixture_mode=True)
    for name, expected in PARENT_PINS.items():
        actual = hashlib.sha256((Path(root)/name).read_bytes().replace(b'\r\n', b'\n')).hexdigest()
        if actual != expected:
            raise ValueError('Parent drift: '+name)
    o7 = candidate['o7_evaluation']
    o8 = candidate['o8_evaluation']
    return dict(version='Q2_CALENDAR_BINDING_V1', candidate=expected_candidate,
                parents=dict(PARENT_PINS), o7_expected_final=o7[-1],
                o8_candidate_start=o8[0], o8_checkpoints=dict(candidate['o8_checkpoints']),
                label_horizon=5, contained_labels={str(n):n-5 for n in (120,240,480)},
                shared_warmup=list(candidate['shared_warmup']),
                o7_completion_verified=False, shared_warmup_qualified=False,
                independent_exchange_verified=False, option_b_execution_integrated=False,
                o8_execution_integrated=False, operational_authorization=False,
                observation_clock_started=False, trading_authorized=False)


def verify_binding(binding, expected_binding, candidate, expected_candidate, *, root, fixture_mode=False):
    if fixture_mode is not True:
        raise PermissionError('Synthetic fixtures only')
    if fingerprint(binding) != expected_binding:
        raise ValueError('Binding fingerprint mismatch')
    if binding != build_binding(candidate, expected_candidate, root=root, fixture_mode=True):
        raise ValueError('Binding reconstruction mismatch')
    return expected_binding
