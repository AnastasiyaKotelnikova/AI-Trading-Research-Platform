# Historical Data Validation Report

**Project:** AI Trading Research Platform
**Date:** November 13, 2026
**Phase:** 3 ? AI Research Engine
**Task:** 2 ? Historical Data Validation
**Status:** Discovery complete; remediation pending
**Dataset approval:** NOT APPROVED FOR RETRAINING

## 1. Scope

This report summarizes the read-only historical-data
investigation conducted through Steps 50?57.

The investigation did not retrain models, replace the
champion, download market data, or modify datasets.

This report is not evidence of complete data validation.

## 2. Historical Data Inventory

Price-history symbols: 4,211
Feature-history symbols: 4,093
Cache-history symbols: 4,030

Candidate dataset:
- File: data/historical_ml_dataset_candidate.csv
- Observations: 3,602,323
- Symbols: 3,902

Coverage gaps:
- Price-history symbols without feature files: 119
- Feature-history symbols without price files: 1 (TBH)
- Feature-history symbols absent from candidate: 191
- Candidate symbols without feature files: 0

Among the 119 missing feature files, 59 symbols have
at least 100 price-history rows.

Among the 191 candidate omissions, 131 symbols have
at least 100 feature-history rows.

These are unexplained omissions, not confirmed defects.
Row counts alone do not establish candidate eligibility.

## 3. Existing Data Safeguards

Code inspection identified safeguards for invalid dates,
missing OHLCV fields, nonpositive prices, negative volume,
OHLC inconsistencies, and selected dataset integrity checks.

Zero-volume observations remain permitted.

Existing safeguards do not establish that all historical
observations are market-realistic or execution-eligible.

## 4. Momentum Feature Compatibility

Historical feature generation:
app/features.py

Momentum_Acceleration = Return_5D - Return_20D

Live scanner feature generation:
app/feature_engineering.py

Momentum_Acceleration = Return_5D - Return_20D / 4

Step 51 flagged 3,583,287 candidate rows as differing
from the live formula using a 0.0001 tolerance.

The historical and live definitions are inconsistent.

Proposed future definition:
Return_5D - Return_20D / 4

This proposal is NOT an approved code change.

Required:
- Establish versioned feature definitions.
- Verify training/inference compatibility.
- Preserve existing model and dataset artifacts.
- Validate corrected data before retraining.

## 5. Zero-Volume Observations

Candidate zero-volume observations: 21,016
Positive labels among them: 2,773

Zero-volume rows require an explicit trading eligibility
policy. The small aggregate effect on label frequency
does not establish execution realism.

## 6. Extreme Returns

Candidate observations flagged by the diagnostic
absolute-return threshold of 1,000%: 344

The threshold is diagnostic, not an approved filter.

Required:
- Review corporate-action and price-adjustment handling.
- Establish consistent data-quality policies.
- Avoid arbitrary deletion of extreme observations.

## 7. Future-Outcome Filtering

Historical builders exclude observations where:

Future_Return_5D >= 100

This filtering uses future outcomes and can create
selection bias.

Required:
- Review and justify or replace the rule.
- Evaluate its impact on historical model validation.

## 8. Stock-Universe Exclusions

The following ETF blocklist symbols were absent from
the inspected historical datasets:

SOXL, NVDL, NVDX, TQQQ, SQQQ, SPXL, SPXS

Explicit references were found in:
- app/etf_filter.py
- app/scanner.py
- app/scanner_backup.py

Enforcement in the active integrated scanner remains
unverified.

LUCY was present in the inspected data layers.
No explicit LUCY reference was found in the Step 57
source search.

No LUCY exclusion is authorized by this report.

## 9. Model Artifact Identity

SHA-256 comparison established:

champion_model.pkl = model_v33.pkl

optimized_trading_model.pkl is a different artifact.

The live historical prediction loader references:
data/models/optimized_trading_model.pkl

The documented research champion is model_v33.

The optimized model's training provenance and feature
compatibility remain unresolved.

These are explicit inputs to Task 3 ? Model Governance
Integration and Validation.

## 10. Documentation and Repository Safety

Step 58 confirmed that the repository contains extensive
untracked files and potentially unfinished local work.

The latest observed HEAD was:
4e3d495

docs/SESSION_STATE.md was present as an untracked file.

An earlier documented cache count of 717 differs from
the Step 56 inventory of 4,030 cache symbols.

The difference requires reconciliation before treating
either figure as a current authoritative total.

Do not run destructive Git cleanup or indiscriminate
staging, reset, or pull operations.

## 11. Validation Decision

Historical inventory: COMPLETE
Initial data-quality investigation: COMPLETE
Full data-quality remediation: PENDING
Historical candidate approved for retraining: NO
Model feature compatibility: UNRESOLVED
Model promotion approved: NO
Live automated trading approved: NO

The existing training lock must remain active.

## 12. Next Roadmap Task

Task 3 ? Model Governance Integration and Validation

Verify:
1. Active model selection and artifact identity.
2. Historical model feature compatibility.
3. Model-quality evaluator integration.
4. Champion manager and tracker behavior.
5. Retired-model exclusions, including model_v27.
6. Recommended versus active champion consistency.
7. Error handling, logging, and reproducibility.

Task 2 unresolved findings remain blocking requirements
for future dataset approval, retraining, and promotion.

No model replacement is authorized by this report.
