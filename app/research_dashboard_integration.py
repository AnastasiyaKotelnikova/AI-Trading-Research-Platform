"""O5-I: read-only synthetic operational research dashboard."""

from copy import deepcopy
from datetime import date
from hashlib import sha256
from math import isclose, isfinite, fsum
import re

from app.research_unified_dashboard_html import (
    STYLE,
    safe,
    label,
    money,
    metric,
    table,
)

from app.research_economic_integration import (
    SCOPE,
    PORTFOLIOS,
    EXECUTED_PORTFOLIOS,
    BLOCK_LENGTHS,
    PRIMARY_BLOCK_LENGTH,
    REPLICATIONS,
    CONFIDENCE_LEVEL,
    RANDOM_SEED,
    _daily_returns,
    _flags,
)

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)


NAMES = {
    "MOMENTUM": "Momentum",
    "SPY": "SPY",
    "QQQ": "QQQ",
    "CASH": "Cash",
    "LIQUIDITY_RANKING": "Liquidity Ranking",
    "RANDOM_SELECTION": "Random Selection",
}

COLORS = {
    "MOMENTUM": "#38bdf8",
    "SPY": "#4ade80",
    "QQQ": "#fbbf24",
    "CASH": "#cbd5e1",
    "LIQUIDITY_RANKING": "#c084fc",
    "RANDOM_SELECTION": "#fb7185",
}

DASHES = {
    "MOMENTUM": "",
    "SPY": "9 4",
    "QQQ": "3 4",
    "CASH": "2 7",
    "LIQUIDITY_RANKING": "12 5 3 5",
    "RANDOM_SELECTION": "6 5",
}

ANCHORS = (
    "report_fingerprint",
    "comparison_fingerprint",
    "comparison_input_fingerprint",
    "observation_manifest_fingerprint",
    "snapshot_fingerprint",
    "evidence_head_fingerprint",
    "strategy_report_sha256",
)

INTERVAL_NAMES = (
    *PORTFOLIOS,
    *(
        "MOMENTUM_MINUS_" + name
        for name in PORTFOLIOS
        if name != "MOMENTUM"
    ),
)

EXTRA_STYLE = """
.panel { margin-bottom: 18px; }
.chart { width: 100%; height: auto; display: block; }
.chart text {
    fill: #cbd5e1;
    font-size: 11px;
    font-family: system-ui, sans-serif;
}
.chart-grid { stroke: #334155; stroke-width: 1; }
.chart-zero {
    stroke: #94a3b8;
    stroke-width: 1;
    stroke-dasharray: 4 4;
}
.chart-legend {
    display: flex;
    flex-wrap: wrap;
    gap: 8px 20px;
    margin: 12px 0;
    font-size: 13px;
}
.chart-legend span { display: inline-flex; align-items: center; }
.chart-legend i {
    display: inline-block;
    width: 12px;
    height: 12px;
    margin-right: 7px;
    border-radius: 3px;
}
.scroll-table { overflow-x: auto; }
.scroll-table table { min-width: 640px; }
.locked { color: #fca5a5; }
.unavailable-text { color: #94a3b8; }
.pass { color: #86efac; }
.fail { color: #fca5a5; }
"""


def _require(condition, message):

    if not condition:
        raise ValueError(message)


def _number(value):

    _require(
        type(value) in (int, float)
        and isfinite(value),
        "Finite numeric dashboard value required",
    )

    return float(value)


def _close(actual, expected, message):

    _require(
        isclose(
            _number(actual),
            _number(expected),
            rel_tol=1e-9,
            abs_tol=1e-8,
        ),
        message,
    )


def _anchor(value):

    _require(
        isinstance(value, str)
        and re.fullmatch(r"[0-9a-f]{64}", value)
        is not None,
        "Valid fingerprint anchor required",
    )

    return value


def _pct(value, *, fractional=False, digits=2):

    if value is None:
        return "Unavailable"

    value = _number(value)

    if fractional:
        value *= 100

    return f"{value:.{digits}f}%"


def _decimal(value, digits=4):

    if value is None:
        return "Unavailable"

    return f"{_number(value):.{digits}f}"


def _usd(value):

    if value is None:
        return "Unavailable"

    return f"${_number(value):,.2f}"


def _count(value):

    if value is None:
        return "Unavailable"

    _require(
        type(value) is int and value >= 0,
        "Invalid observation or trade count",
    )

    return value


def _name(value):

    if value.startswith("MOMENTUM_MINUS_"):

        benchmark = value.removeprefix(
            "MOMENTUM_MINUS_"
        )

        return "Momentum minus " + NAMES[benchmark]

    return NAMES[value]


def _verify_report(report, expected_report_fingerprint):

    _require(
        isinstance(report, dict),
        "Economic assessment mapping required",
    )

    expected = _anchor(expected_report_fingerprint)

    payload = deepcopy(report)

    actual = payload.pop("report_fingerprint", None)

    _require(
        actual == expected,
        "Economic assessment anchor mismatch",
    )

    _require(
        protocol_fingerprint(payload) == expected,
        "Economic assessment fingerprint mismatch",
    )

    _require(
        report["status"] ==
        "SYNTHETIC_ECONOMIC_ASSESSMENT_COMPLETE",
        "Incomplete economic assessment",
    )

    _require(
        report["schema_version"] == "1.0",
        "Unsupported economic assessment schema",
    )

    _require(
        report["scope"] == SCOPE,
        "Invalid synthetic evidence scope",
    )

    _require(
        report["economic_decision"] == "NOT_EVALUABLE",
        "Economic acceptance is unauthorized",
    )

    for field, expected_value in _flags().items():

        if field == "authorization_gates":

            gates = report.get(field)

            _require(
                isinstance(gates, dict)
                and set(gates) == set("ABCDEFG")
                and all(
                    value is False
                    for value in gates.values()
                ),
                "Authorization gates must remain closed",
            )

        else:

            _require(
                report.get(field) is expected_value,
                "Research boundary violation: " + field,
            )

    for field in ANCHORS:
        _anchor(report[field])


def _chart_data(report):

    sessions = report["execution_sessions"]

    _require(
        isinstance(sessions, list) and bool(sessions),
        "Execution sessions required",
    )

    for session in sessions:

        _require(
            isinstance(session, str)
            and date.fromisoformat(session).isoformat()
            == session,
            "Invalid execution session",
        )

    capital = _number(report["starting_capital_usd"])

    _require(capital > 0, "Invalid starting capital")

    for key in (
        "equity_curves", "daily_returns", "portfolios"
    ):

        _require(
            set(report[key]) == set(PORTFOLIOS),
            "Incomplete portfolio inventory: " + key,
        )

    _require(
        set(report["benchmarks"])
        == set(PORTFOLIOS) - {"MOMENTUM"},
        "Incomplete benchmark inventory",
    )

    equity = {}
    drawdowns = {}

    for name in PORTFOLIOS:

        curve = report["equity_curves"][name]

        calculated = _daily_returns(
            curve, sessions, capital
        )

        stored = report["daily_returns"][name]

        _require(
            len(stored) == len(calculated),
            "Daily return alignment mismatch",
        )

        for actual, expected in zip(
            calculated, stored
        ):

            _close(
                actual,
                expected,
                "Daily return mismatch",
            )

        levels = [
            capital,
            *[
                _number(row["Equity"])
                for row in curve
            ],
        ]

        peak = capital
        series = []

        for value in levels:

            peak = max(peak, value)

            series.append(
                (value / peak - 1.0) * 100
            )

        portfolio = report["portfolios"][name]

        _close(
            portfolio["initial_capital_usd"],
            capital,
            "Starting capital mismatch",
        )

        _close(
            portfolio["final_equity_usd"],
            levels[-1],
            "Final equity mismatch",
        )

        _close(
            portfolio["net_return_pct"],
            (levels[-1] / capital - 1) * 100,
            "Portfolio return mismatch",
        )

        _close(
            portfolio["net_profit_loss_usd"],
            levels[-1] - capital,
            "Portfolio profit and loss mismatch",
        )

        _close(
            portfolio["maximum_drawdown_pct"],
            abs(min(series)),
            "Portfolio drawdown mismatch",
        )

        equity[name] = levels
        drawdowns[name] = series

    momentum = report["portfolios"][
        "MOMENTUM"
    ]["net_return_pct"]

    for name, benchmark in report["benchmarks"].items():

        net_return = report["portfolios"][
            name
        ]["net_return_pct"]

        _close(
            benchmark["return_pct"],
            net_return,
            "Benchmark return mismatch",
        )

        _close(
            benchmark["momentum_excess_return_pp"],
            momentum - net_return,
            "Benchmark excess return mismatch",
        )

    return {
        "session_labels": [
            "Initial capital",
            *sessions,
        ],
        "equity_usd": equity,
        "drawdown_pct": drawdowns,
    }


def _validate_observation(report):

    observation = report["observation"]

    planned = _count(
        observation["planned_session_count"]
    )

    recorded = _count(
        observation["recorded_session_count"]
    )

    captured = _count(
        observation["captured_session_count"]
    )

    missing = _count(
        observation["missing_session_count"]
    )

    unrecorded = _count(
        observation["unrecorded_session_count"]
    )

    _require(
        all(
            value is not None
            for value in (
                planned, recorded, captured,
                missing, unrecorded,
            )
        ),
        "Observation counts required",
    )

    _require(
        planned > 0
        and captured + missing == recorded
        and recorded + unrecorded == planned,
        "Observation counts do not reconcile",
    )

    _close(
        observation["planned_coverage"],
        captured / planned,
        "Planned coverage mismatch",
    )

    _close(
        observation["recorded_coverage"],
        captured / recorded if recorded else 0,
        "Recorded coverage mismatch",
    )

    _close(
        report["normalized_metrics"]["data_coverage"],
        captured / planned,
        "Economic coverage mismatch",
    )


def _validate_uncertainty(report):

    uncertainty = report["uncertainty"]

    sessions = report["execution_sessions"]

    n = len(sessions)

    _require(
        uncertainty["method"]
        == "NONCIRCULAR_MOVING_BLOCK_PERCENTILE"
        and uncertainty["return_units"]
        == "FRACTION_PER_SESSION"
        and uncertainty["confidence_level"]
        == CONFIDENCE_LEVEL
        and uncertainty["primary_block_length"]
        == PRIMARY_BLOCK_LENGTH
        and uncertainty["sensitivity_block_lengths"]
        == [5, 20]
        and uncertainty["random_seed"] == RANDOM_SEED
        and uncertainty["replications_requested"]
        == REPLICATIONS
        and uncertainty["session_count"] == n
        and uncertainty["paired_benchmark_resampling"]
        is True
        and uncertainty[
            "multiple_comparison_adjustment_applied"
        ] is False
        and uncertainty[
            "operational_statistical_acceptance"
        ] is False,
        "Statistical configuration mismatch",
    )

    results = uncertainty["results"]

    _require(
        set(results) == {
            str(value) for value in BLOCK_LENGTHS
        },
        "Bootstrap block inventory mismatch",
    )

    means = {
        name: fsum(
            report["daily_returns"][name]
        ) / n
        for name in PORTFOLIOS
    }

    means.update({
        "MOMENTUM_MINUS_" + name:
            means["MOMENTUM"] - means[name]
        for name in PORTFOLIOS
        if name != "MOMENTUM"
    })

    for block in BLOCK_LENGTHS:

        result = results[str(block)]

        available = n >= 2 * block

        expected_status = (
            "COMPLETE"
            if available
            else "INSUFFICIENT_SAMPLE"
        )

        _require(
            result["status"] == expected_status
            and result["block_length"] == block
            and result["session_count"] == n
            and result["minimum_sessions"] == 2 * block
            and result["replications_completed"] == (
                REPLICATIONS if available else 0
            ),
            "Bootstrap block status mismatch",
        )

        intervals = result["intervals"]

        _require(
            set(intervals) == set(INTERVAL_NAMES),
            "Confidence interval inventory mismatch",
        )

        for name, interval in intervals.items():

            _close(
                interval["mean_daily_return"],
                means[name],
                "Bootstrap mean return mismatch",
            )

            lower = interval["lower_bound"]
            upper = interval["upper_bound"]

            if available:

                _require(
                    _number(lower) <= _number(upper),
                    "Invalid confidence interval",
                )

            else:

                _require(
                    lower is None and upper is None,
                    "Unavailable confidence bounds fabricated",
                )

    primary = results[str(PRIMARY_BLOCK_LENGTH)]

    complete = primary["status"] == "COMPLETE"

    _require(
        uncertainty["status"] == (
            "SYNTHETIC_BOOTSTRAP_COMPLETE"
            if complete
            else "INSUFFICIENT_SAMPLE"
        )
        and report["uncertainty_assessed"] is complete,
        "Primary uncertainty status mismatch",
    )

    checks = uncertainty[
        "primary_positive_lower_bound_checks"
    ]

    required = {
        "MOMENTUM",
        "MOMENTUM_MINUS_SPY",
        "MOMENTUM_MINUS_QQQ",
    }

    _require(
        set(checks) == required,
        "Primary confidence checks incomplete",
    )

    for name in required:

        check = checks[name]

        lower = primary["intervals"][name][
            "lower_bound"
        ]

        expected = (
            "UNAVAILABLE"
            if lower is None
            else "PASS" if lower > 0
            else "FAIL"
        )

        _require(
            check["lower_bound"] == lower
            and check["operator"] == ">"
            and check["threshold"] == 0.0
            and check["status"] == expected,
            "Primary confidence check mismatch",
        )

    _require(
        uncertainty[
            "primary_positive_lower_bounds_met"
        ] is all(
            row["status"] == "PASS"
            for row in checks.values()
        ),
        "Primary confidence conclusion mismatch",
    )


def _validate_policy(report):

    for name in (
        "snapshot_numerical_assessment",
        "research_policy_numerical_assessment",
    ):

        assessment = report[name]

        _require(
            assessment["economic_acceptance"] is False,
            "Unauthorized economic threshold acceptance",
        )

        _require(
            assessment["status"] in (
                "FAIL",
                "INSUFFICIENT_EVIDENCE",
                "NUMERICAL_THRESHOLDS_MET",
            ),
            "Unexpected numerical assessment status",
        )

        existing = assessment[
            "existing_threshold_assessment"
        ]

        for field in AUTHORIZATION_FIELDS:

            _require(
                existing.get(field) is False,
                "Nested economic authorization violation",
            )


def _grid_table(headers, rows):

    parts = [
        '<div class="scroll-table"><table><thead><tr>'
    ]

    parts.extend(
        "<th>" + safe(value) + "</th>"
        for value in headers
    )

    parts.append("</tr></thead><tbody>")

    for row in rows:

        parts.append("<tr>")

        parts.extend(
            "<td>" + safe(value) + "</td>"
            for value in row
        )

        parts.append("</tr>")

    parts.append("</tbody></table></div>")

    return "".join(parts)


def _panel(title, content):

    return (
        '<section class="panel">'
        "<h2>" + safe(title) + "</h2>"
        + content
        + "</section>"
    )


def _legend():

    return (
        '<div class="chart-legend">'
        + "".join(
            '<span><i style="background:'
            + COLORS[name]
            + '"></i>'
            + safe(NAMES[name])
            + "</span>"
            for name in PORTFOLIOS
        )
        + "</div>"
    )


def _line_chart(
    series,
    session_labels,
    *,
    title,
    unit,
):

    all_values = [
        _number(value)
        for name in PORTFOLIOS
        for value in series[name]
    ]

    low = min(all_values)
    high = max(all_values)

    padding = (
        (high - low) * 0.06
        if high > low
        else max(abs(low) * 0.01, 0.01)
    )

    low -= padding
    high += padding

    width = 900
    height = 350

    left = 100
    right = 875
    top = 20
    bottom = 285

    n = len(session_labels)

    _require(n >= 2, "Chart requires session data")

    def x(index):
        return left + (right - left) * index / (n - 1)

    def y(value):
        return bottom - (
            (value - low) / (high - low)
            * (bottom - top)
        )

    parts = [
        f'<svg class="chart" viewBox="0 0 {width} {height}" '
        'role="img" aria-label="' + safe(title) + '">',
        "<title>" + safe(title) + "</title>",
    ]

    for index in range(5):

        value = low + (high - low) * index / 4

        yy = y(value)

        tick = (
            f"${value:,.2f}"
            if unit == "USD"
            else f"{value:.2f}%"
        )

        parts.append(
            f'<line class="chart-grid" '
            f'x1="{left}" y1="{yy:.3f}" '
            f'x2="{right}" y2="{yy:.3f}"/>'
            f'<text x="{left - 8}" y="{yy + 4:.3f}" '
            'text-anchor="end">'
            + safe(tick)
            + "</text>"
        )

    for index in sorted({0, 1, n // 2, n - 1}):

        xx = x(index)

        tick = (
            "Initial"
            if index == 0
            else session_labels[index]
        )

        align = (
            "start" if index == 0
            else "end" if index == n - 1
            else "middle"
        )

        parts.append(
            f'<text x="{xx:.3f}" y="{bottom + 23}" '
            f'text-anchor="{align}">'
            + safe(tick)
            + "</text>"
        )

    if low <= 0 <= high:

        parts.append(
            '<line class="chart-zero" '
            f'x1="{left}" y1="{y(0):.3f}" '
            f'x2="{right}" y2="{y(0):.3f}"/>'
        )

    for name in PORTFOLIOS:

        values = series[name]

        _require(
            len(values) == n,
            "Chart series length mismatch",
        )

        points = " ".join(
            f"{x(index):.3f},{y(value):.3f}"
            for index, value in enumerate(values)
        )

        stroke_width = (
            3 if name == "MOMENTUM" else 2
        )

        parts.append(
            f'<polyline data-portfolio="{name}" '
            f'points="{points}" fill="none" '
            f'stroke="{COLORS[name]}" '
            f'stroke-width="{stroke_width}" '
            f'stroke-dasharray="{DASHES[name]}" '
            'stroke-linejoin="round" '
            'stroke-linecap="round"/>'
        )

    parts.append("</svg>")

    return "".join(parts) + _legend()


def _interval_chart(primary):

    if primary["status"] != "COMPLETE":

        return (
            '<p class="unavailable-text">'
            'Primary confidence intervals: UNAVAILABLE - '
            'INSUFFICIENT_SAMPLE.</p>'
        )

    names = [
        "MOMENTUM",
        *[
            "MOMENTUM_MINUS_" + name
            for name in PORTFOLIOS
            if name != "MOMENTUM"
        ],
    ]

    values = primary["intervals"]

    bounds = [0.0]

    for name in names:

        item = values[name]

        bounds.extend([
            item["lower_bound"] * 100,
            item["upper_bound"] * 100,
            item["mean_daily_return"] * 100,
        ])

    low = min(bounds)
    high = max(bounds)

    padding = (
        (high - low) * 0.08
        if high > low
        else 0.01
    )

    low -= padding
    high += padding

    left = 245
    right = 870

    def x(value):
        return left + (
            (value - low) / (high - low)
            * (right - left)
        )

    parts = [
        '<svg class="chart" viewBox="0 0 900 310" '
        'role="img" aria-label="Primary bootstrap confidence intervals">',
        "<title>95% bootstrap confidence intervals</title>",
        f'<line class="chart-zero" x1="{x(0):.3f}" '
        f'x2="{x(0):.3f}" y1="10" y2="255"/>',
    ]

    for index, name in enumerate(names):

        yy = 25 + index * 40

        interval = values[name]

        lower = x(interval["lower_bound"] * 100)
        upper = x(interval["upper_bound"] * 100)
        mean = x(interval["mean_daily_return"] * 100)

        parts.append(
            f'<text x="8" y="{yy + 4}">'
            + safe(_name(name))
            + "</text>"
            f'<line data-confidence-series="{name}" '
            f'x1="{lower:.3f}" x2="{upper:.3f}" '
            f'y1="{yy}" y2="{yy}" '
            'stroke="#38bdf8" stroke-width="3"/>'
            f'<line x1="{lower:.3f}" x2="{lower:.3f}" '
            f'y1="{yy - 6}" y2="{yy + 6}" '
            'stroke="#38bdf8" stroke-width="2"/>'
            f'<line x1="{upper:.3f}" x2="{upper:.3f}" '
            f'y1="{yy - 6}" y2="{yy + 6}" '
            'stroke="#38bdf8" stroke-width="2"/>'
            f'<circle cx="{mean:.3f}" cy="{yy}" '
            'r="5" fill="#e2e8f0"/>'
        )

    for index in range(5):

        value = low + (high - low) * index / 4

        parts.append(
            f'<text x="{x(value):.3f}" y="280" '
            'text-anchor="middle">'
            f"{value:.4f}%</text>"
        )

    parts.append("</svg>")

    return "".join(parts)


def _portfolio_panel(report):

    rows = []

    for name in PORTFOLIOS:

        portfolio = report["portfolios"][name]

        costs = _number(
            portfolio[
                "completed_trade_costs_usd"
                if name in EXECUTED_PORTFOLIOS
                else "transaction_costs_usd"
            ]
        )

        _require(costs >= 0, "Negative transaction costs")

        rows.append((
            NAMES[name],
            _usd(portfolio["final_equity_usd"]),
            _usd(portfolio["net_profit_loss_usd"]),
            _pct(portfolio["net_return_pct"]),
            _pct(portfolio["maximum_drawdown_pct"]),
            _usd(costs),
            _count(
                portfolio.get("completed_trade_count")
            ),
            _decimal(
                portfolio.get("dollar_profit_factor")
            ),
        ))

    content = _grid_table(
        (
            "Portfolio",
            "Final equity",
            "Net P/L",
            "Net return",
            "Max drawdown",
            "Transaction costs",
            "Completed trades",
            "Profit factor",
        ),
        rows,
    )

    return _panel(
        "Portfolio performance",
        content
        + '<p class="muted">'
        'Unavailable trade metrics are not zero. '
        'Market references are not strategy trade ledgers.'
        '</p>',
    )


def _benchmark_panel(report):

    rows = []

    for name in PORTFOLIOS:

        if name == "MOMENTUM":
            continue

        benchmark = report["benchmarks"][name]

        rows.append((
            NAMES[name],
            _pct(benchmark["return_pct"]),
            _decimal(
                benchmark["momentum_excess_return_pp"]
            ) + " pp",
        ))

    return _panel(
        "Benchmark comparisons",
        _grid_table(
            (
                "Benchmark",
                "Benchmark net return",
                "Momentum excess return",
            ),
            rows,
        ),
    )


def _uncertainty_panel(uncertainty):

    primary = uncertainty["results"][
        str(PRIMARY_BLOCK_LENGTH)
    ]

    block_rows = []

    interval_rows = []

    for block in BLOCK_LENGTHS:

        result = uncertainty["results"][str(block)]

        block_rows.append((
            block,
            result["status"],
            result["session_count"],
            result["minimum_sessions"],
            result["replications_completed"],
        ))

        for name in INTERVAL_NAMES:

            interval = result["intervals"][name]

            interval_rows.append((
                block,
                _name(name),
                _pct(
                    interval["mean_daily_return"],
                    fractional=True,
                    digits=4,
                ),
                _pct(
                    interval["lower_bound"],
                    fractional=True,
                    digits=4,
                ),
                _pct(
                    interval["upper_bound"],
                    fractional=True,
                    digits=4,
                ),
            ))

    check_rows = [
        (
            _name(name),
            _pct(
                check["lower_bound"],
                fractional=True,
                digits=4,
            ),
            check["status"],
        )
        for name, check in uncertainty[
            "primary_positive_lower_bound_checks"
        ].items()
    ]

    content = (
        "<p>"
        "95% moving-block bootstrap. Primary block: 10 sessions. "
        "Sensitivity: 5 and 20 sessions. "
        "10,000 replications when sufficient. Seed: 42."
        "</p>"
        '<p class="muted">'
        "All interval values are percentages per session. "
        "Synthetic intervals are not empirical profitability evidence."
        "</p>"
        + _interval_chart(primary)
        + "<h3>Block availability</h3>"
        + _grid_table(
            (
                "Block length",
                "Status",
                "Sessions",
                "Minimum sessions",
                "Replications completed",
            ),
            block_rows,
        )
        + "<h3>Primary positive lower-bound checks</h3>"
        + _grid_table(
            ("Measure", "Lower bound", "Status"),
            check_rows,
        )
        + "<h3>Confidence intervals and sensitivity analysis</h3>"
        + _grid_table(
            (
                "Block",
                "Measure",
                "Daily mean",
                "Lower bound",
                "Upper bound",
            ),
            interval_rows,
        )
        + '<p class="muted">'
        "Provisional two-block minimum. "
        "No multiple-comparison adjustment. "
        "Final statistical policy not frozen."
        "</p>"
    )

    return _panel("Statistical uncertainty", content)


def _observation_panel(observation):

    rows = []

    for key in (
        "planned_session_count",
        "recorded_session_count",
        "captured_session_count",
        "missing_session_count",
        "unrecorded_session_count",
        "recorded_coverage",
        "planned_coverage",
        "minimum_capture_count_reached",
        "extended_capture_count_reached",
        "all_sessions_recorded",
        "structural_observation_checks_passed",
    ):

        value = observation[key]

        if key.endswith("_coverage"):

            value = _pct(value, fractional=True)

        elif type(value) is bool:

            value = "Yes" if value else "No"

        rows.append((
            label(key),
            safe(value),
        ))

    return _panel(
        "Observation coverage",
        table(rows)
        + "<h3>Structural blockers</h3>"
        + _items(
            observation["structural_blockers"]
        ),
    )


def _policy_value(name, value):

    if name == "profit_factor":

        return _decimal(value)

    if name == "trade_count":

        return _count(value)

    return _pct(value, fractional=True)


def _policy_panel(title, assessment):

    checks = assessment[
        "existing_threshold_assessment"
    ]["checks"]

    rows = [
        (
            name.replace("_", " ").title(),
            _policy_value(name, item["value"]),
            item["operator"],
            _policy_value(name, item["threshold"]),
            item["status"],
        )
        for name, item in checks.items()
    ]

    strict = [
        (
            name.replace("_", " ").title(),
            _policy_value(name, item["value"]),
            item["operator"],
            _policy_value(name, item["threshold"]),
            item["status"],
        )
        for name, item in assessment[
            "strict_positive_checks"
        ].items()
    ]

    headers = (
        "Measure",
        "Observed",
        "Rule",
        "Boundary",
        "Status",
    )

    return _panel(
        title,
        "<p>Numerical assessment: "
        + safe(assessment["status"])
        + "</p>"
        + _grid_table(headers, rows)
        + "<h3>Strict positivity requirements</h3>"
        + _grid_table(headers, strict)
        + '<p class="muted">'
        "Numerical threshold results do not authorize "
        "economic acceptance."
        "</p>",
    )


def _items(values):

    if not values:

        return "<p>None recorded.</p>"

    return (
        "<ul>"
        + "".join(
            "<li>" + safe(value) + "</li>"
            for value in values
        )
        + "</ul>"
    )


def build_research_dashboard(
    *,
    assessment,
    expected_report_fingerprint,
    fixture_mode=False,
):
    """Render verified O5-H output without executing research."""

    if fixture_mode is not True:
        raise PermissionError(
            "Synthetic dashboard mode required"
        )

    report = deepcopy(assessment)

    _verify_report(
        report,
        expected_report_fingerprint,
    )

    charts = _chart_data(report)

    _validate_observation(report)
    _validate_uncertainty(report)
    _validate_policy(report)

    momentum = report["portfolios"]["MOMENTUM"]

    cards = "".join((
        metric(
            "Starting capital",
            money(report["starting_capital_usd"]),
        ),
        metric(
            "Momentum final equity",
            money(momentum["final_equity_usd"]),
        ),
        metric(
            "Momentum net return",
            safe(_pct(momentum["net_return_pct"])),
        ),
        metric(
            "Momentum max drawdown",
            safe(_pct(momentum["maximum_drawdown_pct"])),
        ),
        metric(
            "Planned observation coverage",
            safe(_pct(
                report["observation"]["planned_coverage"],
                fractional=True,
            )),
        ),
        metric(
            "Completed strategy trades",
            safe(momentum["completed_trade_count"]),
        ),
    ))

    sections = [

        _panel(
            "Comparative equity curves",
            _line_chart(
                charts["equity_usd"],
                charts["session_labels"],
                title="Six portfolio equity curves",
                unit="USD",
            )
            + '<p class="muted">'
            "All curves start from declared initial capital. "
            "First-session costs are retained."
            "</p>",
        ),

        _panel(
            "Comparative drawdowns",
            _line_chart(
                charts["drawdown_pct"],
                charts["session_labels"],
                title="Six portfolio drawdown curves",
                unit="PERCENT",
            ),
        ),

        _portfolio_panel(report),

        _benchmark_panel(report),

        _observation_panel(
            report["observation"]
        ),

        _uncertainty_panel(
            report["uncertainty"]
        ),

        _policy_panel(
            "Snapshot economic thresholds",
            report["snapshot_numerical_assessment"],
        ),

        _policy_panel(
            "Research policy economic thresholds",
            report["research_policy_numerical_assessment"],
        ),

        _panel(
            "Evidence fingerprints",
            table([
                (label(field), safe(report[field]))
                for field in ANCHORS
            ])
            + '<p class="muted">'
            "Caller-retained source fingerprint verified. "
            "Independent external anchor trust and trusted "
            "timestamps remain unestablished."
            "</p>",
        ),

        _panel(
            "Authorization and restrictions",
            table([
                (label(field), "LOCKED")
                for field in AUTHORIZATION_FIELDS
            ] + [
                ("Gate " + gate, "LOCKED")
                for gate in "ABCDEFG"
            ])
            + "<h3>Operational blockers</h3>"
            + _items(report["operational_blockers"]),
        ),

        _panel(
            "Evidence limitations",
            _items(report["limitations"]),
        ),
    ]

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
        '<title>AI Trading Research - Operational Research Dashboard</title>'
        "<style>" + STYLE + EXTRA_STYLE + "</style>"
        "</head><body>"
        "<header><h1>AI Trading Research Platform</h1>"
        '<p class="muted">Operational Research Dashboard</p>'
        "</header>"
        '<div class="banner">'
        "<strong>SYNTHETIC RESEARCH ONLY - TRADING LOCKED</strong>"
        "<p>Not current market data. Not actual investment performance.</p>"
        "<p>Economic acceptance: NOT ESTABLISHED.</p>"
        "<p>Configuration freeze: PENDING.</p>"
        "</div>"
        '<div class="metrics">' + cards + "</div>"
        "<main>" + "".join(sections) + "</main>"
        "<footer>"
        "<p>Static offline research dashboard. "
        "No automatic refresh or execution controls.</p>"
        "</footer>"
        "</body></html>"
    )

    result = {
        "status":
            "SYNTHETIC_RESEARCH_DASHBOARD_COMPLETE",
        "schema_version": "1.0",
        "scope": SCOPE,
        "source_report_fingerprint":
            report["report_fingerprint"],
        "source_fingerprint_verified": True,
        "source_anchors": {
            field: report[field]
            for field in ANCHORS
        },
        "portfolio_count": len(PORTFOLIOS),
        "execution_session_count": len(
            report["execution_sessions"]
        ),
        "chart_data": charts,
        "uncertainty_status":
            report["uncertainty"]["status"],
        "economic_decision": "NOT_EVALUABLE",
        "html": html,
        "html_sha256":
            sha256(html.encode("utf-8")).hexdigest(),
        "files_written": False,
        "network_requests": False,
        "research_execution_performed": False,
        "limitations": deepcopy(report["limitations"]),
        **_flags(),
    }

    result["dashboard_fingerprint"] = (
        protocol_fingerprint(result)
    )

    return result
