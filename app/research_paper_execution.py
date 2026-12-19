"""Isolated synthetic order execution adapter.

Uses accepted execution-cost accounting and order lifecycle
components. No broker, network, production data or model access.
"""

from copy import deepcopy
from dataclasses import fields
from decimal import Decimal, localcontext

from app.research_execution_costs import (
    ExecutionCostConfig,
    calculate_fill,
)

from app.research_paper_orders import (
    SyntheticOrderBook,
    ACTIVE_STATES,
    AUTHORIZATION_FIELDS,
    _identifier,
    _timestamp,
    _iso,
    _decimal,
    _decimal_text,
    _fingerprint,
)


class SyntheticExecutionEngine:
    """Single-writer synthetic execution environment."""

    def __init__(
        self,
        *,
        order_book,
        cost_config,
        fixture_mode=False,
    ):

        if fixture_mode is not True:
            raise PermissionError(
                "Synthetic fixture mode required"
            )

        if type(order_book) is not SyntheticOrderBook:
            raise TypeError(
                "Expected SyntheticOrderBook"
            )

        if type(cost_config) is not ExecutionCostConfig:
            raise TypeError(
                "Expected ExecutionCostConfig"
            )

        # The existing cost engine applies fixed and minimum
        # fees per calculate_fill call. Until order-level fee
        # allocation exists, prohibit those configurations.

        if (
            cost_config.fixed_order_fee != 0
            or cost_config.minimum_order_fee != 0
        ):
            raise ValueError(
                "Order-level fixed and minimum fees "
                "are not supported for partial execution"
            )

        self._book = order_book
        self._config = cost_config
        self._observations = {}
        self._attempts = []
        self._attempt_ids = set()
        self._last_timestamp = None

    def _config_payload(self):

        return {
            field.name: _decimal_text(
                getattr(self._config, field.name)
            )
            for field in fields(self._config)
        }

    def execute(
        self,
        *,
        order_id,
        observation_id,
        symbol,
        reference_price,
        available_quantity,
        timestamp,
        attempt_id,
        fill_id,
        event_id,
    ):

        order_id = _identifier(
            order_id, "order_id"
        )

        observation_id = _identifier(
            observation_id, "observation_id"
        )

        attempt_id = _identifier(
            attempt_id, "attempt_id"
        )

        fill_id = _identifier(
            fill_id, "fill_id"
        )

        event_id = _identifier(
            event_id, "event_id"
        )

        symbol = _identifier(symbol, "symbol")

        if symbol != symbol.upper():
            raise ValueError(
                "Canonical uppercase symbol required"
            )

        if attempt_id in self._attempt_ids:
            raise ValueError(
                "Duplicate execution attempt"
            )

        current = _timestamp(timestamp)

        if (
            self._last_timestamp is not None
            and current < self._last_timestamp
        ):
            raise ValueError(
                "Execution chronology violation"
            )

        if (
            type(available_quantity) is not int
            or available_quantity < 0
            or available_quantity > 100000000
        ):
            raise ValueError(
                "Invalid available quantity"
            )

        reference = _decimal(
            reference_price,
            "reference_price",
        )

        order = self._book.get_order(order_id)

        if order["status"] not in ACTIVE_STATES:
            raise ValueError(
                "Order is not active"
            )

        if order["symbol"] != symbol:
            raise ValueError(
                "Observation symbol mismatch"
            )

        if current <= _timestamp(
            order["updated_at"]
        ):
            raise ValueError(
                "Observation must follow latest order event"
            )

        book_snapshot = self._book.snapshot()

        if book_snapshot["events"]:

            last_event = book_snapshot["events"][-1]

            if current < _timestamp(
                last_event["timestamp"]
            ):
                raise ValueError(
                    "Observation precedes order book state"
                )

        observation = {
            "observation_id": observation_id,
            "symbol": symbol,
            "reference_price": _decimal_text(
                reference
            ),
            "available_quantity": available_quantity,
            "timestamp": _iso(current),
        }

        observation_fingerprint = _fingerprint(
            observation
        )

        previous = self._observations.get(
            observation_id
        )

        if previous is not None:

            if (
                previous["observation_fingerprint"]
                != observation_fingerprint
            ):
                raise ValueError(
                    "Conflicting observation identity"
                )

            consumed = previous["consumed_quantity"]

        else:

            consumed = 0

        remaining_liquidity = (
            available_quantity - consumed
        )

        quantity = min(
            remaining_liquidity,
            order["remaining_quantity"],
        )

        result = {
            "attempt_id": attempt_id,
            "order_id": order_id,
            "symbol": symbol,
            "side": order["side"],
            "observation": observation,
            "observation_fingerprint":
                observation_fingerprint,
            "order_status_before": order["status"],
            "order_status_after": order["status"],
            "filled_quantity": 0,
            "reference_price": _decimal_text(
                reference
            ),
            "execution_price": None,
            "reference_notional": "0",
            "execution_notional": "0",
            "commission": "0",
            "slippage_cost": "0",
            "total_execution_cost": "0",
            "cash_flow": "0",
            "fill_id": None,
            "event_id": None,
            "status": "NO_FILL",
            "reason": None,
            "cost_config": self._config_payload(),
            "research_only": True,
            "fixture_mode": True,
        }

        if quantity == 0:

            result["reason"] = (
                "INSUFFICIENT_SYNTHETIC_LIQUIDITY"
            )

        else:

            with localcontext() as context:

                context.prec = 50

                modeled = calculate_fill(
                    order["side"],
                    reference,
                    quantity,
                    self._config,
                )

                execution_price = _decimal(
                    modeled.execution_price,
                    "execution_price",
                )

                limit_violated = False

                if order["order_type"] == "LIMIT":

                    limit = Decimal(
                        order["limit_price"]
                    )

                    limit_violated = (
                        (
                            order["side"] == "BUY"
                            and execution_price > limit
                        )
                        or (
                            order["side"] == "SELL"
                            and execution_price < limit
                        )
                    )

                if limit_violated:

                    result["reason"] = (
                        "LIMIT_PRICE_NOT_EXECUTABLE"
                    )

                else:

                    commission = _decimal(
                        modeled.commission,
                        "commission",
                        allow_zero=True,
                    )

                    accounting = {
                        "execution_price":
                            _decimal_text(
                                execution_price
                            ),
                        "reference_notional":
                            _decimal_text(
                                modeled.reference_notional
                            ),
                        "execution_notional":
                            _decimal_text(
                                modeled.execution_notional
                            ),
                        "commission":
                            _decimal_text(commission),
                        "slippage_cost":
                            _decimal_text(
                                modeled.slippage_cost
                            ),
                        "total_execution_cost":
                            _decimal_text(
                                modeled.total_execution_cost
                            ),
                        "cash_flow":
                            _decimal_text(
                                modeled.cash_flow
                            ),
                    }

                    updated = self._book.apply_fill(
                        order_id=order_id,
                        fill_id=fill_id,
                        quantity=quantity,
                        price=execution_price,
                        fee=commission,
                        event_id=event_id,
                        timestamp=_iso(current),
                    )

                    consumed += quantity

                    result.update(accounting)

                    result.update({
                        "status": "FILL_APPLIED",
                        "reason": "SYNTHETIC_EXECUTION",
                        "filled_quantity": quantity,
                        "fill_id": fill_id,
                        "event_id": event_id,
                        "order_status_after":
                            updated["status"],
                    })

        result["remaining_observation_quantity"] = (
            available_quantity - consumed
        )

        result["attempt_fingerprint"] = (
            _fingerprint(result)
        )

        self._observations[observation_id] = {
            "observation": deepcopy(observation),
            "observation_fingerprint":
                observation_fingerprint,
            "consumed_quantity": consumed,
        }

        self._attempts.append(deepcopy(result))
        self._attempt_ids.add(attempt_id)
        self._last_timestamp = current

        return deepcopy(result)

    def snapshot(self):

        with localcontext() as context:

            context.prec = 50

            fills = [
                item
                for item in self._attempts
                if item["status"] == "FILL_APPLIED"
            ]

            totals = {}

            for name in (
                "reference_notional",
                "execution_notional",
                "commission",
                "slippage_cost",
                "total_execution_cost",
                "cash_flow",
            ):

                totals[name] = _decimal_text(
                    sum(
                        (
                            Decimal(item[name])
                            for item in fills
                        ),
                        Decimal("0"),
                    )
                )

        result = {
            "status":
                "SYNTHETIC_EXECUTION_REPORT_COMPLETE",
            "schema_version": "1.0",
            "research_only": True,
            "fixture_mode": True,
            "attempt_count": len(self._attempts),
            "fill_count": len(fills),
            "no_fill_count":
                len(self._attempts) - len(fills),
            "observation_count":
                len(self._observations),
            "filled_quantity": sum(
                item["filled_quantity"]
                for item in fills
            ),
            "totals": totals,
            "cost_config": self._config_payload(),
            "attempts": deepcopy(self._attempts),
            "observations": [
                deepcopy(self._observations[key])
                for key in sorted(self._observations)
            ],
            "order_book_fingerprint":
                self._book.snapshot()[
                    "report_fingerprint"
                ],
            "broker_connected": False,
            "external_orders_submitted": False,
            "production_data_accessed": False,
            "capital_protection_integrated": False,
            "portfolio_accounting_integrated": False,
            "limitations": [
                "SYNTHETIC_INPUTS_ONLY",
                "CALLER_SUPPLIED_LIQUIDITY",
                "CALLER_SUPPLIED_TIMESTAMPS",
                "NO_INDEPENDENT_MARKET_PROVENANCE",
                "NO_EXCHANGE_SESSION_VALIDATION",
                "NO_ORDER_QUEUE_OR_MARKET_IMPACT",
                "NO_CASH_OR_POSITION_VALIDATION",
                "NO_ORDER_LEVEL_FIXED_OR_MINIMUM_FEES",
                "EXACT_DECIMAL_PRECISION_REQUIRED",
                "IN_MEMORY_SINGLE_WRITER",
                "OBSERVATION_IDENTITY_NOT_AUTHENTICATED",
                "NO_PERSISTENT_RESTART_RECOVERY",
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
