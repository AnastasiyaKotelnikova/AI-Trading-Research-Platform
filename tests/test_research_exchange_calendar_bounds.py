"""Targeted offline exchange-calendar capacity acceptance."""

from copy import deepcopy

import pytest

from app.research_exchange_calendar import (
    get_bounded_exchange_schedule,
    validate_bounded_exchange_schedule,
)

START = "2027-01-04"
END = "2028-11-28"


@pytest.fixture(scope="module")
def schedule():
    return get_bounded_exchange_schedule(START, END)


def test_capacity(schedule):
    assert len(schedule) == 480
    assert schedule[119]["session"] == "2027-06-25"
    assert schedule[239]["session"] == "2027-12-15"
    assert schedule[479]["session"] == "2028-11-28"


def test_early_closures_and_dst(schedule):
    rows = {row["session"]: row for row in schedule}

    assert rows[START]["open_at"] == "2027-01-04T14:30:00Z"
    assert rows[START]["close_at"] == "2027-01-04T21:00:00Z"

    assert rows["2027-06-25"]["open_at"] == "2027-06-25T13:30:00Z"
    assert rows["2027-06-25"]["close_at"] == "2027-06-25T20:00:00Z"

    assert rows["2027-11-26"]["close_at"] == "2027-11-26T18:00:00Z"
    assert rows["2028-07-03"]["close_at"] == "2028-07-03T17:00:00Z"
    assert rows["2028-11-24"]["close_at"] == "2028-11-24T18:00:00Z"


def test_label_maturity(schedule):
    expected = {
        120: "2027-06-17",
        240: "2027-12-08",
        480: "2028-11-20",
    }

    for n, last_mature in expected.items():
        prefix = schedule[:n]
        mature = prefix[:-5]

        assert len(mature) == n - 5
        assert mature[-1]["session"] == last_mature


def test_valid_schedule(schedule):
    assert validate_bounded_exchange_schedule(
        list(schedule), START, END
    ) == schedule


@pytest.mark.parametrize("defect", [
    "missing",
    "extra",
    "duplicate",
    "ordering",
    "close",
    "open",
    "field",
])
def test_invalid_schedule(schedule, defect):
    rows = deepcopy(list(schedule))

    if defect == "missing":
        rows.pop(10)

    elif defect == "extra":
        rows.append({
            "session": "2028-11-29",
            "open_at": "2028-11-29T14:30:00Z",
            "close_at": "2028-11-29T21:00:00Z",
        })

    elif defect == "duplicate":
        rows[10] = deepcopy(rows[9])

    elif defect == "ordering":
        rows[10], rows[11] = rows[11], rows[10]

    elif defect == "close":
        rows[10]["close_at"] = "2027-01-04T21:00:00Z"

    elif defect == "open":
        rows[10]["open_at"] = "2027-01-04T14:30:00Z"

    elif defect == "field":
        rows[10]["extra"] = "unexpected"

    with pytest.raises(ValueError):
        validate_bounded_exchange_schedule(rows, START, END)


@pytest.mark.parametrize("start,end", [
    ("2028-11-28", "2027-01-04"),
    ("2027-01-03", "2028-11-28"),
    ("2027-1-4", "2028-11-28"),
])
def test_invalid_boundaries(start, end):
    with pytest.raises(ValueError):
        get_bounded_exchange_schedule(start, end)
