"""Synthetic per-security history adapter, preserving V1 checks."""
from app.research_option_b_history_v2 import review
from app.research_option_b_evidence_v2 import _anchor
from app.research_prospective_protocol import protocol_fingerprint

def review_security_history(replay, labels, expected, bars, *, result, expected_pin, candidate, candidate_pin, binding, binding_pin, consumers, consumers_pin, root, fixture_mode=False):
    """Require one externally anchored classification per security and session."""
    if fixture_mode is not True:
        raise PermissionError("Synthetic fixtures only")
    _anchor(expected)
    if type(labels) is not dict or protocol_fingerprint(labels) != expected:
        raise ValueError("History anchor mismatch")
    requests = replay["signal_requests"]
    captured = [r["payload"]["session"] for r in replay["records"]
                if r["payload"]["status"] == "CAPTURED"]
    if not captured or set(labels) != set(captured) or set(requests) != set(captured):
        raise ValueError("History session inventory mismatch")
    if len(captured) != len(set(captured)):
        raise ValueError("Duplicate captured session")
    reports = {}
    for day in captured:
        reports[day] = {}
        req = requests[day]
        histories = req["observations_by_security"]
        identities = {s.security_id: s.ticker for s in req["securities"]}
        if (req["signal_session"].isoformat() != day or not histories
                or len(identities) != len(req["securities"])
                or type(labels[day]) is not dict
                or set(labels[day]) != set(histories) or set(histories) != set(identities)):
            raise ValueError("History identity mismatch")
        for security, observations in histories.items():
            flags = labels[day][security]
            if type(flags) is not dict or len(flags) != 50 or len(observations) != 50:
                raise ValueError("Expected 50 history declarations")
            rows = []
            for obs in observations:
                d = obs.session.isoformat()
                item = flags.get(d)
                if (obs.security_id != security or type(item) is not dict
                        or set(item) != {"independent", "holdout"}):
                    raise ValueError("Invalid security or history label")
                bar = bars.get((identities[security], d))
                if bar is not None and float(bar.close) != float(obs.raw_close):
                    raise ValueError("Historical close mismatch")
                rows.append(dict(session=d, available_at=obs.available_at.isoformat(), **item))
            reports[day][security] = review(
                day, req["decision_at"].isoformat(), rows,
                result=result, expected_pin=expected_pin,
                candidate=candidate, candidate_pin=candidate_pin,
                binding=binding, binding_pin=binding_pin,
                consumers=consumers, consumers_pin=consumers_pin,
                root=root, purpose="INDICATOR_INITIALIZATION",
                fixture_mode=True)

    manifest = dict(
        version="Q2_OPTION_B_SECURITY_HISTORY_V2",
        binding=expected_pin,
        historical_declarations=expected,
        reports=reports,
        synthetic_only=True,
        actual_historical_eligibility_verified=False,
        corporate_action_reconciliation_verified=False,
        execution_integrated=False,
        operational_authorization=False,
        observation_clock_started=False,
        trading_authorized=False)
    return dict(
        manifest=manifest,
        history_fingerprint=protocol_fingerprint(manifest))
