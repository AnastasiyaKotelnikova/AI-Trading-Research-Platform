'''O8-D integrated synthetic evaluation policy.'''

from app.research_champion_design_v2 import (
    frozen_window_binding
)

from app.research_champion_policy import (
    review_policy, POLICY, _decision
)

from app.research_champion_statistics_v2 import (
    adjusted_statistics, POLICY_V2, fp, _require
)

from app.research_champion_checkpoint_v2 import (
    validate_checkpoint
)


def _records(bundle):
    days = bundle["design"]["plan"]["schedule"]
    evidence = bundle["evidence"]

    scores = {day: [] for day in days}
    history = {day: [] for day in days}

    for row in bundle["packet"]["scores"]:
        scores[row["session"]].append(row)

    for row in bundle["history_bars"]:
        history[row["session"]].append(row)

    baseline = {
        row["session"]: row
        for row in evidence["baseline"]["returns"]
    }

    champion = {
        row["session"]: row
        for row in evidence["champion"]["returns"]
    }

    records = []

    for i, day in enumerate(days):
        records.append({
            "session": day,
            "capture": bundle["sessions"][i],
            "opportunities": (
                bundle["design"]["plan"]["opportunities"][i]
            ),
            "champion_opportunities": (
                bundle["design"]["plan"]["champion_opportunities"][i]
            ),
            "clock": bundle["packet"]["sessions"][i],
            "signal": evidence["signals"][i],
            "scores": scores[day],
            "feature_history": history[day],
            "baseline": baseline.get(day),
            "champion": champion.get(day)
        })

    return records


def _static_binding(bundle, schedule):
    return frozen_window_binding(
        bundle=bundle,
        schedule=schedule
    )


def _evaluate_one(policy, schedule, history, bundle):
    parent = policy["inherited_policy"]

    _require(
        fp(parent) == POLICY,
        "Parent policy mismatch"
    )

    report = review_policy(
        policy=parent,
        bundle=bundle,
        expected_bundle=fp(bundle),
        fixture_mode=True
    )

    _require(
        report["fixture_decision"] != "BLOCKED",
        "Parent evidence validation failed"
    )

    records = _records(bundle)

    checkpoint = validate_checkpoint(
        policy=policy,
        schedule=schedule,
        expected_schedule=fp(schedule),
        history=history,
        expected_history=fp(history),
        records=records,
        fixture_mode=True
    )

    final = checkpoint["final_checkpoint"]
    audit = report["audit"]
    reasons = report["reasons"]
    statistics = None

    if (
        report["fixture_decision"] == "REJECT"
        and any(
            reason in ("DRAWDOWN", "TURNOVER")
            for reason in reasons
        )
    ):
        decision = "REJECT"

    elif report["fixture_decision"] == "INSUFFICIENT_EVIDENCE":
        decision = "INCONCLUSIVE" if final else "CONTINUE"

    else:
        differences = [
            row["champion"]["net_fraction"]
            - row["baseline"]["net_fraction"]
            for row in records
        ]

        statistics = adjusted_statistics(
            policy=policy,
            differences=differences,
            expected_differences=fp(differences),
            fixture_mode=True
        )

        interval = statistics["intervals"]["10"]

        # Risk and evidence gates have already been checked
        # by the inherited policy. Do not use its original
        # 95 percent economic verdict.

        lo = round(interval["lower"], 15)
        hi = round(interval["upper"], 15)

        _require(lo <= hi, "Invalid adjusted bounds")

        margin = parent["margin_bps_per_session"] / 10000

        if lo > margin:
            decision = "ACCEPT"
            reasons = ["ADJUSTED_LOWER_ABOVE_MARGIN"]

        elif hi <= margin:
            decision = "REJECT"
            reasons = ["ADJUSTED_UPPER_AT_OR_BELOW_MARGIN"]

        else:
            decision = "INCONCLUSIVE" if final else "CONTINUE"
            reasons = ["ADJUSTED_INTERVAL_SPANS_MARGIN"]

    entry = {
        "policy": POLICY_V2,
        "schedule": fp(schedule),
        "checkpoint": checkpoint["checkpoint"],
        "evidence": fp(records),
        "previous": checkpoint["previous"],
        "decision": decision
    }

    entry["report_fingerprint"] = fp(entry)

    return entry, reasons, statistics, report


def review_policy_v2(
    *, policy, schedule, expected_schedule,
    bundles, expected_bundles,
    fixture_mode=False
):
    _require(
        fixture_mode is True,
        "Synthetic fixtures only"
    )

    history = []
    statistics = None
    parent_report = None

    try:
        _require(
            fp(policy) == POLICY_V2,
            "Version 2 policy mismatch"
        )

        _require(
            fp(schedule) == expected_schedule,
            "Schedule anchor mismatch"
        )

        _require(
            type(bundles) is list
            and 1 <= len(bundles) <= 3,
            "Invalid checkpoint bundles"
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
                "Frozen evidence conventions changed"
            )

            closes = {}

            for row in bundle["outcomes"]["closes"]:
                key = (row["session"], row["security_id"])

                _require(
                    key not in closes,
                    "Duplicate outcome record"
                )

                closes[key] = fp(row)

            _require(
                all(
                    closes.get(key) == value
                    for key, value in previous_closes.items()
                ),
                "Previous outcome evidence changed"
            )

            entry, reasons, statistics, parent_report = (
                _evaluate_one(
                    policy, schedule, history, bundle
                )
            )

            history.append(entry)
            previous_closes = closes

        decision = history[-1]["decision"]

    except (
        ValueError, TypeError, KeyError, IndexError,
        ArithmeticError, PermissionError
    ):
        decision = "BLOCKED"
        reasons = ["INVALID_OR_UNBOUND_EVIDENCE"]
        history = []
        statistics = None
        parent_report = None

    result = {
        "scope": "SYNTHETIC_ONLY",
        "policy": POLICY_V2,
        "fixture_decision": decision,
        "reasons": reasons,
        "checkpoint_history": history,
        "statistics": statistics,
        "parent_report": (
            parent_report["report_fingerprint"]
            if parent_report else None
        ),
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
