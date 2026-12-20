"""O9 synthetic review. No account selection, transport or launch interface."""
from decimal import Decimal

from app.research_paper_gateway import MODE, closed_policy, validate_policy, validate_recovery
from app.research_paper_orders import _fingerprint
from app.research_paper_dashboard import build_paper_dashboard


def offline_profile(*, fixture_mode=False):
    if fixture_mode is not True:
        raise PermissionError("Synthetic fixtures only")
    return dict(mode=MODE, authorization_policy=closed_policy(), account="FIXTURE_ONLY",
                broker=None, credentials_allowed=False, network_allowed=False,
                paper_launch_allowed=False, live_launch_allowed=False)


def review_offline_snapshot(*, profile, expected_policy, expected_head,
                            response, fixture_mode=False):
    """Compare a recovery response to separately retained synthetic anchors."""
    expected = offline_profile(fixture_mode=fixture_mode)
    if type(profile) is not dict or _fingerprint(profile) != _fingerprint(expected):
        raise PermissionError("Invalid offline profile")
    validate_policy(profile["authorization_policy"])
    if type(response) is not dict or response.get("operation") != "recover":
        raise ValueError("Recovery required")
    recovery = response["result"]
    validate_recovery(recovery)
    state = recovery["snapshot"]
    safety = state["safety"]
    if (type(expected_head) is not str or type(expected_policy) is not str
            or expected_head != recovery["journal_head"]
            or expected_policy != safety["policy_fingerprint"]):
        raise ValueError("Recovery anchor mismatch")
    cap = safety["max_exposure_amount"]
    if type(cap) is not str or not Decimal(cap).is_finite() or Decimal(cap) <= 0:
        raise ValueError("Bounded fixture required")
    # The dashboard rechecks the gateway envelope and independently reconciles.
    board = build_paper_dashboard(gateway_response=response, fixture_mode=True)
    halted = safety["new_exposure_blocked"]
    if type(halted) is not bool or safety["halt_persistence_failed"] is not False:
        raise ValueError("Invalid safety state")
    result = dict(status="HALTED" if halted else "SYNTHETIC_RECONCILED",
                  halt_reason=safety["block_reason"], capital_cap=cap,
                  policy=expected_policy, journal_head=expected_head,
                  command_count=recovery["command_count"], profile=_fingerprint(profile),
                  dashboard=board["report_fingerprint"],
                  metrics={k: board[k] for k in ("as_of", "cash", "equity",
                      "available_cash", "reserved_cash", "realized_pnl",
                      "unrealized_pnl", "pending_order_count", "open_position_count")},
                  operational_decision="BLOCKED", operational_authorization=False,
                  independent_risk_verified=False, broker_connected=False,
                  credentials_accessed=False, live_trading_authorized=False,
                  paper_trading_authorized=False, immutable_audit_verified=False,
                  observation_clock_started=False, economic_acceptance=False,
                  blockers=["O7_O8_OUTSTANDING", "NO_BROKER_QUALIFICATION",
                            "NO_INDEPENDENT_POLICY_OR_AUDIT_ANCHOR",
                            "NO_OPERATIONAL_SAFETY_ACCEPTANCE", "NO_LAUNCH_AUTHORITY"])
    result["report_fingerprint"] = _fingerprint(result)
    return result
