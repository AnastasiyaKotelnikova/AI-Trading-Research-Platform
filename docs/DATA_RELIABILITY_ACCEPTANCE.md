# Historical Data Reliability Acceptance Record

Date: 2026-11-22
Project: AI Trading Research Platform
Milestone: 1 - Historical Data Reliability

## 1. Objective

Establish whether the corrected historical ML dataset is
suitable for controlled model evaluation.

## 2. Confirmed Historical Defect

The original historical ML builder used a grouped negative
shift followed by a trailing rolling window.

This did not calculate the intended next-five-trading-row
maximum and minimum.

Consequently, historical trade labels derived from these
outcomes were affected.

## 3. Dataset Comparison

Production rows: 3,602,323
Candidate rows: 3,602,323

Changed Successful_Trade labels: 177,499
Changed-label percentage: approximately 4.93%

Production positive labels: 764,849
Candidate positive labels: 905,528

The previously reviewed 27 non-outcome columns matched
between production and candidate datasets.

Future_Return_5D and Future_Return_20D also matched.

## 4. SSP Exception Resolution

The March 11, 2025 SSP source row exists in both price
history and feature history.

It is absent from the final historical ML datasets.

Including the source row reproduces the previously
unexplained original and candidate extrema.

The SSP investigation is closed.

## 5. Existing Model Status

Current champion: model_v33 RandomForest.

Historical reported metrics:
ROC-AUC: 0.669
F1: 0.467

These are previously recorded metrics, not independently
validated performance on the corrected dataset.

The champion model remains unchanged.

The optimized historical model also remains unchanged.

## 6. Acceptance Decision

Status: PROVISIONALLY ACCEPTED FOR CONTROLLED EVALUATION

The corrected candidate dataset may be used for isolated,
controlled model evaluation after evaluation safeguards
are verified.

It is NOT approved to replace the production dataset.

Existing models are NOT approved for automatic promotion.

Live trading is NOT authorized.

## 7. Remaining Acceptance Requirements

- Confirm the intended corrected future-window definition.
- Verify candidate dataset integrity and required features.
- Verify chronological training, validation, and test splits.
- Prevent test-set selection bias and future-data leakage.
- Evaluate candidate models independently.
- Preserve champion and production artifacts.
- Require explicit approval before model promotion.

## 8. Next Milestone

Milestone 2 - Model Governance

Objective:
Establish a controlled model evaluation and promotion
process that protects existing production models.

## 9. Safety Rules

No automatic retraining.
No automatic champion replacement.
No live trading.
No modification of production datasets.
No destructive Git operations.
