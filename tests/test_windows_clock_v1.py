from unittest import TestCase
from unittest.mock import patch
from app import research_windows_clock_v1 as w
from app import research_clock_evidence as clock


class ClockTests(TestCase):
    def test_diagnostics(self):
        with patch.object(w, "windows", side_effect=AssertionError):
            w.self_test()

    def test_fixture_limits_match(self):
        self.assertEqual((w.AGE, w.DELTA), (clock.FIXTURE_LIMITS["age_ns"],
                                          clock.FIXTURE_LIMITS["elapsed_difference_ns"]))

    def test_read_only_commands(self):
        self.assertEqual(w.sample(lambda k:"STATE : 1 STOPPED")["diagnostic"], "BLOCKED")
        with patch.object(w, "windows", side_effect=PermissionError("Denied")):
            self.assertIn("Denied", w.panel())

    def test_escaped_failure(self):
        with patch.object(w,"windows",side_effect=OSError("<script>")):
            html = w.panel()
        self.assertIn("&lt;script&gt;",html)
        self.assertNotIn("<script>",html)
        self.assertIn("Local check blocked",html)

    def test_display(self):
        with patch.object(w,"inspect_local",return_value=dict(diagnostic="LOCAL_SYNC_REPORTED",
                          reasons=[], captured_utc="sample", peer_auth_display="NoAuth")):
            html = w.panel()
        for s in ("Local sync reported","NoAuth","Operations BLOCKED","unverified"):
            self.assertIn(s, html)

    def test_mode(self):
        with self.assertRaises(PermissionError):
            w.review_with_clock(fixture_mode=1)

    def test_veto_matrix(self):
        for passed in (True, False):
            for running in (True, False):
                parent = dict(fixture_decision="SYNTHETIC_CHECKS_PASSED" if passed else "BLOCKED",
                              reasons=[], operational_authorization=False,
                              actual_clock_verified=False, observation_clock_started=False,
                              actual_assurance_level=None, report_fingerprint="fixture")
                local = dict(diagnostic="LOCAL_SYNC_REPORTED" if running else "BLOCKED",
                             reasons=[] if running else ["SERVICE_STOPPED"])
                with patch.object(clock,"review",return_value=parent), patch.object(
                        w,"inspect_local",return_value=local):
                    r = w.review_with_clock(fixture_mode=True)
                self.assertEqual(r["diagnostic"]=="LOCAL_SYNC_REPORTED", passed and running)
                self.assertEqual(r["operational_decision"],"BLOCKED")
                self.assertFalse(r["evidence_accepted"])
                self.assertFalse(r["actual_clock_verified"])
                self.assertEqual(r.pop("report_fingerprint"), clock.fp(r))

    def test_unsafe_parent(self):
        with patch.object(clock,"review",return_value=dict(operational_authorization=True)):
            with self.assertRaises(PermissionError):
                w.review_with_clock(fixture_mode=True)
