"""O6-E synthetic configuration binding.

Bind the four approved research configuration records
to an independently reproducible synthetic protocol snapshot.

No operational authorization or market-data acquisition.
"""

import json

from copy import deepcopy
from hashlib import sha256
from pathlib import Path

from app.research_fixed_evaluation import (
    approved_fixture_portfolio_configuration,
    verify_fixed_evaluation_calendar,
)

from app.research_benchmark_sensitivity import (
    COST_SCENARIOS,
    PRIMARY_COST_BPS,
    PRIMARY_RANDOM_SEED,
    RANDOM_SEEDS,
)

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    DATA_REQUIREMENTS,
    DEVELOPMENT_CATEGORIES,
    REQUIRED_REPORT_METRICS,
    protocol_fingerprint,
)

from app.research_prospective_evidence import (
    create_protocol_snapshot,
    verify_protocol_snapshot,
)

from app.research_evidence_integration import (
    replay_research_evidence,
)


SCOPE = "SYNTHETIC_FIXTURE_ONLY"

ROOT = Path(__file__).resolve().parents[1]

FILES = {
    "O6-A": "O6_STRATEGY_PORTFOLIO_CONFIGURATION.json",
    "O6-B": "O6_ECONOMIC_ACCEPTANCE_CONFIGURATION.json",
    "O6-C": "O6_COST_BENCHMARK_CONFIGURATION.json",
    "O6-D": "O6_EVALUATION_CALENDAR_CONFIGURATION.json",
}

EXPECTED_COMPONENTS = {
    "O6-A": (
        "5130e10dba01e684792d0b642f798aea"
        "e187b0105ae649cfdac505c3f2309dd7"
    ),
    "O6-B": (
        "5f9c70855a46596671ddcd5ed074b4f8"
        "66f3bc0d9a81539169bef7b821405893"
    ),
    "O6-C": (
        "ca3dadc7d4c9bcb100e616882fcab5e8"
        "7809b722da6ee346441d9b0505554b3d"
    ),
    "O6-D": (
        "e10a8c9dc044545f766475ac59bffe13"
        "7a383c64b0a8d9cfa0e5ad2d5f196cb0"
    ),
}

EXPECTED_CALENDAR = (
    "4a007aec8c7a0f7e5a1fd207088a9916"
    "304a5e7e620afb36087c31d434049e4f"
)

EXPECTED_CONTRACT = (
    "78b5b4a73c8c7a0813ea7fc65b82133a"
    "0060b7f6f7bdb1266868c736dbab727a"
)

EXPECTED_PRELIMINARY = (
    "9e98e11959826693306b55d1b7da1e24"
    "8a2ad86433ed3c792e8d8df799545c79"
)

PREPARED_AT = "2026-12-19T12:00:00+00:00"

SNAPSHOT_AT = "2026-12-19T12:01:00+00:00"


def _require_fixture(fixture_mode):

    if fixture_mode is not True:
        raise PermissionError(
            "Synthetic configuration binding required"
        )


def _flags():

    return {
        **{
            field: False
            for field in AUTHORIZATION_FIELDS
        },
        "fixture_mode": True,
        "research_only": True,
        "execution_authorized": False,
        "operational_authorization": False,
        "observation_clock_started": False,
        "formal_experiment_approved": False,
        "trusted_timestamp_established": False,
        "independent_anchor_trust_established": False,
        "authorization_gates": {
            gate: False
            for gate in "ABCDEFG"
        },
    }


def _unique_fields(pairs):

    result = {}

    for key, value in pairs:

        if key in result:
            raise ValueError(
                "Duplicate configuration field: " + key
            )

        result[key] = value

    return result


def load_configuration_records(
    *,
    fixture_mode=False,
):

    _require_fixture(fixture_mode)

    docs = ROOT / "docs"

    records = {}

    for segment, filename in FILES.items():

        records[segment] = json.loads(
            (docs / filename).read_text(
                encoding="utf-8-sig"
            ),
            object_pairs_hook=_unique_fields,
        )

    return records


def verify_configuration_records(
    records,
    *,
    fixture_mode=False,
):

    _require_fixture(fixture_mode)

    records = deepcopy(records)

    if not isinstance(records, dict):
        raise ValueError("Configuration mapping required")

    if set(records) != set(FILES):
        raise ValueError("Configuration inventory mismatch")

    contract = (
        ROOT
        / "docs"
        / "OPERATIONAL_RESEARCH_CONTRACT.md"
    )

    contract_hash = sha256(
        contract.read_bytes()
    ).hexdigest()

    if contract_hash != EXPECTED_CONTRACT:
        raise ValueError("Research contract mismatch")

    fingerprints = {}

    for segment, record in records.items():

        if not isinstance(record, dict):
            raise ValueError("Invalid configuration record")

        if record.get("segment") != segment:
            raise ValueError("Configuration segment mismatch")

        payload = deepcopy(record)

        embedded = payload.pop(
            "record_fingerprint",
            None,
        )

        calculated = protocol_fingerprint(payload)

        if calculated != EXPECTED_COMPONENTS[segment]:
            raise ValueError(
                segment + ": configuration fingerprint mismatch"
            )

        if segment == "O6-A":

            if "record_fingerprint" in record:
                raise ValueError(
                    "Unexpected O6-A record format"
                )

        elif embedded != calculated:
            raise ValueError(
                segment + ": embedded fingerprint mismatch"
            )

        if segment != "O6-D":

            if (
                record["policy_source"]["sha256"]
                != contract_hash
            ):
                raise ValueError(
                    "Policy source mismatch"
                )

        for field in (
            "configuration_frozen",
            "economic_acceptance",
            "collection_authorized",
            "execution_authorized",
            "training_authorized",
            "operational_authorization",
            "paper_trading_authorized",
            "live_trading_authorized",
        ):

            if record.get(field) is not False:
                raise ValueError(
                    "Unexpected authorization: " + field
                )

        fingerprints[segment] = calculated

    calendar_record = records["O6-D"]

    plan = calendar_record[
        "verified_synthetic_calendar"
    ]

    sessions = verify_fixed_evaluation_calendar(
        plan,
        EXPECTED_CALENDAR,
        fixture_mode=True,
    )

    approved = calendar_record[
        "approved_evaluation_calendar"
    ]

    if (
        len(sessions) != 120
        or sessions[0] != approved["evaluation_start"]
        or sessions[59] != approved["interim_review"]
        or sessions[-1] != approved["final_evaluation"]
        or calendar_record["calendar_approved"] is not True
        or calendar_record["observation_clock_started"] is not False
    ):
        raise ValueError("Approved calendar mismatch")

    for filename, expected in calendar_record[
        "implementation_files"
    ].items():

        source = (ROOT / filename).read_text(
            encoding="utf-8-sig"
        )

        actual = sha256(
            source.encode("utf-8")
        ).hexdigest()

        if actual != expected:
            raise ValueError(
                "O6-D implementation mismatch: " + filename
            )

    strategy = records["O6-A"]
    portfolio = strategy["portfolio"]

    config, limits = (
        approved_fixture_portfolio_configuration()
    )

    comparisons = (
        (config.starting_capital, portfolio["starting_capital"]),
        (config.max_positions, portfolio["max_positions"]),
        (config.allocation_pct, portfolio["max_position_weight"] * 100),
        (config.hold_sessions, portfolio["holding_sessions"]),
        (config.stop_pct, portfolio["stop_pct"]),
        (config.target_pct, portfolio["target_pct"]),
        (limits.max_trade_risk_pct, portfolio["max_trade_risk_weight"] * 100),
        (limits.max_portfolio_risk_pct, portfolio["max_portfolio_risk_weight"] * 100),
        (limits.max_exposure_pct, portfolio["max_total_exposure"] * 100),
        (limits.max_sector_pct, portfolio["max_sector_weight"] * 100),
        (limits.max_position_pct, portfolio["max_position_weight"] * 100),
        (limits.max_positions, portfolio["max_positions"]),
    )

    for actual, expected in comparisons:

        if abs(float(actual) - float(expected)) > 1e-9:
            raise ValueError(
                "Approved portfolio implementation mismatch"
            )

    rules = records["O6-C"][
        "approved_research_configuration_rules"
    ]

    costs = rules["cost_sensitivity"]
    random = rules["random_benchmark"]

    if (
        tuple(costs["scenarios_bps_per_side"])
        != COST_SCENARIOS
        or costs["primary_bps_per_side"] != PRIMARY_COST_BPS
        or random["primary_seed"] != PRIMARY_RANDOM_SEED
        or tuple(random["supplementary_ensemble_seeds"])
        != RANDOM_SEEDS
    ):
        raise ValueError(
            "Approved benchmark implementation mismatch"
        )

    manifest = {
        "component_fingerprints": fingerprints,
        "calendar_fingerprint": EXPECTED_CALENDAR,
        "contract_sha256": contract_hash,
    }

    combined = protocol_fingerprint(manifest)

    if combined != EXPECTED_PRELIMINARY:
        raise ValueError(
            "Preliminary configuration fingerprint mismatch"
        )

    return {
        "status": "SYNTHETIC_CONFIGURATION_VERIFIED",
        "manifest": manifest,
        "preliminary_fingerprint": combined,
        "evaluation_sessions": list(sessions),
        "scope": SCOPE,
        **_flags(),
    }


def build_configuration_binding(
    *,
    fixture_mode=False,
):

    _require_fixture(fixture_mode)

    records = load_configuration_records(
        fixture_mode=True
    )

    verification = verify_configuration_records(
        records,
        fixture_mode=True,
    )

    strategy_record = records["O6-A"]

    strategy = strategy_record["strategy"]

    portfolio = strategy_record["portfolio"]

    economic = records["O6-B"]

    cost_record = records["O6-C"]

    costs = cost_record[
        "approved_execution_cost_assumptions"
    ]

    calendar = records["O6-D"][
        "approved_evaluation_calendar"
    ]

    execution = {
        name: portfolio[name]
        for name in (
            "starting_capital",
            "max_positions",
            "max_position_weight",
            "max_total_exposure",
            "minimum_cash_weight",
            "entry_delay_sessions",
            "holding_sessions",
            "stop_pct",
            "target_pct",
            "max_trade_risk_weight",
            "max_portfolio_risk_weight",
            "max_sector_weight",
            "leverage",
        )
    }

    execution.update({
        "minimum_price": strategy["minimum_price_usd"],
        "minimum_average_dollar_volume": strategy[
            "minimum_average_daily_dollar_volume_usd"
        ],
        "liquidity_lookback": strategy[
            "liquidity_lookback_sessions"
        ],
        "commission_per_order": costs[
            "base_commission_usd_per_order"
        ],
        "slippage_bps": PRIMARY_COST_BPS,
        "cost_rationale": (
            "O6-C synthetic execution assumptions; "
            "regulatory fees unresolved"
        ),
        "allocation_rule": strategy_record[
            "approved_execution_conventions"
        ]["allocation_rule"],
        "corporate_action_policy": (
            "Verified raw-price actions; block unresolved events"
        ),
        "missing_execution_policy": (
            "Reject missing entries; block missing active prices"
        ),
    })

    thresholds = deepcopy(
        economic["protocol_threshold_values"]
    )

    thresholds.update({
        "uncertainty_method": economic[
            "uncertainty_requirements"
        ]["method"],
        "decision_rule": (
            "O6-B numerical rules; economic approval withheld"
        ),
    })

    data_contract = {
        name: (
            "Synthetic fixture only; operational "
            "data qualification pending"
        )
        for name in DATA_REQUIREMENTS
    }

    data_contract.update({
        "execution_price_basis": strategy[
            "execution_price_basis"
        ],
        "signal_price_basis": strategy[
            "signal_price_basis"
        ],
    })

    methods = {
        "CASH": "ZERO_INTEREST_CASH",
        "SPY": "DIVIDEND_AWARE_BUY_HOLD",
        "QQQ": "DIVIDEND_AWARE_BUY_HOLD",
        "LIQUIDITY_RANKING": (
            "AVERAGE_DOLLAR_VOLUME_DESC_SYMBOL_ASC"
        ),
        "RANDOM_SELECTION": (
            "SHA256_SEED_SESSION_SYMBOL_V1"
        ),
    }

    benchmarks = {
        name: {
            "method": method,
            "cost_policy": (
                "ZERO_COST_CASH"
                if name == "CASH"
                else "O6-C_MATCHED_EXECUTION_COSTS"
            ),
            "window_policy": "FIXED_120_SESSIONS",
        }
        for name, method in methods.items()
    }

    benchmarks["RANDOM_SELECTION"]["seed"] = (
        PRIMARY_RANDOM_SEED
    )

    protocol = {
        "schema_version": "1.0",
        "experiment_id": (
            "O6_E_SYNTHETIC_" + EXPECTED_PRELIMINARY
        ),
        "prepared_at": PREPARED_AT,
        "hypothesis": (
            "Synthetic verification of the approved "
            "model-independent momentum research configuration"
        ),
        "strategy": {
            "name": strategy["name"],
            "universe": "NYSE_NASDAQ_ELIGIBLE_COMMON_STOCKS",
            "signal_formula": (
                strategy["momentum_formula"]
                + "; "
                + strategy["momentum_rule"]
                + "; "
                + strategy["trend_rule"]
            ),
            "ranking_formula": strategy["ranking_rule"],
            "tie_break_rule": "SYMBOL_ASCENDING",
            "signal_timing": "AFTER_SESSION_CLOSE",
            "direction": strategy["direction"],
            "model_usage": strategy["model_usage"],
        },
        "evaluation": {
            "start": calendar["evaluation_start"],
            "end": calendar["final_evaluation"],
            "minimum_sessions": calendar["interim_sessions"],
            "extended_sessions": calendar["final_sessions"],
            "window_policy": (
                "FIXED_120_NO_EXTENSION_NO_FINAL_ENTRY"
            ),
        },
        "development_periods": {
            name: []
            for name in DEVELOPMENT_CATEGORIES
        },
        "data_contract": data_contract,
        "execution": execution,
        "benchmarks": benchmarks,
        "economic_thresholds": thresholds,
        "report_metrics": sorted(
            REQUIRED_REPORT_METRICS
        ),
    }

    snapshot = create_protocol_snapshot(
        protocol,
        snapshot_at=SNAPSHOT_AT,
        fixture_mode=True,
    )

    verify_protocol_snapshot(
        snapshot,
        expected_snapshot_fingerprint=(
            snapshot["snapshot_fingerprint"]
        ),
        fixture_mode=True,
    )

    sessions = snapshot["payload"][
        "evaluation_sessions"
    ]

    if list(sessions) != verification["evaluation_sessions"]:
        raise ValueError(
            "Protocol and approved calendar mismatch"
        )

    manifest = {
        "configuration": verification["manifest"],
        "preliminary_fingerprint": EXPECTED_PRELIMINARY,
        "snapshot_fingerprint": snapshot[
            "snapshot_fingerprint"
        ],
        "protocol_fingerprint": snapshot[
            "payload"
        ]["protocol_fingerprint"],
        "evaluation_sessions": list(sessions),
        "cost_scenarios": list(COST_SCENARIOS),
        "random_seeds": list(RANDOM_SEEDS),
        "uncertainty_requirements": deepcopy(
            economic["uncertainty_requirements"]
        ),
    }

    return {
        "status": "SYNTHETIC_CONFIGURATION_BOUND",
        "scope": SCOPE,
        "snapshot": snapshot,
        "manifest": manifest,
        "binding_fingerprint": protocol_fingerprint(
            manifest
        ),
        "regulatory_fee_schedule_resolved": False,
        "actual_development_history_verified": False,
        "operational_data_contract_verified": False,
        "economic_decision_rules_finalized": False,
        **_flags(),
    }


def replay_bound_evidence(
    *,
    capture_path,
    expected_binding_fingerprint,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    fixture_mode=False,
):

    _require_fixture(fixture_mode)

    binding = build_configuration_binding(
        fixture_mode=True
    )

    if (
        not expected_binding_fingerprint
        or binding["binding_fingerprint"]
        != expected_binding_fingerprint
    ):
        raise ValueError(
            "Configuration binding fingerprint mismatch"
        )

    if (
        not expected_snapshot_fingerprint
        or binding["snapshot"]["snapshot_fingerprint"]
        != expected_snapshot_fingerprint
    ):
        raise ValueError(
            "Bound snapshot fingerprint mismatch"
        )

    if not expected_head_fingerprint:
        raise ValueError("Evidence head anchor required")

    replay = replay_research_evidence(
        path=capture_path,
        expected_snapshot_fingerprint=(
            expected_snapshot_fingerprint
        ),
        expected_head_fingerprint=(
            expected_head_fingerprint
        ),
        fixture_mode=True,
    )

    if replay["snapshot"] != binding["snapshot"]:
        raise ValueError("Bound evidence snapshot mismatch")

    sessions = binding["manifest"]["evaluation_sessions"]

    recorded = [
        envelope["payload"]["session"]
        for envelope in replay["records"]
    ]

    if recorded != sessions[:len(recorded)]:
        raise ValueError(
            "Bound evidence calendar mismatch"
        )

    return {
        "status": "SYNTHETIC_BOUND_EVIDENCE_VERIFIED",
        "binding": binding,
        "replay": replay,
        "recorded_session_count": len(recorded),
        "complete_session_inventory": (
            len(recorded) == len(sessions)
        ),
        "scope": SCOPE,
        **_flags(),
    }
