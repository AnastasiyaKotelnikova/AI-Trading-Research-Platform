import json,hashlib
from app.research_fixed_evaluation import (
    build_fixed_evaluation_calendar,
    verify_fixed_evaluation_calendar,
)

def digest(x):
    return hashlib.sha256(
        json.dumps(
            x,
            sort_keys=True,
            separators=(",",":"),
            allow_nan=False
        ).encode()
    ).hexdigest()

def build(*,fixture_mode=False):
    if fixture_mode is not True:
        raise PermissionError("Offline only")

    c=build_fixed_evaluation_calendar(
        "2027-01-14",
        fixture_mode=True
    )

    s=list(verify_fixed_evaluation_calendar(
        c,
        c["calendar_fingerprint"],
        fixture_mode=True
    ))

    w=c["warmup_sessions"]

    if (
        digest(s)!="1dabbe623a403287c8745fc97878886c65d842fc037c1c128fc821ca57aee6a8"
        or digest(w)!="1e67198ab9c63973515ecdf8eea65e9bc0bfb9ae8ebdde9ff9f12ee5414f3e55"
    ):
        raise ValueError("XNYS schedule mismatch")

    return c

def eligible(
    plan,day,source,*,
    purpose,independent,holdout,
    fixture_mode=False
):
    if digest(plan)!=digest(build(fixture_mode=fixture_mode)):
        raise ValueError("Calendar drift")

    s=plan["sessions"]
    i=s.index(day)

    return (
        purpose=="INDICATOR_INITIALIZATION"
        and independent is True
        and holdout is False
        and source in (
            plan["warmup_sessions"]+s
        )[i+1:i+51]
    )
