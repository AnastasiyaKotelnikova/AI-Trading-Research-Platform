# Q1 Operational Timing Policy V1

Approved for restricted personal research qualification at the e368520
checkpoint. Implementation is offline and synthetic only. Budget USD 0.
This additive review leaves the original O6 freeze, O7 assurance levels,
O8 rules, calendar, economic decisions and other eligibility gates intact.

## How to review a fixture

Use app.research_q1_timing_v1.review with fixture_mode=True. Pass clock_inputs
as the exact keyword dictionary used by research_clock_evidence.review.
Supply evidence and its separately retained expected_evidence protocol
fingerprint. The evidence binds the policy digest, clock, request, capture
binding, timing and revocation anchors to signed phase offset and nonnegative
root dispersion in integer nanoseconds. See tests/test_q1_timing_integration.py.
Fingerprints detect inconsistencies. They cannot establish authenticity.

The clock adapter calls restricted Level 1 and V2. Q1 repeats assurance on
the same local fixture and matches the report fingerprint to obtain metadata
omitted from the clock summary. No request goes to a time service.

## Inclusive limits

| Measurement | Maximum |
| --- | --- |
| Sync age at sample end | 1,800 s |
| Absolute phase offset | 100 ms |
| Root dispersion | 2 s |
| Absolute wall versus monotonic elapsed difference | 50 ms |
| Conservative timestamp uncertainty from V2 | 1,000 ms |
| Capture to upper signed time | 60 s |
| Capture to upper receipt time | 120 s |
| OCSP status and production ages at each V2 reference | 60 s |

The sample must span the manifest capture. Both deadlines start at that
capture instant. Using upper endpoints accounts for timing uncertainty.
The V2 window, provider accuracy restrictions and OCSP checks still apply
even where stricter. The deadlines are internal limits, with no service
guarantee. A stale proof rejected by V2 remains invalid.

Missing, malformed, unbound or invalid evidence yields REJECT. A valid
fixture outside a limit or blocked by other parent checks yields QUARANTINE.
No retry can retroactively accept late evidence. No backfill or extension.
SYNTHETIC_TIMING_PASS grants no eligibility, ranking credit or authorization.
Independent receipt remains required and unverified. No local clock, signed
timestamp or fixture establishes it. Level 2 has no fallback to Level 1.

## Verification and handoff

Run python -B -m pytest -q -p no:cacheprovider tests/test_q1_timing_v1.py
and the adjacent test_q1_timing_integration.py together. The 17 unit tests
substitute assurance and policy loading while exercising the clock, Level 1
review and V2 window. Two integration tests reuse project synthetic fixtures.
Do not add these checks to historical totals. Native qualification remains open.

No collection, external submissions, operational networking, observation,
training, promotion, production automation, broker access or paper/live
trading. No scheduler or application entry point changes. Separate approval
remains necessary before any operational use.
