'''O8-D V3 sequential integration acceptance.'''

from copy import deepcopy
from pathlib import Path
import json

import numpy as np
import pytest

from tests import test_research_champion_multicheckpoint_v2 as prior

from app.research_champion_design import review_design
from app.research_champion_policy_v3 import (
    review_policy_v3, fp
)

ROOT = Path(__file__).resolve().parents[1]

P = json.loads(
    (ROOT/"docs/O8_D_VALIDATION_POLICY_V3.json")
    .read_text(encoding="utf-8")
)

PARENT = json.loads(
    (ROOT/"docs/O8_D_VALIDATION_POLICY_V2.json")
    .read_text(encoding="utf-8")
)


@pytest.fixture(scope="module")
def factory():
    prior.TestMultiCheckpointV2.setUpClass()
    return prior.TestMultiCheckpointV2()


def bundle(factory, n, effect=.0002, constant=False):
    b = factory.bundle(n)

    noise = np.random.default_rng(
        9003
    ).normal(0, .0002, 480)

    for start in range(0, 480, 120):
        part = noise[start:start+120]
        part -= part.mean()

    for i, row in enumerate(b["evidence"]["champion"]["returns"]):
        row["net_fraction"] = (
            effect if constant else float(effect+noise[i])
        )

    return b


def evaluate(factory, bundles, **changes):
    args = dict(
        policy=P,
        parent_policy=PARENT,
        schedule=factory.schedule,
        expected_schedule=fp(factory.schedule),
        bundles=bundles,
        expected_bundles=fp(bundles),
        fixture_mode=True
    )

    return review_policy_v3(
        **dict(args, **changes)
    )


def sequence(factory, **changes):
    return [
        bundle(factory, n, **changes)
        for n in (120, 240, 480)
    ]


def append_capture_gaps(b, count):
    design = b["design"]
    plan = design["plan"]
    days = plan["schedule"]
    missing = set(days[-count:])

    for row in b["sessions"]:
        if row["session"] in missing:
            row.update(captured=False, reason="GAP")

    for key in ("opportunities", "champion_opportunities"):
        for row in plan[key]:
            if row["session"] in missing:
                row["security_ids"] = []

    for row in b["evidence"]["signals"]:
        if row["session"] in missing:
            row["candidates"] = []

    for arm in ("baseline", "champion"):
        for row in b["evidence"][arm]["returns"]:
            if row["session"] in missing:
                row["order"] = []

    for obj, key in (
        (b["packet"], "scores"),
        (b, "history_bars")
    ):
        obj[key] = [
            row for row in obj[key]
            if row["session"] not in missing
        ]

    needed = set()

    for i, row in enumerate(plan["opportunities"]):
        window = days[i:i+6]

        if len(window) == 6:
            needed.update(
                (day, security)
                for day in window
                for security in row["security_ids"]
            )

    b["outcomes"]["closes"] = [
        row for row in b["outcomes"]["closes"]
        if (
            row["session"],
            row["security_id"]
        ) in needed
    ]

    design["expected_plan"] = fp(plan)

    design_id = review_design(
        **design, fixture_mode=True
    )["report_fingerprint"]

    b["packet"]["design"] = design_id
    b["evidence"]["design_report"] = design_id
    b["outcomes"]["packet"] = fp(b["packet"])


def test_full_sequence(factory):
    r = evaluate(factory, sequence(factory))

    assert r["fixture_decision"] == "INCONCLUSIVE", r["reasons"]

    assert [
        x["decision"] for x in r["checkpoint_history"]
    ] == ["CONTINUE", "CONTINUE", "INCONCLUSIVE"]

    assert [
        x["checkpoint"] for x in r["checkpoint_history"]
    ] == [120, 240, 480]

    assert r["statistics"]["confidence"] == .995


def test_accept(factory):
    r = evaluate(
        factory,
        [bundle(factory, 120, effect=.001)]
    )

    assert r["fixture_decision"] == "ACCEPT", r["reasons"]
    assert r["reasons"] == ["ADJUSTED_LOWER_ABOVE_MARGIN"]


def test_economic_reject(factory):
    r = evaluate(
        factory,
        [bundle(factory, 120, effect=.00005)]
    )

    assert r["fixture_decision"] == "REJECT", r["reasons"]
    assert r["reasons"] == ["ADJUSTED_UPPER_AT_OR_BELOW_MARGIN"]


def test_degenerate_sequence(factory):
    r = evaluate(
        factory,
        sequence(factory, effect=.001, constant=True)
    )

    assert r["fixture_decision"] == "INCONCLUSIVE", r["reasons"]

    assert [
        x["decision"] for x in r["checkpoint_history"]
    ] == ["CONTINUE", "CONTINUE", "INCONCLUSIVE"]

    assert r["statistics"]["primary"]["lower"] is None
    assert r["statistics"]["primary"]["upper"] is None


def test_risk_precedence(factory):
    b = bundle(
        factory, 120, effect=.001, constant=True
    )

    b["sessions"][-1]["champion"] = .126

    r = evaluate(factory, [b])

    assert r["fixture_decision"] == "REJECT"
    assert "TURNOVER" in r["reasons"]
    assert r["statistics"] is None


@pytest.mark.parametrize(
    "kind", ["VALUATION", "SCORE", "LABEL"]
)
def test_missing_critical_evidence(factory, kind):
    b = bundle(factory, 120)

    if kind == "VALUATION":
        b["evidence"]["baseline"]["returns"].pop()

    elif kind == "SCORE":
        b["packet"]["scores"][0].update(
            probability=None,
            scored_at=None,
            reason="ABSENT"
        )

        b["evidence"]["signals"][0]["candidates"][0].update(
            probability=None,
            scored_at=None
        )

        b["outcomes"]["packet"] = fp(b["packet"])

    else:
        b["outcomes"]["closes"][1].update(
            close=None, reason="GAP"
        )

    r = evaluate(factory, [b])

    assert r["fixture_decision"] == "BLOCKED"
    assert r["statistics"] is None


def test_invalid_gate(factory):
    b = bundle(factory, 120)
    b["gates"]["independent"] = False

    assert evaluate(
        factory, [b]
    )["fixture_decision"] == "BLOCKED"


@pytest.mark.parametrize(
    "lengths", [(240,), (120, 480)]
)
def test_skipped_checkpoint(factory, lengths):
    r = evaluate(
        factory,
        [bundle(factory, n) for n in lengths]
    )

    assert r["fixture_decision"] == "BLOCKED"


@pytest.mark.parametrize("kind", ["RETURN", "OUTCOME"])
def test_evidence_substitution(factory, kind):
    items = sequence(factory)[:2]

    if kind == "RETURN":
        items[1]["evidence"]["champion"]["returns"][0][
            "net_fraction"
        ] += .00001
    else:
        items[1]["outcomes"]["closes"][0]["close"] += 1

    assert evaluate(
        factory, items
    )["fixture_decision"] == "BLOCKED"


@pytest.mark.parametrize(
    "n,gaps,expected",
    [(240, 13, "CONTINUE"), (480, 25, "INCONCLUSIVE")]
)
def test_capture_ratio(factory, n, gaps, expected):
    items = [
        bundle(factory, size)
        for size in (120, 240, 480)
        if size <= n
    ]

    append_capture_gaps(items[-1], gaps)

    r = evaluate(factory, items)

    assert r["fixture_decision"] == expected, r["reasons"]
    assert "CAPTURE_RATIO" in r["reasons"]
    assert r["statistics"] is None


@pytest.mark.parametrize("effect", [.001, .00005])
def test_terminal_continuation(factory, effect):
    first = bundle(factory, 120, effect=effect)
    second = bundle(factory, 240, effect=effect)

    expected = "ACCEPT" if effect == .001 else "REJECT"

    assert evaluate(
        factory, [first]
    )["fixture_decision"] == expected

    assert evaluate(
        factory, [first, second]
    )["fixture_decision"] == "BLOCKED"


def test_wrong_schedule_anchor(factory):
    r = evaluate(
        factory,
        [bundle(factory, 120)],
        expected_schedule="0"*64
    )

    assert r["fixture_decision"] == "BLOCKED"


def test_policy_tampering(factory):
    changed = deepcopy(P)
    changed["operational_authorization"] = True

    r = evaluate(
        factory,
        [bundle(factory, 120)],
        policy=changed
    )

    assert r["fixture_decision"] == "BLOCKED"


def test_replay_and_no_authority(factory):
    items = sequence(factory)
    before = deepcopy(items)

    first = evaluate(factory, items)
    second = evaluate(factory, items)

    assert first == second
    assert items == before
    assert first["fixture_decision"] == "INCONCLUSIVE"

    assert first["operational_verdict"] is None

    for key in (
        "statistical_adequacy_verified",
        "economic_acceptance",
        "dataset_approved",
        "access_authorized",
        "prediction_authorized",
        "training_authorized",
        "promotion_authorized",
        "execution_authorized",
        "operational_authorization",
        "observation_clock_started"
    ):
        assert first[key] is False

    previous = None

    for entry in first["checkpoint_history"]:
        assert entry["previous"] == previous

        payload = {
            k: v for k, v in entry.items()
            if k != "report_fingerprint"
        }

        assert fp(payload) == entry["report_fingerprint"]

        previous = entry["report_fingerprint"]
