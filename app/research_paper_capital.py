"""Synthetic paper capital protection.

Isolated single-writer controller with staged state transitions,
cash/share reservations and accepted portfolio capital rules.

No external execution or operational trading authorization.
"""

from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path
import sqlite3
from dataclasses import fields
from decimal import Decimal, localcontext

from app.position_sizing import (
    CapitalProtectionLimits,
    CapitalPosition,
    CapitalCandidate,
    assess_portfolio_capital,
)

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

from app.research_paper_execution import (
    SyntheticExecutionEngine,
)

from app.research_paper_ledger import (
    build_paper_ledger,
)


ZERO = Decimal("0")


def _journal_digest(value):
    return (
        type(value) is str and len(value) == 64
        and all(c in "0123456789abcdef" for c in value)
    )


def _journal_path(path):
    path = Path(path).resolve()
    if (
        not path.name.endswith(".safety.synthetic.sqlite3")
        or path.is_relative_to(Path(__file__).resolve().parents[1])
    ):
        raise ValueError("External synthetic safety journal required")
    return path


def _journal_json(record):
    return json.dumps(
        record, sort_keys=True, separators=(",", ":"),
        ensure_ascii=True, allow_nan=False,
    )


def _journal_connection(path, mode):
    return sqlite3.connect(
        _journal_path(path).as_uri() + "?mode=" + mode,
        uri=True, timeout=5,
    )


def _journal_record(index, previous, policy, kind, timestamp, event):
    return {
        "index": index, "previous": previous,
        "policy_fingerprint": policy, "kind": kind,
        "timestamp": timestamp, "event": event,
    }


def _journal_read(connection, expected_head, policy):
    if not _journal_digest(expected_head) or not _journal_digest(policy):
        raise ValueError("Independent synthetic anchor required")
    previous = None
    last_time = None
    halted = False
    count = 0
    for index, encoded, digest in connection.execute(
        "SELECT sequence, record, digest FROM safety_events ORDER BY sequence"
    ):
        record = json.loads(encoded)
        if (
            type(record) is not dict
            or set(record) != {
                "index", "previous", "policy_fingerprint",
                "kind", "timestamp", "event",
            }
            or index != count
            or type(record["index"]) is not int
            or record["index"] != index
            or record["previous"] != previous
            or record["policy_fingerprint"] != policy
            or not _journal_digest(digest)
            or _journal_json(record) != encoded
            or _fingerprint(record) != digest
            or type(record["event"]) is not dict
        ):
            raise ValueError("Safety journal integrity failure")
        kind = record["kind"]
        timestamp = _timestamp(record["timestamp"])
        if (
            (index == 0 and (kind != "GENESIS" or record["event"] != {}))
            or (index > 0 and kind not in {"SUBMIT", "EXECUTE", "CANCEL", "HALT"})
            or (last_time is not None and timestamp < last_time)
            or (halted and kind == "HALT")
        ):
            raise ValueError("Safety journal chronology or event failure")
        if kind == "HALT":
            halted = True
        previous = digest
        last_time = timestamp
        count += 1
    if not count or previous != expected_head:
        raise ValueError("Safety journal head mismatch")
    return count, last_time, halted


def initialize_safety_journal(*, path, policy_fingerprint, as_of,
                              fixture_mode=False):
    """Create a new fixture journal; retain its returned head outside the journal."""
    if fixture_mode is not True:
        raise PermissionError("Synthetic fixture mode required")
    if not _journal_digest(policy_fingerprint):
        raise ValueError("Capital policy fingerprint required")
    timestamp = _iso(_timestamp(as_of))
    path = _journal_path(path)
    # Exclusive file creation: never reset or replace an existing journal.
    with path.open("xb"):
        pass
    record = _journal_record(
        0, None, policy_fingerprint, "GENESIS", timestamp, {},
    )
    digest = _fingerprint(record)
    with closing(_journal_connection(path, "rw")) as connection:
        connection.execute("PRAGMA synchronous=FULL")
        with connection:
            connection.execute(
                "CREATE TABLE safety_events (sequence INTEGER PRIMARY KEY, "
                "record TEXT NOT NULL, digest TEXT NOT NULL)"
            )
            connection.execute(
                "INSERT INTO safety_events VALUES (?, ?, ?)",
                (0, _journal_json(record), digest),
            )
    return digest


def _verify_safety_journal(path, expected_head, policy):
    with closing(_journal_connection(path, "ro")) as connection:
        return _journal_read(connection, expected_head, policy)


def _append_safety_journal(path, expected_head, policy, kind, timestamp, event):
    with closing(_journal_connection(path, "rw")) as connection:
        connection.execute("PRAGMA synchronous=FULL")
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            count, latest, halted = _journal_read(
                connection, expected_head, policy,
            )
            if _timestamp(timestamp) < latest or (halted and kind == "HALT"):
                raise ValueError("Safety journal chronology or halt violation")
            record = _journal_record(
                count, expected_head, policy, kind, timestamp, event,
            )
            digest = _fingerprint(record)
            connection.execute(
                "INSERT INTO safety_events VALUES (?, ?, ?)",
                (count, _journal_json(record), digest),
            )
    return digest


class SyntheticCapitalController:

    def __init__(
        self,
        *,
        initial_cash,
        limits,
        cost_config,
        as_of,
        fixture_mode=False,
        max_exposure_amount=None,
        safety_journal_path=None,
        expected_safety_head=None,
    ):

        if fixture_mode is not True:
            raise PermissionError(
                "Synthetic fixture mode required"
            )

        if type(limits) is not CapitalProtectionLimits:
            raise TypeError(
                "Explicit capital limits required"
            )

        if type(cost_config) is not ExecutionCostConfig:
            raise TypeError(
                "Explicit execution costs required"
            )

        self._initial_cash = _decimal_text(
            _decimal(initial_cash, "initial_cash")
        )

        self._limits = deepcopy(limits)
        self._cost_config = deepcopy(cost_config)

        self._max_exposure_amount = (
            None if max_exposure_amount is None
            else _decimal_text(
                _decimal(
                    max_exposure_amount,
                    "max_exposure_amount",
                )
            )
        )
        self._as_of = _timestamp(as_of)

        self._book = SyntheticOrderBook(
            fixture_mode=True
        )

        self._engine = SyntheticExecutionEngine(
            order_book=self._book,
            cost_config=self._cost_config,
            fixture_mode=True,
        )

        self._metadata = {}
        self._marks = {}

        self._entry_halted = False
        self._halt_event = None
        self._halt_persistence_failed = False

        self._policy_fingerprint = _fingerprint(
            self._policy_payload()
        )

        self._safety_path = None
        self._safety_head = None
        self._restart_requires_reconciliation = False
        if safety_journal_path is not None or expected_safety_head is not None:
            if safety_journal_path is None or expected_safety_head is None:
                raise PermissionError("Complete safety journal anchor required")
            self._safety_path = str(_journal_path(safety_journal_path))
            self._safety_head = expected_safety_head
            try:
                count, latest, _ = _verify_safety_journal(
                    self._safety_path, self._safety_head,
                    self._policy_fingerprint,
                )
                if self._as_of < latest:
                    raise ValueError("Controller precedes journal")
            except (OSError, sqlite3.Error, ValueError, TypeError) as exc:
                raise PermissionError("SAFETY_JOURNAL_INVALID") from exc
            # We have not reconstructed the positions or outstanding orders.
            self._restart_requires_reconciliation = count > 1

    def _policy_payload(self):

        if type(self._limits) is not CapitalProtectionLimits:
            raise ValueError("Invalid capital policy")

        return {
            "initial_cash": self._initial_cash,
            "max_exposure_amount": self._max_exposure_amount,
            "limits": {
                field.name: str(
                    getattr(self._limits, field.name)
                )
                for field in fields(self._limits)
            },
            "cost_config": {
                field.name: _decimal_text(
                    getattr(self._cost_config, field.name)
                )
                for field in fields(self._cost_config)
            },
        }

    def _entry_block_reason(self):

        if getattr(self, "_entry_halted", None) is True:
            return "EMERGENCY_HALT"

        if getattr(self, "_entry_halted", None) is not False:
            return "INVALID_HALT_STATE"

        if getattr(self, "_halt_event", False) is not None:
            return "INVALID_HALT_STATE"

        try:
            payload = self._policy_payload()

            if (
                _fingerprint(payload)
                != self._policy_fingerprint
            ):
                return "CAPITAL_POLICY_INTEGRITY_FAILURE"

            if (
                payload["cost_config"]
                != self._engine._config_payload()
            ):
                return "EXECUTION_POLICY_INTEGRITY_FAILURE"

        except (
            AttributeError,
            TypeError,
            ValueError,
            ArithmeticError,
        ):
            return "INVALID_CAPITAL_POLICY"

        if self._safety_path is not None:
            try:
                _, _, halted = _verify_safety_journal(
                    self._safety_path, self._safety_head,
                    self._policy_fingerprint,
                )
            except (OSError, sqlite3.Error, ValueError, TypeError):
                return "SAFETY_JOURNAL_INVALID"
            if halted:
                return "PERSISTENT_EMERGENCY_HALT"
            if self._restart_requires_reconciliation:
                return "RESTART_RECONCILIATION_REQUIRED"

        return None

    def _require_new_exposure(self):

        reason = self._entry_block_reason()

        if reason is not None:
            raise PermissionError(reason)

    def halt_new_exposure(self, *, timestamp, reason, evidence_fingerprint=None):

        """One-way halt; journal append precedes the committed transition."""

        if self._halt_persistence_failed:
            raise PermissionError("SAFETY_HALT_PERSISTENCE_FAILED")
        if getattr(self, "_entry_halted", None) is True:
            return deepcopy(self._halt_event)

        reason = _identifier(reason, "halt_reason")
        if evidence_fingerprint is not None and not _journal_digest(evidence_fingerprint):
            raise ValueError("Invalid halt evidence fingerprint")

        staged = self._stage()
        staged._advance(timestamp)

        staged._entry_halted = True
        staged._halt_event = {
            "status": "EMERGENCY_HALT",
            "timestamp": _iso(staged._as_of),
            "reason": reason,
        }
        if evidence_fingerprint is not None:
            staged._halt_event["evidence_fingerprint"] = evidence_fingerprint

        try:
            self._commit(staged, kind="HALT", event=staged._halt_event)
        except Exception:
            # A failed durable write must not leave the current instance active.
            self._entry_halted = True
            self._halt_event = deepcopy(staged._halt_event)
            self._halt_persistence_failed = True
            raise
        return deepcopy(self._halt_event)

    def apply_model_lifecycle_report(self, *, report,
                                     expected_report_fingerprint, timestamp):
        """A lifecycle report can stop exposure, never authorize or resume it."""
        from app.research_model_retraining_policy import (
            AUTHORIZATION_FIELDS as MODEL_AUTHORIZATION_FIELDS,
            _fingerprint as model_fingerprint,
        )

        reason = "MODEL_LIFECYCLE_EVIDENCE_INVALID"
        bound_digest = None
        try:
            if type(report) is not dict:
                raise ValueError("Invalid lifecycle report")
            payload = deepcopy(report)
            digest = payload.pop("report_fingerprint")
            if (
                not _journal_digest(expected_report_fingerprint)
                or digest != expected_report_fingerprint
                or model_fingerprint(payload) != digest
                or report["status"] != "SYNTHETIC_MODEL_LIFECYCLE_COMPLETE"
                or report["fixture_mode"] is not True
                or report["research_only"] is not True
                or any(report.get(field) is not False for field in (
                    *MODEL_AUTHORIZATION_FIELDS, "model_loaded",
                    "registry_modified", "champion_replaced",
                    "rollback_executed", "independent_authority_verified",
                ))
                or _timestamp(report["as_of"]) > _timestamp(timestamp)
            ):
                raise ValueError("Invalid lifecycle evidence")
            bound_digest = digest
            decision = report["decision"]
            if decision == "KEEP_ACTIVE_FOR_SYNTHETIC_REVIEW":
                if (
                    report["synthetic_new_exposure_blocked"] is not False
                    or not report["active_model_id"]
                    or report["selected_model_id"] != report["active_model_id"]
                ):
                    raise ValueError("Invalid healthy report")
                # A healthy report is not permission to clear a halt.
                return None
            if decision == "SUSPEND_NEW_EXPOSURE":
                reason = "MODEL_LIFECYCLE_SUSPENDED"
            elif decision == "SELECT_ROLLBACK_FOR_SYNTHETIC_REVIEW":
                reason = "MODEL_ROLLBACK_REVIEW_REQUIRED"
        except (KeyError, ValueError, TypeError, ArithmeticError):
            pass
        return self.halt_new_exposure(
            timestamp=timestamp, reason=reason, evidence_fingerprint=bound_digest,
        )

    def _stage(self):

        return deepcopy(self)

    def _commit(self, staged, *, kind, event):
        if self._safety_path is not None:
            with localcontext() as context:
                context.prec = 50
                evidence = {
                    "event": deepcopy(event),
                    "order_book": staged._book.snapshot()["report_fingerprint"],
                    "execution": staged._engine.snapshot()["report_fingerprint"],
                    "ledger": staged._ledger()["report_fingerprint"],
                }
            staged._safety_head = _append_safety_journal(
                self._safety_path, self._safety_head,
                self._policy_fingerprint, kind, _iso(staged._as_of),
                evidence,
            )
        self.__dict__ = staged.__dict__

    def _advance(self, timestamp):

        current = _timestamp(timestamp)

        if current < self._as_of:
            raise ValueError(
                "Controller chronology violation"
            )

        self._as_of = current

    def _ledger(self):

        quantities = {}

        for attempt in self._engine.snapshot()["attempts"]:

            if attempt["status"] != "FILL_APPLIED":
                continue

            symbol = attempt["symbol"]
            quantity = attempt["filled_quantity"]

            if attempt["side"] == "SELL":
                quantity = -quantity

            quantities[symbol] = (
                quantities.get(symbol, 0) + quantity
            )

        marks = {
            symbol: {
                "price": self._marks[symbol],
                "timestamp": _iso(self._as_of),
            }
            for symbol, quantity in quantities.items()
            if quantity > 0
        }

        return build_paper_ledger(
            execution_report=self._engine.snapshot(),
            initial_cash=self._initial_cash,
            marks=marks,
            as_of=_iso(self._as_of),
            fixture_mode=True,
        )

    def _reservations(self):

        result = []

        for order in self._book.snapshot()["orders"]:

            if order["status"] not in ACTIVE_STATES:
                continue

            meta = self._metadata[order["order_id"]]

            quantity = order["remaining_quantity"]

            if order["side"] == "BUY":

                cash = (
                    Decimal(meta["unit_cash"])
                    * quantity
                )

                risk = (
                    Decimal(meta["unit_risk"])
                    * quantity
                )

            else:

                cash = ZERO
                risk = ZERO

            result.append({
                "order_id": order["order_id"],
                "symbol": order["symbol"],
                "side": order["side"],
                "quantity": quantity,
                "reserved_cash": _decimal_text(cash),
                "reserved_risk": _decimal_text(risk),
                "reserved_shares": (
                    quantity
                    if order["side"] == "SELL"
                    else 0
                ),
            })

        return result

    def _position_metadata(self, symbol):

        for order in reversed(
            self._book.snapshot()["orders"]
        ):

            if (
                order["symbol"] == symbol
                and order["side"] == "BUY"
                and order["filled_quantity"] > 0
            ):
                return self._metadata[
                    order["order_id"]
                ]

        raise ValueError(
            "Missing position risk metadata"
        )

    def _projected_account(self):

        ledger = self._ledger()

        cash = Decimal(ledger["cash"])

        projected = {}

        for position in ledger["positions"]:

            quantity = position["quantity"]

            if quantity == 0:
                continue

            symbol = position["symbol"]

            meta = self._position_metadata(symbol)

            value = Decimal(position["market_value"])

            # Conservative original modeled stop risk.
            risk = (
                Decimal(meta["unit_risk"])
                * quantity
            )

            if risk > value:
                raise ValueError(
                    "Position risk evidence invalid"
                )

            projected[symbol] = {
                "sector": meta["sector"],
                "value": value,
                "risk": risk,
            }

        for reservation in self._reservations():

            if reservation["side"] != "BUY":
                continue

            meta = self._metadata[
                reservation["order_id"]
            ]

            symbol = reservation["symbol"]

            quantity = reservation["quantity"]

            cash -= Decimal(
                reservation["reserved_cash"]
            )

            value = (
                Decimal(meta["entry_ceiling"])
                * quantity
            )

            risk = Decimal(
                reservation["reserved_risk"]
            )

            if symbol not in projected:

                projected[symbol] = {
                    "sector": meta["sector"],
                    "value": ZERO,
                    "risk": ZERO,
                }

            projected[symbol]["value"] += value
            projected[symbol]["risk"] += risk

        if cash < ZERO:
            raise ValueError(
                "INSUFFICIENT_UNRESERVED_CASH"
            )

        positions = tuple(
            CapitalPosition(
                symbol=symbol,
                sector=item["sector"],
                market_value=item["value"],
                remaining_stop_risk=item["risk"],
            )
            for symbol, item in sorted(
                projected.items()
            )
        )

        equity = cash + sum(
            (p.market_value for p in positions),
            ZERO,
        )

        if equity <= ZERO:
            raise ValueError(
                "Nonpositive projected equity"
            )

        return cash, equity, positions

    def _assess(self, candidates=()):

        cash, equity, positions = (
            self._projected_account()
        )

        assessment = assess_portfolio_capital(
            cash=cash,
            equity=equity,
            positions=positions,
            candidates=candidates,
            limits=self._limits,
        )

        if (
            not candidates
            and self._max_exposure_amount is not None
            and assessment["portfolio_exposure"]
                > Decimal(self._max_exposure_amount)
        ):
            raise ValueError(
                "HARD_EXPOSURE_LIMIT_EXCEEDED"
            )

        return assessment

    def _verify_reservations(self):

        ledger = self._ledger()

        held = {
            position["symbol"]: position["quantity"]
            for position in ledger["positions"]
        }

        reservations = self._reservations()

        reserved_cash = sum(
            (
                Decimal(item["reserved_cash"])
                for item in reservations
            ),
            ZERO,
        )

        if reserved_cash > Decimal(ledger["cash"]):
            raise ValueError(
                "INSUFFICIENT_UNRESERVED_CASH"
            )

        reserved_shares = {}

        for item in reservations:

            symbol = item["symbol"]

            reserved_shares[symbol] = (
                reserved_shares.get(symbol, 0)
                + item["reserved_shares"]
            )

        for symbol, quantity in reserved_shares.items():

            if quantity > held.get(symbol, 0):
                raise ValueError(
                    "INSUFFICIENT_UNRESERVED_SHARES"
                )

        return ledger

    def submit_order(
        self,
        *,
        order_id,
        client_order_id,
        symbol,
        side,
        quantity,
        order_type,
        event_id,
        acceptance_event_id,
        timestamp,
        approved,
        sector=None,
        entry_ceiling=None,
        stop=None,
        requested_allocation_pct="100",
        limit_price=None,
    ):

        if approved is not True:
            raise PermissionError(
                "Explicit synthetic candidate approval required"
            )

        if side == "BUY":
            self._require_new_exposure()

        staged = self._stage()

        with localcontext() as context:

            context.prec = 50

            staged._advance(timestamp)

            order = staged._book.create_order(
                order_id=order_id,
                client_order_id=client_order_id,
                symbol=symbol,
                side=side,
                quantity=quantity,
                order_type=order_type,
                event_id=event_id,
                timestamp=timestamp,
                limit_price=limit_price,
            )

            if side == "BUY":

                ceiling = _decimal(
                    entry_ceiling,
                    "entry_ceiling",
                )

                stop_price = _decimal(
                    stop,
                    "stop",
                )

                if not ZERO < stop_price < ceiling:
                    raise ValueError("Invalid stop")

                if (
                    order_type == "LIMIT"
                    and Decimal(order["limit_price"])
                    > ceiling
                ):
                    raise ValueError(
                        "Limit exceeds reservation ceiling"
                    )

                sector = _identifier(
                    sector, "sector"
                )

                buy_cost = calculate_fill(
                    "BUY",
                    ceiling,
                    1,
                    staged._cost_config,
                )

                exit_cost = calculate_fill(
                    "SELL",
                    stop_price,
                    1,
                    staged._cost_config,
                )

                entry_cost = Decimal(
                    buy_cost.total_execution_cost
                )

                exit_cost_per_share = Decimal(
                    exit_cost.total_execution_cost
                )

                candidate = CapitalCandidate(
                    symbol=symbol,
                    sector=sector,
                    rank=1,
                    entry=ceiling,
                    stop=stop_price,
                    requested_allocation_pct=(
                        requested_allocation_pct
                    ),
                    approved=True,
                    entry_cost_per_share=entry_cost,
                    exit_cost_per_share=(
                        exit_cost_per_share
                    ),
                )

                assessment = staged._assess(
                    (candidate,)
                )

                decision = assessment["decisions"][0]

                if (
                    decision["status"]
                    != "RESEARCH_ALLOCATION"
                    or decision["shares"] < quantity
                ):
                    raise ValueError(
                        "CAPITAL_ALLOCATION_REJECTED:"
                        + str(decision["reason"])
                    )

                unit_cash = ceiling + entry_cost

                unit_risk = (
                    ceiling - stop_price
                    + entry_cost
                    + exit_cost_per_share
                )

                staged._metadata[order_id] = {
                    "sector": sector,
                    "entry_ceiling":
                        _decimal_text(ceiling),
                    "stop":
                        _decimal_text(stop_price),
                    "unit_cash":
                        _decimal_text(unit_cash),
                    "unit_risk":
                        _decimal_text(unit_risk),
                }

            else:

                if any(
                    value is not None
                    for value in (
                        sector,
                        entry_ceiling,
                        stop,
                    )
                ):
                    raise ValueError(
                        "Unexpected sell risk metadata"
                    )

                staged._metadata[order_id] = {
                    "sector": None,
                    "entry_ceiling": None,
                    "stop": None,
                    "unit_cash": "0",
                    "unit_risk": "0",
                }

            accepted = staged._book.accept_order(
                order_id=order_id,
                event_id=acceptance_event_id,
                timestamp=timestamp,
            )

            staged._verify_reservations()

            if side == "BUY":

                if staged._assess()[
                    "existing_limit_breach"
                ]:
                    raise ValueError(
                        "PROJECTED_PORTFOLIO_LIMIT_BREACH"
                    )

        self._commit(staged, kind="SUBMIT", event=accepted)

        return accepted

    def execute(self, **arguments):

        staged = self._stage()

        with localcontext() as context:

            context.prec = 50

            staged._advance(arguments["timestamp"])

            order_id = arguments["order_id"]

            order = staged._book.get_order(order_id)

            if order["side"] == "BUY":
                staged._require_new_exposure()

            staged._verify_reservations()

            if order["side"] == "BUY":

                if staged._assess()[
                    "existing_limit_breach"
                ]:
                    raise ValueError(
                        "PROJECTED_PORTFOLIO_LIMIT_BREACH"
                    )

                meta = staged._metadata[order_id]

                reference = _decimal(
                    arguments["reference_price"],
                    "reference_price",
                )

                if reference > Decimal(
                    meta["entry_ceiling"]
                ):
                    raise ValueError(
                        "RESERVATION_PRICE_CEILING_EXCEEDED"
                    )

            result = staged._engine.execute(
                **arguments
            )

            if result["status"] == "FILL_APPLIED":

                if order["side"] == "BUY":

                    actual_cash = -Decimal(
                        result["cash_flow"]
                    )

                    allowed_cash = (
                        Decimal(meta["unit_cash"])
                        * result["filled_quantity"]
                    )

                    if actual_cash > allowed_cash:
                        raise ValueError(
                            "FILL_EXCEEDS_CASH_RESERVATION"
                        )

                staged._marks[result["symbol"]] = (
                    result["reference_price"]
                )

            staged._verify_reservations()

            if (
                order["side"] == "BUY"
                and staged._assess()[
                    "existing_limit_breach"
                ]
            ):
                raise ValueError(
                    "POST_FILL_PORTFOLIO_LIMIT_BREACH"
                )

        self._commit(staged, kind="EXECUTE", event=result)

        return result

    def cancel_order(
        self,
        *,
        order_id,
        event_id,
        timestamp,
        reason="USER_CANCEL",
    ):

        staged = self._stage()

        staged._advance(timestamp)

        result = staged._book.cancel_order(
            order_id=order_id,
            event_id=event_id,
            timestamp=timestamp,
            reason=reason,
        )

        staged._verify_reservations()

        self._commit(staged, kind="CANCEL", event=result)

        return result

    def snapshot(self):

        with localcontext() as context:

            context.prec = 50

            ledger = self._verify_reservations()

            reservations = self._reservations()

            reserved_cash = sum(
                (
                    Decimal(item["reserved_cash"])
                    for item in reservations
                ),
                ZERO,
            )

            block_reason = self._entry_block_reason()
            result = {
                "status":
                    "SYNTHETIC_CAPITAL_CONTROLLER_COMPLETE",
                "schema_version": "1.0",
                "as_of": _iso(self._as_of),
                "research_only": True,
                "fixture_mode": True,
                "capital_protection_integrated": True,
                "safety": {
                    "new_exposure_blocked":
                        block_reason is not None,
                    "block_reason": block_reason,
                    "journal_configured": self._safety_path is not None,
                    "journal_head": self._safety_head,
                    "halt_persistence_failed": self._halt_persistence_failed,
                    "restart_requires_reconciliation":
                        self._restart_requires_reconciliation,
                    "halt_event":
                        deepcopy(getattr(self, "_halt_event", None)),
                    "policy_fingerprint":
                        getattr(self, "_policy_fingerprint", None),
                    "max_exposure_amount":
                        getattr(self, "_max_exposure_amount", None),
                },
                "pretrade_cash_reservation": True,
                "pretrade_share_reservation": True,
                "reserved_cash":
                    _decimal_text(reserved_cash),
                "available_cash": _decimal_text(
                    Decimal(ledger["cash"])
                    - reserved_cash
                ),
                "reservations": reservations,
                "order_metadata":
                    deepcopy(self._metadata),
                "order_book": self._book.snapshot(),
                "execution": self._engine.snapshot(),
                "ledger": ledger,
                "broker_connected": False,
                "external_orders_submitted": False,
                "production_data_accessed": False,
                "limitations": [
                    "SYNTHETIC_INPUTS_ONLY",
                    "SINGLE_WRITER_IN_MEMORY_CONTROLLER",
                    "STAGED_COPY_NOT_DATABASE_TRANSACTION",
                    "NO_POSITION_PYRAMIDING",
                    "LAST_EXECUTION_REFERENCE_VALUATION",
                    "NO_INDEPENDENT_MARK_PROVENANCE",
                    "CONSERVATIVE_ORIGINAL_STOP_RISK",
                    "STOP_LOSS_NOT_GUARANTEED",
                    "RESERVATION_ADJUSTED_PROJECTED_EQUITY",
                    "NO_SETTLEMENT_DELAY_MODEL",
                    "NO_CORPORATE_ACTION_ACCOUNTING",
                    "NO_PERSISTENT_RESTART_RECOVERY",
                    "OPTIONAL_SYNTHETIC_ACCEPTED_TRANSITION_JOURNAL",
                    "JOURNAL_HEAD_REQUIRES_INDEPENDENT_RETENTION",
                    "NO_IMMUTABLE_STORAGE_OR_COMPLETE_DECISION_AUDIT",
                    "IN_PROCESS_POLICY_INTEGRITY_ONLY",
                    "NO_AUTHENTICATED_ADMINISTRATIVE_AUTHORITY",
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
