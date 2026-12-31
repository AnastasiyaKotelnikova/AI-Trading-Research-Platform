"""Synthetic Q4 integration. Only the two external trust boundaries are simulated."""
import json
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from app import research_evidence_integration_v2 as v
from app import research_timestamp_verification as tv
from app.research_benchmark_sensitivity import fixture_input_fingerprint
from app.research_option_b_execution_v2 import FEE
from app.research_fixed_evaluation import ACTION_STATUS, PRICE_BASIS
from app.research_prospective_evidence import EVIDENCE_SCOPE
from app.research_trade_execution import Bar

fp, db = v.fp, v.db
HERE = Path(__file__).resolve().parent
clock = runpy.run_path(str(HERE / "test_research_o7_timing_v1.py"))
DAY, CAP, local = clock["DAY"], clock["CAP"], clock["local"]


def fixture(ctx):
    m = ctx["result"]["manifest"]
    sessions = m["evaluation_sessions"]
    days = m["warmup_sessions"] + sessions
    securities, observations, bars = [], {}, {}
    originals = {}
    for key, symbol, sector in (("SIMA", "A", "Technology"), ("SIMB", "B", "Healthcare")):
        prices = {d: round(50.0+i*0.10, 2) if symbol == "A" else 75.0 for i, d in enumerate(days)}
        for d in sessions:
            bars[symbol, d] = Bar(d, *([prices[d]]*4))
        for name in ("prestart", "first"):
            history = []
            for row in ctx[name]["rows"][key]:
                d, at = row["session"], row["available_at"]
                item = dict(security_id=key, session=d, available_at=at, raw_close=prices[d],
                            adjusted_close=prices[d], volume=200000)
                sec = dict(security_id=key, ticker=symbol, sector=sector, exchange="NYSE",
                    security_type="COMMON_STOCK", listing_date=days[0], delisting_date=None,
                    membership_date=d, available_at=at, test_issue=False, membership_verified=True,
                    identity_verified=True, sector_verified=True, corporate_actions_verified=True)
                base = dict(security=key, session=d, available_at=at)
                events = dict(base, coverage="COMPLETE_FIXTURE", ticker=symbol)
                sources = dict(identity=sec, raw_price=item, actions=events,
                    membership=dict(base, member=True, ticker=symbol, exchange="NYSE",
                                    pagination_complete=True, delistings_retained=True),
                    classification=dict(base, sector=sector, security_type="COMMON_STOCK"),
                    revision=dict(base, revision=0, original=fp(item)),
                    adjustment=dict(base, actions=fp(events), reconciled=True, raw_close=prices[d],
                                    adjusted_close=prices[d]),
                    availability=dict(base, retained=True, permitted=True))
                row["sources"] = {k: fp(val) for k, val in sources.items()}
                if name == "first":
                    for val in sources.values():
                        originals[fp(val)] = json.dumps(val, sort_keys=True, separators=(",", ":"))
                history.append(dict(item, source_fingerprint=fp(item)))
            if name == "first":
                observations[key] = history
                securities.append(dict(sec, source_fingerprint=fp(sec)))
    for name in ("prestart", "first"):
        ctx[name+"_pin"] = fp(ctx[name])
    pack = dict(window=dict(deepcopy(ctx["first"]), as_of=CAP), originals=originals)
    request = v.legacy._decode_request(v.legacy._encode(dict(securities=securities,
        observations_by_security=observations, signal_session=DAY, decision_at=CAP,
        allowed_exchanges=["NASDAQ", "NYSE"])))
    plan = dict(profile=v.timing.PROFILE, binding=ctx["expected_pin"], snapshot=m["snapshot"],
        session=DAY, sequence=1, close_utc=clock["CLOSE"], cutoff_utc=DAY+"T20:05:00Z",
        next_open_utc="2027-03-18T13:30:00Z", required_sources=list(v.NAMES), scope_pin=ctx["scope_pin"])
    params = dict(bars=bars, market_prices={k: {d: round(100.0+i*step, 2)
        for i, d in enumerate(sessions)} for k, step in (("SPY", .05), ("QQQ", .08))},
        market_actions=(), market_action_status=ACTION_STATUS, price_basis=PRICE_BASIS,
        market_price_basis=PRICE_BASIS)
    params.update(expected_fixture_input_fingerprint=fixture_input_fingerprint(**params, fixture_mode=True),
                  expected_fee_configuration_fingerprint=FEE)
    return dict(request=request, pack=pack, plan=plan, expected_plan=fp(plan), context=ctx,
                action_status="FIXTURE_NO_ACTIONS_DECLARED", fixture_mode=True), params


class Q4(TestCase):
    @classmethod
    def setUpClass(cls):
        ctx = runpy.run_path(str(HERE / "test_research_option_b_prestart_v2.py"))["example"]()
        cls.args, cls.params = fixture(ctx)
        path = Path(cls.enterClassContext(TemporaryDirectory())) / "full.synthetic.sqlite3"
        snap = cls.args["plan"]["snapshot"]
        db.initialize_capture_store(path=path, snapshot=ctx["result"]["snapshot"],
                                    expected_snapshot_fingerprint=snap, fixture_mode=True)
        row, blobs, decision = v.prepare(**cls.args)
        head = db.capture_session(path=path, record=row, artifacts=blobs, expected_snapshot_fingerprint=snap,
                                  expected_head_fingerprint=None, fixture_mode=True)["head_fingerprint"]
        proof = dict(plan=cls.args["plan"], expected_plan=cls.args["expected_plan"],
                     timing=clock["inputs"](snap, head, path))
        ex = v.pre.xcals.get_calendar("XNYS")
        # Batch explicit gaps in the disposable fixture. Both chains undergo full validation.
        with db._connection(path, writable=True) as con:
            for i, day in enumerate(ctx["result"]["manifest"]["evaluation_sessions"][1:], 2):
                missing = dict(session=day, captured_at=ex.session_close(day).isoformat(),
                    status="MISSING", source_artifacts={}, provider_provenance=v.legacy.PROVIDER,
                    candidates=[], corporate_action_status="UNKNOWN", missing_reason="SYNTHETIC_GAP")
                payload = dict(missing, sequence=i, snapshot_fingerprint=snap,
                               previous_hash=head, evidence_scope=EVIDENCE_SCOPE)
                head = fp(payload)
                v._insert(con, missing, dict(payload=payload, record_fingerprint=head), {})
        cls.inputs = dict(path=path, expected_head=head, proofs={DAY: proof}, context=ctx, fixture_mode=True)

    def setUp(self):
        self.a = deepcopy(self.args)
        self.b = deepcopy(self.inputs)
        self.row = self.a["pack"]["window"]["rows"]["SIMB"][-1]
        self.signer = self.enterContext(patch.object(tv, "verify_qualified_timestamp_metadata",
            return_value=dict(query_sha256=local.sha(b"synthetic-query"), reply_sha256=local.sha(b"synthetic-reply"),
                              signed_timestamp_utc=DAY+"T20:01:01Z", conservative_uncertainty_ms=501)))
        self.ocsp = self.enterContext(patch.object(tv, "verify_qualified_ocsp_without_next_update_v2",
            side_effect=lambda **k: dict(certificate_status_at_reference_verified=True,
                trust_policy=tv.TRUST_POLICY_V2, reference_utc=k["reference_utc"],
                response_sha256=local.sha(b"ocsp"), signed_expiry_established=False,
                request_nonce_binding_established=False, status_age_seconds=1, produced_age_seconds=1,
                operational_authorization=False)))

    def test_history_override(self):
        with self.assertRaisesRegex(ValueError, "override"):
            v.replay(**self.b, execution_inputs={"declarations": {}})

    def test_changed_store(self):
        path = self.b["path"].with_name("changed.synthetic.sqlite3")
        path.write_bytes(self.b["path"].read_bytes())
        with db._connection(path, writable=True) as con:
            con.execute("UPDATE artifacts SET content=? WHERE name=?", (b"{}", v.PACK))
        with self.assertRaises(ValueError):
            v.replay(**dict(self.b, path=path))

    def test_execution(self):
        print("Checking SQLite replay, O7 timing and Option B V2 cost scenarios...", flush=True)
        before = self.b["path"].read_bytes()
        out = v.replay(**self.b, execution_inputs=self.params)
        r = out["report"]
        self.assertEqual(fp(r), out["report_fingerprint"])
        self.assertEqual(r["full_head"], self.b["expected_head"])
        self.assertNotEqual(r["full_head"], r["derived_head"])
        self.assertEqual(list(r["links"]), [DAY])
        self.assertEqual(len(r["missing"]), 119)
        self.assertFalse(r["coverage"])
        self.assertEqual(len(r["execution"]), 64)
        self.assertTrue(self.signer.called and self.ocsp.called)
        self.assertEqual(before, self.b["path"].read_bytes())
        for flag in ("operational_authorization", "native_qualification", "q4_qualified",
                     "quarantine_released", "trading_authorized", "observation_count"):
            self.assertFalse(r[flag])

    def test_gate(self):
        with self.assertRaises(PermissionError):
            v.replay(**dict(self.b, fixture_mode=False))
        with self.assertRaises(PermissionError):
            v.prepare(**dict(self.a, fixture_mode=False))

    def test_holdout(self):
        self.row["holdout"] = True
        with self.assertRaisesRegex(ValueError, "Ineligible"):
            v.prepare(**self.a)

    def test_quarantine(self):
        self.row["quarantined"] = True
        with self.assertRaisesRegex(ValueError, "Ineligible"):
            v.prepare(**self.a)

    def test_late(self):
        self.row["available_at"] = DAY+"T20:02:00Z"
        with self.assertRaisesRegex(ValueError, "Unavailable"):
            v.prepare(**self.a)

    def test_pagination(self):
        self.row["coverage"]["pagination_complete"] = False
        with self.assertRaisesRegex(ValueError, "Incomplete Q4"):
            v.prepare(**self.a)

    def test_reference(self):
        del self.row["sources"]["revision"]
        with self.assertRaisesRegex(ValueError, "fields"):
            v.prepare(**self.a)

    def test_price(self):
        items = self.a["request"]["observations_by_security"]["SIMB"]
        items[-1] = replace(items[-1], raw_close=77.0)
        with self.assertRaisesRegex(ValueError, "Price fingerprint"):
            v.prepare(**self.a)

    def test_identity(self):
        items = self.a["request"]["securities"]
        items[-1] = replace(items[-1], ticker="C")
        with self.assertRaisesRegex(ValueError, "Security fingerprint"):
            v.prepare(**self.a)

    def test_prior_anchor(self):
        orig = self.a["pack"]["originals"]
        ref = self.row["sources"]["actions"]
        orig[fp("changed")] = orig.pop(ref)
        self.row["sources"]["actions"] = fp("changed")
        with self.assertRaisesRegex(ValueError, "Changed shared"):
            v.prepare(**self.a)

    def test_source_bytes(self):
        self.a["pack"]["originals"][self.row["sources"]["classification"]] += " "
        with self.assertRaisesRegex(ValueError, "Source byte mismatch"):
            v.prepare(**self.a)

    def test_empty_events_rehashed(self):
        ref = self.row["sources"]["actions"]
        orig = self.a["pack"]["originals"]
        orig.pop(ref)
        orig[fp([])] = "[]"
        self.row["sources"]["actions"] = fp([])
        self.a["context"]["first"]["rows"]["SIMB"][-1]["sources"]["actions"] = fp([])
        with self.assertRaisesRegex(ValueError, "Source content mismatch"):
            v.prepare(**self.a)

    def test_proofs(self):
        with self.assertRaisesRegex(ValueError, "Proof inventory"):
            v.replay(**dict(self.b, proofs={}))

    def test_head(self):
        with self.assertRaises(ValueError):
            v.replay(**dict(self.b, expected_head=fp("another")))

    def test_prefix(self):
        t = self.b["proofs"][DAY]["timing"]
        t["v1_inputs"]["clock_inputs"]["assurance_inputs"]["expected_head_fingerprint"] = self.b["expected_head"]
        with self.assertRaisesRegex(ValueError, "Timing head"):
            v.replay(**self.b)

    def test_clock(self):
        t = self.b["proofs"][DAY]["timing"]
        t["v1_inputs"]["evidence"]["root_dispersion_ns"] = 2000000001
        clock["anchor"](t)
        with self.assertRaisesRegex(ValueError, "Timing rejected"):
            v.replay(**self.b)
