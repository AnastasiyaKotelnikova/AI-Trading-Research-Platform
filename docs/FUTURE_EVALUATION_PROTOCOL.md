# Future Strategy Evaluation Protocol

Checkpoint: BACKTEST-WORKFLOW-ACCEPTANCE-51862fa0ca00

Recorded UTC: 2026-11-26T02:11:25.756091+00:00

Status: PROPOSED_REQUIREMENTS_NOT_EXECUTION_AUTHORIZATION

## Purpose

Define the requirements for a new independently
governed research experiment.

This document is not authorization to train a model,
generate new strategy predictions, execute historical
simulations, or unlock production functionality.

## 1. Research hypothesis

Before execution, identify a specific economically
motivated research hypothesis.

Define the intended trading horizon, candidate
universe, signal timing, entry rules, exit rules,
portfolio construction and risk constraints.

Do not choose a strategy solely because it performed
well on previously observed test results.

## 2. Data independence

Document the complete date ranges used for:

- Model development.
- Feature development.
- Model selection.
- Strategy development.
- Historical validation.
- Final independent evaluation.

Previously inspected outcomes must not be represented
as untouched independent evaluation data.

The October 2026 reserved window from the closed
experiment must remain preserved.

Use a separately governed future evaluation period.

The exact evaluation dates remain undecided.

## 3. Data provenance

Require explicit source and artifact fingerprints.

Document:

- Historical universe construction.
- Security identity and ticker changes.
- Delisted security treatment.
- Corporate action coverage.
- As-traded execution price semantics.
- Missing-data handling.
- Point-in-time information availability.
- Provider licensing and permitted usage.

Existing local data remains provisional.

Massive licensing clarification remains deferred.

Do not introduce additional Massive data into ML
evaluation without appropriate usage clearance.

## 4. Model governance

The production champion is not automatically eligible
for the new experiment.

Any proposed research model must have a separately
documented identity, training dataset, configuration
and evaluation purpose.

No model fitting is authorized by this protocol.

The previous research experiment remains closed.

## 5. Execution assumptions

Freeze the following before observing new results:

- Starting capital.
- Position limits.
- Allocation rules.
- Liquidity requirements.
- Signal-to-entry delay.
- Holding period.
- Stop and target rules.
- Commission assumptions.
- Slippage assumptions.
- Corporate action treatment.
- Missing execution data policy.

Use the accepted unified research backtesting engine.

Do not select execution assumptions retrospectively
to improve the observed strategy performance.

Cost assumptions must be defensible and documented.

Empirical execution cost calibration remains pending.

## 6. Comparison strategies

Include relevant comparisons such as:

- Cash.
- SPY.
- QQQ.
- Model-independent liquidity ranking.
- Predefined random-selection baselines.

Match evaluation windows and document differences
in transaction costs and execution assumptions.

The current benchmark helper is a descriptive
close-to-close comparison, not a fully executable
benchmark portfolio.

## 7. Performance evaluation

Report at minimum:

- Net portfolio return.
- Dollar profit and loss.
- Maximum drawdown.
- Dollar profit factor.
- Trade count and exposure.
- Transaction costs.
- Performance by independent evaluation window.
- Benchmark excess returns.
- Dependence on unusually profitable trades.
- Missing-data and corporate-action limitations.

Report uncertainty and sample-size limitations.

Freeze numerical acceptance thresholds before
observing new independent results.

No new numerical economic thresholds are approved
by this document.

## 8. Authorization gates

Gate A: Research hypothesis and data contract approved.

Gate B: Independent evaluation period and strategy
configuration frozen.

Gate C: Explicit authorization for any model fitting
or historical strategy execution.

Gate D: Technical execution acceptance.

Gate E: Independent economic acceptance.

Gate F: Separate authorization for controlled
paper trading.

Gate G: Separate production and live-trading approval.

No gate may be inferred from synthetic test success.

## 9. Current disposition

Protocol requirements: PROPOSED.

New experiment: NOT AUTHORIZED.

Evaluation dates: NOT SELECTED.

Strategy configuration: NOT SELECTED.

Economic acceptance thresholds: NOT APPROVED.

Historical data certification: PENDING.

Production pipeline: LOCKED.

## 10. Next development objective

Select a defensible future evaluation design and
determine whether its data requirements can be met
using permitted local inputs or prospective capture.

Do not repeat the closed experiment.

Do not create additional execution infrastructure
without a demonstrated material requirement.
