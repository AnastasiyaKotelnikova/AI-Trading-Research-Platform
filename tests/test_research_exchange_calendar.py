import unittest

import exchange_calendars as xcals

from app.research_trade_execution import Bar

from app.research_portfolio_scheduler import (
    Candidate,
    PortfolioConfig,
)

from app.research_exchange_calendar import (
    canonical_date,
    get_exchange_sessions,
    validate_exchange_sessions,
    build_execution_sessions,
    run_exchange_portfolio,
)


class ExchangeCalendarAcceptance(unittest.TestCase):

    def test_01_weekend_exclusion(self):
        self.assertEqual(
            get_exchange_sessions(
                "2026-01-09", "2026-01-12"
            ),
            ("2026-01-09", "2026-01-12"),
        )

    def test_02_independence_day_observed(self):
        self.assertEqual(
            get_exchange_sessions(
                "2026-07-02", "2026-07-06"
            ),
            ("2026-07-02", "2026-07-06"),
        )

    def test_03_thanksgiving_holiday(self):
        self.assertEqual(
            get_exchange_sessions(
                "2026-11-25", "2026-11-27"
            ),
            ("2026-11-25", "2026-11-27"),
        )

    def test_04_shortened_session_retained(self):
        calendar = xcals.get_calendar("XNYS")

        normal_open = calendar.session_open(
            "2026-11-25"
        )

        normal_close = calendar.session_close(
            "2026-11-25"
        )

        early_open = calendar.session_open(
            "2026-11-27"
        )

        early_close = calendar.session_close(
            "2026-11-27"
        )

        self.assertEqual(
            (normal_close - normal_open).total_seconds(),
            6.5 * 3600,
        )

        self.assertEqual(
            (early_close - early_open).total_seconds(),
            3.5 * 3600,
        )

        self.assertIn(
            "2026-11-27",
            get_exchange_sessions(
                "2026-11-25", "2026-11-27"
            ),
        )

    def test_05_missing_session_rejected(self):
        with self.assertRaises(ValueError):
            validate_exchange_sessions(
                ["2026-01-05", "2026-01-07"],
                "2026-01-05",
                "2026-01-07",
            )

    def test_06_extra_holiday_rejected(self):
        with self.assertRaises(ValueError):
            validate_exchange_sessions(
                [
                    "2026-07-02",
                    "2026-07-03",
                    "2026-07-06",
                ],
                "2026-07-02",
                "2026-07-06",
            )

    def test_07_duplicate_session_rejected(self):
        with self.assertRaises(ValueError):
            validate_exchange_sessions(
                ["2026-01-05", "2026-01-05"],
                "2026-01-05",
                "2026-01-05",
            )

    def test_08_unordered_sessions_rejected(self):
        with self.assertRaises(ValueError):
            validate_exchange_sessions(
                ["2026-01-06", "2026-01-05"],
                "2026-01-05",
                "2026-01-06",
            )

    def test_09_complete_calendar_accepted(self):
        sessions = (
            "2026-07-02",
            "2026-07-06",
        )

        self.assertEqual(
            validate_exchange_sessions(
                sessions,
                "2026-07-02",
                "2026-07-06",
            ),
            sessions,
        )

    def test_10_five_session_extension(self):
        sessions = build_execution_sessions(
            "2026-07-02",
            "2026-07-02",
            5,
        )

        self.assertEqual(
            sessions,
            (
                "2026-07-02",
                "2026-07-06",
                "2026-07-07",
                "2026-07-08",
                "2026-07-09",
                "2026-07-10",
            ),
        )

    def test_11_one_session_extension(self):
        self.assertEqual(
            build_execution_sessions(
                "2026-07-02",
                "2026-07-02",
                1,
            ),
            ("2026-07-02", "2026-07-06"),
        )

    def test_12_weekend_signal_boundary(self):
        self.assertEqual(
            build_execution_sessions(
                "2026-01-09",
                "2026-01-11",
                1,
            ),
            ("2026-01-09", "2026-01-12"),
        )

    def test_13_invalid_date(self):
        for value in [
            "invalid",
            "20260105",
            "2026-02-30",
            None,
        ]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    canonical_date(value)

    def test_14_reversed_range(self):
        with self.assertRaises(ValueError):
            get_exchange_sessions(
                "2026-01-07", "2026-01-05"
            )

    def test_15_no_signal_sessions(self):
        with self.assertRaises(ValueError):
            build_execution_sessions(
                "2026-07-03",
                "2026-07-05",
                5,
            )

    def test_16_invalid_holding_period(self):
        for value in [0, -1, True, 1.5]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    build_execution_sessions(
                        "2026-07-02",
                        "2026-07-02",
                        value,
                    )

    def test_17_outside_calendar_coverage(self):
        with self.assertRaises(ValueError):
            get_exchange_sessions(
                "1800-01-01",
                "1800-01-05",
            )

    def test_18_calendar_scheduler_integration(self):
        sessions = (
            "2026-07-06",
            "2026-07-07",
            "2026-07-08",
            "2026-07-09",
            "2026-07-10",
        )

        bars = {
            ("A", session): Bar(
                session, 100, 100, 100, 100
            )
            for session in sessions
        }

        result = run_exchange_portfolio(
            "2026-07-02",
            "2026-07-02",
            [Candidate("A", "2026-07-02", 1)],
            bars,
            PortfolioConfig(
                starting_capital=1000,
                allocation_pct=50,
                round_trip_cost_pct=0,
            ),
        )

        self.assertEqual(result["status"], "COMPLETE")
        self.assertTrue(result["calendar_verified"])

        trade = result["completed"][0]

        self.assertEqual(
            trade["entry_date"], "2026-07-06"
        )

        self.assertEqual(
            trade["exit_date"], "2026-07-10"
        )

        self.assertEqual(
            trade["holding_session"], 5
        )

        self.assertEqual(
            trade["outcome"], "TIME_EXIT"
        )

        self.assertEqual(
            result["final_equity"], 1000
        )

    def test_19_holiday_signal_rejected(self):
        with self.assertRaises(ValueError):
            run_exchange_portfolio(
                "2026-07-02",
                "2026-07-06",
                [Candidate("A", "2026-07-03", 1)],
                {},
            )

    def test_20_extension_signal_rejected(self):
        with self.assertRaises(ValueError):
            run_exchange_portfolio(
                "2026-07-02",
                "2026-07-02",
                [Candidate("A", "2026-07-06", 1)],
                {},
            )

    def test_21_missing_active_session_blocks(self):
        bars = {
            ("A", "2026-07-06"): Bar(
                "2026-07-06", 100, 100, 100, 100
            ),
        }

        result = run_exchange_portfolio(
            "2026-07-02",
            "2026-07-02",
            [Candidate("A", "2026-07-02", 1)],
            bars,
        )

        self.assertEqual(
            result["status"], "BLOCKED_DATA_GAP"
        )

        self.assertEqual(
            result["blockers"][0]["date"],
            "2026-07-07",
        )

        self.assertIsNone(result["final_equity"])

    def test_22_empty_candidate_window(self):
        result = run_exchange_portfolio(
            "2026-07-02",
            "2026-07-02",
            [],
            {},
        )

        self.assertEqual(result["status"], "COMPLETE")
        self.assertEqual(result["final_equity"], 7000)
        self.assertTrue(result["calendar_verified"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
