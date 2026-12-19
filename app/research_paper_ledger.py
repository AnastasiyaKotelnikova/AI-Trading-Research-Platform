"""Research-only synthetic portfolio accounting.

Replays accepted synthetic execution records into an isolated
long-only cash and position ledger.

No broker connection, production data, model execution,
persistent state or external order submission.
"""

from collections.abc import Mapping
from copy import deepcopy
from decimal import Decimal, InvalidOperation, localcontext

from app.research_paper_orders import (
    AUTHORIZATION_FIELDS,
    _fingerprint,
    _timestamp,
    _iso,
)


ZERO = Decimal("0")


def _number(value, *, positive=False, signed=False):

    if type(value) is not str:
        raise ValueError("Decimal string required")

    try:
        result = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError("Invalid decimal") from exc

    if not result.is_finite():
        raise ValueError("Nonfinite decimal")

    if abs(result) > Decimal("1e20"):
        raise ValueError("Numeric magnitude exceeded")

    if len(result.as_tuple().digits) > 40:
        raise ValueError("Numeric precision exceeded")

    if result.as_tuple().exponent < -40:
        raise ValueError("Numeric scale exceeded")

    if positive and result <= ZERO:
        raise ValueError("Positive decimal required")

    if not signed and result < ZERO:
        raise ValueError("Negative decimal")

    return result


def _text(value):

    if value == ZERO:
        return "0"

    result = format(value, "f")

    if "." in result:
        result = result.rstrip("0").rstrip(".")

    return result


def _identity(value):

    if (
        type(value) is not str
        or not value
        or value.strip() != value
        or len(value) > 256
    ):
        raise ValueError("Invalid identifier")

    return value


def _symbol(value):

    value = _identity(value)

    if value != value.upper():
        raise ValueError("Canonical symbol required")

    return value


def _verify_fingerprint(record, field):

    if not isinstance(record, Mapping):
        raise ValueError("Expected mapping")

    payload = deepcopy(dict(record))
    actual = payload.pop(field, None)

    if actual != _fingerprint(payload):
        raise ValueError("Fingerprint mismatch")

    return actual


def _verify_execution_report(report):

    fingerprint = _verify_fingerprint(
        report,
        "report_fingerprint",
    )

    if (
        report.get("status")
        != "SYNTHETIC_EXECUTION_REPORT_COMPLETE"
        or report.get("research_only") is not True
        or report.get("fixture_mode") is not True
    ):
        raise ValueError("Invalid execution report")

    for field in AUTHORIZATION_FIELDS:

        if report.get(field) is not False:
            raise PermissionError(
                "Authorization boundary violated"
            )

    for field in (
        "broker_connected",
        "external_orders_submitted",
        "production_data_accessed",
    ):

        if report.get(field) is not False:
            raise PermissionError(
                "External execution boundary violated"
            )

    attempts = report.get("attempts")

    if type(attempts) is not list:
        raise ValueError("Invalid attempt collection")

    if report.get("attempt_count") != len(attempts):
        raise ValueError("Attempt count mismatch")

    return fingerprint


def build_paper_ledger(
    *,
    execution_report,
    initial_cash,
    marks,
    as_of,
    fixture_mode=False,
):

    if fixture_mode is not True:
        raise PermissionError(
            "Synthetic fixture mode required"
        )

    report_fingerprint = _verify_execution_report(
        execution_report
    )

    cutoff = _timestamp(as_of)

    if not isinstance(marks, Mapping):
        raise ValueError("Expected mark mapping")

    with localcontext() as context:

        context.prec = 50

        starting_cash = _number(
            initial_cash,
            positive=True,
        )

        cash = starting_cash
        positions = {}
        transactions = []
        attempt_ids = set()
        fill_ids = set()
        event_ids = set()

        last_timestamp = None
        realized_total = ZERO
        commission_total = ZERO
        slippage_total = ZERO

        aggregate = {
            name: ZERO
            for name in (
                "reference_notional",
                "execution_notional",
                "commission",
                "slippage_cost",
                "total_execution_cost",
                "cash_flow",
            )
        }

        for attempt in execution_report["attempts"]:

            _verify_fingerprint(
                attempt,
                "attempt_fingerprint",
            )

            if (
                attempt.get("research_only") is not True
                or attempt.get("fixture_mode") is not True
            ):
                raise ValueError("Invalid attempt mode")

            attempt_id = _identity(
                attempt["attempt_id"]
            )

            if attempt_id in attempt_ids:
                raise ValueError("Duplicate attempt")

            attempt_ids.add(attempt_id)

            observation = attempt["observation"]

            if (
                _fingerprint(observation)
                != attempt["observation_fingerprint"]
            ):
                raise ValueError(
                    "Observation fingerprint mismatch"
                )

            timestamp = _timestamp(
                observation["timestamp"]
            )

            if timestamp > cutoff:
                raise ValueError("Future execution evidence")

            if (
                last_timestamp is not None
                and timestamp < last_timestamp
            ):
                raise ValueError(
                    "Execution chronology violation"
                )

            last_timestamp = timestamp

            symbol = _symbol(attempt["symbol"])

            if observation["symbol"] != symbol:
                raise ValueError("Symbol mismatch")

            side = attempt["side"]

            if side not in ("BUY", "SELL"):
                raise ValueError("Invalid side")

            if attempt["status"] == "NO_FILL":

                if (
                    attempt["filled_quantity"] != 0
                    or attempt["fill_id"] is not None
                    or attempt["event_id"] is not None
                    or attempt["execution_price"] is not None
                ):
                    raise ValueError(
                        "Invalid no-fill record"
                    )

                for name in aggregate:

                    if _number(
                        attempt[name],
                        signed=True,
                    ) != ZERO:
                        raise ValueError(
                            "No-fill financial impact"
                        )

                continue

            if attempt["status"] != "FILL_APPLIED":
                raise ValueError(
                    "Unsupported execution status"
                )

            fill_id = _identity(attempt["fill_id"])
            event_id = _identity(attempt["event_id"])

            if fill_id in fill_ids:
                raise ValueError("Duplicate fill")

            if event_id in event_ids:
                raise ValueError("Duplicate fill event")

            quantity = attempt["filled_quantity"]

            if type(quantity) is not int or quantity < 1:
                raise ValueError("Invalid fill quantity")

            reference = _number(
                attempt["reference_price"],
                positive=True,
            )

            if reference != _number(
                observation["reference_price"],
                positive=True,
            ):
                raise ValueError(
                    "Reference price mismatch"
                )

            price = _number(
                attempt["execution_price"],
                positive=True,
            )

            fee = _number(attempt["commission"])

            reference_notional = reference * quantity
            execution_notional = price * quantity

            if side == "BUY":

                slippage = (
                    execution_notional
                    - reference_notional
                )

                cash_flow = -(
                    execution_notional + fee
                )

            else:

                slippage = (
                    reference_notional
                    - execution_notional
                )

                cash_flow = execution_notional - fee

            if slippage < ZERO:
                raise ValueError(
                    "Unexpected favorable slippage"
                )

            expected = {
                "reference_notional":
                    reference_notional,
                "execution_notional":
                    execution_notional,
                "commission": fee,
                "slippage_cost": slippage,
                "total_execution_cost":
                    slippage + fee,
                "cash_flow": cash_flow,
            }

            for name, value in expected.items():

                if _number(
                    attempt[name],
                    signed=True,
                ) != value:
                    raise ValueError(
                        f"Execution accounting mismatch: {name}"
                    )

            previous = positions.get(
                symbol,
                {
                    "quantity": 0,
                    "cost_basis": ZERO,
                    "realized_pnl": ZERO,
                },
            )

            held = previous["quantity"]
            basis = previous["cost_basis"]
            realized = ZERO

            if cash + cash_flow < ZERO:
                raise ValueError(
                    "INSUFFICIENT_CASH"
                )

            if side == "BUY":

                updated_quantity = held + quantity

                updated_basis = (
                    basis + execution_notional + fee
                )

            else:

                if quantity > held:
                    raise ValueError(
                        "INSUFFICIENT_OWNED_SHARES"
                    )

                if quantity == held:

                    released_basis = basis

                else:

                    released_basis = (
                        basis * quantity / held
                    )

                realized = (
                    cash_flow - released_basis
                )

                updated_quantity = held - quantity

                updated_basis = (
                    basis - released_basis
                )

            cash += cash_flow

            positions[symbol] = {
                "quantity": updated_quantity,
                "cost_basis": updated_basis,
                "realized_pnl": (
                    previous["realized_pnl"]
                    + realized
                ),
            }

            realized_total += realized
            commission_total += fee
            slippage_total += slippage

            fill_ids.add(fill_id)
            event_ids.add(event_id)

            for name, value in expected.items():
                aggregate[name] += value

            transaction = {
                "sequence": len(transactions) + 1,
                "attempt_id": attempt_id,
                "fill_id": fill_id,
                "event_id": event_id,
                "order_id": _identity(
                    attempt["order_id"]
                ),
                "symbol": symbol,
                "side": side,
                "timestamp": _iso(timestamp),
                "quantity": quantity,
                "execution_price": _text(price),
                "commission": _text(fee),
                "slippage_cost": _text(slippage),
                "cash_flow": _text(cash_flow),
                "cash_after": _text(cash),
                "position_quantity_after":
                    updated_quantity,
                "position_cost_basis_after":
                    _text(updated_basis),
                "realized_pnl": _text(realized),
                "source_attempt_fingerprint":
                    attempt["attempt_fingerprint"],
                "previous_fingerprint": (
                    transactions[-1][
                        "transaction_fingerprint"
                    ]
                    if transactions else None
                ),
            }

            transaction["transaction_fingerprint"] = (
                _fingerprint(transaction)
            )

            transactions.append(transaction)

        if (
            execution_report["fill_count"]
            != len(transactions)
        ):
            raise ValueError("Fill count mismatch")

        if (
            execution_report["no_fill_count"]
            != len(attempt_ids) - len(transactions)
        ):
            raise ValueError("No-fill count mismatch")

        if execution_report["filled_quantity"] != sum(
            item["quantity"]
            for item in transactions
        ):
            raise ValueError("Filled quantity mismatch")

        for name, value in aggregate.items():

            if _number(
                execution_report["totals"][name],
                signed=True,
            ) != value:
                raise ValueError(
                    f"Aggregate mismatch: {name}"
                )

        active_symbols = {
            symbol
            for symbol, position in positions.items()
            if position["quantity"] > 0
        }

        if set(marks) != active_symbols:
            raise ValueError(
                "Exact active-position marks required"
            )

        market_value = ZERO
        unrealized_total = ZERO
        active_basis = ZERO
        output_positions = []

        for symbol in sorted(positions):

            position = positions[symbol]
            quantity = position["quantity"]
            basis = position["cost_basis"]

            if quantity > 0:

                mark = marks[symbol]

                if (
                    not isinstance(mark, Mapping)
                    or set(mark) != {
                        "price", "timestamp"
                    }
                ):
                    raise ValueError(
                        "Invalid mark schema"
                    )

                mark_time = _timestamp(
                    mark["timestamp"]
                )

                if mark_time != cutoff:
                    raise ValueError(
                        "Mark must match valuation cutoff"
                    )

                mark_price = _number(
                    mark["price"],
                    positive=True,
                )

                value = mark_price * quantity

                unrealized = value - basis

                average_cost = basis / quantity

                mark_payload = {
                    "price": _text(mark_price),
                    "timestamp": _iso(mark_time),
                }

            else:

                value = ZERO
                unrealized = ZERO
                average_cost = ZERO
                mark_payload = None

            market_value += value
            unrealized_total += unrealized
            active_basis += basis

            output_positions.append({
                "symbol": symbol,
                "quantity": quantity,
                "cost_basis": _text(basis),
                "average_cost": _text(average_cost),
                "mark": mark_payload,
                "market_value": _text(value),
                "realized_pnl": _text(
                    position["realized_pnl"]
                ),
                "unrealized_pnl": _text(unrealized),
                "status": (
                    "OPEN" if quantity else "CLOSED"
                ),
            })

        equity = cash + market_value

        total_pnl = (
            realized_total + unrealized_total
        )

        reconciliation_difference = (
            equity - starting_cash - total_pnl
        )

        if abs(reconciliation_difference) > Decimal(
            "1e-25"
        ):
            raise ValueError(
                "Portfolio equity reconciliation failed"
            )

        result = {
            "status":
                "SYNTHETIC_PAPER_LEDGER_COMPLETE",
            "schema_version": "1.0",
            "as_of": _iso(cutoff),
            "accounting_method":
                "WEIGHTED_AVERAGE_COST",
            "initial_cash": _text(starting_cash),
            "cash": _text(cash),
            "active_cost_basis": _text(active_basis),
            "market_value": _text(market_value),
            "equity": _text(equity),
            "realized_pnl": _text(realized_total),
            "unrealized_pnl": _text(unrealized_total),
            "total_pnl": _text(total_pnl),
            "total_return_pct": _text(
                total_pnl / starting_cash * 100
            ),
            "commission_total":
                _text(commission_total),
            "slippage_total":
                _text(slippage_total),
            "reconciliation_difference":
                _text(reconciliation_difference),
            "open_position_count":
                len(active_symbols),
            "transaction_count":
                len(transactions),
            "positions": output_positions,
            "transactions": transactions,
            "source_execution_fingerprint":
                report_fingerprint,
            "research_only": True,
            "fixture_mode": True,
            "broker_connected": False,
            "external_orders_submitted": False,
            "production_data_accessed": False,
            "capital_protection_integrated": False,
            "pretrade_cash_reservation": False,
            "pretrade_share_reservation": False,
            "limitations": [
                "SYNTHETIC_INPUTS_ONLY",
                "LONG_ONLY_WHOLE_SHARES",
                "WEIGHTED_AVERAGE_NOT_TAX_LOT_ACCOUNTING",
                "REPLAY_ACCOUNTING_NOT_PRETRADE_GATE",
                "NO_CASH_OR_SHARE_RESERVATIONS",
                "NO_SETTLEMENT_DELAY_MODEL",
                "NO_CORPORATE_ACTION_ACCOUNTING",
                "NO_EXTERNAL_DEPOSITS_OR_WITHDRAWALS",
                "CALLER_SUPPLIED_MARKS",
                "MARK_PROVENANCE_NOT_VERIFIED",
                "REPORT_HASHES_NOT_AUTHENTICATION",
                "NO_PERSISTENT_STATE",
                "NO_ECONOMIC_CERTIFICATION",
            ],
        }

        result.update({
            field: False
            for field in AUTHORIZATION_FIELDS
        })

        result["report_fingerprint"] = (
            _fingerprint(result)
        )

        return result
