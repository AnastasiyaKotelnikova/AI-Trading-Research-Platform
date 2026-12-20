'''O8-D V3 sequential evaluation adapter. Synthetic only.'''

from app.research_champion_policy import review_policy

from app.research_champion_policy_v2 import (
    _records, _static_binding
)

from app.research_champion_checkpoint_v2 import (
    validate_checkpoint
)

from app.research_champion_statistics_v3 import (
    adjusted_statistics_v3, POLICY_V3, POLICY_V2,
    CHECKPOINTS, fp, _require
)


def _decision(policy, parent_policy, bundle, report, final):
    inherited = parent_policy["inherited_policy"]

    decision = report["fixture_decision"]
    reasons = report["reasons"]

    if decision == "REJECT" and any(
        r in ("DRAWDOWN", "TURNOVER") for r in reasons
    ):
        return "REJECT", reasons, None

    if decision == "INSUFFICIENT_EVIDENCE":
        critical = any(
            r in ("MISSING_SCORES", "MISSING_VALUATIONS")
            for r in reasons
        )

        if "MISSING_LABELS" in reasons:
            critical |= any(
                r["close"] is None
                for r in bundle["outcomes"]["closes"]
            )

        _require(
            not critical,
            "Missing critical evidence"
        )

        return (
            "INCONCLUSIVE" if final else "CONTINUE",
            reasons,
            None
        )

    differences = [
        row["champion"]["net_fraction"]
        - row["baseline"]["net_fraction"]
        for row in _records(bundle)
    ]

    statistics = adjusted_statistics_v3(
        policy=policy,
        parent_policy=parent_policy,
        differences=differences,
        expected_differences=fp(differences),
        fixture_mode=True
    )

    interval = statistics["primary"]

    unresolved = "INCONCLUSIVE" if final else "CONTINUE"

    if interval["status"] != "SYNTHETIC_ONLY":
        return (
            unresolved,
            ["INSUFFICIENT_STATISTICAL_EVIDENCE"],
            statistics
        )

    lo = round(interval["lower"], 15)
    hi = round(interval["upper"], 15)

    _require(lo <= hi, "Invalid bounds")

    if lo == hi:
        return (
            unresolved,
            ["DEGENERATE_ROUNDED_INTERVAL"],
            statistics
        )

    margin = inherited["margin_bps_per_session"]/10000

    if lo > margin:
        return (
            "ACCEPT",
            ["ADJUSTED_LOWER_ABOVE_MARGIN"],
            statistics
        )

    if hi <= margin:
        return (
            "REJECT",
            ["ADJUSTED_UPPER_AT_OR_BELOW_MARGIN"],
            statistics
        )

    return (
        unresolved,
        ["ADJUSTED_INTERVAL_SPANS_MARGIN"],
        statistics
    )


def review_policy_v3(
    *, policy, parent_policy, schedule,
    expected_schedule, bundles, expected_bundles,
    fixture_mode=False
):
    _require(fixture_mode is True, "Synthetic fixtures only")

    history = []
    controller_history = []
    statistics = None

    try:
        _require(
            fp(policy) == POLICY_V3
            and fp(parent_policy) == POLICY_V2,
            "Policy lineage mismatch"
        )

        _require(
            fp(schedule) == expected_schedule,
            "Schedule anchor mismatch"
        )

        _require(
            type(bundles) is list
            and 1 <= len(bundles) <= len(CHECKPOINTS),
            "Invalid checkpoint sequence"
        )

        _require(
            fp(bundles) == expected_bundles,
            "Bundle sequence anchor mismatch"
        )

        static = _static_binding(bundles[0], schedule)
        previous_closes = {}

        for bundle in bundles:
            _require(
                _static_binding(bundle, schedule) == static,
                "Frozen conventions changed"
            )

            closes = {}

            for row in bundle["outcomes"]["closes"]:
                key = row["session"], row["security_id"]

                _require(
                    key not in closes,
                    "Duplicate outcomes"
                )

                closes[key] = fp(row)

            _require(
                all(
                    closes.get(k) == v
                    for k, v in previous_closes.items()
                ),
                "Previous outcome evidence changed"
            )

            parent_report = review_policy(
                policy=parent_policy["inherited_policy"],
                bundle=bundle,
                expected_bundle=fp(bundle),
                fixture_mode=True
            )

            _require(
                parent_report["fixture_decision"] != "BLOCKED",
                "Parent evidence validation failed"
            )

            records = _records(bundle)

            # Reuse the unchanged V2 checkpoint contract.
            checkpoint = validate_checkpoint(
                policy=parent_policy,
                schedule=schedule,
                expected_schedule=expected_schedule,
                history=controller_history,
                expected_history=fp(controller_history),
                records=records,
                fixture_mode=True
            )

            decision, reasons, statistics = _decision(
                policy,
                parent_policy,
                bundle,
                parent_report,
                checkpoint["final_checkpoint"]
            )

            # Internal V2-shaped controller record.
            # Decisions originate exclusively from V3.
            internal = {
                "policy": POLICY_V2,
                "schedule": expected_schedule,
                "checkpoint": checkpoint["checkpoint"],
                "evidence": fp(records),
                "previous": checkpoint["previous"],
                "decision": decision
            }

            internal["report_fingerprint"] = fp(internal)
            controller_history.append(internal)

            # Public V3 history independently binds the actual
            # statistical method, parent report and full bundle.
            entry = {
                "policy": POLICY_V3,
                "parent_controller": internal["report_fingerprint"],
                "schedule": expected_schedule,
                "checkpoint": checkpoint["checkpoint"],
                "evidence": fp(records),
                "bundle": fp(bundle),
                "previous": (
                    history[-1]["report_fingerprint"]
                    if history else None
                ),
                "decision": decision,
                "reasons": reasons,
                "parent_report": parent_report["report_fingerprint"],
                "statistics": (
                    statistics["report_fingerprint"]
                    if statistics else None
                )
            }

            entry["report_fingerprint"] = fp(entry)
            history.append(entry)

            previous_closes = closes

    except (
        ValueError, TypeError, KeyError, IndexError,
        ArithmeticError, PermissionError
    ) as error:
        decision = "BLOCKED"
        reasons = [
            "INVALID_OR_UNBOUND_EVIDENCE",
            str(error)
        ]
        history = []
        statistics = None

    result = {
        "scope": "SYNTHETIC_ONLY",
        "policy": POLICY_V3,
        "parent_policy": POLICY_V2,
        "fixture_decision": decision,
        "reasons": reasons,
        "checkpoint_history": history,
        "statistics": statistics,
        "statistical_adequacy_verified": False,
        "operational_verdict": None,
        "economic_acceptance": False,
        "dataset_approved": False,
        "access_authorized": False,
        "prediction_authorized": False,
        "training_authorized": False,
        "promotion_authorized": False,
        "execution_authorized": False,
        "operational_authorization": False,
        "observation_clock_started": False
    }

    result["report_fingerprint"] = fp(result)
    return result
