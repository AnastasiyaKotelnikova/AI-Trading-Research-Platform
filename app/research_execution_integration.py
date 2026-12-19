"""O5-E: isolated synthetic research execution integration."""

from collections.abc import Mapping
from copy import deepcopy
from dataclasses import asdict, is_dataclass
from datetime import date, datetime
from decimal import Decimal

from app.research_signal_integration import (
    generate_research_signals,
)

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)

from app.research_prospective_workflow import (
    prepare_prospective_evaluation,
)

from app.research_prospective_execution import (
    prepare_execution_inputs,
)

from app.research_portfolio_scheduler import (
    run_portfolio,
)

from app.research_trade_execution import (
    Bar,
    validate_bar,
)


SCOPE = "SYNTHETIC_FIXTURE_ONLY"
PRICE_BASIS = "AS_TRADED_UNADJUSTED"

SIGNAL_FIELDS = {
    "securities",
    "observations_by_security",
    "signal_session",
    "decision_at",
    "allowed_exchanges",
}


def _serialize(value):

    if is_dataclass(value):
        return _serialize(asdict(value))

    if isinstance(value, Decimal):
        return str(value)

    if isinstance(value, (date, datetime)):
        return value.isoformat()

    if isinstance(value, Mapping):

        if any(type(key) is not str for key in value):
            raise ValueError("Noncanonical record key")

        return {
            key: _serialize(item)
            for key, item in value.items()
        }

    if isinstance(value, (tuple, list)):
        return [_serialize(item) for item in value]

    return value


def _timestamp(value):

    result = datetime.fromisoformat(
        value.replace("Z", "+00:00")
    )

    if result.tzinfo is None:
        raise ValueError("Timezone required")

    return result


def simulate_research_execution(
    *,
    snapshot,
    records,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    signal_requests,
    bars,
    price_basis,
    corporate_actions=(),
    fixture_mode=False,
):
    """Execute only an isolated, in-memory synthetic fixture."""

    if fixture_mode is not True:
        raise ValueError("Synthetic fixture mode required")

    if price_basis != PRICE_BASIS:
        raise ValueError("As-traded execution prices required")

    if not isinstance(signal_requests, Mapping):
        raise ValueError("Signal request mapping required")

    if not isinstance(bars, Mapping):
        raise ValueError("Execution bar mapping required")

    snapshot = deepcopy(snapshot)
    records = deepcopy(records)

    preparation = prepare_prospective_evaluation(
        snapshot=snapshot,
        records=records,
        expected_snapshot_fingerprint=
            expected_snapshot_fingerprint,
        expected_head_fingerprint=
            expected_head_fingerprint,
        fixture_mode=True,
    )

    manifest = preparation["manifest"]

    if manifest["unknown_action_sessions"]:
        raise ValueError("Unknown corporate-action evidence")

    captured = {
        envelope["payload"]["session"]:
            envelope["payload"]
        for envelope in records
        if envelope["payload"]["status"] != "MISSING"
    }

    if set(signal_requests) != set(captured):
        raise ValueError("Signal evidence session mismatch")

    signal_evidence = []
    signal_results = {}
    identities = {}
    symbols_by_identity = {}
    sectors = {}

    for session in sorted(captured):

        request = deepcopy(signal_requests[session])

        if not isinstance(request, Mapping):
            raise ValueError("Invalid signal request")

        if set(request) != SIGNAL_FIELDS:
            raise ValueError("Unexpected signal request fields")

        result = generate_research_signals(
            **request,
            fixture_mode=True,
        )

        if result["signal_session"] != session:
            raise ValueError("Signal session mismatch")

        if (
            result["integration_scope"] != SCOPE
            or result["execution_authorized"] is not False
        ):
            raise ValueError("Invalid signal scope")

        if (
            _timestamp(result["decision_at"])
            > _timestamp(captured[session]["captured_at"])
        ):
            raise ValueError("Signal unavailable at capture")

        if (
            protocol_fingerprint(
                captured[session]["candidates"]
            )
            != result["candidate_fingerprint"]
        ):
            raise ValueError(
                "Captured candidates do not match O5-D signals"
            )

        for candidate in result["candidates"]:

            symbol = candidate["symbol"]

            identity = result[
                "eligible_security_identity"
            ][symbol]

            security_id = identity["security_id"]
            sector = identity["sector"].strip().upper()

            identity_record = (security_id, sector)

            if (
                symbol in identities
                and identities[symbol] != identity_record
            ):
                raise ValueError(
                    "Inconsistent security identity or sector"
                )

            if (
                security_id in symbols_by_identity
                and symbols_by_identity[security_id] != symbol
            ):
                raise ValueError(
                    "Security ticker changed within fixture"
                )

            identities[symbol] = identity_record
            symbols_by_identity[security_id] = symbol
            sectors[symbol] = sector

        signal_results[session] = result

        signal_evidence.append({
            "session": session,
            "integration_fingerprint":
                result["integration_fingerprint"],
            "candidate_fingerprint":
                result["candidate_fingerprint"],
        })

    inputs = prepare_execution_inputs(
        snapshot=snapshot,
        records=records,
        expected_snapshot_fingerprint=
            expected_snapshot_fingerprint,
        expected_head_fingerprint=
            expected_head_fingerprint,
        candidate_sectors=sectors,
        fixture_mode=True,
    )

    for row in manifest["candidate_manifest"]:

        signal_result = signal_results[
            row["signal_date"]
        ]

        if (
            row["earliest_entry_session"]
            != signal_result["earliest_entry_session"]
        ):
            raise ValueError("Signal entry calendar mismatch")

    sessions = inputs["execution_sessions"]
    session_set = set(sessions)

    required_symbols = {
        candidate.symbol
        for candidate in inputs["candidates"]
    }

    normalized_bars = {}
    bar_records = []

    for key, bar in bars.items():

        if type(key) is not tuple or len(key) != 2:
            raise ValueError("Invalid execution bar key")

        symbol, session = key

        if symbol not in required_symbols:
            raise ValueError("Bar outside candidate universe")

        if session not in session_set:
            raise ValueError("Bar outside execution calendar")

        if not isinstance(bar, Bar):
            raise ValueError("Invalid execution bar")

        if str(bar.date) != session:
            raise ValueError("Execution bar date mismatch")

        validate_bar(bar)

        normalized_bars[key] = deepcopy(bar)

    for (symbol, session), bar in sorted(
        normalized_bars.items()
    ):

        bar_records.append({
            "symbol": symbol,
            "session": session,
            "open": float(bar.open),
            "high": float(bar.high),
            "low": float(bar.low),
            "close": float(bar.close),
        })

    actions = tuple(deepcopy(corporate_actions))

    input_record = {
        "scope": SCOPE,
        "prepared_input_fingerprint":
            inputs["input_fingerprint"],
        "signal_evidence": signal_evidence,
        "execution_sessions": list(sessions),
        "price_basis": price_basis,
        "bars": bar_records,
        "corporate_actions": _serialize(actions),
    }

    input_fingerprint = protocol_fingerprint(
        input_record
    )

    engine_result = run_portfolio(
        sessions,
        inputs["candidates"],
        normalized_bars,
        inputs["config"],
        corporate_actions=actions,
        price_basis=price_basis,
        capital_limits=inputs["capital_limits"],
        candidate_sectors=inputs["candidate_sectors"],
        approved_candidates=inputs["approved_candidates"],
    )

    complete = engine_result["status"] == "COMPLETE"

    result = {
        "status": (
            "SYNTHETIC_EXECUTION_COMPLETE"
            if complete
            else "SYNTHETIC_EXECUTION_BLOCKED"
        ),
        "integration_scope": SCOPE,
        "fixture_mode": True,
        "research_only": True,
        "synthetic_execution_attempted": True,
        "synthetic_execution_complete": complete,
        "candidate_count": inputs["candidate_count"],
        "input_record": input_record,
        "input_fingerprint": input_fingerprint,
        "execution_configuration":
            inputs["input_record"]["configuration"],
        "engine_result": _serialize(engine_result),
        "limitations": [
            "SYNTHETIC_EVIDENCE_ONLY",
            "DAILY_OHLC_EXECUTION_MODEL",
            "EXECUTION_COSTS_NOT_EMPIRICALLY_CALIBRATED",
            "NO_INTRADAY_ORDER_BOOK_OR_PARTIAL_FILL_MODEL",
            "NO_INDEPENDENT_PRICE_PROVENANCE",
            "FINAL_EVALUATION_TAIL_POLICY_NOT_APPROVED",
            "NO_ECONOMIC_ACCEPTANCE",
            "OPERATIONAL_EXECUTION_NOT_AUTHORIZED",
        ],
        **{
            name: False
            for name in AUTHORIZATION_FIELDS
        },
        "authorization_gates": {
            gate: False for gate in "ABCDEFG"
        },
        "execution_authorized": False,
        "historical_backtest_executed": False,
        "operational_execution_authorized": False,
        "persistent_collection_authorized": False,
        "operationally_ready": False,
        "evaluation_complete": False,
    }

    result["result_fingerprint"] = (
        protocol_fingerprint(result)
    )

    return result
