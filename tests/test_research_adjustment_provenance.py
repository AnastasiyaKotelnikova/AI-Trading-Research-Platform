"""Targeted O7-A synthetic adjustment provenance acceptance."""

import unittest
from dataclasses import replace
from datetime import date, datetime, timezone
from decimal import Decimal as D

from app.research_universe import SessionEvidence
from app.research_corporate_actions import CorporateAction

from app.research_adjustment_provenance import (
    ActionEvidence,
    ActionCoverage,
    validate_adjustments,
)


SESSIONS = (
    date(2026, 12, 14),
    date(2026, 12, 15),
    date(2026, 12, 16),
)

DECISION = datetime(
    2026, 12, 16, 22, tzinfo=timezone.utc
)

LATE = datetime(
    2026, 12, 17, 22, tzinfo=timezone.utc
)

KNOWN = datetime(
    2026, 12, 14, 22, tzinfo=timezone.utc
)

SID = "SECURITY-A"

BAR_HASH = "a" * 64
ACTION_HASH = "b" * 64
COVERAGE_HASH = "c" * 64


class AdjustmentAcceptance(unittest.TestCase):

    def rows(self, raw=(100, 100, 100), adjusted=None):
        if adjusted is None:
            adjusted = raw

        return tuple(
            SessionEvidence(
                security_id=SID,
                session=session,
                available_at=datetime(
                    session.year,
                    session.month,
                    session.day,
                    21, 30,
                    tzinfo=timezone.utc,
                ),
                raw_close=r,
                adjusted_close=a,
                volume=1000000,
                source_fingerprint=BAR_HASH,
            )
            for session, r, a in zip(
                SESSIONS, raw, adjusted
            )
        )

    def coverage(self, **changes):
        values = dict(
            security_id=SID,
            start_session=SESSIONS[0],
            end_session=SESSIONS[-1],
            available_at=DECISION,
            source_fingerprint=COVERAGE_HASH,
            complete=True,
        )
        values.update(changes)
        return ActionCoverage(**values)

    def action(
        self,
        kind="STOCK_SPLIT",
        value="2",
        effective="2026-12-15",
        event_id="EVENT-1",
        **changes,
    ):
        action = CorporateAction(
            event_id=event_id,
            symbol="A",
            kind=kind,
            effective_date=effective,
            value=D(value),
            payment_date=(
                "2026-12-30"
                if kind == "CASH_DIVIDEND"
                else None
            ),
            verified=True,
        )

        values = dict(
            security_id=SID,
            action=action,
            available_at=KNOWN,
            source_fingerprint=ACTION_HASH,
        )

        values.update(changes)

        return ActionEvidence(**values)

    def validate(self, **changes):
        values = dict(
            security_id=SID,
            observations=self.rows(),
            actions=(),
            coverage=self.coverage(),
            completed_sessions=SESSIONS,
            signal_session=SESSIONS[-1],
            decision_at=DECISION,
            fixture_mode=True,
        )

        values.update(changes)

        return validate_adjustments(**values)

    def test_01_no_actions(self):
        result = self.validate()

        self.assertEqual(
            [r.factor for r in result],
            [D("1")] * 3,
        )

    def test_02_forward_split(self):
        result = self.validate(
            observations=self.rows(
                (100, 50, 52),
                (50, 50, 52),
            ),
            actions=(self.action(),),
        )

        self.assertEqual(result[0].factor, D("0.5"))
        self.assertEqual(result[0].adjusted_close, D("50"))
        self.assertEqual(result[1].factor, D("1"))

    def test_03_reverse_split(self):
        result = self.validate(
            observations=self.rows(
                (20, 100, 105),
                (100, 100, 105),
            ),
            actions=(self.action(value="0.2"),),
        )

        self.assertEqual(result[0].factor, D("5"))

    def test_04_cash_dividend(self):
        result = self.validate(
            observations=self.rows(
                (100, 98, 99),
                (98, 98, 99),
            ),
            actions=(
                self.action(
                    kind="CASH_DIVIDEND",
                    value="2",
                ),
            ),
        )

        self.assertEqual(result[0].factor, D("0.98"))

    def test_05_multiple_adjustments(self):
        result = self.validate(
            observations=self.rows(
                (100, 50, 49),
                (49, 49, 49),
            ),
            actions=(
                self.action(),
                self.action(
                    kind="CASH_DIVIDEND",
                    value="1",
                    effective="2026-12-16",
                    event_id="EVENT-2",
                ),
            ),
        )

        self.assertEqual(result[0].factor, D("0.49"))
        self.assertEqual(result[1].factor, D("0.98"))
        self.assertEqual(
            result[0].event_ids,
            ("EVENT-1", "EVENT-2"),
        )

    def test_06_future_effective_action_excluded(self):
        result = self.validate(
            actions=(
                self.action(effective="2026-12-17"),
            ),
        )

        self.assertTrue(
            all(r.factor == D("1") for r in result)
        )

    def test_07_future_adjustment_leakage_rejected(self):
        with self.assertRaises(ValueError):
            self.validate(
                observations=self.rows(
                    adjusted=(50, 50, 50)
                ),
                actions=(
                    self.action(effective="2026-12-17"),
                ),
            )

    def test_08_late_action_rejected(self):
        with self.assertRaises(ValueError):
            self.validate(
                actions=(
                    self.action(available_at=LATE),
                ),
            )

    def test_09_invalid_action_fingerprint(self):
        with self.assertRaises(ValueError):
            self.validate(
                actions=(
                    self.action(source_fingerprint="invalid"),
                ),
            )

    def test_10_incorrect_adjusted_price(self):
        with self.assertRaises(ValueError):
            self.validate(actions=(self.action(),))

    def test_11_duplicate_action_rejected(self):
        event = self.action()

        with self.assertRaises(ValueError):
            self.validate(actions=(event, event))

    def test_12_wrong_security_identity(self):
        with self.assertRaises(ValueError):
            self.validate(
                actions=(
                    self.action(security_id="SECURITY-B"),
                ),
            )

    def test_13_raw_price_preserved(self):
        rows = self.rows(
            (100, 50, 52),
            (50, 50, 52),
        )

        result = self.validate(
            observations=rows,
            actions=(self.action(),),
        )

        self.assertEqual(
            [r.raw_close for r in result],
            [D("100"), D("50"), D("52")],
        )

        self.assertEqual(rows[0].raw_close, 100)

    def test_14_deterministic_reconstruction(self):
        rows = self.rows(
            (100, 50, 49),
            (49, 49, 49),
        )

        actions = (
            self.action(),
            self.action(
                kind="CASH_DIVIDEND",
                value="1",
                effective="2026-12-16",
                event_id="EVENT-2",
            ),
        )

        first = self.validate(
            observations=rows,
            actions=actions,
        )

        second = self.validate(
            observations=tuple(reversed(rows)),
            actions=tuple(reversed(actions)),
        )

        self.assertEqual(first, second)

    def test_15_incomplete_action_coverage(self):
        with self.assertRaises(ValueError):
            self.validate(
                coverage=self.coverage(complete=False),
            )

    def test_16_missing_coverage(self):
        with self.assertRaises(ValueError):
            self.validate(coverage=None)

    def test_17_fixture_mode_required(self):
        with self.assertRaises(ValueError):
            self.validate(fixture_mode=False)

    def test_18_late_coverage_rejected(self):
        with self.assertRaises(ValueError):
            self.validate(
                coverage=self.coverage(available_at=LATE),
            )

    def test_19_incomplete_history_rejected(self):
        with self.assertRaises(ValueError):
            self.validate(observations=self.rows()[:-1])

    def test_20_invalid_dividend_factor(self):
        with self.assertRaises(ValueError):
            self.validate(
                actions=(
                    self.action(
                        kind="CASH_DIVIDEND",
                        value="100",
                    ),
                ),
            )

    def test_21_mixed_same_session_actions(self):
        with self.assertRaises(ValueError):
            self.validate(
                actions=(
                    self.action(),
                    self.action(
                        kind="CASH_DIVIDEND",
                        value="1",
                        event_id="EVENT-2",
                    ),
                ),
            )

    def test_22_duplicate_observation(self):
        rows = self.rows()

        with self.assertRaises(ValueError):
            self.validate(
                observations=rows + (rows[0],),
            )

    def test_23_late_observation(self):
        rows = list(self.rows())

        rows[0] = replace(
            rows[0],
            available_at=LATE,
        )

        with self.assertRaises(ValueError):
            self.validate(observations=rows)

    def test_24_provenance_retained(self):
        result = self.validate(
            observations=self.rows(
                (100, 50, 52),
                (50, 50, 52),
            ),
            actions=(self.action(),),
        )

        self.assertEqual(
            set(result[0].source_fingerprints),
            {BAR_HASH, ACTION_HASH, COVERAGE_HASH},
        )

        self.assertEqual(
            result[0].event_ids,
            ("EVENT-1",),
        )

    def test_25_nonpositive_price_rejected(self):
        with self.assertRaises(ValueError):
            self.validate(
                observations=self.rows(
                    raw=(0, 100, 100),
                ),
            )

    def test_26_invalid_coverage_fingerprint(self):
        with self.assertRaises(ValueError):
            self.validate(
                coverage=self.coverage(
                    source_fingerprint="invalid",
                ),
            )

    def test_27_action_newer_than_coverage(self):
        with self.assertRaises(ValueError):
            self.validate(
                coverage=self.coverage(
                    available_at=KNOWN,
                ),
                actions=(
                    self.action(
                        available_at=DECISION,
                    ),
                ),
            )

    def test_28_insufficient_coverage_window(self):
        with self.assertRaises(ValueError):
            self.validate(
                coverage=self.coverage(
                    start_session=SESSIONS[1],
                ),
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
