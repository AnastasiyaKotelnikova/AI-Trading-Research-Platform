"""O5-B offline data integrity acceptance."""

import copy
import unittest
from unittest.mock import patch

from app.providers.alpaca import (
    DataIntegrityError,
    normalize_validated_history_pages,
)


START = "2025-07-02T04:00:00Z"
END = "2025-07-07T04:00:00Z"
NOW = "2025-07-08T00:00:00Z"


def bar(day):
    return {
        "t": f"{day}T04:00:00Z",
        "o": 100.0,
        "h": 105.0,
        "l": 99.0,
        "c": 103.0,
        "v": 1000000,
    }


def fixture():
    return [
        (
            None,
            {
                "bars": {
                    "AAPL": [
                        bar("2025-07-02"),
                        bar("2025-07-03"),
                        bar("2025-07-07"),
                    ]
                },
                "next_page_token": None,
            },
        )
    ]


def validate(pages=None, **kwargs):
    return normalize_validated_history_pages(
        "AAPL",
        fixture() if pages is None else pages,
        start=kwargs.get("start", START),
        end=kwargs.get("end", END),
        now=kwargs.get("now", NOW),
    )


class TestAlpacaDataIntegrity(unittest.TestCase):

    def test_valid_exchange_sessions(self):
        result = validate()
        self.assertEqual(len(result), 3)
        self.assertTrue(
            result.attrs["exchange_sessions_validated"]
        )
        self.assertTrue(
            result.attrs["data_integrity_validated"]
        )

    def test_missing_internal_session(self):
        pages = fixture()
        pages[0][1]["bars"]["AAPL"].pop(1)

        with self.assertRaisesRegex(
            DataIntegrityError, "Missing exchange sessions"
        ):
            validate(pages)

    def test_missing_leading_session(self):
        pages = fixture()
        pages[0][1]["bars"]["AAPL"].pop(0)

        with self.assertRaisesRegex(
            DataIntegrityError, "Missing exchange sessions"
        ):
            validate(pages)

    def test_missing_trailing_session(self):
        pages = fixture()
        pages[0][1]["bars"]["AAPL"].pop()

        with self.assertRaisesRegex(
            DataIntegrityError, "Missing exchange sessions"
        ):
            validate(pages)

    def test_exchange_holiday_rejected(self):
        pages = fixture()
        pages[0][1]["bars"]["AAPL"].insert(
            2, bar("2025-07-04")
        )

        with self.assertRaisesRegex(
            DataIntegrityError,
            "Unexpected exchange sessions",
        ):
            validate(pages)

    def test_weekend_rejected(self):
        pages = fixture()
        pages[0][1]["bars"]["AAPL"].insert(
            2, bar("2025-07-05")
        )

        with self.assertRaisesRegex(
            DataIntegrityError,
            "Unexpected exchange sessions",
        ):
            validate(pages)

    def test_nonchronological_data_rejected(self):
        pages = fixture()
        pages[0][1]["bars"]["AAPL"].reverse()

        with self.assertRaisesRegex(
            DataIntegrityError, "Nonmonotonic"
        ):
            validate(pages)

    def test_chronology_across_pages_rejected(self):
        pages = [
            (
                None,
                {
                    "bars": {
                        "AAPL": [bar("2025-07-03")]
                    },
                    "next_page_token": "next",
                },
            ),
            (
                "next",
                {
                    "bars": {
                        "AAPL": [
                            bar("2025-07-02"),
                            bar("2025-07-07"),
                        ]
                    },
                    "next_page_token": None,
                },
            ),
        ]

        with self.assertRaisesRegex(
            DataIntegrityError, "Nonmonotonic"
        ):
            validate(pages)

    def test_unavailable_session_rejected(self):
        with self.assertRaisesRegex(
            DataIntegrityError,
            "Session not yet available",
        ):
            validate(now="2025-07-07T20:19:59Z")

    def test_session_availability_boundary(self):
        result = validate(
            now="2025-07-07T20:20:00Z"
        )

        self.assertEqual(len(result), 3)

    def test_early_exchange_close(self):
        pages = fixture()
        pages[0][1]["bars"]["AAPL"] = [
            bar("2025-07-03")
        ]

        result = validate(
            pages,
            start="2025-07-03T04:00:00Z",
            end="2025-07-03T04:01:00Z",
            now="2025-07-03T17:20:00Z",
        )

        self.assertEqual(len(result), 1)

    def test_daily_timestamp_rejected(self):
        pages = fixture()

        pages[0][1]["bars"]["AAPL"][1]["t"] = (
            "2025-07-03T15:00:00Z"
        )

        with self.assertRaisesRegex(
            DataIntegrityError,
            "Unexpected daily bar timestamp",
        ):
            validate(pages)

    def test_source_fingerprint_reproducible(self):
        first = validate()
        second = validate()

        self.assertEqual(
            first.attrs["source_sha256"],
            second.attrs["source_sha256"],
        )

        self.assertEqual(
            first.attrs["request_sha256"],
            second.attrs["request_sha256"],
        )

        self.assertEqual(
            len(first.attrs["source_sha256"]), 64
        )

    def test_source_fingerprint_changes(self):
        pages = fixture()
        pages[0][1]["bars"]["AAPL"][0]["v"] += 1

        self.assertNotEqual(
            validate().attrs["source_sha256"],
            validate(pages).attrs["source_sha256"],
        )

    def test_input_remains_unchanged(self):
        pages = fixture()
        original = copy.deepcopy(pages)

        validate(pages)

        self.assertEqual(pages, original)

    def test_calendar_failure_is_fail_closed(self):
        with patch(
            "exchange_calendars.get_calendar",
            side_effect=RuntimeError("Calendar unavailable"),
        ):
            with self.assertRaises(DataIntegrityError):
                validate()

    def test_provider_validation_failure_is_fail_closed(self):
        pages = fixture()
        pages[0][1]["bars"]["AAPL"][0]["h"] = 1

        with self.assertRaises(DataIntegrityError):
            validate(pages)

    def test_network_boundary_is_preserved(self):
        with patch(
            "app.providers.alpaca.NETWORK_ENABLED",
            True,
        ):
            with self.assertRaisesRegex(
                DataIntegrityError, "Offline protection"
            ):
                validate()

    def test_persistence_boundary_is_preserved(self):
        with patch(
            "app.providers.alpaca.PERSISTENT_COLLECTION_ENABLED",
            True,
        ):
            with self.assertRaises(DataIntegrityError):
                validate()

    def test_budget_boundary_is_preserved(self):
        with patch(
            "app.providers.alpaca.MONTHLY_BUDGET_USD",
            1,
        ):
            with self.assertRaises(DataIntegrityError):
                validate()

    def test_no_operational_approval(self):
        result = validate()

        self.assertFalse(
            result.attrs["operationally_approved"]
        )
        self.assertFalse(
            result.attrs["corporate_actions_validated"]
        )
        self.assertFalse(
            result.attrs["source_authenticated"]
        )
        self.assertEqual(
            result.attrs["source_kind"],
            "synthetic_offline",
        )


if __name__ == "__main__":
    unittest.main()
