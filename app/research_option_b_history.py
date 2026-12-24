"""Offline Option B historical eligibility validation."""

from datetime import datetime

from app.research_calendar_option_b import build
from app.research_fixed_evaluation import xcals

PIN="cabfe197447212432ca067f0d04fbc6f56d5a584861a369996921b9c40bba90d"


def review(
    day,
    decision,
    rows,
    *,
    purpose,
    fixture_mode=False,
):
    if (
        fixture_mode is not True
        or purpose!="INDICATOR_INITIALIZATION"
    ):
        raise PermissionError(
            "Synthetic indicator initialization only"
        )

    c=build(fixture_mode=True)

    if c["calendar_fingerprint"]!=PIN:
        raise ValueError("Calendar drift")

    s=c["sessions"]
    i=s.index(day)

    window=(
        c["warmup_sessions"]+s
    )[i+1:i+51]

    if type(rows) is not list or len(rows)!=50:
        raise ValueError(
            "Require 50 ordered declarations"
        )

    ex=xcals.get_calendar("XNYS")

    def stamp(x):
        if type(x) is not str:
            raise ValueError("Missing timestamp")

        t=datetime.fromisoformat(x)

        if t.utcoffset() is None:
            raise ValueError("Time zone required")

        return t

    at=stamp(decision)

    if not (
        ex.session_close(day).to_pydatetime()
        <=at
        <ex.session_open(
            ex.next_session(day)
        ).to_pydatetime()
    ):
        raise ValueError("Outside decision window")

    for d,r in zip(window,rows):
        if (
            type(r) is not dict
            or set(r)!={
                "session",
                "available_at",
                "holdout",
                "independent",
            }
        ):
            raise ValueError(
                "Expected synthetic metadata only"
            )

        if (
            r["session"]!=d
            or r["holdout"] is not False
            or r["independent"] is not True
        ):
            raise ValueError(
                "Ineligible or unclassified session"
            )

        if not (
            ex.session_close(d).to_pydatetime()
            <=stamp(r["available_at"])
            <=at
        ):
            raise ValueError("Invalid availability")

    return dict(
        first=window[0],
        last=day,
        inspected_dates=sum(
            "2026-11-02"<=x<="2026-11-12"
            for x in window
        ),
        synthetic_only=True,
        access_authorized=False,
        operational_authorization=False,
    )

def capture_option_b(
    *,
    declarations,
    expected_digest,
    purpose,
    fixture_mode=False,
    **request
):
    """Explicit synthetic route with historical eligibility checks."""

    import json

    from app import research_prospective_capture_workflow as flow
    from app.research_calendar_option_b import digest

    if (
        fixture_mode is not True
        or purpose!="INDICATOR_INITIALIZATION"
    ):
        raise PermissionError(
            "Synthetic indicator initialization only"
        )

    payload={
        k:request[k]
        for k in (
            "signal_session",
            "decision_at",
            "histories",
            "universe",
        )
    }

    packet=json.loads(json.dumps(
        dict(
            inputs=payload,
            declarations=declarations,
            purpose=purpose,
            calendar=PIN,
        ),
        allow_nan=False,
    ))

    if digest(packet)!=expected_digest:
        raise ValueError("History binding mismatch")

    data=packet["inputs"]
    flags=packet["declarations"]
    histories=data["histories"]
    symbols=data["universe"]["symbols"]

    if (
        type(histories) is not dict
        or not histories
        or type(flags) is not dict
        or type(symbols) is not list
        or len(symbols)!=len(histories)
        or set(symbols)!=set(histories)
        or set(flags)!=set(histories)
    ):
        raise ValueError("Symbol inventory mismatch")

    for symbol,bars in histories.items():
        labels=flags[symbol]

        if (
            type(bars) is not list
            or type(labels) is not dict
            or len(labels)!=50
        ):
            raise ValueError(
                "Incomplete eligibility inventory"
            )

        rows=[]

        for bar in bars:
            day=bar["session"]
            label=labels.get(day)

            if (
                type(label) is not dict
                or set(label)!={"independent","holdout"}
            ):
                raise ValueError(
                    "Missing or invalid classification"
                )

            rows.append(dict(
                session=day,
                available_at=bar["available_at"],
                **label,
            ))

        review(
            data["signal_session"],
            data["decision_at"],
            rows,
            purpose=purpose,
            fixture_mode=True,
        )

    result=flow.capture_generated_session(
        **(request|data),
        fixture_mode=True,
    )

    return dict(
        capture=result,
        history_digest=expected_digest,
        synthetic_only=True,
        operational_authorization=False,
        independent_evidence_verified=False,
    )

def replay_option_b(
    *,
    declarations,
    expected_digest,
    session,
    path,
    expected_snapshot_fingerprint,
    expected_head_fingerprint,
    fixture_mode=False,
):
    """Revalidate synthetic history against persisted capture inputs."""

    import json

    from app import research_prospective_capture_workflow as flow
    from app.research_calendar_option_b import digest

    if fixture_mode is not True:
        raise PermissionError("Synthetic replay only")

    anchors=dict(
        path=path,
        expected_snapshot_fingerprint=expected_snapshot_fingerprint,
        expected_head_fingerprint=expected_head_fingerprint,
        fixture_mode=True,
    )

    replay=flow.replay_capture_workflow(**anchors)

    if replay["signal_replay_verified"] is not True:
        raise ValueError("Signal replay failed")

    saved=flow.read_capture_artifact(
        **anchors,
        session=session,
        name="signal_inputs",
    )

    original=json.loads(saved)

    if original["signal_session"]!=session:
        raise ValueError("Replay session mismatch")

    data={
        k:original[k]
        for k in (
            "signal_session",
            "decision_at",
            "histories",
            "universe",
        )
    }

    packet=dict(
        inputs=data,
        declarations=declarations,
        purpose="INDICATOR_INITIALIZATION",
        calendar=PIN,
    )

    if digest(packet)!=expected_digest:
        raise ValueError("Persisted history binding mismatch")

    histories=data["histories"]
    symbols=data["universe"]["symbols"]

    if (
        type(declarations) is not dict
        or type(histories) is not dict
        or not histories
        or type(symbols) is not list
        or len(symbols)!=len(histories)
        or set(histories)!=set(declarations)
        or set(symbols)!=set(histories)
    ):
        raise ValueError("Replay symbol inventory mismatch")

    for symbol,bars in histories.items():

        labels=declarations[symbol]

        if (
            type(labels) is not dict
            or len(labels)!=50
            or type(bars) is not list
        ):
            raise ValueError("Incomplete replay declarations")

        rows=[]

        for bar in bars:

            day=bar["session"]
            label=labels.get(day)

            if (
                type(label) is not dict
                or set(label)!={"independent","holdout"}
            ):
                raise ValueError("Invalid replay classification")

            rows.append(dict(
                session=day,
                available_at=bar["available_at"],
                **label,
            ))

        review(
            session,
            data["decision_at"],
            rows,
            purpose="INDICATOR_INITIALIZATION",
            fixture_mode=True,
        )

    return dict(
        status="SYNTHETIC_HISTORY_REPLAY_VERIFIED",
        signal_replay_verified=True,
        history_digest=expected_digest,
        session=session,
        replay_fingerprint=replay["replay_fingerprint"],
        record_count=replay["record_count"],
        synthetic_only=True,
        independent_evidence_verified=False,
        operational_authorization=False,
        access_authorized=False,
    )
