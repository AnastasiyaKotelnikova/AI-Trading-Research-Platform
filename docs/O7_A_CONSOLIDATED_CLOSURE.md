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
