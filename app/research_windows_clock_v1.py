"""Read-only Windows diagnostic. No evidence acceptance, persistence or resync."""
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from html import escape

SOURCE = "time.windows.com,0x9"
# Existing O7-A synthetic comparison values only. No accuracy threshold.
AGE = 1800_000_000_000
DELTA = 50_000_000


def field(text, name):
    values = [v.strip() for line in text.splitlines()
              for k, sep, v in [line.partition(":")] if sep and k.strip() == name]
    if len(values) != 1 or not values[0]:
        raise ValueError("Missing or repeated field " + name)
    return values[0]


def code(text, key):
    m = re.fullmatch(r"(0x[0-9A-Fa-f]+|[0-9]+)(?:\s*\([^\r\n]*\))?", field(text, key))
    if not m:
        raise ValueError("Bad number " + key)
    return int(m[1], 16 if m[1].startswith("0x") else 10)


def seconds(text, key):
    m = re.fullmatch(r"([+-]?)([0-9]+)(?:\.([0-9]{1,9}))?s", field(text, key))
    if not m:
        raise ValueError("Bad seconds " + key)
    n = int(m[2])*10**9 + int((m[3] or "").ljust(9, "0"))
    return -n if m[1] == "-" else n


def evaluate(status, peers, start, stop):
    reasons = []
    def guard(ok, label):
        if not ok:
            reasons.append(label)
    wall = stop[0]-start[0]
    elapsed = stop[1]-start[1]
    guard(wall > 0 and elapsed > 0 and abs(wall-elapsed) <= DELTA, "CLOCK_CONTINUITY")
    guard(code(status,"Leap Indicator") == 0, "LEAP_WARNING")
    guard(1 <= code(status,"Stratum") <= 15, "STRATUM")
    guard(code(status,"Last Sync Error") == 0, "SERVICE_SYNC_ERROR")
    guard(field(status,"Source") == SOURCE, "SOURCE")
    guard(code(peers,"#Peers") == 1 and field(peers,"Peer") == SOURCE, "PEER_INVENTORY")
    guard(field(peers,"State") == "Active", "PEER_INACTIVE")
    guard(code(peers,"LastSyncError") == 0, "PEER_SYNC_ERROR")
    guard(code(peers,"Reachability") > 0 and code(peers,"ValidDataCounter") > 0, "NO_PEER_DATA")
    age = seconds(status,"Time since Last Good Sync Time")
    guard(0 <= age and age+elapsed <= AGE, "SYNC_AGE")
    offset = seconds(status,"Phase Offset")
    dispersion = seconds(status,"Root Dispersion")
    guard(dispersion >= 0, "INVALID_DISPERSION")
    stamp = field(status,"Last Successful Sync Time")
    if stamp.lower() == "unspecified":
        reasons.append("NO_SUCCESSFUL_SYNC")
    else:
        # US English local display. Ambiguity is never used to grant authority.
        sync_time = datetime.strptime(stamp,"%m/%d/%Y %I:%M:%S %p").timestamp()
        guard(sync_time <= start[0]/1e9 and
              abs((stop[0]-age)/1e9-sync_time) <= 2+elapsed/1e9, "SYNC_TIME_INCONSISTENT")
    return dict(reasons=reasons, source=field(status,"Source"), last_sync_local=stamp,
                reported_age_seconds=age/1e9, phase_offset_seconds=offset/1e9,
                root_dispersion_seconds=dispersion/1e9, elapsed_difference_ns=abs(wall-elapsed),
                peer_poll_display=field(peers,"PeerPoll Interval"),
                peer_auth_display=field(peers,"AuthTypeMsgId"))


def sample(query):
    start = (time.time_ns(), time.monotonic_ns())
    result = dict(scope="LOCAL_DIAGNOSTIC_ONLY", operational_authorization=False,
                  evidence_accepted=False, actual_clock_verified=False,
                  independent_receipt_verified=False, observation_clock_started=False)
    try:
        def running():
            if not re.fullmatch(r"4\s+RUNNING",field(query("service"),"STATE")):
                raise ValueError("SERVICE_NOT_RUNNING")
        running()
        status = query("status")
        peers = query("peers")
        running()
        stop = (time.time_ns(), time.monotonic_ns())
        result.update(evaluate(status, peers, start, stop))
    except (ValueError, OSError, OverflowError, subprocess.SubprocessError) as exc:
        stop = (time.time_ns(), time.monotonic_ns())
        result["reasons"] = [str(exc)]
    result.update(start_utc_ns=start[0], end_utc_ns=stop[0],
                  start_monotonic_ns=start[1], end_monotonic_ns=stop[1],
                  captured_utc=datetime.fromtimestamp(stop[0]/1e9,timezone.utc).isoformat(),
                  diagnostic="BLOCKED" if result["reasons"] else "LOCAL_SYNC_REPORTED")
    return result


def windows(kind):
    if os.name != "nt":
        raise ValueError("Windows required")
    import ctypes
    buf = ctypes.create_unicode_buffer(32768)
    size = ctypes.windll.kernel32.GetSystemDirectoryW(buf, len(buf))
    if not 0 < size < len(buf):
        raise OSError("Windows system directory unavailable")
    system = Path(buf.value)
    args = {"service":("sc.exe","query","W32Time"),
            "status":("w32tm.exe","/query","/status","/verbose"),
            "peers":("w32tm.exe","/query","/peers","/verbose")}[kind]
    run = subprocess.run([str(system/args[0]),*args[1:]],capture_output=True,timeout=8)
    if run.returncode:
        raise ValueError(kind+" query failed: "+str(run.returncode))
    return run.stdout.decode("oem")


def self_test():
    s = """Leap Indicator: 0(no warning)
Stratum: 5 (secondary reference)
Last Successful Sync Time: 12/28/2026 8:06:40 PM
Source: time.windows.com,0x9
Phase Offset: -0.6751466s
Root Dispersion: 8.4452487s
Last Sync Error: 0 (Succeeded)
Time since Last Good Sync Time: 261.3424378s"""
    p = """#Peers: 1
Peer: time.windows.com,0x9
State: Active
LastSyncError: 0x00000000 (Succeeded)
ValidDataCounter: 1
Reachability: 3
PeerPoll Interval: 17 (out of valid range)
AuthTypeMsgId: 0x0000005A (NoAuth )"""
    t = int(datetime(2026,12,28,20,11,1).timestamp())*10**9
    cases = [(s,p,0,None),(s.replace("Error: 0","Error: 2"),p,0,"SERVICE_SYNC_ERROR"),
             (s.replace("0(no","3(no"),p,0,"LEAP_WARNING"),
             (s.replace("Stratum: 5","Stratum: 0"),p,0,"STRATUM"),
             (s.replace(SOURCE,"Local CMOS Clock"),p,0,"SOURCE"),
             (s.replace("261.","1801."),p,0,"SYNC_AGE"),
             (s.replace("261.","-1."),p,0,"SYNC_AGE"),
             (s,p.replace("Active","Pending"),0,"PEER_INACTIVE"),
             (s,p.replace("00000000","00000001"),0,"PEER_SYNC_ERROR"),
             (s,p.replace("Reachability: 3","Reachability: 0"),0,"NO_PEER_DATA"),
             (s,p,50_000_001,"CLOCK_CONTINUITY"),
             (s.replace("8:06:40","8:20:40"),p,0,"SYNC_TIME_INCONSISTENT"),
             (s,p.replace("#Peers: 1","#Peers: 2"),0,"PEER_INVENTORY")]
    for a,b,d,expected in cases:
        r = evaluate(a,b,(t,1),(t+1000000+d,1000001))
        if (expected is None and r["reasons"]) or (expected and expected not in r["reasons"]):
            raise RuntimeError("Test failed "+str(expected))
    for bad in (s+"\nSource: x",s.replace("-0.6751466s","NaN"),""):
        try:
            evaluate(bad,p,(t,1),(t+1000000,1000001))
        except ValueError:
            continue
        raise RuntimeError("Malformed input accepted")
    def timeout(k):
        raise subprocess.TimeoutExpired(k,8)
    for q in (lambda k:"STATE : 1 STOPPED", timeout):
        result = sample(q)
        if result["diagnostic"] != "BLOCKED" or result["evidence_accepted"] is not False:
            raise RuntimeError("Query failure accepted")
    print("Offline self-tests PASS 18/18",flush=True)


def inspect_local():
    """Always sample directly. Never accept an imported status as live."""
    return sample(windows)


def review_with_clock(*, fixture_mode=False, **kwargs):
    """Optional Level 1 review with a separate local veto and no authority."""
    if fixture_mode is not True:
        raise PermissionError("Offline review only")
    from app import research_clock_evidence as clock
    parent = clock.review(fixture_mode=True, **kwargs)
    if (parent.get("operational_authorization") is not False
            or parent.get("actual_clock_verified") is not False
            or parent.get("observation_clock_started") is not False
            or parent.get("actual_assurance_level") is not None
            or any(v is not False for k,v in parent.items() if k.endswith("_authorized"))):
        raise PermissionError("Unexpected parent authority")
    local = inspect_local()
    reasons = list(parent["reasons"])
    if parent["fixture_decision"] != "SYNTHETIC_CHECKS_PASSED":
        reasons.append("PARENT_BLOCKED")
    if local["diagnostic"] != "LOCAL_SYNC_REPORTED" or local["reasons"]:
        reasons.append("LOCAL_CLOCK_BLOCKED")
    result = dict(scope="OFFLINE_CLOCK_DIAGNOSTIC_V1", local=local,
                  parent_fingerprint=parent["report_fingerprint"], reasons=reasons,
                  diagnostic="BLOCKED" if reasons else "LOCAL_SYNC_REPORTED",
                  actual_assurance_level=None, actual_clock_verified=False,
                  independent_receipt_time_verified=False, operational_decision="BLOCKED",
                  operational_authorization=False, evidence_accepted=False,
                  collection_authorized=False, execution_authorized=False,
                  observation_clock_started=False)
    result["report_fingerprint"] = clock.fp(result)
    return result


def panel():
    r = inspect_local()
    ok = r["diagnostic"] == "LOCAL_SYNC_REPORTED" and not r["reasons"]
    heading = "Local sync reported" if ok else "Local check blocked"
    details = [("Captured UTC", r["captured_utc"])]
    for label, key in (("Source","source"), ("Last sync (local)","last_sync_local"),
                       ("Age (s)","reported_age_seconds"), ("Offset (s)","phase_offset_seconds"),
                       ("Root dispersion (s)","root_dispersion_seconds"),
                       ("Peer authentication","peer_auth_display"), ("Peer poll","peer_poll_display")):
        if key in r:
            details.append((label, str(r[key])))
    for reason in r["reasons"]:
        details.append(("Blocked", reason))
    rows = "".join("<li><b>"+label+"</b> &mdash; "+escape(value)+"</li>" for label,value in details)
    return ('<details id="windows-clock"><summary>Windows Time &middot; '+heading+
            '</summary><ul>'+rows+'</ul><p>One local reading. No automatic refresh. '
            'UTC accuracy and independent receipt remain unverified. '
            'Level 1 remains unqualified. Operations BLOCKED.</p></details>')


if __name__ == "__main__":
    if sys.argv[1:] == ["--panel"]:
        print(panel())
    elif sys.argv[1:] == ["--check"]:
        result = inspect_local()
        print(json.dumps(result, indent=2))
        sys.exit(2 if result["reasons"] else 0)
    elif sys.argv[1:] == ["--self-test"]:
        self_test()
    else:
        sys.exit("Specify --check or --self-test")
