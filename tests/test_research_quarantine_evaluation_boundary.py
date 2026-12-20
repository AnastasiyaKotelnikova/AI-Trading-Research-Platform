"""Direct quarantine evaluation boundary acceptance."""

import pytest

from tests.test_research_quarantine_capture import (
    context,
    capture,
    store,
    acquisition,
)

from app.research_prospective_workflow import prepare_prospective_evaluation


def test_direct_evaluation_rejects_quarantine(context):
    head = capture(context)["head_fingerprint"]
    evidence = store(context, head)

    with pytest.raises(
        PermissionError,
        match="Quarantined evidence cannot enter economic evaluation",
    ):
        prepare_prospective_evaluation(
            snapshot=evidence["snapshot"],
            records=evidence["records"],
            expected_snapshot_fingerprint=
                context["expected_snapshot_fingerprint"],
            expected_head_fingerprint=head,
            fixture_mode=True,
        )


def test_rejection_preserves_evidence(context):
    head = capture(context)["head_fingerprint"]
    before = store(context, head)

    with pytest.raises(PermissionError):
        prepare_prospective_evaluation(
            snapshot=before["snapshot"],
            records=before["records"],
            expected_snapshot_fingerprint=
                context["expected_snapshot_fingerprint"],
            expected_head_fingerprint=head,
            fixture_mode=True,
        )

    assert store(context, head) == before


def test_quarantine_not_counted_as_economic_observation(context):
    head = capture(context)["head_fingerprint"]
    evidence = store(context, head)

    result = None

    with pytest.raises(PermissionError):
        result = prepare_prospective_evaluation(
            snapshot=evidence["snapshot"],
            records=evidence["records"],
            expected_snapshot_fingerprint=
                context["expected_snapshot_fingerprint"],
            expected_head_fingerprint=head,
            fixture_mode=True,
        )

    assert result is None
