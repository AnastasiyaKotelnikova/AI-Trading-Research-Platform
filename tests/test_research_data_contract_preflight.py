from datetime import datetime, date, timedelta, timezone
from dataclasses import replace
from hashlib import sha256
from unittest import TestCase
from unittest.mock import patch
from app import research_data_contract_preflight as gate
from app.research_universe import SecurityEvidence, SessionEvidence

DAY = date(2027, 1, 4)
CLOSE = datetime(2027, 1, 4, 21, tzinfo=timezone.utc)
READY = CLOSE + timedelta(minutes=20)
BLOB = b"synthetic input only"
KEY = sha256(BLOB).hexdigest()


def sample():
    s = SecurityEvidence("ID1", "ABC", "COMMON_STOCK", "NYSE", "Technology",
                         date(2020, 1, 1), None, DAY, READY, KEY, True, True, True, True)
    bar = SessionEvidence("ID1", DAY, READY, 100, 100, 100000, KEY)
    return dict(securities=[s], observations_by_security={"ID1": [bar]},
                signal_session=DAY, decision_at=READY, allowed_exchanges={"NASDAQ", "NYSE"},
                source_artifacts={KEY: BLOB}, fixture_mode=True)


class InputTests(TestCase):
    def setUp(self):
        self.kw = sample()
        self.s = self.kw["securities"][0]
        mock = patch.object(gate, "_close", return_value=CLOSE)
        mock.start()
        self.addCleanup(mock.stop)

    def reject(self, message, **changes):
        with self.assertRaisesRegex(ValueError, message):
            gate._prepare(**{**self.kw, **changes})

    def test_fixture_only(self):
        with self.assertRaises(PermissionError):
            gate.preflight_signals(**{**self.kw, "fixture_mode": 1})

    def test_boolean_flags(self):
        for name in gate.FLAGS:
            self.reject("booleans", securities=[replace(self.s, **{name: "False"})])

    def test_sector(self):
        for name in ("Unknown", " ", " n/A "):
            self.reject("sector", securities=[replace(self.s, sector=name)])

    def test_delay(self):
        self.reject("delay", decision_at=READY-timedelta(microseconds=1))

    def test_boundary(self):
        args, payload = gate._prepare(**self.kw)
        self.assertEqual(payload["earliest_sip_decision"], args["decision_at"].isoformat())

    def test_aware(self):
        self.reject("Timezone", decision_at=READY.replace(tzinfo=None))

    def test_exchanges(self):
        self.reject("exchange", allowed_exchanges={"NYSE", "NASDAQ", "OTC"})

    def test_mismatch(self):
        self.reject("source bytes", source_artifacts={KEY: BLOB+b"x"})

    def test_missing(self):
        self.reject("source bytes", source_artifacts={})

    def test_extra(self):
        self.reject("inventory", source_artifacts={KEY: BLOB, "x": b"x"})

    def test_identity(self):
        self.reject("identity", securities=[replace(self.s, ticker="abc")])
        self.reject("identity", securities=[self.s, replace(self.s, security_id="ID2")])

    def test_bar_identity(self):
        self.reject("Bar identity", securities=[replace(self.s, security_id="ID2")],
                    observations_by_security={"ID2": self.kw["observations_by_security"]["ID1"]})

    def test_exclusion_is_bound(self):
        kw = dict(self.kw, securities=[replace(self.s, delisting_date=DAY)])
        other = dict(kw, securities=[replace(self.s, delisting_date=DAY, sector="Utilities")])
        self.assertNotEqual(gate.protocol_fingerprint(gate._prepare(**kw)[1]),
                            gate.protocol_fingerprint(gate._prepare(**other)[1]))


class IntegratedTests(TestCase):
    def test_real_calendar_and_excluded_record(self):
        import exchange_calendars as xcals
        kw = sample()
        cal = xcals.get_calendar("XNYS", start="2026-07-01", end="2027-02-01")
        days = cal.sessions_in_range("2026-09-01", DAY.isoformat())[-50:]
        kw["observations_by_security"]["ID1"] = [
            SessionEvidence("ID1", d.date(), cal.session_close(d).to_pydatetime()
                            + timedelta(minutes=20), 50+i, 50+i, 100000, KEY)
            for i, d in enumerate(days)]
        kw["securities"].append(replace(kw["securities"][0], security_id="ID2",
                                         ticker="XYZ", delisting_date=DAY))
        report = gate.preflight_signals(**kw)
        a, b = report["universe_decisions"]
        self.assertTrue(a["eligible"])
        self.assertIn("DELISTED", b["reasons"])
        self.assertFalse(report["operational_data_contract_verified"])
        self.assertFalse(report["observation_clock_started"])
        self.assertEqual(report.pop("report_fingerprint"), gate.protocol_fingerprint(report))

    def test_real_early_close(self):
        self.assertEqual(gate._close(date(2026, 11, 27)),
                         datetime(2026, 11, 27, 18, tzinfo=timezone.utc))
