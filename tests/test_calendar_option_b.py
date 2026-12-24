from pathlib import Path
import sys,json

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))

from app.research_calendar_option_b import (
    build,digest,eligible
)
from app.research_fixed_evaluation import capture_coverage

def test_option_b():
    a=json.loads(
        (root/"docs/O6_D_OPTION_B_V1.json").read_bytes()
    )

    assert digest(a)=="5e3641892e665d9fe9e5e391c4ecbe7c7ad7fa8bc18023d69d280d7794bc38c1"

    c=build(fixture_mode=True)

    assert c==a["verified_synthetic_calendar"]

    s=c["sessions"]

    assert (s[0],s[59],s[-1])==(
        "2027-01-14",
        "2027-04-12",
        "2027-07-08"
    )

    for n,t in [(57,114),(56,114),(57,113)]:
        got=s[:n]+s[60:60+t-n]

        r=capture_coverage(
            c,
            c["calendar_fingerprint"],
            got,
            {x:"gap" for x in s if x not in got},
            fixture_mode=True
        )

        assert r["interim_coverage_met"]==(n>=57)
        assert r["final_coverage_met"]==(t>=114)

    def ok(x,p="INDICATOR_INITIALIZATION",i=True,h=False):
        return eligible(
            c,s[0],x,
            purpose=p,
            independent=i,
            holdout=h,
            fixture_mode=True
        )

    x="2026-12-01"

    assert ok(x)
    assert not ok(x,"TRAINING")
    assert not ok(x,i=False)
    assert not ok(x,h=True)
    assert not ok("2026-10-30")
    assert not ok("2026-11-02")
    assert not ok(s[1])

    assert not any(
        a[k] for k in a
        if k.endswith("_authorized")
    )

    print("Option B synthetic checks PASS")

if __name__=="__main__":
    test_option_b()
