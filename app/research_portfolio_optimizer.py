"""Isolated synthetic constrained portfolio optimization.

All returns and covariance inputs use annualized decimal
units. Allocations are research proposals, not orders.

The bounded grid search is an exact search over its
discrete feasible allocation space, not a continuous
global optimization solver.
"""

from dataclasses import dataclass
from collections.abc import Mapping
from math import isfinite, sqrt, fsum


TOL = 1e-10


def _number(value, name):
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
    ):
        raise ValueError("Invalid numeric value: " + name)

    value = float(value)

    if not isfinite(value):
        raise ValueError("Nonfinite value: " + name)

    return value


@dataclass(frozen=True)
class PortfolioOptimizationConfig:

    risk_aversion: float = 4.0
    max_position_weight: float = 0.30
    max_sector_weight: float = 0.50
    minimum_cash_weight: float = 0.10
    target_annual_volatility: float = 0.15
    allocation_steps: int = 20
    max_positions: int = 5
    max_candidates: int = 8
    max_search_nodes: int = 500000

    def __post_init__(self):

        for name in (
            "max_position_weight",
            "max_sector_weight",
            "target_annual_volatility",
        ):
            value = _number(
                getattr(self, name), name
            )

            if not 0 < value <= 1:
                raise ValueError("Invalid " + name)

        cash = _number(
            self.minimum_cash_weight,
            "minimum_cash_weight",
        )

        if not 0 <= cash <= 1:
            raise ValueError("Invalid cash reserve")

        risk = _number(
            self.risk_aversion,
            "risk_aversion",
        )

        if risk < 0:
            raise ValueError("Negative risk aversion")

        for name, upper in (
            ("allocation_steps", 100),
            ("max_positions", 20),
            ("max_candidates", 20),
            ("max_search_nodes", 2000000),
        ):
            value = getattr(self, name)

            if (
                type(value) is not int
                or not 1 <= value <= upper
            ):
                raise ValueError("Invalid " + name)


def _validate_covariance(symbols, covariance):

    if not isinstance(covariance, Mapping):
        raise ValueError("Covariance mapping required")

    if set(covariance) != set(symbols):
        raise ValueError("Covariance symbols mismatch")

    matrix = []

    for left in symbols:

        row = covariance[left]

        if not isinstance(row, Mapping):
            raise ValueError("Invalid covariance row")

        if set(row) != set(symbols):
            raise ValueError("Incomplete covariance row")

        matrix.append([
            _number(
                row[right],
                left + ":" + right,
            )
            for right in symbols
        ])

    n = len(symbols)

    for i in range(n):

        if matrix[i][i] <= 0:
            raise ValueError(
                "Positive asset variance required"
            )

        for j in range(n):

            if abs(
                matrix[i][j] - matrix[j][i]
            ) > TOL:
                raise ValueError(
                    "Asymmetric covariance matrix"
                )

    # Validate positive semidefiniteness with
    # a semidefinite-aware Cholesky decomposition.

    lower = [
        [0.0] * n for _ in range(n)
    ]

    for i in range(n):

        for j in range(i + 1):

            residual = (
                matrix[i][j]
                - fsum(
                    lower[i][k] * lower[j][k]
                    for k in range(j)
                )
            )

            if i == j:

                if residual < -TOL:
                    raise ValueError(
                        "Covariance matrix is not PSD"
                    )

                lower[i][j] = sqrt(
                    max(0.0, residual)
                )

            elif lower[j][j] > 1e-12:

                lower[i][j] = (
                    residual / lower[j][j]
                )

            elif abs(residual) > TOL:

                raise ValueError(
                    "Covariance matrix is not PSD"
                )

    return matrix


def _metrics(weights, returns, matrix, risk_aversion):

    n = len(weights)

    expected_return = fsum(
        weights[i] * returns[i]
        for i in range(n)
    )

    variance = fsum(
        weights[i]
        * weights[j]
        * matrix[i][j]
        for i in range(n)
        for j in range(n)
    )

    if not isfinite(variance) or variance < -TOL:
        raise ValueError("Invalid portfolio variance")

    variance = max(0.0, variance)

    objective = (
        expected_return
        - 0.5 * risk_aversion * variance
    )

    if not isfinite(objective):
        raise ValueError("Invalid portfolio objective")

    return (
        expected_return,
        variance,
        objective,
    )


def _authorization_flags():

    return {
        "research_only": True,
        "historical_data_certified": False,
        "economic_acceptance": False,
        "execution_authorized": False,
        "production_authorized": False,
        "paper_trading_authorized": False,
        "live_trading_authorized": False,
    }


def optimize_research_portfolio(
    *,
    expected_returns,
    covariance,
    sectors,
    config=None,
    fixture_mode=False,
):

    if fixture_mode is not True:
        raise PermissionError(
            "Synthetic optimization fixtures required"
        )

    if config is None:
        config = PortfolioOptimizationConfig()

    if not isinstance(
        config, PortfolioOptimizationConfig
    ):
        raise ValueError("Invalid optimization config")

    if not isinstance(expected_returns, Mapping):
        raise ValueError("Expected returns mapping required")

    if not expected_returns:
        raise ValueError("Empty candidate universe")

    for symbol in expected_returns:

        if (
            not isinstance(symbol, str)
            or not symbol.strip()
            or symbol != symbol.strip()
        ):
            raise ValueError("Invalid candidate symbol")

    symbols = sorted(expected_returns)

    n = len(symbols)

    if n > config.max_candidates:
        raise ValueError("Candidate limit exceeded")

    if (
        not isinstance(sectors, Mapping)
        or set(sectors) != set(symbols)
    ):
        raise ValueError("Sector evidence mismatch")

    sector_names = []

    for symbol in symbols:

        sector = sectors[symbol]

        if (
            not isinstance(sector, str)
            or not sector.strip()
            or sector != sector.strip()
        ):
            raise ValueError("Invalid sector evidence")

        sector_names.append(sector.upper())

    returns = [
        _number(expected_returns[s], s)
        for s in symbols
    ]

    matrix = _validate_covariance(
        symbols, covariance
    )

    steps = config.allocation_steps

    units = [0] * n

    max_units = max(
        k for k in range(steps + 1)
        if k / steps
        <= config.max_position_weight + TOL
    )

    total_limit = max(
        k for k in range(steps + 1)
        if k / steps
        <= 1 - config.minimum_cash_weight + TOL
    )

    sector_limit = max(
        k for k in range(steps + 1)
        if k / steps
        <= config.max_sector_weight + TOL
    )

    target_variance = (
        config.target_annual_volatility ** 2
    )

    best_units = tuple(units)
    best_objective = 0.0
    best_variance = 0.0

    nodes = 0
    evaluated = 0
    feasible = 0
    exhausted = False

    sector_units = {}

    def search(index, used, positions):

        nonlocal nodes, evaluated, feasible
        nonlocal exhausted
        nonlocal best_units
        nonlocal best_objective, best_variance

        if exhausted:
            return

        nodes += 1

        if nodes > config.max_search_nodes:
            exhausted = True
            return

        if index == n:

            evaluated += 1

            weights = [
                value / steps for value in units
            ]

            _, variance, objective = _metrics(
                weights,
                returns,
                matrix,
                config.risk_aversion,
            )

            if variance > target_variance + TOL:
                return

            feasible += 1

            candidate = tuple(units)

            better = (
                objective > best_objective + TOL
            )

            tied = (
                abs(objective - best_objective)
                <= TOL
            )

            lower_risk = (
                variance < best_variance - TOL
            )

            same_risk = (
                abs(variance - best_variance)
                <= TOL
            )

            if better or (
                tied and (
                    lower_risk
                    or (
                        same_risk
                        and (
                            sum(candidate),
                            candidate,
                        ) < (
                            sum(best_units),
                            best_units,
                        )
                    )
                )
            ):
                best_units = candidate
                best_objective = objective
                best_variance = variance

            return

        sector = sector_names[index]

        current_sector = sector_units.get(
            sector, 0
        )

        limit = min(
            max_units,
            total_limit - used,
            sector_limit - current_sector,
        )

        if positions >= config.max_positions:
            limit = 0

        for amount in range(limit + 1):

            units[index] = amount

            sector_units[sector] = (
                current_sector + amount
            )

            search(
                index + 1,
                used + amount,
                positions + int(amount > 0),
            )

            if exhausted:
                break

        units[index] = 0

        sector_units[sector] = current_sector

    search(0, 0, 0)

    if exhausted:

        return {
            "status": "SEARCH_LIMIT_EXCEEDED",
            "optimization_complete": False,
            "allocation_validated": False,
            "weights": {},
            "cash_weight": None,
            "search_nodes": nodes,
            "evaluated_allocations": evaluated,
            **_authorization_flags(),
        }

    weights = [
        value / steps for value in best_units
    ]

    expected_return, variance, objective = _metrics(
        weights,
        returns,
        matrix,
        config.risk_aversion,
    )

    cash = 1.0 - fsum(weights)

    sector_weights = {}

    for sector in sorted(set(sector_names)):

        sector_weights[sector] = fsum(
            weights[i]
            for i in range(n)
            if sector_names[i] == sector
        )

    # Independently validate the final proposal.
    # Do not rely on search pruning for acceptance.

    checks = {
        "long_only": all(
            w >= 0 for w in weights
        ),
        "position_limit": all(
            w <= config.max_position_weight + TOL
            for w in weights
        ),
        "sector_limit": all(
            w <= config.max_sector_weight + TOL
            for w in sector_weights.values()
        ),
        "cash_reserve": (
            cash >= config.minimum_cash_weight - TOL
        ),
        "no_leverage": (
            cash >= -TOL
            and fsum(weights) <= 1 + TOL
        ),
        "position_count": (
            sum(w > 0 for w in weights)
            <= config.max_positions
        ),
        "portfolio_volatility": (
            variance <= target_variance + TOL
        ),
        "nonnegative_objective": (
            objective >= -TOL
        ),
        "allocation_reconciliation": (
            abs(fsum(weights) + cash - 1) <= TOL
        ),
    }

    if not all(checks.values()):
        raise RuntimeError(
            "Final allocation constraint violation"
        )

    return {
        "status": (
            "OPTIMAL_GRID_ALLOCATION"
            if any(weights)
            else "CASH_ONLY"
        ),
        "optimization_complete": True,
        "allocation_validated": True,
        "optimization_method":
            "BOUNDED_DISCRETE_MEAN_VARIANCE",
        "evidence_scope": "SYNTHETIC_FIXTURE_ONLY",
        "weights": dict(zip(symbols, weights)),
        "cash_weight": cash,
        "sector_weights": sector_weights,
        "expected_annual_return": expected_return,
        "annualized_variance": variance,
        "annualized_volatility": sqrt(variance),
        "objective_value": objective,
        "constraint_checks": checks,
        "search_nodes": nodes,
        "evaluated_allocations": evaluated,
        "feasible_allocations": feasible,
        "allocation_resolution": 1 / steps,
        **_authorization_flags(),
    }
