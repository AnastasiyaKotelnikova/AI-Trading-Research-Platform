# Historical Data and Execution Evidence Plan

Checkpoint: PHASE4-DATA-EVIDENCE-STRATEGY-c4dd61d9a6dc

Recorded UTC: 2026-11-26T01:08:31+00:00

Git HEAD: 4e3d495c23da6bf814831f4b1df8c7074ad7d9d9

## Decision

MINIMUM_VIABLE_DATA_EVIDENCE_STRATEGY_SELECTED

Provider documentation assessment: COMPLETE.

External provider empirical acceptance: NOT GRANTED.

Historical data certification: NOT GRANTED.

Reusable backtesting infrastructure: ACCEPTED.

Professional backtesting: IN PROGRESS.

## Existing data providers

Retain Yahoo Finance for existing historical research,
daily feature generation and exploratory workflows.

Retain Finnhub for its existing quote-provider role.

Do not replace or modify either production provider
as part of this planning milestone.

Known limitations:

- Yahoo auto_adjust=False does not independently
  establish fully unadjusted as-traded OHLC.
- Current tradable symbols are not a certified
  historical point-in-time security universe.
- Complete delisted-security coverage is not established.
- Existing corporate action evidence is incomplete.
- Existing historical snapshots do not establish
  historical point-in-time availability.

## External provider comparison

### Massive

Selected as the first feasibility candidate.

Provider documentation describes:

- Two years of historical bars on the free Basic plan.
- Five years of historical bars on the Starter plan.
- Date-specific historical ticker reference queries.
- Historical coverage of subsequently delisted securities.
- Unadjusted REST bars using adjusted=false.
- Separate split and dividend records.
- Unadjusted bulk files on eligible paid plans.

Limitations:

- Free historical coverage cannot replace the complete
  existing July 2022 onward research dataset.
- Actual API entitlements remain unverified.
- Historical symbol identity and ticker reuse require care.
- Corporate action completeness remains unverified.
- Delisting proceeds and unsupported corporate actions
  require explicit treatment.
- Historical revisions and knowledge-time provenance
  require additional evidence.

### Sharadar

Alternative candidate.

Provider documentation describes:

- Historical daily US equity prices.
- Active and delisted securities.
- Corporate actions and company reference data.
- Split-adjusted OHLC and unadjusted close.

Fully unadjusted OHLC requires reconstruction under
the provider's documented methodology.

### Norgate Data

Alternative candidate.

Provider documentation describes:

- Historical security coverage.
- Delisted stocks on Platinum and Diamond plans.
- Historical index constituent data.
- Free trial availability.

Python integration, as-traded price semantics,
security coverage and licensing require evaluation.

## Sources reviewed

Provider documentation reviewed during planning:

https://massive.com/knowledge-base/article/how-much-historical-stock-data-does-massive-have

https://massive.com/knowledge-base/article/does-massive-have-a-downloadable-security-master

https://massive.com/knowledge-base/article/is-massives-stock-data-adjusted-for-splits-or-dividends

https://massive.com/docs/flat-files/stocks/overview

https://sharadar.com/prices

https://sharadar.com/docs/stocks

https://norgatedata.com/data-content-tables.php

https://norgatedata.com/data-package-faq.php

These are provider documentation claims, not independently
verified historical data certification.

No binding subscription price or purchase authorization
has been established.

## Proposed external feasibility evaluation

Status: NOT AUTHORIZED OR EXECUTED.

Use a bounded free-tier evaluation before considering
paid historical data.

Required evidence:

1. Actual available historical date coverage.
2. Historical ticker membership on selected dates.
3. Availability of subsequently delisted securities.
4. Stable security identity across ticker changes.
5. Raw as-traded price semantics across known splits.
6. Dividend ex-date, payment date and cash amount.
7. Split effective date and ratio.
8. Treatment of missing and non-trading sessions.
9. Corporate action coverage and limitations.
10. Reproducible raw response snapshots and fingerprints.

Do not certify dataset completeness based only on
successful sample responses.

No research model scoring, fitting or portfolio
simulation is required for provider feasibility.

## Cost control

No paid subscription is approved.

Evaluate the free tier first.

Before any paid purchase, establish:

- Current subscription price.
- Historical coverage required.
- API limits and bulk download entitlements.
- Licensing and local data retention rights.
- Cancellation conditions.
- Whether the source resolves a material research blocker.

Do not automatically purchase or renew subscriptions.

## Execution evidence

Reuse the accepted research_execution_costs module.

Future economic validation requires independently
defensible transaction cost assumptions.

Broker commission schedules can establish explicit fees.

Historical spreads, order size, liquidity and execution
observations are needed to support slippage assumptions.

Configurable slippage is not empirically calibrated
slippage.

No cost parameters are optimized using observed results
from the closed research experiment.

## Roadmap priority reconciliation

The existing DEVELOPMENT_RULES identify unresolved
higher-priority requirements:

Priority 2: Model Governance Integration.

- Validate app/model_quality_evaluator.py.
- Validate app/champion_manager.py.
- Verify integration in app/daily_pipeline.py.
- Confirm retired-model exclusions.
- Verify recommendation outputs and failure handling.

Priority 3: Trade-History Reconciliation.

- Reconcile KOD, CNMD and REZI research trades.
- Verify historical exit evidence.
- Update feedback only after appropriate reconciliation
  and authorization.

The accepted Phase 4 infrastructure does not close
these earlier outstanding requirements.

External historical data certification is a dependency
that may require separate data access authorization.

Continue independent governance engineering while this
external dependency remains unresolved.

## Next engineering objective

MODEL_GOVERNANCE_INTEGRATION_RECONCILIATION

Status: PROPOSED_PENDING_CURRENT_SOURCE_CONFIRMATION.

Resume the documented unfinished governance integration
task using the current accepted source state.

Do not restart previously accepted governance checks.

Use the smallest necessary source inspection to identify
the exact outstanding integration gap.

Production training and promotion locks must remain
in force.

Do not execute the production daily pipeline.

## Governance restrictions

Closed research experiment remains CLOSED.

Additional model fitting: NOT AUTHORIZED.
October reserved evaluation: NOT AUTHORIZED.
Historical simulations: NOT AUTHORIZED BY THIS PLAN.
Production dataset replacement: PROHIBITED.
Production champion replacement: PROHIBITED.
Paid data acquisition: NOT AUTHORIZED.
Paper trading: NOT APPROVED.
Live trading: PROHIBITED.
