"""Read-only portfolio risk presentation.

Derives portfolio capital information from the accepted
synthetic recovery and reconciliation reports.
"""

from copy import deepcopy
from decimal import Decimal, localcontext

from app.research_paper_gateway import (
    validate_recovery,
)

from app.research_paper_dashboard import (
    build_paper_dashboard,
)

from app.research_paper_orders import (
    AUTHORIZATION_FIELDS,
    _fingerprint,
)


def build_portfolio_risk_section(
    *,
    gateway_response,
    fixture_mode=False,
):

    if fixture_mode is not True:
        raise PermissionError(
            "Explicit synthetic fixture mode required"
        )

    response = deepcopy(gateway_response)

    dashboard = build_paper_dashboard(
        gateway_response=response,
        fixture_mode=True,
    )

    recovery = response["result"]

    recovery_fingerprint = validate_recovery(
        recovery
    )

    snapshot = recovery["snapshot"]
    ledger = snapshot["ledger"]
    reconciliation = recovery["reconciliation"]

    if reconciliation["reconciled"] is not True:
        raise ValueError(
            "Portfolio reconciliation required"
        )

    with localcontext() as context:

        context.prec = 50

        equity = Decimal(ledger["equity"])
        cash = Decimal(ledger["cash"])

        available = Decimal(
            snapshot["available_cash"]
        )

        reserved = Decimal(
            snapshot["reserved_cash"]
        )

        exposure = Decimal(
            ledger["market_value"]
        )

        if not all(
            value.is_finite()
            and value >= 0
            for value in (
                equity,
                cash,
                available,
                reserved,
                exposure,
            )
        ):
            raise ValueError(
                "Invalid portfolio financial values"
            )

        if cash + exposure != equity:
            raise ValueError(
                "Portfolio equity mismatch"
            )

        if available + reserved != cash:
            raise ValueError(
                "Cash reservation mismatch"
            )

        exposure_pct = (
            format(exposure / equity * 100, ".4f")
            if equity > 0 else None
        )

        available_cash_pct = (
            format(available / equity * 100, ".4f")
            if equity > 0 else None
        )

    result = {
        "status":
            "SYNTHETIC_PORTFOLIO_RISK_SECTION_COMPLETE",
        "schema_version": "1.0",
        "research_only": True,
        "fixture_mode": True,
        "operationally_verified": False,
        "as_of": snapshot["as_of"],
        "equity": format(equity, "f"),
        "cash": format(cash, "f"),
        "available_cash": format(available, "f"),
        "reserved_cash": format(reserved, "f"),
        "market_exposure": format(exposure, "f"),
        "market_exposure_pct": exposure_pct,
        "available_cash_pct": available_cash_pct,
        "open_position_count":
            ledger["open_position_count"],
        "reservation_count":
            reconciliation["reservation_count"],
        "reconciled": True,
        "capital_protection_integrated":
            snapshot["capital_protection_integrated"],
        "source_dashboard_fingerprint":
            dashboard["report_fingerprint"],
        "source_recovery_fingerprint":
            recovery_fingerprint,
        "source_reconciliation_fingerprint":
            reconciliation["report_fingerprint"],
        "broker_connected": False,
        "external_orders_submitted": False,
        "production_data_accessed": False,
        "limitations": [
            "SYNTHETIC_EVIDENCE_ONLY",
            "EXPOSURE_IS_NOT_STOP_LOSS_RISK",
            "NO_INDEPENDENT_RISK_LIMIT_REASSESSMENT",
            "NO_CURRENT_MARKET_VALUATION",
            "NO_OPERATIONAL_CERTIFICATION",
        ],
    }

    for field in AUTHORIZATION_FIELDS:
        result[field] = False

    result["report_fingerprint"] = (
        _fingerprint(result)
    )

    return result
