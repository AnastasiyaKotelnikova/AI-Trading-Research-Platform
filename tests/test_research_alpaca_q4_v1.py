"""Offline first-signal acquisition integration. Only the two external trust boundaries are simulated."""
import json
from copy import deepcopy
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
DAY, local = clock["DAY"], clock["local"]



from datetime import date, datetime, timedelta
from app import research_alpaca_q4_v1 as bridge
from app.providers.alpaca import NY
from app.research_provider_fixture_v2 import LISTINGS, workflow

CAP = DAY+"T21:00:00+00:00"
q, ns, N, doc, anchor = (clock[k] for k in ("q","ns","N","doc","anchor"))


def inputs(snap, head, path):
    key = fp(dict(schema="O7A_SYNTHETIC_CHAIN_V1", snapshot_fingerprint=snap, head_fingerprint=head,
                  sequence=1, session=DAY, status="CAPTURED", captured_at=CAP))
    raw = {"query.tsq": b"synthetic-query", "reply.tsr": b"synthetic-reply"}
    query, reply = map(local.sha, raw.values())
    t = dict(scope="SYNTHETIC_TIMING_DECLARATION_ONLY", binding_sha256=key, query_sha256=query,
             reply_sha256=reply, capture_upper_utc=CAP, receipt_lower_utc=DAY+"T21:00:01.900Z",
             receipt_upper_utc=DAY+"T21:00:02.100Z", deadline_utc=DAY+"T21:02:00Z")
    ocsp = dict(method="OCSP_WITHOUT_NEXT_UPDATE_V2", trust_policy=tv.TRUST_POLICY_V2,
                binding_sha256=key, reply_sha256=reply, proof_sha256=local.sha(b"ocsp"))
    p = doc("O7_A_EVIDENCE_ASSURANCE_V1.json")
    d = dict(scope="SYNTHETIC_ASSURANCE_DECLARATIONS_ONLY", requested_level="LEVEL_1",
             binding_sha256=key, policy_fingerprint=fp(p),
             checks={**dict.fromkeys(p["common_requirements"], True),
                     **dict.fromkeys(p["level_2_additional_requirements"], False)})
    a = dict(requested_level="LEVEL_1", declarations=d, expected_declarations=fp(d),
             parent_policy=doc("O7_FREETSA_TRUST_POLICY_V1.json"),
             amendment=doc("O7_FREETSA_TRUST_POLICY_V2.json"), path=path,
             expected_snapshot_fingerprint=snap, expected_head_fingerprint=head,
             expected_binding_sha256=key, qualified_freetsa_proof=raw, timing=t, expected_timing=fp(t),
             revocation_evidence=ocsp, expected_revocation=fp(ocsp), revocation_bytes=b"ocsp", fixture_mode=True)
    l1 = q.parent.l1
    req = dict(scope=q.PURPOSE, purpose="PERSONAL_RESEARCH", level="LEVEL_1",
               policy_sha256=l1.POLICY_SHA, binding_sha256=key, declarations_fingerprint=fp(d),
               checks=dict.fromkeys(l1.policy()["additional_checks"], True), budget_usd=0)
    c = ns(CAP)
    sample = dict(start_utc_ns=c-N, end_utc_ns=c+3*N, start_monotonic_ns=N, end_monotonic_ns=5*N)
    ev = dict(**sample, scope=q.parent.clock.SCOPE, last_sync_utc_ns=c-10*N, stratum=5,
              leap=0, service_error=0, peer_error=0, running=True, source="time.windows.com,0x9",
              request_fingerprint=fp(req), binding_sha256=key)
    clock = dict(evidence=ev, expected_clock=fp(ev), request=req, expected_request=fp(req),
                 assurance_inputs=a, fixture_mode=True)
    e = dict(schema=q.parent.SCHEMA, policy_sha256=q.parent.SHA, clock_fingerprint=fp(ev),
             request_fingerprint=fp(req), binding_sha256=key, timing_fingerprint=fp(t),
             revocation_fingerprint=fp(ocsp), phase_offset_ns=1000, root_dispersion_ns=2*N)
    v = dict(clock_inputs=clock, evidence=e, expected_evidence=fp(e), fixture_mode=True)
    u = N//10
    env = dict(**sample, continuity_id="sim", capture_utc_ns=c, uncertainty_ns=u)
    r = dict(schema=local.SCHEMA, profile=q.PROFILE, policy_sha256=q.SHA,
             capture_binding_sha256=key, query_sha256=query, reply_sha256=reply,
             reply_byte_count=len(raw["reply.tsr"]), clock_fingerprint=local.fp(env), complete=True,
             uncertainty_method="SYNTHETIC_FIXED_BOUND_V1", continuity_id="sim",
             start_utc_ns=c, end_utc_ns=c+2*N, start_monotonic_ns=2*N, end_monotonic_ns=4*N,
             uncertainty_ns=u, lower_utc_ns=c+2*N-u, upper_utc_ns=c+2*N+u)
    result = dict(profile=q.PROFILE, purpose=q.PURPOSE, v1_inputs=v, record=r, envelope=env, fixture_mode=True)
    anchor(result)
    return result



def price(symbol, index):
    return round(50.0 + index * 0.10, 2) if symbol == "SIMA" else 75.0


def wire(days, offset, ex):
    dates = days[offset:offset+50]
    day = dates[-1]
    session = date.fromisoformat(day)
    close = ex.session_close(day).to_pydatetime()
    stamp = session.strftime("%m%d%Y") + "16:01"
    footer = f"File Creation Time: {stamp}||||\n"
    assets, issuers, filings = [], [], {}
    for symbol, (asset, cik, venue, sic, _) in LISTINGS.items():
        assets.append({"id": asset, "symbol": symbol, "exchange": venue,
                       "class": "us_equity", "status": "active"})
        issuers.append([cik, symbol, symbol, venue])
        content = dict(cik=cik, tickers=[symbol], exchanges=[venue], sic=sic)
        filings[str(cik).zfill(10)] = dict(content=v.legacy._encode(content),
                                           received_at=close + timedelta(minutes=6))
    roster = dict(
        nasdaq_bytes=("Symbol|Security Name|Market Category|ETF|Test Issue\n"
                      "SIMA|Synthetic A Common Stock|Q|N|N\n" + footer).encode(),
        other_bytes=("ACT Symbol|Security Name|Exchange|ETF|Test Issue\n"
                     "SIMB|Synthetic B Common Stock|N|N|N\n" + footer).encode(),
        alpaca_assets_bytes=v.legacy._encode(assets),
        sec_directory_bytes=v.legacy._encode(dict(fields=["cik","name","ticker","exchange"], data=issuers)),
        sec_submissions=filings, signal_session=session, session_close=close,
        decision_at=close + timedelta(hours=1),
        source_receipts={k: close + timedelta(minutes=5)
                         for k in ("nasdaq","other","alpaca_assets","sec_directory")})
    plan = workflow.prepare_research_acquisition_plan(roster_inputs=roster, fixture_mode=True)
    bars = {s: [] for s in LISTINGS}
    for index, d in enumerate(dates):
        t = datetime.combine(date.fromisoformat(d), datetime.min.time(), tzinfo=NY)
        for s in LISTINGS:
            value = price(s, index+offset)
            bars[s].append(dict(t=t.isoformat(), o=value, h=value+1, l=value-1,
                                c=value, v=200000))
    pages = {}
    for key, spec in plan["requests"].items():
        payload = {"bars": bars} if spec["kind"] == "bars" else {"corporate_actions": {}}
        payload["next_page_token"] = None
        pages[key] = [dict(method="GET", url=spec["url"], params=spec["params"],
                           requested_at=plan["earliest_request_at"],
                           received_at=(close + timedelta(minutes=35)).isoformat(),
                           http_status=200, body=v.legacy._encode(payload))]
    return dict(roster_inputs=roster, responses_by_request=pages, fixture_mode=True)



def setup(ctx):
    m = ctx["result"]["manifest"]
    days = m["warmup_sessions"] + m["evaluation_sessions"][:1]
    ex = v.pre.xcals.get_calendar("XNYS")
    bundles = {}
    for i, name in enumerate(("prestart", "first")):
        bundles[name] = workflow.assemble_research_acquisition(**wire(days, i, ex))
        ctx[name]["as_of"] = (ex.session_close(days[i+49])+timedelta(hours=1)).isoformat()
        for rows in ctx[name]["rows"].values():
            for row in rows:
                row["available_at"] = (ex.session_close(row["session"])+timedelta(minutes=35)).isoformat()
    events = {k: dict.fromkeys(days, "SYNTHETIC_NO_EVENT") for k in LISTINGS}
    args, securities, params = fixture(ctx)
    return dict(securities=securities, bundles=bundles, pins={k: b["report_fingerprint"] for k,b in bundles.items()},
                events=events, expected_events=fp(events), inputs=args), params


def fixture(ctx):
    m = ctx["result"]["manifest"]
    sessions = m["evaluation_sessions"]
    days = m["warmup_sessions"] + sessions
    securities, bars = [], {}
    originals = {}
    for key, (_, _, venue, _, sector) in LISTINGS.items():
        symbol = key
        prices = {d: price(symbol, i) for i, d in enumerate(days)}
        for d in sessions:
            bars[symbol, d] = Bar(d, *([prices[d]]*4))
        for name in ("prestart", "first"):
            for row in ctx[name]["rows"][key]:
                d, at = row["session"], row["available_at"]
                item = dict(security_id=key, session=d, available_at=at, raw_close=prices[d],
                            adjusted_close=prices[d], volume=200000)
                sec = dict(security_id=key, ticker=symbol, sector=sector, exchange=venue,
                    security_type="COMMON_STOCK", listing_date=days[0], delisting_date=None,
                    membership_date=d, available_at=at, test_issue=False, membership_verified=True,
                    identity_verified=True, sector_verified=True, corporate_actions_verified=True)
                base = dict(security=key, session=d, available_at=at)
                events = dict(base, coverage="COMPLETE_FIXTURE", ticker=symbol)
                sources = dict(identity=sec, raw_price=item, actions=events,
                    membership=dict(base, member=True, ticker=symbol, exchange=venue,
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
            if name == "first":
                securities.append(dict(sec, source_fingerprint=fp(sec)))
    for name in ("prestart", "first"):
        ctx[name+"_pin"] = fp(ctx[name])
    pack = dict(window=dict(deepcopy(ctx["first"]), as_of=CAP), originals=originals)
    plan = dict(profile=v.timing.PROFILE, binding=ctx["expected_pin"], snapshot=m["snapshot"],
        session=DAY, sequence=1, close_utc=clock["CLOSE"], cutoff_utc=DAY+"T21:05:00Z",
        next_open_utc="2027-03-18T13:30:00Z", required_sources=list(v.NAMES), scope_pin=ctx["scope_pin"])
    params = dict(bars=bars, market_prices={k: {d: round(100.0+i*step, 2)
        for i, d in enumerate(sessions)} for k, step in (("SPY", .05), ("QQQ", .08))},
        market_actions=(), market_action_status=ACTION_STATUS, price_basis=PRICE_BASIS,
        market_price_basis=PRICE_BASIS)
    params.update(expected_fixture_input_fingerprint=fixture_input_fingerprint(**params, fixture_mode=True),
                  expected_fee_configuration_fingerprint=FEE)
    return dict(pack=pack, plan=plan, expected_plan=fp(plan), context=ctx,
                action_status="FIXTURE_NO_ACTIONS_DECLARED", fixture_mode=True), securities, params


class Acquisition(TestCase):
    @classmethod
    def setUpClass(cls):
        ctx = runpy.run_path(str(HERE / "test_research_option_b_prestart_v2.py"))["example"]()
        cls.source, cls.params = setup(ctx)
        cls.args = cls.source["inputs"]
        path = Path(cls.enterClassContext(TemporaryDirectory())) / "full.synthetic.sqlite3"
        snap = cls.args["plan"]["snapshot"]
        db.initialize_capture_store(path=path, snapshot=ctx["result"]["snapshot"],
                                    expected_snapshot_fingerprint=snap, fixture_mode=True)
        built = bridge.prepare(**cls.source, fixture_mode=True)
        row, blobs = built["record"], built["artifacts"]
        head = db.capture_session(path=path, record=row, artifacts=blobs, expected_snapshot_fingerprint=snap,
                                  expected_head_fingerprint=None, fixture_mode=True)["head_fingerprint"]
        proof = dict(plan=cls.args["plan"], expected_plan=cls.args["expected_plan"],
                     timing=inputs(snap, head, path))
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
        cls.inputs = dict(path=path, expected_head=head, proofs={DAY: proof}, expected_link=built["link_pin"], fixture_mode=True)

    def setUp(self):
        self.src = deepcopy(self.source)
        self.b = deepcopy(self.inputs)
        self.a = self.src["inputs"]
        self.signer = self.enterContext(patch.object(tv, "verify_qualified_timestamp_metadata",
            return_value=dict(query_sha256=local.sha(b"synthetic-query"), reply_sha256=local.sha(b"synthetic-reply"),
                              signed_timestamp_utc=DAY+"T21:00:01Z", conservative_uncertainty_ms=501)))
        self.ocsp = self.enterContext(patch.object(tv, "verify_qualified_ocsp_without_next_update_v2",
            side_effect=lambda **k: dict(certificate_status_at_reference_verified=True,
                trust_policy=tv.TRUST_POLICY_V2, reference_utc=k["reference_utc"],
                response_sha256=local.sha(b"ocsp"), signed_expiry_established=False,
                request_nonce_binding_established=False, status_age_seconds=1, produced_age_seconds=1,
                operational_authorization=False)))

    def reject(self, msg):
        with self.assertRaisesRegex(ValueError, msg):
            bridge.prepare(**self.src, fixture_mode=True)

    def test_gate(self):
        with self.assertRaises(PermissionError):
            bridge.prepare(**self.src)
        with self.assertRaises(PermissionError):
            bridge.replay(**dict(self.b, fixture_mode=False), source=self.src)

    def test_original_bytes(self):
        artifacts = self.src["bundles"]["prestart"]["artifacts"]
        artifacts["roster_nasdaq"] += b" "
        self.reject("original-byte")

    def test_window_pin(self):
        self.src["pins"]["first"] = self.src["pins"]["prestart"]
        self.reject("anchor")

    def test_ledger(self):
        self.src["events"]["SIMB"].pop(DAY)
        self.src["expected_events"] = fp(self.src["events"])
        self.reject("event ledger")

    def test_event(self):
        self.src["events"]["SIMA"][DAY] = "SPLIT"
        self.src["expected_events"] = fp(self.src["events"])
        self.reject("event ledger")

    def test_held(self):
        ctx = self.a["context"]
        ctx["prestart"]["rows"]["SIMB"][0]["holdout"] = True
        ctx["prestart_pin"] = fp(ctx["prestart"])
        self.reject("Ineligible")

    def test_ticker(self):
        self.src["securities"][0]["ticker"] = "OTHER"
        self.reject("classification mismatch")

    def test_invented_request(self):
        self.a["request"] = {}
        self.reject("Wrong decision")

    def test_premature(self):
        ctx = self.a["context"]
        ctx["first"]["rows"]["SIMB"][-1]["available_at"] = DAY+"T20:34:59+00:00"
        ctx["first_pin"] = fp(ctx["first"])
        self.a["pack"]["window"] = deepcopy(ctx["first"])
        self.reject("Premature")

    def test_link(self):
        with self.assertRaisesRegex(ValueError, "link mismatch"):
            bridge.replay(**dict(self.b, expected_link=fp("wrong")), source=self.src)

    def raw(self):
        m = self.a["context"]["result"]["manifest"]
        return wire(m["warmup_sessions"]+[DAY], 1, v.pre.xcals.get_calendar("XNYS"))

    def test_early_request(self):
        raw = self.raw()
        raw["responses_by_request"]["0000_bars"][0]["requested_at"] = DAY+"T20:19:59Z"
        with self.assertRaisesRegex(ValueError, "chronology"):
            workflow.assemble_research_acquisition(**raw)

    def test_late_page(self):
        raw = self.raw()
        raw["responses_by_request"]["0000_actions"][0]["received_at"] = DAY+"T21:00:01Z"
        with self.assertRaisesRegex(ValueError, "chronology"):
            workflow.assemble_research_acquisition(**raw)

    def test_missing_page(self):
        raw = self.raw()
        page = raw["responses_by_request"]["0000_bars"][0]
        page["body"] = v.legacy._encode(dict(json.loads(page["body"]), next_page_token="more"))
        with self.assertRaisesRegex(ValueError, "pagination"):
            workflow.assemble_research_acquisition(**raw)

    def test_revised_price(self):
        raw = self.raw()
        page = raw["responses_by_request"]["0000_bars"][0]
        data = json.loads(page["body"])
        data["bars"]["SIMB"][3]["h"] += 1
        page["body"] = v.legacy._encode(data)
        b = workflow.assemble_research_acquisition(**raw)
        self.src["bundles"]["first"] = b
        self.src["pins"]["first"] = b["report_fingerprint"]
        self.reject("Revised shared bar")

    def test_timing(self):
        t = self.b["proofs"][DAY]["timing"]
        t["v1_inputs"]["evidence"]["phase_offset_ns"] = 100000001
        anchor(t)
        with self.assertRaisesRegex(ValueError, "Timing rejected"):
            bridge.replay(**self.b, source=self.src)

    def test_end_to_end(self):
        print("Checking both acquisitions, O7, Q4, SQLite and four Option B costs...", flush=True)
        before = self.b["path"].read_bytes()
        result = bridge.replay(**self.b, source=self.src, execution_inputs=self.params)
        r = result["report"]
        self.assertEqual(result["report_fingerprint"], fp(r))
        self.assertEqual(r["native_status"], "V1_QUARANTINED")
        self.assertEqual(r["link"], self.b["expected_link"])
        self.assertTrue(self.signer.called and self.ocsp.called)
        self.assertEqual(len(r["q4"]["execution"]), 64)
        self.assertEqual(len(r["q4"]["missing"]), 119)
        self.assertFalse(r["q4"]["coverage"])
        self.assertFalse(r["q4"]["quarantine_released"])
        self.assertIs(r["operational_authorization"], False)
        self.assertEqual(r["observation_count"], 0)
        self.assertEqual(before, self.b["path"].read_bytes())
