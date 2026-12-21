import json
from pathlib import Path

import pytest

from app import research_timestamp_binding as binding
from app import research_prospective_capture_workflow as workflow
from tests import test_research_prospective_capture_workflow as native_tests


@pytest.fixture
def native():
    fixture = native_tests.CaptureWorkflowAcceptance()
    try:
        fixture.setUp()
        captured = fixture.capture()
        yield fixture.replay_arguments(
            captured["head_fingerprint"]
        )
    finally:
        fixture.doCleanups()


def test_native_assurance_wrong_binding_rejected(native):
    replay = workflow.replay_capture_workflow(**native)
    assert replay["signal_replay_verified"] is True
    assert replay["replayed_session_count"] == 1

    manifest = binding.prepare_binding(**native)
    assert isinstance(manifest, bytes)

    actual = binding.protocol_fingerprint(
        json.loads(manifest)
    )
    wrong = "0" * 64
    assert actual != wrong

    policy = json.loads(Path(
        "docs/O7_A_EVIDENCE_ASSURANCE_V1.json"
    ).read_text(encoding="utf-8"))

    checks = dict.fromkeys(
        policy["common_requirements"], True
    )
    checks.update(dict.fromkeys(
        policy["level_2_additional_requirements"], False
    ))

    declarations = dict(
        scope="SYNTHETIC_ASSURANCE_DECLARATIONS_ONLY",
        requested_level="LEVEL_1",
        binding_sha256=wrong,
        policy_fingerprint=binding.ASSURANCE_POLICY_V1_FINGERPRINT,
        checks=checks,
    )

    args = dict(
        parent_policy=json.loads(Path(
            "docs/O7_FREETSA_TRUST_POLICY_V1.json"
        ).read_text(encoding="utf-8")),
        amendment=json.loads(Path(
            "docs/O7_FREETSA_TRUST_POLICY_V2.json"
        ).read_text(encoding="utf-8")),
        expected_binding_sha256=wrong,
        qualified_freetsa_proof=None,
        requested_level="LEVEL_1",
        declarations=declarations,
        expected_declarations=binding.protocol_fingerprint(
            declarations
        ),
    )

    with pytest.raises(
        ValueError, match="Binding fingerprint mismatch"
    ):
        workflow.replay_capture_with_assurance_v1(
            **native, assurance_inputs=args
        )
