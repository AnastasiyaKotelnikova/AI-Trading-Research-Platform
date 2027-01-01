# Q2 V2 synthetic technical diagnostic | 2027-01-01

Recorded at source checkpoint `026e858ee0089955b315a445018daaaa68a81439`. Scope is personal, noncommercial
synthetic diagnostics only. V2 identifies the request order. The capture
schema remains Q2_DIAGNOSTIC_CAPTURE_V1. No policy or calendar change.

## Two separate attempts

Each attempt received HTTP 200 for one OCSP POST and one RFC 3161 POST.
HTTP status alone confers no acceptance.

1. INCOMPLETE. The first capture preceded OCSP. The status was produced
   at 19:06:58 UTC, after the conservative lower reference of 19:06:57 UTC.
   The original rejection stands. No retrospective credit.
2. SYNTHETIC_DIAGNOSTIC_PASS. OCSP was obtained and verified before the
   fresh synthetic Q4 SQLite capture. FreeTSA signed the diagnostic imprint
   at 19:27:23.266 UTC. The original verifier accepted the timestamp and
   signer checks, including OCSP at both receipt endpoints. The signed lower
   edge followed capture completion by 5892.048 ms. A duplicate invocation
   stopped at the reservation before any further POST.

## Recorded Q1 V2 diagnostics

| Metric | Recorded | Inclusive maximum |
|---|---:|---:|
| Sync age | 736.7194311 s | 1800 s |
| Absolute phase offset | 44.2885 ms | 100 ms |
| Root dispersion | 0.1098208 s | 2 s |
| Elapsed difference | 6.053 ms | 50 ms |
| Conservative timestamp uncertainty | 501 ms | 1000 ms |
| Capture to signed upper bound | 6.908904 s | 60 s |
| Capture to receipt upper bound | 7.4219 s | 120 s |
| OCSP age | 14 s | 60 s |

All eight passed for V2. The local receipt assumption is +/-1 second.
No independent receipt, certified UTC bound, OCSP nonce binding or signed
expiry is established. See [diagnostic scope](Q2_DIAGNOSTIC_V1.md) and
[O7 timing](Q2_FUTURE_ONLY_O7_TIMING_V1.md).

## Evidence retained outside Git

Retain both original directories under LOCALAPPDATA and both reservation
directories unchanged. The following SHA256 values identify the records.
Documentation checks stored hashes only. No diagnostic or trust check was rerun.

- First folder `Q2-Diagnostic-026e858-kjqzuo0a`, 31 files, inventory `a24f5ff28923d8beba0d074d2d88adceb769a622886d2069437bc116e4f0c71b`
- V2 folder `Q2-Diagnostic-V2-026e858-xtax0d24`, 35 files, inventory `e9ef4a36f69337413b79bba07853a92ed58ec6399e94d1eaa3d32aeea9720d84`
- V2 event `122baf36daa8f927d50ab0034cc466d237a558ecabfe52fadf1809452f4af1c2`
- V2 evidence `fdecacf6ef8e521e75e6ed53ef9c5657ca6c8150aa5383378c4e6c4b6ba096f3`
- V2 report fingerprint `bc865c632528d4b7f42160dbfbc8873f5ed1a1f8ec844e244bf369a8013246e4`

## Remaining restrictions

The diagnostic measures a synthetic write. Native O7 decision capture,
matching signed evidence, timing and receipt justification under the
applicable profile remain open. No research session or ranking credit.
Q2-Q5 open. Q6 unapproved. No quarantine release, backfill or change to
O6, historical exclusions, holdouts or statistical rules. No collection,
model access or trading authorized. Observation 0/120. USD 0.
