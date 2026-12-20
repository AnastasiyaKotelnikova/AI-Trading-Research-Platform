'''O8-D synthetic checkpoint sequence validation.'''

from datetime import date

from app.research_champion_statistics_v2 import (
    POLICY_V2, CHECKPOINTS, fp, _require
)


def validate_checkpoint(
    *, policy, schedule, expected_schedule,
    history, expected_history, records,
    fixture_mode=False
):
    _require(
        fixture_mode is True,
        "Synthetic fixtures only"
    )

    _require(
        fp(policy) == POLICY_V2,
        "Policy mismatch"
    )

    _require(
        type(schedule) is list
        and len(schedule) == CHECKPOINTS[-1],
        "Invalid maximum schedule"
    )

    _require(
        fp(schedule) == expected_schedule,
        "Schedule fingerprint mismatch"
    )

    for session in schedule:
        _require(
            type(session) is str
            and date.fromisoformat(session).isoformat()
            == session,
            "Invalid session date"
        )

    _require(
        schedule == sorted(set(schedule)),
        "Duplicate or unordered sessions"
    )

    _require(
        all(not d.startswith("2026-10")
            for d in schedule),
        "Reserved month"
    )

    _require(
        type(history) is list
        and len(history) < len(CHECKPOINTS),
        "Invalid checkpoint history"
    )

    _require(
        fp(history) == expected_history,
        "History fingerprint mismatch"
    )

    _require(
        type(records) is list,
        "Invalid evidence records"
    )

    checkpoint = CHECKPOINTS[len(history)]

    _require(
        len(records) == checkpoint,
        "Checkpoint skipping or unscheduled review"
    )

    for session, record in zip(schedule, records):
        _require(
            type(record) is dict
            and record.get("session") == session,
            "Evidence session mismatch"
        )

    previous = None

    for index, entry in enumerate(history):
        _require(
            type(entry) is dict
            and set(entry) == {
                "policy", "schedule", "checkpoint",
                "evidence", "previous",
                "decision", "report_fingerprint"
            },
            "Invalid checkpoint history entry"
        )

        _require(
            entry["policy"] == POLICY_V2
            and entry["schedule"] == expected_schedule,
            "History policy or schedule mismatch"
        )

        _require(
            entry["checkpoint"] == CHECKPOINTS[index],
            "Checkpoint sequence mismatch"
        )

        _require(
            entry["previous"] == previous,
            "Broken checkpoint chain"
        )

        _require(
            entry["decision"] == "CONTINUE",
            "Continuation after terminal decision"
        )

        _require(
            entry["evidence"]
            == fp(records[:CHECKPOINTS[index]]),
            "Prior evidence substitution"
        )

        payload = {
            k: v for k, v in entry.items()
            if k != "report_fingerprint"
        }

        _require(
            fp(payload) == entry["report_fingerprint"],
            "History report fingerprint mismatch"
        )

        previous = entry["report_fingerprint"]

    result = {
        "scope": "SYNTHETIC_ONLY",
        "policy": POLICY_V2,
        "schedule": expected_schedule,
        "history": expected_history,
        "checkpoint": checkpoint,
        "evidence": fp(records),
        "previous": previous,
        "final_checkpoint": checkpoint == CHECKPOINTS[-1],
        "operational_authorization": False,
        "observation_clock_started": False,
        "economic_decision": None
    }

    result["report_fingerprint"] = fp(result)
    return result
