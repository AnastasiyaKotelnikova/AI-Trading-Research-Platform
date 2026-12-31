"""Restricted Future-Only O7. Offline synthetic replay only."""
from app import research_q1_timing_v2 as q1
from app.research_prospective_protocol import AUTHORIZATION_FIELDS, protocol_fingerprint as fp

PROFILE = "FUTURE_ONLY_O7_PERSONAL_V1"
ARTIFACT = "o7_decision_v1.json"
PASS = "SYNTHETIC_O7_TIMING_PASS"
ns = q1.parent._ns


def require(condition):
    if not condition:
        raise ValueError("Invalid O7 evidence")


def _schedule(plan, context, decision):
    from app.research_option_b_prestart_v2 import review_prestart
    from app.research_fixed_evaluation import xcals
    require(context["fixture_mode"] is True)
    pre = review_prestart(**context)["report"]
    require(pre["fixture_status"] == "SYNTHETIC_CONTINUITY_MATCH"
            and pre["binding"] == plan["binding"] and pre["scope"] == plan["scope_pin"]
            and pre["quarantine_released"] is False and pre["q2_closed"] is False)
    require(ns(context["first"]["as_of"]) <= ns(decision["decided_at"]))
    manifest = context["result"]["manifest"]
    days = manifest["evaluation_sessions"]
    day = plan["session"]
    require(len(days) == 120 and days[plan["sequence"] - 1] == day
            and manifest["snapshot"] == plan["snapshot"])
    calendar = xcals.get_calendar("XNYS")
    require(ns(calendar.session_close(day).isoformat()) == ns(plan["close_utc"])
            and ns(calendar.session_open(calendar.next_session(day)).isoformat())
            == ns(plan["next_open_utc"]))


def _evaluate(out, plan, expected_plan, decision, timing, context):
    require(type(plan) is dict and set(plan) == {
        "profile", "binding", "snapshot", "session", "sequence", "close_utc",
        "cutoff_utc", "next_open_utc", "required_sources", "scope_pin"})
    require(fp(plan) == expected_plan and plan["profile"] == PROFILE)
    for key in ("binding", "snapshot", "scope_pin"):
        require(q1.parent.binding._digest(plan[key]) != "0"*64)
    names = plan["required_sources"]
    require(type(names) is list and names and all(type(k) is str and k.strip() == k and k
            for k in names) and names == sorted(set(names)) and ARTIFACT not in names)
    seq = plan["sequence"]
    require(type(seq) is int and 1 <= seq <= 120)
    _schedule(plan, context, decision)
    close, cutoff, opening = (ns(plan[k]) for k in ("close_utc", "cutoff_utc", "next_open_utc"))
    require(close < cutoff <= opening)
    require(type(decision) is dict and set(decision) == {
        "plan", "decided_at", "candidates", "sources"} and decision["plan"] == expected_plan)
    require(type(timing) is dict and timing["fixture_mode"] is True
            and timing["profile"] == q1.PROFILE and timing["purpose"] == q1.PURPOSE)
    a = timing["v1_inputs"]["clock_inputs"]["assurance_inputs"]
    require(a["expected_snapshot_fingerprint"] == plan["snapshot"])
    # Rebuild Q1 from inputs. Never accept a caller-supplied pass report.
    parent = q1.review(**timing)
    q1._check(parent, (q1.PASS, "QUARANTINE"), q1.local.fp)
    require(parent["policy_sha256"] == q1.SHA and parent["scope"] == "OFFLINE_SYNTHETIC_ONLY"
            and parent["independent_utc_verified"] is False and parent["native_qualification"] is False)
    limits = q1.policy()["limits"]
    m = parent["metrics"]
    require(len(limits) == 8 and set(m) == set(limits)
            and all(type(v) is int and v >= 0 for v in m.values()))
    store = q1.parent.binding._store(path=a["path"], expected_snapshot_fingerprint=plan["snapshot"],
        expected_head_fingerprint=a["expected_head_fingerprint"], fixture_mode=True)
    row = store["records"][-1]["payload"]
    head = fp(row)
    require(head == a["expected_head_fingerprint"] and row["status"] == "CAPTURED"
            and row["session"] == plan["session"] and seq == row["sequence"]
            and row["snapshot_fingerprint"] == plan["snapshot"]
            and row["corporate_action_status"] in ("FIXTURE_ACTIONS_RECORDED", "FIXTURE_NO_ACTIONS_DECLARED"))
    manifest = dict(schema="O7A_SYNTHETIC_CHAIN_V1", snapshot_fingerprint=plan["snapshot"],
                    head_fingerprint=head, sequence=seq, session=row["session"],
                    status=row["status"], captured_at=row["captured_at"])
    require(fp(manifest) == parent["binding_sha256"] == a["expected_binding_sha256"])
    artifacts = row["source_artifacts"]
    sources = decision["sources"]
    require(type(sources) is dict and set(sources) == set(names)
            and set(artifacts) == set(names) | {ARTIFACT}
            and artifacts[ARTIFACT] == fp(decision)
            and fp(row["candidates"]) == fp(decision["candidates"]))
    at = ns(decision["decided_at"])
    capture = ns(row["captured_at"])
    require(capture == timing["envelope"]["capture_utc_ns"])
    reasons = set(parent["reasons"])
    reasons.update(k for k in limits if m[k] > limits[k])
    if parent["fixture_decision"] == "QUARANTINE":
        reasons.add("PARENT_QUARANTINE")
    for name in names:
        source = sources[name]
        require(type(source) is dict and set(source) == {"sha256", "available_at"}
                and source["sha256"] == artifacts[name])
        if ns(source["available_at"]) > at:
            reasons.add("INPUT_UNAVAILABLE")
    if not close <= at <= capture:
        reasons.add("DECISION_ORDER")
    upper = capture + m["capture_to_signed_upper_ns"]
    if upper >= cutoff or upper >= opening:
        reasons.add("SIGNED_TOO_LATE")
    out.update(fixture_decision="QUARANTINE" if reasons else PASS, reasons=sorted(reasons),
               plan_pin=expected_plan, decision_pin=fp(decision), binding_sha256=fp(manifest),
               parent_report=parent["report_fingerprint"], metrics=m, signed_upper_ns=upper)


def review(*, plan=None, expected_plan=None, decision=None, timing=None, context=None, fixture_mode=False):
    if fixture_mode is not True:
        raise PermissionError("Synthetic fixtures only")
    out = dict.fromkeys(AUTHORIZATION_FIELDS, False)
    out.update(profile=PROFILE, scope="OFFLINE_SYNTHETIC_ONLY", fixture_decision="REJECT",
               reasons=["INVALID_OR_MISSING_EVIDENCE"], actual_assurance_level=None,
               independent_receipt_time_verified=False, independent_utc_verified=False,
               actual_clock_verified=False, native_qualification=False, level_2_qualified=False,
               actual_availability_verified=False, q2_closed=False, quarantine_released=False,
               eligible=False, ranking_credit=False, operational_authorization=False,
               observation_clock_started=False, observation_count=0, budget_usd=0)
    try:
        _evaluate(out, plan, expected_plan, decision, timing, context)
    except (ValueError, LookupError, TypeError, OSError, OverflowError, AttributeError, RuntimeError):
        pass
    return dict(report=out, report_fingerprint=fp(out))
