# Prospective Operational Research Design - Draft

Checkpoint: PROSPECTIVE-PREPARATION-ENGINEERING-D6E2D50C3D5F

Recorded UTC: 2026-11-26T18:06:06.979939+00:00

Status: PROPOSED_NOT_APPROVED_NOT_FROZEN

## Research hypothesis

A transparent long-only momentum strategy with trend
confirmation may provide an economically useful
model-independent reference for subsequent ML research.

This hypothesis is untested.

## Proposed strategy configuration

- Starting simulated capital: USD 7000.
- Minimum stock price: USD 5.
- Minimum trailing average daily dollar volume: USD 1000000.
- Liquidity lookback: 20 completed sessions.
- Momentum lookback: 20 completed sessions.
- Maximum concurrent positions: 5.
- Maximum position allocation: 20 percent of equity.
- Maximum total exposure: 90 percent of equity.
- Minimum cash reserve: 10 percent of equity.
- Maximum planned trade risk: 1 percent of equity.
- Maximum aggregate planned trade risk: 5 percent of equity.
- Maximum sector exposure: 40 percent of equity.
- Maximum holding period: 10 sessions.
- Stop loss: 5 percent.
- Profit target: 10 percent.
- Direction: long only.
- Margin and leverage: prohibited.
- Model dependency: none.
- Signal timing: after completed exchange session.
- Earliest entry: following exchange session open.

## Proposed signal formula

Use point-in-time adjusted closing prices for signals.

R20 = current adjusted close / adjusted close
20 sessions earlier - 1.

Require:

- R20 greater than zero.
- Current adjusted close greater than SMA20.
- SMA20 greater than SMA50.
- Price and liquidity requirements satisfied.

Rank eligible candidates by descending R20.

Resolve exact ranking ties by ascending canonical ticker.

Use as-traded unadjusted prices for simulated execution.

The detailed universe, security eligibility, dollar-volume
price basis, adjustment methodology, indicator warmup,
allocation rule, exit priority and holding-period
counting conventions require approval before freezing.

Stop-based planned risk is not a guaranteed loss limit.

## Proposed observation design

- Minimum observation: 60 trading sessions.
- Extended observation: 120 trading sessions.
- Exact evaluation dates: UNDECIDED.
- Evaluation window policy: UNDECIDED.
- Independent development-history reconciliation: PENDING.

The reserved October 2026 window must remain preserved.

## Required comparisons

- Cash.
- SPY.
- QQQ.
- Model-independent liquidity ranking.
- Predefined random-selection baseline.

Executable comparison methods, cost treatment and
random-selection configuration remain undecided.

## Outstanding operational requirements

1. Permitted market data source and provider licensing.
2. Point-in-time security universe and identity evidence.
3. Corporate action and delisted-security coverage.
4. Actual source artifact verification.
5. Persistent evidence storage and independent anchors.
6. Trusted capture timestamps.
7. Missed-capture and missing-session handling.
8. Exact strategy and execution semantics.
9. Defensible transaction cost assumptions.
10. Approved numerical economic acceptance thresholds.
11. Exact independent evaluation dates.
12. Manifest integration with accepted execution engine.

No actual collection or execution is authorized.

## Approval status

Hypothesis: PROPOSED.

Data contract: NOT APPROVED.

Strategy parameters: PROPOSED.

Transaction costs: UNDECIDED.

Economic thresholds: UNDECIDED.

Evaluation dates: UNDECIDED.

Configuration frozen: NO.

Operational collection authorized: NO.

Historical execution authorized: NO.

Model fitting authorized: NO.

Paper trading authorized: NO.

Live trading authorized: NO.


## Operational design refinement

Recorded UTC: 2026-11-26T18:28:14.599603+00:00

Status: PROPOSED_NOT_APPROVED_NOT_FROZEN

### Market data decision

Monthly market data budget: USD 0.

Paid subscriptions are excluded.

External provider support inquiry and validation are deferred
at the user's direction.

Alpaca Basic remains an unverified provider candidate.

Existing local data remains provisional.

No additional provider acquisition is authorized.

Provider licensing, retention permissions, corporate action
coverage and point-in-time universe coverage remain unresolved.

Development may continue without operational data certification.

### Detailed proposed strategy

- Starting simulated capital: USD 7000.
- Long-only model-independent momentum.
- Minimum as-traded stock price: USD 5.
- Minimum average daily dollar volume: USD 1000000.
- Liquidity lookback: 20 completed exchange sessions.
- Momentum lookback: 20 completed exchange sessions.
- Indicator warmup: at least 50 completed sessions.
- Signal prices: point-in-time adjusted closes.
- Execution prices: as-traded unadjusted prices.
- Dollar volume: as-traded close multiplied by reported volume.
- Momentum: adjusted close divided by adjusted close
  20 sessions earlier, minus one.
- Require positive 20-session momentum.
- Require adjusted close greater than SMA20.
- Require SMA20 greater than SMA50.
- Rank descending by 20-session momentum.
- Break exact ties by ascending canonical ticker.
- Signal calculation after completed exchange session.
- Earliest hypothetical entry: next exchange session open.
- Maximum concurrent positions: 5.
- Maximum position allocation: 20 percent of equity.
- Maximum total exposure: 90 percent of equity.
- Minimum cash reserve: 10 percent of equity.
- Maximum sector exposure: 40 percent of equity.
- Maximum planned trade risk: 1 percent of equity.
- Maximum aggregate planned trade risk: 5 percent of equity.
- Stop loss: 5 percent from simulated entry.
- Profit target: 10 percent from simulated entry.
- Maximum holding period: 10 exchange sessions.
- Entry session counts as holding session one.
- Whole-share sizing only.
- No margin, leverage or duplicate active positions.

### Proposed execution conventions

- Skip candidates when insufficient capital is available.
- Preserve candidate rejection reasons.
- Do not fabricate missing execution prices.
- Skip entries with missing entry prices.
- Block candidates with unknown corporate action evidence.
- Use conservative stop-first handling when both stop and
  target are touched within the same daily bar.
- Use adverse opening price for gaps through stops.
- Apply transaction costs to simulated fills.
- Do not retrospectively replace candidate rankings.
- Existing positions are not increased by repeated signals.

These conventions require reconciliation with the accepted
execution engine before operational configuration freeze.

The exact time-exit fill convention and corporate-action
adjustment semantics remain subject to engine reconciliation.

### Proposed transaction cost assumptions

- Base commission assumption: USD 0 per order.
- Base slippage assumption: 10 basis points per side.
- Additional slippage sensitivity: 5, 25 and 50 basis points.

Applicable regulatory fees and empirical execution cost
calibration remain unresolved.

These are assumptions, not verified execution costs.

### Proposed economic acceptance criteria

- Net portfolio return: strictly positive.
- Maximum drawdown: no more than 15 percent.
- Net dollar profit factor: at least 1.20.
- Completed trades: at least 30.
- Excess return over SPY: strictly positive.
- Excess return over QQQ: strictly positive.
- Largest winning trade contribution to gross winning
  trade profits: no more than 30 percent.
- Captured session coverage: at least 95 percent.
- Minimum observation: 60 trading sessions.
- Extended observation: 120 trading sessions.

Numerical thresholds are proposed, not approved.

The exact uncertainty method, benchmark execution semantics,
evaluation dates and observation decision policy remain open.

No threshold may be retrospectively optimized against
prospective evaluation outcomes.

### Governance

Cumulative accepted engineering tests: 1049.

Combined prospective engineering acceptance: 96/96.

No new engineering tests are claimed by this refinement.

Actual hypothesis approval: NOT GRANTED.
Data contract approval: NOT GRANTED.
Actual configuration frozen: NO.
Historical data certification: NOT GRANTED.
Economic acceptance: NOT GRANTED.
Prospective collection: NOT STARTED.
Strategy execution: NOT AUTHORIZED.
Model fitting: NOT AUTHORIZED.
Champion promotion: NOT AUTHORIZED.
Production pipeline: LOCKED.
Paper trading: NOT AUTHORIZED.
Live trading: NOT AUTHORIZED.

### Next objective

Reconcile the proposed strategy and execution conventions
with the accepted research backtesting workflow.

Reuse accepted execution, portfolio and risk infrastructure.

Do not create a second backtesting engine.

Implement only demonstrated missing integration requirements.

Do not execute historical or prospective strategies without
separate authorization.

The reserved October 2026 window remains protected.
