"""Read-only synthetic paper trading dashboard.

Consumes a validated gateway recovery response.
No database writes, broker access or external execution.
"""

from copy import deepcopy
from decimal import Decimal, localcontext
from hashlib import sha256
from html import escape

from app.research_paper_gateway import (
    MODE,
    validate_policy,
    validate_recovery,
)

from app.research_paper_reconciliation import (
    reconcile_paper_snapshot,
)

from app.research_paper_orders import (
    AUTHORIZATION_FIELDS,
    ACTIVE_STATES,
    _fingerprint,
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def safe(value):
    return escape(str(value), quote=True)


def money(value):
    amount = Decimal(value)

    require(
        amount.is_finite(),
        "Invalid monetary value",
    )

    if amount < 0:
        return f"-${abs(amount):,.2f}"

    return f"${amount:,.2f}"


def table(headers, rows):
    head = "".join(
        f"<th>{safe(item)}</th>"
        for item in headers
    )

    body = "".join(
        "<tr>"
        + "".join(
            f"<td>{safe(item)}</td>"
            for item in row
        )
        + "</tr>"
        for row in rows
    )

    if not body:
        body = (
            f'<tr><td colspan="{len(headers)}">'
            "No records</td></tr>"
        )

    return (
        '<div class="table-wrap"><table>'
        f"<thead><tr>{head}</tr></thead>"
        f"<tbody>{body}</tbody>"
        "</table></div>"
    )


def metric(label, value):
    return (
        '<div class="metric">'
        f"<small>{safe(label)}</small>"
        f"<strong>{safe(value)}</strong>"
        "</div>"
    )


def section(title, content):
    return (
        "<section>"
        f"<h2>{safe(title)}</h2>"
        f"{content}</section>"
    )


def allocation_chart(ledger, snapshot):
    equity = Decimal(ledger["equity"])

    values = [
        (
            "Available cash",
            Decimal(snapshot["available_cash"]),
            "available",
        ),
        (
            "Reserved cash",
            Decimal(snapshot["reserved_cash"]),
            "reserved",
        ),
        (
            "Position market value",
            Decimal(ledger["market_value"]),
            "invested",
        ),
    ]

    require(
        sum(value for _, value, _ in values)
        == equity,
        "Capital allocation mismatch",
    )

    parts = []

    for label, value, css_class in values:
        require(value >= 0, "Negative allocation")

        percentage = (
            value / equity * 100
            if equity > 0
            else Decimal("0")
        )

        width = format(percentage, ".4f")

        parts.append(
            '<div class="allocation">'
            '<div class="allocation-label">'
            f"<span>{safe(label)}</span>"
            f"<span>{safe(money(value))} "
            f"({percentage:.2f}%)</span>"
            "</div>"
            '<div class="track">'
            f'<div class="bar {css_class}" '
            f'style="width:{width}%"></div>'
            "</div></div>"
        )

    return "".join(parts)


CSS = """
* {box-sizing:border-box}
body {
    margin:0;
    background:#0b1220;
    color:#e5e7eb;
    font-family:Segoe UI,Arial,sans-serif;
    line-height:1.5;
}
main {
    max-width:1500px;
    margin:auto;
    padding:28px;
}
h1 {font-size:28px;margin:0}
h2 {font-size:19px;margin:0 0 18px}
p,small {color:#94a3b8}
.banner {
    background:#422006;
    color:#fde68a;
    padding:15px;
    border:1px solid #854d0e;
    border-radius:8px;
    margin:20px 0;
}
.metrics {
    display:grid;
    grid-template-columns:
        repeat(auto-fit,minmax(190px,1fr));
    gap:14px;
}
.metric,section {
    background:#111c2e;
    border:1px solid #263449;
    border-radius:10px;
    padding:20px;
}
.metric strong {
    display:block;
    font-size:25px;
    margin-top:8px;
    overflow-wrap:anywhere;
}
section {margin-top:20px}
.table-wrap {overflow-x:auto}
table {
    border-collapse:collapse;
    width:100%;
    font-size:13px;
}
th,td {
    padding:11px;
    text-align:left;
    border-bottom:1px solid #263449;
    overflow-wrap:anywhere;
}
th {color:#93c5fd}
.allocation {margin:15px 0}
.allocation-label {
    display:flex;
    justify-content:space-between;
    gap:12px;
    font-size:13px;
}
.track {
    height:13px;
    background:#263449;
    border-radius:7px;
    overflow:hidden;
    margin-top:7px;
}
.bar {height:100%;border-radius:7px}
.available {background:#60a5fa}
.reserved {background:#fbbf24}
.invested {background:#34d399}
footer {
    color:#94a3b8;
    font-size:12px;
    overflow-wrap:anywhere;
    margin-top:24px;
}
"""


def build_paper_dashboard(
    *,
    gateway_response,
    fixture_mode=False,
):
    if fixture_mode is not True:
        raise PermissionError(
            "Synthetic fixture mode required"
        )

    with localcontext() as context:
        context.prec = 50
        return _build(gateway_response)


def _build(response):
    require(
        type(response) is dict,
        "Invalid gateway response",
    )

    payload = deepcopy(response)

    source_hash = payload.pop(
        "report_fingerprint", None
    )

    require(
        source_hash == _fingerprint(payload),
        "Gateway fingerprint mismatch",
    )

    require(
        response["status"]
        == "SYNTHETIC_GATEWAY_COMPLETE"
        and response["mode"] == MODE
        and response["operation"] == "recover",
        "Gateway recovery response required",
    )

    require(
        response["research_only"] is True
        and response["fixture_mode"] is True,
        "Synthetic boundary violation",
    )

    validate_policy(
        response["authorization_policy"]
    )

    for field in AUTHORIZATION_FIELDS:
        if response.get(field) is not False:
            raise PermissionError(
                "Authorization violation: " + field
            )

    for field in (
        "broker_connected",
        "external_orders_submitted",
        "production_data_accessed",
    ):
        if response.get(field) is not False:
            raise PermissionError(
                "External activity violation: "
                + field
            )

    recovery = response["result"]

    recovery_hash = validate_recovery(
        recovery
    )

    snapshot = recovery["snapshot"]

    reconciliation = reconcile_paper_snapshot(
        snapshot=snapshot,
        fixture_mode=True,
    )

    require(
        reconciliation
        == recovery["reconciliation"],
        "Independent reconciliation mismatch",
    )

    ledger = snapshot["ledger"]
    execution = snapshot["execution"]
    orders = snapshot["order_book"]["orders"]

    pending = [
        order for order in orders
        if order["status"] in ACTIVE_STATES
    ]

    metrics = [
        ("Initial capital", money(
            ledger["initial_cash"]
        )),
        ("Account equity", money(
            ledger["equity"]
        )),
        ("Account cash", money(
            ledger["cash"]
        )),
        ("Available cash", money(
            snapshot["available_cash"]
        )),
        ("Reserved cash", money(
            snapshot["reserved_cash"]
        )),
        ("Market value", money(
            ledger["market_value"]
        )),
        ("Realized P/L", money(
            ledger["realized_pnl"]
        )),
        ("Unrealized P/L", money(
            ledger["unrealized_pnl"]
        )),
        ("Total P/L", money(
            ledger["total_pnl"]
        )),
        ("Total return",
            f'{Decimal(ledger["total_return_pct"]):.2f}%'
        ),
        ("Commission", money(
            ledger["commission_total"]
        )),
        ("Slippage cost", money(
            ledger["slippage_total"]
        )),
        ("Open positions",
            ledger["open_position_count"]
        ),
        ("Pending orders", len(pending)),
        ("Execution fills",
            execution["fill_count"]
        ),
        ("Committed commands",
            recovery["command_count"]
        ),
    ]

    position_rows = [
        (
            item["symbol"],
            item["quantity"],
            money(item["average_cost"]),
            money(item["market_value"]),
            money(item["realized_pnl"]),
            money(item["unrealized_pnl"]),
            item["status"],
        )
        for item in ledger["positions"]
    ]

    order_rows = [
        (
            item["order_id"],
            item["symbol"],
            item["side"],
            item["order_type"],
            item["quantity"],
            item["filled_quantity"],
            item["remaining_quantity"],
            item["status"],
        )
        for item in orders
    ]

    reservation_rows = [
        (
            item["order_id"],
            item["symbol"],
            item["side"],
            item["quantity"],
            money(item["reserved_cash"]),
            item["reserved_shares"],
            money(item["reserved_risk"]),
        )
        for item in snapshot["reservations"]
    ]

    execution_rows = [
        (
            item["attempt_id"],
            item["symbol"],
            item["side"],
            item["filled_quantity"],
            (
                money(item["execution_price"])
                if item["execution_price"]
                is not None
                else "-"
            ),
            money(item["commission"]),
            money(item["slippage_cost"]),
            item["status"],
            item["reason"],
        )
        for item in execution["attempts"]
    ]

    transaction_rows = [
        (
            item["sequence"],
            item["symbol"],
            item["side"],
            item["quantity"],
            money(item["cash_flow"]),
            money(item["cash_after"]),
            money(item["realized_pnl"]),
        )
        for item in ledger["transactions"]
    ]

    safety_rows = [
        ("Portfolio reconciliation", "PASSED"),
        ("Persistent recovery", "PASSED"),
        ("Broker connection", "DISABLED"),
        ("External orders", "DISABLED"),
    ]

    safety_rows.extend(
        (field, "LOCKED")
        for field in sorted(
            response["authorization_policy"]
        )
    )

    content = (
        '<div class="metrics">'
        + "".join(
            metric(label, value)
            for label, value in metrics
        )
        + "</div>"
    )

    content += section(
        "Capital allocation",
        allocation_chart(ledger, snapshot),
    )

    content += section(
        "Portfolio positions",
        table(
            (
                "Symbol", "Shares", "Average cost",
                "Market value", "Realized P/L",
                "Unrealized P/L", "Status",
            ),
            position_rows,
        ),
    )

    content += section(
        "Order history",
        table(
            (
                "Order ID", "Symbol", "Side", "Type",
                "Quantity", "Filled", "Remaining",
                "Status",
            ),
            order_rows,
        ),
    )

    content += section(
        "Outstanding capital reservations",
        table(
            (
                "Order ID", "Symbol", "Side",
                "Quantity", "Reserved cash",
                "Reserved shares", "Modeled risk",
            ),
            reservation_rows,
        ),
    )

    content += section(
        "Execution history",
        table(
            (
                "Attempt", "Symbol", "Side",
                "Filled shares", "Price",
                "Commission", "Slippage",
                "Status", "Reason",
            ),
            execution_rows,
        ),
    )

    content += section(
        "Cash transaction history",
        table(
            (
                "Sequence", "Symbol", "Side",
                "Quantity", "Cash flow",
                "Cash after", "Realized P/L",
            ),
            transaction_rows,
        ),
    )

    content += section(
        "Safety and authorization",
        table(
            ("Control", "Status"),
            safety_rows,
        ),
    )

    limitations = [
        "Synthetic fixture data only",
        "Static snapshot; no automatic refresh",
        "No broker connectivity or order controls",
        "Caller-supplied prices and liquidity",
        "Fingerprints are not authenticated provenance",
        "No operational or economic certification",
    ]

    content += section(
        "Limitations",
        "<ul>"
        + "".join(
            f"<li>{safe(item)}</li>"
            for item in limitations
        )
        + "</ul>",
    )

    html = (
        "<!doctype html>"
        '<html lang="en"><head>'
        '<meta charset="utf-8">'
        '<meta name="viewport" '
        'content="width=device-width,initial-scale=1">'
        '<meta http-equiv="Content-Security-Policy" '
        'content="default-src \'none\'; '
        'style-src \'unsafe-inline\'; '
        'base-uri \'none\'; form-action \'none\'">'
        "<title>Paper Trading Control Center</title>"
        f"<style>{CSS}</style></head><body><main>"
        "<h1>AI Trading Research Platform</h1>"
        "<p>Paper Trading Control Center</p>"
        '<div class="banner">'
        "SYNTHETIC SIMULATION ONLY - "
        "NO REAL OR EXTERNAL PAPER ORDERS AUTHORIZED"
        "</div>"
        f"<p>Snapshot as of: "
        f'{safe(snapshot["as_of"])}</p>'
        f"{content}"
        "<footer>"
        f"Journal head: "
        f'{safe(recovery["journal_head"])}<br>'
        f"Gateway fingerprint: {safe(source_hash)}"
        "</footer></main></body></html>"
    )

    result = {
        "status":
            "SYNTHETIC_PAPER_DASHBOARD_COMPLETE",
        "schema_version": "1.0",
        "research_only": True,
        "fixture_mode": True,
        "as_of": snapshot["as_of"],
        "cash": ledger["cash"],
        "equity": ledger["equity"],
        "available_cash":
            snapshot["available_cash"],
        "reserved_cash":
            snapshot["reserved_cash"],
        "realized_pnl": ledger["realized_pnl"],
        "unrealized_pnl":
            ledger["unrealized_pnl"],
        "pending_order_count": len(pending),
        "open_position_count":
            ledger["open_position_count"],
        "source_gateway_fingerprint":
            source_hash,
        "source_recovery_fingerprint":
            recovery_hash,
        "source_reconciliation_fingerprint":
            reconciliation["report_fingerprint"],
        "html": html,
        "html_sha256":
            sha256(html.encode("utf-8")).hexdigest(),
        "broker_connected": False,
        "external_orders_submitted": False,
        "production_data_accessed": False,
        "limitations": limitations,
    }

    result.update({
        field: False
        for field in AUTHORIZATION_FIELDS
    })

    result["report_fingerprint"] = (
        _fingerprint(result)
    )

    return result
