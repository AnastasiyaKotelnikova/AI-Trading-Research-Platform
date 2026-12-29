import json
from hashlib import sha256
from unittest import TestCase
from unittest.mock import patch
from app import research_provider_fixture_v2 as b

DAY = "2027-03-04"


def sample(scenario="clean", day=DAY):
    return dict(**b.fixture(day, scenario, fixture_mode=True), fixture_mode=True)


class ProviderFixtures(TestCase):
    def test_clean(self):
        args = sample()
        before = args["expected_acquisition"]
        result = b.review(**args)
        r = result["report"]
        self.assertEqual(r["ranked_symbols"], ["SIMB", "SIMA"])
        self.assertEqual(r["sectors"], {"SIMA":"NoDur", "SIMB":"Durbl"})
        self.assertEqual(r["acquisition_anchor"], before)
        self.assertEqual(r["native_status"], "V1_QUARANTINED")
        self.assertEqual(r["native_eligible_symbols"], [])
        self.assertEqual(r["operational_decision"], "BLOCKED")
        for k in r:
            if k.endswith(("_authorization", "_authorized", "_started", "_verified", "_valid", "_certified")):
                self.assertIs(r[k], False)
        self.assertEqual(b.replay(**args, expected_report=result["report_fingerprint"]), result)

    def test_history(self):
        with patch.object(b.v2, "_generate") as rank:
            r = b.review(**sample(day="2027-01-14"))["report"]
            self.assertEqual(r["fixture_status"], "SESSION_BLOCKED")
            self.assertEqual(r["history"]["SIMA"]["pending_sessions"], 33)
            rank.assert_not_called()

    def test_incomplete_ledger(self):
        with patch.object(b.v2, "_generate") as rank:
            r = b.review(**sample("incomplete"))["report"]
            self.assertEqual(set(r["quarantine"]["blocked_symbols"]), set(b.LISTINGS))
            rank.assert_not_called()

    def test_prior_use(self):
        r = b.review(**sample("prior_use"))["report"]
        self.assertEqual(r["reasons"]["SIMB"], "HISTORY_REVIEW_REQUIRED")
        self.assertIsNone(r["ranking"])

    def test_holdout(self):
        with self.assertRaises(ValueError):
            b.review(**sample("holdout"))

    def test_flat(self):
        r = b.review(**sample("flat"))["report"]
        self.assertEqual(r["fixture_status"], "NO_CANDIDATES")
        self.assertFalse(r["economic_session_valid"])

    def test_fixture_guard(self):
        for mode in (None, False, 1):
            with self.assertRaises(PermissionError):
                b.fixture(DAY, fixture_mode=mode)
            with self.assertRaises(PermissionError):
                b.review(**{**sample(), "fixture_mode":mode})

    def test_wrong_day(self):
        with self.assertRaises(ValueError):
            b.fixture("2027-01-04", fixture_mode=True)

    def test_ledger_change(self):
        args = sample()
        args["ledger"] += b" "
        with self.assertRaises(ValueError):
            b.review(**args)
        args["expected_ledger"] = sha256(args["ledger"]).hexdigest()
        with self.assertRaises(ValueError):
            b.review(**args)

    def test_recovery(self):
        args = sample()
        anchor = b.review(**args)["report_fingerprint"]
        files = args["bundle"]["artifacts"]
        key = next(k for k in files if k.startswith("acquisition_"))
        saved = files[key]
        files[key] += b" "
        with self.assertRaises(ValueError):
            b.replay(**args, expected_report=anchor)
        files[key] = saved
        self.assertEqual(b.replay(**args, expected_report=anchor)["report_fingerprint"], anchor)

    def test_anchor_swap(self):
        args = sample()
        args["expected_acquisition"] = "0"*64
        with self.assertRaises(ValueError):
            b.review(**args)

    def test_replay_swap(self):
        with self.assertRaises(ValueError):
            b.replay(**sample(), expected_report="0"*64)

    def test_wrong_bundle(self):
        args = sample()
        other = sample("flat")
        for key in ("bundle", "expected_acquisition"):
            args[key] = other[key]
        with self.assertRaises(ValueError):
            b.review(**args)

    def changed(self, kind):
        wire = b._wire(DAY, False)
        filings = wire["roster_inputs"]["sec_submissions"]
        if kind == "sector":
            filings["0000000101"]["content"] = filings["0000000101"]["content"].replace(b"2001", b"3571")
        elif kind == "missing":
            filings.pop("0000000303")
        else:
            page = next(p[0] for k,p in wire["responses_by_request"].items() if k.endswith(kind))
            payload = json.loads(page["body"])
            if kind == "actions":
                payload["corporate_actions"] = {"cash_dividends":[{
                    "id":"sim-div", "symbol":"SIMA", "ex_date":DAY, "rate":0.25,
                    "payable_date":"2027-03-30", "cusip":"synthetic-cusip",
                    "currency":"USD", "foreign":False}]}
            else:
                payload["bars"]["SIMA"][0]["v"] += 1
            page["body"] = b.v2._encode(payload)
        args = sample()
        args["bundle"] = b.workflow.assemble_research_acquisition(**wire)
        args["expected_acquisition"] = args["bundle"]["report_fingerprint"]
        with patch.object(b.v2, "_generate") as rank:
            with self.assertRaises(ValueError):
                b.review(**args)
            rank.assert_not_called()

    def test_rebuilt_action(self):
        self.changed("actions")

    def test_rebuilt_price_page(self):
        self.changed("bars")

    def test_missing_filing(self):
        self.changed("missing")

    def test_rebuilt_sector(self):
        self.changed("sector")
