"""Offline V3 calendar-binding acceptance."""

from copy import deepcopy
from importlib.metadata import version
import json
from pathlib import Path

import pytest

import app.research_champion_policy_v3 as engine
from app.research_exchange_calendar import (
    get_bounded_exchange_schedule
)

fp = engine.fp


@pytest.fixture(scope="module")
def material():
    rows = list(get_bounded_exchange_schedule(
        "2027-01-04", "2028-11-28"
    ))

    schedule = [row["session"] for row in rows]

    evidence = {
        "exchange": "XNYS",
        "package_version": version("exchange_calendars"),
        "rows": rows
    }

    return {
        "schedule": schedule,
        "expected_schedule": fp(schedule),
        "calendar_evidence": evidence,
        "expected_calendar": fp(evidence),
        "fixture_mode": True
    }


@pytest.fixture
def args(material):
    return deepcopy(material)


def test_binding_replay(args):
    original = deepcopy(args)

    first = engine.calendar_binding_v3(**args)
    second = engine.calendar_binding_v3(**args)

    assert first == second
    assert args == original
    assert first["sessions"] == 480
    assert first["checkpoints"] == [120, 240, 480]
    assert first["independent_exchange_verified"] is False
    assert first["operational_authorization"] is False
    assert first["observation_clock_started"] is False


@pytest.mark.parametrize("defect", [
    "fixture_mode",
    "schedule_anchor",
    "calendar_anchor",
    "truncated",
    "exchange",
    "version",
    "timestamp",
    "invalid_session",
    "inventory",
    "ordering",
])
def test_invalid_binding(args, defect):
    evidence = args["calendar_evidence"]

    if defect == "fixture_mode":
        args["fixture_mode"] = False

    elif defect == "schedule_anchor":
        args["expected_schedule"] = "0" * 64

    elif defect == "calendar_anchor":
        args["expected_calendar"] = "0" * 64

    elif defect == "truncated":
        args["schedule"].pop()

    elif defect == "exchange":
        evidence["exchange"] = "INVALID"

    elif defect == "version":
        evidence["package_version"] = "INVALID"

    elif defect == "timestamp":
        evidence["rows"][10]["close_at"] = (
            "2027-01-04T21:00:00Z"
        )

    elif defect == "invalid_session":
        args["schedule"][5] = "2027-01-09"
        evidence["rows"][5]["session"] = "2027-01-09"

    elif defect == "inventory":
        evidence["extra"] = "INVALID"

    elif defect == "ordering":
        args["schedule"][5], args["schedule"][6] = (
            args["schedule"][6], args["schedule"][5]
        )
        evidence["rows"][5], evidence["rows"][6] = (
            evidence["rows"][6], evidence["rows"][5]
        )

    if defect != "schedule_anchor":
        args["expected_schedule"] = fp(args["schedule"])

    if defect != "calendar_anchor":
        args["expected_calendar"] = fp(evidence)

    with pytest.raises(ValueError):
        engine.calendar_binding_v3(**args)


def test_invalid_prevents_parent_review(args, monkeypatch):
    def prohibited(**kwargs):
        pytest.fail("Parent review invoked with invalid calendar")

    monkeypatch.setattr(
        engine, "review_policy_v3", prohibited
    )

    args["expected_calendar"] = "0" * 64

    with pytest.raises(ValueError):
        engine.review_calendar_bound_policy_v3(
            policy={},
            parent_policy={},
            bundles=[],
            expected_bundles=fp([]),
            **args
        )


def test_delegation(args, monkeypatch):
    seen = {}

    def parent(**kwargs):
        seen.update(kwargs)

        result = {
            "scope": "SYNTHETIC_ONLY",
            "fixture_decision": "CONTINUE",
            "operational_authorization": False
        }
        result["report_fingerprint"] = fp(result)
        return result

    monkeypatch.setattr(engine, "review_policy_v3", parent)

    bundles = []
    result = engine.review_calendar_bound_policy_v3(
        policy={},
        parent_policy={},
        bundles=bundles,
        expected_bundles=fp(bundles),
        **args
    )

    assert seen["schedule"] == args["schedule"]
    assert seen["expected_schedule"] == args["expected_schedule"]
    assert seen["fixture_mode"] is True
    assert seen["bundles"] is bundles
    assert result["fixture_decision"] == "CONTINUE"
    assert result["operational_authorization"] is False
    assert result["calendar_binding"]["sessions"] == 480

    fingerprint = result.pop("report_fingerprint")
    assert fp(result) == fingerprint


def test_real_parent_block_preserved(args):
    docs = Path("docs")

    policy = json.loads(
        (docs / "O8_D_VALIDATION_POLICY_V3.json")
        .read_text(encoding="utf-8")
    )

    parent_policy = json.loads(
        (docs / "O8_D_VALIDATION_POLICY_V2.json")
        .read_text(encoding="utf-8")
    )

    result = engine.review_calendar_bound_policy_v3(
        policy=policy,
        parent_policy=parent_policy,
        bundles=[],
        expected_bundles=fp([]),
        **args
    )

    assert result["fixture_decision"] == "BLOCKED"
    assert result["operational_authorization"] is False
    assert result["observation_clock_started"] is False
    assert result["calendar_binding"]["sessions"] == 480
