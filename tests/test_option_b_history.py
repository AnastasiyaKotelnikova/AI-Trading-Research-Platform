from app.research_option_b_history import (
    review,build,xcals
)


def test_history():
    c=build(fixture_mode=True)
    s=c["sessions"]
    ex=xcals.get_calendar("XNYS")

    def close(d):
        return ex.session_close(d).isoformat()

    def sample(i):
        w=(c["warmup_sessions"]+s)[i+1:i+51]

        return dict(
            day=s[i],
            decision=s[i]+"T22:00:00Z",
            purpose="INDICATOR_INITIALIZATION",
            fixture_mode=True,
            rows=[
                dict(
                    session=d,
                    available_at=close(d),
                    independent=True,
                    holdout=False,
                )
                for d in w
            ],
        )

    for i in range(9):
        r=review(**sample(i))

        assert r["inspected_dates"]==8-i
        assert r["synthetic_only"] is True
        assert r["access_authorized"] is False
        assert r["operational_authorization"] is False

    print("Rolling overlap progression PASS 9/9")

    assert review(**sample(0))["first"]=="2026-11-03"

    print("First rolling window PASS")

    for change in [
        dict(holdout=True),
        dict(holdout=None),
        dict(independent=1),
        dict(session="2026-10-30"),
        dict(session=s[1]),
        dict(available_at="2027-01-14T22:00:01Z"),
        dict(available_at="2026-11-03T20:59:00Z"),
        dict(available_at="2026-11-03T22:00:00"),
    ]:
        a=sample(0)
        a["rows"][0].update(change)
        reject(a)

    print("Historical input rejection PASS 8/8")

    for change in [
        dict(purpose="TRAINING"),
        dict(fixture_mode=False),
        dict(rows=[]),
        dict(decision="2027-01-14T20:59:00Z"),
        dict(decision="2027-01-15T14:30:00Z"),
    ]:
        reject(sample(0)|change)

    print("Purpose and timing rejection PASS 5/5")

    a=sample(0)
    del a["rows"][0]["holdout"]
    reject(a)

    print("Missing holdout declaration rejection PASS")


def reject(a):
    try:
        review(**a)
    except (ValueError,PermissionError):
        return

    raise AssertionError("Unexpected acceptance")

def test_capture_option_b():
    from unittest.mock import patch
    from copy import deepcopy

    from app import research_prospective_capture_workflow as flow

    from app.research_option_b_history import (
        capture_option_b,
        PIN,
    )

    from app.research_calendar_option_b import digest

    c=build(fixture_mode=True)

    day=c["sessions"][0]

    days=c["warmup_sessions"][1:]+[day]

    ex=xcals.get_calendar("XNYS")

    symbols=["SIMA","SIMB"]

    data=dict(
        signal_session=day,
        decision_at=day+"T22:00:00Z",
        universe=dict(
            as_of=day,
            available_at=day+"T21:20:00Z",
            symbols=symbols,
        ),
        histories={
            x:[
                dict(
                    session=d,
                    available_at=ex.session_close(d).isoformat(),
                    adjusted_close=30+i,
                    raw_close=30+i,
                    volume=200000,
                )
                for i,d in enumerate(days)
            ]
            for x in symbols
        },
    )

    flags={
        x:{
            d:dict(
                independent=True,
                holdout=False,
            )
            for d in days
        }
        for x in symbols
    }

    packet=dict(
        inputs=data,
        declarations=flags,
        calendar=PIN,
        purpose="INDICATOR_INITIALIZATION",
    )

    def run(p,anchor=None):
        return capture_option_b(
            **p["inputs"],
            purpose=p["purpose"],
            declarations=p["declarations"],
            expected_digest=anchor or digest(p),
            path=None,
            expected_head_fingerprint="head",
            expected_snapshot_fingerprint="snap",
            corporate_action_status="SYNTHETIC",
            fixture_mode=True,
        )

    with patch.object(
        flow,"capture_generated_session"
    ) as entry:

        for case in (
            "holdout",
            "missing",
            "late",
            "rebound",
            "extra",
            "purpose",
            "duplicate",
        ):
            p=deepcopy(packet)

            labels=p["declarations"]["SIMB"]
            bars=p["inputs"]["histories"]["SIMB"]

            if case=="holdout":
                labels[days[0]]["holdout"]=True

            if case=="missing":
                del labels[days[0]]

            if case=="late":
                bars[0]["available_at"]=day+"T22:01:00Z"

            if case=="rebound":
                bars[0]["volume"]+=1

            if case=="extra":
                labels[days[0]]["available_at"]="forged"

            if case=="purpose":
                p["purpose"]="TRAINING"

            if case=="duplicate":
                bars[1]=bars[0]

            try:
                run(
                    p,
                    digest(packet)
                    if case=="rebound"
                    else None,
                )
            except (PermissionError,ValueError):
                print("Rejected:",case)
            else:
                raise AssertionError(case)

        entry.assert_not_called()

    print("Pre-capture rejection PASS 7/7")

    execution=dict(
        minimum_price=5,
        minimum_average_dollar_volume=1000000,
        liquidity_lookback=20,
        entry_delay_sessions=1,
    )

    store=dict(
        head_fingerprint="head",
        snapshot=dict(
            payload=dict(
                protocol=dict(
                    execution=execution
                )
            )
        ),
    )

    with patch.object(
        flow,
        "verify_capture_store",
        return_value=store,
    ), patch.object(
        flow,
        "capture_session",
        return_value=dict(
            head_fingerprint="new",
            record_count=1,
        ),
    ) as write:

        out=run(packet)

        write.assert_called_once()

        assert out["capture"]["signals"]["universe_count"]==2
        assert out["history_digest"]==digest(packet)
        assert out["operational_authorization"] is False
        assert out["independent_evidence_verified"] is False

    print("Native synthetic signal generation PASS")
    print("Capture handoff PASS")
    print("Historical input binding PASS")
    print("Operational restrictions PASS")
    print("Database storage simulated")

def test_persistent_option_b_history():

    from tempfile import TemporaryDirectory
    from pathlib import Path
    from copy import deepcopy
    import json

    from app.research_option_b_history import (
        capture_option_b,
        replay_option_b,
        PIN,
    )

    from app.research_calendar_option_b import digest

    from app.research_prospective_capture import (
        initialize_capture_store,
    )

    from app.research_prospective_evidence import (
        create_protocol_snapshot,
    )

    from tests import test_research_prospective_protocol as pt

    c=build(fixture_mode=True)

    day=c["sessions"][0]

    days=c["warmup_sessions"][1:]+[day]

    calendar=xcals.get_calendar("XNYS")

    fixture=pt.ProspectiveProtocolAcceptance()

    try:
        fixture.setUp()
        protocol=deepcopy(fixture.protocol)
    finally:
        fixture.doCleanups()

    protocol["evaluation"].update(
        start="2027-01-14",
        end="2027-07-08",
        minimum_sessions=120,
        extended_sessions=120,
    )

    snapshot=create_protocol_snapshot(
        protocol,
        snapshot_at="2026-12-24T18:00:00+00:00",
        fixture_mode=True,
    )

    anchor=snapshot["snapshot_fingerprint"]

    assert list(
        snapshot["payload"]["evaluation_sessions"]
    )==c["sessions"]

    print("Option B synthetic protocol binding PASS")

    symbols=["SIMA","SIMB"]

    data=dict(
        signal_session=day,
        decision_at=day+"T22:00:00Z",
        universe=dict(
            as_of=day,
            available_at=day+"T21:20:00Z",
            symbols=symbols,
        ),
        histories={
            symbol:[
                dict(
                    session=d,
                    available_at=calendar.session_close(
                        d
                    ).isoformat(),
                    adjusted_close=30+i,
                    raw_close=30+i,
                    volume=200000,
                )
                for i,d in enumerate(days)
            ]
            for symbol in symbols
        },
    )

    declarations={
        symbol:{
            d:dict(
                independent=True,
                holdout=False,
            )
            for d in days
        }
        for symbol in symbols
    }

    packet=dict(
        inputs=data,
        declarations=declarations,
        purpose="INDICATOR_INITIALIZATION",
        calendar=PIN,
    )

    history_digest=digest(packet)

    with TemporaryDirectory() as folder:

        root=Path(folder)

        db=root/"evidence.synthetic.sqlite3"

        evidence=root/"history.synthetic.json"

        initialize_capture_store(
            path=db,
            snapshot=snapshot,
            expected_snapshot_fingerprint=anchor,
            fixture_mode=True,
        )

        assert db.is_file()

        print("Temporary native SQLite initialization PASS")

        captured=capture_option_b(
            **data,
            purpose="INDICATOR_INITIALIZATION",
            declarations=declarations,
            expected_digest=history_digest,
            path=db,
            expected_snapshot_fingerprint=anchor,
            expected_head_fingerprint=None,
            corporate_action_status="FIXTURE_NO_ACTIONS_DECLARED",
            fixture_mode=True,
        )

        head=captured["capture"]["head_fingerprint"]

        assert captured["capture"]["record_count"]==1

        assert captured["history_digest"]==history_digest

        print("Native synthetic capture persistence PASS")

        evidence.write_text(
            json.dumps(
                declarations,
                sort_keys=True,
                allow_nan=False,
            ),
            encoding="utf-8",
        )

        restored=json.loads(
            evidence.read_text(encoding="utf-8")
        )

        args=dict(
            declarations=restored,
            expected_digest=history_digest,
            session=day,
            path=db,
            expected_snapshot_fingerprint=anchor,
            expected_head_fingerprint=head,
            fixture_mode=True,
        )

        first=replay_option_b(**args)

        second=replay_option_b(**args)

        assert first==second

        assert first["record_count"]==1
        assert first["signal_replay_verified"] is True
        assert first["history_digest"]==history_digest
        assert first["operational_authorization"] is False
        assert first["access_authorized"] is False
        assert first["independent_evidence_verified"] is False

        print("Persisted history restoration PASS")
        print("Native deterministic signal replay PASS")
        print("Historical evidence binding PASS")

        altered=deepcopy(restored)

        altered["SIMB"][days[0]]["holdout"]=True

        missing=deepcopy(restored)

        del missing["SIMA"][days[0]]

        cases=[
            dict(expected_digest="0"*64),
            dict(declarations=altered),
            dict(declarations=missing),
            dict(expected_head_fingerprint="0"*64),
            dict(expected_snapshot_fingerprint="0"*64),
            dict(fixture_mode=False),
        ]

        for change in cases:
            try:
                replay_option_b(**(args|change))
            except (ValueError,PermissionError,KeyError):
                continue

            raise AssertionError(
                "Invalid replay accepted"
            )

        assert replay_option_b(**args)==first

        print("Replay rejection PASS 6/6")
        print("Original evidence remains readable PASS")
        print("Replay fingerprint:",first["replay_fingerprint"])
        print("History fingerprint:",history_digest)

    assert not db.exists()
    assert not evidence.exists()

    print("Temporary evidence cleanup PASS")
