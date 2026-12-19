from copy import deepcopy

import pytest

from app.providers import alpaca


START = "2026-12-14T00:00:00Z"
END = "2026-12-18T22:00:00Z"
NOW = "2026-12-18T23:00:00Z"


def bar(day):
    return {
        "t": f"2026-12-{day}T05:00:00Z",
        "o": 100,
        "h": 105,
        "l": 98,
        "c": 103,
        "v": 1000,
    }


def page(records, token=None):
    return {
        "bars": {"AAPL": records},
        "next_page_token": token,
    }


def normalize(pages):
    return alpaca.normalize_history_pages(
        "AAPL",
        pages,
        start=START,
        end=END,
        now=NOW,
    )


def test_protection_boundaries():
    assert alpaca.MONTHLY_BUDGET_USD == 0
    assert alpaca.NETWORK_ENABLED is False
    assert alpaca.PERSISTENT_COLLECTION_ENABLED is False

    with pytest.raises(PermissionError):
        alpaca.get_history("AAPL")


def test_request_configuration():
    request = alpaca.build_history_request(
        "AAPL", START, END, NOW
    )

    assert request["feed"] == "sip"
    assert request["adjustment"] == "raw"
    assert request["timeframe"] == "1Day"
    assert alpaca.QUOTE_FEED == "iex"
    assert alpaca.RATE_LIMIT_PER_MINUTE == 200


def test_safety_delay():
    with pytest.raises(ValueError):
        alpaca.build_history_request(
            "AAPL", START,
            "2026-12-18T22:50:00Z", NOW
        )


def test_complete_pagination():
    result = normalize([
        (None, page([bar(14)], "page2")),
        ("page2", page([bar(15)])),
    ])

    assert len(result) == 2

    assert list(result.columns) == [
        "Date", "Open", "High",
        "Low", "Close", "Volume",
    ]

    assert result.attrs["pagination_complete"]
    assert result.attrs["provider"] == "alpaca"
    assert result.attrs["operationally_approved"] is False


@pytest.mark.parametrize("pages", [
    [(None, page([bar(14)], "page2"))],
    [("wrong", page([bar(14)]))],
    [
        (None, page([bar(14)], "page2")),
        ("page2", page([bar(15)], "page2")),
    ],
    [
        (None, page([bar(14)])),
        (None, page([bar(15)])),
    ],
    [(None, {"bars": {"AAPL": [bar(14)]}})],
])
def test_invalid_pagination(pages):
    with pytest.raises(ValueError):
        normalize(pages)


def test_duplicate_session():
    with pytest.raises(ValueError):
        normalize([
            (None, page([bar(14), bar(14)]))
        ])


@pytest.mark.parametrize("field,value", [
    ("o", 0),
    ("h", 90),
    ("l", 110),
    ("c", float("nan")),
    ("v", -1),
    ("v", 1.5),
    ("v", True),
    ("t", "2026-12-20T05:00:00Z"),
])
def test_invalid_bar(field, value):
    record = deepcopy(bar(14))
    record[field] = value

    with pytest.raises(ValueError):
        normalize([(None, page([record]))])


def test_empty_response():
    with pytest.raises(ValueError):
        normalize([(None, page([]))])


def test_unexpected_symbol():
    with pytest.raises(ValueError):
        normalize([
            (None, {
                "bars": {"MSFT": [bar(14)]},
                "next_page_token": None,
            })
        ])


def test_reproducibility():
    pages = [(None, page([bar(15), bar(14)]))]

    first = normalize(pages)
    second = normalize(pages)

    assert first.equals(second)
    assert first.attrs == second.attrs
    assert first["Date"].is_monotonic_increasing


def test_request_budget_limit():
    budget = alpaca.RequestBudget()

    for index in range(200):
        assert budget.reserve(NOW) == 199 - index

    with pytest.raises(PermissionError):
        budget.reserve(NOW)


def test_request_budget_recovery():
    budget = alpaca.RequestBudget()

    for _ in range(200):
        budget.reserve(NOW)

    with pytest.raises(PermissionError):
        budget.reserve("2026-12-18T23:00:59Z")

    assert budget.reserve("2026-12-18T23:01:00Z") == 199


def test_request_budget_clock_reversal():
    budget = alpaca.RequestBudget()
    budget.reserve(NOW)

    with pytest.raises(ValueError):
        budget.reserve("2026-12-18T22:59:59Z")
