'''O8-D V3 targeted statistical acceptance.'''

from copy import deepcopy
from pathlib import Path
import json

import numpy as np
import pytest

from app.research_champion_statistics_v3 import (
    POLICY_V3, adjusted_statistics_v3,
    _studentized, fp
)

ROOT = Path(__file__).resolve().parents[1]

P = json.loads(
    (ROOT / "docs/O8_D_VALIDATION_POLICY_V3.json")
    .read_text(encoding="utf-8")
)

PARENT = json.loads(
    (ROOT / "docs/O8_D_VALIDATION_POLICY_V2.json")
    .read_text(encoding="utf-8")
)


def evaluate(values, **changes):
    args = dict(
        policy=P,
        parent_policy=PARENT,
        differences=values,
        expected_differences=fp(values),
        fixture_mode=True
    )

    return adjusted_statistics_v3(
        **dict(args, **changes)
    )


def reference_se(x):
    n = x.shape[-1]
    z = x-x.mean(axis=-1, keepdims=True)
    variance = np.mean(z*z, axis=-1)

    for k in range(1, 11):
        variance += (
            2*(1-k/11)
            * np.sum(
                z[..., k:]*z[..., :-k],
                axis=-1
            ) / n
        )

    return np.sqrt(np.maximum(variance, 0)/n)


def reference_interval(row):
    n = len(row)
    rng = np.random.default_rng(42)

    mean = row.mean()
    se = reference_se(row)
    pivots = []

    for offset in range(0, 10000, 256):
        count = min(256, 10000-offset)

        starts = rng.integers(
            0, n-9,
            size=(count, n//10)
        )

        indices = (
            starts[:, :, None]+np.arange(10)
        ).reshape(count, n)

        samples = row[indices]

        pivots.extend(
            (samples.mean(axis=1)-mean)
            / reference_se(samples)
        )

    qlo, qhi = np.quantile(
        pivots, [.0025, .9975]
    )

    return [mean-qhi*se, mean-qlo*se]


@pytest.mark.parametrize("n", [120, 240, 480])
def test_reference_equivalence(n):
    values = np.random.default_rng(
        301+n
    ).normal(size=n)

    actual = _studentized(values)

    assert actual["status"] == "SYNTHETIC_ONLY"

    np.testing.assert_allclose(
        [actual["lower"], actual["upper"]],
        reference_interval(values),
        rtol=0,
        atol=1e-12
    )


@pytest.mark.parametrize("n", [120, 240, 480])
def test_constant_series(n):
    result = evaluate([.0002]*n)
    primary = result["primary"]

    assert primary["status"] == (
        "INSUFFICIENT_STATISTICAL_EVIDENCE"
    )

    assert primary["lower"] is None
    assert primary["upper"] is None
    assert result["economic_decision"] is None


def test_degenerate_resamples():
    values = [0.0]*120
    values[0] = .001

    assert evaluate(values)["primary"]["status"] == (
        "INSUFFICIENT_STATISTICAL_EVIDENCE"
    )


def test_policy_fingerprint():
    assert fp(P) == POLICY_V3

    changed = deepcopy(P)
    changed["statistical_control"]["hac_lag"] = 9

    with pytest.raises(ValueError):
        evaluate([.001]*120, policy=changed)


def test_parent_tampering():
    changed = deepcopy(PARENT)
    changed["operational_authorization"] = True

    with pytest.raises(ValueError):
        evaluate([.001]*120, parent_policy=changed)


def test_wrong_anchor():
    with pytest.raises(ValueError):
        evaluate(
            [.001]*120,
            expected_differences="0"*64
        )


def test_unscheduled_checkpoint():
    with pytest.raises(ValueError):
        evaluate([.001]*121)


def test_fixture_only():
    with pytest.raises(ValueError):
        evaluate([.001]*120, fixture_mode=False)


def test_nonfinite():
    values = [.001]*120
    values[0] = float("inf")

    with pytest.raises((ValueError, TypeError)):
        evaluate(values)


def test_deterministic_and_no_authority():
    values = np.random.default_rng(
        302
    ).normal(.0002, .0025, 120).tolist()

    result = evaluate(values)

    assert result == evaluate(values)
    assert result["confidence"] == .995
    assert result["primary"]["replications"] == 10000
    assert result["primary"]["lower"] < result["primary"]["upper"]
    assert result["economic_decision"] is None

    for key in (
        "statistical_adequacy_verified",
        "operational_authorization",
        "observation_clock_started",
        "training_authorized",
        "promotion_authorized"
    ):
        assert result[key] is False

    for interval in result[
        "descriptive_sensitivities"
    ].values():
        assert interval["decision_authorized"] is False
