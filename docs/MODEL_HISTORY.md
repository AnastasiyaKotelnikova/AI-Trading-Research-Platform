AI Trading Research Platform — Model History

Last Updated:

Last Updated:

2026-11-10

Purpose

This document records the evolution of every machine learning model used by the AI Trading Research Platform.

For each model version we document:

training dataset
feature set
algorithm
hyperparameters
validation methodology
evaluation metrics
historical backtesting
production deployment
retirement decisions
lessons learned

The objective is to ensure every model decision is reproducible, transparent, and supported by quantitative evidence.

Machine Learning Architecture Overview

The platform currently contains two independent machine learning paths.

These systems solve different problems and are evaluated separately.

They must never be merged without a documented experiment.

ML Path 1 — Historical Prediction Model
Purpose

Predict the probability that historical market conditions lead to successful trades.

Primary training module:

app/train_model.py

Dataset:

data/historical_ml_dataset.csv

Target variable:

Successful_Trade

Validation:

Chronological split.

Training:

Before 2026-05-15

Testing:

After 2026-05-15

This prevents future information leakage and better simulates real-world deployment.

Historical Feature Set

The current historical model uses approximately twenty technical features including:

Return_5D
Return_10D
Return_20D
RSI
RSI_Change
SMA20
SMA50
Above_SMA20
Above_SMA50
SMA_Gap
Momentum_Acceleration
Average_Volume
RVOL
ATR
ATR_Percent
Volatility_20D
Range_Position
Distance_From_52W_High
Volume_Trend
Relative Strength
ML Path 2 — Scanner Prediction Model
Purpose

Evaluate current market opportunities during daily scanning.

Primary module:

app/ml_predictor.py

Outputs:

ML_Probability
ML_Prediction
ML_Model
ML_Accuracy
ML_F1

This model supports:

AI Research Ranking
Confidence scoring
Portfolio evaluation
Trade approval
Final AI decisions

It is not the historical training model.

Model Development Timeline
Early Models (v1 – v6)

Status:

RETIRED

Purpose:

Initial proof-of-concept models.

Characteristics:

small datasets
limited features
basic validation
simple classifiers

Problems:

insufficient historical data
unstable performance
weak validation

Decision:

Retired.

model_v7

Status:

REJECTED

Improvements:

improved evaluation metrics
F1 score
Precision
Recall

Reason:

Did not outperform previous baseline.

model_v8

Status:

REJECTED

Reason:

Marginal improvement.

Insufficient trading value.

model_v9

Status:

REJECTED

Reason:

Failed champion comparison.

model_v10 – model_v26

Status:

RETIRED

General improvements:

additional technical indicators
larger datasets
improved preprocessing
better training pipeline

Limitations:

dataset size still limited
possible leakage
unrealistic validation

Decision:

Retired.

model_v27

Status:

RETIRED

Previous Champion:

Yes

Reported Metrics:

Accuracy:

98.3%

F1:

96.1%

Why model_v27 Was Retired

Although model_v27 reported extremely high classification metrics, the results were determined to be unrealistic.

Issues discovered:

small historical dataset
potential information leakage
optimistic validation
unrealistic market performance

Conclusion:

Classification accuracy alone is not sufficient for selecting production trading models.

The model was permanently retired.

Dataset Expansion Phase

The historical training dataset was expanded substantially.

Improvements:

significantly more historical examples
additional market regimes
additional stocks
improved chronological validation
reduced leakage risk

Dataset:

data/historical_ml_dataset.csv

Training observations:

Approximately 3.5 million

Testing observations:

Approximately 98 thousand

### Dataset Provenance Verification — November 2026

The historical dataset expansion records approximately:

- 3,504,289 training observations
- 98,034 testing observations

These figures are preserved as historical experiment records.

A separate project checkpoint identifies approximately 220,849 rows in `data/historical_ml_dataset.csv`.

The relationship between these dataset sizes has not yet been verified.

Before retraining or comparing future models:

1. Identify the exact dataset version used for each experiment.
2. Confirm the source files and generation method.
3. Verify row counts and feature counts.
4. Confirm training and testing date ranges.
5. Check for duplicate observations and data leakage.
6. Record the dataset version associated with each model.

Do not silently replace historical dataset figures or assume that different dataset sizes describe the same training run.

model_v32

Status:

REJECTED

Algorithm:

Random Forest

Configuration:

n_estimators = 500
max_depth = 20
min_samples_leaf = 10

Results:

ROC-AUC:

0.669

F1:

0.467

Decision:

Rejected.

model_v33

Status:

CURRENT CHAMPION

Accepted:

2026-07-28

Algorithm:

Random Forest

Configuration:

n_estimators = 500

max_depth = 20

min_samples_leaf = 10

max_features = sqrt

class_weight = balanced

Dataset:

Expanded historical ML dataset.

Validation Results

Accuracy:

0.551

F1:

0.467

ROC-AUC:

0.669

Trading Backtest

Historical Trades:

210

Win Rate:

46.7%

Average Return:

0.448%

These metrics were evaluated together rather than relying solely on classification accuracy.

Champion Selection Logic

Models are ranked using multiple evaluation criteria.

Current weighting:

ROC-AUC
30%

Average Return
30%

F1
20%

Win Rate
20%

model_v33 was accepted as the historical research champion under the documented model-selection framework. Its historical scores and trading results require continued validation before any production-readiness decision.

Status: CURRENT HISTORICAL RESEARCH CHAMPION, NOT PRODUCTION APPROVED.

## Model Governance Development — August 2026

During August 2026, the project expanded model evaluation beyond classification metrics.

### Model Quality Evaluator

Module:

`app/model_quality_evaluator.py`

The evaluator was developed to combine:

- F1 score
- Win rate
- Average return
- Completed-trade count

The documented eligibility rule is:

`Completed_Trades > 0`

Models without completed trading records are excluded from recommended champion selection under this rule.

This is a minimum software eligibility requirement, not proof of sufficient trading evidence.

### Historical Model Feedback Snapshot

The August model-feedback evaluation reported the following values for `model_v33`:

| Metric | Historical result |
|---|---|
| Completed trades | 272 |
| Winning trades | 84 |
| Losing trades | 188 |
| Win rate | 30.88% |
| Average return | 2.65% |
| Best trade | 70.30% |
| Worst trade | -9.96% |
| F1 score | 0.4674 |

These figures are separate from the original 210-trade historical backtest recorded in the `model_v33` development section.

The two sets of results must not be combined or treated as identical evaluation samples.

### Champion Governance

Relevant modules:

- `app/model_quality_evaluator.py`
- `app/champion_manager.py`
- `app/model_champion_tracker.py`
- `app/model_feedback_loop.py`

The model-quality evaluator and champion-management components were developed during August.

The historical research champion remains `model_v33`.

`model_v27` remains retired and excluded from active model evaluation.

The provenance of the 272 completed trades and the end-to-end integration of model governance require additional verification.

No automatic champion promotion should occur solely because a challenger has higher classification metrics.

## Research Pipeline Integration — August 2026

During August 2026, the machine learning architecture was connected to the broader AI research pipeline.

The intended integration supports propagation of model predictions and metadata through downstream components.

Model-related fields include:

- `ML_Model`
- `ML_Accuracy`
- `ML_F1`
- `Combined_ML_Probability`

These fields support:

- AI Research Engine
- AI Decision Engine
- Portfolio Manager
- Risk Manager
- Trade Management
- Trade History Database
- Model Feedback Loop

The architecture is designed to preserve model identity and evaluation metadata so that research outcomes can be associated with their originating model.

### Integration Validation Status

As of November 10, 2026:

- The core research integration architecture has been implemented.
- End-to-end validation remains incomplete.
- Model-governance execution order requires verification.
- Downstream metadata consistency must be checked.
- Error handling and missing-data behavior require testing.

The existence of integration code does not establish that every execution path has been validated.

This remains a research pipeline, not an approved automated live-trading system.


Trade History Integration

The trade history database now permanently stores model metadata for every approved trade.

Tracked fields include:

Model_Name

Model_Accuracy

Model_F1

Additional AI metadata stored with every trade:

Final_AI_Status

Final_AI_Reason

Final_Conviction_Score

Expected_Value

Trade_Grade

Trade_Execution_Status

Portfolio_Action

Risk_Status

This allows historical trades to be linked directly back to the originating model version.


Model Feedback Loop

A new evaluation component has been implemented.

Primary module:

app/model_feedback_loop.py

Purpose:

Evaluate recorded research-trade outcomes and model-level performance by model version.

Completed trades are grouped by:

Model_Name

Current metrics include:

completed trades
winning trades
losing trades
win rate
average return
best trade
worst trade

The report also preserves:

Model_Accuracy

Model_F1

Output:

data/models/model_feedback_report.csv

This infrastructure supports future comparison between model versions using verified trade-outcome records. Historical simulations, research trades, paper trades, and actual broker executions must be distinguished when interpreting performance.

Current Model Files

Champion model:

data/models/champion_model.pkl

Metrics history:

data/models/model_metrics.csv

Feature importance:

data/models/feature_importance.csv

Prediction history:

data/models/model_predictions.csv

Monitoring:

data/models/model_monitoring.csv

Feedback report:

data/models/model_feedback_report.csv
Current Production Usage

The champion model is now integrated into:

market scanner
AI Research Engine
confidence scoring
portfolio evaluation
trade approval
trade management
trade history
model feedback reporting

It remains research only and is not approved for automated live trading.


## November 10, 2026 — Model Development Checkpoint

**Current phase:** Phase 3 — AI Research Engine

**Implementation estimate:** Approximately 95%

**Current historical research champion:** `model_v33`

**Retired model:** `model_v27`

### Development Review

Development resumed after approximately 2.5 months.

The review identified unfinished model-governance integration and validation tasks.

No new model training experiment or replacement champion was verified during this checkpoint.

### Historical Research Champion

`model_v33` remains the accepted historical research champion.

Its original historical evaluation recorded:

- ROC-AUC: 0.669
- F1: approximately 0.467
- Historical backtest: 210 trades
- Historical backtest win rate: 46.7%
- Historical backtest average return: 0.448%

A separate August model-feedback snapshot recorded:

- Completed trades: 272
- Win rate: 30.88%
- Average return: 2.65%

These are distinct historical evaluation records.

The relationship between the two trade populations and their underlying source data requires verification.

### Current Trade-History State

The November review identified three OPEN research trades:

- KOD
- CNMD
- REZI

Their exit outcomes require historical reconciliation using original entry information, historical market prices, and documented exit rules.

No arbitrary current-price exits or retrospective selection of favorable exit prices should be used.

### Outstanding Model-Governance Tasks

1. Verify `app/model_quality_evaluator.py`.
2. Verify `app/champion_manager.py`.
3. Validate their integration with `app/daily_pipeline.py`.
4. Confirm retired-model exclusions.
5. Verify model-feedback data provenance.
6. Validate champion recommendation and active champion consistency.
7. Test failure handling and downstream outputs.
8. Reconcile outstanding research trades.
9. Confirm historical dataset versions and feature consistency.

### Development Decision

Retain `model_v33` as the historical research champion.

Do not promote another model until its evaluation and trading evidence have been validated.

Do not treat historical model-feedback metrics as proof of real-money profitability.

### Next Model Development Stage

After Phase 3 integration validation:

- Professional historical backtesting
- Walk-forward validation
- Probability calibration
- Risk-adjusted performance evaluation
- Champion/challenger governance improvements
- Controlled model monitoring and retraining

**Status:** Research development continues. The platform is not approved for automated real-money trading.

---


Future Model Experiments

Planned research includes:

XGBoost

Compare gradient boosting against Random Forest.

LightGBM

Evaluate high-performance tree ensembles.

CatBoost

Compare categorical boosting performance.

Neural Networks

Investigate deep learning after additional historical validation.

Planned Evaluation Improvements

Future validation work includes:

Probability Calibration

Ensure predicted probabilities match observed success frequency.

Walk-Forward Validation

Repeated chronological retraining rather than a single train/test split.

Risk Metrics

Add:

Sharpe Ratio
Sortino Ratio
Maximum Drawdown
Profit Factor
Expectancy
CAGR
Model Training Requirements

Every future model must record:

training date
dataset size
feature count
added features
removed features
algorithm
hyperparameters
validation method
evaluation metrics
backtest performance
deployment decision
retirement reason (if applicable)
Model Evaluation Philosophy

The platform does not optimize for the highest classification accuracy.

Models are selected using a combination of:

predictive performance
historical trading results
realistic validation
reproducibility
robustness across market conditions
transparent decision making

The objective is to build machine learning models that continue to perform under realistic market conditions rather than models that only achieve impressive offline metrics.


---
## 2026-11-25 - Isolated Random Forest Research Candidate

Checkpoint: RESEARCH-EXPERIMENT-20261125_203041_213632_682fde0e

- Experiment: 20261125_203041_213632_682fde0e
- Model family: Random Forest
- Status: RESEARCH CANDIDATE ONLY
- Validation F1: 0.509750
- Validation ROC-AUC: 0.643363
- Independent test F1: 0.479442
- Independent test ROC-AUC: 0.584295
- Independent test precision: 0.346863
- Independent test recall: 0.776080
- Artifact acceptance: PASS
- Production champion: model_v33
- Production champion historical hash comparison: PASS
- Promotion: NOT APPROVED
- Production deployment: NOT APPROVED

The research candidate has no assigned production model
version. Historical model_v33 metrics are not directly
comparable because the evaluation datasets differ.

Further probability ranking, calibration, generalization
and trading performance evaluation is required.


---

## 2026-11-25 - Research Model Economic Evaluation

Checkpoint: PORTFOLIO-RESEARCH-20261125_203041_213632_682fde0e

Research run:
20261125_203041_213632_682fde0e

The selected Random Forest research model was evaluated
using saved ranking scores and historical portfolio execution.

Original unrestricted portfolio:

- 65 completed trades.
- Return: +27.3989 percent.
- Maximum drawdown: -9.2010 percent.
- Dollar profit factor: 1.6584.
- GETY contributed more than total net portfolio profit.

Liquidity-aware portfolio:

- 44 completed trades.
- Return: +4.6350 percent.
- Maximum drawdown: -8.3890 percent.
- Dollar profit factor: 1.1994.
- Win rate: 50 percent.
- Assumed transaction costs: $317.35.

Both portfolio experiments passed technical execution
and accounting checks.

These results do not establish independent profitability
or superiority over the production champion.

The research model remains a non-production candidate.
Ranking scores are not accepted as calibrated probabilities.

No model version promotion, champion replacement,
additional fitting or live deployment occurred.

Next evaluation: benchmark comparison and subsequent
independent chronological validation.


---

## Research model baseline assessment

Checkpoint: `BASELINE-RESEARCH-20261125_203041_213632_682fde0e`

Date: 2026-11-25

Research experiment: `20261125_203041_213632_682fde0e`

The isolated research Random Forest remains separate
from production champion model_v33.

### Economic assessment

- Liquidity-aware portfolio return: +4.6350%.
- Final portfolio equity: $7,324.45.
- Net portfolio profit: $324.45.
- Maximum drawdown:
  -8.3890%.
- Sharpe ratio:
  1.4605.
- Random mean return:
  +0.7736%.
- Random median return:
  +1.1345%.
- Random portfolios outperformed: 15/20.
- Random portfolios outperforming ML:
  5/20.
- Highest-liquidity return:
  -10.2302%.
- SPY return: +0.8593%.
- QQQ return: +1.8237%.

Evaluation horizon: 31 trading sessions,
2026-05-18 through 2026-07-01.

### Previously completed probability assessment

Research Random Forest independent test predictions:
98,034 observations across 27 signal dates and
3,899 symbols.

- ROC-AUC: 0.584295.
- Average precision: 0.362223.
- Observed positive prevalence: 0.309678.
- Mean predicted score: 0.509364.
- Expected calibration error: 0.199686.
- Brier score: 0.249094.
- Constant observed-prevalence reference Brier: 0.213778.
- Brier skill relative to descriptive reference: -0.165201.
- Log loss: 0.687299.
- Constant observed-prevalence reference log loss: 0.618843.
- Threshold 0.50: coverage 69.29%, precision 34.69%.
- Global top 1%: success rate 41.08%.
- Global top 5%: success rate 39.35%.
- Daily top 1: success rate 48.15%, 13 of 27 observations.
- Daily top 5: success rate 38.52%.

The model demonstrates modest ranking discrimination,
but poor absolute probability calibration.

These are previously verified retrospective findings.
The probability assessment is not rerun by this
documentation action.

The observed-prevalence reference is descriptive and
does not represent an independently fitted baseline.

Absolute probabilities and probability-based capital
allocation are not accepted. No threshold is selected
for production use from the observed test period.

### Governance decision

The exploratory portfolio evaluation stage is technically
complete.

The research model remains eligible for controlled
ranking-based research only.

The original portfolio result is not accepted as evidence
of robust profitability because GETY accounted for more
than the entire net portfolio profit.

The liquidity-aware strategy is the retained exploratory
configuration for subsequent validation. Its parameters
are frozen pending a predefined validation protocol.

The observed test period has already influenced strategy
assessment and liquidity filtering. It must not be reused
as an untouched strategy acceptance period.

The 20 random trials are descriptive comparisons, not a
formal statistical significance test. They do not
establish persistent alpha.

Remaining limitations include historical universe
survivorship bias, unreconciled corporate actions,
daily OHLC execution assumptions, approximate transaction
costs, possible market impact, and limited sample duration.

Benchmark and stock strategy costs and price-adjustment
methods are not identical.

Professional backtesting is not yet fully accepted.
Independent chronological validation remains required.

No production training, model promotion, champion
replacement, production dataset replacement, or live
trading is authorized by this checkpoint.

Next model evaluation objective:
predefined chronological walk-forward validation.

No additional model fitting is authorized by this
documentation update.

## Forward economic evaluation - provisional checkpoint

<!-- FORWARD-ECONOMIC-RESEARCH-20261125_203041_213632_682fde0e -->

- Research experiment: 20261125_203041_213632_682fde0e
- Roadmap position: Phase 4 professional backtesting.
- Evaluation: frozen Random Forest, F1-F3, July-September 2026.
- Frozen candidate assignments: 6,930.
- Strategy-window evaluations: 66.
- Complete provisional windows: 64.
- Blocked windows: 2.
- ML completed trades: 118.
- Independent monthly allocated capital: $21,000 total.
- ML ending capital: $20,177.09.
- ML net profit: $-822.91.
- ML aggregate return: -3.918616%.
- ML profitable windows: 1/3.
- ML win rate: 37.288136%.
- ML dollar profit factor: 0.826785.
- Worst monthly drawdown: -14.217532%.
- Modeled costs: $742.19.
- Profit before modeled costs: $-80.72.
- Profit excluding largest winner: $-1,023.02.
- Highest-liquidity return: -0.685904%.
- Random trials complete: 18/20.
- Random median lower bound: -4.610397%.
- Random median upper bound: -4.147982%.
- Random median comparison: PASS_WITHIN_PROVISIONAL_RESULTS.
- Blocked random trials: Random_16/BZH and Random_17/AVNS.
- Required missing date: 2026-07-22.
- Supplemental Yahoo acquisition: 0/18 missing bars recovered.
- No missing prices or returns fabricated.
- Corporate action flagged completed trades: 102, including 4 ML trades.
- Corporate action accounting remains incomplete.
- Scheduler independent acceptance remains pending.
- The chronological missing-data policy was introduced after
  discovering execution coverage defects; confirmatory interpretation
  is qualified accordingly.
- October-originated signals and outcomes remain reserved.
- Classification and market benchmark evaluations remain pending.
- Economic acceptance: NOT GRANTED.
- Production promotion and controlled paper trading: NOT APPROVED.
- Additional fitting and threshold optimization: NOT AUTHORIZED.
- Research summary: data/research/forward_validation/f1_f3_economic_summary.json
- Research summary SHA256: 837aaa57ef2bf6543d2e5b039285b759e4502f33882aa78e436930dfb074f38e

### Governance decision

The observed F1-F3 results do not meet the frozen economic gates.
The research candidate remains isolated. No strategy parameters
will be adjusted using the observed forward outcomes.

This checkpoint supersedes earlier descriptions that imply the
research candidate has demonstrated sufficient economic performance.

Next: complete forward classification assessment, targeted execution
and corporate action validation, and matched market benchmarks.
Keep the reserved October evaluation locked until the F1-F3
evaluation has been recorded with its remaining limitations.

## Frozen forward classification and market benchmark checkpoint

<!-- FORWARD-CLASSIFICATION-BENCHMARK-20261125_203041_213632_682fde0e -->

### Research scope

- Research experiment: 20261125_203041_213632_682fde0e.
- Roadmap position: Phase 4 professional backtesting.
- Evaluation windows: F1-F3, July-September 2026.
- Frozen Random Forest model; no additional fitting.
- Source observations: 241,234.
- Complete classification outcomes: 240,784.
- Incomplete classification outcomes: 450.
- Liquidity-eligible observations: 162,934.
- Eligible incomplete outcomes: 245.
- Frozen ML candidates: 315.
- Complete ML candidate outcomes: 315.
- Successful ML candidate outcomes: 101.

### Forward classification findings

- Overall ROC-AUC: 0.629495.
- Liquidity-eligible ROC-AUC: 0.646331.
- Overall average precision: 0.275244.
- Overall positive rate: 0.208004.
- Overall mean predicted score: 0.501600.
- Overall average precision lift: 1.323266.
- Eligible average precision lift: 1.381465.
- Overall Brier score: 0.246740.
- Overall Brier skill score: -0.497770.
- Overall calibration error: 0.293596.
- Overall log loss: 0.682325.
- Frozen top-five success rate: 0.320635.
- Matched daily eligible baseline: 0.204538.
- Frozen top-five ranking lift: 1.567603.

| Month | Overall ROC-AUC | Eligible ROC-AUC | Top-five success | Matched baseline | Ranking lift |
|---|---:|---:|---:|---:|---:|
| 2026-07 | 0.582002 | 0.586728 | 0.333333 | 0.267303 | 1.247024 |
| 2026-08 | 0.639909 | 0.657531 | 0.285714 | 0.193751 | 1.474646 |
| 2026-09 | 0.673646 | 0.706050 | 0.342857 | 0.152561 | 2.247348 |

### Matched market benchmarks

| Window | Start | End | ML return | SPY return | QQQ return |
|---|---|---|---:|---:|---:|
| F1 | 2026-07-06 | 2026-08-07 | 0.960465% | 3.068495% | 0.229938% |
| F2 | 2026-08-04 | 2026-09-08 | -6.310954% | 0.499537% | 1.237679% |
| F3 | 2026-09-02 | 2026-10-07 | -6.405358% | 1.986123% | 7.057568% |

| Strategy | Allocated capital | Ending equity | Net P/L | Return | Worst monthly drawdown |
|---|---:|---:|---:|---:|---:|
| ML | $21,000.00 | $20,177.09 | $-822.91 | -3.918616% | -14.217532% |
| SPY | $21,000.00 | $21,388.79 | $388.79 | 1.851385% | -3.376377% |
| QQQ | $21,000.00 | $21,596.76 | $596.76 | 2.841729% | -8.791067% |
| Cash | $21,000.00 | $21,000.00 | $0.00 | 0.000000% | 0.000000% |

- Independent starting capital: $7,000 per window.
- Benchmark prices: Yahoo Finance adjusted daily OHLC.
- Benchmark transaction costs: 0.1% at entry and 0.1% at exit.
- Benchmark fractional shares permitted.
- Cash reference earns zero interest.
- ML excess return versus SPY: -5.770001 percentage points.
- ML excess return versus QQQ: -6.760344 percentage points.
- Random baseline median lower bound: -4.610397%.
- Random baseline median upper bound: -4.147982%.

### Consolidated economic gates

- positive_aggregate_return: FAIL
- minimum_two_profitable_windows: FAIL
- dollar_profit_factor_above_one: FAIL
- monthly_drawdown_within_15_pct: PASS
- outperform_highest_liquidity: FAIL
- outperform_cash: FAIL
- positive_profit_excluding_largest_winner: FAIL
- outperform_random_median: PASS_WITHIN_PROVISIONAL_RESULTS
- outperform_spy: PROVISIONAL_FAIL
- outperform_qqq: PROVISIONAL_FAIL
- reserved_october_return: NOT_EVALUATED
- all_execution_constraints: PENDING_INDEPENDENT_VALIDATION

### Interpretation

The frozen model retained descriptive predictive ranking ability
during F1-F3. Its ROC-AUC improved relative to the initial
May-June test, and frozen top-five candidate success exceeded
the matched eligible-universe baseline in all three windows.

Absolute probability calibration remains unacceptable.
Model scores are restricted to isolated research ranking.

Positive classification discrimination did not translate into
positive portfolio returns. The frozen ML strategy lost money
and underperformed both passive market benchmarks and the
highest-liquidity strategy.

The evidence indicates a disconnect between classification
success and realized economic performance. It does not yet
establish the primary causal mechanism.

### Governance decision

- Classification evaluation: COMPLETE.
- Matched market benchmark evaluation: COMPLETE.
- Probability calibration approval: NOT GRANTED.
- Economic acceptance: NOT GRANTED.
- Production promotion: NOT APPROVED.
- Controlled paper trading: NOT APPROVED.
- Additional model fitting: NOT AUTHORIZED.
- Strategy parameter optimization: NOT AUTHORIZED.
- October reserved model evaluation: NOT PERFORMED.

### Outstanding limitations

- Portfolio results remain provisional raw-price simulations.
- Corporate action accounting remains incomplete.
- Two random strategy-window simulations remain blocked.
- Random median bounds are conditional on provisional results.
- Independent scheduler validation remains pending.
- Classification targets and realized trading profits differ.
- Missing classification outcomes may not be random.
- Overlapping five-session outcomes are statistically dependent.
- Independent monthly allocations are not compounded returns.
- Benchmark and active strategy execution costs differ.
- Historical data are not certified point-in-time.
- No statistical significance or production readiness established.
- October remains reserved pending completion of F1-F3 recording.

### Artifact references

- Classification summary: data/research/forward_validation/f1_f3_classification_summary.json
- Classification SHA256: 8b56ac7671427dacc377cbb3ccdd19f151ac688fc8954adce42f2d8c72d0f780
- Economic summary: data/research/forward_validation/f1_f3_economic_summary.json
- Economic SHA256: 837aaa57ef2bf6543d2e5b039285b759e4502f33882aa78e436930dfb074f38e
- Benchmark manifest: data/research/forward_validation/f1_f3_market_benchmarks/benchmark_manifest.json
- Benchmark manifest SHA256: a553bf45b260e71ef07f32abab31b0ce6eb6c26ed5cda099ae801adc6cb4a102

### Next development action

Resolve the remaining material execution-validation requirements
without repeating completed classification or benchmark evaluations.
Do not optimize the frozen strategy using observed F1-F3 results.


## FINAL-RESEARCH-DISPOSITION-20261125_203041_213632_682fde0e

Recorded UTC: 2026-11-26T00:29:08.471675+00:00

Research experiment: `20261125_203041_213632_682fde0e`

Final disposition: CLOSED - ECONOMIC ACCEPTANCE NOT GRANTED.

- Independent ledger validation: PASS.
- Independent price validation: PASS.
- Trade accounting and execution prices verified: 1,873.
- Complete portfolio windows verified: 64.
- Blocked windows retained: 2.
- Complete-window reconstructed trades: 1,848.
- Daily equity records independently repriced: 1,600.
- Individual position marks verified: 5,430.
- Maximum numerical errors within the declared 1e-6 tolerance.
- Outcome label correspondence independently reconciled.
- Comprehensive corporate action accounting: NOT ACCEPTED.
- Full reusable scheduler acceptance: NOT GRANTED.
- October reserved evaluation: NOT PERFORMED.
- Additional model fitting: NOT AUTHORIZED.
- Paper trading: NOT APPROVED.
- Research model promotion: REJECTED.
- Production champion v33 remains unchanged.
- Production champion v33 has not been revalidated by this experiment.
- Live trading: NOT AUTHORIZED.

Final disposition artifact:

`data/research/forward_validation/f1_f3_final_research_disposition.json`

SHA256: `90396a011209aacc806c53f0fd45df468c6eec27efba008f8306827e644e0848`

### Final economic results

| Metric | Result |
|---|---:|
| Allocated capital across independent windows | $21,000 |
| Completed ML trades | 118 |
| Profitable ML windows | 1 of 3 |
| ML net profit | $-822.909318 |
| ML return | -3.918616% |
| Dollar profit factor | 0.826785 |
| Modeled transaction costs | $742.192387 |
| Worst monthly drawdown | -14.217532% |
| Highest-liquidity return | -0.685904% |
| SPY return | 1.851385% |
| QQQ return | 2.841729% |
| Cash return | 0.000000% |
| Estimated reported dividend entitlement | $13.94 |
| Illustrative dividend-inclusive profit | $-808.969318 |

The dividend-inclusive result is an arithmetic sensitivity,
not a corrected portfolio simulation or a bound on all
corporate action effects.

The frozen strategy failed the required economic gates.
Exploratory ranking evidence does not justify promotion.


### Model governance disposition

The isolated RandomForest research artifact is retained
for reproducibility and historical research.

It is not a production model version and is not eligible
for automatic promotion.

Absolute probability calibration and probability-based
position sizing remain unaccepted.

No additional fitting is authorized. Future training
requires a separately defined research objective,
appropriate validation data and explicit authorization.



---

Checkpoint: MODEL-GOVERNANCE-ACCEPTANCE-12579fa30b1a

Recorded UTC: 2026-11-26T01:36:55.330958+00:00
## Accepted governance disposition for model_v33

The registered champion identity was verified through
the accepted read-only governance checkpoint.

Champion: model_v33.

Predictive revalidation: not performed.

Historical recommendation: model_v33.

Recommendation status: HISTORICAL_UNVERIFIED.

Registry records: 16.
Unique model identities: 15.
Archived model_v28 registrations: 2.

Retired model_v27 remains excluded.

Three historical trade records attributed to model_v33
were quarantined because their execution and model
attribution provenance could not be established.

No performance statistics were regenerated from these
records.

The isolated research experiment remains closed with
economic acceptance not granted and promotion rejected.

No champion replacement or production training occurred.

See `docs/MODEL_GOVERNANCE_ACCEPTANCE.md`.


---

# OPERATIONAL-STATUS-2026-12-02

## Champion preservation checkpoint

The existing production champion remains protected.

SHA256:
85ce7c1d09b856cef35d014094e4be1af1354ed371d2d124fce52117f28250ce

No new model fitting, promotion or replacement.

Historical performance claims are not newly revalidated.
The approved prospective reference strategy is
model-independent.

Future AI/ML revalidation requires separate authorization
and independently acceptable evaluation evidence.

## Safety lifecycle integration

Model lifecycle evidence is connected to the synthetic capital controller's
one-way halt. No model artifact, champion, registry, training result or rollback
deployment was changed by this checkpoint.

## O7-A data provenance checkpoint [O7-A DATED SOURCE BINDING 2026-12-19]

Dated synthetic membership and sector source binding did not load, train,
evaluate, promote or replace any model.

## O7-A classification reference [O7-A APPROVED FF12 MAPPING 2026-12-19]

FF12 reference selection and mapping preparation made no model artifact,
training, promotion, historical evaluation or champion changes.

## O7-A source reconciliation record [2026-12-19 CHECKPOINT]

No model loading, training, evaluation, registry change or champion
promotion occurred in source availability or reconciliation preparation.

## 2026-12-19 - O7-A qualified external timestamp chain binding

Evidence timestamp binding is model independent. No training, promotion, rollback, model loading or model artifact change occurred in this milestone.

## 2026-12-19 - O7-A original-byte acquisition ingress

Acquisition ingress is model independent. No training, model replacement, model loading or performance metric change.

## 2026-12-19 - O7-A bounded SEC compression ingress

SEC compressed ingress is model-independent; no model training, loading, promotion or metrics changes.

## O8-A Champion Provenance Reconciliation

The protected model_v33 artifact and registry passed
fingerprint verification.

Static serialized metadata and original Git source establish
100 estimators and maximum depth 15. This supersedes earlier
claims of 500 estimators and maximum depth 20 for model_v33.

The original training implementation selected candidates
using testing F1. Historical predictive performance therefore
cannot establish independent validation.

The protected working trainer contains a later three-way
chronological split and matches its governance fingerprint.
It remains unchanged and outside this commit.

The ordered primary feature schema contains 20 features.
Runtime compatibility and independent validation remain pending.

Permanent record in docs/O8_A_CHAMPION_PROVENANCE.md.

Next objective is O8-B dataset eligibility, labels and
leakage protection.

O7 engineering acceptance remains 365/365.
Prospective economic validation remains outstanding.
No operational authorization is granted.


## O8-D Version 3 Calibrated Statistical Policy

No champion development, retraining, replacement or promotion
occurred. Model_v33 remains protected. This milestone changes
only the offline comparative statistical decision methodology.

- Offline implementation: COMPLETE.
- Version 3 statistical acceptance: 14/14 PASS.
- Version 3 integrated acceptance: 20/20 PASS.
- Unique Version 3 acceptance: 34/34 PASS.
- Cumulative O7-O8 engineering acceptance: 636/636 PASS.
- Independent synthetic methodology confirmation: 18/18 PASS.
- Independent confirmation paths: 12000.
- Simultaneous false acceptance upper bound: 2.80%.
- Simultaneous false rejection upper bound: 2.68%.
- Simultaneous joint coverage lower bound: 95.74%.
- Method: studentized moving-block bootstrap.
- Confidence: 99.50%.
- Primary block length: 10.
- Bartlett HAC lag: 10.
- Bootstrap replications: 10000.
- Bootstrap seed: 42.
- Evaluation checkpoints: 120, 240, 480.
- Economic and risk thresholds preserved.
- Version 1 and Version 2 implementations preserved.
- Calibration accepted within tested synthetic scope.
- Actual operational statistical adequacy: NOT ESTABLISHED.
- Configuration frozen: NO.
- Observation clock: NOT STARTED.
- Operational authorization: NO.

Version 3 configuration:
docs/O8_D_VALIDATION_POLICY_V3.json

Calibration evidence and engineering acceptance:
docs/O8_D_STATISTICAL_CALIBRATION_ACCEPTANCE.md


## O8-E through O8-G | Offline synthetic review

O8-E registration 16/16, O8-F descriptive comparison 19/19 and O8-G fixture governance 20/20 passed. Cumulative O7-O8 engineering and specification checks 828/828. No training, promotion or rollback. Operational authorization remains NO. Observation clock not started.
model_v33 preserved. No actual challenger fitted or selected. No registry changes.


## O9 offline preparation | A-C, E and F

25 targeted synthetic checks passed across two local runs (13 earlier, 12 on retry). O9-D prohibited. O7 and O8 remain open for operational evaluation. No operational acceptance or observation start. See O9_OFFLINE_SAFETY.md.
No training, predictions, replacement or registry changes.


## O10-A through O10-G | Manual synthetic rehearsal

27 new offline checks passed. Previous reported count 853 carried forward, total 880. No scheduler enabled. O9-D and unattended execution remain blocked. See O10_OFFLINE_AUTOMATION.md.
No fitting, model execution or registry changes.


## O7-A | Alpaca offline integration

No model training, selection, promotion or replacement. The scanner exercise uses deterministic indicators.
See [offline integration record](O7_A_OFFLINE_INTEGRATION.md).


## O7-A | Historical evidence snapshot

The historical review produced no model input, training, promotion, ranking or economic credit.
See [consolidated closure](O7_A_CONSOLIDATED_CLOSURE.md).
