# O8-A Champion Provenance and Compatibility Audit

## 1. Audit position

Parent Git checkpoint a30c165.
Protected research champion model_v33.
Registration date 2026-07-28.
Audit scope limited to read-only offline inspection.

Artifact integrity and source compatibility were inspected.
Independent predictive and economic revalidation remain pending.

## 2. Protected artifacts

Champion and versioned artifact SHA256

85ce7c1d09b856cef35d014094e4be1af1354ed371d2d124fce52117f28250ce

Protected registry SHA256

24b86d0478e25c9c0d739a8fb7417fd0389abe78739c8d50e954ce25a0c5a2d8

Protected working training source SHA256

16f8316f3a10e197eccfd43e7b77a9f2023958b4298095d1ae6b62a224741099

Both model artifacts matched the accepted governance fingerprint.
The registry contains one model_v33 registration with Champion status.

## 3. Historical configuration correction

Static serialized instruction inspection and original Git source
agree on the following Random Forest configuration.

| Parameter | Reconciled value |
|---|---|
| n_estimators | 100 |
| max_depth | 15 |
| min_samples_split | 2 |
| min_samples_leaf | 10 |
| max_features | sqrt |
| class_weight | balanced |
| random_state | 42 |
| criterion | gini |
| bootstrap | True |
| n_jobs | -1 |

Earlier descriptions of 500 estimators and maximum depth 20
do not describe the protected model_v33 artifact.

This reconciliation supersedes those two historical parameter
claims. Earlier records remain preserved for audit purposes.

## 4. Feature and dependency compatibility

The original committed trainer, protected working trainer and
current primary prediction source share the same 20 ordered
feature names.

1. `Volume`
2. `Return_5D`
3. `Return_10D`
4. `Return_20D`
5. `RSI`
6. `RSI_Change`
7. `SMA20`
8. `SMA50`
9. `Above_SMA20`
10. `Above_SMA50`
11. `SMA_Gap`
12. `Momentum_Acceleration`
13. `Average_Volume`
14. `RVOL`
15. `Volatility_20D`
16. `ATR`
17. `ATR_Percent`
18. `Range_Position`
19. `Distance_From_52W_High`
20. `Volume_Trend`

All 20 names were located in the serialized metadata sample.

The separate historical prediction path uses 19 features and
omits Volume. Compatibility with that path is not established.

The installed scikit-learn version was 1.9.0.
The serialized metadata contained a matching version indicator.

No deserialization, inference or runtime compatibility testing
was performed. Complete training environment reproduction
remains unverified.

## 5. Historical registry metrics

| Metric | Recorded value |
|---|---:|
| Training records | 3504289 |
| Accuracy | 0.5514005345084358 |
| Precision | 0.3349182660604588 |
| Recall | 0.7734850913754409 |
| F1 | 0.4674368475865242 |
| ROC-AUC | 0.6694654365812314 |
| Win rate | 0.4666666666666667 |
| Average return | 0.4482073305192315 |

These are historical registry values.
Independent predictive accuracy, economic profitability
and execution validity have not been established.

## 6. Original training methodology

Original repository checkpoint 6393e75.

Normalized original training source SHA256

ab0a233720033cc7d043fe1f5182215fe6ab285e78df9bc75282779a7c632b16

The original committed implementation used
data/historical_ml_dataset.csv and Successful_Trade labels.

Training dates were before 2026-05-15.
Testing dates began on 2026-05-15.

Logistic Regression and Random Forest were evaluated using
the same testing partition.

The highest testing F1 determined model selection.

This introduces model-selection bias into the reported
testing performance. The testing partition cannot establish
independent validation of the selected model.

The original implementation had no explicit purge interval.
Actual forward-label overlap remains unverified.

The original implementation wrote test_predictions.csv during
each candidate evaluation. That file cannot independently
establish selected-model prediction provenance.

The complete original training run, immutable dataset identity,
dependency environment and artifact-generation lineage have
not been independently reconstructed.

## 7. Protected working training implementation

The working training source differs from the committed source.
Its raw SHA256 matches the accepted governance checkpoint.

The working implementation contains these boundaries.

| Partition | Dates |
|---|---|
| Training | Through 2026-03-31 |
| Validation | 2026-04-09 through 2026-05-07 |
| Testing | From 2026-05-15 |

The working implementation includes chronological purge
intervals and validation-based model selection.

These improvements cannot retroactively establish independent
validation of the original champion.

The existing uncommitted training source remains protected.
No training source change is included in this audit.

## 8. Governance disposition

Champion artifact integrity verified.
Historical parameter discrepancies reconciled.
Source feature alignment verified.
Independent predictive validation pending.
Economic acceptance unestablished.
Runtime compatibility unverified.
Historical feedback remains unverified.

Preserve model_v33 and the existing registry.
Preserve the closed research experiment disposition.
Preserve reserved October evaluation data.

No training, retraining, promotion, replacement, rollback,
production unlocking, trading or deployment is authorized.

O7 prospective economic validation remains outstanding.
The observation clock has not started.

## 9. Next roadmap objective

O8-B dataset eligibility, labels and leakage protection.

Inspect existing safeguards before implementing additional
components. Establish feature availability, label construction,
training dataset provenance and chronological isolation.

No previous acceptance suites were repeated during this audit.
