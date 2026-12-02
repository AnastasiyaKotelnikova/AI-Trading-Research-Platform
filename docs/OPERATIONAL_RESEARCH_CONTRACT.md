# Operational Research Contract

Checkpoint: OPERATIONAL-STATUS-2026-12-02

Date: 2026-12-02

Status: POLICY APPROVED; CONFIGURATION NOT FROZEN

## 1. Project position

Final local engineering closure:
LOCAL-ENGINEERING-CLOSURE-32A4D17EFFD9.

All nine in-scope local engineering phases are complete.
Live trading and cloud deployment remain deferred.

Cumulative accepted engineering tests: 1869.
This is historical acceptance evidence, not a fresh regression run.

Economic acceptance: NOT ESTABLISHED.
Operational readiness: NOT ESTABLISHED.
Prospective economic decision: NOT_EVALUABLE.
Production champion revalidation: NOT ESTABLISHED.

## 2. O1 - Local market-data assessment

O1 assessment complete with restrictions.

- Historical CSV files: 4030.
- Historical observations: 4664489.
- Archive range: 2021-07-23 through 2026-11-12.
- Provisional eligible instruments: 3476.
- Provisionally ineligible instruments: 554.
- Zero-volume observations: 46280.
- Known structural exception: SQFTW.
- SQFTW is ineligible on the current archive.
- No permanent symbol blacklist is authorized.
- XNYS calendar sessions: 1334.
- Internal missing sessions: 158 across seven files.

Diagnostic eligibility thresholds:

- Minimum observations: 504.
- Minimum internal session coverage: 99%.
- Maximum zero-volume ratio: 1%.
- Maximum trailing missing sessions: 2.
- No off-session observations.
- Structural exceptions excluded.

These are archive snapshot diagnostics, not a
point-in-time operational universe.

Independent historical market-data certification:
NOT GRANTED.

Corporate-action completeness, security identity,
provider licensing, historical universe completeness
and current freshness remain unresolved.

## 3. O2 - Prospective economic validation readiness

O2 assessment complete.

Existing prospective research infrastructure is
accepted within its documented synthetic scope.

Actual prospective observations collected: zero.

Operational blockers include:

- Approved market-data provider.
- Frozen operational configuration.
- Independently anchored evidence capture.
- Actual-input execution integration.
- Strict-positive economic threshold semantics.
- Statistical uncertainty implementation.
- Operational technical acceptance.

No historical backtest, model fitting or prospective
strategy execution was authorized by O2.

## 4. O3 - Operational policy approvals

O3 policy preparation and approval complete.

All twelve policy proposals approved:

1. Strategy configuration.
2. Economic thresholds.
3. Observation policy.
4. Benchmark policy.
5. Statistical uncertainty approach.
6. Zero-dollar market-data budget.
7. Provider qualification priority.
8. Data integrity contract.
9. Evidence storage policy.
10. Missing-session policy.
11. Statistical configuration.
12. Final evaluation boundary.

Policy approval does not establish provider certification,
configuration freeze or execution authorization.

## 5. Approved research strategy

Model-independent long-only momentum with trend confirmation.

Simulated starting capital: USD 7000.
Real capital committed: USD 0.

Minimum stock price: USD 5.
Minimum trailing average daily dollar volume: USD 1000000.
Liquidity lookback: 20 completed exchange sessions.
Momentum lookback: 20 completed exchange sessions.
Indicator warmup: at least 50 completed sessions.

Momentum:
Adjusted close at t / adjusted close at t-20 minus one.

Required signal conditions:

- Positive 20-session momentum.
- Point-in-time adjusted close above SMA20.
- SMA20 above SMA50.
- Price and liquidity eligibility satisfied.

Rank by descending momentum.
Resolve ties by ascending canonical ticker.
Generate signals after the completed exchange session.
Earliest entry: following exchange session open.

Whole shares only.
No margin or leverage.
No duplicate active positions.
No increase on repeated signals.

## 6. Capital protection

Maximum concurrent positions: 5.
Maximum position weight: 20%.
Maximum total exposure: 90%.
Minimum cash reserve: 10%.
Maximum sector exposure: 40%.
Maximum planned risk per trade: 1%.
Maximum aggregate planned risk: 5%.

Apply all limits simultaneously.

Stop loss: 5%.
Profit target: 10%.
Maximum holding period: 10 exchange sessions.
Entry session counts as session one.

Conservative stop-first same-bar handling.
Adverse opening price for gaps through stops.
Reject missing entry prices.
Never fabricate execution prices.
Block unresolved corporate-action evidence.

Exact time-exit fill semantics require reconciliation.

## 7. Execution costs

Base commission assumption: USD 0.
Base slippage: 10 basis points per side.
Sensitivity: 5, 25 and 50 basis points per side.

Actual regulatory fees and empirical slippage
calibration remain unresolved.

These are approved research assumptions, not
verified actual execution costs.

## 8. Economic acceptance thresholds

All required:

- Net portfolio return strictly greater than zero.
- Maximum drawdown no greater than 15%.
- Net dollar profit factor at least 1.20.
- At least 30 completed trades.
- Excess return over SPY strictly greater than zero.
- Excess return over QQQ strictly greater than zero.
- Largest winning trade concentration at most 30%.
- Captured session coverage at least 95%.

Existing greater-than-or-equal implementation
must be reconciled with strict-positive requirements.

Numerical acceptance alone does not authorize trading.

## 9. Benchmarks

Required benchmarks:

- Cash.
- SPY.
- QQQ.
- Liquidity-ranked strategy.
- Random-selection strategy.

Comparable starting capital and evaluation dates.
Consistent costs where applicable.
SPY and QQQ buy-and-hold with dividend accounting.
Cash zero-return baseline.

Exact random benchmark seed, ensemble design and
execution conventions remain to be frozen.

## 10. Observation policy

Interim review: 60 scheduled exchange sessions.
Primary final evaluation: 120 scheduled exchange sessions.

Minimum captured sessions:
57 of 60 at interim.
114 of 120 at final evaluation.

Interim review is not authorization for retrospective
strategy optimization or favorable early stopping.

No selective extension of the evaluation period.

Record missing sessions and their reasons.
Do not reconstruct missed signals and represent
them as contemporaneous evidence.

Material missing execution or corporate-action
evidence blocks economic acceptance.

Final session:
No new entries.
Hypothetically liquidate remaining positions at
the final close with predefined execution costs.
Report forced exits separately.

Final boundary semantics require engine reconciliation.

Actual evaluation dates: NOT SELECTED.
Observation clock: NOT STARTED.

## 11. Statistical configuration

Moving-block bootstrap.
Confidence level: 95%.
Primary block length: 10 sessions.
Sensitivity block lengths: 5 and 20 sessions.
Bootstrap replications: 10000.
Bootstrap random seed: 42.

Paired daily excess returns for benchmark comparisons.

Require positive lower confidence bounds for
mean daily net return and mean daily excess returns
over SPY and QQQ.

Exact multiple-comparison treatment, missing-data
handling and insufficient-sample decision semantics
must be specified before configuration freeze.

Statistical implementation is not operationally validated.

## 12. Operational data contract

Monthly market-data budget: USD 0.

Require permitted automated personal research usage.
Require contemporaneous universe membership.
Require canonical security identity and ticker mapping.
Require point-in-time adjusted signal prices.
Require raw as-traded execution prices.
Require verified corporate-action handling.
Require contemporaneous sector classification.
Require verified data availability before decisions.
Require source fingerprints and provenance.

Preserve delisted security records.
Do not retrospectively replace captured evidence.

The existing historical archive remains provisional.
Do not assume all archived instruments are eligible
for the future operational universe.

## 13. Evidence storage policy

Proposed operational evidence storage:

- Local research SQLite database.
- Private USB backup.
- Independently timestamped fingerprints.

Independent timestamp mechanism not selected.

Local hashes and USB backups alone do not establish
independent capture timing or immutable evidence.

Provider storage and retention permissions must
be established before operational acquisition.

Do not publish proprietary datasets, credentials
or production models.

## 14. O4 - Provider qualification

O4.1 official documentation review: COMPLETE.
O4.2 licensing review: COMPLETE WITH UNRESOLVED CONDITIONS.
O4.3 technical qualification: PREPARATION.
O4.4 final provider decision: PENDING.

Yahoo Finance:
Existing historical infrastructure preserved.
Automated acquisition and retention permission unresolved.
Not approved as the operational provider.

Alpaca Basic:
Preferred provisional zero-cost candidate.
Documented delayed historical SIP access.
Documented historical bars, adjustment options,
pagination and ticker mapping.
Actual account entitlement not verified.

Exchange-specific agreements were not accessible
during the documentation review.
Automated non-display usage and permanent private
retention permissions remain unresolved.

Finnhub:
Supplementary role only.
Retention restrictions identified.
Not approved for permanent prospective evidence.

Massive:
Previous deferred disposition preserved.

No provider is independently certified.

Documentation references:

https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html
https://docs.alpaca.markets/us/docs/market-data-faq
https://docs.alpaca.markets/us/reference/stockbars
https://alpaca.markets/disclosures
https://finnhub.io/terms-of-service

Provider findings are recorded from prior
documentation-only research and have not been
independently reverified by this checkpoint.

## 15. Exact next operational action

O4.3.1 - Alpaca account and subscription verification.

Account status: UNKNOWN.

Check whether an existing Alpaca account is available.
Verify Basic plan and applicable subscriber agreements.
Do not purchase a subscription or deposit funds.
Do not share API credentials.

No API requests or dataset downloads authorized.

Technical qualification and actual acquisition
require separate authorization.

## 16. Proposed operational roadmap

O1: Local market-data assessment - COMPLETE.
O2: Economic validation readiness - COMPLETE.
O3: Operational research policy approval - COMPLETE.
O4: Provider qualification - IN PROGRESS.
O5: Operational integration - PENDING.
O6: Configuration freeze - PENDING.
O7: Prospective economic validation - PENDING.
O8: AI/ML champion revalidation - PENDING.
O9: Controlled paper trading - PENDING.
O10: Automated operational workflow - PENDING.
O11: Live trading readiness - PENDING.

These are operational planning identifiers adopted
after the final local engineering closure.

## 17. Protected baseline and authorization

Production champion SHA256:

85ce7c1d09b856cef35d014094e4be1af1354ed371d2d124fce52117f28250ce

Preserve reserved October 2026 evaluation data.

No authorization for:

- Market-data API requests.
- Market dataset downloads.
- Production pipeline execution.
- Strategy execution.
- Historical backtesting.
- Model fitting or retraining.
- Champion promotion or replacement.
- Operational paper trading.
- Live trading.
- Paid external services.
- Cloud deployment.

Documentation-only provider research was authorized.

Current maintenance scope is local documentation
synchronization and controlled backup preparation.

## 18. Source control and backup

Pre-synchronization Git HEAD:

4e3d495c23da6bf814831f4b1df8c7074ad7d9d9

Pre-synchronization working tree entries: 9136.

- Data: 8918.
- Application: 113.
- Tests: 80.
- Documentation: 21.
- Other: 4.

GitHub synchronization remains pending until a
reviewed commit and push are completed.

Existing verified USB backup:
2026-11-29, 39586 source files, 25.639 GiB.
Full source-file SHA256 verification passed.

2026-12-02 preliminary Robocopy comparison:
39586 skipped, zero copied, zero failed,
zero reported mismatches.

This preliminary comparison is not a fresh
content-hash verification.

Destination-only files are preserved.
Physical restore exercise remains outstanding.

Final documentation backup and GitHub verification
must be performed after this checkpoint is written.
