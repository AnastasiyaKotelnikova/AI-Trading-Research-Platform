'''O8-D adjusted statistics. Synthetic fixtures only.'''

from math import ceil
import numpy as np

from app.research_champion_comparison import (
    fp, _require, _number
)

POLICY_V2 = (
    "4e804e312c8182b458e5fbfb85a9655a1c"
    "0f32d1b4f29397c2d4e8b604af4b53"
)

CHECKPOINTS = (120, 240, 480)
BLOCK_LENGTHS = (10, 5, 20)
REPLICATIONS = 10000
SEED = 42
TAIL_ALPHA = 1 / 120


def _interval(delta, length):
    n = len(delta)
    generator = np.random.default_rng(SEED)
    blocks = ceil(n / length)
    samples = np.empty(REPLICATIONS)

    for offset in range(0, REPLICATIONS, 256):
        count = min(256, REPLICATIONS - offset)
        starts = generator.integers(
            0, n - length + 1,
            size=(count, blocks)
        )
        indices = (
            starts[:, :, None] + np.arange(length)
        ).reshape(count, -1)[:, :n]

        samples[offset:offset + count] = (
            delta[indices].mean(axis=1)
        )

    _require(
        np.isfinite(samples).all(),
        "Invalid bootstrap samples"
    )

    lo, hi = np.quantile(
        samples, [TAIL_ALPHA, 1 - TAIL_ALPHA]
    )

    return {
        "lower": float(lo),
        "upper": float(hi),
        "block_length": length,
        "replications": REPLICATIONS
    }


def adjusted_statistics(
    *, policy, differences, expected_differences,
    fixture_mode=False
):
    _require(
        fixture_mode is True,
        "Synthetic fixtures only"
    )
    _require(
        fp(policy) == POLICY_V2,
        "Policy fingerprint mismatch"
    )
    _require(
        type(differences) is list,
        "Expected paired daily differences"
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

    result = {
        "scope": "SYNTHETIC_ONLY",
        "policy": POLICY_V2,
        "differences": expected_differences,
        "sessions": len(delta),
        "mean_daily_difference": float(delta.mean()),
        "confidence": 59 / 60,
        "family_alpha": 1 / 20,
        "checkpoint_alpha": 1 / 60,
        "primary_block": 10,
        "intervals": {
            str(k): _interval(delta, k)
            for k in BLOCK_LENGTHS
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
