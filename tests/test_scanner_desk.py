"""Isolated regression for the accepted synthetic Scanner Desk snapshot."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = "85bf842b23d50acda2342b1ec3cdd8a0787f640e4a849763e3451b034fa79fcf"


def test_offline_desk_snapshot():
    result = subprocess.run(
        [sys.executable, "-I", "-B", "scripts/scanner_desk.py", "--check"],
        cwd=ROOT, check=True, capture_output=True, text=True, timeout=120,
    )
    if "V4 reference SHA256: " + EXPECTED not in result.stdout.splitlines():
        raise AssertionError("Unexpected synthetic HTML. Review before changing the baseline.")
    if not all(x in result.stdout for x in ("AI Health PASS","Decision cards PASS","Monitoring integration PASS","Unified data quality PASS","Scanner rejection PASS 2/2","Market Scanner PASS","AI input rejection PASS 2/2","AI Research PASS","Recovery rejection PASS 2/2","Paper Simulation and Portfolio Risk PASS","Economic rejection PASS 2/2","Dashboard PASS 8/8")): raise AssertionError("Missing panel")
    for marker in (
        "O9-J restart PASS | 6 + 7 commands | 6 fills",
        "O9-I rejection PASS 4/4",
        "O9-I cycle PASS | 6 fills | 10 sessions | net 7064.0748",
        "Readiness rejection PASS 3/3",
        "Launch Readiness PASS | BLOCKED",
        "Restricted Level 1 UNQUALIFIED | O11 BLOCKED",
    ):
        if marker not in result.stdout:
            raise AssertionError(marker)

    for label in (
        "Binding rejection PASS 3/3",
        "Option B binding display PASS",
    ):
        if label not in result.stdout:
            raise AssertionError(label)

    for message in ("Verified Option B results PASS | synthetic FAIL | operational BLOCKED",
                    "Option B report rejection PASS 4/4"):
        if message not in result.stdout:
            raise AssertionError(message)
    print(result.stdout.strip())


def test_invalid_samples():
    import runpy
    import json,subprocess

    ns=runpy.run_path("scripts/scanner_desk.py")
    import ast
    from pathlib import Path

    src=Path(
        "app/research_unified_dashboard.py"
    ).read_text(encoding="utf-8-sig")

    tree=ast.parse(src)

    tree.body=[
        n for n in tree.body
        if isinstance(n,ast.FunctionDef)
        and n.name in ("_require","validate_sample")
    ]

    exec(compile(tree,"quality","exec"),ns)

    config=json.loads(
        subprocess.check_output([
            "git","--no-replace-objects",
            "show",ns["HEAD"]+":"+ns["CAL"]
        ])
    )

    for case in (
        "missing",
        "duplicate",
        "late",
        "price",
        "volume"
    ):
        h,day,cutoff=ns["sample"](config)
        rows=h["SIMA"]

        if case=="missing":
            rows.pop()

        if case=="duplicate":
            rows[-1]=rows[-2]

        if case=="late":
            rows[-1]["available_at"]="2099-01-01T00:00:00Z"

        if case=="price":
            rows[0]["raw_close"]=float("nan")

        if case=="volume":
            rows[0]["volume"]=True

        try:
            ns["validate_sample"](config,h,day,cutoff)
        except ValueError:
            continue

        raise AssertionError(
            "Accepted invalid sample "+case
        )

    print("Synthetic input rejection checks PASS 5/5")


if __name__ == "__main__":
    test_invalid_samples()
    try:
        test_offline_desk_snapshot()
    except subprocess.CalledProcessError as error:
        print(error.stdout, error.stderr, file=sys.stderr)
        raise
