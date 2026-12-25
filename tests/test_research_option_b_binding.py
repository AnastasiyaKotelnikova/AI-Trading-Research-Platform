"""Targeted Option B configuration binding acceptance."""


def test_reject_changes():

    import json
    from pathlib import Path
    from copy import deepcopy

    from app.research_option_b_binding import (
        verify,
        PIN,
    )

    path=(
        Path(__file__).resolve().parents[1]
        /"docs/O6_OPTION_B_SYNTHETIC_BINDING_V1.json"
    )

    m=json.loads(path.read_bytes())

    assert verify(m,fixture_mode=True)==PIN

    try:
        verify(m)
    except PermissionError:
        pass
    else:
        raise AssertionError("Fixture guard")

    for k in m:

        bad=deepcopy(m)

        v=bad[k]

        if type(v) is bool:
            bad[k]=not v
        elif isinstance(v,list):
            v.pop()
        elif isinstance(v,dict):
            v.clear()
        else:
            bad[k]="0"*64

        try:
            verify(bad,fixture_mode=True)
        except ValueError:
            continue

        raise AssertionError(k)

    print("Rejected changed manifest fields:",len(m))


def test_native_option_b_binding():

    import json
    from pathlib import Path

    from app.research_option_b_binding import (
        build,
        PIN,
        SNAP,
        PROTO,
    )

    result=build(fixture_mode=True)

    path=(
        Path(__file__).resolve().parents[1]
        /"docs/O6_OPTION_B_SYNTHETIC_BINDING_V1.json"
    )

    saved=json.loads(path.read_bytes())

    assert result["manifest"]==saved
    assert result["binding_fingerprint"]==PIN
    assert saved["snapshot"]==SNAP
    assert saved["protocol"]==PROTO

    sessions=saved["evaluation_sessions"]

    assert len(sessions)==120
    assert sessions[0]=="2027-01-14"
    assert sessions[59]=="2027-04-12"
    assert sessions[-1]=="2027-07-08"

    assert saved["cost_scenarios"]==[5,10,25,50]

    assert saved["synthetic_only"] is True

    for key in (
        "operational_authorization",
        "operational_data_contract_verified",
        "collection_authorized",
        "observation_clock_started",
        "training_authorized",
        "promotion_authorized",
        "execution_authorized",
        "paper_trading_authorized",
        "live_trading_authorized",
    ):
        assert saved[key] is False

    print("Permanent native binding reconstruction PASS")
    print("Evaluation boundaries PASS")
    print("Protected authorization flags PASS 9/9")
