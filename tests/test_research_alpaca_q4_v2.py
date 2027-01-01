"""Rolling synthetic acceptance. Only timestamp and OCSP responses are simulated."""
from copy import deepcopy
from datetime import timedelta
import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from app import research_alpaca_q4_v2 as rolling
from app import research_timestamp_verification as tv
from app.research_prospective_evidence import EVIDENCE_SCOPE

here = Path(__file__).resolve().parent
base = runpy.run_path(str(here/"test_research_alpaca_q4_v1.py"))
v, fp, db = rolling.q4, rolling.fp, rolling.q4.db
q, ns, N, doc, anchor, local = (base[k] for k in ("q","ns","N","doc","anchor","local"))
workflow = base["workflow"]


def later(ctx, seq, ex):
    m = ctx["result"]["manifest"]
    days = m["warmup_sessions"] + m["evaluation_sessions"]
    dates = days[seq:seq+50]
    day = dates[-1]
    close = ex.session_close(day)
    tmp = deepcopy(ctx)
    window = tmp["first"]
    window["as_of"] = (close+timedelta(hours=1)).isoformat()
    for rows in window["rows"].values():
        for d, row in zip(dates, rows, strict=True):
            row.update(session=d, available_at=(ex.session_close(d)+timedelta(minutes=35)).isoformat())
    args, securities, _ = base["fixture"](tmp)
    plan = dict(args["plan"], sequence=seq, session=day, close_utc=close.isoformat(),
                cutoff_utc=(close+timedelta(minutes=65)).isoformat(),
                next_open_utc=ex.session_open(ex.next_session(day)).isoformat())
    bundle = workflow.assemble_research_acquisition(**base["wire"](days, seq, ex))
    events = {k: dict.fromkeys(dates, "SYNTHETIC_NO_EVENT") for k in base["LISTINGS"]}
    return dict(bundle=bundle, pin=bundle["report_fingerprint"], events=events, expected_events=fp(events),
                securities=securities, pack=dict(args["pack"], window=window), plan=plan, expected_plan=fp(plan))


def inputs(snap, head, path, day, seq):
    cap = day+'T21:00:00+00:00'
    key = fp(dict(schema="O7A_SYNTHETIC_CHAIN_V1", snapshot_fingerprint=snap, head_fingerprint=head,
                  sequence=seq, session=day, status="CAPTURED", captured_at=cap))
    raw = {"query.tsq": day.encode()+b"-query", "reply.tsr": day.encode()+b"-reply"}
    query, reply = map(local.sha, raw.values())
    t = dict(scope="SYNTHETIC_TIMING_DECLARATION_ONLY", binding_sha256=key, query_sha256=query,
             reply_sha256=reply, capture_upper_utc=cap, receipt_lower_utc=day+"T21:00:01.900Z",
             receipt_upper_utc=day+"T21:00:02.100Z", deadline_utc=day+"T21:02:00Z")
    ocsp = dict(method="OCSP_WITHOUT_NEXT_UPDATE_V2", trust_policy=tv.TRUST_POLICY_V2,
                binding_sha256=key, reply_sha256=reply, proof_sha256=local.sha(day.encode()+b"-ocsp"))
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
             revocation_evidence=ocsp, expected_revocation=fp(ocsp), revocation_bytes=day.encode()+b"-ocsp", fixture_mode=True)
    l1 = q.parent.l1
    req = dict(scope=q.PURPOSE, purpose="PERSONAL_RESEARCH", level="LEVEL_1",
               policy_sha256=l1.POLICY_SHA, binding_sha256=key, declarations_fingerprint=fp(d),
               checks=dict.fromkeys(l1.policy()["additional_checks"], True), budget_usd=0)
    c = ns(cap)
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


class Rolling(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ctx = runpy.run_path(str(here/"test_research_option_b_prestart_v2.py"))["example"]()
        first, cls.params = base["setup"](ctx)
        cls.ctx = ctx
        m = ctx["result"]["manifest"]
        days = m["evaluation_sessions"]
        cls.a, cls.b, cls.gap, cls.c = days[:4]
        cls.ex = ex = v.pre.xcals.get_calendar("XNYS")
        snap = m["snapshot"]
        path = Path(cls.enterClassContext(TemporaryDirectory()))/"rolling.synthetic.sqlite3"
        db.initialize_capture_store(path=path, snapshot=ctx["result"]["snapshot"],
            expected_snapshot_fingerprint=snap, fixture_mode=True)
        sources, links, proofs = {}, {}, {}
        head = None
        print("Building captures 1, 2 and 4, with explicit gaps...", flush=True)
        for seq, day in enumerate(days, 1):
            if seq in (1, 2, 4):
                if seq == 1:
                    built = rolling.first.prepare(**first, fixture_mode=True)
                    source = first["inputs"]
                else:
                    source = sources[day] = later(ctx, seq, ex)
                    built = rolling.prepare_later(context=ctx, source=source, fixture_mode=True)
                links[day] = built["link_pin"]
                head = db.capture_session(path=path, record=built["record"], artifacts=built["artifacts"],
                    expected_snapshot_fingerprint=snap, expected_head_fingerprint=head,
                    fixture_mode=True)["head_fingerprint"]
                proofs[day] = dict(plan=source["plan"], expected_plan=source["expected_plan"],
                                   timing=inputs(snap, head, path, day, seq))
            else:
                row = dict(session=day, captured_at=ex.session_close(day).isoformat(), status="MISSING",
                    source_artifacts={}, provider_provenance=v.legacy.PROVIDER, candidates=[],
                    corporate_action_status="UNKNOWN", missing_reason="SYNTHETIC_GAP")
                payload = dict(row, sequence=seq, snapshot_fingerprint=snap, previous_hash=head,
                               evidence_scope=EVIDENCE_SCOPE)
                head = fp(payload)
                with db._connection(path, writable=True) as con:
                    v._insert(con, row, dict(payload=payload, record_fingerprint=head), {})
        cls.args = dict(initial=first, later=sources, proofs=proofs, expected_links=links,
                        path=path, expected_head=head, fixture_mode=True)

    def setUp(self):
        self.kw = deepcopy(self.args)
        self.src = self.kw["later"][self.b]

    def test_gate(self):
        with self.assertRaises(PermissionError):
            rolling.prepare_later(context=self.ctx, source=self.src)
        with self.assertRaises(PermissionError):
            rolling.replay(**dict(self.kw, fixture_mode=False))

    def test_missing_proof(self):
        del self.kw["proofs"][self.b]
        with self.assertRaisesRegex(ValueError, "inventory"):
            rolling.replay(**self.kw)

    def test_gap_injection(self):
        self.kw["later"][self.gap] = self.src
        with self.assertRaisesRegex(ValueError, "inventory"):
            rolling.replay(**self.kw)

    def test_omit_capture(self):
        for field in ("later", "expected_links", "proofs"):
            del self.kw[field][self.c]
        with self.assertRaisesRegex(ValueError, "SQLite acquisition"):
            rolling.replay(**self.kw)

    def test_cross_session(self):
        self.kw["proofs"][self.b] = self.kw["proofs"][self.c]
        with self.assertRaisesRegex(ValueError, "Plan association"):
            rolling.replay(**self.kw)

    def reject(self, msg):
        with self.assertRaisesRegex(ValueError, msg):
            rolling.prepare_later(context=self.ctx, source=self.src, fixture_mode=True)

    def test_rehashed_event(self):
        self.src["events"]["SIMB"].pop(self.b)
        self.src["expected_events"] = fp(self.src["events"])
        self.reject("event ledger")

    def test_roster(self):
        self.src["securities"].pop()
        self.reject("roster")

    def test_shifted_window(self):
        self.src["bundle"] = self.kw["later"][self.c]["bundle"]
        self.src["pin"] = self.src["bundle"]["report_fingerprint"]
        self.reject("schedule")

    def test_holdout(self):
        self.src["pack"]["window"]["rows"]["SIMB"][-1]["holdout"] = True
        self.reject("Ineligible")

    def test_link(self):
        self.kw["expected_links"][self.b] = self.kw["expected_links"][self.a]
        with self.assertRaisesRegex(ValueError, "link mismatch"):
            rolling.replay(**self.kw)

    def test_changed_high(self):
        m = self.ctx["result"]["manifest"]
        wire = base["wire"](m["warmup_sessions"]+m["evaluation_sessions"], 2, self.ex)
        page = wire["responses_by_request"]["0000_bars"][0]
        data = json.loads(page["body"])
        data["bars"]["SIMB"][4]["h"] += 1
        page["body"] = v.legacy._encode(data)
        b = workflow.assemble_research_acquisition(**wire)
        self.src.update(bundle=b, pin=b["report_fingerprint"])
        with self.assertRaisesRegex(ValueError, "Revised shared bar"):
            rolling.replay(**self.kw)

    def trust(self):
        def signed(**kw):
            day = kw["query"][:10].decode()
            self.assertEqual(kw["reply"], day.encode()+b"-reply")
            return dict(query_sha256=local.sha(kw["query"]), reply_sha256=local.sha(kw["reply"]),
                        signed_timestamp_utc=day+"T21:00:01Z", conservative_uncertainty_ms=501)
        self.enterContext(patch.object(tv, "verify_qualified_timestamp_metadata", side_effect=signed))
        self.enterContext(patch.object(tv, "verify_qualified_ocsp_without_next_update_v2",
            side_effect=lambda **k: dict(certificate_status_at_reference_verified=True,
                trust_policy=tv.TRUST_POLICY_V2, reference_utc=k["reference_utc"],
                response_sha256=local.sha(k["response"]), signed_expiry_established=False,
                request_nonce_binding_established=False, status_age_seconds=1, produced_age_seconds=1,
                operational_authorization=False)))

    def test_second_timing(self):
        self.trust()
        t = self.kw["proofs"][self.b]["timing"]
        t["v1_inputs"]["evidence"]["phase_offset_ns"] = 100000001
        anchor(t)
        with self.assertRaisesRegex(ValueError, "Timing rejected"):
            rolling.replay(**self.kw)

    def test_end_to_end(self):
        self.trust()
        print("Checking three prefixes, missing sessions and Option B V2...", flush=True)
        before = self.kw["path"].read_bytes()
        result = rolling.replay(**self.kw, execution_inputs=self.params)
        r = result["report"]
        self.assertEqual(result["report_fingerprint"], fp(r))
        self.assertEqual(r["links"], self.kw["expected_links"])
        self.assertEqual(set(r["q4"]["links"]), {self.a,self.b,self.c})
        self.assertEqual(len(r["q4"]["missing"]),117)
        self.assertIn(self.gap, r["q4"]["missing"])
        self.assertFalse(r["q4"]["coverage"])
        self.assertEqual(len(r["q4"]["execution"]),64)
        self.assertEqual(r["native_status"],"V1_QUARANTINED")
        self.assertFalse(r["operational_authorization"])
        self.assertEqual(r["observation_count"],0)
        self.assertEqual(before, self.kw["path"].read_bytes())
