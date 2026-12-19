"""Acceptance tests for isolated prospective momentum signals."""

import unittest
from copy import deepcopy
from datetime import timedelta

import exchange_calendars as xcals

from app.research_prospective_signals import (
    generate_prospective_signals,
    PRICE_BASIS,
    LIQUIDITY_BASIS,
)

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
)

from app.research_prospective_evidence import (
    create_protocol_snapshot,
    append_evidence_record,
    verify_evidence_chain,
)

from tests.test_research_prospective_protocol import (
    ProspectiveProtocolAcceptance,
)


class ProspectiveSignalAcceptance(unittest.TestCase):

    def setUp(self):

        self.calendar = xcals.get_calendar(
            "XNYS",
            start="2026-07-01",
            end="2027-12-31",
        )

        self.session = "2027-01-04"

        self.sessions = [
            item.date().isoformat()
            for item in self.calendar.sessions_in_range(
                "2026-09-01",
                self.session,
            )[-50:]
        ]

        self.decision = (
            self.calendar.session_close(self.session)
            .to_pydatetime()
            + timedelta(minutes=60)
        ).isoformat()

        self.histories = {
            "AAA": self.history(),
        }

        self.universe = {
            "as_of": self.session,
            "available_at": self.decision,
            "symbols": ["AAA"],
        }

    def history(self, slope=1.0, base=20.0):

        return [
            {
                "session": session,
                "adjusted_close": base + index * slope,
                "raw_close": base + index * slope,
                "volume": 100_000,
                "available_at": (
                    self.calendar.session_close(session)
                    .to_pydatetime()
                    + timedelta(minutes=15)
                ).isoformat(),
            }
            for index, session in enumerate(self.sessions)
        ]

    def run_signals(self, **changes):

        arguments = {
            "histories": self.histories,
            "universe": self.universe,
            "signal_session": self.session,
            "decision_at": self.decision,
            "price_basis": PRICE_BASIS,
            "liquidity_basis": LIQUIDITY_BASIS,
            "fixture_mode": True,
        }

        arguments.update(changes)

        return generate_prospective_signals(**arguments)

    def add_symbol(self, symbol, slope=1.0):

        self.histories[symbol] = self.history(slope=slope)
        self.universe["symbols"].append(symbol)

    def reason(self):

        return self.run_signals()["assessments"][0]["reason"]

    def test_signal_01_eligible(self):

        result = self.run_signals()
        self.assertEqual(result["eligible_count"], 1)
        self.assertEqual(result["excluded_count"], 0)
        self.assertEqual(
            result["status"],
            "SYNTHETIC_SIGNALS_GENERATED",
        )

    def test_signal_02_fixture_required(self):

        with self.assertRaises(ValueError):
            self.run_signals(fixture_mode=False)

    def test_signal_03_adjusted_basis_required(self):

        with self.assertRaises(ValueError):
            self.run_signals(price_basis="RAW_CLOSE")

    def test_signal_04_liquidity_basis_required(self):

        with self.assertRaises(ValueError):
            self.run_signals(liquidity_basis="ADJUSTED_CLOSE")

    def test_signal_05_exact_momentum(self):

        result = self.run_signals()
        expected = 69.0 / 49.0 - 1.0
        self.assertAlmostEqual(
            result["candidates"][0]["score"],
            expected,
            places=14,
        )

    def test_signal_06_exact_sma20(self):

        result = self.run_signals()
        self.assertAlmostEqual(
            result["assessments"][0]["sma20"],
            59.5,
        )

    def test_signal_07_exact_sma50(self):

        result = self.run_signals()
        self.assertAlmostEqual(
            result["assessments"][0]["sma50"],
            44.5,
        )

    def test_signal_08_average_dollar_volume(self):

        result = self.run_signals()
        self.assertAlmostEqual(
            result["assessments"][0]["average_dollar_volume_20"],
            5_950_000.0,
        )

    def test_signal_09_price_below_minimum(self):

        self.histories["AAA"][-1]["raw_close"] = 4.99
        self.assertEqual(
            self.reason(),
            "PRICE_BELOW_MINIMUM",
        )

    def test_signal_10_price_boundary(self):

        self.histories["AAA"][-1]["raw_close"] = 5.0
        self.assertEqual(
            self.reason(),
            "STRATEGY_ELIGIBLE",
        )

    def test_signal_11_liquidity_below_minimum(self):

        for row in self.histories["AAA"]:
            row["raw_close"] = 10.0
            row["volume"] = 99_999

        self.assertEqual(
            self.reason(),
            "INSUFFICIENT_LIQUIDITY",
        )

    def test_signal_12_liquidity_boundary(self):

        for row in self.histories["AAA"]:
            row["raw_close"] = 10.0
            row["volume"] = 100_000

        self.assertEqual(
            self.reason(),
            "STRATEGY_ELIGIBLE",
        )

    def test_signal_13_zero_momentum(self):

        self.histories["AAA"] = self.history(slope=0.0)

        self.assertEqual(
            self.reason(),
            "NONPOSITIVE_MOMENTUM",
        )

    def test_signal_14_negative_momentum(self):

        self.histories["AAA"] = self.history(
            slope=-0.1,
            base=50.0,
        )

        self.assertEqual(
            self.reason(),
            "NONPOSITIVE_MOMENTUM",
        )

    def test_signal_15_trend_rejection(self):

        rows = self.histories["AAA"]

        for index, row in enumerate(rows):

            row["adjusted_close"] = (
                100.0 if index < 29
                else 20.0 + index - 29
            )

        self.assertEqual(
            self.reason(),
            "TREND_NOT_CONFIRMED",
        )

    def test_signal_16_adjusted_and_raw_separation(self):

        for row in self.histories["AAA"]:
            row["raw_close"] = 10.0

        result = self.run_signals()

        self.assertEqual(result["eligible_count"], 1)
        self.assertAlmostEqual(
            result["candidates"][0]["score"],
            69.0 / 49.0 - 1.0,
        )

    def test_signal_17_missing_session(self):

        self.histories["AAA"].pop(15)

        self.assertEqual(
            self.reason(),
            "INCOMPLETE_SESSION_HISTORY",
        )

    def test_signal_18_missing_symbol_history(self):

        self.histories = {}

        self.assertEqual(
            self.reason(),
            "INCOMPLETE_SESSION_HISTORY",
        )

    def test_signal_19_late_bar(self):

        self.histories["AAA"][-1]["available_at"] = (
            "2027-01-05T01:00:00+00:00"
        )

        self.assertEqual(
            self.reason(),
            "DATA_NOT_AVAILABLE_AT_DECISION",
        )

    def test_signal_20_before_close(self):

        close = self.calendar.session_close(
            self.session
        ).to_pydatetime()

        with self.assertRaises(ValueError):
            self.run_signals(
                decision_at=(
                    close - timedelta(minutes=1)
                ).isoformat(),
            )

    def test_signal_21_next_open_boundary(self):

        next_session = self.calendar.next_session(
            self.session
        )

        opening = self.calendar.session_open(
            next_session
        ).to_pydatetime()

        with self.assertRaises(ValueError):
            self.run_signals(
                decision_at=opening.isoformat(),
            )

    def test_signal_22_nonexchange_session(self):

        with self.assertRaises(ValueError):
            self.run_signals(signal_session="2027-01-03")

    def test_signal_23_naive_timestamp(self):

        with self.assertRaises(ValueError):
            self.run_signals(
                decision_at="2027-01-04T22:00:00"
            )

    def test_signal_24_future_universe(self):

        self.universe["available_at"] = (
            "2027-01-05T01:00:00+00:00"
        )

        with self.assertRaises(ValueError):
            self.run_signals()

    def test_signal_25_wrong_universe_date(self):

        self.universe["as_of"] = "2026-12-31"

        with self.assertRaises(ValueError):
            self.run_signals()

    def test_signal_26_duplicate_universe(self):

        self.universe["symbols"].append("AAA")

        with self.assertRaises(ValueError):
            self.run_signals()

    def test_signal_27_noncanonical_symbol(self):

        self.universe["symbols"] = ["aaa"]

        with self.assertRaises(ValueError):
            self.run_signals()

    def test_signal_28_outside_universe(self):

        self.histories["BBB"] = self.history()

        with self.assertRaises(ValueError):
            self.run_signals()

    def test_signal_29_duplicate_price_session(self):

        self.histories["AAA"].append(
            deepcopy(self.histories["AAA"][-1])
        )

        with self.assertRaises(ValueError):
            self.run_signals()

    def test_signal_30_invalid_numeric_values(self):

        for value in (
            float("nan"),
            float("inf"),
            -1.0,
            True,
            "100",
        ):

            with self.subTest(value=value):

                self.histories["AAA"][-1]["adjusted_close"] = value

                with self.assertRaises(ValueError):
                    self.run_signals()

    def test_signal_31_momentum_ranking(self):

        self.add_symbol("BBB", slope=2.0)

        result = self.run_signals()

        self.assertEqual(
            [row["symbol"] for row in result["candidates"]],
            ["BBB", "AAA"],
        )

        self.assertEqual(
            [row["rank"] for row in result["candidates"]],
            [1, 2],
        )

    def test_signal_32_tie_break(self):

        self.add_symbol("BBB")

        self.universe["symbols"].reverse()

        self.assertEqual(
            [
                row["symbol"]
                for row in self.run_signals()["candidates"]
            ],
            ["AAA", "BBB"],
        )

    def test_signal_33_future_prefix_invariance(self):

        original = self.run_signals()

        self.histories["AAA"].append({
            "session": "2027-01-05",
            "adjusted_close": 999_999.0,
            "raw_close": 999_999.0,
            "volume": 999_999_999,
            "available_at": "2027-01-05T22:00:00+00:00",
        })

        self.assertEqual(original, self.run_signals())

    def test_signal_34_order_invariance(self):

        self.add_symbol("BBB", slope=2.0)

        original = self.run_signals()

        self.universe["symbols"].reverse()

        self.histories = dict(
            reversed(list(self.histories.items()))
        )

        for rows in self.histories.values():
            rows.reverse()

        self.assertEqual(original, self.run_signals())

    def test_signal_35_input_isolation(self):

        original_histories = deepcopy(self.histories)
        original_universe = deepcopy(self.universe)

        result = self.run_signals()

        result["candidates"][0]["score"] = 999

        self.assertEqual(
            self.histories,
            original_histories,
        )

        self.assertEqual(
            self.universe,
            original_universe,
        )

        self.assertNotEqual(
            self.run_signals()["candidates"][0]["score"],
            999,
        )

    def test_signal_36_evidence_compatibility(self):

        fixture = ProspectiveProtocolAcceptance()
        fixture.setUp()

        snapshot = create_protocol_snapshot(
            fixture.protocol,
            snapshot_at="2026-12-01T12:00:00+00:00",
            fixture_mode=True,
        )

        result = self.run_signals()

        record = {
            "session": self.session,
            "captured_at": self.decision,
            "status": "CAPTURED",
            "source_artifacts": {
                "synthetic_signal_inputs":
                    result["input_fingerprint"],
            },
            "provider_provenance": "SYNTHETIC_PROVIDER",
            "candidates": result["candidates"],
            "corporate_action_status":
                "FIXTURE_NO_ACTIONS_DECLARED",
            "missing_reason": None,
        }

        records = append_evidence_record(
            snapshot,
            [],
            record,
            fixture_mode=True,
        )

        verified = verify_evidence_chain(
            snapshot,
            records,
            fixture_mode=True,
        )

        self.assertTrue(verified["chain_verified"])
        self.assertEqual(verified["record_count"], 1)

        self.assertEqual(
            records[0]["payload"]["candidates"],
            result["candidates"],
        )

    def test_signal_37_authorization_safeguards(self):

        result = self.run_signals()

        for field in AUTHORIZATION_FIELDS:
            self.assertIs(result[field], False)

        self.assertFalse(result["execution_authorized"])

        self.assertTrue(
            all(
                value is False
                for value in result["authorization_gates"].values()
            )
        )

        self.assertTrue(result["research_only"])

    def test_signal_38_next_session(self):

        result = self.run_signals()

        self.assertEqual(
            result["earliest_entry_session"],
            "2027-01-05",
        )

    def test_signal_39_input_fingerprint_changes(self):

        original = self.run_signals()

        self.histories["AAA"][0]["volume"] += 1

        updated = self.run_signals()

        self.assertNotEqual(
            original["input_fingerprint"],
            updated["input_fingerprint"],
        )

    def test_signal_40_candidate_contract(self):

        result = self.run_signals()

        candidate = result["candidates"][0]

        self.assertEqual(
            set(candidate),
            {"symbol", "rank", "score", "approved"},
        )

        self.assertIs(candidate["approved"], True)

        self.assertEqual(
            result["evidence_scope"],
            "SYNTHETIC_FIXTURE_ONLY",
        )

        self.assertIn(
            "CANDIDATE_APPROVAL_MEANS_FIXTURE_ELIGIBILITY_ONLY",
            result["limitations"],
        )


if __name__ == "__main__":
    unittest.main()
