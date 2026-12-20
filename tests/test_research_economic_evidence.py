"""O7-E adapter tests. No portfolio execution or operational inputs."""
import pytest

from app import research_configuration_binding as binding
from app import research_bound_economic_assessment as base
from app import research_fidelity_bound_economic_assessment as fidelity
from app.research_bound_execution import EXPECTED_BINDING, EXPECTED_SNAPSHOT
from app.research_economic_evidence import BASE, FIDELITY, assess_reconciled
from app.research_evidence_integration import PROVIDER, capture_missing_research_session
from app.research_prospective_protocol import protocol_fingerprint as fp
from app.research_quarantine_configuration import EXPECTED_AMENDMENT
from tests.test_research_collection_monitor import empty, quarantined, context, acquisition


def plan():
    return binding.load_configuration_records(fixture_mode=True)["O6-D"]["verified_synthetic_calendar"]


def arguments(path, head, fee=None):
    days = plan()["sessions"]
    manifest = dict(head_fingerprint=head, snapshot_fingerprint=EXPECTED_SNAPSHOT,
                    binding_fingerprint=EXPECTED_BINDING, calendar_fingerprint=binding.EXPECTED_CALENDAR,
                    fixture_input_fingerprint="f" * 64, replay_fingerprint="a" * 64,
                    execution_sessions=days, captured_sessions=days, missing_sessions={})
    if fee:
        manifest["fee_configuration_fingerprint"] = fee
    result = dict(status=FIDELITY if fee else BASE, manifest=manifest,
                  manifest_fingerprint=fp(manifest), capture_coverage={},
                  coverage_requirements_met=True)
    result["result_fingerprint"] = fp(result)
    return dict(capture_path=path, execution_result=result,
                expected_result_fingerprint=result["result_fingerprint"],
                expected_fixture_input_fingerprint="f" * 64, expected_head_fingerprint=head,
                expected_amendment_fingerprint=EXPECTED_AMENDMENT,
                expected_fee_configuration_fingerprint=fee, fixture_mode=True)


def test_actual_partial_store_rejected(empty):
    head = capture_missing_research_session(
        path=empty["path"], session="2027-01-04", captured_at="2027-01-04T22:00:00+00:00",
        missing_reason="SYNTHETIC_MISSING_DATA", expected_snapshot_fingerprint=EXPECTED_SNAPSHOT,
        expected_head_fingerprint=None, fixture_mode=True)["head_fingerprint"]
    before = empty["path"].read_bytes()
    with pytest.raises(ValueError, match="Incomplete O5-D"):
        assess_reconciled(**arguments(empty["path"], head))
    assert empty["path"].read_bytes() == before


def test_actual_quarantine_store_rejected(quarantined):
    with pytest.raises(ValueError, match="Unexpected capture provenance"):
        assess_reconciled(**arguments(quarantined["path"], quarantined["expected_head_fingerprint"]))


def test_fixture_guard():
    opts = arguments(None, "b" * 64)
    opts["fixture_mode"] = False
    with pytest.raises(PermissionError):
        assess_reconciled(**opts)


def test_modified_result_before_replay():
    opts = arguments(None, "b" * 64)
    opts["execution_result"]["coverage_requirements_met"] = False
    with pytest.raises(ValueError, match="result anchor"):
        assess_reconciled(**opts)


@pytest.fixture
def synthetic_replay(monkeypatch):
    rows = [{"payload": dict(session=day, status="CAPTURED", provider_provenance=PROVIDER,
                             corporate_action_status="FIXTURE_NO_ACTIONS_DECLARED")}
            for day in plan()["sessions"]]
    replay = dict(records=rows, replay_fingerprint="a" * 64)
    monkeypatch.setattr(binding, "replay_bound_evidence", lambda **kw: dict(
        complete_session_inventory=True, replay=replay))
    return replay


@pytest.mark.parametrize("fee,selected,mode", [(None, base, "BASE"), ("e"*64, fidelity, "FIDELITY")])
def test_adapter_dispatch_only(synthetic_replay, monkeypatch, fee, selected, mode):
    opts = arguments(None, "b" * 64, fee)
    calls = []

    def stub(**kw):
        calls.append(kw)
        assert kw.get("expected_fee_configuration_fingerprint") == fee
        return dict(source_execution_fingerprint=kw["expected_result_fingerprint"],
                    source_manifest_fingerprint=kw["execution_result"]["manifest_fingerprint"],
                    capture_coverage={}, economic_decision="NOT_EVALUABLE_OPERATIONALLY",
                    economic_assessment_complete=False)
    monkeypatch.setattr(selected, "assess_bound_execution", stub)
    result = assess_reconciled(**opts)
    assert len(calls) == 1
    r = result["report"]
    assert r["mode"] == mode and fp(r) == result["report_fingerprint"]
    assert r["quality"]["both_raw_thresholds_met"] is True
    assert r["quality"]["full_window"]["valid_economic_sessions"] == 0
    assert r["quarantine_applied_at_capture_certified"] is False
    assert r["observation_clock_started"] is False and r["operational_authorization"] is False


def test_replay_disagreement_before_assessment(synthetic_replay):
    synthetic_replay["replay_fingerprint"] = "d" * 64
    with pytest.raises(ValueError, match="Replay mismatch: replay_fingerprint"):
        assess_reconciled(**arguments(None, "b" * 64))


def test_mixed_provenance(synthetic_replay):
    synthetic_replay["records"][-1]["payload"]["provider_provenance"] = "OTHER"
    with pytest.raises(ValueError, match="homogeneous"):
        assess_reconciled(**arguments(None, "b" * 64))


def test_unresolved_actions(synthetic_replay):
    synthetic_replay["records"][59]["payload"]["corporate_action_status"] = "UNKNOWN"
    with pytest.raises(ValueError, match="Unresolved corporate-action"):
        assess_reconciled(**arguments(None, "b" * 64))
