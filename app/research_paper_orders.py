"""Isolated synthetic paper order lifecycle.

No broker connectivity, market data retrieval, model execution,
capital authorization or production integration.
"""

from copy import deepcopy
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json
import re


TERMINAL_STATES = frozenset({
    "FILLED",
    "CANCELED",
    "REJECTED",
})

ACTIVE_STATES = frozenset({
    "ACCEPTED",
    "PARTIALLY_FILLED",
})

AUTHORIZATION_FIELDS = (
    "model_execution_authorized",
    "training_authorized",
    "retraining_authorized",
    "champion_promotion_authorized",
    "rollback_authorized",
    "production_pipeline_authorized",
    "paper_trading_authorized",
    "live_trading_authorized",
    "economic_acceptance",
    "broker_connection_authorized",
    "capital_deployment_authorized",
)


def _identifier(value, name):

    if (
        type(value) is not str
        or not value
        or value != value.strip()
        or len(value) > 128
        or not re.fullmatch(
            r"[A-Za-z0-9_.:-]+",
            value,
        )
    ):
        raise ValueError(f"Invalid {name}")

    return value


def _timestamp(value):

    if type(value) is not str:
        raise ValueError("Timestamp must be a string")

    try:
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

    except ValueError as exc:
        raise ValueError("Invalid timestamp") from exc

    if (
        parsed.tzinfo is None
        or parsed.utcoffset() is None
    ):
        raise ValueError(
            "Timezone-aware timestamp required"
        )

    return parsed.astimezone(timezone.utc)


def _iso(value):

    return value.isoformat(
        timespec="microseconds"
    ).replace("+00:00", "Z")


def _quantity(value):

    if type(value) is not int or value <= 0:
        raise ValueError(
            "Positive whole-share quantity required"
        )

    return value


def _decimal(value, name, allow_zero=False):

    if type(value) not in (str, int, Decimal):
        raise ValueError(
            f"Invalid decimal representation: {name}"
        )

    try:
        number = Decimal(value)

    except (InvalidOperation, ValueError) as exc:
        raise ValueError(
            f"Invalid {name}"
        ) from exc

    if not number.is_finite():
        raise ValueError(f"Nonfinite {name}")

    if number < 0 or (
        number == 0 and not allow_zero
    ):
        raise ValueError(f"Invalid {name}")

    if number > Decimal("1000000000000"):
        raise ValueError(f"Excessive {name}")

    if number.as_tuple().exponent < -6:
        raise ValueError(
            f"Excess precision: {name}"
        )

    return number


def _decimal_text(value):

    if value == 0:
        return "0"

    text = format(value, "f")

    if "." in text:
        text = text.rstrip("0").rstrip(".")

    return text


def _fingerprint(value):

    payload = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("utf-8")

    return sha256(payload).hexdigest()


class SyntheticOrderBook:
    """In-memory synthetic order event processor."""

    def __init__(self, *, fixture_mode=False):

        if fixture_mode is not True:
            raise PermissionError(
                "Synthetic fixture mode required"
            )

        self._orders = {}
        self._events = []
        self._event_ids = set()
        self._fill_ids = set()
        self._client_ids = set()
        self._last_timestamp = None

    def _event_time(self, event_id, timestamp):

        event_id = _identifier(
            event_id,
            "event_id",
        )

        if event_id in self._event_ids:
            raise ValueError("Duplicate event_id")

        current = _timestamp(timestamp)

        if (
            self._last_timestamp is not None
            and current < self._last_timestamp
        ):
            raise ValueError(
                "Chronological event violation"
            )

        return current

    def _record(
        self,
        event_id,
        timestamp,
        order_id,
        event_type,
        details,
    ):

        previous = (
            self._events[-1]["event_fingerprint"]
            if self._events
            else None
        )

        event = {
            "sequence": len(self._events) + 1,
            "event_id": event_id,
            "timestamp": _iso(timestamp),
            "order_id": order_id,
            "event_type": event_type,
            "details": deepcopy(details),
            "previous_fingerprint": previous,
        }

        event["event_fingerprint"] = (
            _fingerprint(event)
        )

        self._events.append(event)
        self._event_ids.add(event_id)
        self._last_timestamp = timestamp

    def _get(self, order_id):

        if order_id not in self._orders:
            raise ValueError("Unknown order_id")

        return self._orders[order_id]

    def create_order(
        self,
        *,
        order_id,
        client_order_id,
        symbol,
        side,
        quantity,
        order_type,
        event_id,
        timestamp,
        limit_price=None,
    ):

        current = self._event_time(
            event_id,
            timestamp,
        )

        order_id = _identifier(
            order_id,
            "order_id",
        )

        client_order_id = _identifier(
            client_order_id,
            "client_order_id",
        )

        symbol = _identifier(symbol, "symbol")

        if symbol != symbol.upper():
            raise ValueError(
                "Canonical uppercase symbol required"
            )

        if order_id in self._orders:
            raise ValueError("Duplicate order_id")

        if client_order_id in self._client_ids:
            raise ValueError(
                "Duplicate client_order_id"
            )

        if side not in ("BUY", "SELL"):
            raise ValueError("Invalid side")

        quantity = _quantity(quantity)

        if quantity > 100000000:
            raise ValueError("Excessive quantity")

        if order_type not in ("MARKET", "LIMIT"):
            raise ValueError("Invalid order_type")

        if order_type == "LIMIT":

            limit_price = _decimal_text(
                _decimal(
                    limit_price,
                    "limit_price",
                )
            )

        elif limit_price is not None:

            raise ValueError(
                "Market order cannot have limit_price"
            )

        order = {
            "order_id": order_id,
            "client_order_id": client_order_id,
            "symbol": symbol,
            "side": side,
            "quantity": quantity,
            "order_type": order_type,
            "limit_price": limit_price,
            "status": "NEW",
            "filled_quantity": 0,
            "remaining_quantity": quantity,
            "filled_notional": "0",
            "total_fees": "0",
            "average_fill_price": None,
            "created_at": _iso(current),
            "updated_at": _iso(current),
            "terminal_reason": None,
            "fills": [],
        }

        self._record(
            event_id,
            current,
            order_id,
            "CREATE",
            order,
        )

        self._orders[order_id] = order
        self._client_ids.add(client_order_id)

        return deepcopy(order)

    def accept_order(
        self,
        *,
        order_id,
        event_id,
        timestamp,
    ):

        current = self._event_time(
            event_id,
            timestamp,
        )

        order = self._get(order_id)

        if order["status"] != "NEW":
            raise ValueError(
                "Only NEW orders can be accepted"
            )

        self._record(
            event_id,
            current,
            order_id,
            "ACCEPT",
            {},
        )

        order["status"] = "ACCEPTED"
        order["updated_at"] = _iso(current)

        return deepcopy(order)

    def reject_order(
        self,
        *,
        order_id,
        event_id,
        timestamp,
        reason,
    ):

        current = self._event_time(
            event_id,
            timestamp,
        )

        order = self._get(order_id)

        if order["status"] != "NEW":
            raise ValueError(
                "Only NEW orders can be rejected"
            )

        reason = _identifier(reason, "reason")

        self._record(
            event_id,
            current,
            order_id,
            "REJECT",
            {"reason": reason},
        )

        order["status"] = "REJECTED"
        order["terminal_reason"] = reason
        order["updated_at"] = _iso(current)

        return deepcopy(order)

    def cancel_order(
        self,
        *,
        order_id,
        event_id,
        timestamp,
        reason="USER_CANCEL",
    ):

        current = self._event_time(
            event_id,
            timestamp,
        )

        order = self._get(order_id)

        if order["status"] not in ACTIVE_STATES:
            raise ValueError(
                "Only active orders can be canceled"
            )

        reason = _identifier(reason, "reason")

        self._record(
            event_id,
            current,
            order_id,
            "CANCEL",
            {"reason": reason},
        )

        order["status"] = "CANCELED"
        order["terminal_reason"] = reason
        order["updated_at"] = _iso(current)

        return deepcopy(order)

    def apply_fill(
        self,
        *,
        order_id,
        fill_id,
        quantity,
        price,
        event_id,
        timestamp,
        fee="0",
    ):

        current = self._event_time(
            event_id,
            timestamp,
        )

        order = self._get(order_id)

        if order["status"] not in ACTIVE_STATES:
            raise ValueError(
                "Order is not eligible for fills"
            )

        fill_id = _identifier(fill_id, "fill_id")

        if fill_id in self._fill_ids:
            raise ValueError("Duplicate fill_id")

        quantity = _quantity(quantity)

        if quantity > order["remaining_quantity"]:
            raise ValueError("Order overfill")

        price = _decimal(price, "price")

        fee = _decimal(
            fee,
            "fee",
            allow_zero=True,
        )

        if order["order_type"] == "LIMIT":

            limit = Decimal(order["limit_price"])

            if (
                order["side"] == "BUY"
                and price > limit
            ):
                raise ValueError(
                    "Buy limit price violated"
                )

            if (
                order["side"] == "SELL"
                and price < limit
            ):
                raise ValueError(
                    "Sell limit price violated"
                )

        notional = price * quantity

        new_notional = (
            Decimal(order["filled_notional"])
            + notional
        )

        new_fees = (
            Decimal(order["total_fees"])
            + fee
        )

        new_quantity = (
            order["filled_quantity"]
            + quantity
        )

        remaining = (
            order["quantity"] - new_quantity
        )

        average = (
            new_notional / Decimal(new_quantity)
        ).quantize(Decimal("0.000001"))

        fill = {
            "fill_id": fill_id,
            "quantity": quantity,
            "price": _decimal_text(price),
            "fee": _decimal_text(fee),
            "notional": _decimal_text(notional),
            "timestamp": _iso(current),
        }

        self._record(
            event_id,
            current,
            order_id,
            "FILL",
            fill,
        )

        order["fills"].append(fill)
        self._fill_ids.add(fill_id)

        order["filled_quantity"] = new_quantity
        order["remaining_quantity"] = remaining

        order["filled_notional"] = (
            _decimal_text(new_notional)
        )

        order["total_fees"] = (
            _decimal_text(new_fees)
        )

        order["average_fill_price"] = (
            _decimal_text(average)
        )

        order["status"] = (
            "FILLED"
            if remaining == 0
            else "PARTIALLY_FILLED"
        )

        order["updated_at"] = _iso(current)

        return deepcopy(order)

    def get_order(self, order_id):

        return deepcopy(
            self._get(order_id)
        )

    def snapshot(self):

        orders = [
            deepcopy(self._orders[key])
            for key in sorted(self._orders)
        ]

        result = {
            "status": "SYNTHETIC_ORDER_BOOK_COMPLETE",
            "schema_version": "1.0",
            "research_only": True,
            "fixture_mode": True,
            "order_count": len(orders),
            "event_count": len(self._events),
            "orders": orders,
            "events": deepcopy(self._events),
            "active_order_count": sum(
                order["status"] in ACTIVE_STATES
                for order in orders
            ),
            "terminal_order_count": sum(
                order["status"] in TERMINAL_STATES
                for order in orders
            ),
            "broker_connected": False,
            "external_orders_submitted": False,
            "production_data_accessed": False,
            "capital_protection_integrated": False,
            "portfolio_accounting_integrated": False,
            "limitations": [
                "SYNTHETIC_INPUTS_ONLY",
                "IN_MEMORY_STATE_ONLY",
                "SINGLE_PROCESS_SINGLE_WRITER",
                "CALLER_SUPPLIED_FILL_EVENTS",
                "NO_MARKET_EXECUTION_MODEL",
                "NO_CASH_OR_POSITION_VALIDATION",
                "NO_BROKER_CONNECTION",
                "NO_PERSISTENT_RESTART_RECOVERY",
                "EVENT_HASHES_NOT_AUTHENTICATION",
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
