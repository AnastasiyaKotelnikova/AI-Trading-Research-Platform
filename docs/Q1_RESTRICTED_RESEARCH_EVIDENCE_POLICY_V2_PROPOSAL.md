# Q1 V2 — Restricted Research Evidence Policy Proposal

Date: 2026-12-30
Status: PROPOSED / NOT APPROVED / NOT ACTIVE
Source checkpoint: 6d02ea0d1068e6c8305ab333030d50f308a34f02
Budget: USD 0

## 1. Authority and scope

The owner authorized offline feasibility analysis and preparation of this proposal only. This document does not amend any active policy, authorize implementation, external submissions, collection, training, trading or operation. Q1 V1 remains in force. Q2–Q5 remain blocked; Q6 is not approved; observation remains 0/120.

Proposed profile: RESTRICTED_LEVEL_1_LOCAL_RECEIPT. Applicable only to personal noncommercial research and prospective economic evaluation, subject to separate approval. No automatic fallback from Level 2 or from a failed independent-receipt review. Level 2 and its independent receipt, provider audit and security audit requirements remain unchanged. External audit deferral remains limited to the previously approved restricted purposes; promotion, operational paper trading, production automation and live trading remain prohibited without their required audit and separate approvals.

## 2. Governing references

- Q1_OPERATIONAL_TIMING_POLICY_V1.json and .md; normalized JSON SHA256 7241e49a9b5fc441cf5dee877d4e76d5eccfc400693be158674dae213fe14f91.
- O7_A_RESTRICTED_LEVEL_1_V1.json and .md; normalized JSON SHA256 9fdd8b7481406b5eb20c2c5b898abaa922fe86153035f2ca6b3c30539c0ace77.
- O7_A_EVIDENCE_ASSURANCE_V1.json and .md.
- O7_FREETSA_TRUST_POLICY_V1.json and V2.json.
- Q2_TIMING_COMPATIBILITY_REVIEW_V1.json, Q2_EVIDENCE_BINDING_REVIEW_V1.json, Q2_WINDOWS_CLOCK_FUNCTIONAL_REVIEW_V1.md.
- Q_PHASE_LAUNCH_BLOCKERS_V1.md.
- Static exports Q2_Native_Feasibility_6d02ea0.txt and Q2_Receipt_Requirement_6d02ea0.txt.

Q1 V1 explicitly requires independent receipt. The current Q1 and clock reviews are fixture-only and cannot establish actual clock or independent receipt verification. A new approved version and explicit reconciliation of affected parent requirements would be necessary before implementation; no existing hash or policy is changed here.

## 3. Proposed normative change

For the proposed profile only, permit locally measured and bound complete RFC3161 response receipt as an explicitly limited-assurance alternative to independently witnessed receipt. Independent receipt remains unverified. No other evidence requirement is waived. If any parent requirement cannot be reconciled with this narrow change, qualification remains blocked pending explicit owner resolution. Authenticated timing and independently anchored evidence requirements outside this specific receipt exception remain intact; unauthenticated Windows NTP alone is insufficient to establish them.

Preserve O6 freeze, champion and trainer, reserved holdouts, historical independence, point-in-time integrity, provider permission and retention, corporate-action quarantine, economic and statistical rules, calendar and all operational gates. No backfill, automatic extension, late acceptance or calendar change.

## 4. Inclusive limits (unchanged)

| Measurement | Maximum |
|---|---:|
| Sync age at sample end | 1800 s |
| Absolute phase offset | 100 ms |
| Root dispersion | 2 s |
| Absolute UTC versus monotonic elapsed difference | 50 ms |
| Conservative timestamp uncertainty | 1000 ms |
| Capture to signed upper time | 60 s |
| Capture to receipt upper time | 120 s |
| OCSP status and production ages at each required reference | 60 s |

Preserve stricter V1/V2 provider rules, including signed accuracy <=500 ms and 1 ms truncation allowance. Preserve the V2 signed producedAt/thisUpdate checks and strict nextUpdate path; absent nextUpdate only under the existing provider-specific rule. Do not substitute historical replay freshness for native freshness.

## 5. Proposed receipt evidence contract

Versioned canonical record with capture binding SHA256, query SHA256, complete reply SHA256 and byte count, UTC and monotonic start/end readings, clock evidence SHA256, policy SHA256, receipt fingerprint, process/clock continuity identifier, uncertainty method identifier and conservative UTC lower/upper bounds. Retain original query, reply, capture manifest, chain head, clock samples and revocation bytes; retain expected anchors separately. Record response completion only after the full response has arrived; incomplete or ambiguous framing cannot qualify. Hash the exact preserved response bytes and verify their identity with the cryptographically verified reply. Do not accept caller-entered receipt times as measurements.

Clock samples must span capture and receipt; use one continuous monotonic clock, verify order and elapsed consistency, and reject discontinuity or missing samples. Derive conservative bounds from an explicitly justified clock uncertainty method, including sampling and conversion uncertainty. Do not equate reported phase offset or root dispersion with a proven absolute UTC error bound. The method and its trust assumptions require review before implementation; if no defensible bound is available, native qualification is blocked. Do not conflate TSA signed accuracy with local clock uncertainty. Apply existing V2 timing window and endpoint rounding without narrowing intervals to force acceptance.

## 6. Proposed verification sequence

1. Verify approved profile, policy anchors, capture provenance and original bytes.
2. Verify clock status, continuity and justified uncertainty bounds.
3. Verify RFC3161 signature, nonce, imprint, pinned signer, certificate chain and signed accuracy against the exact capture/query/reply.
4. Verify local complete-response receipt binding, ordering and conservative upper deadline.
5. Verify applicable signer revocation at signing and contemporaneous signed OCSP evidence at every required V2 reference instant.
6. Apply all eight Q1 limits and stricter parent checks. Missing, malformed, unbound or invalid evidence: REJECT. Valid evidence outside limits or blocked by substantive parent checks: QUARANTINE. Never retroactively accept late evidence.
7. Preserve evidence and explicit assurance limitations. Qualification is not operational authorization.

## 7. Mandatory reporting

Even a future successful native local-receipt review must disclose the profile, local receipt evidence type, and independent_receipt_time_verified=false. Independent UTC accuracy, provider audit and security audit must not be asserted without separate qualifying evidence; this profile grants none of them. level_2_qualified=false. separate_operational_approval_required=true. A local fingerprint detects inconsistency against an anchor, not authenticity or independent receipt. Synthetic reports retain actual_assurance_level=null and all existing authorization, eligibility, ranking and observation flags false.

## 8. Proposed acceptance criteria (not executed)

Targeted offline cases: valid bound fixture; exact inclusive boundaries and one-unit violations for all eight limits; missing/truncated response; mismatched query/reply/capture/clock/policy anchors; invalid signature, nonce, imprint or signer; missing/stale/invalid OCSP and endpoint failures; UTC rollback, monotonic discontinuity, invalid uncertainty and fabricated declaration-only inputs; wrong profile, Level 2 downgrade, unauthorized purpose; late retry; immutable original evidence and deterministic replay; explicit false independent-receipt and authorization flags. Reuse existing accepted verification components; do not rerun unrelated suites. Native qualification requires a separately authorized fresh non-market synthetic payload captured in real time, matching signed response, applicable fresh revocation evidence and actual local receipt measurements, without fabricated fixture timestamps. External requests require separate permission. Native evidence success does not satisfy Q3–Q5 or Q6.

## 9. Feasibility and residual risk

Conditional feasibility only. Windows automatic synchronization is functionally verified and three recorded clock measurements were within Q1 limits at the diagnostic instant. NoAuth and lack of independently verified UTC accuracy remain limitations. FreeTSA has prior synthetic technical qualification at USD 0 but no operational trust acceptance or availability guarantee. Timely OCSP, defensible local clock bounds, and unified native verification remain unproven. Local host compromise or deliberate fabrication of receipt measurements cannot be independently excluded. No qualifying free independent receipt witness has been established; this proposal does not claim none exists.

## 10. Approval gates

F1 feasibility analysis and F2 proposal preparation: authorized scope only. F3 requires explicit owner approval of the exact versioned policy change and separately scoped offline implementation and acceptance. F4 requires separate native evidence acquisition authorization and a qualified method; no market data or trading is implied. Q6 remains a separate decision after all applicable substantive gates. If feasibility fails at USD 0, retain blocked status rather than weaken additional requirements.

Existing policies modified: NO. Source code modified: NO. Tests executed: NONE. External requests: NONE. Operational authorization: NO. Observation: 0/120. Launch: BLOCKED. Budget: USD 0.
