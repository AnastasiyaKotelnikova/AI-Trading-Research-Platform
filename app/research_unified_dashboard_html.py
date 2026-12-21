"""Static unified research control center.

Uses accepted synthetic report builders.
No external connectivity or operational execution.
"""

from decimal import Decimal, localcontext
from hashlib import sha256
from html import escape

from app.research_unified_dashboard import (
    build_unified_report,
    AUTHORIZATION_FIELDS,
    ACTIVITY_FIELDS,
    SECTION_NAMES,
    _fingerprint,
)


SECTION_LABELS = {
    "market_scanner": "Market Scanner",
    "ai_research": "AI Research",
    "economic_evaluation": "Economic Evaluation",
    "portfolio_risk": "Portfolio Risk",
    "model_monitoring": "Model Monitoring",
    "paper_simulation": "Paper Simulation",
    "data_quality": "Data Quality",
    "model_governance": "Model Governance",
}

MONEY_FIELDS = {
    "cash",
    "equity",
    "available_cash",
    "reserved_cash",
    "realized_pnl",
    "unrealized_pnl",
}


def safe(value):

    if value is None:
        return "Unavailable"

    return escape(str(value), quote=True)


def label(value):

    return safe(
        value.replace("_", " ").title()
    )


def number(value):

    if type(value) not in (str, int, float, Decimal):
        raise ValueError("Invalid financial value")

    result = Decimal(str(value))

    if not result.is_finite():
        raise ValueError("Nonfinite financial value")

    if abs(result) > Decimal("1e20"):
        raise ValueError("Financial value out of range")

    return result


def money(value):

    if value is None:
        return "Unavailable"

    return safe(
        f"${number(value):,.2f}"
    )


def display(key, value):

    if key in MONEY_FIELDS:
        return money(value)

    if value is True:
        return "Yes"

    if value is False:
        return "No"

    return safe(value)


def metric(title, value):

    return (
        '<div class="metric">'
        f'<div class="muted">{safe(title)}</div>'
        f'<div class="metric-value">{value}</div>'
        '</div>'
    )


def table(rows):

    return (
        '<table><tbody>'
        + "".join(
            "<tr>"
            f"<th>{name}</th>"
            f"<td>{value}</td>"
            "</tr>"
            for name, value in rows
        )
        + "</tbody></table>"
    )


def allocation_values(metrics):

    with localcontext() as context:

        context.prec = 50

        equity = number(metrics["equity"])
        cash = number(metrics["cash"])

        reserved = number(
            metrics["reserved_cash"]
        )

        available = number(
            metrics["available_cash"]
        )

        if (
            equity < 0
            or cash < 0
            or reserved < 0
            or available < 0
            or cash > equity
            or reserved > cash
            or available + reserved != cash
        ):

            raise ValueError(
                "Capital allocation identity mismatch"
            )

        positions = equity - cash

        values = {
            "available_cash": available,
            "reserved_cash": reserved,
            "position_value": positions,
        }

        if sum(values.values()) != equity:

            raise ValueError(
                "Capital allocation does not reconcile"
            )

        return values


def allocation_chart(metrics):

    with localcontext() as context:

        context.prec = 50

        values = allocation_values(metrics)

        total = sum(values.values())

        if total == 0:

            return (
                '<p class="muted">'
                'No positive equity to allocate.'
                '</p>'
            )

        colors = {
            "available_cash": "#3b82f6",
            "reserved_cash": "#f59e0b",
            "position_value": "#14b8a6",
        }

        names = {
            "available_cash": "Available cash",
            "reserved_cash": "Reserved cash",
            "position_value": "Position market value",
        }

        segments = []
        legends = []

        for key, value in values.items():

            percent = value / total * 100

            if value > 0:

                segments.append(
                    '<div class="segment" '
                    f'style="width:{percent:.8f}%;'
                    f'background:{colors[key]}">'
                    '</div>'
                )

            legends.append(
                '<div class="legend">'
                '<span class="swatch" '
                f'style="background:{colors[key]}">'
                '</span>'
                f'{safe(names[key])}: '
                f'{money(value)} '
                f'({percent:.2f}%)'
                '</div>'
            )

        return (
            '<div class="allocation-bar" '
            'role="img" '
            'aria-label="Synthetic capital allocation">'
            + "".join(segments)
            + "</div>"
            + "".join(legends)
        )


def render_section(name, section):

    title = safe(SECTION_LABELS[name])

    if section["availability"] == "UNAVAILABLE":

        return (
            '<section class="panel unavailable">'
            f'<h2>{title}</h2>'
            '<p class="badge">UNAVAILABLE</p>'
            f'<p>{safe(section["reason"])}</p>'
            '<p class="muted">'
            'No validated report input.'
            '</p>'
            '</section>'
        )

    if section["availability"] != "AVAILABLE":

        raise ValueError(
            "Unexpected section availability"
        )

    metrics = section["metrics"]

    rows = [
        (label(key), display(key, value))
        for key, value in metrics.items()
    ]

    chart = ""

    if name == "paper_simulation":

        chart = (
            '<h3>Capital allocation</h3>'
            + allocation_chart(metrics)
        )

    return (
        '<section class="panel">'
        f'<h2>{title}</h2>'
        '<p class="badge available">'
        'SYNTHETIC FIXTURE'
        '</p>'
        '<p class="muted">'
        f'As of: {safe(section["as_of"])}'
        '</p>'
        + table(rows)
        + chart
        + '<details>'
        '<summary>Source provenance</summary>'
        '<p>Report fingerprint:</p>'
        f'<code>{safe(section["source_fingerprint"])}</code>'
        '<p>Component HTML SHA256:</p>'
        f'<code>{safe(section["source_html_sha256"])}</code>'
        '</details>'
        '</section>'
    )


STYLE = """
:root {
    color-scheme: dark;
    font-family: system-ui, sans-serif;
    background: #0b1220;
    color: #e2e8f0;
}
* { box-sizing: border-box; }
body {
    max-width: 1440px;
    margin: auto;
    padding: 24px;
    line-height: 1.5;
}
h1 { font-size: 30px; margin-bottom: 4px; }
h2 { font-size: 19px; margin-top: 0; }
h3 { font-size: 16px; }
.muted { color: #94a3b8; font-size: 13px; }
.banner {
    border: 1px solid #a16207;
    background: #29251b;
    color: #fde68a;
    padding: 16px;
    border-radius: 10px;
    margin: 20px 0;
}
.metrics {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 14px;
    margin: 20px 0;
}
.metric, .panel {
    background: #131e2e;
    border: 1px solid #273449;
    border-radius: 12px;
    padding: 20px;
    min-width: 0;
}
.metric-value {
    font-size: 25px;
    font-weight: 700;
    margin-top: 6px;
    overflow-wrap: anywhere;
}
.sections {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 16px;
}
.unavailable { border-color: #334155; }
.badge {
    display: inline-block;
    font-size: 11px;
    font-weight: 700;
    padding: 5px 10px;
    border-radius: 5px;
    background: #273449;
    color: #cbd5e1;
}
.available {
    background: #12352d;
    color: #6ee7b7;
}
table {
    border-collapse: collapse;
    width: 100%;
    margin: 12px 0;
    font-size: 13px;
}
th, td {
    padding: 10px 6px;
    border-bottom: 1px solid #273449;
    text-align: left;
    overflow-wrap: anywhere;
}
th { color: #94a3b8; font-weight: 500; }
td { text-align: right; }
.allocation-bar {
    display: flex;
    height: 26px;
    overflow: hidden;
    border-radius: 5px;
    background: #273449;
    margin: 14px 0;
}
.segment { height: 100%; }
.legend {
    font-size: 13px;
    margin: 6px 0;
}
.swatch {
    display: inline-block;
    width: 10px;
    height: 10px;
    margin-right: 8px;
    border-radius: 2px;
}
details { margin-top: 18px; }
summary { cursor: pointer; color: #93c5fd; }
code { overflow-wrap: anywhere; font-size: 11px; }
footer {
    color: #94a3b8;
    font-size: 12px;
    margin-top: 24px;
}
@media (max-width: 760px) {
    body { padding: 14px; }
    .sections { grid-template-columns: 1fr; }
}
"""


def build_unified_html(
    *,
    desk_sample=None,
    desk_economics=None,
    ai_case=None,
    monitoring_inputs=None,
    paper_gateway_response=None,
    include_portfolio_risk=False,
    economic_inputs=None,
    governance_inputs=None,
    fixture_mode=False,
):

    if fixture_mode is not True:

        raise PermissionError(
            "Explicit synthetic fixture mode required"
        )

    report = build_unified_report(
        desk_sample=desk_sample,
        desk_economics=desk_economics,
        ai_case=ai_case,
        monitoring_inputs=monitoring_inputs,
        paper_gateway_response=paper_gateway_response,
        include_portfolio_risk=include_portfolio_risk,
        economic_inputs=economic_inputs,
        governance_inputs=governance_inputs,
        fixture_mode=True,
    )

    if (
        report["status"]
        != "SYNTHETIC_UNIFIED_REPORT_COMPLETE"
        or report["research_only"] is not True
        or report["fixture_mode"] is not True
        or report["operationally_ready"] is not False
        or report["economic_acceptance_established"]
        is not False
    ):

        raise ValueError(
            "Invalid unified report boundary"
        )

    for field in (
        *AUTHORIZATION_FIELDS,
        *ACTIVITY_FIELDS,
    ):

        if report.get(field) is not False:

            raise ValueError(
                f"Unified report restriction violation: {field}"
            )

    payload = dict(report)

    fingerprint = payload.pop(
        "report_fingerprint"
    )

    if fingerprint != _fingerprint(payload):

        raise ValueError(
            "Unified report fingerprint mismatch"
        )

    sections = report["sections"]

    if set(sections) != set(SECTION_NAMES):

        raise ValueError(
            "Unified section inventory mismatch"
        )

    available = [
        name for name in SECTION_NAMES
        if sections[name]["availability"] == "AVAILABLE"
    ]

    if (
        available != report["available_sections"]
        or len(available)
        != report["available_section_count"]
    ):

        raise ValueError(
            "Section availability mismatch"
        )

    for section in sections.values():

        if section["operationally_verified"] is not False:

            raise ValueError(
                "Operational verification is unauthorized"
            )

        if section["availability"] == "AVAILABLE":

            if section["evidence_scope"] != "SYNTHETIC_FIXTURE":

                raise ValueError(
                    "Unexpected evidence scope"
                )

    paper = (
        sections["paper_simulation"]["metrics"]
        or {}
    )

    monitoring = (
        sections["model_monitoring"]["metrics"]
        or {}
    )

    metrics_html = "".join((
        metric(
            "Account equity",
            money(paper.get("equity")),
        ),
        metric(
            "Account cash",
            money(paper.get("cash")),
        ),
        metric(
            "Available cash",
            money(paper.get("available_cash")),
        ),
        metric(
            "Reserved cash",
            money(paper.get("reserved_cash")),
        ),
        metric(
            "Open positions",
            safe(paper.get("open_position_count")),
        ),
        metric(
            "Pending orders",
            safe(paper.get("pending_order_count")),
        ),
        metric(
            "Model health",
            safe(monitoring.get("health_status")),
        ),
        metric(
            "Available sections",
            f'{len(available)} / {len(SECTION_NAMES)}',
        ),
    ))

    sections_html = "".join(
        render_section(name, sections[name])
        for name in SECTION_NAMES
    )

    restrictions_html = table([
        (label(field), "LOCKED")
        for field in AUTHORIZATION_FIELDS
    ])

    limitations_html = "".join(
        f"<li>{safe(item)}</li>"
        for item in report["limitations"]
    )

    html = (
        '<!DOCTYPE html>'
        '<html lang="en"><head>'
        '<meta charset="utf-8">'
        '<meta name="viewport" '
        'content="width=device-width, initial-scale=1">'
        '<meta http-equiv="Content-Security-Policy" '
        'content="default-src \'none\'; '
        'style-src \'unsafe-inline\'; '
        'base-uri \'none\'; form-action \'none\'">'
        '<title>AI Trading Research Control Center</title>'
        f'<style>{STYLE}</style>'
        '</head><body>'
        '<header>'
        '<h1>AI Trading Research Platform</h1>'
        '<div class="muted">'
        'Unified Research Control Center'
        '</div>'
        '</header>'
        '<div class="banner">'
        '<strong>SYNTHETIC RESEARCH ONLY</strong>'
        '<p>Not current market data. '
        'Not actual investment performance. '
        'External trading remains disabled.</p>'
        '<p>Economic acceptance: NOT ESTABLISHED.</p>'
        '</div>'
        f'<div class="metrics">{metrics_html}</div>'
        f'<main class="sections">{sections_html}</main>'
        '<section class="panel" style="margin-top:16px">'
        '<h2>System Authorization</h2>'
        f'{restrictions_html}'
        '</section>'
        '<section class="panel" style="margin-top:16px">'
        '<h2>Evidence Limitations</h2>'
        f'<ul>{limitations_html}</ul>'
        '<p>Component timestamps are independent.</p>'
        '</section>'
        '<footer>'
        '<p>Unified source fingerprint:</p>'
        f'<code>{safe(fingerprint)}</code>'
        '<p>Static offline research dashboard. '
        'No automatic refresh or execution controls.</p>'
        '</footer>'
        '</body></html>'
    )

    result = {
        "status": "SYNTHETIC_UNIFIED_HTML_COMPLETE",
        "schema_version": "1.0",
        "research_only": True,
        "fixture_mode": True,
        "operationally_ready": False,
        "economic_acceptance_established": False,
        "available_section_count": len(available),
        "unavailable_section_count": (
            len(SECTION_NAMES) - len(available)
        ),
        "source_report_fingerprint": fingerprint,
        "component_fingerprints": dict(
            report["component_fingerprints"]
        ),
        "html": html,
        "html_sha256": sha256(
            html.encode("utf-8")
        ).hexdigest(),
        "limitations": [
            "SYNTHETIC_EVIDENCE_ONLY",
            "STATIC_HTML_ONLY",
            "NO_OPERATIONAL_CERTIFICATION",
            "NO_EXTERNAL_TRADING",
            "UNCONNECTED_SECTIONS_UNAVAILABLE",
            "NO_HISTORICAL_EQUITY_CURVE",
            "NO_AUTOMATIC_REFRESH",
        ],
    }

    for field in (
        *AUTHORIZATION_FIELDS,
        *ACTIVITY_FIELDS,
    ):

        result[field] = False

    result["report_fingerprint"] = (
        _fingerprint(result)
    )

    return result


# Read-only mixed-evidence dashboard renderer.
# The accepted synthetic renderer is not bypassed for
# synthetic evidence; it is invoked independently.

from html import escape as _archive_escape

from app.research_dashboard_archives import (
    read_archives as _read_dashboard_archives,
)

_build_synthetic_html = build_unified_html


def build_archived_unified_html(
    *,
    archive_project_root,
    monitoring_inputs=None,
    paper_gateway_response=None,
    include_portfolio_risk=False,
    economic_inputs=None,
    governance_inputs=None,
    fixture_mode=False,
):

    if fixture_mode is not True:

        raise PermissionError(
            "Explicit research fixture mode required"
        )

    base = _build_synthetic_html(
        monitoring_inputs=monitoring_inputs,
        paper_gateway_response=paper_gateway_response,
        include_portfolio_risk=include_portfolio_risk,
        economic_inputs=economic_inputs,
        governance_inputs=governance_inputs,
        fixture_mode=True,
    )

    archives = _read_dashboard_archives(
        archive_project_root
    )

    parts = [
        "<section>",
        "<h2>Archived Research Evidence</h2>",
        "<p>ARCHIVED_UNCERTIFIED. "
        "Read-only local CSV artifacts. "
        "Not current trading signals. "
        "No freshness or data-quality certification.</p>",
    ]

    for name, source in archives.items():

        parts.append(
            "<h3>" + _archive_escape(
                name.replace("_", " ").title()
            ) + "</h3>"
        )

        parts.append("<table>")

        for key, value in source.items():

            parts.append(
                "<tr><th>"
                + _archive_escape(
                    key.replace("_", " ").title()
                )
                + "</th><td>"
                + _archive_escape(str(value))
                + "</td></tr>"
            )

        parts.append("</table>")

    parts.append("</section>")

    html = base["html"]

    if html.count("</body>") != 1:

        raise ValueError(
            "Unexpected synthetic HTML document boundary"
        )

    html = html.replace(
        "</body>",
        "".join(parts) + "</body>",
        1,
    )

    result = dict(base)

    result["status"] = (
        "MIXED_RESEARCH_DASHBOARD_COMPLETE"
    )

    result["evidence_scope"] = (
        "SYNTHETIC_AND_ARCHIVED_UNCERTIFIED"
        if archives else "SYNTHETIC_FIXTURE"
    )

    result["archive_reports"] = archives

    result["archive_section_count"] = len(archives)

    result["available_section_count"] = (
        base["available_section_count"] + len(archives)
    )

    result["unavailable_section_count"] = (
        8 - result["available_section_count"]
    )

    result["production_data_accessed"] = bool(archives)

    result["limitations"] = list(
        base["limitations"]
    ) + [
        "ARCHIVED_CSV_READ_ONLY",
        "ARCHIVED_EVIDENCE_NOT_CURRENT",
        "BASE_SYNTHETIC_SECTION_STATUS_UNCHANGED",
    ]

    result["html"] = html

    result["html_sha256"] = sha256(
        html.encode("utf-8")
    ).hexdigest()

    result.pop("report_fingerprint")

    result["report_fingerprint"] = _fingerprint(result)

    return result
