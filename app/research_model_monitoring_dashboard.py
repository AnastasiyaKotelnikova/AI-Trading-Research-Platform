"""Read-only synthetic model monitoring dashboard."""

from hashlib import sha256
from html import escape

from app.research_model_rolling_performance import (
    _fingerprint,
    _timestamp,
)

from app.research_model_retraining_policy import (
    AUTHORIZATION_FIELDS,
    _verify_report,
    _verify_health,
)


def _display(value):

    if value is None:
        return "Unavailable"

    if type(value) is bool:
        return "Yes" if value else "No"

    if type(value) is float:
        return f"{value:.4f}"

    return str(value)


def _safe(value):

    return escape(_display(value), quote=True)


def _table(headers, rows):

    heading = "".join(
        f"<th>{_safe(value)}</th>"
        for value in headers
    )

    body = "".join(
        "<tr>"
        + "".join(
            f"<td>{_safe(value)}</td>"
            for value in row
        )
        + "</tr>"
        for row in rows
    )

    return (
        "<div class='table-wrap'>"
        "<table><thead><tr>"
        + heading
        + "</tr></thead><tbody>"
        + body
        + "</tbody></table></div>"
    )


def _section(title, content):

    return (
        "<section><h2>"
        + _safe(title)
        + "</h2>"
        + content
        + "</section>"
    )


def _items(values):

    if not values:
        return "<p>None reported.</p>"

    return (
        "<ul>"
        + "".join(
            f"<li>{_safe(value)}</li>"
            for value in values
        )
        + "</ul>"
    )


def _metric_card(label, value, detail):

    return (
        "<article class='metric'>"
        f"<div class='label'>{_safe(label)}</div>"
        f"<div class='value'>{_safe(value)}</div>"
        f"<div class='detail'>{_safe(detail)}</div>"
        "</article>"
    )


def build_monitoring_dashboard(
    *,
    health_report,
    retraining_report,
    comparison_report=None,
    fixture_mode=False,
):
    """Render accepted synthetic reports without filesystem writes."""

    if fixture_mode is not True:
        raise PermissionError("Synthetic fixture mode required")

    model_id = health_report["model_id"]

    health = _verify_health(
        health_report,
        model_id,
    )

    retraining_fingerprint = _verify_report(
        retraining_report,
        "SYNTHETIC_RETRAINING_RECOMMENDATION_COMPLETE",
    )

    if retraining_report["model_id"] != model_id:
        raise ValueError("Retraining model mismatch")

    cutoff = _timestamp(
        retraining_report["as_of"]
    )

    if cutoff < health["current_cutoff"]:
        raise ValueError("Retraining cutoff precedes health report")

    history = retraining_report[
        "health_report_fingerprints"
    ]

    if not isinstance(history, list) or not history:
        raise ValueError("Retraining report lacks health history")

    if history[-1] != health["fingerprint"]:
        raise ValueError("Latest health fingerprint mismatch")

    comparison_fingerprint = None

    if comparison_report is not None:

        comparison_fingerprint = _verify_report(
            comparison_report,
            "SYNTHETIC_MODEL_VERSION_COMPARISON_COMPLETE",
        )

        if comparison_report["champion_id"] != model_id:
            raise ValueError("Comparison champion mismatch")

        if _timestamp(comparison_report["as_of"]) > cutoff:
            raise ValueError("Future comparison report")

        for key, expected_model in (
            ("champion_performance", model_id),
            (
                "alternative_performance",
                comparison_report["alternative_id"],
            ),
        ):

            component = comparison_report[key]

            _verify_report(
                component,
                "SYNTHETIC_ROLLING_PERFORMANCE_COMPLETE",
            )

            if component["model_id"] != expected_model:
                raise ValueError("Comparison component mismatch")

            if (
                _timestamp(component["as_of"])
                != _timestamp(comparison_report["as_of"])
            ):
                raise ValueError("Comparison cutoff mismatch")

    drift = health_report["drift_report"]

    cards = (
        _metric_card(
            "Model health",
            health_report["health_score"],
            health_report["health_status"],
        )
        + _metric_card(
            "Distribution drift",
            drift["overall_status"],
            "Synthetic assessment",
        )
        + _metric_card(
            "Critical periods",
            retraining_report[
                "consecutive_critical_periods"
            ],
            "Retraining persistence",
        )
        + _metric_card(
            "Evidence complete",
            health_report["evidence_complete"],
            "Not independently certified",
        )
    )

    feature_rows = []

    for name, item in sorted(
        drift["feature_results"].items()
    ):

        feature_rows.append((
            name,
            item["status"],
            item["ks_distance"],
            item["reference_valid_count"],
            item["current_valid_count"],
            ", ".join(item["blockers"]),
        ))

    prediction = drift["prediction_result"]

    feature_rows.append((
        "Prediction distribution",
        prediction["status"],
        prediction["ks_distance"],
        prediction["reference_valid_count"],
        prediction["current_valid_count"],
        ", ".join(prediction["blockers"]),
    ))

    drift_section = _section(
        "Feature and prediction drift",
        _table(
            (
                "Distribution",
                "Status",
                "KS distance",
                "Reference samples",
                "Current samples",
                "Blockers",
            ),
            feature_rows,
        ),
    )

    performance_rows = []

    for key, window in sorted(
        health_report[
            "current_performance"
        ]["windows"].items(),
        key=lambda item: int(item[0]),
    ):

        metrics = window["metrics"]

        performance_rows.append((
            key,
            window["status"],
            window["matured_count"],
            window["pending_count"],
            window["outcome_coverage"],
            metrics["accuracy"],
            metrics["precision"],
            metrics["recall"],
            metrics["f1"],
            metrics["roc_auc"],
            metrics["brier_score"],
        ))

    performance_section = _section(
        "Rolling predictive performance",
        _table(
            (
                "Days",
                "Status",
                "Matured",
                "Pending",
                "Coverage",
                "Accuracy",
                "Precision",
                "Recall",
                "F1",
                "ROC-AUC",
                "Brier",
            ),
            performance_rows,
        ),
    )

    deterioration_rows = []

    for key, window in sorted(
        health_report[
            "performance_comparisons"
        ].items(),
        key=lambda item: int(item[0]),
    ):

        for metric, item in sorted(
            window["metrics"].items()
        ):

            deterioration_rows.append((
                key,
                metric,
                item["reference"],
                item["current"],
                item["deterioration"],
                item["status"],
            ))

    deterioration_section = _section(
        "Reference versus current performance",
        _table(
            (
                "Days",
                "Metric",
                "Reference",
                "Current",
                "Deterioration",
                "Status",
            ),
            deterioration_rows,
        ),
    )

    retraining_section = _section(
        "Controlled retraining recommendation",
        _table(
            ("Field", "Value"),
            (
                (
                    "Recommendation",
                    retraining_report["recommendation"],
                ),
                (
                    "Manual review recommended",
                    retraining_report[
                        "manual_review_recommended"
                    ],
                ),
                (
                    "Consecutive critical periods",
                    retraining_report[
                        "consecutive_critical_periods"
                    ],
                ),
                (
                    "Cooldown active",
                    retraining_report["cooldown_active"],
                ),
                (
                    "Latest report stale",
                    retraining_report["latest_report_stale"],
                ),
            ),
        )
        + "<h3>Policy blockers</h3>"
        + _items(retraining_report["blockers"]),
    )

    if comparison_report is None:

        comparison_content = (
            "<p>Comparison evidence not supplied. "
            "No challenger or rollback assessment available.</p>"
        )

    else:

        comparison_content = (
            _table(
                ("Field", "Value"),
                (
                    (
                        "Mode",
                        comparison_report["comparison_mode"],
                    ),
                    (
                        "Alternative model",
                        comparison_report["alternative_id"],
                    ),
                    (
                        "Comparison cutoff",
                        comparison_report["as_of"],
                    ),
                    (
                        "Paired matured predictions",
                        comparison_report["paired_matured_count"],
                    ),
                    (
                        "Recommendation",
                        comparison_report["recommendation"],
                    ),
                    (
                        "Evidence complete",
                        comparison_report["evidence_complete"],
                    ),
                ),
            )
            + "<h3>Metric differences</h3>"
            + _table(
                ("Metric", "Alternative minus champion"),
                sorted(
                    comparison_report[
                        "metric_differences"
                    ].items()
                ),
            )
            + "<h3>Comparison checks</h3>"
            + _table(
                ("Check", "Passed"),
                sorted(
                    comparison_report["checks"].items()
                ),
            )
            + "<h3>Comparison blockers</h3>"
            + _items(comparison_report["blockers"])
        )

    comparison_section = _section(
        "Champion, challenger and rollback review",
        comparison_content,
    )

    authorization_section = _section(
        "Authorization restrictions",
        _table(
            ("Authorization", "Status"),
            (
                (field, "NOT AUTHORIZED / NOT CERTIFIED")
                for field in AUTHORIZATION_FIELDS
            ),
        ),
    )

    limitations = set(
        health_report["limitations"]
        + drift["limitations"]
        + health_report[
            "reference_performance"
        ]["limitations"]
        + health_report[
            "current_performance"
        ]["limitations"]
        + retraining_report["limitations"]
    )

    if comparison_report is not None:

        limitations.update(
            comparison_report["limitations"]
        )

    limitations.update({
        "SYNTHETIC_DASHBOARD_ONLY",
        "NO_LIVE_DATA_CONNECTION",
        "NO_AUTOMATIC_REFRESH",
        "REPORT_HASHES_NOT_AUTHENTICATION",
        "NO_MODEL_EXECUTION",
    })

    limitations = sorted(limitations)

    fingerprints = {
        "health": health["fingerprint"],
        "retraining": retraining_fingerprint,
        "comparison": comparison_fingerprint,
    }

    integrity_section = _section(
        "Evidence fingerprints and limitations",
        _table(
            ("Report", "SHA-256"),
            sorted(fingerprints.items()),
        )
        + _items(limitations),
    )

    html = (
        "<!doctype html>"
        "<html lang='en'><head>"
        "<meta charset='utf-8'>"
        "<meta name='viewport' "
        "content='width=device-width,initial-scale=1'>"
        "<meta http-equiv='Content-Security-Policy' "
        "content=\"default-src 'none'; "
        "style-src 'unsafe-inline'; "
        "base-uri 'none'; form-action 'none'\">"
        "<title>AI Model Monitoring Center</title>"
        "<style>"
        "body{background:#101827;color:#e5edf7;"
        "font:15px system-ui,sans-serif;margin:0}"
        "main{max-width:1400px;margin:auto;padding:28px}"
        "h1{font-size:30px;margin-bottom:8px}"
        "h2{font-size:20px;color:#a9c9f7}"
        "h3{font-size:16px}"
        "section,.metric{background:#192538;"
        "border:1px solid #35455b;border-radius:12px;"
        "padding:18px;margin:16px 0}"
        ".cards{display:grid;"
        "grid-template-columns:repeat(auto-fit,minmax(210px,1fr));"
        "gap:14px}"
        ".label,.detail{color:#a9b8ca}"
        ".value{font-size:25px;font-weight:700;"
        "margin:10px 0;overflow-wrap:anywhere}"
        ".banner{border:1px solid #d6a34a;"
        "background:#342a1b;padding:16px;"
        "border-radius:8px;color:#ffda96}"
        ".table-wrap{overflow-x:auto}"
        "table{width:100%;border-collapse:collapse}"
        "th,td{text-align:left;padding:10px;"
        "border-bottom:1px solid #35455b;"
        "overflow-wrap:anywhere}"
        "th{color:#a9c9f7}"
        "li{margin:6px 0;overflow-wrap:anywhere}"
        "</style></head><body><main>"
        "<h1>AI Model Monitoring Center</h1>"
        "<div class='banner'>"
        "SYNTHETIC RESEARCH ONLY. "
        "Not actual champion performance. "
        "No training, promotion, rollback or trading authorized."
        "</div>"
        f"<p>Model: {_safe(model_id)}</p>"
        f"<p>Health cutoff: {_safe(health_report['current_as_of'])}</p>"
        f"<p>Recommendation cutoff: {_safe(retraining_report['as_of'])}</p>"
        "<div class='cards'>"
        + cards
        + "</div>"
        + drift_section
        + performance_section
        + deterioration_section
        + retraining_section
        + comparison_section
        + authorization_section
        + integrity_section
        + "</main></body></html>"
    )

    result = {
        "status": "SYNTHETIC_MONITORING_DASHBOARD_COMPLETE",
        "schema_version": "1.0",
        "model_id": model_id,
        "as_of": cutoff.isoformat(),
        "health_status": health_report["health_status"],
        "health_score": health_report["health_score"],
        "retraining_recommendation": (
            retraining_report["recommendation"]
        ),
        "comparison_recommendation": (
            comparison_report["recommendation"]
            if comparison_report is not None
            else None
        ),
        "comparison_available": (
            comparison_report is not None
        ),
        "component_fingerprints": fingerprints,
        "html": html,
        "html_sha256": sha256(
            html.encode("utf-8")
        ).hexdigest(),
        "research_only": True,
        "fixture_mode": True,
        "files_written": False,
        "network_requests": False,
        "model_binaries_loaded": False,
        "training_executed": False,
        "registry_modified": False,
        "champion_replaced": False,
        "rollback_executed": False,
        "limitations": limitations,
    }

    result.update({
        field: False
        for field in AUTHORIZATION_FIELDS
    })

    result["report_fingerprint"] = _fingerprint(result)

    return result
