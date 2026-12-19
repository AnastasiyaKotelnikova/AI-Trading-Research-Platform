"""O6-E synthetic configuration binding acceptance."""

from copy import deepcopy

import pytest

from app.research_configuration_binding import (
    EXPECTED_PRELIMINARY,
    build_configuration_binding,
    load_configuration_records,
    replay_bound_evidence,
    verify_configuration_records,
)

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)

from app.research_prospective_capture import (
    initialize_capture_store,
)

from app.research_evidence_integration import (
    capture_research_session,
    capture_missing_research_session,
)

from tests.test_research_execution_integration import (
    scenario,
)


@pytest.fixture
def records():

    return load_configuration_records(
        fixture_mode=True
    )


@pytest.fixture
def binding():

    return build_configuration_binding(
        fixture_mode=True
    )


def test_configuration_inventory(records):

    assert set(records) == {
        "O6-A", "O6-B", "O6-C", "O6-D"
    }


def test_preliminary_configuration_fingerprint(records):

    result = verify_configuration_records(
        records,
        fixture_mode=True,
    )

    assert result["preliminary_fingerprint"] == (
        EXPECTED_PRELIMINARY
    )


@pytest.mark.parametrize(
    "segment",
    ["O6-A", "O6-B", "O6-C", "O6-D"],
)
def test_configuration_mutation_rejected(records, segment):

    records[segment]["status"] = "ALTERED"

    with pytest.raises(ValueError):

        verify_configuration_records(
            records,
            fixture_mode=True,
        )


def test_rehashed_mutation_rejected(records):

    record = records["O6-B"]

    record["protocol_threshold_values"][
        "minimum_profit_factor"
    ] = 1.0

    record.pop("record_fingerprint")

    record["record_fingerprint"] = (
        protocol_fingerprint(record)
    )

    with pytest.raises(ValueError):

        verify_configuration_records(
            records,
            fixture_mode=True,
        )


def test_missing_configuration_rejected(records):

    del records["O6-C"]

    with pytest.raises(ValueError):

        verify_configuration_records(
            records,
            fixture_mode=True,
        )


def test_original_records_preserved(records):

    original = deepcopy(records)

    verify_configuration_records(
        records,
        fixture_mode=True,
    )

    assert original == records


def test_binding_fixture_mode_required():

    with pytest.raises(PermissionError):

        build_configuration_binding()


def test_binding_reproducibility(binding):

    assert binding == build_configuration_binding(
        fixture_mode=True
    )


def test_binding_fingerprint(binding):

    assert binding["binding_fingerprint"] == (
        protocol_fingerprint(binding["manifest"])
    )


def test_approved_portfolio_values(binding):

    execution = binding["snapshot"][
        "payload"
    ]["protocol"]["execution"]

    assert execution["starting_capital"] == 7000
    assert execution["max_positions"] == 5
    assert execution["max_position_weight"] == 0.20
    assert execution["max_trade_risk_weight"] == 0.01
    assert execution["max_portfolio_risk_weight"] == 0.05
    assert execution["max_total_exposure"] == 0.90
    assert execution["minimum_cash_weight"] == 0.10
    assert execution["max_sector_weight"] == 0.40
    assert execution["holding_sessions"] == 10
    assert execution["target_pct"] == 10
    assert execution["stop_pct"] == 5
    assert execution["leverage"] is False


def test_approved_cost_values(binding):

    execution = binding["snapshot"][
        "payload"
    ]["protocol"]["execution"]

    assert execution["commission_per_order"] == 0
    assert execution["slippage_bps"] == 10

    assert binding["manifest"]["cost_scenarios"] == [
        5, 10, 25, 50
    ]


def test_approved_economic_thresholds(binding):

    thresholds = binding["snapshot"][
        "payload"
    ]["protocol"]["economic_thresholds"]

    assert thresholds["minimum_net_return"] == 0
    assert thresholds["maximum_drawdown"] == 0.15
    assert thresholds["minimum_profit_factor"] == 1.2
    assert thresholds["minimum_trade_count"] == 30
    assert thresholds["maximum_profit_concentration"] == 0.30
    assert thresholds["minimum_data_coverage"] == 0.95


def test_fixed_calendar_binding(binding):

    sessions = binding["snapshot"][
        "payload"
    ]["evaluation_sessions"]

    assert len(sessions) == 120
    assert sessions[0] == "2027-01-04"
    assert sessions[59] == "2027-03-31"
    assert sessions[-1] == "2027-06-25"


def test_random_benchmark_binding(binding):

    benchmarks = binding["snapshot"][
        "payload"
    ]["protocol"]["benchmarks"]

    assert benchmarks["RANDOM_SELECTION"]["seed"] == 42

    assert binding["manifest"]["random_seeds"] == (
        list(range(42, 62))
    )


def test_bootstrap_binding(binding):

    uncertainty = binding["manifest"][
        "uncertainty_requirements"
    ]

    assert uncertainty["replications"] == 10000
    assert uncertainty["primary_block_length"] == 10
    assert uncertainty["random_seed"] == 42
    assert uncertainty["confidence_level"] == 0.95


def test_authorization_restrictions(binding):

    for field in AUTHORIZATION_FIELDS:
        assert binding[field] is False

    assert all(
        value is False
        for value in binding[
            "authorization_gates"
        ].values()
    )

    assert binding["observation_clock_started"] is False
    assert binding["formal_experiment_approved"] is False

    assert binding[
        "independent_anchor_trust_established"
    ] is False

    assert binding[
        "regulatory_fee_schedule_resolved"
    ] is False


def test_wrong_binding_anchor_rejected(binding):

    with pytest.raises(
        ValueError,
        match="Configuration binding fingerprint mismatch",
    ):

        replay_bound_evidence(
            capture_path=None,
            expected_binding_fingerprint="0" * 64,
            expected_snapshot_fingerprint=(
                binding["snapshot"]["snapshot_fingerprint"]
            ),
            expected_head_fingerprint="1" * 64,
            fixture_mode=True,
        )


def test_wrong_snapshot_anchor_rejected(binding):

    with pytest.raises(
        ValueError,
        match="Bound snapshot fingerprint mismatch",
    ):

        replay_bound_evidence(
            capture_path=None,
            expected_binding_fingerprint=(
                binding["binding_fingerprint"]
            ),
            expected_snapshot_fingerprint="0" * 64,
            expected_head_fingerprint="1" * 64,
            fixture_mode=True,
        )


def test_missing_head_rejected(binding):

    with pytest.raises(
        ValueError,
        match="Evidence head anchor required",
    ):

        replay_bound_evidence(
            capture_path=None,
            expected_binding_fingerprint=(
                binding["binding_fingerprint"]
            ),
            expected_snapshot_fingerprint=(
                binding["snapshot"]["snapshot_fingerprint"]
            ),
            expected_head_fingerprint=None,
            fixture_mode=True,
        )


def test_bound_persistent_evidence_replay(
    binding,
    scenario,
    tmp_path,
):

    path = tmp_path / "bound.synthetic.sqlite3"

    snapshot = binding["snapshot"]

    anchor = snapshot["snapshot_fingerprint"]

    initialize_capture_store(
        path=path,
        snapshot=snapshot,
        expected_snapshot_fingerprint=anchor,
        fixture_mode=True,
    )

    arguments, _ = scenario

    request = deepcopy(
        next(iter(
            arguments["signal_requests"].values()
        ))
    )

    stored = capture_research_session(
        path=path,
        request=request,
        corporate_action_status=(
            "FIXTURE_NO_ACTIONS_DECLARED"
        ),
        expected_snapshot_fingerprint=anchor,
        expected_head_fingerprint=None,
        fixture_mode=True,
    )

    result = replay_bound_evidence(
        capture_path=path,
        expected_binding_fingerprint=(
            binding["binding_fingerprint"]
        ),
        expected_snapshot_fingerprint=anchor,
        expected_head_fingerprint=(
            stored["head_fingerprint"]
        ),
        fixture_mode=True,
    )

    assert result["recorded_session_count"] == 1

    assert result["complete_session_inventory"] is False

    assert result["execution_authorized"] is False

    assert result["replay"]["snapshot"] == snapshot


def test_bound_missing_session_preserved(
    binding,
    tmp_path,
):

    path = tmp_path / "missing.synthetic.sqlite3"

    snapshot = binding["snapshot"]

    anchor = snapshot["snapshot_fingerprint"]

    initialize_capture_store(
        path=path,
        snapshot=snapshot,
        expected_snapshot_fingerprint=anchor,
        fixture_mode=True,
    )

    stored = capture_missing_research_session(
        path=path,
        session="2027-01-04",
        captured_at="2027-01-04T21:05:00+00:00",
        missing_reason="SYNTHETIC_MISSING_DATA",
        expected_snapshot_fingerprint=anchor,
        expected_head_fingerprint=None,
        fixture_mode=True,
    )

    result = replay_bound_evidence(
        capture_path=path,
        expected_binding_fingerprint=(
            binding["binding_fingerprint"]
        ),
        expected_snapshot_fingerprint=anchor,
        expected_head_fingerprint=(
            stored["head_fingerprint"]
        ),
        fixture_mode=True,
    )

    assert result["recorded_session_count"] == 1

    assert result[
        "replay"
    ]["records"][0]["payload"]["status"] == "MISSING"

    assert result["economic_acceptance"] is False
