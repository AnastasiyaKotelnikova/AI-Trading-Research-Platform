"""O11 offline readiness review; never an execution or authorization interface."""
from app.research_o10_offline import digest, restore_fixture

REQUIREMENTS = {
    "O11-A": ("owner_capital_policy", "independent_risk_enforcement", "financial_calculation_audit"),
    "O11-B": ("broker_permissions", "protected_execution_path", "broker_reconciliation", "legal_requirements"),
    "O11-C": ("independent_shutdown", "storage_failure_recovery", "immutable_audit_history"),
    "O11-D": ("o7_economic_acceptance", "o8_model_eligibility", "o9_paper_acceptance", "o10_operational_acceptance", "independent_software_security_audit"),
    "O11-E": ("separate_owner_authorization",),
}


def review_readiness(*, recovery, expected_recovery, declarations, expected_declarations, fixture_mode=False):
    """Replay O10 evidence; declarations are hypothetical, never verified operational facts."""
    if fixture_mode is not True:
        raise PermissionError("Synthetic fixtures only")
    if type(recovery) is not dict or set(recovery) != {"archive", "expected_head", "days", "expected_schedule"}:
        raise ValueError("Invalid recovery inputs")
    if type(declarations) is not dict or set(declarations) != {"scope", "recovery_head", "checks"}:
        raise ValueError("Invalid declaration inventory")
    if declarations["scope"] != "SYNTHETIC_ONLY" or digest(declarations) != expected_declarations:
        raise ValueError("Declaration mismatch")
    checks = declarations["checks"]
    required = {key for keys in REQUIREMENTS.values() for key in keys}
    if type(checks) is not dict or set(checks) != required or any(type(v) is not bool for v in checks.values()):
        raise ValueError("Invalid readiness checks")
    history = restore_fixture(**recovery, fixture_mode=True)
    if digest(history) != expected_recovery or declarations["recovery_head"] != history["head"]:
        raise ValueError("Recovery binding mismatch")
    if history["operational_authorization"] is not False or history["unattended_authorized"] is not False:
        raise PermissionError("Open parent authority")
    alerts = []
    for record in history["records"]:
        report = record["report"]
        if report["operational_decision"] != "BLOCKED" or report["operational_authorization"] is not False or any(v is not False for k,v in report.items() if k.endswith("_authorized")):
            raise PermissionError("Open parent authority")
        if report["status"] != "FIXTURE_COMPLETE":
            alerts.append(report["session"])
    segments = {segment: {"synthetic_missing": [k for k in keys if not checks[k]], "operational_unverified": list(keys)} for segment, keys in REQUIREMENTS.items()}
    result = dict(schema="O11_OFFLINE_V1", recovery=expected_recovery, declarations=expected_declarations,
                  segments=segments, alert_sessions=alerts,
                  fixture_status="REVIEW_REQUIRED" if alerts or not all(checks.values()) else "SYNTHETIC_COMPLETE",
                  operational_decision="BLOCKED", operational_authorization=False,
                  live_trading_authorized=False, paper_trading_authorized=False,
                  independent_audit_verified=False, economic_acceptance=False,
                  observation_clock_started=False)
    result["report_fingerprint"] = digest(result)
    return result
