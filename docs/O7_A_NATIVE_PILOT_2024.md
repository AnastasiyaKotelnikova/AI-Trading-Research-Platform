# O7-A | Limited Alpaca pilot for 2024

Windows acceptance recorded 2026-12-29 at b0a8d1f734942c73325f0b4c503203409684c962. This supersedes the
earlier paused pilot status, including historical Desk text.

## Scope and outcome

The owner authorized four symbols, isolated evidence, USD 0 and up to
20 requests. Two GETs captured 2024 bars and corporate actions. A single
approved January 2025 SPY cash dividend GET brought the total to 3/20.
That exception is consumed. Preserve both captures without another request.

Each of AAPL, MSFT, NVDA and SPY had 252 daily bars. The original replay
passed integrity checks and retained REVIEW_REQUIRED. SPY had three 2024
ex-dates plus a 2023-12-15 dividend paid 2024-01-31. The supplemental
review excluded that carry-in from the 2024 calculation and included
the 2024-12-20 dividend paid 2025-01-31. Only the SPY diagnostic series
changed. The resulting sample has four cash dividends per symbol and
one NVDA 10-for-1 split. The SPY boundary check passed.

## Local evidence

Original capture SHA256 `ce4b4390a52976db5f98f0e125e2245d167ceeb7f977eace312478bab326e97b`

Combined capture SHA256 `07b4fda5226897b8ede7e0e5cc8789800e6131bc9415499386e6076c418eaba5`

These digests cover capture components. The recorder checks selected
receipt fields separately. Credentials, prices and response bodies stay
outside Git. The Windows run supplies the integration result.

## Remaining work

Review action completeness, adjustment provenance and point-in-time
availability. Independent timing, listing and sector evidence, independence
and data contracts remain open. The pilot cannot fill the Option B gaps.
Preserve the O6 freeze, holdouts and model_v33. V1 remains quarantined.
O11 remains blocked. No ranking, training, promotion, observation,
scheduling or trading. No strategy performance claim.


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
