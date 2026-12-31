# Restricted Future-Only O7 timing V1

Owner-approved offline amendment based on 5c0cdad05af3a3f67510c60421ee998645f05fd6.
Personal noncommercial O7 only. The fixture result measures consistency under declared
local timing assumptions. It makes no claim of certified absolute UTC or independently
witnessed client receipt. Independent timestamp verification remains mandatory.
No automatic fallback from V1, Level 2, a failed check or prior quarantine.

## One session

Before use retain an independent fingerprint of the plan with the profile, V2 binding,
snapshot, Future-Only scope pin, sequence, session, close, decision cutoff, next open
and sorted nonempty source inventory. The cutoff must be after close and no later
than the next XNYS open. A caller recomputing a pin after the fact proves no provenance.
Replay the V2 prestart checks including both windows. No release of Q3-Q5 follows.

Store o7_decision_v1.json as canonical protocol JSON in the same synthetic SQLite
capture as the original inputs. It binds the plan pin, decision time, candidates
and each required artifact's SHA256 and availability time. Match the captured list,
exact inventory, bytes, session, sequence, snapshot and chain head. Require availability
by decision, decision at or after close and no later than capture, and the signed upper
endpoint strictly before both cutoff and next open. The signed commitment covers
the recorded decision. It cannot establish that a supplier declaration was true,
that the roster was complete or that the local clock was accurate.

## Parent checks and disposition

Replay Q1 V2 under RESTRICTED_LEVEL_1_LOCAL_RECEIPT with the original envelope and
complete response. Preserve its eight inclusive diagnostics and stricter parent rules.
Sync age 1800 s, absolute phase 100 ms, dispersion 2 s, wall versus monotonic difference
50 ms, conservative TSA uncertainty 1000 ms, capture to signed upper 60 s, capture
to receipt upper 120 s, OCSP ages 60 s at required endpoints. Local uncertainty
remains a fixture assumption. Keep RFC 3161 signature, imprint, nonce, signer chain,
certificate and revocation verification. No OCSP nonce or signed expiry claim.

Malformed, unbound or failed verification yields REJECT. A valid parent quarantine,
diagnostic breach, unavailable input or missed cutoff prevents a pass. Any exception
also stops acceptance. No retry credit, backfill, retrospective qualification or
change to historical findings. Preserve O6, holdouts, quarantine, statistical and
economic rules, the 50/120 O7 schedule and coverage gates, and separate O8 rules.

## Acceptance scope

16 targeted synthetic cases include eight over-limit subcases, a one-session SQLite
round trip with V2 prestart and a strict cutoff boundary. The integration case uses
the prior fixture factory only. Unit cases simulate storage and schedule checks.
All cases simulate TSA metadata and OCSP responses. Native verification, actual
availability, complete session coverage and operational suitability remain unproved.
The 19 original diagnostic artifacts remain outside Git. No original run is regraded.

SYNTHETIC_O7_TIMING_PASS gives zero observation or ranking credit. Q2-Q5 open,
Q6 unapproved. No approved dates, collection, model use, execution, promotion,
automation or trading. Observation 0/120. Budget USD 0.
