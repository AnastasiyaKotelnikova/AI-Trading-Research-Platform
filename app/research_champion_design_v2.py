'''O8-D synthetic frozen-window compatibility adapter.'''

from copy import deepcopy

from app.research_prospective_protocol import (
    validate_prospective_protocol
)

from app.research_champion_statistics_v2 import (
    CHECKPOINTS, fp, _require
)


def frozen_window_binding(*, bundle, schedule):
    _require(
        type(schedule) is list
        and len(schedule) == CHECKPOINTS[-1],
        "Invalid maximum schedule"
    )

    design = bundle["design"]
    baseline = design["baseline"]
    plan = design["plan"]
    observed = plan["schedule"]
    n = len(observed)

    _require(
        n in CHECKPOINTS,
        "Invalid checkpoint length"
    )

    _require(
        observed == schedule[:n],
        "Checkpoint is not frozen schedule prefix"
    )

    evaluation = baseline["evaluation"]

    _require(
        evaluation["start"] == schedule[0]
        and evaluation["end"] == schedule[n - 1]
        and evaluation["extended_sessions"] == n,
        "Checkpoint evaluation mismatch"
    )

    _require(
        evaluation["minimum_sessions"] <= CHECKPOINTS[0],
        "Incompatible inherited minimum"
    )

    frozen = deepcopy(baseline)

    frozen["evaluation"]["end"] = schedule[-1]
    frozen["evaluation"]["extended_sessions"] = CHECKPOINTS[-1]

    validated = validate_prospective_protocol(
        frozen,
        fixture_mode=True
    )

    _require(
        validated["protocol_fingerprint"] == fp(frozen),
        "Maximum-window validation mismatch"
    )

    static_plan = {
        key: value
        for key, value in plan.items()
        if key not in (
            "baseline",
            "schedule",
            "opportunities",
            "champion_opportunities"
        )
    }

    return fp({
        "maximum_baseline": frozen,
        "maximum_schedule": schedule,
        "checkpoints": list(CHECKPOINTS),
        "minimum_policy_sessions": CHECKPOINTS[0],
        "static_plan": static_plan,
        "prior_uses": design["prior_uses"],
        "model": bundle["packet"]["model"],
        "unit": bundle["packet"]["unit"],
        "spec": bundle["packet"]["spec"],
        "gates": bundle["gates"],
        "adequate_before_freeze": (
            bundle["adequate_before_freeze"]
        )
    })
