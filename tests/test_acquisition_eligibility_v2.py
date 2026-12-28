import json
from hashlib import sha256
from unittest import TestCase
from unittest.mock import patch
from app import research_acquisition_eligibility_v2 as v2

DAY = "2027-03-04"


def case(name="clean", day=DAY):
    raw = v2.fixture(day, name, fixture_mode=True)
    return dict(source=raw, expected_source=sha256(raw).hexdigest(), fixture_mode=True)


class SyntheticTests(TestCase):
    def test_rank_and_replay(self):
        args = case()
        result = v2.review(**args)
        r = result["report"]
        self.assertEqual(r["ranked_symbols"], ["SIMB", "SIMA"])
        self.assertEqual(r["fixture_status"], "SYNTHETIC_RANKED")
        self.assertEqual(v2.replay(**args, expected_report=result["report_fingerprint"]), result)
        self.assertFalse(r["economic_session_valid"])
        self.assertFalse(r["economic_acceptance"])
        for k in r:
            if k.endswith(("_authorized", "_authorization", "_started", "_verified", "_certified")):
                self.assertIs(r[k], False)

    def test_permit_required(self):
        for mode in (False, 1, None):
            with self.assertRaises(PermissionError):
                v2.review(**{**case(), "fixture_mode":mode})

    def blocked(self, scenario, reason, day=DAY):
        with patch.object(v2, "_generate") as engine:
            r = v2.review(**case(scenario, day))["report"]
            engine.assert_not_called()
        self.assertEqual(r["fixture_status"], "SESSION_BLOCKED")
        self.assertEqual(r["reasons"]["SIMB"], reason)
        self.assertIsNone(r["ranking"])
        self.assertIs(r["economic_session_valid"], False)
        return r

    def test_sector(self):
        self.blocked("missing_sector", "SECTOR_UNRESOLVED")

    def test_identity(self):
        self.blocked("unknown_identity", "IDENTITY_UNRESOLVED")

    def test_unsupported(self):
        r = self.blocked("unsupported", "CORPORATE_ACTION_QUARANTINE")
        self.assertEqual(r["quarantine"]["blocked_symbols"], ("SIMB",))
        self.assertFalse(r["quarantine"]["blocked_batches"])

    def test_ambiguous_event(self):
        r = self.blocked("unresolved_action", "CORPORATE_ACTION_QUARANTINE")
        self.assertEqual(r["quarantine"]["blocked_batches"], ("SIMB",))

    def test_missing_day(self):
        r = self.blocked("incomplete", "CORPORATE_ACTION_QUARANTINE")
        self.assertEqual(r["quarantine"]["blocked_batches"], ("SIMA", "SIMB"))

    def test_prior_use(self):
        self.blocked("prior_use", "HISTORY_REVIEW_REQUIRED")

    def test_opening_session(self):
        r = self.blocked("clean", "HISTORY_REVIEW_REQUIRED", "2027-01-14")
        self.assertEqual(r["history"]["SIMA"]["pending_sessions"], 33)

    def test_holdout(self):
        with self.assertRaises(ValueError):
            v2.review(**case("holdout"))

    def test_empty(self):
        r = v2.review(**case("flat"))["report"]
        self.assertEqual(r["fixture_status"], "NO_CANDIDATES")
        self.assertFalse(r["economic_session_valid"])

    def test_reanchored_change(self):
        data = json.loads(case()["source"])
        for field, value in (("decision","2027-03-05T12:00:00Z"), ("operational_authorization",True)):
            raw = v2._encode({**data,field:value})
            with self.assertRaises(ValueError):
                v2.review(raw, expected_source=sha256(raw).hexdigest(), fixture_mode=True)

    def test_price_substitution(self):
        data = json.loads(case()["source"])
        data["records"]["SIMA"]["bars"][0]["close"] += 1
        raw = v2._encode(data)
        with self.assertRaises(ValueError):
            v2.review(raw, expected_source=sha256(raw).hexdigest(), fixture_mode=True)

    def test_missing_source(self):
        with self.assertRaises(ValueError):
            v2.review(**{**case(),"source":b""})

    def test_recovery(self):
        args = case()
        anchor = v2.review(**args)["report_fingerprint"]
        with self.assertRaises(ValueError):
            v2.replay(**case("flat"), expected_report=anchor)
        with patch.object(v2, "_generate", side_effect=RuntimeError("interrupted")):
            with self.assertRaises(RuntimeError):
                v2.replay(**args, expected_report=anchor)
        self.assertEqual(v2.replay(**args, expected_report=anchor)["report_fingerprint"], anchor)

    def test_ranking_contamination(self):
        args = case()
        bad = v2.review(**args)["report"]["ranking"]
        bad["candidates"][0]["symbol"] = "SIMX"
        with patch.object(v2, "_generate", return_value=bad), self.assertRaises(ValueError):
            v2.review(**args)


class NativeTests(TestCase):
    def test_native_acquisition_stays_closed(self):
        from tests.test_research_prospective_capture_workflow import AcquisitionIntegrationAcceptance
        f = AcquisitionIntegrationAcceptance()
        self.addCleanup(f.doCleanups)
        f.setUp()
        bundle = f.execute(f.responses(events={}))
        args = dict(expected_source=bundle["report_fingerprint"], benchmark_symbols=("AAA",),
                    open_positions={"fixture": ["CCC"]}, fixture_mode=True)
        with patch.object(v2, "_generate") as engine:
            r = v2.review_v1(bundle, **args)["report"]
            self.assertEqual(r["fixture_status"], "V1_QUARANTINED")
            q = r["quarantine"]["report"]["decision"]
            self.assertIn("AAA", q["blocked_benchmarks"])
            self.assertIn("fixture", q["blocked_portfolios"])
            engine.assert_not_called()
        key = next(iter(bundle["artifacts"]))
        original = bundle["artifacts"][key]
        bundle["artifacts"][key] += b"x"
        with self.assertRaises(ValueError):
            v2.review_v1(bundle, **args)
        bundle["artifacts"][key] = original
        self.assertEqual(v2.review_v1(bundle, **args)["report"], r)
