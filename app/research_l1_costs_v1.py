"""Restricted prospective research only. No brokerage input or execution."""
from app import research_clock_evidence as clock
from app.research_fidelity_configuration import verify_fee_configuration

PIN="afc8c36b7c8c56ecfe035b3d638cd6fd28cb1e02129f9179d30f45493afad76d"

DEFER=[
    "empirical_execution_costs_verified",
    "regulatory_fee_schedule_resolved"
]

STOPS=[
    "ECONOMIC_CERTIFICATION",
    "CHAMPION_PROMOTION",
    "OPERATIONAL_PAPER_TRADING",
    "PRODUCTION_AUTOMATION",
    "LIVE_TRADING"
]

def review(*, request, expected_request, assurance_inputs,
           evidence, expected_clock, fixture_mode=False):

    if (fixture_mode is not True
            or request.get("purpose")!="PROSPECTIVE_ECONOMIC_EVALUATION"):
        raise PermissionError("Restricted prospective fixtures only")

    fee=verify_fee_configuration(PIN,fixture_mode=True)

    if (fee["record_fingerprint"]!=PIN
            or any(fee[k] is not False for k in DEFER)):
        raise ValueError("Unexpected cost disposition")

    parent=clock.review(
        request=request,
        expected_request=expected_request,
        assurance_inputs=assurance_inputs,
        evidence=evidence,
        expected_clock=expected_clock,
        fixture_mode=True
    )

    passed=(
        parent["fixture_decision"]=="SYNTHETIC_CHECKS_PASSED"
        and not parent["reasons"]
    )

    out=dict(parent)

    out["clock_report_fingerprint"]=out.pop("report_fingerprint")

    out.update(
        schema="O7_A_L1_COSTS_V1",
        scope="OFFLINE_SYNTHETIC_PROSPECTIVE_ONLY",
        cost_disposition="PROVISIONAL_ONLY" if passed else "BLOCKED",
        deferred_checks=list(DEFER) if passed else [],
        required_before=list(STOPS),
        fee_record=PIN,
        fee_policy=fee["fee_policy"],
        personal_brokerage_records_allowed=False,
        empirical_execution_costs_verified=False,
        regulatory_fee_schedule_resolved=False,
        economic_acceptance=False,
        economic_certification_authorized=False,
        operational_decision="BLOCKED"
    )

    out["report_fingerprint"]=clock.fp(out)

    return out
