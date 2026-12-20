'''O8-D V3 confirmed studentized statistics. Synthetic only.'''

import numpy as np

from app.research_champion_statistics_v2 import (
    POLICY_V2, CHECKPOINTS, fp, _require, _number,
    _interval as percentile_v2
)

POLICY_V3 = "c1fffa487769da514247f2641a56e9cf48faba1ee0086654ff0b89d6a2e5353f"
LENGTH = 10
LAG = 10
REPLICATIONS = 10000
SEED = 42
TAIL = 1/400


def _hac_se(x):
    n = x.shape[-1]
    z = x-x.mean(axis=-1, keepdims=True)

    cs = np.concatenate((
        np.zeros((*z.shape[:-1], 1)),
        np.cumsum(z, axis=-1)
    ), axis=-1)

    ends = np.arange(1, n+LAG+1)
    left = np.maximum(ends-LAG-1, 0)
    right = np.minimum(ends, n)

    rolling = cs[..., right]-cs[..., left]

    return np.sqrt(
        np.sum(rolling*rolling, axis=-1)
        / ((LAG+1)*n*n)
    )


def _insufficient():
    return {
        "status": "INSUFFICIENT_STATISTICAL_EVIDENCE",
        "lower": None,
        "upper": None,
        "block_length": LENGTH,
        "hac_lag": LAG,
        "replications": 0
    }


def _studentized(delta):
    n = len(delta)

    if np.all(delta == delta[0]):
        return _insufficient()

    mean = float(delta.mean())
    se = float(_hac_se(delta))

    if not np.isfinite(se) or se <= 0:
        return _insufficient()

    rng = np.random.default_rng(SEED)
    pivots = np.empty(REPLICATIONS)

    for offset in range(0, REPLICATIONS, 256):
        count = min(256, REPLICATIONS-offset)

        starts = rng.integers(
            0, n-LENGTH+1,
            size=(count, n//LENGTH)
        )

        indices = (
            starts[:, :, None]+np.arange(LENGTH)
        ).reshape(count, n)

        sample = delta[indices]
        sample_se = _hac_se(sample)

        if (
            not np.isfinite(sample_se).all()
            or (sample_se <= 0).any()
        ):
            return _insufficient()

        pivots[offset:offset+count] = (
            sample.mean(axis=1)-mean
        ) / sample_se

    if not np.isfinite(pivots).all():
        return _insufficient()

    qlo, qhi = np.quantile(
        pivots, [TAIL, 1-TAIL]
    )

    lo = float(mean-qhi*se)
    hi = float(mean-qlo*se)

    if (
        not np.isfinite([lo, hi]).all()
        or lo >= hi
    ):
        return _insufficient()

    return {
        "status": "SYNTHETIC_ONLY",
        "lower": lo,
        "upper": hi,
        "block_length": LENGTH,
        "hac_lag": LAG,
        "replications": REPLICATIONS
    }


def adjusted_statistics_v3(
    *, policy, parent_policy, differences,
    expected_differences, fixture_mode=False
):
    _require(
        fixture_mode is True,
        "Synthetic fixtures only"
    )

    _require(
        fp(policy) == POLICY_V3,
        "Version 3 policy mismatch"
    )

    _require(
        fp(parent_policy) == POLICY_V2,
        "Parent policy mismatch"
    )

    _require(
        type(differences) is list,
        "Expected paired differences"
    )

    _require(
        len(differences) in CHECKPOINTS,
        "Unscheduled checkpoint"
    )

    _require(
        fp(differences) == expected_differences,
        "Difference fingerprint mismatch"
    )

    delta = np.asarray(
        [_number(v) for v in differences],
        dtype=float
    )

    _require(
        np.isfinite(delta).all()
        and np.isfinite(delta.mean()),
        "Invalid paired differences"
    )

    primary = _studentized(delta)

    result = {
        "scope": "SYNTHETIC_ONLY",
        "policy": POLICY_V3,
        "parent_policy": POLICY_V2,
        "differences": expected_differences,
        "sessions": len(delta),
        "confidence": 199/200,
        "mean_daily_difference": float(delta.mean()),
        "primary": primary,
        "descriptive_sensitivities": {
            str(k): dict(
                percentile_v2(delta, k),
                method="V2_PERCENTILE",
                confidence=59/60,
                decision_authorized=False
            )
            for k in (5, 20)
        },
        "statistical_adequacy_verified": False,
        "economic_decision": None,
        "operational_authorization": False,
        "observation_clock_started": False,
        "training_authorized": False,
        "promotion_authorized": False
    }

    result["report_fingerprint"] = fp(result)
    return result
