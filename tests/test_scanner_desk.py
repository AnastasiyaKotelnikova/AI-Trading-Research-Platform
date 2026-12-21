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
    if not all(x in result.stdout for x in ("AI Health PASS","Decision cards PASS","Monitoring integration PASS")): raise AssertionError("Missing panel")
    print(result.stdout.strip())


if __name__ == "__main__":
    try:
        test_offline_desk_snapshot()
    except subprocess.CalledProcessError as error:
        print(error.stdout, error.stderr, file=sys.stderr)
        raise
