# O7-A | Consolidated offline closure

Recorded 2026-12-29. Source checkpoint c51b0aad9c89fee75308e2b18b24c8a4083130bc.
Desk snapshot SHA256 6772c561b43022bdc71d18c157d7ff9bee28126dd3bf7c0f369b4e86103c4ecf.
See [earlier integration](O7_A_OFFLINE_INTEGRATION.md) and
[dated review](O7_A_DATED_CLASSIFICATION.md).

## Accepted scope

Windows logs supplied by the owner document the following results.

- 9e63194 added the Yahoo inventory summary and the clock status to the Desk.
- External pilot v2 passed 2 positive and 14 rejection checks with --selftest.
  Package SHA256 135451d80eee12a58bded06a35cdee717c00fddd961e7d10432bad953d589711.
  This self-test did not acquire data or verify UTC accuracy.
- 90cfabd passed 18/18 dated identity and SIC checks.
- c51b0aa passed 9/9 panel checks. Each case uses 100 synthetic records.
  The opening case flags 33 dates through the development cutoff. The
  March 4 comparison agrees. Changing SIMA SIC from 2001 to 2002 triggers
  review within one FF12 sector. March 4 is a fixture date only.

The closure reads Git objects and checks the stored reports. No tests repeated.
The Desk displays the committed snapshot. Native historical identity, sectors
and actual receipt times remain unverified.

## Coverage and decision

The separate Yahoo date inventory had zero complete files out of 4,211 for
34 required dates. November 12 had 261 files. The 25 missing sessions from
November 13 through December 18 affect 33 rolling windows. That count is
distinct from the 33 cutoff dates above. The 2024 pilot cannot fill this gap.

Option B remains conditional for January 14 through July 8, 2027. Preserve
the December 19 development cutoff, holdouts, O6 freeze and existing champion.
No backfill or schedule change. Native V1 quarantined. O11 blocked.
Observation has not started. No training, promotion, automated scheduling,
paper or live trading. No economic credit or operational launch.

## Open work

Alpaca personal research and retention permission is complete at d10fe84.
The owner authorized a limited historical integration pilot for AAPL, MSFT,
NVDA and SPY in 2024 with existing local credentials, isolated storage,
USD 0 and at most 20 requests total. The reported attempt stopped before
any request. No accessible credentials in the checked locations. Keep paused.
Do not request re-entry or repeat setup. Preserve any local evidence.

The v2 acquisition guard targets 9e63194. Before a future authorized run,
review compatibility with the current committed tree, preserve the original
evidence path and cumulative cap, and never roll back Git to satisfy the guard.
Native acceptance still needs original responses, historical listing and
sector evidence, action completeness, adjustments, point-in-time availability,
independent timing and data-contract verification. Historical independence,
holdout exclusions and launch eligibility remain open. Local Windows time
synchronization does not establish independent receipt or absolute accuracy.

## O7-A | 2024 Alpaca pilot (2026-12-29)

The Windows pilot supersedes the paused status above. Its original review flag remains intact. The supplemental check resolved the SPY year boundary.
V1 remains quarantined. Observation is off. See [pilot record](O7_A_NATIVE_PILOT_2024.md).


## O7-A Limited Pilot Sensitivity Closure

Recorded: 2026-12-29
Source checkpoint: 63ff488
Accepted quarantine checkpoint: cb80531

### Scope

Offline mathematical sensitivity analysis of retained
2024 Alpaca pilot evidence.

- Symbols: AAPL, MSFT, NVDA, SPY.
- Indicator windows: 812 per indicator.
- Signal diagnostic: 609 observations across 203 dates.
- SPY excluded from candidate comparison.
- Historical event availability remains UNVERIFIED.
- Through includes same-day processing.
- Before excludes same-day processing.
- Ex-date adjustment is the comparison baseline.

### Indicator impact

Indicator | Through changed | Before changed
--- | ---: | ---:
SMA50 | 211 | 225
Momentum20 | 184 | 193
SMA20 | 179 | 187

Split stress is reported separately.

Ordinary maximum absolute indicator deviations:

- SMA50: 32.97392 bp.
- Momentum20: 33.86120 bp.
- SMA20: 31.98912 bp.

### Mathematical signal impact

Metric | Through | Before
--- | ---: | ---:
Baseline mathematical pass | 249 | 249
Scenario mathematical pass | 249 | 248
Pass to fail | 0 | 1
Fail to pass | 0 | 0
Membership changed dates | 0 | 1
First candidate changed dates | 0 | 1
Order changed with same members | 0 | 0
Ordinary score changes | 117 | 126
Median ordinary score change bp | 11.21252 | 11.09303
Maximum ordinary score change bp | 21.27928 | 21.27928

Before split stress:

- Changed observations: 1.
- Absolute Momentum deviation: 12195.53172 bp.
- Mathematical eligibility lost: 1.
- Mathematical classification agreement: 608/609.

### Quarantine assessment

The existing corporate-action quarantine architecture
addresses the identified unresolved corporate-action risk.

Committed component consistency: PASS.
Accepted quarantine checkpoint: cb80531.

The pilot was not passed through the quarantine gateway.
No new functional quarantine acceptance is claimed.
Previously accepted tests were not repeated.

Verified operational eligibility: 0.
Operational ranking: OFF.
Top 5 stability: NOT ASSESSABLE.

### Disposition

Limited offline sensitivity diagnostic: COMPLETE.

Results support the importance of corporate-action
quarantine, particularly for split-related discontinuities.

Results do not establish historical point-in-time
availability, economic acceptance, profitability,
production readiness or operational eligibility.

No change to existing approved experiment configurations,
session schedules, reserved windows or authorization policy.

- New API requests: 0.
- Existing acceptance tests repeated: NONE.
- New operational signal generation: NONE.
- Market-data collection authorized: NO.
- Historical backtesting authorized: NO.
- Training authorized: NO.
- Promotion authorized: NO.
- Paper trading authorized: NO.
- Live trading authorized: NO.
- Operational authorization: NO.
- Observation clock: NOT STARTED.
- Economic acceptance: NO.
- Market-data budget: USD 0.

Existing restrictions and downstream blockers remain
in force. This diagnostic closure does not authorize O11
or the start of prospective observation.

## O7-A Qualification Review Closure - 2026-12-29

Source checkpoint: e368520.
Qualification review completed; operational qualification remains open.

- Original unsigned native evidence package recovered.
- Local and USB copies verified against historical fingerprints.
- Package integrity checks: 10/10 PASS across two copies.
- Replacement V2 not required; no replacement created.
- Windows local synchronization diagnostic: PASS.
- Owner development-history reconfirmation: 5/5 confirmed.
- Historical independence remains independently unverified.
- Point-in-time universe implementation reviewed.
- Actual point-in-time data qualification remains open.
- Option B synthetic prestart implementation confirmed.
- Timestamp Trust Policy V2 timing enforcement reviewed.
- Actual signed timestamp and operational timing remain pending.
- No new functional acceptance credit claimed.
- Prior acceptance records and frozen configuration preserved.
- Option B calendar remains conditional and unchanged.
- No operational launch or observation authorization.
- Budget USD 0.

### Original native evidence recovery

Original package SHA256:
4c79464c0932c87e0b9ae62cd9cfd5f4480b313db038678ac4d65bc7ee19bf2b

Native binding SHA256:
cfdb37bb3d3fc8cd747c0a596a33f86461f862a0079036ea23063477cd1420c4

Unsigned RFC3161 query SHA256:
1937220f118859f47c13eeac4f773dea022d69cd2d402f196032eb0bf83a0d38

Qualification archive SHA256:
4a51b47c151f5c2afb3f892d35a2fb668a3963c6a9192af0a14a2105d5c90e17

Fixture commit:
f1b36a538bb3304b66d3a36d7cf1d951b830e5fa

Synthetic capture: 2027-01-04T22:00:00+00:00.
Sequence: 1.

Local and USB ORIGINAL/request.zip copies verified.
ZIP integrity, manifest, query and draft metadata passed.
No external submission or signed timestamp established.
The future synthetic capture declaration is not actual capture evidence.

### Windows clock diagnostic

Diagnostic: LOCAL_SYNC_REPORTED.
Source: time.windows.com,0x9.
Reported age: 1080.2159505 seconds.
Phase offset: 0.0441665 seconds.
Root dispersion: 1.9349902 seconds.
Wall/monotonic elapsed difference: 9270200 ns.
Peer poll: 4096 seconds.
Peer authentication: NoAuth.

Local diagnostic PASS only.
Absolute accuracy, independent receipt and operational clock
qualification are not established.

### Owner development-history reconfirmation

On 2026-12-29 the owner confirmed all five statements:

1. No new model training on actual market data after 2026-12-19.
2. Champion model not replaced or retuned.
3. Reserved holdout not used for training, optimization or model selection.
4. Option B evaluation dates not used for strategy development.
5. Subsequent synthetic tests and limited pilot did not change the
   champion model or frozen strategy rules.

Owner attestation only. Not independent historical verification.
Actual history independence and holdout exclusion remain open.
The declaration must be reconfirmed at launch.

### Point-in-time and prestart review

Existing universe interfaces include security and session evidence,
eligibility evaluation, universe construction, SEC SIC/FF12
classification and source reconciliation.

Existing thresholds observed: minimum price USD 5,
minimum dollar volume USD 1000000, minimum warmup 50 sessions.

Implementation existence is not actual data qualification.
Historical listing, sector, availability, action completeness
and point-in-time integrity remain unverified.

Prestart implementation checkpoint: 7f289de.
Synthetic continuity review spans 51 distinct sessions and
49 common rows. November 12 inventory remains incomplete.
No actual prestart evidence accepted.

### Timestamp trust policy review

FreeTSA V2 policy fingerprint:
b7b83c3ede6c2b4759002bb04446f9817140dc3e3906497945d2172c0571d2bf

Maximum OCSP status age: 60 seconds.
Historical replay CLI maximum age: 86400 seconds.
Signed producedAt and thisUpdate required.
Missing nextUpdate conditionally allowed under V2.

Existing conservative timing and binding enforcement reviewed.
The historical replay age is not an operational submission deadline.
No operational deadline established by the reviewed policy.
No independent receipt, actual revocation or operational trust certified.

### Remaining blockers

- Actual historical independence and holdout exclusion.
- Actual point-in-time data qualification.
- Operational timing criteria and qualification.
- Matching signed timestamp and revocation evidence.
- Successful native assurance qualification.
- Actual Option B prestart continuity and launch reconfirmation.
- Separate restricted research authorization.

Option B remains conditional: 2027-01-14 through 2027-07-08.
No backfill, calendar change or observation start authorized.
No training, promotion, production automation, broker access,
paper trading or live trading authorized.

Application code unchanged.
Frozen configuration unchanged.
Existing acceptance tests not repeated.
No new acceptance count added.
Budget USD 0.
