"""Independent synthetic paper portfolio reconciliation.

Read-only validation of accepted controller snapshots.
No execution, broker connectivity or trading authorization.
"""

from collections import defaultdict
from collections.abc import Mapping
from copy import deepcopy
from decimal import Decimal, localcontext

from app.research_paper_orders import (
    ACTIVE_STATES,
    AUTHORIZATION_FIELDS,
    _fingerprint,
)

from app.research_paper_ledger import (
    build_paper_ledger,
)


ZERO = Decimal("0")


def require(condition, message):

    if not condition:
        raise ValueError(message)


def number(value):

    require(
        isinstance(value, str),
        "Invalid monetary representation",
    )

    result = Decimal(value)

    require(
        result.is_finite(),
        "Nonfinite monetary value",
    )

    return result


def verify_report(report, expected_status=None):

    require(
        isinstance(report, Mapping),
        "Invalid report",
    )

    payload = deepcopy(dict(report))

    fingerprint = payload.pop(
        "report_fingerprint", None
    )

    require(
        fingerprint == _fingerprint(payload),
        "Report fingerprint mismatch",
    )

    if expected_status is not None:

        require(
            report.get("status") == expected_status,
            "Unexpected report status",
        )

    require(
        report.get("research_only") is True,
        "Research boundary violation",
    )

    require(
        report.get("fixture_mode") is True,
        "Fixture boundary violation",
    )

    for field in AUTHORIZATION_FIELDS:

        require(
            report.get(field) is False,
            "Authorization boundary violation: "
            + field,
        )

    for field in (
        "broker_connected",
        "external_orders_submitted",
        "production_data_accessed",
    ):

        if field in report:

            require(
                report[field] is False,
                "External activity boundary violation",
            )

    return fingerprint


def unique_index(records, field):

    result = {}

    for record in records:

        identity = record[field]

        require(
            isinstance(identity, str)
            and bool(identity.strip()),
            "Invalid record identity",
        )

        require(
            identity not in result,
            "Duplicate identity: " + identity,
        )

        result[identity] = record

    return result


def reconcile_paper_snapshot(
    *,
    snapshot,
    fixture_mode=False,
):

    if fixture_mode is not True:

        raise PermissionError(
            "Synthetic fixture mode required"
        )

    with localcontext() as context:

        context.prec = 50

        return _reconcile(snapshot)


def _reconcile(snapshot):

    source_fingerprint = verify_report(
        snapshot,
        "SYNTHETIC_CAPITAL_CONTROLLER_COMPLETE",
    )

    book = snapshot["order_book"]
    execution = snapshot["execution"]
    ledger = snapshot["ledger"]

    book_fingerprint = verify_report(book)

    execution_fingerprint = verify_report(
        execution,
        "SYNTHETIC_EXECUTION_REPORT_COMPLETE",
    )

    ledger_fingerprint = verify_report(
        ledger,
        "SYNTHETIC_PAPER_LEDGER_COMPLETE",
    )

    require(
        execution["order_book_fingerprint"]
        == book_fingerprint,
        "Execution order-book link mismatch",
    )

    require(
        ledger["source_execution_fingerprint"]
        == execution_fingerprint,
        "Ledger execution link mismatch",
    )

    require(
        snapshot["as_of"] == ledger["as_of"],
        "Ledger cutoff mismatch",
    )

    orders = unique_index(
        book["orders"], "order_id"
    )

    attempts = unique_index(
        execution["attempts"], "attempt_id"
    )

    metadata = snapshot["order_metadata"]

    require(
        set(metadata) == set(orders),
        "Order metadata coverage mismatch",
    )

    fills = {}

    filled_by_order = defaultdict(int)
    notional_by_order = defaultdict(
        lambda: ZERO
    )

    fees_by_order = defaultdict(
        lambda: ZERO
    )

    holdings = defaultdict(int)

    total_cash_flow = ZERO
    total_commission = ZERO
    total_slippage = ZERO

    for attempt in attempts.values():

        order_id = attempt["order_id"]

        require(
            order_id in orders,
            "Execution references unknown order",
        )

        order = orders[order_id]

        require(
            attempt["symbol"] == order["symbol"]
            and attempt["side"] == order["side"],
            "Execution order identity mismatch",
        )

        if attempt["status"] == "NO_FILL":

            require(
                attempt["filled_quantity"] == 0,
                "No-fill quantity mismatch",
            )

            continue

        require(
            attempt["status"] == "FILL_APPLIED",
            "Unknown execution status",
        )

        fill_id = attempt["fill_id"]

        require(
            fill_id not in fills,
            "Duplicate execution fill",
        )

        fills[fill_id] = attempt

        quantity = attempt["filled_quantity"]

        require(
            type(quantity) is int
            and quantity > 0,
            "Invalid fill quantity",
        )

        filled_by_order[order_id] += quantity

        notional_by_order[order_id] += number(
            attempt["execution_notional"]
        )

        fees_by_order[order_id] += number(
            attempt["commission"]
        )

        total_cash_flow += number(
            attempt["cash_flow"]
        )

        total_commission += number(
            attempt["commission"]
        )

        total_slippage += number(
            attempt["slippage_cost"]
        )

        symbol = attempt["symbol"]

        holdings[symbol] += (
            quantity
            if attempt["side"] == "BUY"
            else -quantity
        )

        require(
            holdings[symbol] >= 0,
            "Negative reconstructed holdings",
        )

    order_fill_ids = set()

    for order_id, order in orders.items():

        require(
            order["filled_quantity"]
            == filled_by_order[order_id],
            "Order filled quantity mismatch",
        )

        require(
            number(order["filled_notional"])
            == notional_by_order[order_id],
            "Order notional mismatch",
        )

        require(
            number(order["total_fees"])
            == fees_by_order[order_id],
            "Order fee mismatch",
        )

        order_quantity = 0

        for fill in order["fills"]:

            fill_id = fill["fill_id"]

            require(
                fill_id in fills,
                "Order fill missing from execution",
            )

            require(
                fill_id not in order_fill_ids,
                "Duplicate order-book fill",
            )

            order_fill_ids.add(fill_id)

            attempt = fills[fill_id]

            require(
                attempt["order_id"] == order_id,
                "Fill assigned to wrong order",
            )

            require(
                fill["quantity"]
                == attempt["filled_quantity"],
                "Individual fill quantity mismatch",
            )

            order_quantity += fill["quantity"]

        require(
            order_quantity
            == order["filled_quantity"],
            "Order fill-list total mismatch",
        )

    require(
        order_fill_ids == set(fills),
        "Order and execution fill coverage mismatch",
    )

    require(
        number(ledger["cash"])
        == number(ledger["initial_cash"])
        + total_cash_flow,
        "Cash reconciliation mismatch",
    )

    require(
        number(ledger["commission_total"])
        == total_commission,
        "Commission reconciliation mismatch",
    )

    require(
        number(ledger["slippage_total"])
        == total_slippage,
        "Slippage reconciliation mismatch",
    )

    positions = unique_index(
        ledger["positions"], "symbol"
    )

    actual_holdings = {
        symbol: position["quantity"]
        for symbol, position in positions.items()
        if position["quantity"] > 0
    }

    expected_holdings = {
        symbol: quantity
        for symbol, quantity in holdings.items()
        if quantity > 0
    }

    require(
        actual_holdings == expected_holdings,
        "Position quantity reconciliation mismatch",
    )

    marks = {
        symbol: deepcopy(position["mark"])
        for symbol, position in positions.items()
        if position["quantity"] > 0
    }

    rebuilt_ledger = build_paper_ledger(
        execution_report=execution,
        initial_cash=ledger["initial_cash"],
        marks=marks,
        as_of=snapshot["as_of"],
        fixture_mode=True,
    )

    require(
        rebuilt_ledger == ledger,
        "Independent ledger replay mismatch",
    )

    reservations = unique_index(
        snapshot["reservations"], "order_id"
    )

    active_ids = {
        order_id
        for order_id, order in orders.items()
        if order["status"] in ACTIVE_STATES
    }

    require(
        set(reservations) == active_ids,
        "Active order reservation coverage mismatch",
    )

    total_reserved_cash = ZERO
    reserved_shares = defaultdict(int)

    for order_id, reservation in reservations.items():

        order = orders[order_id]
        meta = metadata[order_id]

        quantity = order["remaining_quantity"]

        require(
            reservation["symbol"] == order["symbol"]
            and reservation["side"] == order["side"]
            and reservation["quantity"] == quantity,
            "Reservation order identity mismatch",
        )

        if order["side"] == "BUY":

            expected_cash = (
                number(meta["unit_cash"])
                * quantity
            )

            expected_risk = (
                number(meta["unit_risk"])
                * quantity
            )

            expected_shares = 0

        else:

            expected_cash = ZERO
            expected_risk = ZERO
            expected_shares = quantity

        require(
            number(reservation["reserved_cash"])
            == expected_cash
            and expected_cash >= ZERO,
            "Cash reservation mismatch",
        )

        require(
            number(reservation["reserved_risk"])
            == expected_risk
            and expected_risk >= ZERO,
            "Risk reservation mismatch",
        )

        require(
            reservation["reserved_shares"]
            == expected_shares,
            "Share reservation mismatch",
        )

        total_reserved_cash += expected_cash

        reserved_shares[order["symbol"]] += (
            expected_shares
        )

    require(
        total_reserved_cash
        == number(snapshot["reserved_cash"]),
        "Aggregate reservation mismatch",
    )

    available_cash = (
        number(ledger["cash"])
        - total_reserved_cash
    )

    require(
        available_cash >= ZERO
        and available_cash
        == number(snapshot["available_cash"]),
        "Available cash mismatch",
    )

    for symbol, quantity in reserved_shares.items():

        require(
            quantity <= actual_holdings.get(symbol, 0),
            "Reserved shares exceed holdings",
        )

    result = {
        "status": "SYNTHETIC_PAPER_RECONCILED",
        "schema_version": "1.0",
        "as_of": snapshot["as_of"],
        "research_only": True,
        "fixture_mode": True,
        "reconciled": True,
        "order_count": len(orders),
        "attempt_count": len(attempts),
        "fill_count": len(fills),
        "reservation_count": len(reservations),
        "open_position_count": len(actual_holdings),
        "cash": ledger["cash"],
        "equity": ledger["equity"],
        "reserved_cash": snapshot["reserved_cash"],
        "available_cash": snapshot["available_cash"],
        "holdings": actual_holdings,
        "reserved_shares": {
            symbol: quantity
            for symbol, quantity
            in reserved_shares.items()
            if quantity > 0
        },
        "source_controller_fingerprint":
            source_fingerprint,
        "source_order_book_fingerprint":
            book_fingerprint,
        "source_execution_fingerprint":
            execution_fingerprint,
        "source_ledger_fingerprint":
            ledger_fingerprint,
        "broker_connected": False,
        "external_orders_submitted": False,
        "production_data_accessed": False,
        "limitations": [
            "SYNTHETIC_SNAPSHOT_ONLY",
            "NO_INDEPENDENT_MARK_PROVENANCE",
            "LEDGER_REPLAY_REUSES_ACCEPTED_ACCOUNTING",
            "FINGERPRINTS_NOT_AUTHENTICATION",
            "NO_FULL_ORDER_EVENT_REPLAY",
            "NO_INDEPENDENT_RISK_POLICY_REASSESSMENT",
            "NO_PERSISTENT_STATE_CERTIFICATION",
            "NO_EXTERNAL_TRADING_AUTHORIZATION",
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
