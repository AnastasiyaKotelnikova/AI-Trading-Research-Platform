"""Read-only unified research dashboard aggregation.

Synthetic evidence only. No operational execution,
model modification or external connectivity.
"""

from copy import deepcopy
from hashlib import sha256

from app.research_model_monitoring_dashboard import (
    build_monitoring_dashboard,
    AUTHORIZATION_FIELDS as MONITORING_AUTHORIZATION_FIELDS,
    _fingerprint as monitoring_fingerprint,
)

from app.research_paper_dashboard import (
    build_paper_dashboard,
)

from app.research_paper_orders import (
    AUTHORIZATION_FIELDS as PAPER_AUTHORIZATION_FIELDS,
    _fingerprint,
)


SCHEMA_VERSION = "1.0"

AUTHORIZATION_FIELDS = tuple(sorted(
    set(MONITORING_AUTHORIZATION_FIELDS)
    | set(PAPER_AUTHORIZATION_FIELDS)
    | {
        "execution_authorized",
        "production_authorized",
        "paper_trading_authorized",
        "live_trading_authorized",
        "model_training_authorized",
        "champion_promotion_authorized",
    }
))

ACTIVITY_FIELDS = (
    "broker_connected",
    "external_orders_submitted",
    "production_data_accessed",
    "files_written",
    "network_requests",
    "model_binaries_loaded",
    "training_executed",
    "registry_modified",
    "champion_replaced",
    "rollback_executed",
)

SECTION_NAMES = (
    "market_scanner",
    "ai_research",
    "economic_evaluation",
    "portfolio_risk",
    "model_monitoring",
    "paper_simulation",
    "data_quality",
    "model_governance",
)


def _require(condition, message):

    if not condition:
        raise ValueError(message)


def _validate_component(
    report,
    *,
    expected_status,
    fingerprint_function,
    authorization_fields,
):

    _require(
        type(report) is dict,
        "Component report must be a dictionary",
    )

    _require(
        report.get("status") == expected_status,
        "Unexpected component status",
    )

    _require(
        report.get("schema_version") == SCHEMA_VERSION,
        "Unsupported component schema",
    )

    _require(
        report.get("research_only") is True,
        "Component is not research-only",
    )

    _require(
        report.get("fixture_mode") is True,
        "Component is not synthetic",
    )

    for field in authorization_fields:

        _require(
            report.get(field) is False,
            f"Component authorization violation: {field}",
        )

    for field in ACTIVITY_FIELDS:

        if field in report:

            _require(
                report[field] is False,
                f"Component activity violation: {field}",
            )

    payload = deepcopy(report)

    supplied = payload.pop(
        "report_fingerprint",
        None,
    )

    _require(
        type(supplied) is str
        and supplied == fingerprint_function(payload),
        "Component report fingerprint mismatch",
    )

    html = report.get("html")

    _require(
        type(html) is str and bool(html),
        "Missing component HTML",
    )

    _require(
        sha256(
            html.encode("utf-8")
        ).hexdigest() == report.get("html_sha256"),
        "Component HTML fingerprint mismatch",
    )

    return supplied


def _unavailable(reason):

    return {
        "availability": "UNAVAILABLE",
        "evidence_scope": "NONE",
        "operationally_verified": False,
        "reason": reason,
        "source_fingerprint": None,
        "metrics": None,
    }


def _available(
    *,
    report,
    fingerprint,
    metric_names,
):

    metrics = {}

    for name in metric_names:

        _require(
            name in report,
            f"Missing component metric: {name}",
        )

        metrics[name] = deepcopy(report[name])

    return {
        "availability": "AVAILABLE",
        "evidence_scope": "SYNTHETIC_FIXTURE",
        "operationally_verified": False,
        "as_of": report["as_of"],
        "source_status": report["status"],
        "source_fingerprint": fingerprint,
        "source_html_sha256": report["html_sha256"],
        "metrics": metrics,
    }


def build_unified_report(
    *,
    monitoring_inputs=None,
    paper_gateway_response=None,
    fixture_mode=False,
):

    if fixture_mode is not True:

        raise PermissionError(
            "Explicit synthetic fixture mode required"
        )

    sections = {
        name: _unavailable(
            "Validated report input not connected"
        )
        for name in SECTION_NAMES
    }

    component_reports = {}

    if monitoring_inputs is not None:

        _require(
            type(monitoring_inputs) is dict,
            "Monitoring inputs must be a dictionary",
        )

        required = {
            "health_report",
            "retraining_report",
        }

        allowed = required | {
            "comparison_report",
        }

        _require(
            required <= set(monitoring_inputs)
            <= allowed,
            "Invalid monitoring input schema",
        )

        report = build_monitoring_dashboard(
            **deepcopy(monitoring_inputs),
            fixture_mode=True,
        )

        fingerprint = _validate_component(
            report,
            expected_status=(
                "SYNTHETIC_MONITORING_DASHBOARD_COMPLETE"
            ),
            fingerprint_function=monitoring_fingerprint,
            authorization_fields=(
                MONITORING_AUTHORIZATION_FIELDS
            ),
        )

        sections["model_monitoring"] = _available(
            report=report,
            fingerprint=fingerprint,
            metric_names=(
                "model_id",
                "health_status",
                "health_score",
                "retraining_recommendation",
                "comparison_recommendation",
                "comparison_available",
            ),
        )

        component_reports["model_monitoring"] = (
            deepcopy(report)
        )

    if paper_gateway_response is not None:

        _require(
            type(paper_gateway_response) is dict,
            "Paper gateway response must be a dictionary",
        )

        report = build_paper_dashboard(
            gateway_response=deepcopy(
                paper_gateway_response
            ),
            fixture_mode=True,
        )

        fingerprint = _validate_component(
            report,
            expected_status=(
                "SYNTHETIC_PAPER_DASHBOARD_COMPLETE"
            ),
            fingerprint_function=_fingerprint,
            authorization_fields=(
                PAPER_AUTHORIZATION_FIELDS
            ),
        )

        sections["paper_simulation"] = _available(
            report=report,
            fingerprint=fingerprint,
            metric_names=(
                "cash",
                "equity",
                "available_cash",
                "reserved_cash",
                "realized_pnl",
                "unrealized_pnl",
                "pending_order_count",
                "open_position_count",
            ),
        )

        component_reports["paper_simulation"] = (
            deepcopy(report)
        )

    available = [
        name
        for name in SECTION_NAMES
        if sections[name]["availability"]
        == "AVAILABLE"
    ]

    unavailable = [
        name
        for name in SECTION_NAMES
        if name not in available
    ]

    result = {
        "status": "SYNTHETIC_UNIFIED_REPORT_COMPLETE",
        "schema_version": SCHEMA_VERSION,
        "research_only": True,
        "fixture_mode": True,
        "evidence_scope": "SYNTHETIC_FIXTURE",
        "operationally_ready": False,
        "economic_acceptance_established": False,
        "sections": sections,
        "section_count": len(SECTION_NAMES),
        "available_sections": available,
        "unavailable_sections": unavailable,
        "available_section_count": len(available),
        "unavailable_section_count": len(unavailable),
        "component_reports": component_reports,
        "component_fingerprints": {
            name: sections[name]["source_fingerprint"]
            for name in available
        },
        "limitations": [
            "SYNTHETIC_EVIDENCE_ONLY",
            "NO_CURRENT_MARKET_RECOMMENDATIONS",
            "NO_OPERATIONAL_DATA_CERTIFICATION",
            "NO_CROSS_COMPONENT_TIME_SYNCHRONIZATION",
            "NO_EXTERNAL_BROKER_INTEGRATION",
            "UNCONNECTED_SECTIONS_EXPLICITLY_UNAVAILABLE",
            "NO_ECONOMIC_CERTIFICATION",
            "NO_MODEL_MODIFICATION",
            "NO_FILES_WRITTEN_BY_AGGREGATOR",
        ],
    }

    for field in AUTHORIZATION_FIELDS:
        result[field] = False

    for field in ACTIVITY_FIELDS:
        result[field] = False

    result["report_fingerprint"] = (
        _fingerprint(result)
    )

    return result


# Optional portfolio risk dashboard connection.
# Preserve the accepted default aggregation contract.

from app.research_unified_portfolio_dashboard import (
    build_portfolio_risk_section,
)

_build_unified_report_base = build_unified_report


def build_unified_report(
    *,
    monitoring_inputs=None,
    paper_gateway_response=None,
    include_portfolio_risk=False,
    fixture_mode=False,
):

    if type(include_portfolio_risk) is not bool:

        raise TypeError(
            "Portfolio integration flag must be Boolean"
        )

    report = _build_unified_report_base(
        monitoring_inputs=monitoring_inputs,
        paper_gateway_response=paper_gateway_response,
        fixture_mode=fixture_mode,
    )

    if (
        not include_portfolio_risk
        or paper_gateway_response is None
    ):

        return report

    risk = build_portfolio_risk_section(
        gateway_response=paper_gateway_response,
        fixture_mode=True,
    )

    payload = dict(risk)

    fingerprint = payload.pop(
        "report_fingerprint"
    )

    if fingerprint != _fingerprint(payload):

        raise ValueError(
            "Portfolio risk fingerprint mismatch"
        )

    if (
        risk["research_only"] is not True
        or risk["fixture_mode"] is not True
        or risk["operationally_verified"] is not False
        or risk["reconciled"] is not True
    ):

        raise ValueError(
            "Invalid portfolio risk evidence"
        )

    for field in (
        "broker_connected",
        "external_orders_submitted",
        "production_data_accessed",
    ):

        if risk.get(field) is not False:

            raise ValueError(
                f"Portfolio activity violation: {field}"
            )

    paper = report["sections"]["paper_simulation"]

    if paper["availability"] != "AVAILABLE":

        raise ValueError(
            "Portfolio risk requires validated paper evidence"
        )

    metrics = {
        key: risk[key]
        for key in (
            "equity",
            "cash",
            "available_cash",
            "reserved_cash",
            "market_exposure",
            "market_exposure_pct",
            "available_cash_pct",
            "open_position_count",
            "reservation_count",
            "reconciled",
            "capital_protection_integrated",
        )
    }

    metrics["risk_scope"] = (
        "Capital exposure, not modeled stop-loss risk"
    )

    section = dict(paper)

    section.update({
        "availability": "AVAILABLE",
        "evidence_scope": "SYNTHETIC_FIXTURE",
        "operationally_verified": False,
        "as_of": risk["as_of"],
        "metrics": metrics,
        "source_fingerprint": fingerprint,
        "source_html_sha256": None,
        "limitations": list(risk["limitations"]),
    })

    if "reason" in section:

        section["reason"] = (
            "Validated synthetic capital reconciliation"
        )

    report["sections"]["portfolio_risk"] = section

    available = [
        name
        for name in SECTION_NAMES
        if report["sections"][name]["availability"]
        == "AVAILABLE"
    ]

    report["available_sections"] = available

    report["available_section_count"] = len(
        available
    )

    if "unavailable_sections" in report:

        report["unavailable_sections"] = [
            name
            for name in SECTION_NAMES
            if name not in available
        ]

    if "unavailable_section_count" in report:

        report["unavailable_section_count"] = (
            len(SECTION_NAMES) - len(available)
        )

    report["component_fingerprints"][
        "portfolio_risk"
    ] = fingerprint

    report.pop("report_fingerprint")

    report["report_fingerprint"] = (
        _fingerprint(report)
    )

    return report


# Economic evaluation and governance dashboard connections.

from copy import deepcopy as _dashboard_copy

from app.research_prospective_evaluation_report import (
    run_prospective_evaluation_report,
)

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS as ECONOMIC_AUTHORIZATION_FIELDS,
)

from app.research_governance_workflow import (
    assess_governance,
    AUTHORIZATION_FIELDS as GOVERNANCE_AUTHORIZATION_FIELDS,
)

_build_unified_report_portfolio = build_unified_report


def _closed_component(report, fields):

    if type(report) is not dict:
        raise ValueError("Invalid component report")

    for field in fields:

        if report.get(field) is not False:
            raise ValueError(
                f"Component authorization violation: {field}"
            )


def _dashboard_scalar_metrics(values):

    result = {}

    for key, value in values.items():

        if value is None or type(value) in (
            str, int, float, bool
        ):

            result[key] = value

    return result


def validate_sample(config,histories,day,decision):
    import math, datetime as dt
    check = _require

    schedule=config["verified_synthetic_calendar"]["schedule"][:50]
    dates=[r["session"] for r in schedule]

    check(
        len(dates)==50
        and dates==sorted(set(dates))
        and day==dates[-1],
        "Calendar mismatch"
    )

    check(
        set(histories)=={"SIM"+x for x in "ABCDEF"},
        "Symbol mismatch"
    )

    def stamp(value):
        value=dt.datetime.fromisoformat(
            value.replace("Z","+00:00")
        )
        check(
            value.utcoffset() is not None,
            "Missing timezone"
        )
        return value

    cutoff=stamp(decision)

    check(
        cutoff==stamp(schedule[-1]["closes_at"])
        +dt.timedelta(hours=1),
        "Decision time mismatch"
    )

    for symbol,rows in histories.items():

        check(
            [r["session"] for r in rows]==dates,
            "Session mismatch "+symbol
        )

        for r,slot in zip(rows,schedule):

            check(
                stamp(slot["closes_at"])
                <=stamp(r["available_at"])
                <=cutoff,
                "Availability mismatch"
            )

            for key in ("raw_close","adjusted_close"):
                x=r[key]

                check(
                    type(x) in (int,float)
                    and math.isfinite(x)
                    and x>0,
                    "Invalid price"
                )

            check(
                type(r["volume"]) is int
                and r["volume"]>0,
                "Invalid volume"
            )

    return sum(map(len,histories.values()))

def _desk_ai_case(report):
    from app.research_model_version_comparison import compare_model_versions

    rows = []

    for model, values in (
        ("DEMO_BASE", [.9,.9,.49,.49,.51,.51,.1,.1]),
        ("DEMO_ALT", [.99,.98,.97,.01,.49,.48,.47,.005]),
    ):
        for i, p in enumerate(values):
            rows.append(dict(
                prediction_id=f"PAIR-{i}",
                model_id=model,
                predicted_at="2027-03-20T12:00:00Z",
                outcome_available_at="2027-03-21T12:00:00Z",
                probability=p,
                outcome=int(i<4),
            ))

    result = compare_model_versions(
        records=rows,
        champion_id="DEMO_BASE",
        alternative_id="DEMO_ALT",
        as_of="2027-04-01T12:00:00Z",
        window_days=30,
        minimum_samples=8,
        minimum_class_samples=4,
        fixture_mode=True,
    )

    _require(
        result["fixture_mode"] is True
        and result["research_only"] is True
        and result["evidence_complete"] is True
        and result["paired_matured_count"] == 8,
        "Incomplete paired fixture"
    )

    for field in (
        "training_executed",
        "model_binaries_loaded",
        "champion_replaced",
        "rollback_executed",
        "registry_modified",
        "statistical_superiority_established",
    ):
        _require(
            result[field] is False,
            "Invalid comparison flag "+field
        )

    _require(
        all(
            v is False
            for k,v in result.items()
            if k.endswith("_authorized")
        ),
        "Unexpected authorization"
    )

    metrics = {
        "scope":"Synthetic comparison only. No stock predictions.",
        "paired_outcomes":result["paired_matured_count"]
    }

    for label, name in (
        ("baseline","champion"),
        ("challenger","alternative")
    ):
        m = result[
            name+"_performance"
        ]["windows"]["30"]["metrics"]

        metrics[label+"_accuracy"] = f'{m["accuracy"]:.1%}'
        metrics[label+"_roc_auc"] = f'{m["roc_auc"]:.4f}'
        metrics[label+"_brier_score"] = f'{m["brier_score"]:.4f}'

    metrics["decision"] = result["recommendation"]

    metrics["failed_checks"] = (
        ", ".join(result["blockers"]) or "None"
    )

    metrics["interpretation"] = (
        "Lower Brier scores mean smaller probability errors."
    )

    _attach_dashboard_component(
        report,
        "ai_research",
        result,
        metrics,
        ["SYNTHETIC_ONLY","NO_MODEL_PROMOTION"],
    )


def _attach_dashboard_component(
    report,
    name,
    source,
    metrics,
    limitations,
):

    fingerprint = _fingerprint(source)

    section = dict(
        report["sections"][name]
    )

    section.update({
        "availability": "AVAILABLE",
        "evidence_scope": "SYNTHETIC_FIXTURE",
        "operationally_verified": False,
        "as_of": source.get("as_of"),
        "metrics": metrics,
        "source_fingerprint": fingerprint,
        "source_html_sha256": None,
        "limitations": list(limitations),
    })

    if "reason" in section:

        section["reason"] = (
            "Read-only synthetic component assessment"
        )

    report["sections"][name] = section

    report["component_fingerprints"][name] = (
        fingerprint
    )


def build_unified_report(
    *,
    monitoring_inputs=None,
    paper_gateway_response=None,
    include_portfolio_risk=False,
    economic_inputs=None,
    governance_inputs=None,
    desk_sample=None,
    desk_economics=None,
    ai_case=None,
    fixture_mode=False,
):

    report = _build_unified_report_portfolio(
        monitoring_inputs=monitoring_inputs,
        paper_gateway_response=paper_gateway_response,
        include_portfolio_risk=include_portfolio_risk,
        fixture_mode=fixture_mode,
    )

    if desk_sample is not None:
        if fixture_mode is not True or type(desk_sample) is not dict or set(desk_sample)-{"scanner"} != {"schedule","histories","day","decision"}:
            raise ValueError("Invalid synthetic sample")

        sample = _dashboard_copy(desk_sample)
        submitted = sample.pop("scanner", None)
        histories = sample["histories"]

        count = validate_sample(
            {"verified_synthetic_calendar": {"schedule": sample["schedule"]}},
            histories,
            sample["day"],
            sample["decision"],
        )

        _attach_dashboard_component(
            report,
            "data_quality",
            dict(sample, as_of=sample["decision"]),
            {
                "scope": "Scanner Desk synthetic rows only",
                "validated_rows": count,
                "symbols": len(histories),
                "sessions_per_symbol": len(histories["SIMA"]),
                "market_data_certified": False,
            },
            [
                "SYNTHETIC_ONLY",
                "NO_MARKET_DATA_CERTIFICATION",
            ],
        )

        if "scanner" in desk_sample:

            from app.research_prospective_signals import (
                generate_prospective_signals,
                PRICE_BASIS,
                LIQUIDITY_BASIS,
            )

            day, cutoff = sample["day"], sample["decision"]

            result = generate_prospective_signals(
                histories=histories,
                signal_session=day,
                decision_at=cutoff,
                universe=dict(
                    as_of=day,
                    available_at=cutoff,
                    symbols=sorted(histories),
                ),
                price_basis=PRICE_BASIS,
                liquidity_basis=LIQUIDITY_BASIS,
                fixture_mode=True,
            )

            if (
                type(submitted) is not dict
                or _fingerprint(submitted) != _fingerprint(result)
            ):
                raise ValueError("Scanner replay mismatch")

            _require(
                result["fixture_mode"] is True
                and result["research_only"] is True
                and result["status"] == "SYNTHETIC_SIGNALS_GENERATED"
                and result["execution_authorized"] is False
                and all(
                    v is False
                    for v in result["authorization_gates"].values()
                )
                and all(
                    v is False
                    for k,v in result.items()
                    if k.endswith("_authorized")
                ),
                "Invalid scanner boundary",
            )

            picks = [
                row["symbol"]
                for row in result["candidates"]
            ]

            metrics = {
                "scope": "Synthetic ranking only",
                "session": day,
                "ranked_symbols": ", ".join(picks) or "None",
                "excluded_count": result["excluded_count"],
            }

            for row in result["assessments"]:
                if row["symbol"] not in picks:
                    metrics[
                        "excluded_"+row["symbol"]
                    ] = row["reason"]

            _attach_dashboard_component(
                report,
                "market_scanner",
                dict(result, as_of=cutoff),
                metrics,
                [
                    "SYNTHETIC_ONLY",
                    "NO_TRADING_AUTHORIZATION",
                ],
            )

    if ai_case is not None:
        if (
            fixture_mode is not True
            or type(ai_case) is not str
            or ai_case != "BRIER_DEMO_V1"
        ):
            raise ValueError("Unknown synthetic AI case")

        _desk_ai_case(report)

    if economic_inputs is None and governance_inputs is None and desk_sample is None and ai_case is None and desk_economics is None:
        return report

    if desk_economics is not None:

        from app.research_prospective_protocol import (
            protocol_fingerprint
        )

        if (
            fixture_mode is not True
            or economic_inputs is not None
            or type(desk_economics) is not dict
        ):
            raise ValueError(
                "Invalid frozen economic inputs"
            )

        source = _dashboard_copy(desk_economics)
        payload = dict(source)

        saved = payload.pop(
            "report_fingerprint", None
        )

        if (
            saved != 'a1a6f9a02be22d3865f0865d436715121afe1b97a17154536c5f600242e46bed'
            or protocol_fingerprint(payload) != saved
        ):
            raise ValueError(
                "Frozen economic report mismatch"
            )

        if (
            source["synthetic_backtest_executed"] is not True
            or source["uncertainty"]["status"]
            != "NOT_ESTABLISHED"
        ):
            raise ValueError(
                "Unexpected economic scope"
            )

    if economic_inputs is not None:

        required = {
            "path",
            "expected_snapshot_fingerprint",
            "expected_head_fingerprint",
            "candidate_sectors",
        }

        if (
            type(economic_inputs) is not dict
            or set(economic_inputs) != required
        ):

            raise ValueError(
                "Invalid economic evaluation inputs"
            )

        source = run_prospective_evaluation_report(
            **_dashboard_copy(economic_inputs),
            fixture_mode=True,
        )

    if economic_inputs is not None or desk_economics is not None:
        _closed_component(
            source,
            ECONOMIC_AUTHORIZATION_FIELDS,
        )

        if (
            source["status"]
            != "SYNTHETIC_EVALUATION_REPORT_COMPLETE"
            or source["research_only"] is not True
            or source["fixture_mode"] is not True
            or source["economic_decision"] != "NOT_EVALUABLE"
        ):

            raise ValueError(
                "Invalid economic evaluation boundary"
            )

        for field in (
            "historical_backtest_executed",
            "external_data_acquired",
            "evaluation_complete",
            "operationally_ready",
            "execution_authorized",
        ):

            if source.get(field) is not False:

                raise ValueError(
                    f"Economic activity violation: {field}"
                )

        gates = source["authorization_gates"]

        if (
            type(gates) is not dict
            or not gates
            or any(value is not False for value in gates.values())
        ):

            raise ValueError(
                "Economic authorization gates are not closed"
            )

        metrics = _dashboard_scalar_metrics(
            source["normalized_economic_metrics"]
        )

        metrics.update({
            "economic_decision":
                source["economic_decision"],
            "evaluation_complete":
                source["evaluation_complete"],
            "synthetic_backtest_executed":
                source["synthetic_backtest_executed"],
            "uncertainty_status":
                source["uncertainty"]["status"],
            "operational_blockers":
                str(source["operational_blockers"]),
        })

        for name, values in source["benchmarks"].items():

            if type(values) is dict:

                for key, value in (
                    _dashboard_scalar_metrics(values).items()
                ):

                    metrics[f"benchmark_{name}_{key}"] = value

        for key, value in (
            _dashboard_scalar_metrics(
                source["coverage"]
            ).items()
        ):

            metrics[f"coverage_{key}"] = value

        _attach_dashboard_component(
            report,
            "economic_evaluation",
            source,
            metrics,
            source["limitations"],
        )

    if governance_inputs is not None:

        required = {
            "registry_bytes",
            "champion_bytes",
            "disposition_bytes",
            "expected_hashes",
        }

        allowed = required | {"recommendation"}

        if (
            type(governance_inputs) is not dict
            or not required.issubset(governance_inputs)
            or not set(governance_inputs).issubset(allowed)
            or type(governance_inputs["expected_hashes"])
            is not dict
        ):

            raise ValueError(
                "Invalid governance fixture inputs"
            )

        source = assess_governance(
            **_dashboard_copy(governance_inputs)
        )

        _closed_component(
            source,
            GOVERNANCE_AUTHORIZATION_FIELDS,
        )

        if (
            source["fixture_mode"] is not True
            or source["production_champion_revalidated"]
            is not False
        ):

            raise ValueError(
                "Invalid governance evidence boundary"
            )

        metrics = {
            key: source[key]
            for key in (
                "status",
                "registered_champion",
                "champion_identity_verified",
                "production_champion_revalidated",
                "registry_record_count",
                "unique_model_count",
                "research_experiment_closed",
                "recommendation_status",
            )
        }

        metrics["blockers"] = str(
            source["blockers"]
        )

        metrics["source_fingerprints"] = str(
            source["fingerprints"]
        )

        _attach_dashboard_component(
            report,
            "model_governance",
            source,
            metrics,
            [
                "SYNTHETIC_GOVERNANCE_FIXTURE",
                "NO_PRODUCTION_CHAMPION_REVALIDATION",
                "NO_MODEL_PROMOTION",
                "NO_OPERATIONAL_CERTIFICATION",
            ],
        )

    available = [
        name for name in SECTION_NAMES
        if report["sections"][name]["availability"]
        == "AVAILABLE"
    ]

    report["available_sections"] = available
    report["available_section_count"] = len(available)

    if "unavailable_sections" in report:

        report["unavailable_sections"] = [
            name for name in SECTION_NAMES
            if name not in available
        ]

    if "unavailable_section_count" in report:

        report["unavailable_section_count"] = (
            len(SECTION_NAMES) - len(available)
        )

    report.pop("report_fingerprint")

    report["report_fingerprint"] = (
        _fingerprint(report)
    )

    return report


# Archived scanner, AI research and data-quality evidence.

from app.research_dashboard_archives import (
    ARCHIVE_SECTIONS,
    read_archives,
)

_build_unified_report_research = build_unified_report


def build_unified_report(
    *,
    monitoring_inputs=None,
    paper_gateway_response=None,
    include_portfolio_risk=False,
    economic_inputs=None,
    governance_inputs=None,
    desk_sample=None,
    desk_economics=None,
    ai_case=None,
    archive_project_root=None,
    fixture_mode=False,
):

    if (desk_sample is not None or ai_case is not None or desk_economics is not None) and archive_project_root is not None:
        raise ValueError("Cannot mix fixtures and archives")

    report = _build_unified_report_research(
        desk_sample=desk_sample,
        desk_economics=desk_economics,
        ai_case=ai_case,
        monitoring_inputs=monitoring_inputs,
        paper_gateway_response=paper_gateway_response,
        include_portfolio_risk=include_portfolio_risk,
        economic_inputs=economic_inputs,
        governance_inputs=governance_inputs,
        fixture_mode=fixture_mode,
    )

    if archive_project_root is None:

        return report

    archives = read_archives(archive_project_root)

    for name in ARCHIVE_SECTIONS:

        if name not in archives:
            continue

        source = archives[name]

        fingerprint = _fingerprint(source)

        section = dict(report["sections"][name])

        section.update({
            "availability": "AVAILABLE",
            "evidence_scope": "ARCHIVED_UNCERTIFIED",
            "operationally_verified": False,
            "as_of": None,
            "source_status": "ARCHIVED_UNCERTIFIED",
            "source_fingerprint": fingerprint,
            "source_html_sha256": None,
            "metrics": source,
            "limitations": [
                "ARCHIVED_ARTIFACT_ONLY",
                "MARKET_TIMESTAMP_NOT_VERIFIED",
                "FRESHNESS_NOT_VERIFIED",
                "NO_DATA_QUALITY_CERTIFICATION",
                "NO_TRADING_AUTHORIZATION",
            ],
        })

        if "reason" in section:

            section["reason"] = (
                "Archived evidence; not a current signal"
            )

        report["sections"][name] = section

        report["component_fingerprints"][name] = (
            fingerprint
        )

    available = [
        name for name in SECTION_NAMES
        if report["sections"][name]["availability"]
        == "AVAILABLE"
    ]

    report["available_sections"] = available

    report["available_section_count"] = len(available)

    report["unavailable_sections"] = [
        name for name in SECTION_NAMES
        if name not in available
    ]

    report["unavailable_section_count"] = (
        len(SECTION_NAMES) - len(available)
    )

    if archives:

        report["evidence_scope"] = (
            "SYNTHETIC_AND_ARCHIVED_UNCERTIFIED"
        )

        report["production_data_accessed"] = True

        report["limitations"] = list(
            report["limitations"]
        ) + [
            "ARCHIVED_CSV_READ_ONLY",
            "ARCHIVED_EVIDENCE_NOT_CURRENT",
        ]

    report.pop("report_fingerprint")

    report["report_fingerprint"] = (
        _fingerprint(report)
    )

    return report
