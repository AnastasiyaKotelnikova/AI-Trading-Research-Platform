def calculate_position_size(
    entry,
    stop_loss,
    trade_score,
    base_risk=100
):

    risk_per_share = entry - stop_loss

    if risk_per_share <= 0:
        return None


    # AI confidence adjustment
    if trade_score >= 90:
        risk_multiplier = 1.50

    elif trade_score >= 80:
        risk_multiplier = 1.25

    elif trade_score >= 70:
        risk_multiplier = 1.00

    elif trade_score >= 60:
        risk_multiplier = 0.75

    else:
        risk_multiplier = 0.50


    adjusted_risk = base_risk * risk_multiplier


    shares = int(adjusted_risk / risk_per_share)

    capital_required = round(shares * entry, 2)


    return {

        "Risk_Per_Share": round(risk_per_share, 2),

        "Risk_Multiplier": risk_multiplier,

        "Adjusted_Risk": round(adjusted_risk, 2),

        "Shares": shares,

        "Capital_Required": capital_required

    }


# ============================================================
# CONTROLLED RESEARCH PORTFOLIO CAPITAL PROTECTION
# ============================================================

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_FLOOR


def _capital_decimal(value):
    if isinstance(value, bool):
        raise ValueError("Boolean numeric input")

    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Invalid numeric input") from None

    if not result.is_finite():
        raise ValueError("Nonfinite numeric input")

    return result


def _capital_identity(value):
    if (
        not isinstance(value, str)
        or not value
        or value.strip() != value
    ):
        raise ValueError("Invalid identity")

    return value.upper()


def _capital_sector(value):
    result = _capital_identity(value)

    if result in {
        "UNKNOWN", "NONE", "NAN", "N/A", "UNCLASSIFIED"
    }:
        raise ValueError("Unknown sector")

    return result


@dataclass(frozen=True)
class CapitalProtectionLimits:
    max_positions: int
    max_position_pct: float
    max_trade_risk_pct: float
    max_portfolio_risk_pct: float
    max_exposure_pct: float
    max_sector_pct: float

    def __post_init__(self):
        if (
            type(self.max_positions) is not int
            or self.max_positions < 1
        ):
            raise ValueError("Invalid position limit")

        for name in (
            "max_position_pct",
            "max_trade_risk_pct",
            "max_portfolio_risk_pct",
            "max_exposure_pct",
            "max_sector_pct",
        ):
            value = _capital_decimal(getattr(self, name))

            if not Decimal("0") < value <= Decimal("100"):
                raise ValueError("Invalid limit: " + name)

            object.__setattr__(self, name, value)


@dataclass(frozen=True)
class CapitalPosition:
    symbol: str
    sector: str
    market_value: float
    remaining_stop_risk: float

    def __post_init__(self):
        object.__setattr__(
            self, "symbol", _capital_identity(self.symbol)
        )

        object.__setattr__(
            self, "sector", _capital_sector(self.sector)
        )

        for name in ("market_value", "remaining_stop_risk"):
            value = _capital_decimal(getattr(self, name))

            if value < 0:
                raise ValueError("Negative position value")

            object.__setattr__(self, name, value)

        if self.market_value <= 0:
            raise ValueError("Invalid position market value")

        if self.remaining_stop_risk > self.market_value:
            raise ValueError("Invalid long-position risk")


@dataclass(frozen=True)
class CapitalCandidate:
    symbol: str
    sector: str
    rank: int
    entry: float
    stop: float
    requested_allocation_pct: float
    approved: bool
    entry_cost_per_share: float
    exit_cost_per_share: float

    def __post_init__(self):
        object.__setattr__(
            self, "symbol", _capital_identity(self.symbol)
        )

        object.__setattr__(
            self, "sector", _capital_sector(self.sector)
        )

        if type(self.rank) is not int or self.rank < 1:
            raise ValueError("Invalid rank")

        if type(self.approved) is not bool:
            raise ValueError("Approval must be explicit boolean")

        for name in (
            "entry",
            "stop",
            "requested_allocation_pct",
            "entry_cost_per_share",
            "exit_cost_per_share",
        ):
            object.__setattr__(
                self,
                name,
                _capital_decimal(getattr(self, name)),
            )

        if not 0 < self.stop < self.entry:
            raise ValueError("Invalid entry or stop")

        if not 0 <= self.requested_allocation_pct <= 100:
            raise ValueError("Invalid requested allocation")

        if (
            self.entry_cost_per_share < 0
            or self.exit_cost_per_share < 0
        ):
            raise ValueError("Negative execution cost")


def assess_portfolio_capital(
    *,
    cash,
    equity,
    positions,
    candidates,
    limits,
):
    """Research-only long-position capital reservation.

    No model loading, market requests, orders, or file writes.
    Approval means eligible for research allocation only.

    Costs are caller-supplied per-share estimates.
    Stop risk is modeled risk, not a guaranteed maximum loss.
    """

    if not isinstance(limits, CapitalProtectionLimits):
        raise TypeError("Explicit capital limits required")

    cash = _capital_decimal(cash)
    equity = _capital_decimal(equity)

    if cash < 0 or equity <= 0 or cash > equity:
        raise ValueError("Invalid account snapshot")

    positions = tuple(positions)
    candidates = tuple(candidates)

    if any(
        not isinstance(p, CapitalPosition)
        for p in positions
    ):
        raise TypeError("Invalid position input")

    if any(
        not isinstance(c, CapitalCandidate)
        for c in candidates
    ):
        raise TypeError("Invalid candidate input")

    occupied = {p.symbol for p in positions}

    if len(occupied) != len(positions):
        raise ValueError("Duplicate existing position")

    if len({c.symbol for c in candidates}) != len(candidates):
        raise ValueError("Duplicate candidate symbol")

    if len({c.rank for c in candidates}) != len(candidates):
        raise ValueError("Duplicate candidate rank")

    zero = Decimal("0")
    hundred = Decimal("100")

    exposure = sum(
        (p.market_value for p in positions), zero
    )

    portfolio_risk = sum(
        (p.remaining_stop_risk for p in positions), zero
    )

    if abs(cash + exposure - equity) > Decimal("0.01"):
        raise ValueError("Account snapshot does not reconcile")

    sector_values = {}

    for position in positions:
        sector_values[position.sector] = (
            sector_values.get(position.sector, zero)
            + position.market_value
        )

    exposure_limit = equity * limits.max_exposure_pct / hundred
    risk_limit = equity * limits.max_portfolio_risk_pct / hundred
    trade_risk_limit = equity * limits.max_trade_risk_pct / hundred
    sector_limit = equity * limits.max_sector_pct / hundred
    position_limit = equity * limits.max_position_pct / hundred

    initial_cash = cash
    initial_exposure = exposure
    initial_risk = portfolio_risk

    existing_breach = (
        len(occupied) > limits.max_positions
        or exposure > exposure_limit
        or portfolio_risk > risk_limit
        or any(
            value > sector_limit
            for value in sector_values.values()
        )
        or any(
            p.market_value > position_limit
            or p.remaining_stop_risk > trade_risk_limit
            for p in positions
        )
    )

    decisions = []

    for candidate in sorted(
        candidates,
        key=lambda item: (item.rank, item.symbol),
    ):
        decision = {
            "symbol": candidate.symbol,
            "rank": candidate.rank,
            "status": "REJECTED",
            "reason": None,
            "shares": 0,
            "reserved_cash": zero,
            "market_value": zero,
            "modeled_stop_risk": zero,
            "research_only": True,
            "execution_authorized": False,
        }

        if not candidate.approved:
            reason = "CANDIDATE_NOT_APPROVED"

        elif existing_breach:
            reason = "EXISTING_PORTFOLIO_LIMIT_BREACH"

        elif candidate.requested_allocation_pct == 0:
            reason = "ZERO_ALLOCATION"

        elif candidate.symbol in occupied:
            reason = "DUPLICATE_OPEN_POSITION"

        elif len(occupied) >= limits.max_positions:
            reason = "POSITION_LIMIT"

        else:
            unit_cash = (
                candidate.entry
                + candidate.entry_cost_per_share
            )

            unit_risk = (
                candidate.entry
                - candidate.stop
                + candidate.entry_cost_per_share
                + candidate.exit_cost_per_share
            )

            requested_budget = (
                equity
                * candidate.requested_allocation_pct
                / hundred
            )

            sector_used = sector_values.get(
                candidate.sector, zero
            )

            bounds = {
                "INSUFFICIENT_CASH":
                    cash / unit_cash,

                "REQUESTED_ALLOCATION_LIMIT":
                    requested_budget / unit_cash,

                "INDIVIDUAL_POSITION_LIMIT":
                    position_limit / candidate.entry,

                "PORTFOLIO_EXPOSURE_LIMIT":
                    (exposure_limit - exposure)
                    / candidate.entry,

                "SECTOR_EXPOSURE_LIMIT":
                    (sector_limit - sector_used)
                    / candidate.entry,

                "INDIVIDUAL_RISK_LIMIT":
                    trade_risk_limit / unit_risk,

                "PORTFOLIO_RISK_LIMIT":
                    (risk_limit - portfolio_risk)
                    / unit_risk,
            }

            reason, quantity = min(
                bounds.items(),
                key=lambda item: item[1],
            )

            shares = max(
                0,
                int(
                    quantity.to_integral_value(
                        rounding=ROUND_FLOOR
                    )
                ),
            )

            if shares > 0:
                reserved = shares * unit_cash
                market_value = shares * candidate.entry
                risk = shares * unit_risk

                cash -= reserved
                exposure += market_value
                portfolio_risk += risk

                sector_values[candidate.sector] = (
                    sector_used + market_value
                )

                occupied.add(candidate.symbol)

                if (
                    cash < 0
                    or exposure > exposure_limit
                    or portfolio_risk > risk_limit
                    or risk > trade_risk_limit
                    or market_value > position_limit
                    or reserved > requested_budget
                    or sector_values[candidate.sector]
                    > sector_limit
                    or len(occupied) > limits.max_positions
                ):
                    raise RuntimeError(
                        "Capital protection invariant violated"
                    )

                decision.update({
                    "status": "RESEARCH_ALLOCATION",
                    "shares": shares,
                    "reserved_cash": reserved,
                    "market_value": market_value,
                    "modeled_stop_risk": risk,
                })

                reason = "CAPITAL_LIMITS_SATISFIED"

        decision["reason"] = reason
        decisions.append(decision)

    reserved_total = sum(
        (d["reserved_cash"] for d in decisions), zero
    )

    if initial_cash - cash != reserved_total:
        raise RuntimeError("Cash reservation mismatch")

    if exposure - initial_exposure != sum(
        (d["market_value"] for d in decisions), zero
    ):
        raise RuntimeError("Exposure reconciliation failed")

    if portfolio_risk - initial_risk != sum(
        (d["modeled_stop_risk"] for d in decisions), zero
    ):
        raise RuntimeError("Risk reconciliation failed")

    return {
        "status": "RESEARCH_CAPITAL_ASSESSED",
        "research_only": True,
        "execution_authorized": False,
        "production_authorized": False,
        "paper_trading_authorized": False,
        "live_trading_authorized": False,
        "existing_limit_breach": existing_breach,
        "decisions": decisions,
        "remaining_cash": cash,
        "reserved_cash": reserved_total,
        "portfolio_exposure": exposure,
        "portfolio_stop_risk": portfolio_risk,
        "sector_exposure": sector_values,
        "position_count": len(occupied),
    }
