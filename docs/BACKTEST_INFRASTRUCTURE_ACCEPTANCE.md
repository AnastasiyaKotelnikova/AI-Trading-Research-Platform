# Backtesting Infrastructure Acceptance

Checkpoint: PHASE4-BACKTEST-INFRASTRUCTURE-c4dd61d9a6dc

Recorded UTC: 2026-11-26T00:51:42+00:00

Git branch: main

Git HEAD at checkpoint: 4e3d495c23da6bf814831f4b1df8c7074ad7d9d9

## Formal disposition

REUSABLE_BACKTESTING_INFRASTRUCTURE_ACCEPTED

Phase 4 professional backtesting remains IN PROGRESS.

Infrastructure engineering acceptance is granted for
the documented synthetic acceptance scenarios.

Historical market data certification is NOT GRANTED.
Economic strategy acceptance is NOT GRANTED.
Professional backtesting acceptance is NOT GRANTED.

## Accepted engineering components

| Component | Accepted test cases | Result |
|---|---:|---|
| Session-level execution | 22 | PASS |
| Chronological portfolio scheduler | 28 | PASS |
| Exchange calendar | 22 | PASS |
| Corporate action accounting | 24 | PASS |
| Portfolio corporate action integration | 26 | PASS |
| Market data provenance | 28 | PASS |
| Transaction execution costs | 36 | PASS |
| Scheduler execution cost integration | 28 | PASS |
| Unified research backtesting | 32 | PASS |
| Total distinct test cases | 246 | PASS |

The total is cumulative across previously executed
acceptance suites, not a single simultaneous regression
execution.

The final unified engine acceptance suite passed 32 tests.

No acceptance tests were repeated for this documentation
checkpoint.

## Unified architecture

Entry point:

app/research_backtest_engine.py
run_research_backtest(...)

Execution sequence:

1. Fingerprint-bound frozen candidate loading.
2. Exchange-calendar and holding-horizon construction.
3. Market data provenance assessment.
4. Strict or provisional input-contract enforcement.
5. Fingerprint-bound price and corporate action loading.
6. Chronological portfolio execution.
7. Explicit transaction cost and slippage accounting.
8. Verified dividend and stock split accounting.
9. Cash, positions and equity reconciliation.
10. Research-only results with configuration fingerprints.

The unified entry point reuses accepted implementation
modules instead of introducing a parallel execution engine.

## Accepted accounting behavior

- Next-session entry.
- Frozen daily rank priority.
- Whole-share sizing.
- Fee-inclusive and slippage-inclusive capital constraints.
- Position limits and duplicate-position protection.
- No same-session exit proceeds funding new entries.
- Conservative stop-first ambiguous-bar handling.
- Adverse market and stop execution slippage.
- Profit-target limit price protection.
- Explicit transaction costs without legacy double charging.
- Verified dividend entitlement and receivables.
- Dividend cash payment timing.
- Whole-share split and reverse-split adjustments.
- Split-adjusted stop and target thresholds.
- Unsupported fractional split blocking.
- Missing active-position market data blocking.
- Negative cash and execution funding protection.
- Deterministic research results.

## Remaining limitations

1. Provenance attestations are not independent historical
   market data certification.

2. Point-in-time universe membership, delisted securities,
   survivorship bias and historical source accuracy require
   appropriate independent evidence.

3. Complete corporate action coverage, as-traded price
   semantics and unsupported action types remain external
   data and accounting limitations.

4. Slippage and commission assumptions are configurable
   but have not been empirically calibrated.

5. Partial fills, market impact and settlement restrictions
   are not comprehensively modeled.

6. Frozen candidate fingerprints establish reproducibility,
   not independent proof of point-in-time signal generation.

7. The unified CSV interface loads input snapshots in
   memory. Large-scale execution capacity is not established.

8. A successful technical backtest does not establish
   strategy profitability or production readiness.

9. Strict input-contract acceptance relies partly on
   supplied provenance declarations and evidence.

10. The cumulative test count does not imply that every
    possible market condition has been validated.

## Closed research experiment

Research experiment:
20261125_203041_213632_682fde0e

Final disposition:
RESEARCH_EXPERIMENT_CLOSED_ECONOMIC_ACCEPTANCE_NOT_GRANTED

Research model promotion: REJECTED.

Frozen F1-F3 aggregate return: -3.918616 percent.
Profitable windows: 1 of 3.
Dollar profit factor: approximately 0.826785.

The experiment must not be reopened through threshold
optimization, additional fitting or repeated simulations.

October reserved evaluation remains unused.

Production champion v33 remains unchanged.
Its historical status does not establish acceptance on
the corrected research dataset.

## Remaining Phase 4 acceptance requirements

- Identify independently supportable point-in-time
  market data and corporate action sources.
- Establish an appropriate historical data certification
  and universe coverage contract.
- Establish defensible execution cost assumptions.
- Define a separately governed future evaluation protocol
  before any new strategy experiment.
- Validate performance against relevant market and
  model-independent benchmarks under realistic costs.
- Require independent economic acceptance before
  progressing toward controlled paper trading.

## Proposed next development objective

PHASE4_HISTORICAL_DATA_AND_EXECUTION_EVIDENCE_PLAN

Status: PROPOSED_PENDING_ROADMAP_RECONCILIATION

The next objective is to determine how the remaining
external evidence requirements can be satisfied.

Do not create additional standalone execution modules
without a demonstrated material requirement.

Do not repeat accepted infrastructure investigations.

No new research experiment, model fitting, historical
portfolio simulation or reserved October evaluation
is authorized by this checkpoint.

## Governance

Production training: PROHIBITED.
Production dataset replacement: PROHIBITED.
Champion replacement or promotion: PROHIBITED.
Paper trading approval: NOT GRANTED.
Live trading: PROHIBITED.

## Accepted artifact fingerprints

- `app\features.py`: `8c6aa2fce2865f5fa635d7e5120e8819bab3c24b1156b82aa7e7f132f96308a3`
- `app\research_backtest_engine.py`: `c4dd61d9a6dc0d6cd639cb6bdc31ee0eba746abe94a9900dbc33b146279e5e65`
- `app\research_corporate_actions.py`: `3c0cdaba166ab89561017ab4db6780be15845312363ef1d6cd9697f41a8d5a38`
- `app\research_daily_portfolio.py`: `fa6b9afa8054fbb72fe7c5131b4440cee8be302f7701c489d2daf4c3a764b37e`
- `app\research_data_provenance.py`: `5f4e88e8697628b42ddc88d6b69f7874cadc2482159fd805dff625876d14aef0`
- `app\research_exchange_calendar.py`: `263d444ff3dec47f31cbccc1d15f6d761be372615e2e2499c246beeaf81f456e`
- `app\research_execution_costs.py`: `2189dce7d20a39e8e824ca758cf2b2840488904fd71301658a38e32a341054b7`
- `app\research_portfolio_runner.py`: `144f94021252789eb2e72e7efc83d63116fdb37260391f880f3291cb69d1ca27`
- `app\research_portfolio_scheduler.py`: `c5ebbc1efe0e6d5065ae83a9b325caf2f1c1280e9e69f1db5b8eef9a67760bc1`
- `app\research_trade_execution.py`: `06d1e85df11a6d83c8f21890074f9b89f3a9c5405379f978e1330eef5ea2757b`
- `app\train_model.py`: `16f8316f3a10e197eccfd43e7b77a9f2023958b4298095d1ae6b62a224741099`
- `data\models\champion_model.pkl`: `85ce7c1d09b856cef35d014094e4be1af1354ed371d2d124fce52117f28250ce`
- `data\models\model_metrics.csv`: `24b86d0478e25c9c0d739a8fb7417fd0389abe78739c8d50e954ce25a0c5a2d8`
- `data\research\forward_validation\f1_f3_final_research_disposition.json`: `90396a011209aacc806c53f0fd45df468c6eec27efba008f8306827e644e0848`
- `tests\test_research_backtest_engine.py`: `c7747ad6455bc4e336ded64ce57b8289c746b163f586dd551bb0fddadb1b3e64`
- `tests\test_research_corporate_actions.py`: `10a576f617503722374ce68d13ef72a08b8bc94a223cadd79c510096e1e08006`
- `tests\test_research_data_provenance.py`: `4f6667dec52be96c600dce8e767987f42f716020894dad62cfbec4bd5e22d5b9`
- `tests\test_research_exchange_calendar.py`: `abf0a9b63205b52a03b1af9c010befb8870e32bf86574c56ed3363778c977bce`
- `tests\test_research_execution_costs.py`: `3974eecc87c8b3fa7f185b4c83ce18719263b00592a0537397c1d746638d347c`
- `tests\test_research_portfolio_corporate_actions.py`: `b096cc5c3e29d0956ba6e2cc9ef1e593f56a0aa5612578dd58c48f3bbef82696`
- `tests\test_research_portfolio_execution_costs.py`: `245a2610a4c2afc580ee4e631ac76ca0659637b6f8379b762f4b1e7d49e212ae`
- `tests\test_research_portfolio_scheduler.py`: `085beaaef9aad7b9703ada92f24024530dae9f6082ef2ed269a3aea9e19e61dc`
- `tests\test_research_session_execution.py`: `9a3bec0dd920f0f68f244410141705faea4662517ba39eca25403c1c1c2335be`
