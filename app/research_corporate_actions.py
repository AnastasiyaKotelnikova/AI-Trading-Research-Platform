"""Research-only corporate action accounting.

Pure accounting functions with no market-data downloads,
model loading, file writes or production integration.

Requires verified corporate action records and compatible
as-traded, unadjusted market prices.
"""

from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal, InvalidOperation


class UnsupportedCorporateAction(ValueError):
    pass


def decimal_value(value):
    if isinstance(value, bool):
        raise ValueError("Boolean numeric input")

    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError("Invalid numeric input") from exc

    if not result.is_finite():
        raise ValueError("Nonfinite numeric input")

    return result


def canonical_date(value):
    if not isinstance(value, str):
        raise ValueError("Expected ISO date string")

    parsed = date.fromisoformat(value)

    if parsed.isoformat() != value:
        raise ValueError("Noncanonical date")

    return parsed


def validate_identifier(value):
    if (
        not isinstance(value, str)
        or not value
        or value.strip() != value
    ):
        raise ValueError("Invalid identifier")


@dataclass(frozen=True)
class PositionBasis:
    symbol: str
    shares: int
    reference_price: Decimal
    stop_price: Decimal
    target_price: Decimal
    original_notional: Decimal

    def __post_init__(self):
        validate_identifier(self.symbol)

        if (
            not isinstance(self.shares, int)
            or isinstance(self.shares, bool)
            or self.shares < 1
        ):
            raise ValueError("Invalid share quantity")

        for field in (
            "reference_price",
            "stop_price",
            "target_price",
            "original_notional",
        ):
            value = decimal_value(getattr(self, field))

            if value <= 0:
                raise ValueError("Invalid position basis")

            object.__setattr__(self, field, value)

        if not (
            self.stop_price
            < self.reference_price
            < self.target_price
        ):
            raise ValueError("Invalid execution thresholds")


@dataclass(frozen=True)
class CorporateAction:
    event_id: str
    symbol: str
    kind: str
    effective_date: str
    value: Decimal
    payment_date: str = None
    verified: bool = False

    def __post_init__(self):
        validate_identifier(self.event_id)
        validate_identifier(self.symbol)

        effective = canonical_date(self.effective_date)

        if self.verified is not True:
            raise ValueError("Unverified corporate action")

        if self.kind not in (
            "CASH_DIVIDEND",
            "STOCK_SPLIT",
        ):
            raise UnsupportedCorporateAction(
                f"Unsupported event: {self.kind}"
            )

        value = decimal_value(self.value)

        if value <= 0:
            raise ValueError("Invalid corporate action value")

        object.__setattr__(self, "value", value)

        if self.kind == "CASH_DIVIDEND":
            payment = canonical_date(self.payment_date)

            if payment < effective:
                raise ValueError("Payment precedes ex-date")

        elif self.payment_date is not None:
            raise ValueError("Split cannot have payment date")


@dataclass(frozen=True)
class DividendReceivable:
    event_id: str
    symbol: str
    ex_date: str
    payment_date: str
    entitled_shares: int
    amount: Decimal


@dataclass(frozen=True)
class ActionLedger:
    processed_event_ids: frozenset = frozenset()
    receivables: tuple = ()
    paid_event_ids: frozenset = frozenset()
    dividend_cash_received: Decimal = Decimal("0")


def apply_effective_action(
    ledger,
    action,
    position,
    session,
):
    """Apply a verified event before new session entries.

    position must represent ownership carried from the
    preceding session, not a newly opened ex-date position.

    Returns updated ledger and position.
    """

    canonical_date(session)

    if session != action.effective_date:
        raise ValueError("Incorrect effective session")

    if action.event_id in ledger.processed_event_ids:
        raise ValueError("Duplicate corporate action")

    if position is not None:
        if position.symbol != action.symbol:
            raise ValueError("Corporate action symbol mismatch")

    updated_position = position
    receivables = ledger.receivables

    if position is not None:

        if action.kind == "CASH_DIVIDEND":
            receivable = DividendReceivable(
                event_id=action.event_id,
                symbol=action.symbol,
                ex_date=action.effective_date,
                payment_date=action.payment_date,
                entitled_shares=position.shares,
                amount=(
                    Decimal(position.shares)
                    * action.value
                ),
            )

            receivables = receivables + (receivable,)

        elif action.kind == "STOCK_SPLIT":

            new_shares = (
                Decimal(position.shares)
                * action.value
            )

            if new_shares != new_shares.to_integral_value():
                raise UnsupportedCorporateAction(
                    "Fractional split entitlement requires "
                    "verified cash-in-lieu accounting"
                )

            if new_shares < 1:
                raise UnsupportedCorporateAction(
                    "Split leaves no whole shares"
                )

            updated_position = replace(
                position,
                shares=int(new_shares),
                reference_price=(
                    position.reference_price / action.value
                ),
                stop_price=(
                    position.stop_price / action.value
                ),
                target_price=(
                    position.target_price / action.value
                ),
            )

    updated_ledger = replace(
        ledger,
        processed_event_ids=(
            ledger.processed_event_ids
            | frozenset([action.event_id])
        ),
        receivables=receivables,
    )

    return updated_ledger, updated_position


def settle_dividends(ledger, as_of_date):
    """Credit each due receivable exactly once.

    Caller determines when settled cash becomes available
    for new orders. No early payment is assumed.
    """

    current = canonical_date(as_of_date)

    due = tuple(
        item
        for item in ledger.receivables
        if canonical_date(item.payment_date) <= current
    )

    due_ids = frozenset(
        item.event_id for item in due
    )

    if len(due_ids) != len(due):
        raise ValueError("Duplicate dividend receivable")

    if due_ids & ledger.paid_event_ids:
        raise ValueError("Dividend already credited")

    cash_credit = sum(
        (item.amount for item in due),
        Decimal("0"),
    )

    remaining = tuple(
        item
        for item in ledger.receivables
        if item.event_id not in due_ids
    )

    updated = replace(
        ledger,
        receivables=remaining,
        paid_event_ids=(
            ledger.paid_event_ids | due_ids
        ),
        dividend_cash_received=(
            ledger.dividend_cash_received + cash_credit
        ),
    )

    return updated, cash_credit


def receivable_value(ledger):
    """Unpaid dividend asset, separate from spendable cash."""

    return sum(
        (item.amount for item in ledger.receivables),
        Decimal("0"),
    )
