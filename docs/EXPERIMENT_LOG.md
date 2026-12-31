# Experiment log

## 30 December 2026 | Q3 candidate and protocol references

Source checkpoint `d4e1878ab5f3d0771f11b1785e72db7bd0aee52f`.
The candidate had 3,602,323 rows and 3,902 symbols. Predictions from
isolated experiment `20261125_203041_213632_682fde0e` had 98,034 rows
and 3,899 symbols. Both scans reported zero invalid date or symbol rows,
zero duplicate target pairs and no direct Nov 2–12 target dates.
This does not exclude future label dependencies, other prior use or
different historical inputs. The closed research run is distinct from model_v33.

The working train_model.py matched the governance SHA-256 exactly. The
Git revision did not match, including tested line-ending variants.
Preserve both. A source hash alone cannot identify executed code.

The protocol, benchmark manifest and final disposition matched their
recorded digests. The benchmark period extended through Oct 7. The
manifest reports no evaluation of October-originated signals. The final
disposition records holdout preservation and no reserved October evaluation.
These declarations do not establish independent verification of every input.

Protocol results_sha256 vs results.json: MATCH.
Execution protocol_sha256 vs protocol: MATCH (reverse reference only).
Additional exact digest values in the protocol among the candidate,
prediction and execution files: none.

Local report SHA-256 values, candidate then metadata:

- `7c2067af46d47aa1516ba020af16aad7b6cee567054d2f19f065bbe87a3c066f`
- `0808ae73eb2254458330dbd77e3263a04adf5f7690a37bfad45a6b0f47e222fb`

Q3 remains open. No eligibility, observation or launch approval.

## 30 December 2026 | Q3 feature and ML source review

At `63a812e7b50337c10fc7a3afd1d98f05ab6f43c3`, the first console run
reported no direct row dates for the nine inspected Nov 2–12 sessions
across 4,093 feature files. It stopped at the dataset size guard before
writing a report. The streaming retry skipped features and found no such
dates in historical_ml_dataset.csv or historical_ml_dataset_updated.csv.

The working features.py, historical_ml_builder.py and train_model.py
differed structurally from the commit. The committed trainer referenced
historical_ml_dataset.csv and split on May 15. The working trainer referred
to historical_ml_dataset_candidate.csv and specified these 2026 filters:

| Partition | Direct date filter |
| --- | --- |
| Training | Through Mar 31 |
| Validation | Apr 9 through May 7 |
| Test | From May 15 |

The working code contains a fit call on training inputs. Static inspection
does not prove execution, model identity or the dataset version used.

The separate ml_training_dataset.csv matched the ordered 20-column trade
schema and lacked a supported date field. Multiple writers are possible.
trade_database.csv contained 1,156 scan-date rows across the nine sessions,
with zero Nov 12 matches to the 261 tags. There were 16,408 unresolved
test dates. No target dates appeared among the 22,372 parsed test dates
or the 1,020 parsed historical_trade_database.csv test dates. Scan dates
are not training records. Label horizons and prior use remain unresolved.

Local SHA-256 references for the resume and lineage reports:

- `654704839df10ee626730ef4f9972e362305e89cebc67150497d7a2dc74b5a92`
- `4077735e2098ae9f437fa8c10af5d104016ff6c0e3dacd5f079346300a2a2d44`

No training, model replacement or launch. Q3 remains open.

## 30 December 2026 | Q3 November date coverage and repair comparison

Source checkpoint `787da45d107f59f09bd8bc560c32310a5d741e1d`.
The date-only scan of 4,211 local price files matched the 26 November
inventory for all nine inspected sessions from Nov 2 through Nov 12.
Of these files, 4,108 contained at least one target date and 103 had none.
No file was excluded and no duplicate target date was detected.
Nov 11 had 4,059 filename tags and Nov 12 had 261. Counts alone cannot
establish identical historical membership, provider identity or prior use.

| Backup group | Files | Nov 12 in backup | Nov 12 in current files with matching tags |
| --- | ---: | ---: | ---: |
| Nov 11 folder | 4,101 | 0 | 151 |
| Nov 12 retry | 153 | 0 | 151 |
| Nov 12 merge | 37 | 0 | 0 |

Groups overlap. The 151 current retry tags are also in the Nov 11 folder.
The other 110 current Nov 12 tags are outside both the 190 repair tags
and the Nov 11 set. No backup parse or duplicate cases were excluded.
All 37 merge copies matched the manifest byte sizes and SHA-256 digests.
Those checks apply only to the merge copies. The comparison cannot date
an update or establish which process supplied, inspected or used a row.

Local SHA-256 references, current inventory then backup comparison:

- `c1fa7bd339a13162f5874661a35e8aba0bffc8c953ae7871580d665aeaaf2655`
- `3eda94f7876c93e470a32ab23f4f34f6461b44d970047d131f8a2e72875dd373`

No prices or outcomes were evaluated. Q3 remains open. No launch or backfill.

## 30 December 2026 | Q3 working tree and repair metadata

At `6fed97d5b70dfb352b80e391e6ea640d27fb7981`, Git reported 4,133 entries
with seven collapsed untracked directories and 9,023 with files expanded.
The expanded snapshot matched the live path/status list. Equal counts do
not establish historical identity. There were 731 modified and 8,292
untracked entries, including 8,918 under data. No inclusion decision was made.

The 4,554 candidate paths included 4,291 price filenames with 4,101
distinct tags. All 190 tags in Nov 12 repair folders also occurred in
Nov 11 folders. Three CSV manifests listed 1, 1 and 35 records matching
sibling names. The universe-refresh JSON yielded no matching price tags.
The four manifests accounted for 37 tags, leaving 153 unmatched in this
comparison. No explicit Nov 11 or 12 date field was detected by the parser.
Referenced file contents and checksums were not verified. The Git path
scan excluded ignored files. Repair counts cannot be subtracted from the
261 symbols reported for Nov 12 in the separate availability inventory.

Local reports retained outside Git, in order of inventory, grouping and
manifest review (SHA-256):

- `8e6772ba1ca81ffd0fd5782264c78ecc43317623ba648102fbf3c652161b25cf`
- `4f7b34247ebae320ad1703729bd2bc787ce3e66591c9e0b72580d8c7ec648702`
- `44f110194ffc9da667fbd86f0c2615fb04c7889afbb8b3f1931ee4a4ac3c7a84`

The prior calendar check used b337641 sources after the 6fed97d sync.
Among Dec 31 through Jan 14 candidates, Jan 14 was the first with no
October sessions in the preceding 50. Jan 4 required eight and Jan 13
required one. Both fictional securities retained 49 common declarations
and rejected later substitutions. Prior use was UNKNOWN by construction.
No actual Jan 13 capture was demonstrated. Q2–Q5 remain open. No launch.

## 30 December 2026 | Adjacent SQLite replay in a temporary fixture copy

At `b33764166446049edaa1b6126e1e9dc7f31c8478`, the initial archived
contract failed its byte check. The retry used the exact Git blob and
verified its protected SHA-256. The original adapter rejected Jan 15
without changing the database. Its allowed days remain Jan 14 and Mar 4.

A temporary provider copy used Jan 14 and Jan 15, 2027. Separate copies
of the history and window stores imported that provider through isolated
module names. Both synthetic SIMA and SIMB windows contained 50 sessions.
The first append added 100 rows. A conflicting revision was rejected
without a database change. The flat second window added two rows.
Replay preserved 98 shared rows, 102 unique rows and the original
first-day references. Both source responses retained distinct receipt
times and page hashes. V1 stayed quarantined.

Local JSON report SHA-256
`507738c8c14e8c4fa0e6234c58b358c97fcc28e03d5884ef25ac6cea6bb58d24`.
No independent receipt, corporate-action clearance, Jan 13 prestart
qualification or operational authorization follows. Observation stays at 0/120.

## 30 December 2026 | SQLite continuity and original response replay

Windows offline diagnostics at `09bd8dc28d6852abdc82822c4a317e9b542d88f6`.
Dates below are fictional sessions in 2027. Both checks used SIMA and SIMB.

| Scope | Window ends | Rows added | Shared rows | Unique rows |
| --- | --- | --- | --- | --- |
| In-memory schema and merge | Jan 13, Jan 14 | 100 + 2 | 98 | 102 |
| Canonical flat fixtures, append and replay | Jan 14, Mar 4 | 100 + 66 | 34 | 166 |

The isolated check used the committed table definitions and merge function.
Its diagnostic detected altered receipts, missing or changed originals,
incorrect first-day references and row changes. Merge rejected price and
symbol conflicts. The canonical provider does not support Jan 13.

The initial replay snapshot omitted OPERATIONAL_RESEARCH_CONTRACT.md.
The retry included the exact Git blob after verifying its protected hash.
The window adapter replayed both bindings. The diagnostic matched stored
rows to original bytes, page hashes and recorded receipt times. It detected
a later first-day substitution in a copy of the reconstructed index.
The report stayed outside Git. Its SHA-256 was
`11844e9b5cf0384df126bf5d6cb8196132dd64d62d493c8cbb4b6eaf6d576f4b`.

These checks establish synthetic provenance within their respective scopes.
They do not establish independent receipt, corporate-action handling or
end-to-end adjacent-window eligibility. V1 remains quarantined. Q2–Q5
remain open, Q6 has no approval and observation remains at 0/120.

## 30 December 2026 | Independent receipt and warmup continuity

The public documentation reviewed for timestamp services, TLSNotary and
owner-managed cloud functions did not establish a USD 0 witness for complete
receipt by the intended client within Q1 bounds. The documented TLSNotary
connection time denotes the start. A server-side acknowledgment can precede
delivery failure. No deployment, external submission or policy change.
See [connection metadata](https://tlsnotary.github.io/tlsn/tlsn/connection/struct.ConnectionInfo.html)
and [RFC 3161](https://www.rfc-editor.org/rfc/rfc3161.html).

The pinned Option B prestart window spans 2 November 2026 to 13 January 2027.
The first inclusive window spans 3 November to 14 January. The 51 distinct
sessions include 49 common rows. The prior Yahoo review covered only the
first 34 dates through the cutoff. It reported eight broad dates, one with
261 files and 25 absent sessions. Coverage for the remaining 16 prestart
dates cannot be inferred from that review. The 2024 pilot cannot fill them.

An isolated diagnostic evaluated the overlap condition in
research_option_b_prestart.py and the AVAILABILITY condition in
research_acquisition_coverage.py on synthetic declarations. The original
49 shared rows used 13 January 22:00 UTC as availability and receipt.
A hypothetical new response arrived on 14 January at 22:00 UTC before
a 22:05 decision. All prior-use labels remained fixed.

| Scenario | Overlap change | Availability conflicts |
| --- | --- | ---: |
| Original receipt retained with original rows | No | 0 |
| Availability replaced with the later receipt time | Yes | 0 |
| Old availability paired with later receipt | No | 49 |

These two conditions alone cannot establish eligibility. This was neither
an end-to-end run nor new acceptance credit. The adapters have separate
input formats. No deployed defect was established. Preserve original bytes,
source bindings, availability and prior use. Keep later revisions separate.
Whether current replay can support this composition remains open. No
backfill, replacement, calendar shift or operational authority follows.

## 30 December 2026 | Q5 offline configuration check

The Windows prestart command ran after the Q4 documentation commit
`a79c82499b86021734c6d3a92c022f9d79991a88`. The owner supplied the
successful console output. All 52 Q4 export references matched the earlier
committed baseline during maintenance. Local main, GitHub main and both
backup repositories subsequently matched the Q4 commit.

- Option B record and embedded calendar fingerprints matched. All 13 pinned
  JSON dependencies matched. The check compared working files, index and
  committed copies, normalizing line endings.
- O6 values remained USD 7,000, five positions, 5% stop, 10% target and
  ten sessions. The freeze remained in force.
- The stored sequence contains 50 warmup and 120 evaluation sessions.
  Conditional start: 14 January 2027. Interim: 12 April. End: 8 July.
  Observation, operational authorization, collection and extension flags were false.

**Disposition: configuration consistent, Q5 open.** The check did not
authenticate native timestamps, establish independence, qualify securities
or verify actual prestart rows. The final warmup session on 13 January 2027
was still in the future. Reconcile actual rows and prior-use declarations
only under the applicable permissions. No observation credit, backfill,
calendar change, added test count or Q6 authorization follows.

## 30 December 2026 | Q4 point-in-time data review

Verified the Q3 trace and all 52 exported files against the manifest at
`2d1367c` (20 application modules, 20 test files and 12 project records).
The subsequent `74745a6` checkpoint updated six documentation files.
This is a static review against section 12 of the operational research
contract. No suite was rerun and no live provider evidence was acquired.

| Gate | Reviewed behavior | Outstanding evidence |
| --- | --- | --- |
| Universe and identity | Coverage checks roster agreement, pagination and complete daily rows. Identity replay checks dated mappings. | Complete contemporaneous membership, ticker continuity and preserved delistings. |
| Classification | Dated review binds SEC bytes to CIK, asset, exchange and symbol. SIC changes require review even within one FF12 sector. | Independently timed historical documents for every applicable security and session. |
| Prices and availability | The raw window checks response hashes and withholds partial batches. Daily review compares availability to receipt and decision times. | Verified receipt, original raw prices and revision history as known at decision time. |
| Corporate actions | Adjustment validation requires timely coverage and reconciles factors. Missing events cannot be inferred from empty pages. | Complete dated event ledger, including splits and dividends, and supported adjustment provenance. |
| Ranking | V1 passes coverage_verified=False and returns no eligible symbols. The gateway clears the ranking inputs. V2 positive ranking is restricted to clean fictional fixtures. | Approved native evidence and verified eligibility before any ranking. Keep V1 closed. |

The [prior inventory](O7_A_CONSOLIDATED_CLOSURE.md) reported 0 of 4,211
Yahoo files complete across 34 required dates through the cutoff. Only
261 files covered 12 November 2026. The 25 absent sessions from 13 November
through 18 December affect 33 rolling windows. This is a coverage finding
separate from the Q3 cutoff review. Do not add the counts. The inventory
does not determine Alpaca availability. No raw archive was rescanned.

The [2024 pilot](O7_A_NATIVE_PILOT_2024.md) supersedes the earlier paused
status. The SPY boundary diagnostic was resolved. The retained review flag
and V1 restrictions remain. The pilot supplies no Option B observations.
Personal use and retention permission remain recorded. No new provider
request, external submission, strategy change or operational approval.

## 30 December 2026 | O7-A offline evidence checkpoint

Source revision `2d1367caff0ff1ae87a8a060a5e5c6f3db612f37`. These are
diagnostics. No new acceptance credit, operational eligibility or observations.

### Q2 | Native proof incomplete

The 37-file export matched its manifest. OpenSSL verified both RFC 3161
responses against their respective test queries with the supplied CA.
Neither imprint matches the native binding below. The archived OCSP signature
verified for the TSA certificate at the historical reference on 20 December
2026 at 22:03:46 UTC. Production followed the chain timestamp by
21 h 27 min 39.118 s. It cannot establish status at the required references.

The original package, manifest and unsigned query hashes agreed on both
disks. The package contains draft metadata. A separate 698-byte JSON was
identified by size only. The inventory established no matching native signed
time, contemporaneous OCSP or independent receipt. No external submission.

### Q3 | Calendar and source reconciliation

All 20 payloads matched the Q3 manifest. Reconstructed Option B report digest
`c26611bcc5d31037c19022cc415d001ab725d332c55c9cb0a7c74073cd1c51f7`
matched the recorded declaration. All 120 evaluation sessions follow the
19 December 2026 cutoff. The prestart and first signal windows share 49
sessions across 51 distinct dates. They contain 34 and 33 dates through the
cutoff, respectively, including nine and eight inspected November dates.
Neither includes October. The first eight signal windows include 12 November.
The first 33 require cutoff review. No skipping or rescheduling is authorized.

The O7 parent `a01d832cc7a0935cb916d5dc0b77c3984638ca14` reproduced
the PROSPECTIVE_EVALUATION_DESIGN.md digest using CRLF. That inventory
reported 4,059 symbols on 11 November 2026 and 261 on 12 November. It
checked date availability without inspecting prices or outcomes. Counts
alone do not establish later use, independent eligibility or completeness.

The extended local search found no matching pinned version among 19
MODEL_HISTORY.md and 96 EXPERIMENT_LOG.md Git candidates or the checked
disk copies. Preserve the O7 record unchanged. These gaps establish neither
data leakage nor independence. Obtain dated security-level evidence and
reconfirm development history at launch. Keep October protected.

### Archive references | SHA-256

- Q2: `5f918c15f221d9efe1eaf65a0d085cc34720bf24c8d0c6ac59d9421d81768375`
- Q3: `27e93f86280ab23cb6251b60cc5de4c512676a707eb0d3041423008bdd6943ee`
- Q3 trace and Q4 export, verified archive digest:
  `7610d81c38f08a179cd8c3a6b8a86f9c045a88c0794f6ce70f9b56cc4e0e7113`

## 29 December 2026 | Q2 documentary review

**Native qualification remains open.** The export contains documentation.
No signed response or receipt was independently verified in this review.
No new test or observation credit applies.

| Evidence | Finding from the recorded diagnostics | Qualification consequence |
| --- | --- | --- |
| Capture | Sequence 1 declares 4 January 2027 at 22:00 UTC in a fixture. Two copies of the unsigned request passed integrity review. | No actual capture interval. |
| Provenance | Archived replay rejected at `238c54e`. Session metadata agreed but the chain head and binding differed. | Do not reuse archived proof for the native request. |
| Local clock | Age 1,080.2159505 s, offset 44.1665 ms, dispersion 1.9349902 s and elapsed difference 9.2702 ms fall within those four Q1 limits. | Local diagnostic only. No authenticated accuracy or contemporaneous capture established. |
| Signed time | No matching signed response established for the recovered query. | Uncertainty and 60 s deadline cannot be assessed. |
| Revocation | Offline V2 compatibility was tested separately. | No contemporaneous signer status tied to this capture established. |
| Receipt | No independent receipt interval established for the same binding. | The 120 s deadline cannot be assessed. |

Missing proof requires rejection under Q1. This document review did not run
the native verifier. Preserve the original package. No replacement was required.

Original package SHA256:
4c79464c0932c87e0b9ae62cd9cfd5f4480b313db038678ac4d65bc7ee19bf2b

Native binding SHA256:
cfdb37bb3d3fc8cd747c0a596a33f86461f862a0079036ea23063477cd1420c4

Unsigned RFC3161 query SHA256:
1937220f118859f47c13eeac4f773dea022d69cd2d402f196032eb0bf83a0d38

Qualification archive SHA256:
4a51b47c151f5c2afb3f892d35a2fb668a3963c6a9192af0a14a2105d5c90e17

Fixture commit:
f1b36a538bb3304b66d3a36d7cf1d951b830e5fa

Archived binding excluded from this comparison

    11a6e1d31b0af7f7b4eea02c2eff2dd0904e1aaa504087edcf39570374942747

## 29 December 2026 | Q1 synthetic acceptance

The Windows run based on `4338b53` evaluated the eight timing limits, invalid
and missing inputs, binding mismatches, parent checks and authorization boundaries.
The isolated run completed **19/19 in 1.78 seconds**, comprising 17 unit tests
and two integration tests using existing synthetic V2 fixtures. The unit tests
substituted assurance and policy loading. The resulting commit was `3867822`.

This run provides no native receipt evidence or strategy returns. Keep this count
separate from earlier cumulative acceptance totals. See
[the test design](Q1_OPERATIONAL_TIMING_POLICY_V1.md).

## Interpretation of results

- November forward experiment `20261125_203041_213632_682fde0e` closed
  without economic acceptance. The ML return was −3.918616% over 118 trades.
  The research model was rejected for promotion. This did not revalidate v33.
- Option B fixtures produced +0.9141428571% versus +4.8468178571% for SPY
  and +8.34808% for QQQ. The synthetic economic decision was FAIL.
- In the limited 2024 pilot, the before-event convention changed membership
  on one date. Top-five stability could not be assessed. The pilot did not
  exercise the quarantine gateway or establish operational eligibility.

## Historical records by subject

Expand a section for the evidence, limitations and decisions recorded at that
time. Counts overlap across checkpoints and must never be added. Old plans,
sample calendars, configuration descriptions and permissions apply only to
their original scope. Use [current status](PROJECT_STATUS.md) for decisions.
Use `git show b13b863:docs/EXPERIMENT_LOG.md` for the exact prior Git text.


<details>
<summary>EXP-001 through EXP-019 and the November EXP-026 review</summary>

> Historical record from `b13b863`, lines 46–1029. Instructions, permissions and counts apply only to this checkpoint.

## Experiment History

## EXP-001 — Initial Scanner Development

Date:

2026-07

Objective:

Build the first automated stock scanning pipeline.

Changes:

* Created stock universe builder
* Added Yahoo price collection
* Added technical indicators
* Created scanner pipeline

Result:

Successfully generated technical stock signals.

Decision:

Continue expanding into ML prediction and AI research.

---

## EXP-002 — Historical Feature Dataset Creation

Date:

2026-07

Objective:

Create historical training data for machine learning.

Changes:

* Built historical feature pipeline
* Generated historical feature files
* Created historical_ml_dataset.csv

Dataset:

Stocks:

~4,000

Rows:

220,849+

Features:

* Returns
* RSI
* SMA
* Volume metrics
* Volatility
* Momentum

Result:

Created the foundation for supervised learning.

Decision:

Proceed with ML development.

---

## EXP-003 — Initial ML Models

Date:

2026-07

Objective:

Train first ML prediction models.

Models tested:

* Logistic Regression
* Random Forest

Metrics:

* Accuracy
* Precision
* Recall
* F1
* ROC-AUC

Result:

Random Forest showed better trade classification performance.

Decision:

Create champion/challenger model system.

---

## EXP-004 — model_v27 Investigation and Retirement

Date:

2026-07

Objective:

Review previous champion model performance.

Model:

model_v27

Previously reported metrics:

Accuracy:

98.3%

F1:

96.1%

Finding:

The results were considered unreliable for the current research framework.

Problems identified:

* insufficient dataset size
* possible data leakage
* unrealistic validation
* biased historical representation

Decision:

Retire model_v27 from the active research path.

model_v27 is no longer considered a valid candidate for future champion selection.

Important lesson:

High ML metrics do not guarantee useful trading performance.

---

## EXP-005 — Expanded Dataset Retraining

Date:

2026-07

Objective:

Retrain models using improved historical data.

Changes:

Added:

* ATR
* ATR_Percent
* Range_Position
* Distance_From_52W_High
* Volume_Trend

Dataset:

Training records:

3,504,289

Testing records:

98,034

Validation:

Chronological split.

Result:

Created a more realistic ML evaluation framework.

Decision:

Continue model comparison using realistic metrics.

---

## EXP-006 — model_v33 Development

Historical model-feedback snapshot:

Completed trades:

272

Win Rate:

30.88%

Average Return:

2.65%

Best Trade:

70.3%

Worst Trade:

-9.96%

These trading statistics were recorded in a subsequent model-feedback evaluation and are retained here as historical observations.

The underlying trade population, evaluation period, and relationship to the current trade-history database require verification.

These values must not be interpreted as independently verified real-money trading results.

Decision:

Retain `model_v33` as the current historical research champion.

Reason:

`model_v33` remains the accepted research model based on its documented historical evaluation and model-governance decisions.

The previously retired `model_v27` must remain excluded.

Future champion decisions require validated trading evidence, realistic historical evaluation, and reproducible model-governance checks.

---

## EXP-007 — Research Score Normalization V3

Date:

2026-07-29

Objective:

Improve Research Score quality.

Problem:

Previous scoring allowed inflated scores above expected ranges.

Issues:

* poor comparability
* ranking saturation
* threshold optimization problems

Changes:

Updated:

app/research_ranker.py

Implemented:

* normalized scoring
* improved factor weighting
* controlled score range
* better ranking separation

Result:

Research Score became more interpretable.

Decision:

Accept Research Ranker V3.

---

## EXP-008 — Research Score Validation

Date:

2026-07-29

Objective:

Validate whether Research Score correlates with future performance.

Dataset:

data/trade_database.csv

Method:

Quartile analysis.

Finding:

Higher Research Scores produced stronger average historical returns.

Decision:

Accept normalized Research Score system.

---

## EXP-009 — Two ML Path Architecture Separation

Date:

2026-08-03

Objective:

Clarify separation between historical ML research and scanner ML prediction.

Problem:

Previous documentation did not clearly distinguish the two systems.

Changes:

Documented:

### Historical ML Path

Module:

app/train_model.py

Purpose:

Historical pattern prediction using expanded ML dataset.

Output:

Historical ML probability.

---

### Scanner ML Path

Modules:

app/ml_predictor.py

app/model_loader.py

Purpose:

Current opportunity confirmation inside scanner pipeline.

Output:

* ML_Probability
* ML_Prediction
* ML_Model

Result:

Clear separation between training research and scanner intelligence.

Decision:

Maintain two independent ML paths.

---

## EXP-010 — AI Final Decision Controller

Date:

2026-08-03

Objective:

Create final AI approval layer combining ranking, ML confidence, and risk.

Module:

app/ai_final_decision_controller.py

Changes:

Added:

* multi-layer scoring
* risk integration
* ML confidence integration
* final BUY/WATCH/REJECT decision

Scoring:

Risk:

25%

Ranking:

45%

ML Confidence:

20%

Strategy:

10%

Result:

Created final conviction-based decision framework.

Decision:

Accept AI Final Decision Controller.

---

## EXP-011 — Trade Management Integration

Date:

2026-08-03

Objective:

Convert approved AI decisions into structured trade plans.

Module:

app/trade_management.py

Added:

* entry price
* ATR stop loss
* target calculation
* position sizing
* reward/risk calculation
* expected value calculation

Result:

Research signals can now generate structured trade plans.

Decision:

Accept trade management layer.

---

## EXP-012 — Trade Intelligence Foundation

Date:

2026-08-03

Objective:

Create foundation for learning from trade outcomes.

Added modules:

* trade_history.py
* trade_history_manager.py
* trade_feedback.py
* trade_performance.py
* trade_performance_tracker.py
* trade_exit_manager.py
* live_trade_monitor.py
* ai_learning_engine.py

Purpose:

Track:

* decisions
* outcomes
* performance
* future improvement signals

Decision:

Foundation accepted.

At this checkpoint — Next:

Connect feedback into model monitoring and optimization.

---

## EXP-013 — Risk-Aware AI Pipeline Update

Date:

2026-08-03

Objective:

Improve decision quality by integrating portfolio risk controls.

Changes:

Connected:

* AI ranking
* portfolio risk
* final conviction scoring
* trade approval logic

Result:

Weak opportunities can now be rejected before trade planning.

Decision:

Accept risk-aware decision pipeline.

---

## EXP-014 — Model Trading Eligibility Control

Date:

2026-08-08

Objective:

Prevent models without real completed trading history from being selected as the recommended champion.

Problem:

The previous model quality calculation could rank models highly based on F1 alone even when those models had no completed trading history.

Changes:

Updated:

app/model_quality_evaluator.py

Implemented:

* Trading_Eligible flag
* completed-trade requirement
* models with zero completed trades receive a Trading_Quality_Score of zero
* only trading-eligible models can become the recommended champion

Eligibility rule:

A model is considered trading eligible when:

Completed_Trades > 0

Result:

Models with impressive historical ML metrics but no completed trading history can no longer automatically become the recommended champion.

Current eligible model:

model_v33

Current observed performance:

Completed Trades:

272

Win Rate:

30.88%

Average Return:

2.65%

Current Trading Quality Score:

38.491474

Decision:

Accept trading-eligibility control.

Important lesson:

ML classification metrics and real trading evidence must both be considered when selecting the active research champion.

---

## EXP-015 — model_v27 Permanent Evaluation Exclusion

Date:

2026-08-08

Objective:

Remove the retired model_v27 from future model-quality evaluation.

Model:

model_v27

Reason:

model_v27 belongs to the previously identified unreliable high-metric experiment and should not influence future champion selection.

Changes:

Updated:

app/model_quality_evaluator.py

Implemented:

Explicit exclusion list:

model_v27

Result:

model_v27 is removed before model-quality scoring and cannot become the recommended champion.

Decision:

Keep model_v27 permanently excluded from the active evaluation path.

---

## EXP-016 — Champion Manager Validation

Date:

2026-08-08

Objective:

Verify that the champion manager correctly uses the recommended model and does not unnecessarily replace the current champion.

Module:

app/champion_manager.py

Validation:

Recommended model:

model_v33

Current champion:

model_v33

Result:

Champion manager reported:

Best model:

model_v33

Current champion:

model_v33

Decision:

Champion unchanged.

Result confirms that the champion manager is correctly aligned with the current evaluator result.

---

## EXP-017 — Model Feedback Loop Validation

Date:

2026-08-08

Objective:

Connect completed trade outcomes to model-level performance reporting.

Module:

app/model_feedback_loop.py

Input:

data/trade_history.csv

Output:

data/models/model_feedback_report.csv

Current feedback:

model_v33:

Completed Trades:

272

Winning Trades:

84

Losing Trades:

188

Win Rate:

30.88%

Average Return:

2.65%

Best Trade:

70.3%

Worst Trade:

-9.96%

Stored model metrics:

Accuracy:

55.14%

F1:

46.74%

Result:

The feedback loop successfully groups completed trades by model and produces model-level trading performance statistics.

Decision:

Accept feedback reporting layer.

At this checkpoint — Next:

Use validated trading feedback as part of ongoing model monitoring and future retraining decisions.

### November 2026 Verification Note

The 272 completed trades and associated performance metrics remain preserved as the original August 2026 experiment output.

The November development review did not independently reproduce these results.

Before relying on these statistics for future champion promotion or retraining decisions, verify:

1. The exact source of the 272 completed trades.
2. The evaluation period and trade population.
3. The relationship to `data/trade_history.csv`.
4. Whether the records represent historical simulation, research tracking, paper trading, or actual executions.
5. That entry and exit calculations follow the documented trade rules.
6. That no future information was used to generate earlier trading decisions.

Do not overwrite the original August results solely because later validation is pending.

---

## EXP-018 — Live Trade Monitoring Foundation

Date:

2026-08-08

Objective:

Monitor currently open trades and update their status using current market prices.

Modules:

* app/live_trade_monitor.py
* app/trade_history.py

Capabilities:

* load open trades
* load current prices
* update current price
* calculate days held
* detect stop loss
* detect Target 1
* detect Target 2
* enforce maximum holding period
* calculate realized return
* calculate realized profit
* close completed trades

Maximum holding period:

30 days

Exit conditions:

* STOP LOSS
* TARGET 1 HIT
* TARGET 2 HIT
* TIME EXIT

Result:

The platform now has a structured mechanism for monitoring open trades and recording completed trade outcomes.

Decision:

Accept live trade monitoring foundation.

At this checkpoint — Next:

Continue integrating monitoring results into the feedback and model-performance lifecycle.

---

## EXP-019 — Daily Pipeline Integration

Date:

2026-08-08

Objective:

Establish a single controlled execution path for the major scanner, AI, trade, and model-feedback components.

Module:

app/daily_pipeline.py

Current pipeline stages:

1. Running Integrated Scanner
2. Saving Signal History
3. Running Forward Test
4. Updating Trade Database
5. Generating AI Rankings
6. Generating AI Decisions
7. Generating AI Report
8. Updating Model Feedback Loop
9. Updating Model Champion Tracker

Pipeline capabilities:

* sequential execution
* subprocess isolation
* logging
* pipeline status tracking
* failure detection
* completed-step tracking
* start/end timestamps
* duration tracking
* failure reporting

Status file:

data/logs/pipeline_status.json

Log file:

data/logs/daily_pipeline.log

Result:

The major research and trading components are organized into a controlled daily execution pipeline.

Decision:

Accept the current pipeline controller as the execution foundation.

At this checkpoint — Next:

Validate the complete end-to-end pipeline and identify any remaining integration gaps before adding additional intelligence.

---

## EXP-026 — November 2026 Development Resumption and Validation Review

Date:

2026-11-10

Status:

Review completed — Integration validation pending

### Objective

Resume development after approximately 2.5 months and identify the next required engineering tasks without duplicating existing functionality.

### Files and Components Reviewed

- `app/daily_pipeline.py`
- `app/model_quality_evaluator.py`
- Existing model-governance architecture
- Historical market-data cache
- Trade-history state
- Project documentation

This checkpoint was a repository and development-state review, not a completed end-to-end validation experiment.

### Historical Data Observations

- Historical price-cache CSV files observed: 717
- Cache files modified on November 10: 9
- Historical data coverage verification remains pending
- Stock-universe exclusion rules require verification, including LUCY

### Model Governance Observations

Current historical research champion:

`model_v33`

Retired model:

`model_v27`

The existing model-governance architecture includes:

- `app/model_quality_evaluator.py`
- `app/champion_manager.py`
- `app/model_champion_tracker.py`
- `app/model_feedback_loop.py`

The unfinished development task concerns model-quality evaluation and champion-management integration in `app/daily_pipeline.py`.

### Trade-History Observations

The current research trade-history review identified three OPEN trades:

- KOD
- CNMD
- REZI

Their historical exit outcomes require reconciliation.

Previously generated model-feedback statistics must remain separate from current trade-history observations until the underlying records are verified.

### Result

The existing AI Research Engine architecture remains the development foundation.

No major architectural redesign is required at this checkpoint.

No new model was trained or accepted.

No completed professional backtest or walk-forward validation was established.

No new champion was promoted.

### Decision

Continue with `model_v33` as the current historical research champion while validating model governance and trade-history evidence.

Prioritize stabilization and verification over adding new AI decision components.

### Historical · Next Actions

1. Verify historical data coverage and exclusions.
2. Validate model-quality evaluator and champion-manager integration.
3. Reconcile outstanding OPEN research trades.
4. Verify model feedback and champion-selection evidence.
5. Implement professional backtesting.
6. Add walk-forward validation and risk-adjusted performance metrics.

**Development status:** Phase 3 — approximately 95% implemented; integration and validation pending.

---

</details>

<details>
<summary>Early model descriptions and proposed EXP-020 through EXP-025</summary>

> Historical record from `b13b863`, lines 1030–1292. Instructions, permissions and counts apply only to this checkpoint.

## Historical · Current Model State

As of:

2026-08-08

Current research champion:

model_v33

Model status:

CHAMPION

Model metrics:

Accuracy:

55.14%

F1:

46.74%

ROC-AUC:

0.669

Training records:

3,504,289

Observed trading performance:

Completed Trades:

272

Winning Trades:

84

Losing Trades:

188

Win Rate:

30.88%

Average Return:

2.65%

Best Trade:

70.3%

Worst Trade:

-9.96%

model_v27 status:

RETIRED / EXCLUDED

model_v27 is not part of future model-quality evaluation or champion selection.

### November 10, 2026 Model Status Note

The August 8 model state above is retained as a historical snapshot.

As of the November 10 development checkpoint:

- `model_v33` remains the documented historical research champion.
- `model_v27` remains retired and excluded.
- No newly trained replacement champion has been verified.
- Previously recorded model-feedback statistics require provenance verification.
- The current trade-history review identified three OPEN research trades: KOD, CNMD, and REZI.
- Model-governance integration and end-to-end pipeline validation remain unfinished.

The current priority is to validate existing components and recorded research evidence before accepting new model improvements.

---

## Historical · Future Experiments

## EXP-020 — Probability Calibration

Status:

Planned

Objective:

Improve confidence reliability.

Goal:

Predicted probabilities should better match actual success frequency.

---

## EXP-021 — Walk Forward Validation

Status:

Planned

Objective:

Create professional out-of-sample testing.

Method:

Rolling historical validation.

---

## EXP-022 — SHAP Explainability

Status:

Planned

Objective:

Understand feature contribution and AI reasoning.

---

## EXP-023 — Professional Backtesting

Status:

Planned

Add:

* transaction costs
* benchmark comparison
* equity curves
* drawdown analysis
* Sharpe ratio
* Sortino ratio

---

## EXP-024 — Automated Model Monitoring

Status:

Planned

Objective:

Create a controlled monitoring system that continuously evaluates the active champion using newly completed trades.

Potential components:

* minimum completed-trade threshold
* rolling win rate
* rolling average return
* drawdown monitoring
* model degradation detection
* comparison against previous champion
* retraining trigger conditions

Decision criteria should be based on actual trading performance rather than ML classification metrics alone.

---

## EXP-025 — Automated Retraining and Champion Promotion

Status:

Planned

Objective:

Create a controlled lifecycle for future model retraining.

Potential workflow:

New data

→

Model training

→

Model evaluation

→

Trading validation

→

Quality scoring

→

Champion recommendation

→

Champion promotion

→

Production monitoring

Requirements:

* no data leakage
* chronological validation
* sufficient trading evidence
* minimum performance thresholds
* reproducible model versioning
* explicit promotion rules

---

## Experiment Rules

Before accepting improvements:

Required:

* validate with historical data
* avoid leakage
* compare against previous version
* document results
* update architecture documentation
* verify downstream pipeline compatibility

The platform prioritizes:

**realistic research performance over artificially high metrics.**

## Historical · Current Development Principle

The platform should not select a model solely because it has a high ML classification score.

A model must demonstrate:

1. valid historical evaluation
2. realistic validation
3. actual trading evidence
4. sufficient completed trades
5. acceptable trading performance
6. compatibility with the production pipeline

The current active research champion is:

**model_v33**

The previously retired model_v27 is excluded from future evaluation.

---

</details>

<details>
<summary>Corrected dataset, portfolio experiments and baselines</summary>

> Historical record from `b13b863`, lines 1293–1965. Instructions, permissions and counts apply only to this checkpoint.

### 2026-11-25 - First Controlled Corrected-Dataset Experiment

Checkpoint: RESEARCH-EXPERIMENT-20261125_203041_213632_682fde0e

#### Experiment identity

- Run ID: 20261125_203041_213632_682fde0e
- Milestone: 2 - Model Governance
- Stage: B - Isolated research evaluation
- Execution: PASS
- Artifact acceptance: PASS
- Research only: YES
- Production promotion: NO

#### Dataset and methodology

- Corrected candidate dataset: 3,602,323 rows
- Eligible observations: 3,524,673
- Training: 3,364,481
- Validation: 62,158
- Independent test: 98,034
- Features: 20
- Target: Successful_Trade
- Chronological partitioning with source-based horizon purge
- One verified VRTS feature correction applied in memory
- Candidate dataset was not replaced or modified

#### Model configuration

Logistic Regression:

- StandardScaler
- max_iter: 1000
- class_weight: balanced

Random Forest:

- n_estimators: 100
- max_depth: 15
- min_samples_leaf: 10
- max_features: sqrt
- class_weight: balanced
- random_state: 42
- n_jobs: 2

#### Evaluation results

| Metric | LR validation | RF validation | RF test |
|---|---:|---:|---:|
| accuracy | 0.600888 | 0.517069 | 0.478110 |
| precision | 0.380543 | 0.367390 | 0.346863 |
| recall | 0.514398 | 0.832231 | 0.776080 |
| f1 | 0.437460 | 0.509750 | 0.479442 |
| roc_auc | 0.599659 | 0.643363 | 0.584295 |

Selected model: Random Forest.

Selection criterion: validation F1.

#### Independent test confusion matrix

- True positives: 23,561
- False positives: 44,365
- True negatives: 23,310
- False negatives: 6,798
- Total predictions: 98,034
- Unique identities: 98,034
- Predicted positives: 67,926
- Actual positives: 30,359

#### Artifact acceptance

Directory: data/research/experiments/20261125_203041_213632_682fde0e

- results.json: 3,191 bytes
- test_predictions.csv: 3,886,561 bytes
- research_model.joblib: 160,988,354 bytes
- Probability range validation: PASS
- Accuracy, precision, recall and F1 reconciliation: PASS
- Historical champion SHA-256 comparison: PASS
- Historical model metrics SHA-256 comparison: PASS
- Candidate dataset SHA-256 comparison: PASS

#### Limitations

- Independent test ROC-AUC is approximately 0.5843.
- Predictive discrimination is limited.
- Independent test precision is approximately 34.69%.
- False-positive burden is substantial.
- Validation-to-test deterioration was observed.
- Classification performance does not establish profitability.
- Probability calibration remains unverified.
- Portfolio-level trading performance remains unverified.
- Test data was loaded before model selection, although
  selection used validation F1.
- Preflight metadata describes the locked preflight state,
  not the subsequently authorized research execution.
- Historical integrity baselines were not captured immediately
  before fitting.
- Production dataset integrity was not independently
  hash-verified by this artifact acceptance check.
- Serialized research model was not deserialized during
  artifact acceptance.
- ROC-AUC was recorded but not independently recomputed
  during artifact acceptance.

#### Governance decision

Accept technical experiment execution and artifact acceptance.

Retain Random Forest as a research candidate only.

Do not replace model_v33 or promote the research model.

Do not initiate automatic retraining.

At this checkpoint — Next objective: probability ranking and calibration
assessment, followed by realistic portfolio evaluation.

Any threshold selected using observed test results must be
treated as exploratory and evaluated on fresh unseen data
before acceptance.

---

### 2026-11-25 - Integrated Historical Portfolio Research

Checkpoint: PORTFOLIO-RESEARCH-20261125_203041_213632_682fde0e

Research model run:
20261125_203041_213632_682fde0e

Roadmap: Phase 4 - Professional Backtesting

#### Research context

- Selected research model: Random Forest.
- Model selection metric: validation F1.
- Independent classification test ROC-AUC: 0.584295.
- Absolute probability calibration was not accepted.
- Saved scores were used for ranking only.
- Previously observed test period was reused for exploratory
  economic evaluation.
- No additional fitting or model deserialization occurred.
- No production model or dataset replacement was authorized.

#### Portfolio integration

Implemented app/research_portfolio_runner.py.

Reused existing research trade execution and professional
performance analytics modules.

Added conservative portfolio scheduling with:

- Next-session open entry.
- Whole-share positions.
- Maximum five simultaneous positions.
- Maximum entry allocation of 20 percent of previous equity,
  subject to available cash.
- No leverage.
- No simultaneous duplicate-symbol positions.
- No same-session exit proceeds funding opening entries.
- Five-session maximum holding period.
- Five percent stop-loss.
- Eight percent profit target.
- Gap-aware execution.
- Conservative stop-first treatment of ambiguous daily bars.
- Daily closing mark-to-market equity.
- Final cash and trade accounting reconciliation.
- Explicit execution flag; default execution locked.

#### Experiment A - Original unrestricted portfolio

Starting capital: $7,000.00.
Signal dates: 27.
Available observations: 98,034.
Selected candidates: 135.
Selected symbols: 78.
Round-trip transaction cost assumption: 0.20 percent.
Minimum price and dollar volume filters: none.

Results:

- Reconstructed candidates: 135.
- Completed trades: 65.
- Rejected trades: 70.
- Position-limit rejections: 58.
- Duplicate-symbol rejections: 12.
- Wins: 28.
- Losses: 37.
- Win rate: 43.0769 percent.
- Average net trade return: 2.0918 percent.
- Median net trade return: -5.1948 percent.
- Return-based profit factor: 1.7304.
- Dollar profit factor: 1.6583784704384776.
- Final equity: $8,917.924812808282.
- Net profit: $1,917.92.
- Portfolio return: 27.39892589726116 percent.
- Maximum drawdown: -9.201004816375136 percent.
- Annualized volatility: 89.96935798113944 percent.
- Sharpe ratio: 2.729219417959465.
- Sortino ratio: 9.434478130558077.
- Reported CAGR: 721.4224652050792 percent.
- Reported trading sessions: 29.
- Transaction costs: $198.37.
- Average closing exposure: 49.1186 percent.
- Maximum closing exposure: 79.9167 percent.

Exit outcomes:

- STOP: 27.
- TARGET: 21.
- TARGET_GAP: 3.
- TIME_EXIT: 7.
- AMBIGUOUS_STOP_FIRST: 6.
- STOP_GAP: 1.

Technical acceptance: PASS.

#### Material profit concentration investigation

GETY was the largest profit contributor.

- Signal date: 2026-06-17.
- Entry date: 2026-06-18.
- Entry price: $0.612.
- Exit date: 2026-06-22.
- Exit price: $1.40.
- Exit outcome: TARGET_GAP.
- Net trade return: 128.429770 percent.
- Profit contribution: $1,983.462723.
- Local historical opening gap: 131.404947 percent.
- Local adjustment ratio: unchanged at 1.0.
- June 18 volume: 4,021,300.
- June 22 volume: 217,877,100.

GETY contributed approximately 103.42 percent of total
net portfolio profit.

Arithmetic profit attribution:

- Subtract largest winner: -$65.54.
- Subtract top three winners: -$341.21.
- Subtract top five winners: -$585.34.

These calculations are not counterfactual portfolio reruns.

Local OHLC data supports the reported price movement.
The exact external opening price and actual executable fill
were not independently established in this checkpoint.

Thin trading volume and low stock prices were identified
as material execution realism limitations.

#### Experiment B - Liquidity-aware portfolio

Starting capital: $7,000.00.
Maximum positions: 5.
Maximum entry allocation: 20 percent.
Daily top-ranked candidates: 5.
Holding period: 5 sessions.
Stop-loss: 5 percent.
Profit target: 8 percent.

Additional exploratory assumptions:

- Minimum signal-date closing price: $5.
- Minimum trailing 20-session average dollar volume:
  $1,000,000.
- Round-trip transaction cost: 0.50 percent.

Eligibility uses information available by the signal close.
The cost configuration was changed in process memory only.

Eligibility results:

- Available observations: 98,034.
- Symbols processed: 3,899.
- Missing liquidity histories: 0.
- Rejected by price: 21,657.
- Rejected by dollar volume: 10,325.
- Eligible observations: 66,052.
- Selected candidates: 135.
- Selected symbols: 59.
- Selected signal dates: 27.
- Dates without eligible candidates: 0.
- GETY selected candidates: 0.

Portfolio results:

- Reconstructed candidates: 135.
- Completed trades: 44.
- Rejected trades: 91.
- Position-limit rejections: 62.
- Duplicate-symbol rejections: 29.
- Wins: 22.
- Losses: 22.
- Win rate: 50.0 percent.
- Average net trade return: 0.5691 percent.
- Median net trade return: -0.0426 percent.
- Return-based profit factor: 1.2258.
- Dollar profit factor: 1.19941567810473.
- Final equity: $7,324.451426150025.
- Net profit: $324.45.
- Portfolio return: 4.6350203735717965 percent.
- Maximum drawdown: -8.389039315435198 percent.
- Annualized volatility: 28.25536126902347 percent.
- Sharpe ratio: 1.4840507958916342.
- Sortino ratio: 2.420143065721514.
- Reported CAGR: 46.9402030812947 percent.
- Reported trading sessions: 30.
- Transaction costs: $317.35.
- Average closing exposure: 61.7844 percent.
- Maximum closing exposure: 99.2046 percent.

Exit outcomes:

- TARGET: 12.
- TIME_EXIT: 12.
- STOP: 17.
- TARGET_GAP: 1.
- STOP_GAP: 1.
- AMBIGUOUS_STOP_FIRST: 1.

Largest winner: CAPR, $120.622919.

Arithmetic profit attribution:

- Subtract largest winner: +$203.83.
- Subtract top three winners: -$22.11.
- Subtract top five winners: -$244.42.

Technical acceptance: PASS.

#### Daily equity observations

Date,Original_Equity,Liquidity_Aware_Equity
2026-05-18,6919.2803,7203.7069
2026-05-19,6890.4022,7252.4403
2026-05-20,7076.2770,7423.4558
2026-05-21,7236.7377,7503.7406
2026-05-22,7285.2142,7515.0402
2026-05-26,7582.2256,7568.3947
2026-05-27,7443.8138,7586.2123
2026-05-28,7580.7905,7558.2099
2026-05-29,7804.5960,7733.1330
2026-06-01,7941.6504,7719.8909
2026-06-02,7957.8129,7612.6537
2026-06-03,7837.5240,7555.9230
2026-06-04,7913.9782,7730.7140
2026-06-05,7654.3607,7500.8944
2026-06-08,7639.8589,7465.1100
2026-06-09,7465.6712,7335.2695
2026-06-10,7318.5174,7281.2396
2026-06-11,7402.2638,7461.6674
2026-06-12,7529.3250,7458.3596
2026-06-15,7783.6426,7635.5806
2026-06-16,7641.1696,7564.4849
2026-06-17,7722.4400,7500.5324
2026-06-18,7467.2224,7576.1118
2026-06-22,9543.3612,7341.0104
2026-06-23,9243.8854,7226.8264
2026-06-24,9115.1562,7267.3862
2026-06-25,8665.2761,7084.3974
2026-06-26,8983.4037,7375.6738
2026-06-29,8917.9248,7324.4514
2026-06-30,,7324.4514

Original portfolio ended June 29.
June 30 was a cash-only trailing observation for the
liquidity-aware portfolio.

These equity observations are transcribed from terminal
output and rounded to four decimal places.

#### Governance and limitations

Both experiments passed reported portfolio constraints,
trade accounting and final cash reconciliation.

Neither experiment constitutes independent strategy validation.

The liquidity-aware configuration showed positive simulated
returns, lower observed volatility and reduced dependence
on a single exceptional winning trade.

However:

- Both experiments reuse an already observed test period.
- The liquidity-aware configuration was introduced after
  observing the unrestricted portfolio.
- Multiple configuration changes prevent causal attribution.
- Profitability remains sensitive to leading winning trades.
- Daily OHLC does not establish executable bid-ask prices.
- Dollar volume is only a liquidity proxy.
- Opening and intraday fill assumptions remain unverified.
- Transaction costs are assumptions, not broker quotes.
- Settlement delays and market impact are not modeled.
- The calendar is derived from observed source histories.
- Corporate actions are not independently reconciled.
- Survivorship and point-in-time universe coverage remain
  unverified.
- Annualized metrics are unstable over the short sample.
- SPY and QQQ benchmarks are not yet available.
- No independent ranking baseline has been evaluated.
- The liquidity-aware experiment was executed through an
  inline script rather than a permanent configuration module.

Retain both configurations as exploratory research records.
Do not tune them repeatedly on the observed test period.

The liquidity-aware configuration may proceed to benchmark
comparison and subsequent independent validation.

Production promotion, production retraining, production
dataset replacement and live trading remain prohibited.

---

### Benchmark and model-independent baseline completion

Checkpoint: `BASELINE-RESEARCH-20261125_203041_213632_682fde0e`

Date: 2026-11-25

Research experiment: `20261125_203041_213632_682fde0e`

Status: TECHNICAL PASS - EXPLORATORY EVALUATION COMPLETE

#### Evaluation scope

Original benchmark period:
2026-05-18 through 2026-06-30, 30 trading sessions.

Final common evaluation period:
2026-05-18 through 2026-07-01, 31 trading sessions.

Signal period:
2026-05-15 through 2026-06-24, 27 signal dates.

Available observations: 98,034.
Matched eligible observations: 66,052.

The common endpoint was extended to accommodate the
complete five-session holding window.

Random Trial 02 initially exposed an additional
cash-only valuation date. Its final completed exit
was June 30, and July 1 contained no open positions.

A subsequent benchmark comparison failure was caused
by Pandas datetime precision differences, not by
different historical trading dates.

Both issues were resolved without changing portfolio
selection or execution parameters.

The original benchmark artifacts were preserved.

The original ML portfolios were not rerun.
Their verified final cash balances were carried forward.

#### Frozen baseline configuration

| Parameter | Value |
|---|---:|
| starting_capital | 7000.0 |
| minimum_price | 5.0 |
| minimum_average_dollar_volume | 1000000.0 |
| liquidity_window | 20 |
| round_trip_cost_pct | 0.5 |
| maximum_positions | 5 |
| allocation_pct | 20.0 |
| daily_top_k | 5 |
| holding_sessions | 5 |
| stop_pct | 5.0 |
| target_pct | 8.0 |
| random_trials | 20 |
| base_seed | 42 |
| eligible_observations | 66052 |

#### Final strategy comparison

| Strategy | Net return |
|---|---:|
| ML_Liquidity_Aware | +4.6350% |
| Highest_Liquidity | -10.2302% |
| Random_Mean | +0.7736% |
| Random_Median | +1.1345% |
| Random_Best | +8.6244% |
| Random_Worst | -13.4152% |
| SPY | +0.8593% |
| QQQ | +1.8237% |
| Cash | +0.0000% |

#### Common-horizon risk metrics

| Strategy | Final equity | Return | Max drawdown | Annualized volatility | Sharpe |
|---|---:|---:|---:|---:|---:|
| Original | $8,917.92 | +27.3989% | -9.2010% | 87.0045% | 2.6401 |
| Liquidity_Aware | $7,324.45 | +4.6350% | -8.3890% | 27.7845% | 1.4605 |
| SPY | $7,060.15 | +0.8593% | -4.4947% | 15.3250% | 0.5283 |
| QQQ | $7,127.66 | +1.8237% | -7.0320% | 28.6222% | 0.6526 |
| Cash | $7,000.00 | +0.0000% | +0.0000% | 0.0000% | N/A |

#### Model-independent random baseline summary

- Completed trials: 20.
- Mean return: +0.7736%.
- Median return: +1.1345%.
- Return standard deviation:
  5.5206 percentage points.
- Minimum return: -13.4152%.
- Maximum return: +8.6244%.
- Profitable trials: 14.
- Trials outperforming ML: 5.
- Trials underperforming ML: 15.
- Ties: 0.
- ML excess over random mean:
  3.8615 pp.
- ML excess over random median:
  3.5005 pp.
- ML excess over highest-liquidity baseline:
  14.8652 pp.

#### Individual random trial results

| Trial | Seed | Return | Completed trades | Rejected trades | Max drawdown |
|---|---:|---:|---:|---:|---:|
| Random_01 | 42 | +0.2817% | 36 | 99 | -5.4556% |
| Random_02 | 43 | +1.1980% | 34 | 101 | -8.6562% |
| Random_03 | 44 | -3.2055% | 36 | 99 | -7.4602% |
| Random_04 | 45 | +8.6244% | 36 | 99 | -5.1011% |
| Random_05 | 46 | -13.4152% | 39 | 96 | -17.4468% |
| Random_06 | 47 | +2.4388% | 35 | 100 | -5.6232% |
| Random_07 | 48 | -1.0705% | 38 | 97 | -5.9459% |
| Random_08 | 49 | +5.6880% | 39 | 96 | -4.8707% |
| Random_09 | 50 | +0.1923% | 34 | 101 | -3.9345% |
| Random_10 | 51 | +8.1982% | 36 | 99 | -3.1882% |
| Random_11 | 52 | -8.0650% | 39 | 96 | -12.0322% |
| Random_12 | 53 | -5.8992% | 41 | 94 | -10.2735% |
| Random_13 | 54 | +0.9653% | 36 | 99 | -8.6462% |
| Random_14 | 55 | +4.6150% | 35 | 100 | -4.4690% |
| Random_15 | 56 | +5.4464% | 38 | 97 | -4.3890% |
| Random_16 | 57 | -3.4992% | 39 | 96 | -6.6628% |
| Random_17 | 58 | +2.2645% | 35 | 100 | -3.5945% |
| Random_18 | 59 | +1.0710% | 41 | 94 | -10.8088% |
| Random_19 | 60 | +5.6759% | 37 | 98 | -4.6531% |
| Random_20 | 61 | +3.9665% | 36 | 99 | -2.8201% |

#### Research artifacts

| Research artifact | Bytes | SHA256 |
|---|---:|---|
| `data/research/benchmarks/portfolio_benchmark_metrics_20261125.json` | 3,427 | `695dc237d7c51d20dbbc01ea58c375a7db06f20afba6c11addae1d0b8bf429e9` |
| `data/research/benchmarks/portfolio_benchmark_comparison_20261125.csv` | 2,315 | `7d3adcabcf32133a2d4e99b3c0f14a6f147829e74c09e95d62ba363104ddad4f` |
| `data/research/benchmarks/extended_benchmark_comparison_20261125.csv` | 2,387 | `74df0c1646dea3ed4b6ca368a62aa30644abebda6350156ea1c42fdcccb0e936` |
| `data/research/benchmarks/model_independent_baselines_20261125.json` | 362,031 | `ea137cf4084fdc3086abb5ab06b768d1024278015cc107c7ede33eae3e5f99d7` |

All recorded artifact hashes were verified before
this documentation update.

#### Previously completed probability assessment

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

#### Governance decision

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

#### Historical · Next roadmap objective

Advance directly to walk-forward validation design.

Required next actions:

1. Establish actual available chronological data coverage
   and identify previously observed versus potentially
   untouched evaluation periods.
2. Freeze the model configurations, feature contract,
   target definition, liquidity rules, portfolio rules,
   transaction costs and baseline methodology.
3. Define chronological training, validation and forward
   evaluation windows with source-session-based label
   horizon purging.
4. Predefine evaluation metrics and acceptance criteria
   before observing additional forward results.
5. Establish reproducible isolated research artifacts
   and preserve independent final evaluation data.
6. Obtain explicit authorization before any additional
   model fitting.

Do not repeat the completed historical benchmark,
calendar investigation, calibration assessment,
or model-independent baseline experiments without
material evidence of a defect.

Do not optimize strategy parameters on the already
observed historical test period.

---

</details>

<details>
<summary>Forward evaluation, benchmark and final economic decision</summary>

> Historical record from `b13b863`, lines 1966–2359. Instructions, permissions and counts apply only to this checkpoint.

### Forward feature construction and validation protocol

Marker: FORWARD-VALIDATION-PROTOCOL-20261125_203041_213632_682fde0e

Date: 2026-11-25

#### Verified milestone

Isolated forward feature construction: COMPLETE / PASS.

- Universe: 3,902 symbols.
- Included: 3,901 symbols.
- Excluded: 1 symbol with no valid forward features.
- Source observations: 325,186.
- Accepted observations: 325,073.
- Nonfinite feature observations excluded: 113.
- Signal dates: 85, July 2 through October 30, 2026.
- Required features: 20/20.
- Historical feature parity: 81 observations, PASS.
- Sampled prefix invariance: PASS.
- Saved artifact verification: PASS.
- Future labels and future-outcome filters: not applied.

#### Monthly coverage

- July: 81,183.
- August: 80,020.
- September: 80,031.
- October: 83,839.

#### Source quality resolutions

CBIO: 294 nonpositive historical adjusted closing prices.
Raw OHLC positivity remains mandatory. Adjusted source
values were preserved without claiming economic correction.

GTLS: one inconsistent historical OHLC observation dated
2023-06-05. Indicator history restarted after that date.
471 historical observations discarded; 770 valid
pre-forward warm-up observations retained. Original
source prices were not modified.

#### Frozen forward validation protocol

Protocol: data/research/forward_validation/forward_validation_protocol.json

Protocol SHA256: 6900796d3ad6ceaea3a57c463b879f89f816a65296b0aa6fa4225f4361266df9

Research model experiment: 20261125_203041_213632_682fde0e

Research model SHA256: 2f4b6af7fa897aca6a01c22483d6603e88f982f609f0e98073ddae3a628ccc28

July, August and September are sequential fixed-model
forward evaluation windows. October is reserved until
the preceding evaluation is completed and recorded.

Existing liquidity-aware portfolio parameters are frozen.
Each monthly window starts with $7,000 independently.
Aggregate return uses total allocated capital, not
compounded continuous-account performance.

Economic research acceptance criteria are recorded in
the protocol before forward outcomes are evaluated.

This is fixed-model forward validation, not rolling
walk-forward refitting. No additional fitting authorized.

Historical snapshots are not certified point-in-time.
Survivorship, corporate actions and execution limitations
remain unresolved. Production approval is prohibited.

#### Governance and next action

Forward feature construction stage is CLOSED.

Forward validation protocol: FROZEN.

At this checkpoint — Next action: isolated frozen-model scoring for F1-F3,
using the recorded model artifact and exact feature order.
October evaluation remains reserved.

No production training, champion replacement, production
dataset replacement, production deployment or live trading.

Milestone 2 governance and Phase 4 professional backtesting
acceptance remain in progress.

### Forward economic evaluation - provisional checkpoint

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

#### Governance decision

The observed F1-F3 results do not meet the frozen economic gates.
The research candidate remains isolated. No strategy parameters
will be adjusted using the observed forward outcomes.

This checkpoint supersedes earlier descriptions that imply the
research candidate has demonstrated sufficient economic performance.

At this checkpoint — Next: complete forward classification assessment, targeted execution
and corporate action validation, and matched market benchmarks.
Keep the reserved October evaluation locked until the F1-F3
evaluation has been recorded with its remaining limitations.

### Frozen forward classification and market benchmark checkpoint

<!-- FORWARD-CLASSIFICATION-BENCHMARK-20261125_203041_213632_682fde0e -->

#### Research scope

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

#### Forward classification findings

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

#### Matched market benchmarks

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

#### Consolidated economic gates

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

#### Interpretation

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

#### Governance decision

- Classification evaluation: COMPLETE.
- Matched market benchmark evaluation: COMPLETE.
- Probability calibration approval: NOT GRANTED.
- Economic acceptance: NOT GRANTED.
- Production promotion: NOT APPROVED.
- Controlled paper trading: NOT APPROVED.
- Additional model fitting: NOT AUTHORIZED.
- Strategy parameter optimization: NOT AUTHORIZED.
- October reserved model evaluation: NOT PERFORMED.

#### Outstanding limitations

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

#### Artifact references

- Classification summary: data/research/forward_validation/f1_f3_classification_summary.json
- Classification SHA256: 8b56ac7671427dacc377cbb3ccdd19f151ac688fc8954adce42f2d8c72d0f780
- Economic summary: data/research/forward_validation/f1_f3_economic_summary.json
- Economic SHA256: 837aaa57ef2bf6543d2e5b039285b759e4502f33882aa78e436930dfb074f38e
- Benchmark manifest: data/research/forward_validation/f1_f3_market_benchmarks/benchmark_manifest.json
- Benchmark manifest SHA256: a553bf45b260e71ef07f32abab31b0ce6eb6c26ed5cda099ae801adc6cb4a102

#### Historical · Next development action

Resolve the remaining material execution-validation requirements
without repeating completed classification or benchmark evaluations.
Do not optimize the frozen strategy using observed F1-F3 results.

### FINAL-RESEARCH-DISPOSITION-20261125_203041_213632_682fde0e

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

#### Final economic results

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

#### Independently reconstructed exit distribution

| Exit type | Count |
|---|---:|
| Time exit | 1,007 |
| Stop loss | 535 |
| Stop gap | 50 |
| Profit target | 226 |
| Target gap | 49 |
| Both hit, stop first | 6 |

The original experiment is closed. No additional threshold
optimization, random trials, repeated simulations or October
evaluation is required to rescue this candidate.

#### Outstanding limitations

- Two random-strategy windows remain blocked by missing execution bars.
- Corporate action accounting is incomplete.
- Independent corporate action confirmation is incomplete.
- Thirty-five adjustment-factor dates remain unexplained.
- QRVO provider holding-period evidence remains unavailable.
- Dividend estimates are not incorporated into frozen cash balances.
- The original inline scheduler has not been independently unit tested.
- Rejected candidate decisions have not been independently replayed.
- Price validation uses frozen source OHLC, not independently sourced market prices.
- Historical snapshots do not establish point-in-time provenance.
- The fixed historical universe does not eliminate survivorship bias.
- Daily OHLC does not establish actual intraday execution order.
- Market impact and settlement delays are not comprehensively modeled.
- Monthly windows use independent starting capital, not one continuous account.
- October is reserved but not certified genuinely untouched historical data.
- The missing-data execution policy was clarified after coverage was observed.
- The research economic gates are not production approval criteria.
- Classification ranking evidence does not establish trading profitability.
- Absolute model probabilities are not accepted as calibrated estimates.
- Professional backtesting production acceptance remains outstanding.

</details>

<details>
<summary>Backtesting and portfolio engineering</summary>

> Historical record from `b13b863`, lines 2360–3305. Instructions, permissions and counts apply only to this checkpoint.

### Phase 4 - Backtesting Infrastructure Checkpoint

Checkpoint: PHASE4-BACKTEST-INFRASTRUCTURE-c4dd61d9a6dc

Disposition: REUSABLE_BACKTESTING_INFRASTRUCTURE_ACCEPTED

The unified research backtesting infrastructure has
completed its engineering acceptance milestone.

Cumulative distinct accepted test cases: 246.
Final unified acceptance suite: 32/32 PASS.

Permanent acceptance record:
docs/BACKTEST_INFRASTRUCTURE_ACCEPTANCE.md

Phase 4 professional backtesting remains IN PROGRESS.
Historical data certification and economic acceptance
remain outstanding.

The rejected research experiment remains closed.
October remains reserved.
No additional fitting, promotion, paper trading or
live trading is authorized.
#### Engineering acceptance record

This is an infrastructure engineering checkpoint,
not a new model experiment.

All acceptance scenarios were synthetic engineering
tests. No additional historical economic results
are claimed.

The previous research experiment remains rejected
and closed.

### Unified Portfolio Capital Protection Integration - Accepted Checkpoint

- Checkpoint: UNIFIED-CAPITAL-PROTECTION-06CEAE4C5E7F
- Recorded: 2026-11-26 02:55:23 UTC
- Git base: 4e3d495c23da6bf814831f4b1df8c7074ad7d9d9
- Milestone status: COMPLETE
- Engineering acceptance: PASS
- Previously accepted tests: 433
- Unified behavioral acceptance: 22/22
- Final corporate action acceptance: 4/4
- New unified integration tests: 26/26
- Cumulative accepted engineering tests: 459

#### Accepted engineering evidence

The 22 unified integration tests verified:

- Position sizing and individual trade risk.
- Aggregate portfolio risk and total exposure.
- Sector concentration limits.
- Candidate approval enforcement.
- Invalid configuration rejection.
- Configuration fingerprints and reproducibility.
- Transaction-cost accounting.
- Backward compatibility.
- Authorization safeguards.
- Corporate action provenance.

Four final integration tests verified:

- Stock split capital preservation after costs.
- Paid cash dividend accounting.
- Unpaid dividend exclusion from available cash.
- Combined corporate action reproducibility.

The combined fixture was corrected to use separate
corporate action dates and a four-session holding
period. Original assertions were preserved.

The simultaneous corporate action ordering safeguard
remains intact.

Previously successful tests were not repeated.
No application changes were needed for fixture corrections.

Final cumulative accepted engineering tests: 459.

#### Operational restrictions

Synthetic engineering acceptance is not historical
data certification or economic model acceptance.

- Historical data certification: NOT GRANTED.
- Economic acceptance: NOT GRANTED.
- Production activation: NOT AUTHORIZED.
- Paper trading: NOT AUTHORIZED.
- Live trading: NOT AUTHORIZED.

The production pipeline remains locked.
The production champion and model metrics are unchanged.

No historical strategy execution, model fitting,
retraining, champion promotion, production unlock,
paper trading or live trading was performed.

#### Implementation fingerprints

- app/research_exchange_calendar.py: 14c36f8ba5f1a636d72467c2c78b0179fedfd3ab158bc4f52692f376b3b661c4
- app/research_backtest_engine.py: f9284f5cc06a785ab18d11466a0b5a4ca32a7897464c0f0e3c73d0cfe0f74f05
- app/research_backtest_workflow.py: 3286cb3093925a85f605bbba559b5402a1653912713fa3e78aa905c2b06cc946
- tests/test_unified_capital_protection.py: f7ea30c886b5c749e4c7e671d203b5fafb4e9c2b3a088187fe31cc8ecb600b60
- tests/test_unified_capital_protection_actions.py: 0014d93d7bdadb853fa070a0da4c6f6c93eaa145437606fc8dceb33f3bb5c27b

---

### Portfolio correlation engineering milestone

- Status: COMPLETE - ENGINEERING ACCEPTANCE
- Checkpoint: PORTFOLIO-CORRELATION-ACCEPTANCE-4503C2D2C390
- Recorded UTC: 2026-11-26T03:23:15+00:00
- Git HEAD: 4e3d495c23da6bf814831f4b1df8c7074ad7d9d9
- Previous checkpoint: UNIFIED-CAPITAL-PROTECTION-06CEAE4C5E7F
- Phase 5: Advanced Portfolio Intelligence

#### Accepted capabilities

- Point-in-time adjusted-close correlation analysis.
- Configurable observation window and minimum evidence.
- Pairwise Pearson correlation against active holdings.
- Maximum positive correlation threshold enforcement.
- Existing and newly accepted same-session positions considered.
- Rejected candidates excluded from active holdings.
- Signal-date information cutoff.
- Missing or invalid evidence blocks admission.
- Capital protection takes precedence over correlation.
- Backward-compatible optional correlation configuration.
- Unified calendar, engine and workflow integration.
- XNYS correlation calendar verification at workflow level.
- Configuration and evidence fingerprinting.
- Correlation decisions retained in research reports.
- Deterministic reporting.

#### Provenance correction

- Missing action provenance previously raised AttributeError.
- Engine now checks missing provenance before source access.
- Missing action provenance produces controlled rejection.
- Synthetic source restrictions remain enforced.
- Original test assertions preserved.
- Only the failed case was rerun after correction.
- Missing price provenance guard was not independently tested.

#### Acceptance evidence

| Layer | Result |
|---|---|
| Correlation foundation | 20/20 PASS |
| Chronological integration | 16/16 PASS |
| Unified correlation workflow | 23/23 accepted |
| Total correlation engineering | 59/59 |
| Previous cumulative baseline | 459 |
| Cumulative engineering acceptance | 518 |

Unified acceptance combines 22 initially successful tests
and one successful targeted correction test.
Cumulative acceptance is not a fresh full-suite regression run.

#### Architecture

run_research_workflow
  -> run_research_backtest
  -> run_exchange_portfolio
  -> run_portfolio
  -> assess_portfolio_correlation

#### Limitations

- Unified acceptance uses synthetic fixtures only.
- Unified behavioral fixture contains one candidate.
- Multi-position enforcement accepted at scheduler level.
- Fingerprints establish reproducibility, not historical accuracy.
- Historical adjusted-price evidence remains uncertified.
- Pairwise correlation is not full covariance optimization.
- Thresholds and observation windows remain provisional.
- Economic calibration remains outstanding.
- Correlation gate does not forcibly liquidate existing positions.

#### Authorization boundaries

- Historical data certification: NOT GRANTED.
- Historical strategy execution: NOT AUTHORIZED.
- Model fitting or retraining: NOT AUTHORIZED.
- Champion promotion: NOT AUTHORIZED.
- Production unlock: NOT AUTHORIZED.
- Paper trading: NOT AUTHORIZED.
- Live trading: NOT AUTHORIZED.

#### Implementation fingerprints

| File | SHA256 |
|---|---|
| app/research_backtest_engine.py | 5779992038e53646a400bd9b5fa022118267d8db4e90fbe02701c7ef7af72a67 |
| app/research_backtest_workflow.py | 4e9bf456e9fd1eb48d59b2a780de748b6c2be9a24f2452b1fd0481caa501eb38 |
| app/research_exchange_calendar.py | a20b005833197c90a2781f1cb3402c90b15266aa9da728e51513f212d3d6782c |
| app/research_portfolio_correlation.py | 812dca0157d26b773b725fed03c4b320fe66a22b0155cc549e63aa28a9ee7bb1 |
| app/research_portfolio_scheduler.py | b2b0c83caae73e3fce7f561bb5f5429dff8c74939a90fc4d37cd5c5ec140140d |
| tests/test_chronological_portfolio_correlation.py | 7d5ca61a2139f2f45794f3e8da5e2e94563829cb4b16f8f3c78a05fa2cf33e65 |
| tests/test_research_portfolio_correlation.py | 5b0322c9a77e3eb24ba29a4b86bd489f8383c98b2c088b1835d2686ceb0f57eb |
| tests/test_unified_portfolio_correlation.py | c95f2ea5a3314ffa29f3123ee0d57f14ddc5d3d40f606078cebb88afde7ed58b |

#### Roadmap continuation

Portfolio correlation engineering is closed.
Do not repeat accepted diagnostics or tests without
material evidence of regression.

At this checkpoint — Next objective: VOLATILITY TARGETING FOUNDATION.

Reconcile existing volatility capabilities before implementation.
Preserve accepted capital protection and correlation behavior.
Remaining objectives include volatility targeting, advanced
portfolio optimization, multi-strategy allocation and unified
portfolio intelligence acceptance.

---

### Volatility Targeting and Portfolio Covariance Acceptance

Checkpoint: VOLATILITY-COVARIANCE-ACCEPTANCE-1945E17B697E

Recorded UTC: 2026-11-26T04:13:51.268416+00:00

Git HEAD at acceptance: 4e3d495c23da6bf814831f4b1df8c7074ad7d9d9

Disposition: SYNTHETIC_RISK_CONTROL_INTEGRATION_ACCEPTED

Milestone status: COMPLETE

Cumulative accepted engineering test cases: 709.

Acceptance inventory:

- Individual volatility foundation: 24/24.
- Chronological volatility integration: 10/10.
- Chronological volatility behavior: 24/24.
- Unified volatility workflow: 30/30.
- Total individual volatility acceptance: 88/88.
- Portfolio covariance foundation: 36/36.
- Chronological covariance integration: 31/31.
- Unified covariance workflow: 36/36.
- Total covariance acceptance: 103/103.
- Combined volatility and covariance acceptance: 191/191.

The unified covariance suite initially passed 31 of 36
tests. Five failures resulted from a synthetic 2 percent
volatility target that permitted only 95.61828874675149
currency units of allocation, insufficient for one whole
100-unit share plus transaction costs.

The synthetic target was corrected to 5 percent.
The configuration assertion was updated accordingly.

The five failed tests and one affected configuration
assertion subsequently passed 6/6.

The combined 36/36 disposition uses the original passing
results and targeted corrected acceptance. It is not a
fresh full-suite execution against the corrected fixture.

The shared fixture target changed, so the remaining
30 previously passing tests were not independently
reconfirmed against that changed target.

No risk algorithm was modified during fixture correction.

Observed synthetic execution:

- Baseline position: 9 shares.
- Protected position: 2 shares.
- Candidate market value: 200.
- Cash debit: 201.
- Post-entry cash: 799.
- Post-entry equity: 999.
- Post-entry annualized volatility: 0.04187487620290669.
- Synthetic target annual volatility: 0.05.
- Final risk validation: PASS.

The 5 percent fixture target is not an approved
production portfolio risk parameter.

Environment recovery:

The unified suite initially could not import
exchange_calendars. The dependency was restored.

Observed exchange-calendars version at documentation:
4.13.3

Exact equivalence to the earlier accepted dependency
environment has not been established.

The dependency version is recorded for reproducibility,
but this checkpoint does not create a dependency lockfile.

All protected implementation fingerprints verified.

Historical data certification: NOT GRANTED.
Economic acceptance: NOT GRANTED.
Historical strategy execution: NOT AUTHORIZED.
Additional model fitting: NOT AUTHORIZED.
Champion promotion: NOT AUTHORIZED.
Production unlock: NOT AUTHORIZED.
Paper trading: NOT AUTHORIZED.
Live trading: NOT AUTHORIZED.

The previously rejected economic experiment remains closed.
The reserved October evaluation period remains protected.

#### Engineering acceptance record

Experiment category:
Synthetic portfolio risk-control engineering.

This checkpoint is not an economic trading experiment.

The final risk rejection branch was exercised using
deliberately inconsistent preliminary covariance
evidence through controlled fault injection.

The fault injection verified that executable risk
validation rejects the entry and that rejected entries
do not consume portfolio cash.

This establishes defensive behavior under injected
inconsistency, not a naturally occurring transaction-cost
boundary scenario.

No historical returns, alpha, profitability, or live
performance conclusions are inferred.

Historical economic acceptance remains pending.

---

### Advanced Portfolio Optimization Acceptance

Date: 2026-11-25

Checkpoint: PORTFOLIO-OPTIMIZATION-ACCEPTANCE-CB3012E212A8

Git base: 4e3d495c23da6bf814831f4b1df8c7074ad7d9d9

Status: ENGINEERING ACCEPTED - SYNTHETIC RESEARCH ONLY

#### Acceptance results

- Constrained optimization foundation: 36/36 PASS.
- Executable allocation planning: 36/36 PASS.
- Chronological optimization integration: 34/34 PASS.
- Unified research workflow integration: 30/30 PASS.
- Combined advanced optimization acceptance: 136/136.
- Previous cumulative acceptance before milestone: 709.
- Cumulative accepted engineering tests: 845.
- All four implementation layers completed.
- Protected application and model integrity: PASS.
- Champion model integrity: PASS.
- Production pipeline integrity: PASS.
- No new external dependencies.

The cumulative count records accepted engineering tests
across development milestones. It is not a fresh execution
of all 845 tests in one regression suite.

#### Accepted capabilities

- Bounded discrete mean-variance optimization.
- Deterministic long-only allocation.
- Position, sector, cash reserve and position-count limits.
- Portfolio covariance and annualized volatility constraints.
- Positive semidefinite covariance validation.
- Bounded search with fail-closed exhaustion behavior.
- Existing holdings included in purchase planning.
- Explicit candidate approval requirements.
- Whole-share purchase proposals.
- Chronological collective session planning.
- Signal-date-bounded optimization evidence selection.
- Future-dated evidence excluded from allocation decisions.
- Actual execution-cost accounting.
- Final post-cost portfolio constraint validation.
- Unified exchange-calendar, engine and workflow integration.
- Reproducible configuration and evidence fingerprints.
- Legacy behavior retained when optimization is disabled.
- Combined synthetic execution with capital protection,
  correlation, individual volatility, portfolio covariance
  and portfolio optimization enabled.

#### Limitations and governance

Optimization is restricted to synthetic research fixtures.

Expected returns and covariance snapshots are supplied
inputs. Their historical accuracy, construction methodology,
point-in-time provenance and economic usefulness have not
been independently certified.

The bounded grid search is not a continuous global
optimization solver. Default parameters, grid resolution
and candidate limits remain provisional research settings.

The mathematical optimizer does not incorporate existing
holdings as fixed constraints during its initial search.
Existing holdings are accounted for during purchase planning
and final chronological validation.

The execution planner is purchase-only. It does not perform
automatic liquidation, turnover optimization, full
rebalancing or redistribution of rejected allocations.

The preliminary planner does not model every supported
execution fee. Actual costs are applied by the accepted
scheduler execution-cost engine, with independent final
portfolio constraint checks before simulated entry.

The allocation ceiling is conservatively treated as a
spending limit. Feasible smaller allocations may be rejected
rather than searched or redistributed.

Final optimization checks apply at simulated entry.
They do not guarantee continuous compliance after later
market movements or corporate actions.

The combined-risk acceptance demonstrates synthetic
integration, not economic performance or exhaustive
multi-asset interaction coverage.

Historical data certification: NOT GRANTED.
Economic acceptance: NOT GRANTED.
Historical strategy execution: NOT AUTHORIZED.
Model fitting or retraining: NOT AUTHORIZED.
Champion promotion: NOT AUTHORIZED.
Production unlock: NOT AUTHORIZED.
Paper trading: NOT AUTHORIZED.
Live trading: NOT AUTHORIZED.

The previous economically rejected experiment remains
closed. The reserved October evaluation period remains
protected.

No Git commit was performed by this milestone.

#### Engineering experiment disposition

Experiment:
    Advanced Portfolio Optimization integration.

Result:
    ENGINEERING PASS.

Test inventory:
    Foundation: 36.
    Execution planning: 36.
    Chronological integration: 34.
    Unified integration: 30.
    Total: 136.

The chronological implementation initially stopped
before writing files because an expected fixture hash
contained a transcription error.

The corrected fingerprint was obtained through read-only
reconciliation. The current fixture source was consistent
with its established 26-test contract.

Independent Git and USB backup copies of that fixture
were unavailable during reconciliation.

After correcting the expected fingerprint, chronological
acceptance completed successfully at 34/34.

Unified integration subsequently completed at 30/30
without an acceptance failure.

Post-cost rejection was exercised using synthetic fault
injection. This is not proof of exhaustive natural
transaction-cost boundary behavior.

No economic experiment, model fitting or historical
strategy execution was performed.

#### Accepted implementation fingerprints

- `app/research_portfolio_optimizer.py`: `17070a76369b2be73dbc772db9baf56814ec32cd0172c86763b7c3dec4348523`
- `tests/test_research_portfolio_optimizer.py`: `138a8594159cd1d6ea68ebc8df821537498845000c8f260e8d7d2c7f0a3ea756`
- `app/research_optimization_execution.py`: `80bfa96b1508dfe5dead7a568bed858b639fb6e8ff3f7f414a63b4c9467e4600`
- `tests/test_research_optimization_execution.py`: `a6b034b418e7150a161428fe0867772080fe384abc88faa60bd346960777cf23`
- `app/research_portfolio_scheduler.py`: `8c8afb3f6ed72e87966979c2e41579720a843e37a122a6e98d3ae8a8f488e763`
- `tests/test_chronological_portfolio_optimization.py`: `1e3ed22dea254a1e1eca5ac71e19609949675a5a800e12cbb667f8099c256421`
- `app/research_backtest_engine.py`: `06e6ca705a882d92ee626fe8caa24d041c6c386a7dcf05954ab95767ed9d7cc7`
- `app/research_backtest_workflow.py`: `ea65a13fa9905856b0c92bd0ea5bf7e9efd55fad98cd67f5b4f0955e87ead868`
- `app/research_exchange_calendar.py`: `5a90d5a7f116784bf316676c5f01f5d01f655ff4af81cd23191fa15295752ed7`
- `tests/test_unified_portfolio_optimization.py`: `cb3012e212a8be34acb5f5ff3b3c20d0c311555e98da96d39b015812089b27fb`
- `app/research_portfolio_covariance.py`: `34ded23be398107b56c1aa999cf4106fd5d525a4c992bc99d015cecf0763d4f9`
- `app/research_volatility_targeting.py`: `8c66ca06c3a83b8e65c68f5883b485610d641ea3eb86bfbcae67a67e75e4f4b4`
- `app/research_portfolio_correlation.py`: `812dca0157d26b773b725fed03c4b320fe66a22b0155cc549e63aa28a9ee7bb1`
- `app/position_sizing.py`: `abc0cccfcd174ff08cbebe2bb2d28e1c7eb5ca3a3760f6ecbe63ff843f4dc2e9`
- `app/research_execution_costs.py`: `2189dce7d20a39e8e824ca758cf2b2840488904fd71301658a38e32a341054b7`
- `tests/test_chronological_capital_protection.py`: `67608ac9c6690ae14d8b8c8c1fd15ea2e4b2db847be3fe1930db17342a5bf548`
- `app/daily_pipeline.py`: `12579fa30b1ad64db80856a9fae2047b062daf2134c8ca50d6d7d559304749db`
- `app/train_model.py`: `16f8316f3a10e197eccfd43e7b77a9f2023958b4298095d1ae6b62a224741099`
- `data/models/champion_model.pkl`: `85ce7c1d09b856cef35d014094e4be1af1354ed371d2d124fce52117f28250ce`
- `data/models/model_metrics.csv`: `24b86d0478e25c9c0d739a8fb7417fd0389abe78739c8d50e954ce25a0c5a2d8`

---

### Multi-Strategy Allocation Engineering Acceptance

Checkpoint: `MULTI-STRATEGY-ALLOCATION-ACCEPTANCE-8D75CFEF3C73`

Recorded UTC: 2026-11-26T04:54:35+00:00

Verified Git HEAD: `4e3d495c23da6bf814831f4b1df8c7074ad7d9d9`

#### Milestone disposition

- Multi-strategy allocation foundation: COMPLETE.
- Chronological scheduler integration: COMPLETE.
- Unified research workflow integration: COMPLETE.
- Engineering milestone status: ACCEPTED.
- Evidence scope: SYNTHETIC_FIXTURE_ONLY.
- Previous cumulative engineering acceptance: 845.
- Newly accepted multi-strategy tests: 108.
- Cumulative accepted engineering tests: 953.

#### Acceptance evidence

| Acceptance layer | Disposition |
|---|---|
| Allocation foundation | 36/36 PASS |
| Chronological integration | 36/36 PASS |
| Unified integration | 36/36 PASS |
| Combined milestone | 108/108 PASS |

Unified acceptance consists of 35 initially passed tests
and one subsequently corrected and passed combined-controls
test. The full suite was not rerun after the isolated fixture
correction. The other 35 test definitions remained unchanged.

The combined-controls test initially rejected an entry
because the volatility-adjusted allocation was insufficient
to purchase one whole share including commission.

The synthetic starting capital for that test alone was
increased from 1000 to 2000. All original assertions,
application code, portfolio constraints and risk thresholds
were preserved. The targeted test subsequently passed.

#### Accepted architecture

The research execution path is:

run_research_workflow
-> run_research_backtest
-> run_exchange_portfolio
-> run_portfolio
-> allocate_multi_strategy_capital.

New foundation module:

`app/research_multi_strategy_allocation.py`

Foundation interfaces:

- MultiStrategyAllocationConfig
- StrategyCandidate
- allocate_multi_strategy_capital

Unified research inputs:

- multi_strategy_config
- candidate_strategies
- strategy_budget_evidence

Lower-level synthetic execution additionally requires:

- multi_strategy_fixture_mode=True

The existing candidate artifact schema remains unchanged.
Strategy ownership is supplied separately using
(symbol, signal_date) identities.

#### Accepted capabilities

- Explicit per-strategy capital budgets.
- Strategy-level concentration limits.
- Position-level allocation limits.
- Total portfolio exposure limits.
- Minimum cash reserve enforcement.
- Maximum position count enforcement.
- Existing strategy exposure accounting.
- Deterministic candidate allocation.
- Explicit candidate approval enforcement.
- Duplicate position prevention.
- Point-in-time strategy budget selection.
- Future budget exclusion from earlier decisions.
- Persistent strategy ownership in completed trades.
- Whole-share purchase affordability enforcement.
- Actual post-cost allocation validation before cash debit.
- Final cash reconciliation.
- Canonical strategy ownership evidence.
- Reproducible input and result fingerprints.
- Synthetic provenance enforcement.
- Legacy compatibility when allocation is disabled.

#### Combined portfolio protection

The accepted synthetic combined-controls test exercised:

1. Capital protection.
2. Portfolio correlation protection.
3. Individual volatility targeting.
4. Portfolio covariance protection.
5. Portfolio optimization.
6. Multi-strategy allocation.

All six controls remained enabled during the successful
combined execution. No control was bypassed.

#### Engineering limitations

- Strategy budgets are externally supplied research inputs,
  not economically validated optimal strategy weights.
- Strategy ownership is exclusive per candidate identity.
- Fractional ownership across strategies is not implemented.
- Existing holdings retain their assigned strategy ownership.
- Allocation is long-only and cash-funded.
- No strategy-level leverage or short selling is authorized.
- No automatic redistribution of unused strategy allocations
  is established by this acceptance.
- Conservative fee-inclusive allocation limits can reject
  otherwise feasible smaller positions.
- The combined test establishes synthetic interoperability,
  not profitability or general economic effectiveness.
- Historical strategy evidence remains uncertified.
- Future supplied budget snapshots can change the input
  fingerprint without changing earlier execution decisions.

#### Authorization boundaries

- Historical data certification: NOT GRANTED.
- Economic acceptance: NOT GRANTED.
- Historical strategy execution: NOT AUTHORIZED.
- Model fitting or retraining: NOT AUTHORIZED.
- Champion promotion: NOT AUTHORIZED.
- Production pipeline unlock: NOT AUTHORIZED.
- Paper trading: NOT AUTHORIZED.
- Live trading: NOT AUTHORIZED.

The previously rejected economic experiment remains closed.
The prospective independent evaluation requirement remains
in force. Existing historical-data certification restrictions
remain unchanged.

#### Development control

This checkpoint supersedes older multi-strategy implementation
status entries. It does not supersede existing production,
model governance or economic acceptance restrictions.

Do not reopen this milestone without material new evidence.
Do not repeat accepted tests solely for session continuity.

Continue with the next verified, unfinished roadmap objective.
Do not invent a development step number or authorize historical
execution, model fitting, production deployment or trading.

No Git commit is performed by this documentation operation.

#### Accepted implementation fingerprints

- `app/research_multi_strategy_allocation.py`:
  `6b6fe5faea854744c5917c16ae46261997e7e981cbf05f4db46d3c1bc40c231b`
- `tests/test_research_multi_strategy_allocation.py`:
  `053531e436fed2c2e3eb74faae2ad73f67c16d61dbe77b7fbd8098bc970b1f00`
- `app/research_portfolio_scheduler.py`:
  `8d8f5c01d1899fa15f31163204dbbdef91bbe2b74875dd3f6356165081262478`
- `tests/test_chronological_multi_strategy.py`:
  `09a05996c0f7af5ae0ec576a973fa6731a959bd7c5efe3e00f3c5ae27b9bcd0d`
- `app/research_exchange_calendar.py`:
  `dc3a367653ce6cc24fadf599397613fb4fe59facdd3158a6505611ab8701b8c3`
- `app/research_backtest_engine.py`:
  `f28d0afe5aa8ec77562bc73dc9b2d8578801f8e86139e539aa254a77131809c7`
- `app/research_backtest_workflow.py`:
  `627ba131b66f34424d3da56688eb0c798fbfb09ddbe420f8737b149f8c6c3136`
- `tests/test_unified_multi_strategy.py`:
  `8d75cfef3c7305c05d5dd152e147bcc68ae5899d4c1e03b469349d2cb24976b7`
- `app/research_portfolio_optimizer.py`:
  `17070a76369b2be73dbc772db9baf56814ec32cd0172c86763b7c3dec4348523`
- `app/research_optimization_execution.py`:
  `80bfa96b1508dfe5dead7a568bed858b639fb6e8ff3f7f414a63b4c9467e4600`
- `app/research_portfolio_covariance.py`:
  `34ded23be398107b56c1aa999cf4106fd5d525a4c992bc99d015cecf0763d4f9`
- `app/research_volatility_targeting.py`:
  `8c66ca06c3a83b8e65c68f5883b485610d641ea3eb86bfbcae67a67e75e4f4b4`
- `app/research_portfolio_correlation.py`:
  `812dca0157d26b773b725fed03c4b320fe66a22b0155cc549e63aa28a9ee7bb1`
- `app/position_sizing.py`:
  `abc0cccfcd174ff08cbebe2bb2d28e1c7eb5ca3a3760f6ecbe63ff843f4dc2e9`
- `app/daily_pipeline.py`:
  `12579fa30b1ad64db80856a9fae2047b062daf2134c8ca50d6d7d559304749db`
- `app/train_model.py`:
  `16f8316f3a10e197eccfd43e7b77a9f2023958b4298095d1ae6b62a224741099`
- `data/models/champion_model.pkl`:
  `85ce7c1d09b856cef35d014094e4be1af1354ed371d2d124fce52117f28250ce`
- `data/models/model_metrics.csv`:
  `24b86d0478e25c9c0d739a8fb7417fd0389abe78739c8d50e954ce25a0c5a2d8`

---

Experiment disposition: synthetic engineering acceptance only. No new historical or economic experiment was conducted.

---

### Phase 5 - Advanced Portfolio Intelligence Closure

Checkpoint: `PHASE-5-PORTFOLIO-INTELLIGENCE-CLOSURE-AE369E1966A4`

Recorded UTC: 2026-11-26T17:55:34+00:00

Verified Git HEAD: `4e3d495c23da6bf814831f4b1df8c7074ad7d9d9`

Previous checkpoint: `MULTI-STRATEGY-ALLOCATION-ACCEPTANCE-8D75CFEF3C73`

#### Phase disposition

ADVANCED PORTFOLIO INTELLIGENCE: COMPLETE.

Acceptance scope: SYNTHETIC ENGINEERING ONLY.

Cumulative accepted engineering tests: 953.

This count represents accumulated engineering acceptance
across development milestones, not a new full regression run.

No additional tests were executed during phase closure.

#### Completed portfolio capabilities

1. Individual and aggregate capital risk protection.
2. Position, sector and portfolio exposure limits.
3. Point-in-time portfolio correlation protection.
4. Individual asset volatility targeting.
5. Portfolio covariance estimation and allocation.
6. Constrained portfolio optimization.
7. Executable whole-share allocation planning.
8. Multi-strategy capital allocation.
9. Strategy concentration and shared cash controls.
10. Chronological execution integration.
11. Actual execution-cost and final allocation validation.
12. Unified research workflow integration.
13. Reproducible configuration and evidence fingerprints.

#### Final requirements reconciliation

The final read-only reconciliation verified 348 protected
files without modifying application code, documentation,
models or tests.

The existing accepted implementations satisfy the
identified remaining risk-budgeting, concentration and
integration requirements within the synthetic scope.

| Requirement | Accepted implementation |
|---|---|
| Individual stop-risk budget | Capital protection |
| Aggregate stop-risk budget | Capital protection |
| Position concentration | Capital protection and optimization |
| Sector concentration | Capital protection and optimization |
| Strategy capital budgets | Multi-strategy allocation |
| Strategy concentration | Multi-strategy allocation |
| Aggregate exposure | Capital protection and multi-strategy allocation |
| Cash reserve | Optimization and multi-strategy allocation |
| Correlation protection | Portfolio correlation |
| Portfolio volatility risk | Portfolio covariance |
| Final combined integration | Unified six-control execution |

No redundant risk-budgeting or allocation engine is
required for this engineering closure.

#### Unified portfolio integration

The accepted research execution path is:

run_research_workflow
-> run_research_backtest
-> run_exchange_portfolio
-> run_portfolio.

The accepted combined synthetic test exercised all six
portfolio controls:

- Capital protection.
- Correlation protection.
- Individual volatility targeting.
- Portfolio covariance protection.
- Portfolio optimization.
- Multi-strategy allocation.

All six controls remained enabled during the successful
combined execution.

#### Acceptance boundaries and limitations

This phase closure establishes engineering functionality,
not independent economic effectiveness.

Stop-risk budgeting is implemented. Covariance-based
component risk-contribution budgeting and equal-risk-
contribution optimization are not established capabilities.

Continuous portfolio rebalancing, automatic liquidation,
turnover optimization and redistribution of rejected
allocations are not established by this phase acceptance.

Existing portfolio constraints are enforced at accepted
simulated execution boundaries. Continuous compliance
after market movements is not guaranteed.

Expected returns, covariance evidence and strategy
budgets remain externally supplied research inputs.

Historical evidence accuracy, strategy budget quality,
parameter selection and economic performance remain
uncertified.

The successful combined synthetic test does not constitute
exhaustive multi-asset interaction coverage.

The previously accepted multi-strategy suite consisted of
35 initially passed tests and one corrected targeted test.
The full suite was not rerun after the isolated fixture
correction. No application code or risk thresholds were
changed during that correction.

#### Governance and authorization

Historical data certification: NOT GRANTED.

Economic acceptance: NOT GRANTED.

Historical strategy execution: NOT AUTHORIZED.

Model fitting or retraining: NOT AUTHORIZED.

Champion promotion: NOT AUTHORIZED.

Production pipeline unlock: NOT AUTHORIZED.

Paper trading: NOT AUTHORIZED.

Live trading: NOT AUTHORIZED.

The previous economically rejected experiment remains
closed. The reserved October evaluation period remains
protected.

#### Historical · Next development direction

Prepare independent prospective economic evaluation
according to:

`docs/PROSPECTIVE_EVALUATION_DESIGN.md`

The existing design proposes a minimum of 60 trading
sessions and an extended target of 120 trading sessions.

These are proposed observation durations, not guarantees
of statistical adequacy or economic acceptance.

Reconcile existing prospective evaluation infrastructure
against the documented design before implementing anything.

Do not invent a new phase number or reopen completed
portfolio milestones without material new evidence.

No new historical strategy execution, model fitting,
production activation or trading is authorized by this
phase closure.

#### Persistence status

The accepted working-tree implementation and documentation
remain uncommitted. No Git commit or push is performed
by this closure operation.

External backup verification is not established by this
operation.

#### Accepted implementation manifest

Manifest SHA256: `ae369e1966a4803e266582af76eea7986245e63218fd16572e6677df12259b9a`

- `app/daily_pipeline.py`:
  `12579fa30b1ad64db80856a9fae2047b062daf2134c8ca50d6d7d559304749db`
- `app/position_sizing.py`:
  `abc0cccfcd174ff08cbebe2bb2d28e1c7eb5ca3a3760f6ecbe63ff843f4dc2e9`
- `app/research_backtest_engine.py`:
  `f28d0afe5aa8ec77562bc73dc9b2d8578801f8e86139e539aa254a77131809c7`
- `app/research_backtest_workflow.py`:
  `627ba131b66f34424d3da56688eb0c798fbfb09ddbe420f8737b149f8c6c3136`
- `app/research_exchange_calendar.py`:
  `dc3a367653ce6cc24fadf599397613fb4fe59facdd3158a6505611ab8701b8c3`
- `app/research_multi_strategy_allocation.py`:
  `6b6fe5faea854744c5917c16ae46261997e7e981cbf05f4db46d3c1bc40c231b`
- `app/research_optimization_execution.py`:
  `80bfa96b1508dfe5dead7a568bed858b639fb6e8ff3f7f414a63b4c9467e4600`
- `app/research_portfolio_correlation.py`:
  `812dca0157d26b773b725fed03c4b320fe66a22b0155cc549e63aa28a9ee7bb1`
- `app/research_portfolio_covariance.py`:
  `34ded23be398107b56c1aa999cf4106fd5d525a4c992bc99d015cecf0763d4f9`
- `app/research_portfolio_optimizer.py`:
  `17070a76369b2be73dbc772db9baf56814ec32cd0172c86763b7c3dec4348523`
- `app/research_portfolio_scheduler.py`:
  `8d8f5c01d1899fa15f31163204dbbdef91bbe2b74875dd3f6356165081262478`
- `app/research_volatility_targeting.py`:
  `8c66ca06c3a83b8e65c68f5883b485610d641ea3eb86bfbcae67a67e75e4f4b4`
- `app/train_model.py`:
  `16f8316f3a10e197eccfd43e7b77a9f2023958b4298095d1ae6b62a224741099`
- `data/models/champion_model.pkl`:
  `85ce7c1d09b856cef35d014094e4be1af1354ed371d2d124fce52117f28250ce`
- `data/models/model_metrics.csv`:
  `24b86d0478e25c9c0d739a8fb7417fd0389abe78739c8d50e954ce25a0c5a2d8`
- `tests/test_unified_multi_strategy.py`:
  `8d75cfef3c7305c05d5dd152e147bcc68ae5899d4c1e03b469349d2cb24976b7`

---

Phase closure is an engineering documentation event. No new economic experiment or model fitting occurred.

</details>

<details>
<summary>Prospective protocol, evidence and benchmarks</summary>

> Historical record from `b13b863`, lines 3306–4174. Instructions, permissions and counts apply only to this checkpoint.

### Prospective preparation engineering acceptance

Checkpoint: PROSPECTIVE-PREPARATION-ENGINEERING-D6E2D50C3D5F

Recorded UTC: 2026-11-26T18:06:06.979939+00:00

Git HEAD: 4e3d495c23da6bf814831f4b1df8c7074ad7d9d9

Status: SYNTHETIC_PREPARATION_ENGINEERING_ACCEPTED

Accepted components:

- app/research_prospective_protocol.py
- app/research_prospective_evidence.py
- app/research_prospective_workflow.py

Acceptance:

- Protocol foundation: 36/36.
- Protocol snapshot and evidence contract: 36/36.
- Prospective preparation workflow: 24/24.
- Combined prospective acceptance: 96/96.
- Cumulative accepted engineering tests: 1049.

Phase 5 Advanced Portfolio Intelligence remains complete.

Accepted prospective capabilities:

- Structural protocol validation.
- Declared evaluation independence safeguards.
- Reserved October 2026 window protection.
- XNYS exchange-session validation.
- Canonical protocol snapshots.
- Chronological SHA256 evidence chains.
- Fingerprint anchor verification.
- Missing-session accounting.
- Candidate ranking preservation.
- Deterministic candidate manifest preparation.
- Explicit authorization safeguards.

Engineering limitations:

- All prospective components remain synthetic-fixture-only.
- No actual operational configuration has been frozen.
- Fingerprints do not establish immutable storage.
- Independently trusted timestamps are not established.
- Actual provider artifacts are not independently verified.
- Development history remains independently unverified.
- Late missing-session handling remains unresolved.
- Full-window economic acceptance has not been demonstrated.
- The candidate manifest is not connected to an executable
  prospective backtest.
- Existing benchmark and execution cost limitations remain.
- No provider usage clearance is granted.

Governance:

- Actual hypothesis approval: NOT GRANTED.
- Actual data contract approval: NOT GRANTED.
- Configuration freeze: NOT GRANTED.
- Prospective collection: NOT STARTED.
- Historical data certification: NOT GRANTED.
- Economic acceptance: NOT GRANTED.
- Historical strategy execution: NOT AUTHORIZED.
- Model fitting: NOT AUTHORIZED.
- Champion promotion: NOT AUTHORIZED.
- Production pipeline: LOCKED.
- Paper trading: NOT AUTHORIZED.
- Live trading: NOT AUTHORIZED.

At this checkpoint — Next objective:

Prospective operational readiness and research design approval.

Use docs/PROSPECTIVE_OPERATIONAL_DESIGN_DRAFT.md as a
proposed configuration requiring explicit review.

Do not repeat accepted synthetic infrastructure tests
without material changes.

Do not reopen the closed research experiment or consume
its reserved October 2026 evaluation window.

No additional Massive data acquisition is authorized.

#### Research experiment disposition

No actual strategy outcomes were generated.

No historical experiment was reopened.

All 96 new prospective acceptance cases used synthetic
engineering fixtures.

---

### Prospective Execution Integration Acceptance

- Checkpoint: PROSPECTIVE-EXECUTION-INTEGRATION-2F30DE7770D0
- Recorded UTC: 2026-11-26T18:46:01.111144+00:00
- Git HEAD: 4e3d495c23da6bf814831f4b1df8c7074ad7d9d9
- Status: ACCEPTED_SYNTHETIC_ENGINEERING
- Execution integration milestone: COMPLETE
- Previous cumulative acceptance: 1079
- New unified integration acceptance: 24/24
- Cumulative engineering acceptance: 1103
- Combined prospective acceptance: 150/150

#### Accepted component inventory

| Component | Accepted tests |
|---|---:|
| Protocol validation | 36 |
| Evidence snapshot and chain | 36 |
| Preparation workflow | 24 |
| Execution input adapter | 30 |
| Unified execution integration | 24 |
| Total | 150 |

These totals represent accumulated accepted component
results, not a newly executed combined regression suite.

#### Accepted implementation

- app/research_prospective_execution.py
- tests/test_research_prospective_execution.py
- app/research_prospective_unified.py
- tests/test_research_prospective_unified.py

The execution adapter translates verified synthetic
evidence manifests into existing candidate, portfolio,
capital protection and execution cost contracts.

The unified integration generates artificial prices
and benchmark artifacts internally and invokes the
existing unified research backtesting workflow.

Accepted behavior includes:

- Candidate identity and approval preservation.
- Candidate artifact loader compatibility.
- Percentage and risk-limit conversion.
- Explicit transaction costs.
- Chronological next-session entry.
- Completed synthetic portfolio trade.
- Maximum holding-period exit.
- Transaction costs reducing portfolio equity.
- Candidate, price and action fingerprint continuity.
- Cash, SPY and QQQ fixture reporting.
- Deterministic generated artifact fingerprints.
- Temporary artifact cleanup.
- Input isolation and authorization safeguards.

Existing execution infrastructure remains unchanged.

#### Engineering limitations

Synthetic flat-price fixtures demonstrate technical
interoperability, not economic profitability.

Actual momentum signal generation remains outstanding.

The synthetic integration cannot accept external
execution price artifacts.

Synthetic provenance flags do not certify real market
data, licensing, completeness or point-in-time validity.

Captured source artifacts and sector classifications
have not been independently verified.

Cash reserve is represented through exposure limits,
not an independently enforced cash-reserve mechanism.

Only next-session entry is supported by this adapter.

Stop and target calculations follow the existing
engine reference-price conventions.

Execution beyond the planned evaluation window is
rejected. The operational tail policy is not approved.

Liquidity-ranking and random-selection comparisons
remain outstanding.

Benchmark fixtures are descriptive, not executable
cost-matched economic comparisons.

Generated artifact fingerprints are deterministic.
Full report fingerprints may depend on temporary paths.

Immutable storage, independent external anchors and
trusted timestamps remain unestablished.

Actual configuration, evaluation dates, cost assumptions
and economic thresholds remain proposed and unfrozen.

#### Authorization state

- Monthly market data budget: USD 0.
- Permitted free sources only.
- Provider validation: DEFERRED.
- Provider certification: NOT GRANTED.
- Actual configuration frozen: NO.
- Operational readiness: NOT ESTABLISHED.
- Prospective collection: NOT STARTED.
- External data acquired: NO.
- Historical data certification: NOT GRANTED.
- Historical execution: NOT AUTHORIZED.
- Actual strategy execution: NOT AUTHORIZED.
- Economic acceptance: NOT GRANTED.
- Model fitting or retraining: NOT AUTHORIZED.
- Champion promotion: NOT AUTHORIZED.
- Production unlock: NOT AUTHORIZED.
- Paper trading: NOT AUTHORIZED.
- Live trading: NOT AUTHORIZED.

Reserved October 2026 evaluation data remains protected.
The previously rejected economic experiment remains closed.

#### Historical · Next development objective

PROSPECTIVE STRATEGY SIGNAL GENERATION

Reconcile existing momentum scanner, feature calculation
and strategy modules against the proposed operational
research design.

Reuse compatible existing components.

Implement only the smallest necessary provider-independent
capability for deterministic model-independent momentum
signals, trend confirmation, liquidity eligibility and
point-in-time ranking.

Synthetic inputs only. No external acquisition or actual
strategy execution is authorized.

Do not reopen accepted execution infrastructure or
repeat completed acceptance suites.

#### Accepted integration evidence

Execution adapter: 30/30 tests in 9.590 seconds.
Unified integration: 24/24 tests in 8.007 seconds.
Unified integration exit code: 0.
Protected files verified during integration: 357.

No historical or real-market strategy experiment
was performed. No model was fitted or promoted.

The synthetic transaction-cost loss is expected
fixture behavior, not an economic research result.

#### Accepted artifact fingerprints

- app/daily_pipeline.py: 12579fa30b1ad64db80856a9fae2047b062daf2134c8ca50d6d7d559304749db
- app/position_sizing.py: abc0cccfcd174ff08cbebe2bb2d28e1c7eb5ca3a3760f6ecbe63ff843f4dc2e9
- app/research_backtest_engine.py: f28d0afe5aa8ec77562bc73dc9b2d8578801f8e86139e539aa254a77131809c7
- app/research_backtest_workflow.py: 627ba131b66f34424d3da56688eb0c798fbfb09ddbe420f8737b149f8c6c3136
- app/research_portfolio_scheduler.py: 8d8f5c01d1899fa15f31163204dbbdef91bbe2b74875dd3f6356165081262478
- app/research_prospective_evidence.py: 6a6c301c4865decea17c2b5007757cb5627d5bfbc181d3290f0da88e87fc3d7e
- app/research_prospective_execution.py: f744e71fca371c706ae1db0d26ab02b65696b0bd10f25aa89b6b05567c6842de
- app/research_prospective_protocol.py: 855f6e2dfd7cab40d4ac793baaecea5c6b2fd46b1ef567ecb238af0122ab6c74
- app/research_prospective_unified.py: 2f30de7770d059531fa8c5031a249eb18c6eea9c5aae88a8ff742830fa0a9a08
- app/research_prospective_workflow.py: d6e2d50c3d5f107297a565355379119ba3452f330f0f459b7ff8e5420b90522f
- app/train_model.py: 16f8316f3a10e197eccfd43e7b77a9f2023958b4298095d1ae6b62a224741099
- data/models/champion_model.pkl: 85ce7c1d09b856cef35d014094e4be1af1354ed371d2d124fce52117f28250ce
- data/models/model_metrics.csv: 24b86d0478e25c9c0d739a8fb7417fd0389abe78739c8d50e954ce25a0c5a2d8
- docs/PROSPECTIVE_OPERATIONAL_DESIGN_DRAFT.md: a9e297189a909c51e4302b3cfbff10bdba15f31e794555d71223666c52447d46
- tests/test_research_prospective_evidence.py: 85e5d9fc9bb621e87968d7fc1a9261ac7fd1b20f6c2d5003beae56e7dbe9036e
- tests/test_research_prospective_execution.py: 08b7f8fd17c461d51192e36ef66112567c0dcb9fd23d84a5a385ba4be80e2d86
- tests/test_research_prospective_protocol.py: 8a04a71848ef03a2870680e4d5fc6682a465f4b2d7bd94fc66b909da6675b690
- tests/test_research_prospective_unified.py: a3e9eb71595b6a3b13c45977784a38dde794957722d6d2c8d10b922a00745410
- tests/test_research_prospective_workflow.py: cd7f8d1cb748ed00af7e3d5674778c85e9d63062bb14791e75b2468095c74677

---

### Prospective Strategy Signal Generation Acceptance

- Checkpoint: PROSPECTIVE-SIGNAL-GENERATION-54DAA0737F34
- Recorded UTC: 2026-11-27T18:33:43.338976+00:00
- Git HEAD: 4e3d495c23da6bf814831f4b1df8c7074ad7d9d9
- Status: ACCEPTED_SYNTHETIC_ENGINEERING
- Signal generation milestone: COMPLETE
- Previous cumulative acceptance: 1103
- New acceptance: 40/40
- Acceptance runtime: 12.683 seconds
- Acceptance exit code: 0
- Protected files verified during acceptance: 368
- Cumulative engineering acceptance: 1143
- Combined prospective acceptance: 190/190

Acceptance totals are accumulated component results,
not a newly executed full regression suite.

#### Accepted prospective component inventory

| Component | Accepted tests |
|---|---:|
| Protocol validation | 36 |
| Evidence snapshot and chain | 36 |
| Preparation workflow | 24 |
| Execution input adapter | 30 |
| Unified execution integration | 24 |
| Strategy signal generation | 40 |
| Total | 190 |

#### Accepted implementation

- app/research_prospective_signals.py
- tests/test_research_prospective_signals.py

The existing scanner, feature and indicator contracts
were reconciled before implementation.

Existing production modules were not modified.

The isolated signal generator accepts declared universe
membership, synthetic daily price histories, a signal
session and a timezone-aware decision timestamp.

The proposed strategy uses:

- 50 completed XNYS exchange sessions.
- Positive 20-session adjusted-close momentum.
- Momentum expressed as a fractional return.
- Adjusted close above SMA20 above SMA50.
- Minimum as-traded closing price of USD 5.
- Minimum trailing 20-session average dollar volume
  of USD 1,000,000.
- Dollar volume calculated from as-traded close
  multiplied by corresponding daily share volume.
- Descending unrounded momentum ranking.
- Ascending canonical symbol tie-breaking.
- Decision after session close and before next open.
- Earliest entry on the following exchange session.

Missing required sessions are excluded without filling.
Late observations cannot produce eligible candidates.
Future session observations are excluded from calculations
and decision input fingerprints.

The output preserves the evidence candidate contract:
symbol, rank, score and approved.

Candidate approved means synthetic strategy eligibility,
not actual trade authorization.

Accepted behavior includes numerical formulas, boundary
conditions, universe validation, chronological isolation,
future prefix invariance, deterministic ranking, input
isolation, fingerprinting and evidence chain compatibility.

#### Environment recovery

The correct project is scanner-project.
The correct interpreter is its own virtual environment.

The initial acceptance attempt failed before test execution
because exchange_calendars was unavailable to the invoked
interpreter.

A subsequent recovery attempt used the unrelated
career-agent project and was not accepted.

The final acceptance used scanner-project's explicit
virtual environment interpreter with exchange_calendars
4.13.3 already installed.

All 40 new tests passed. No dependency installation was
required in the final accepted scanner-project run.

#### Limitations and safeguards

The accepted signal generator is synthetic-only.

Its universe membership, adjusted prices and availability
timestamps are supplied assertions, not independently
verified point-in-time market evidence.

The implementation does not establish historical security
identity, delisting completeness or provider licensing.

The declared adjustment basis does not independently
prove the absence of future corporate-action information.

Signal configuration constants implement the proposed
research design and are not an approved operational freeze.

Signal-to-evidence compatibility is accepted. A complete
persistent signal-to-execution capture workflow remains
outstanding.

Generated fingerprints are not independent trusted
timestamps or immutable storage guarantees.

No economic profitability has been established.

- Monthly market data budget: USD 0.
- Permitted free sources only.
- Provider validation: DEFERRED.
- Provider certification: NOT GRANTED.
- Actual configuration frozen: NO.
- Operational readiness: NOT ESTABLISHED.
- Prospective collection: NOT STARTED.
- External market data acquired: NO.
- Historical data certification: NOT GRANTED.
- Historical execution: NOT AUTHORIZED.
- Actual strategy execution: NOT AUTHORIZED.
- Economic acceptance: NOT GRANTED.
- Model fitting or retraining: NOT AUTHORIZED.
- Champion promotion: NOT AUTHORIZED.
- Production unlock: NOT AUTHORIZED.
- Paper trading: NOT AUTHORIZED.
- Live trading: NOT AUTHORIZED.

Reserved October 2026 evaluation data remains protected.
The previously rejected economic experiment remains closed.

#### Historical · Next development objective

OPERATIONAL EVIDENCE CAPTURE ENGINEERING

Reuse the accepted protocol snapshot, evidence chain,
signal generator, preparation workflow and execution
integration contracts.

Develop the smallest necessary isolated capability for
persistent synthetic evidence capture, artifact fingerprint
verification and reproducible session records.

No external data acquisition or actual prospective
collection is authorized.

Do not reopen completed signal-generation or execution
integration milestones.

#### Accepted signal-generation evidence

40/40 new tests passed in 12.683 seconds.
Acceptance exit code: 0.
Protected files verified: 368.

No real-market strategy experiment was performed.
No historical execution or model fitting occurred.

#### Accepted implementation fingerprints

- app/daily_pipeline.py: 12579fa30b1ad64db80856a9fae2047b062daf2134c8ca50d6d7d559304749db
- app/research_prospective_evidence.py: 6a6c301c4865decea17c2b5007757cb5627d5bfbc181d3290f0da88e87fc3d7e
- app/research_prospective_execution.py: f744e71fca371c706ae1db0d26ab02b65696b0bd10f25aa89b6b05567c6842de
- app/research_prospective_protocol.py: 855f6e2dfd7cab40d4ac793baaecea5c6b2fd46b1ef567ecb238af0122ab6c74
- app/research_prospective_signals.py: 54daa0737f34d0955ae6841679bc146e6d83cf7085c371c199390a47e4fb8573
- app/research_prospective_unified.py: 2f30de7770d059531fa8c5031a249eb18c6eea9c5aae88a8ff742830fa0a9a08
- app/research_prospective_workflow.py: d6e2d50c3d5f107297a565355379119ba3452f330f0f459b7ff8e5420b90522f
- app/train_model.py: 16f8316f3a10e197eccfd43e7b77a9f2023958b4298095d1ae6b62a224741099
- data/models/champion_model.pkl: 85ce7c1d09b856cef35d014094e4be1af1354ed371d2d124fce52117f28250ce
- data/models/model_metrics.csv: 24b86d0478e25c9c0d739a8fb7417fd0389abe78739c8d50e954ce25a0c5a2d8
- docs/PROSPECTIVE_OPERATIONAL_DESIGN_DRAFT.md: a9e297189a909c51e4302b3cfbff10bdba15f31e794555d71223666c52447d46
- tests/test_research_prospective_signals.py: fd83366d79289a2189527e2402d5a81f83a029a90bb4809ff22b32d662b2fa70

### Permanent milestone: Persistent Evidence Capture

Date: 2026-11-27

Checkpoint: PERSISTENT-EVIDENCE-CAPTURE-5BEAA7739E56

Status: ACCEPTED_SYNTHETIC_ENGINEERING

#### Acceptance inventory

| Component | Accepted tests |
|---|---:|
| Prospective protocol | 36/36 |
| Chronological evidence chain | 36/36 |
| Evaluation preparation | 24/24 |
| Execution adapter | 30/30 |
| Unified synthetic execution | 24/24 |
| Strategy signal generation | 40/40 |
| Persistent evidence storage | 24/24 |
| Persistent capture workflow integration | 16/16 |
| Combined prospective acceptance | 230/230 |

Persistent evidence capture acceptance: 40/40.

Previous cumulative engineering acceptance: 1167.

Current cumulative engineering acceptance: 1183.

Persistent storage acceptance runtime: 9.434 seconds.

Capture workflow integration runtime: 20.161 seconds.

Integration acceptance exit code: 0.

Protected files verified during integration: 370.

Persistent evidence capture engineering milestone: 100% complete
within the accepted synthetic scope.

#### Accepted capabilities

- Persistent SQLite storage of synthetic protocol snapshots.
- Transactional chronological session capture.
- Original serialized artifact storage and recovery.
- SHA-256 artifact fingerprint verification.
- Externally supplied snapshot and head anchor verification.
- Duplicate and skipped session rejection.
- Transaction rollback on failed capture.
- Detection of modified artifacts and records.
- Detection of evidence-chain truncation against a supplied anchor.
- Automatic synthetic strategy signal generation and capture.
- Binding of generated candidates to stored signal inputs and results.
- Rejection of future observations at the capture boundary.
- Rejection of late-arriving observations at the capture boundary.
- Deterministic signal regeneration from stored artifacts.
- Rejection of hash-consistent but incorrectly generated signals.
- Missing-session continuity.
- Numeric signal configuration compatibility checks.
- Replay verification before evaluation preparation.
- Replay verification before unified synthetic execution.
- Preservation of all authorization safeguards.

#### Implementation fingerprints

- `app/research_prospective_capture.py`: `d73a3ebda643595e2bcabb0c7e3505339944a74645f066ca7945e677619aa77b`
- `tests/test_research_prospective_capture.py`: `0d23ecee3a6f137d904667c0b0ab259fcff4ce6cdd4ac0e602aa46b1761c2d2e`
- `app/research_prospective_capture_workflow.py`: `5beaa7739e56281c003e372e1e10c02c40b171dd240549ddc6228934984de225`
- `tests/test_research_prospective_capture_workflow.py`: `946083fa82e6c8b435d4932b6ef3427db84cafb2ebc965a2c2800cdefd3b8165`

#### Operational limitations

The accepted implementation is synthetic research infrastructure,
not an operationally certified collection or trading system.

- SQLite storage remains locally mutable.
- Independent immutable storage has not been established.
- Independently trusted timestamps have not been established.
- External anchor trust and custody have not been established.
- Captured artifacts contain serialized synthetic inputs, not
  independently authenticated provider responses.
- Declared observation timestamps are not independent proof
  of actual market data availability.
- Numeric configuration compatibility does not certify every
  strategy formula or protocol description.
- The capture boundary rejects late and future observations.
  The standalone signal generator can still include late historical
  observations in its input fingerprint while excluding them
  from candidate ranking.
- Synthetic execution prices are separate from captured signal prices.
- Candidate sector metadata and corporate-action declarations
  are not independently certified.
- Full observation-period replay performance is unverified.
- Repeated artifact reads perform repeated store verification.
- No actual prospective observation period has been completed.
- No economic performance claim is established.

#### Authorization and governance

Monthly data budget: USD 0.

Provider validation: DEFERRED.

Provider certification: NOT GRANTED.

Actual configuration frozen: NO.

Operational readiness: NOT ESTABLISHED.

Immutable storage established: NO.

Trusted timestamps established: NO.

Prospective collection: NOT STARTED.

External market data acquired: NO.

Historical execution authorized: NO.

Actual strategy execution authorized: NO.

Economic acceptance: NOT GRANTED.

Model fitting authorized: NO.

Champion promotion authorized: NO.

Production pipeline unlock authorized: NO.

Paper trading authorized: NO.

Live trading authorized: NO.

The existing champion model and production pipeline remain protected.

October 2026 reserved evaluation data remains protected.

Previously rejected economic experiments remain closed.

Synthetic engineering acceptance does not authorize any
operational, historical, model-training or trading activity.

#### Historical · Next roadmap objective

BENCHMARK METHODOLOGY IMPLEMENTATION

Required scope:

1. Define consistent benchmark observation and execution windows.
2. Reuse existing cash, SPY and QQQ benchmark infrastructure.
3. Implement a point-in-time liquidity-ranking reference.
4. Implement a reproducible seeded random-selection reference.
5. Apply comparable execution, cost and capital constraints.
6. Preserve missing-data and corporate-action safeguards.
7. Establish deterministic benchmark evidence fingerprints.
8. Report strategy excess returns against comparable references.
9. Keep synthetic acceptance separate from economic acceptance.

Benchmark work must remain isolated and synthetic until the
necessary data, configuration and execution approvals are granted.

Do not repeat accepted persistent capture tests or reopen
this milestone without material evidence of a defect.

#### Experiment classification

Synthetic engineering acceptance only.

New integration acceptance: 16/16.

No market data acquisition, historical strategy experiment,
model fitting, parameter optimization or economic evaluation
was performed.

No previously rejected experiment was reopened.

---

### BENCHMARK-METHODOLOGY-CLOSURE-E78DBA8133C8

Date: 2026-11-27

#### Experiment record

Experiment:
Comparable synthetic prospective benchmark execution.

Date: 2026-11-27.

Purpose:
Verify that momentum, liquidity ranking and seeded random
selection can reuse the accepted synthetic execution
infrastructure with aligned windows and preserved evidence.

Result:
TECHNICAL ACCEPTANCE PASS.

Economic conclusion:
NOT EVALUATED.

No investment profitability conclusion may be drawn from
equal-price synthetic execution fixtures.

#### Verified acceptance

- Benchmark selection foundation: 36/36 PASS.
- Comparable benchmark execution integration: 24/24 PASS.
- Combined benchmark acceptance: 60/60.
- Combined prospective acceptance: 290/290.
- Cumulative accepted engineering tests: 1243.
- Integration acceptance runtime: 52.279 seconds.
- Integration acceptance exit code: 0.
- Protected files verified during integration: 374.
- Existing application, test and documentation files
  remained unchanged during integration.
- No new dependencies.
- No Git commit performed.

#### Accepted implementation

- app/research_prospective_benchmarks.py
- tests/test_research_prospective_benchmarks.py
- app/research_prospective_benchmark_execution.py
- tests/test_research_prospective_benchmark_execution.py

#### Accepted synthetic capabilities

- Point-in-time benchmark input validation.
- Shared eligible universe for liquidity and random ranking.
- Liquidity ranking using trailing 20-session average
  as-traded dollar volume.
- Deterministic seeded random ranking.
- Snapshot-bound random seed.
- Verified replay of original captured signal inputs.
- In-memory derived benchmark evidence chains.
- Preservation of original persistent evidence.
- Independent momentum, liquidity and random portfolios.
- Reuse of accepted synthetic portfolio execution.
- Matched execution windows.
- Shared snapshot execution configuration.
- Portfolio return and excess-return calculations.
- Deterministic comparison input fingerprints.
- Read-only persistent store verification.
- Authorization safeguards.

#### Scope and limitations

Acceptance is restricted to synthetic engineering behavior.

- Execution prices are flat synthetic fixtures.
- No external market data was acquired.
- No actual strategy profitability was established.
- Comparative execution acceptance uses a single-symbol
  fixture and does not establish multi-symbol behavior.
- Missing-session and unknown-action propagation are
  implemented but not separately exercised by the new
  comparative integration acceptance suite.
- Empty eligible portfolios are not established as
  supported cash-only comparison cases.
- Derived benchmark chains are not original captures.
- Derived benchmark manifests are not persisted.
- Random selection uses one snapshot-bound seed.
- Random ensemble uncertainty is not established.
- Sector metadata remains uncertified.
- Cash, SPY and QQQ remain descriptive references,
  not independently cost-matched trading portfolios.
- Provider certification remains outstanding.
- Trusted timestamps and independent immutable evidence
  anchoring remain outstanding.
- Full-period prospective performance remains unverified.

#### Operational authorization

- Monthly data budget: USD 0.
- Provider validation: DEFERRED.
- Provider certification: NOT GRANTED.
- Actual configuration frozen: NO.
- Operational readiness: NOT ESTABLISHED.
- Prospective collection: NOT STARTED.
- Historical execution: NOT AUTHORIZED.
- Economic acceptance: NOT GRANTED.
- Model fitting: NOT AUTHORIZED.
- Champion promotion: NOT AUTHORIZED.
- Production unlock: NOT AUTHORIZED.
- Paper trading: NOT AUTHORIZED.
- Live trading: NOT AUTHORIZED.
- Authorization gates A-G remain closed.

#### Accepted implementation fingerprints

app/research_prospective_benchmarks.py:
217213b9c18a370e041d53d31ae02217b76ab82608d9647d7994a49f164c6ec4

tests/test_research_prospective_benchmarks.py:
2766ba2140de2d97bec5847a8fe121ba01f5c1655174da6d5fa1afe9dd2eaab7

app/research_prospective_benchmark_execution.py:
e78dba8133c8b06056649d89b20c574208698e6f8bae58b1d766000b105d1e74

tests/test_research_prospective_benchmark_execution.py:
70cd52ecaf90e60d03e3ccbcff86bd27fc7ec414ea56b5f9623675460e085a40

---

### Prospective Evaluation Reporting Closure

Date: 2026-11-27

Checkpoint: PROSPECTIVE-REPORTING-CLOSURE-78B4227A4749

Status: TECHNICALLY_ACCEPTED_SYNTHETIC_ONLY

#### Acceptance

- Economic assessment foundation: 20/20 PASS.
- Evaluation report components: 16/16 PASS.
- End-to-end report integration: 18/18 PASS.
- Total new accepted tests: 54/54.
- Cumulative accepted engineering tests: 1297.
- Prospective reporting technical implementation complete.

#### Accepted modules

- app/research_prospective_economic_assessment.py
- app/research_prospective_evaluation_report.py
- tests/test_research_prospective_economic_assessment.py
- tests/test_research_prospective_evaluation_report.py
- tests/test_research_prospective_report_integration.py

#### Public interfaces

- assess_economic_thresholds(...)
- run_prospective_evaluation_report(...)

#### Accepted capabilities

- Unified synthetic portfolio reporting.
- Dollar-based net profit and loss.
- Dollar-based profit factor.
- Completed trade counts and transaction costs.
- Session-end portfolio exposure.
- Maximum drawdown.
- Winning trade concentration.
- Cash, SPY, QQQ, liquidity and random benchmarks.
- Benchmark-relative excess returns.
- Snapshot-bound numerical thresholds.
- Recorded and planned coverage denominators.
- Minimum and extended observation sufficiency.
- Explicit unavailable metrics.
- Deterministic report fingerprint.
- Original persistent evidence preservation.
- Incorrect evidence-head rejection.
- Closed authorization gates.

#### Limitations

- End-to-end acceptance uses a single-symbol synthetic fixture.
- Execution prices are flat synthetic prices.
- Synthetic losses reflect transaction costs.
- No real-market profitability is established.
- Exposure is measured at session end.
- Reported costs cover completed trades.
- Numerical minimum comparisons are inclusive.
- Free-text decision rules are not interpreted.
- Planned-window coverage is used for threshold assessment.
- Undefined profit factor remains unavailable.
- Statistical uncertainty is not established.
- Random benchmark uses one snapshot-bound seed.
- Cash, SPY and QQQ are descriptive references.
- Full-period performance remains unverified.
- External provider certification remains outstanding.
- Trusted timestamps and immutable anchoring remain outstanding.

#### Operational restrictions

- Historical data certification: NOT GRANTED.
- Operational configuration freeze: NOT GRANTED.
- External collection authorization: NOT GRANTED.
- Historical execution authorization: NOT GRANTED.
- Model training authorization: NOT GRANTED.
- Economic acceptance: NOT GRANTED.
- Champion promotion: NOT GRANTED.
- Production authorization: NOT GRANTED.
- Paper trading authorization: NOT GRANTED.
- Live trading authorization: NOT GRANTED.
- All operational gates A-G remain closed.
- Provider budget remains USD 0.

#### Development continuation

Prospective evaluation reporting is technically closed.

Reconcile the remaining roadmap objectives before selecting
the next implementation milestone. Do not reopen accepted
reporting components without material evidence of a defect.

Do not repeat accepted tests solely for documentation closure.

---

</details>

<details>
<summary>Monitoring, synthetic paper trading and display</summary>

> Historical record from `b13b863`, lines 4175–4702. Instructions, permissions and counts apply only to this checkpoint.

### Phase 6 - Advanced Model Monitoring Closure

Date: 2026-11-28

Checkpoint: `PHASE-6-MONITORING-CLOSURE-717B11C2527A`

Git HEAD:
`4e3d495c23da6bf814831f4b1df8c7074ad7d9d9`

#### Milestone disposition

Phase 6 synthetic engineering implementation and
behavioral acceptance: COMPLETE.

Operational monitoring certification: NOT ESTABLISHED.

This closure supersedes earlier Phase 6 implementation
status descriptions. It does not supersede existing
governance restrictions or grant operational approval.

#### Accepted engineering results

| Component | Accepted tests |
|---|---:|
| Feature and prediction drift | 28/28 |
| Rolling model performance | 32/32 |
| Unified model health scoring | 24/24 |
| Controlled retraining recommendations | 28/28 |
| Champion/challenger and rollback review | 30/30 |
| Monitoring dashboard | 28/28 |
| Integrated monitoring acceptance | 16/16 |
| Phase 6 total | 186/186 |

Previous cumulative acceptance: 1297.

Phase 6 additional accepted tests: 186.

Updated cumulative accepted test count: 1483.

Integrated monitoring scenarios: 10/10.

Integrated acceptance runtime: 0.188 seconds.

Acceptance exit code: 0.

Dashboard preview generation: PASS.

Dashboard preview fingerprint: PASS.

Preview SHA-256:
`3E793C09B15F4F59B3E78D08FB9944E0A6C1CDFC286431490E298FE7A3C7AEF1`

#### Accepted monitoring capabilities

- Empirical KS-distance feature and prediction drift.
- Missingness and minimum evidence safeguards.
- Chronological rolling predictive performance.
- Outcome availability and future-label exclusion.
- Reference-versus-current model health assessment.
- Critical deterioration and incomplete evidence handling.
- Persistent deterioration and retraining cooldown policy.
- Manual retraining review recommendations.
- Matched champion/challenger evaluation observations.
- Predictive improvement and non-regression requirements.
- Manual rollback candidate review.
- Read-only synthetic HTML monitoring dashboard.
- Deterministic report fingerprints.
- End-to-end synthetic monitoring interoperability.

#### Integrated scenarios

1. Healthy monitoring.
2. Distribution drift without performance deterioration.
3. Insufficient evidence.
4. Performance recovery.
5. Single critical monitoring period.
6. Active retraining cooldown.
7. Stale monitoring evidence.
8. Persistent predictive deterioration.
9. Manual rollback candidate review.
10. Inferior challenger rejection.

#### Accepted source fingerprints

- `app/research_model_drift.py`: `7935e8b53e31841f2611c326a815cb20ebb431310a89ea6611a9c310c38fed8f`
- `tests/test_research_model_drift.py`: `cccdcedf44d3f0df6ea15252e5557cef036c97bc442910e816828eed05db80a1`
- `app/research_model_rolling_performance.py`: `b5b06d68fc5fab6406d1c034c8ef2685785e373390254d1ec82af466f992f8ad`
- `tests/test_research_model_rolling_performance.py`: `ab22b2926e028b46e58dde05144909901f00695cbe7b2326daccd7c2a337b8af`
- `app/research_model_health.py`: `723eaffa6b78d9aacc67100933e97e74f682724dc99f2610c0c3a4d37840922b`
- `tests/test_research_model_health.py`: `da3a3bdae91d695604f3d4cea986b2aad1398a30a715a39248113616cd550561`
- `app/research_model_retraining_policy.py`: `ab7f6188fcb2e09f51d244c3cb2cede4b36ed964c7564316252bebfc9069683a`
- `tests/test_research_model_retraining_policy.py`: `d43c719f7bda3ee42815689c8598b40b1b9efd55a04dc4cbb8efab423f676ebd`
- `app/research_model_version_comparison.py`: `7fc18e01bc498690ae7638e0731af1baff7a5bee1888bf7db49e5b1580e71342`
- `tests/test_research_model_version_comparison.py`: `5e0e3ed9ddf2e55bdf517737a39acbe25af39415c5b7a91052258895ad8f660c`
- `app/research_model_monitoring_dashboard.py`: `e3a249b3273709c0b6608ea2fb790ff378567928ee9acc9d5ff6e9efb8da2fa8`
- `tests/test_research_model_monitoring_dashboard.py`: `489ef1bdc8eaf8bd3b1e447c65ccff6ab866a8798ed5fbd16ec49b76370b0c89`
- `tests/test_research_model_monitoring_integration.py`: `717b11c2527aa5ce5ac1aa8457d1bfee2b63b5e7b427a5bb356b792d6bab8032`

#### Operational limitations

- All acceptance evidence is synthetic.
- Actual champion predictive health remains unverified.
- Caller-supplied timestamps and observations are not
  independently authenticated.
- Distribution drift does not establish concept drift.
- Monitoring and comparison thresholds are provisional.
- Statistical significance and uncertainty are not established.
- Overlapping rolling windows are not independent.
- Predictive performance is not economic performance.
- Health and challenger fixtures are separate evidence sets.
- Report fingerprints are not proof of authentic provenance.
- Actual model artifact identity is not verified.
- Historical rollback eligibility is not verified.
- Retraining and rollback recommendations are advisory only.
- Dashboard rendering is isolated from the production pipeline.
- Dashboard has no automatic refresh or live data connection.
- Integration safety flags are not independent instrumentation
  of all possible operational side effects.
- Existing legacy monitoring defects remain outside this
  accepted synthetic implementation.
- No real-world economic acceptance has been established.

#### Governance restrictions

All operational authorization gates remain closed.

- Model training: NOT AUTHORIZED.
- Automatic retraining: NOT AUTHORIZED.
- Champion promotion: NOT AUTHORIZED.
- Registry modification: NOT AUTHORIZED.
- Model rollback execution: NOT AUTHORIZED.
- Production pipeline unlock: NOT AUTHORIZED.
- Paper trading execution: NOT AUTHORIZED.
- Live trading: NOT AUTHORIZED.

Existing champion and production datasets remain protected.

External provider validation remains deferred.

Approved external data budget: USD 0.

#### Historical · Next roadmap objective

Reconcile Phase 7 paper trading architecture and readiness
requirements against the current repository and project
documentation.

Do not initiate paper trading, connect a broker, submit
orders, acquire external data, train models or promote a
champion without the applicable authorization.

Proceed with isolated synthetic engineering where appropriate.

Do not reopen accepted Phase 6 components without material
evidence of a defect.

Do not repeat accepted tests solely for documentation closure.

#### Experiment disposition

Integrated synthetic monitoring experiment accepted.

Ten scenarios exercised through accepted monitoring
components and the HTML dashboard.

No real model fitting, historical trading experiment,
economic validation or production execution occurred.

---

### Phase 7 synthetic paper trading engineering closure

- Checkpoint: `PHASE-7-PAPER-TRADING-CLOSURE-1CBF7E2FB53D`
- Recorded UTC: 2026-11-29T04:25:57.074850+00:00
- Git HEAD at closure: `4e3d495c23da6bf814831f4b1df8c7074ad7d9d9`
- Git branch: `main`
- Engineering status: COMPLETE
- Phase 7 acceptance: 272/272
- Cumulative accepted tests: 1755
- Final integration acceptance: 16/16
- Final integration runtime: 2.214 seconds
- Final integration exit code: 0
- Final integration protected sources: 15/15
- Operational paper trading authorization: NOT GRANTED
- Live trading authorization: NOT GRANTED
- Economic acceptance: NOT ESTABLISHED

#### Accepted Phase 7 test evidence

| Component | Accepted tests |
|---|---:|
| Synthetic order lifecycle | 36/36 |
| Synthetic execution engine | 36/36 |
| Cash and position ledger | 40/40 |
| Capital protection controller | 36/36 |
| Order and portfolio reconciliation | 28/28 |
| Persistent journal and recovery | 32/32 |
| Broker isolation gateway | 32/32 |
| Read-only dashboard | 16/16 |
| End-to-end integration | 16/16 |
| Total | 272/272 |

The cumulative count records accepted engineering tests
from successive development milestones. It is not a new
full-repository regression run or an economic certification.

#### Accepted implementation

- app/research_paper_orders.py
- app/research_paper_execution.py
- app/research_paper_ledger.py
- app/research_paper_capital.py
- app/research_paper_reconciliation.py
- app/research_paper_persistence.py
- app/research_paper_gateway.py
- app/research_paper_dashboard.py
- tests/test_research_paper_integration.py

#### End-to-end financial acceptance

Synthetic round-trip fixture:

- Initial capital: 7000.00
- Buy quantity: 10 shares
- Buy reference price: 100.00
- Buy slippage: 1.00
- Buy commission: 0.10
- Sell reference price: 110.00
- Sell slippage: 1.10
- Sell commission: 0.10
- Aggregate commission: 0.20
- Aggregate slippage: 2.10
- Final cash and equity: 7097.70
- Realized P/L: 97.70
- Unrealized P/L: 0
- Open positions: 0
- Pending orders: 0

These are synthetic accounting results, not observed
market returns or evidence of strategy profitability.

#### Safety boundary

All actual execution and model modification gates remain
closed. No authorization is granted for:

- Broker connectivity or credential handling.
- External paper orders.
- Live trading.
- Production execution.
- Model training or retraining.
- Champion promotion or rollback.
- Economic acceptance.

The gateway is an application-level allowlist and
authorization boundary, not a process-level sandbox.

#### Remaining limitations

- Synthetic caller-supplied prices, timestamps and liquidity.
- No authenticated market-data or broker provenance.
- No actual broker integration or external order routing.
- No operational exchange-session certification.
- No independently refreshed portfolio market marks.
- Entry ceiling applies to the reference price; modeled
  execution costs are reserved separately.
- Long-only, whole-share synthetic accounting.
- Weighted-average cost, not tax-lot accounting.
- No settlement, deposits, withdrawals or corporate-action
  accounting in the synthetic paper ledger.
- Fixed and minimum per-order fees are not supported by
  the synthetic partial-fill execution model.
- Temporary synthetic SQLite databases only.
- Full-history replay on every journal operation.
- No independently anchored immutable journal.
- Journal-tail truncation is not independently authenticated.
- No cross-version replay or schema migration guarantee.
- Physical power-loss and operating-system reboot durability
  are not certified.
- No caller authentication or process-level isolation.
- Dashboard is static and read-only.
- Dashboard has no historical equity curve or live refresh.
- Dashboard preview was automatically validated;
  independent visual inspection is not recorded.
- Gateway argument allowlist requires synchronization with
  the controller interface.
- Safety flags and tested rejection paths do not establish
  platform-wide network isolation.
- Real-world economic and operational readiness remain
  unestablished.

#### Historical · Next development checkpoint

Phase 7 synthetic engineering is closed.

The next action is a read-only reconciliation of the
remaining documented roadmap and unresolved acceptance
gates.

Do not reopen accepted Phase 7 components without material
evidence of a defect.

Do not initiate live trading, external paper trading,
production deployment, model training or model promotion
without explicit authorization.

Prioritize completion of the remaining necessary project
objectives rather than adding unrelated infrastructure.

#### Final integration evidence

Accepted scenarios:

1. Empty account to dashboard.
2. Buy reservation, restart and dashboard.
3. Partial fill, restart and cancellation.
4. Complete buy/sell round trip.
5. Partial sell and restart.
6. Rejected buy preserves dashboard.
7. Unowned sell preserves account.
8. Reference-price ceiling rejection and recovery.
9. Duplicate fill after restart.
10. Unauthorized modes cannot change state.
11. Corrupted journal blocks recovery and dashboard.
12. Reproducible dashboard after restart.
13. No-fill reservation survives restart.
14. Transaction cost reconciliation.
15. Dashboard source fingerprint chain.
16. End-to-end authorization boundary.

All 16 scenarios passed.

Dashboard preview SHA256:

408dd6679aa55edfe7d118f767f1d0446e51ca4aeb515cdb590a666303365f58

Dashboard preview fixture:

- Equity: 6998.90
- Cash: 5998.90
- Open positions: 1
- Pending orders: 1

#### Accepted source fingerprints

- `app/research_paper_orders.py`: `3d1689dddfeab481b2fb41673fd2da73644636099c45ceeb9f8d13025155da30`
- `tests/test_research_paper_orders.py`: `193aa766d32fd1de4570c535ccfa113e5c1ccc3b8f2caca2ff1f4a11da5cca90`
- `app/research_paper_execution.py`: `466271234be8790438734229b1f1f77042c0a30fa6bebe4e5695c8691407cc22`
- `tests/test_research_paper_execution.py`: `3fb6b3e500084a1831f3ad2f6ca5663305a41c32d0025a5ff534d508f110c479`
- `app/research_paper_ledger.py`: `e2d33ba7538742ef866871bc8912ccafea47a8663921508ece9cd79796c127ec`
- `tests/test_research_paper_ledger.py`: `591b67194c89133261cc389b40f3a9c0dbb7c2f86c22d3cae855884c63e08d9d`
- `app/research_paper_capital.py`: `d4438088f2223004e1457cdfa114a471cb4a597952e7f0581b19890f4875b5a9`
- `app/research_paper_reconciliation.py`: `d216f1e3cc3d9dfbc0ac3136d010a86be846f411fdaefce0715e8a254b74d27f`
- `tests/test_research_paper_reconciliation.py`: `00b71a9fc9e6d1e1b47d2892d7d76a5b3fa1afe9225221b33a8b4b47dc8476da`
- `app/research_paper_persistence.py`: `130261ccfb1988f0b268e0d1dde832fab28119699e92b63b07e6fa69ba805cde`
- `tests/test_research_paper_persistence.py`: `19c8341cf4c028884d430be707cfb57b5b3aed67e677c1b13ad8927e8edda45a`
- `app/research_paper_gateway.py`: `4242cf886972e38a3c8ad0b7bfa4b69cae5a4b674718a0b862bfad83fc27f051`
- `tests/test_research_paper_gateway.py`: `5a245f475cd092ddb578c2539812b77ab95acdb0b2c2ed69fa54972915be4469`
- `app/research_paper_dashboard.py`: `8508fff013bc6d9a982961838ab95e632f6b3f76018e467359da1d92c087de74`
- `tests/test_research_paper_dashboard.py`: `8950ccc4dc5ce8d84da43177a515d033a38977ce121429d4cc086586b236b2b3`
- `tests/test_research_paper_integration.py`: `1cbf7e2fb53d5e9eb5feb1919c1e50488b817e9f26743ef56a9db7ac7a64ea67`
- `app/position_sizing.py`: `abc0cccfcd174ff08cbebe2bb2d28e1c7eb5ca3a3760f6ecbe63ff843f4dc2e9`
- `app/research_execution_costs.py`: `2189dce7d20a39e8e824ca758cf2b2840488904fd71301658a38e32a341054b7`
- `app/daily_pipeline.py`: `12579fa30b1ad64db80856a9fae2047b062daf2134c8ca50d6d7d559304749db`
- `app/model_registry.py`: `2b3657d9d45142536d5591f707185d1c19e24d1b97a9e8873df1abbf67845576`

Current capital acceptance test baseline (not independently compared with its historical acceptance fingerprint):

- `tests/test_research_paper_capital.py`: `89f72729c41be7fb5e6380d8fbb96881e1d7e0e4211dda58cd738bd357c97ea6`

---

### Phase 9 Dashboard Engineering Closure

Checkpoint: PHASE-9-DASHBOARD-CLOSURE-F1A87D125E69

Date: 2026-11-28

Status: ENGINEERING COMPLETE

This checkpoint supersedes earlier Phase 9 progress
statements. Operational and economic authorization
boundaries remain unchanged.

#### Accepted milestones

- 9.1 Dashboard integration contract: COMPLETE.
- 9.2 Unified report aggregation: COMPLETE.
- 9.3 Eight-source dashboard integration: COMPLETE.
- 9.4 Safe local dashboard launcher: COMPLETE.
- 9.5 Integrated engineering acceptance and actual
  archive compatibility: COMPLETE.

#### Acceptance evidence

- Cumulative accepted engineering tests: 1869.
- Phase 9 acceptance tests: 114/114.
- Unified dashboard sources implemented: 8/8.
- Full eight-source isolated synthetic integration: PASS.
- Dashboard availability reconciliation: PASS.
- Local archive mode: PASS.
- Synthetic evidence isolation: PASS.
- Actual local archive compatibility: 3/3.
- Dashboard sections rendered: 8/8.
- Actual archive sections available: 3.
- Normal local mode unavailable sections: 5.
- Normal local mode synthetic sections: 0.
- Archive integrity: PASS.
- HTML integrity: PASS.
- Authorization boundary: PASS.
- Visual inspection: PENDING.

#### Dashboard source inventory

1. Market scanner.
2. AI research.
3. Economic evaluation.
4. Portfolio risk.
5. Model monitoring.
6. Paper simulation.
7. Data quality.
8. Model governance.

#### Actual local archive evidence

Market scanner:
data/history/2026-11-10_16-20_integrated_results.csv

SHA256:
3118a30155140331a1bf50aa49869420a9ced4ea22cb7b1913431be1479ad741

AI research:
data/analysis/ai_ranked_signals.csv

SHA256:
d8b9ea5c9b65f7ff4bb5b3cf8642dbf6b1afe86c7a8fc6c45d273b9777f01c0a

Data quality:
data/models/model_quality_report.csv

SHA256:
8b5815bfd15dd24a449cb59e357b5d528f4f794aa9887afd831355a9082bd21d

Actual local dashboard HTML SHA256:
b17c825ed64fe3d3c8968a9637881c991480716ecccb4c873219bc83a568b7d2

#### Permanent local launcher

From the project environment:

    python -m app.research_dashboard_launcher

The launcher generates a temporary static HTML file
and prints its local browser opening command.

#### Evidence and safety limitations

- Archived CSV artifacts are uncertified.
- File modification time is not a verified market
  observation timestamp.
- Archived scanner evidence is not a current signal.
- Archive summaries do not establish dataset quality.
- The normal local launcher exposes archive metadata,
  not current stock rankings or actual account balances.
- Five research sections require appropriate evidence
  and remain unavailable in normal local archive mode.
- Eight-source acceptance uses isolated synthetic
  fixtures and does not establish operational readiness.
- Synthetic portfolio and monitoring values are not
  actual account or champion performance evidence.
- Economic evaluation remains NOT_EVALUABLE.
- Governance blocked fixture remains BLOCKED.
- The launcher is static, without automatic refresh,
  interactive charts or current stock recommendations.
- The earlier allocation chart is not reproduced in
  the permanent launcher.
- Browser visual inspection remains pending.
- Fingerprints establish content consistency, not
  authenticated external provenance.
- Authorization flags and static HTML security are
  not independent process-level network isolation.
- Economic acceptance is NOT established.
- Operational readiness is NOT established.

#### Authorization disposition

- Network collection: NOT AUTHORIZED.
- Additional model fitting: NOT AUTHORIZED.
- Model retraining: NOT AUTHORIZED.
- Champion promotion: NOT AUTHORIZED.
- Production execution: NOT AUTHORIZED.
- Operational paper trading: NOT AUTHORIZED.
- Live trading: NOT AUTHORIZED.

#### Roadmap transition

Phase 9 dashboard engineering is COMPLETE.

Phase 8 live trading remains DEFERRED.

Phase 10 cloud deployment remains DEFERRED under
the local zero-cost project scope.

Next required milestone:

Phase 11 - Final project documentation, operational
instructions, known limitations, and engineering
handoff.

Do not reopen accepted milestones without material
evidence of a defect. Do not add unrelated research
modules or repeat accepted test suites merely to
increase cumulative test counts.

#### Document-specific disposition

Phase 9 engineering acceptance recorded without economic acceptance or model fitting.

---

</details>

<details>
<summary>Local engineering closure, operating limits and provider qualification</summary>

> Historical record from `b13b863`, lines 4703–4999. Instructions, permissions and counts apply only to this checkpoint.

## Final Local Engineering Closure

Checkpoint: LOCAL-ENGINEERING-CLOSURE-32A4D17EFFD9

Date: 2026-11-29

### Final engineering disposition

CURRENT LOCAL ENGINEERING ROADMAP: COMPLETE

Phase 11 documentation and engineering handoff:
COMPLETE.

The completed scope is a local AI-assisted research
platform with accepted engineering infrastructure,
controlled synthetic evaluation and read-only
archived reporting.

This closure is not an operational trading
authorization or an economic profitability
certification.

### Final acceptance baseline

- Cumulative accepted engineering tests: 1869.
- Phase 6 monitoring acceptance: 186/186.
- Phase 7 synthetic paper trading acceptance: 272/272.
- Phase 9 dashboard acceptance: 114/114.
- Unified dashboard sources implemented: 8/8.
- Full eight-source synthetic integration: PASS.
- Actual archive compatibility: 3/3.
- Local dashboard launcher: PASS.
- Final engineering handoff: PASS.
- Source preservation and USB backup: PASS.
- Final documentation reconciliation: COMPLETE.

The cumulative test count is historical acceptance
evidence, not a newly executed complete test suite.

### Final roadmap disposition

Phase 1 - Data infrastructure:
ENGINEERING ACCEPTED.

Phase 2 - Scanner and indicators:
ENGINEERING ACCEPTED.

Phase 3 - AI and ML infrastructure:
ENGINEERING ACCEPTED.

Phase 4 - Backtesting infrastructure:
ENGINEERING ACCEPTED.

Phase 5 - Portfolio intelligence:
ENGINEERING ACCEPTED.

Phase 6 - Model monitoring:
ENGINEERING COMPLETE.

Phase 7 - Synthetic paper trading:
ENGINEERING COMPLETE.

Phase 8 - Live trading:
DEFERRED.

Phase 9 - Dashboard and visualization:
ENGINEERING COMPLETE.

Phase 10 - Cloud deployment:
DEFERRED.

Phase 11 - Documentation and engineering handoff:
COMPLETE.

All nine phases included in the current local
engineering scope have reached their documented
engineering disposition.

### Backup acceptance evidence

Backup completed on 2026-11-29.

Destination:
E:\AI-Trading-Research-Backup

- Source files verified: 39586.
- Verified source size: 25.639 GiB.
- Missing files: 0.
- Content mismatches: 0.
- Unstable source files: 0.
- Critical handoff files: 12/12.
- Full source-file SHA256 verification: PASS.
- Robocopy exit code: 3.
- Robocopy failed files: 0.
- Destination-only files preserved: YES.
- Restore exercise: NOT PERFORMED.

This is the accepted Phase 11.2 backup evidence.
The final closure documentation is synchronized
separately to the verified backup.

The complete backup is not rehashed during this
documentation-only closure.

### Source-control disposition

Recorded Git HEAD:

4e3d495c23da6bf814831f4b1df8c7074ad7d9d9

Working tree entries at backup preflight: 9136.

Recorded classification:

- Data: 8918.
- Application: 113.
- Tests: 80.
- Documentation: 21.
- Other root-level entries: 4.

The four root-level entries include two unusually
named entries and two named scripts. Their purpose
has not been independently established by this
closure.

No cleanup, deletion, staging, commit or push is
authorized by this checkpoint.

The accepted local working tree has been preserved
in the verified USB backup.

GitHub synchronization remains outstanding.

The recorded Git HEAD does not contain or certify
all accepted local engineering changes.

### Approved local operating command

From the existing project environment:

    python -m app.research_dashboard_launcher

This is the accepted read-only local archive
dashboard launcher.

It creates a temporary HTML report and prints
a browser-opening command.

It does not run the production daily pipeline.

### Permanent handoff reference

    docs/FINAL_ENGINEERING_HANDOFF.md

This document and the final closure checkpoint
supersede earlier project-position statements.

Historical engineering and experimental records
remain preserved.

### Outstanding operational limitations

- Economic acceptance: NOT ESTABLISHED.
- Operational readiness: NOT ESTABLISHED.
- Prospective economic decision: NOT_EVALUABLE.
- Independent market-data certification: PENDING.
- Current archive freshness: NOT CERTIFIED.
- Production champion revalidation: NOT ESTABLISHED.
- Operational paper trading: NOT AUTHORIZED.
- Live trading: NOT AUTHORIZED.
- Browser visual inspection: PENDING.
- Physical backup restore exercise: NOT PERFORMED.
- GitHub synchronization: OUTSTANDING.
- Production scheduling: NOT AUTHORIZED.

The normal local dashboard displays three archived
evidence sections and five unavailable sections
when the accepted archive inventory is present.

The eight-source synthetic demonstration is not
an actual trading account.

The dashboard is static and does not provide
current stock recommendations, interactive
performance charts or automatic refresh.

Previously documented synthetic execution,
persistence, gateway, provenance and governance
limitations remain applicable.

### Final authorization boundary

No authorization is granted for:

- External market-data acquisition.
- Production pipeline execution.
- Additional model fitting.
- Automatic retraining.
- Champion promotion or replacement.
- Operational paper trading.
- Brokerage order execution.
- Live trading.
- Cloud deployment.

### Historical · Future development policy

The current local engineering development cycle
is closed.

Do not create additional research modules or
repeat previously accepted test suites solely
to extend development.

Future work must begin with a separately defined
objective, appropriate evidence and explicit
authorization.

The next operational priority, if authorized,
is resolving data certification and prospective
economic validation before operational paper
trading or real-capital deployment.

There is no automatically authorized next
development step.

---

## OPERATIONAL-STATUS-2026-12-02

### Operational assessments through 2026-12-02

O1: Offline archive assessment completed with restrictions.
O2: Prospective readiness assessment completed.
O3: Twelve operational policies approved.
O4: Provider documentation and licensing reviews completed
with unresolved conditions.

These are assessment and policy records, not new
economic experiments.

No new historical backtests or model fitting.
Actual prospective observations: zero.
Economic decision: NOT_EVALUABLE.

Detailed results: OPERATIONAL_RESEARCH_CONTRACT.md.

### O4 Provider Qualification Closure - 2026-12-19

Checkpoint: O4-CLOSURE-20261219

This checkpoint supersedes earlier O4 status entries.

- O4-A: COMPLETE.
- O4-B: CONDITIONAL - account-specific licensing restrictions remain.
- O4-C: PASS - API technical qualification.
- O4-D: PASS - historical coverage sample.
- O4-E: PASS - corporate-action sample.
- O4-F: CONDITIONAL ACCEPTANCE.

Selected provider: Alpaca Basic.
Market-data budget: $0/month.
Historical research feed: Delayed SIP.
Latest quote feed: IEX.

Accepted evidence:
- 4077 historical observations.
- 100 percent sampled exchange-session coverage.
- Zero missing sessions, duplicate dates or invalid bars.
- 12 cash dividends and 1 stock split validated.
- NVDA 10-for-1 split confirmed.
- Pagination completed successfully.

Qualification scripts:
- scripts/o4c_alpaca_api_check.py
- scripts/o4d_alpaca_coverage_check.py
- scripts/o4e_alpaca_corporate_actions_check.py

Detailed decision:
docs/ALPACA_PROVIDER_QUALIFICATION.md

At this checkpoint — Current roadmap position:
O5-A - Provider Integration.

Authorized boundary:
Offline integration preparation only.
Persistent market-data collection remains gated.
No production deployment, model training, champion
replacement, reserved evaluation data modification,
paper trading or live trading.

Full-universe coverage, independent price accuracy,
reverse splits, ticker continuity and account-specific
retention permissions remain uncertified.

</details>

<details>
<summary>O5 integration and regression</summary>

> Historical record from `b13b863`, lines 5000–5334. Instructions, permissions and counts apply only to this checkpoint.

### O5-B - Data Integrity Closure (2026-12-19)

Checkpoint: O5-B-CLOSURE-20261219
Status: COMPLETE - Offline synthetic engineering acceptance.
Previous Git checkpoint: f694a54.

Implemented:
- Reused accepted O5-A provider normalization.
- XNYS exchange-session validation.
- Missing and unexpected session rejection.
- Chronological and daily timestamp validation.
- Completed-session availability checks.
- SHA-256 source and request fingerprints.
- Fail-closed exception handling.

Acceptance: 21/21 targeted tests PASS.
Execution time: 0.478 seconds.

Affected source files:
- app/providers/alpaca.py
- tests/test_alpaca_data_integrity.py

Restrictions:
- Market-data budget: $0.
- Network and persistent collection disabled.
- Source authenticity and corporate-action certification pending.
- Operational approval remains False.
- No production deployment, model training, champion replacement,
  reserved evaluation data modification or trading authorized.

At this checkpoint — Next segment: O5-C - Research Universe.
Objective: Point-in-time stock eligibility.

GitHub push deferred.
This checkpoint supersedes earlier operational status entries.

### O5-C - Research Universe - 2026-12-19

Status: COMPLETE within offline synthetic acceptance scope.

Implementation:
- app/research_universe.py
- tests/test_research_universe.py

Acceptance:
- 37/37 targeted tests passed.
- Execution time: 0.13 seconds.
- Zero failures.
- One non-blocking dependency deprecation warning.
- Previous O5-A and O5-B tests not repeated.

Implemented:
- Point-in-time membership evidence gate.
- Canonical security identity and ticker mapping.
- Listing and delisting boundaries.
- Explicit exchange allowlist.
- Common-stock eligibility.
- Minimum raw stock price: USD 5.
- Minimum average daily dollar volume: USD 1000000.
- Liquidity lookback: 20 completed sessions.
- Minimum warmup: 50 completed sessions.
- Missing-session and future-information rejection.
- Sector and corporate-action verification gates.
- Source fingerprint validation.
- Deterministic eligibility and exclusion decisions.

Implementation SHA256:
BD7A8988B31C43DDA961E518D548DAD282137AAB4CF1217FDF5BCAF73534F9BB

Test SHA256:
7E36388C95B6CD611A46CD031C8E181E2BCDE2D0DA897F70390853EF9BC7DCCF

Limitations:
- Synthetic acceptance only.
- Upstream calendar and evidence verification required.
- Actual session completion times not independently verified.
- Historical universe completeness not certified.
- Provider licensing and retention restrictions remain active.
- Exchange allowlist not operationally frozen.
- No production integration or operational acquisition.

Protection boundaries:
- Market-data budget: USD 0.
- No network requests.
- No persistent market-data collection.
- No production modifications.
- No model fitting, retraining or promotion.
- Preserve model_v33 and reserved evaluation data.
- No paper or live trading.
- GitHub push deferred.

At this checkpoint — Next segment:
O5-D - Signal Integration.

Implement the approved model-independent momentum
and trend-confirmation signal logic using accepted
research universe eligibility and existing infrastructure.

### O5-D - Signal Integration Acceptance

Date: 2026-12-19.
Parent Git checkpoint: a6b8e46.

Scope: offline synthetic integration acceptance.

Test file:
tests/test_research_signal_integration.py

Command:
python -m pytest tests/test_research_signal_integration.py -q --tb=short -p no:cacheprovider

Results:
- Passed: 41.
- Failed: 0.
- Warnings: 1.
- Runtime: 1.85 seconds.
- Acceptance: PASS.

Module SHA256:
290C48DC79EB569A1A310E9F4E926585837D1B509DBB7C5BB5844960BA7EE61F

Test SHA256:
3D4B79540B35D10C2D7A399C630499BEBE63E58769A6B32C088877E04157CBBE

Accepted integration behavior:
- Universe eligibility before signal generation.
- Approved momentum and trend confirmation.
- Raw and adjusted price separation.
- Chronological and provenance protection.
- Deterministic ranking and reproducibility.
- Existing candidate contract compatibility.
- Synthetic-only authorization boundaries.

No economic evaluation performed.
No actual market observations collected.
No model training or champion replacement.
No paper or live trading.

At this checkpoint — Next: O5-E - Realistic simulated trade execution.

### 2026-12-19 - O5-E synthetic acceptance

Objective: realistic simulated trade execution.

Results:
- Tests: 21/21 PASS.
- Runtime: 31.24 seconds.
- Failures: zero.
- Warnings: one non-blocking dependency warning.

Verified next-session entry, stop and target exits,
ambiguous stop-first handling, opening gaps, time exits,
transaction costs, capital protection, missing-bar
handling, evidence reconciliation, reproducibility,
input isolation and closed authorization gates.

The initial test-fixture field-inventory failure was
corrected without modifying the execution implementation.

No historical backtest or economic evaluation performed.
No economic acceptance established.

### 2026-12-19 - O5-F synthetic acceptance

Objective: persistent evidence and supplied-anchor verification.

Results:
- Tests: 17/17 PASS.
- Runtime: 31.38 seconds.
- Failures: zero.
- Warnings: one non-blocking dependency warning.
- Selected protected files: 10/10 unchanged.

Verified persistent signal replay, deterministic results,
missing-session preservation, stale and missing anchor
rejection, artifact mutation detection, chain truncation
detection and deterministic replay-forgery detection.

Verified execution-report persistence, reproducibility,
overwrite prevention, report mutation detection,
required report anchors and closed authorization gates.

All tests used isolated temporary synthetic storage.

No historical backtest, economic evaluation, model
training, operational collection or trading performed.

Trusted external anchoring remains unestablished.

### 2026-12-19 - O5-G synthetic acceptance

Objective: comparable synthetic benchmark integration.

Results:
- Tests: 18/18 PASS.
- Runtime: 73.12 seconds.
- Failures: zero.
- Warnings: one non-blocking dependency warning.
- Selected protected files: 11/11 unchanged.

Verified all six portfolios, common universe, aligned
evaluation windows, market reference costs, cash
accounting, portfolio capital limits, snapshot random
seed, deterministic results and excess-return calculations.

Verified anchored strategy prices, missing-data safeguards,
corporate-action consistency, original evidence preservation
and closed authorization gates.

Synthetic market references use modeled transaction costs,
whole-share buy-and-hold and zero-interest cash.

The complete common-bar panel is a conservative fixture
requirement. Final economic and benchmark policies
remain subject to configuration approval.

No empirical profitability claims established.
No historical backtest or operational execution performed.

### 2026-12-19 - O5-H synthetic engineering acceptance

Parent Git checkpoint: dd7dd2f.

Objective:
Integrate reproducible statistical uncertainty and economic
assessment with the accepted O5-G benchmark infrastructure.

Statistical configuration:
- Moving-block bootstrap, non-circular percentile method.
- Confidence level: 95%.
- Primary block: 10 sessions.
- Sensitivity blocks: 5 and 20 sessions.
- Replications: 10,000.
- Seed: 42.
- Paired daily benchmark excess returns.

Acceptance:
- Tests collected: 27.
- Tests passed: 27.
- Tests failed: 0.
- Runtime: 36.26 seconds.
- Warnings: one non-blocking dependency deprecation warning.
- Selected protected files: 14/14 unchanged.

Verified reproducibility, paired confidence intervals,
insufficient-sample handling, return alignment, planned
coverage, fingerprint integrity and closed authorization gates.

Limitations:
Provisional minimum sample rule; multiple-comparison treatment
and final statistical policy not frozen. Existing synthetic
trade accounting contract retained.

No empirical profitability evaluation was performed.
No operational authorization was granted.

### 2026-12-19 - O5-I synthetic dashboard acceptance

Parent Git checkpoint: 1a7c83e.

Objective:
Integrate accepted synthetic benchmark, economic and
statistical results into a read-only research dashboard.

Acceptance:
- Tests collected: 25.
- Tests passed: 25.
- Failures: zero.
- Runtime: 98.45 seconds.
- Warnings: one non-blocking dependency deprecation warning.
- Selected protected files: 17/17 unchanged.

Verified:
- Six-portfolio equity and drawdown reconciliation.
- Initial-capital baseline preservation.
- Benchmark and transaction-cost presentation.
- Available and unavailable confidence interval rendering.
- Observation coverage and economic threshold presentation.
- Fingerprint verification and mutation rejection.
- HTML escaping and offline content security.
- Deterministic rendering and input preservation.
- Closed authorization gates.

Local synthetic dashboard preview opened and was viewed
by the user. Detailed screenshot inspection was not performed.

Synthetic engineering acceptance only.
No empirical profitability claim or operational authorization.

### 2026-12-19 - O5-J consolidated integration acceptance

Tested Git checkpoint: 06a0984.

Objective:
Verify the complete set of accepted O5 engineering
modules and their synthetic integration boundaries.

Segment acceptance totals:
- O5-A: 24/24.
- O5-B: 21/21.
- O5-C: 37/37.
- O5-D: 41/41.
- O5-E: 21/21.
- O5-F: 17/17.
- O5-G: 18/18.
- O5-H: 27/27.
- O5-I: 25/25.

Consolidated result:
- Tests collected: 231.
- Tests passed: 231.
- Failures: zero.
- Errors: zero.
- Skipped: zero.
- Runtime: 282.94 seconds.
- Warnings: one non-blocking dependency deprecation warning.
- Selected protected files: 30/30 unchanged.
- Detected Python network attempts: zero.
- Repository working tree unchanged during testing.

Permanent acceptance record:
docs/O5_INTEGRATION_ACCEPTANCE.json

The record preserves the test inventory, source JUnit XML
SHA256 and a canonical evidence fingerprint. It is not an
independently trusted external evidence anchor.

Conclusion:
O5 operational research integration has passed synthetic
engineering acceptance. This does not establish empirical
profitability, real-data readiness or operational authorization.

At this checkpoint — Next phase: O6 - Research Configuration Freeze.

</details>

<details>
<summary>O6 approvals, original evaluation calendar and freeze</summary>

> Historical record from `b13b863`, lines 5335–5647. Instructions, permissions and counts apply only to this checkpoint.

### 2026-12-19 - O6-A configuration acceptance

Parent Git checkpoint: 537b562.

Objective:
Reconcile existing research implementation with approved
strategy and portfolio policies.

Explicit user approvals:
- NYSE and Nasdaq listed common-stock research universe.
- Existing allocation, entry ordering, stop/target reference
  and tenth-session time-exit conventions.

Accepted approved values differ from synthetic fixtures:
- Holding period: 10 rather than 5 sessions.
- Target: 10% rather than 8%.
- Planned risk per trade: 1% rather than 2%.
- Aggregate planned risk: 5% rather than 6%.

Acceptance: 15/15 checks passed.
Selected protected files: 13/13 unchanged.

Verified explicit configuration constructors, capital
protection parameters and isolated synthetic exit boundaries.

Cost constructor compatibility used existing O3 base
assumptions only. O6-C cost configuration remains pending.

No portfolio simulation or empirical economic assessment
performed. No operational authorization granted.

### 2026-12-19 - O6-B economic configuration acceptance

Parent Git checkpoint: eed1a07.

Objective:
Establish previously approved economic acceptance
thresholds using existing O5-H infrastructure.

Reconciled synthetic fixture differences:
- Minimum net return: fixture 1%, approved strictly above zero.
- Dollar profit factor: fixture 1.10, approved at least 1.20.
- Largest winning trade concentration: fixture 40%,
  approved maximum 30%.

Acceptance: 25/25 synthetic configuration checks passed.
Selected protected files: 13/13 unchanged.

Verified:
- Approved policy and implementation alignment.
- All numerical boundary conditions.
- Rejection of individual threshold violations.
- Unavailable-metric handling.
- Strict-positive return and excess-return semantics.
- Deterministic assessment.
- Preserved approved bootstrap parameters.
- Closed authorization gates.

Configuration fingerprint:
5f9c70855a46596671ddcd5ed074b4f866f3bc0d9a81539169bef7b821405893

Multiple-comparison treatment, final missing-data semantics
and insufficient-sample decision rules remain pending
before O6-E formal experiment approval.

No empirical economic evaluation performed.
No economic or operational acceptance authorized.

### O6-C - Cost and benchmark configuration

Date: 2026-12-19.

Parent checkpoint: 7a66cb7.

Objective:
Reconcile previously approved research cost policies and
implement approved benchmark comparison requirements.

Configuration acceptance: 23/23 PASS.
Implementation acceptance: 31/31 PASS.
Combined acceptance: 54/54 PASS.
Implementation runtime: 9.52 seconds.
Failures: zero.
Warnings: one non-blocking dependency warning.
Selected protected files: 15/15 unchanged.

Primary slippage assumption: 10 basis points per side.
Sensitivity scenarios: 5, 10, 25 and 50 basis points.
Primary random benchmark seed: 42.
Supplementary ensemble: seeds 42 through 61 per scenario.

User approval was explicitly provided.

Configuration fingerprint:
ca3dadc7d4c9bcb100e616882fcab5e87809b722da6ee346441d9b0505554b3d

No actual market observations, profitability evaluation,
training, operational execution or trading were performed.

Regulatory fee schedule and empirical calibration remain
unresolved. Final evaluation boundaries and actual approved
portfolio configuration integration remain outstanding.

### O6-D - Fixed evaluation calendar acceptance

Date: 2026-12-19.

Parent checkpoint: 0257b6f.

Objective:
Establish a reproducible prospective research calendar
and reconcile final-session execution behavior.

Approved schedule, subject to operational readiness:

Warmup begins: 2026-10-21.
Warmup ends: 2026-12-31.
Evaluation begins: 2027-01-04.
Interim review: 2027-03-31.
Final evaluation: 2027-06-25.

Scheduled sessions: 120.
Minimum interim capture: 57/60.
Minimum final capture: 114/120.
Post-evaluation tail sessions: zero.

Synthetic acceptance: 32/32 PASS.
Runtime: 2.71 seconds.

Regression acceptance: 102/102 PASS.
Additional regression subtests: 20 PASS.
Runtime: 40.58 seconds.

Selected protected files: 19/19 unchanged.
Non-blocking dependency warning observed.

Calendar fingerprint:
4a007aec8c7a0f7e5a1fd207088a9916304a5e7e620afb36087c31d434049e4f

Approved configuration record fingerprint:
e10a8c9dc044545f766475ac59bffe137a383c64b0a8d9cfa0e5ad2d5f196cb0

Explicit conditional user approval recorded.

No actual observations were collected.
No historical backtesting or operational execution occurred.
The observation clock remains stopped.
Economic acceptance remains unestablished.

### O6-E - Configuration binding and fixed-window integration

Date: 2026-12-19.

Parent checkpoint: 0701703.

Configuration binding acceptance:
24/24 PASS in 11.72 seconds.

Initial bound execution acceptance identified a calendar
lookback boundary defect when the requested start date
fell on a non-exchange session.

Both affected signal-generation interfaces were corrected.

Calendar boundary regression: 4/4 PASS.
Affected component regression: 177/177 PASS.
Additional regression subtests: 11 PASS.
Affected component runtime: 36.48 seconds.

Final bound execution acceptance: 16/16 PASS.
Runtime: 1729.51 seconds.

The complete synthetic integration verified:
- 120 scheduled and captured sessions.
- Two fabricated common securities.
- Six primary portfolio types.
- Four transaction-cost scenarios.
- Twenty random seeds per scenario.
- Fixed final execution boundary.
- No post-evaluation execution sessions.
- No remaining open positions.

Configuration binding fingerprint:
02d67633f63e0b93db604e26792444be7adf845f6fa6e1239a0d8ca1169a458f

Accepted synthetic execution result fingerprint:
e948e73d25b1ba2afb1da34b6510acebeaff61408ac891cf6dd455040bea7386

Acceptance results are recorded from the local test output.
They have no independent timestamp or external attestation.

The approximately 29-minute integration runtime was
observed on the local research environment. Operational
performance readiness has not been established.

The observation clock remains stopped.
No market data, model training or trading was performed.

### O6-E - Bound economic assessment acceptance

Date: 2026-12-19.
Parent Git checkpoint: e6bc6bf.

Scope: Synthetic engineering acceptance only.

Targeted tests: 30/30 PASS.
Runtime: 24.06 seconds.
Failures: zero.
Warnings: one non-blocking dependency warning.
Protected files: 31/31 unchanged.

Fixed evaluation sessions: 120.
Cost scenarios: 5, 10, 25 and 50 bps per side.
Random seeds: 20 per scenario.
Bootstrap replications: 10000.

Primary statistical decision:
SYNTHETIC_DECISION_RULES_MET.

Reported synthetic assessment fingerprint:
af1791b4034c069e4e6d60c65d8439987695298a95db8b65325aab85df3c8c4c

Targeted integration exercised the actual bound execution
producer using synthetic replay and benchmark preparation inputs.
The previously accepted persistent capture replay was not repeated.

No empirical profitability claim.
No operational economic acceptance.
No configuration freeze or operational authorization.

### 2026-12-19 ? O6-E Fidelity execution-cost implementation

Status: Synthetic implementation and targeted test execution accepted.

- Parent checkpoint: 272366e.
- Execution-cost reference: provisional Fidelity.
- Standard commission: USD 0.
- Sell-side assessment: USD 0.03 per USD 1,000 of executed
  sell notional, rounded upward to the nearest cent per sell order.
- No separate SEC or FINRA fee double-counting.
- Primary slippage: 10 bps per side.
- Sensitivity scenarios: 5, 10, 25 and 50 bps per side.
- Assessment applied to sale proceeds, net trade profit,
  capital protection, strategy portfolios and SPY/QQQ references.
- Purchases and cash benchmarks incur no assessment.
- Existing zero-fee execution path and pinned records preserved.
- Targeted synthetic pytest execution returned exit code 0.
- Expected test inventory: 50; exact summary count was not
  available in the supplied console excerpt.
- Protected exported baseline: 15/15 unchanged.
- New implementation integrity: 9/9 verified.
- Fee configuration fingerprint:
  afc8c36b7c8c56ecfe035b3d638cd6fd28cb1e02129f9179d30f45493afad76d

Limitations and remaining gates:

- Provisional cost assumptions are not empirical execution evidence.
- Empirical execution-cost calibration remains mandatory.
- Independent external evidence trust remains unestablished.
- Economic acceptance remains unestablished.
- Formal research configuration freeze remains pending.
- Approved conditional evaluation calendar remains
  January 4 through June 25, 2027, with 120 scheduled sessions.
- Observation clock has NOT STARTED.
- No operational collection, historical backtesting, model training,
  model promotion, paper trading or live trading authorized.
- GitHub push and USB backup remain deferred.

At this checkpoint — Next action: Review the remaining O6 configuration-freeze
requirements against the permanent development plan.

### 2026-12-19 - Phase O6 completion

O6-A through O6-E: COMPLETE.

Research configuration formally frozen for the approved
conditional experimental design.

Completion gate: documented, fingerprinted, synthetically
reproducible and explicitly approved.

Approved configuration fingerprint:
86269fa742e4e6a5855ba30fdef7bcbc5a30e4c3cdba2e43b54bbd1e2bbde2c6

Freeze record: docs/O6_RESEARCH_CONFIGURATION_FREEZE.json.

Holding-period exit: tenth-session close if no prior stop
or target exit.

Conditional evaluation calendar:
January 4 through June 25, 2027; 120 scheduled sessions.

O7 prospective economic validation is the next documented phase.
Operational execution remains blocked pending readiness.

Provider licensing, independent external evidence trust,
actual regulatory costs, empirical execution-cost calibration,
actual development-history verification and operational data
contract verification remain unresolved.

Economic acceptance: NOT ESTABLISHED.
Observation clock: NOT STARTED.
Market-data budget: USD 0.
Operational authorization: NONE.
Training, promotion, paper trading and live trading: NOT AUTHORIZED.

GitHub push and USB backup remain deferred.

</details>

<details>
<summary>O7 evidence, quarantine, monitoring and assessment</summary>

> Historical record from `b13b863`, lines 5648–6168. Instructions, permissions and counts apply only to this checkpoint.

### 2026-12-19 - O7-A timestamp evidence integration

Status: OFFLINE SYNTHETIC INTEGRATION ACCEPTED.

- FreeTSA provisional RFC3161 qualification completed.
- Qualification checkpoint: c2df728.
- Offline verification adapter checkpoint: ccda8b1.
- Offline adapter acceptance: 10/10 PASS.
- Timestamp binding acceptance: 12/12 PASS.
- Combined targeted acceptance: 22/22 PASS.
- Latest Windows acceptance runtime: 3.79 seconds.
- One non-blocking anyio deprecation warning.
- SQLite capture-store integrity verification reused.
- Altered artifacts and stale chain heads rejected.
- Unrelated external timestamp proof rejected.
- Matching synthetic proof verified using a local test signer.

The real FreeTSA qualification proof covers synthetic random
bytes only. Independent timestamping of actual session evidence
and operational trust acceptance remain pending.

Existing O6 frozen research configuration remains protected.

O7-A prospective observation launch remains blocked.
Operational data-contract readiness verification is next.

No market-data acquisition, operational execution, model
training, promotion, paper trading or live trading authorized.

Observation clock: NOT STARTED.
GitHub push and USB backup remain deferred.

### 2026-12-19 - O7-A synthetic preflight capture integration

Status: COMPLETE - OFFLINE SYNTHETIC ENGINEERING

Implemented:
- Data contract validation before evidence capture.
- Atomic SQLite storage of source bytes, signal requests,
  signal results and preflight reports.
- Deterministic replay against supplied evidence anchors.
- Rejection of altered artifacts and inconsistent reports.
- Rejection of stale or missing chain-head fingerprints.
- Explicit missing-session handling.
- Dedicated synthetic O7 capture path.
- Existing O5 capture behavior preserved.

Acceptance:
- Timestamp verification: 10/10 PASS.
- Timestamp evidence binding: 12/12 PASS.
- Data contract preflight: 15/15 PASS.
- Preflight capture and replay: 13/13 PASS.
- Combined targeted acceptance: 50/50 PASS.

Implementation:
- app/research_preflight_capture.py
- tests/test_research_preflight_capture.py

Limitations:
- Source authenticity remains unverified.
- Adjustment provenance remains unverified.
- Independent operational timestamp trust remains unestablished.
- Provider licensing restrictions remain active.
- Empirical execution-cost calibration remains pending.

O6 frozen configuration preserved.
Operational authorization remains closed.
Economic acceptance remains unestablished.
Observation clock has not started.

At this checkpoint — Next: Reconcile remaining O7-A operational readiness
requirements against permanent project documentation.

### 2026-12-19 - O7-A synthetic source-field binding

Status: COMPLETE - OFFLINE SYNTHETIC ENGINEERING

Parent checkpoint: 3e92fcf.

Implemented:
- Canonical synthetic source-document verification.
- Security identity and classification field matching.
- Dated sector evidence checks.
- Raw and adjusted price field matching.
- Volume and observation-date verification.
- Declared source attribution and receipt chronology.
- Duplicate record and inconsistent field rejection.
- Deterministic source verification during evidence replay.

Implementation:
- app/research_source_binding.py
- tests/test_research_source_binding.py

Windows acceptance:
- Source-field binding: 13/13 PASS.
- Runtime: 13.37 seconds.
- Combined O7-A targeted acceptance: 63/63 PASS.
- Existing acceptance tests repeated: NONE.

Remaining requirements:
- Cross-session security identity continuity.
- Point-in-time adjustment-factor provenance.
- Actual contemporaneous universe and sector evidence.
- Corporate-action completeness and publication timing.
- Provider usage and retention permissions.
- Independent operational evidence timing and trust.
- Empirical execution-cost calibration.

Synthetic source matching does not establish actual
provider authenticity or operational data correctness.

O6 frozen configuration preserved.
Operational authorization remains closed.
Economic acceptance remains unestablished.
Observation clock has not started.

At this checkpoint — Next: O7-A cross-session security identity continuity
and preservation of historical security identities.

### 2026-12-19 - O7-A security identity continuity

Status: COMPLETE - OFFLINE SYNTHETIC ENGINEERING

Parent checkpoint: cc27c08.

Implemented:
- Cross-session canonical security identity tracking.
- Observed ticker change detection.
- Controlled ticker reuse after documented release.
- Delisting and historical identity preservation.
- Rejection of contradictory listing intervals.
- Protection against unauthorized identity reassignment.
- Identity preservation across roster omissions and gaps.
- Deterministic identity replay and fingerprinting.
- Rejected append leaves the synthetic store unchanged.

Implementation:
- app/research_identity_continuity.py
- tests/test_research_identity_continuity.py

Windows acceptance:
- Identity continuity: 17/17 PASS.
- Additional subtests: 5/5 PASS.
- Runtime: 12.08 seconds.
- Combined O7-A targeted acceptance: 80/80 PASS.
- Existing acceptance tests repeated: NONE.

Limitations:
- Actual provider identity verification remains pending.
- Observed ticker changes do not certify effective dates.
- Operational universe completeness remains unverified.
- Provider licensing restrictions remain active.
- Independent operational evidence trust remains pending.

O6 frozen configuration preserved.
Economic acceptance remains unestablished.
Operational authorization remains closed.
Observation clock has not started.

At this checkpoint — Next: O7-A point-in-time adjustment-factor provenance.
Preserve raw execution prices and prevent future
corporate-action information from entering past signals.

### O7-A ADJUSTMENT PROVENANCE ACCEPTANCE 2026-12-19

Status: SYNTHETIC IMPLEMENTATION AND TARGETED ACCEPTANCE COMPLETE.

Implemented:
- app/research_adjustment_provenance.py
- app/research_adjustment_capture.py
- tests/test_research_adjustment_provenance.py
- tests/test_research_adjustment_capture.py

Accepted controls:
- Point-in-time backward adjustment reconstruction.
- Forward and reverse split factors.
- Cash dividend adjustment factors.
- Future-effective action exclusion.
- Late action and coverage rejection.
- Raw execution price preservation.
- Canonical synthetic adjustment evidence.
- Corporate-action evidence fingerprint binding.
- Exchange-session and receipt chronology checks.
- Atomic adjustment-aware synthetic capture.
- Deterministic anchored replay.
- Multi-session append and identity continuity.
- Atomic rejection of invalid subsequent evidence.
- Fixture-only authorization safeguards.

Acceptance:
- Previous O7-A controls: 80/80 PASS.
- Adjustment reconstruction: 28/28 PASS.
- Adjustment capture and replay: 25/25 PASS.
- Multi-session integration: 3/3 PASS.
- New adjustment tests: 56/56 PASS.
- Combined O7-A acceptance: 136/136 PASS.
- Previously accepted tests repeated: NONE.
- AnyIO pytest deprecation warning: non-blocking.

Scope and limitations:
- Synthetic fixture acceptance only.
- Dedicated adjustment-aware capture path.
- Existing legacy capture interfaces remain unchanged.
- Actual provider authenticity remains unverified.
- Actual corporate-action completeness remains unverified.
- Cross-session corporate-action revision consistency
  has not been independently established.
- Historical ticker-to-action mapping remains restricted.
- Independent timestamp and anchor trust remain unresolved.
- Operational adjustment provenance is not certified.
- Economic acceptance remains unestablished.

Protected state:
- Frozen O6 configuration unchanged.
- Champion models unchanged.
- Production datasets unchanged.
- No network requests.
- No model training or promotion.
- No operational collection authorization.
- No execution authorization.
- Observation clock NOT STARTED.

At this checkpoint — Next:
Advance to the next unresolved O7-A operational data
contract requirement identified in the authoritative
O7 data contract review and segmented development plan.

Do not reopen accepted synthetic adjustment tests without
material evidence of a defect or a changed requirement.

### AUTONOMOUS-SAFETY-GOVERNANCE-2026-12-19

Activity: Safety requirements and roadmap integration.

Evidence:
- Repository filename inventory reviewed.
- Existing module imports and declarations inspected using AST.
- Existing roadmap phase headings reviewed.
- Potential reuse candidates identified.
- Permanent authority restrictions documented.
- Safety requirements assigned to existing operational phases.

Result: Documentation and planning integration only.

No application modules executed or modified.
No engineering acceptance tests repeated.
No operational safety mechanism newly certified.
No model training or promotion performed.
No network requests or trading authorization.
No frozen research configuration changes.

Remaining work: Targeted implementation and independent acceptance
at the applicable existing operational milestones.

### SAFETY-A-ACCEPTANCE-2026-12-19

Status: Synthetic execution safety implementation accepted.

Extended existing SyntheticCapitalController and its existing
acceptance suite. No new application modules were created.

Accepted capabilities:
- One-way emergency halt within the controller instance.
- Blocking new BUY submissions and pending BUY fills.
- Continued cancellation and controlled position exits.
- Configurable hard dollar-exposure ceiling.
- Protection against unexpected capital policy changes.
- Fail-closed behavior for missing safety state.
- Safety status included in controller snapshots.
- Compatibility with independent financial reconciliation.

Acceptance:
- Capital controller suite: 46/46 PASS.
- Reconciliation compatibility suite: 76/76 PASS.
- New distinct safety tests: 11.
- Inherited capital tests are not additional unique tests.
- Git diff validation: PASS.

Accepted working-copy SHA-256 fingerprints:
- app/research_paper_capital.py: ad7da706ad04b3246e004d97354bdcfc3689a3f57dd4bb2ee8b52cd38426f389
- tests/test_research_paper_capital.py: c7468c4d913da4dfc2ab5cce4ab213d8e5a8626f937a9f4b95fb66cb5778fefa

Limitations:
- Synthetic single-process implementation only.
- Hard dollar ceiling must be explicitly configured.
- No authenticated administrative authority.
- Shutdown persistence across process restarts remains pending.
- Operating-system isolation remains pending.
- Operational broker enforcement remains unverified.

No operational safety certification is granted.

At this checkpoint — Next: Safety B - Existing model lifecycle protections,
including drift monitoring, promotion authorization and rollback.

O7-A remains paused. Frozen configuration and champion protected.
Observation clock NOT STARTED.

### SAFETY-B-ACCEPTANCE-2026-12-19

Status: Synthetic model lifecycle safety accepted.

Extended existing model loader and retraining policy.
No new application modules or feedback systems.

Accepted controls:
- Checkpoint-bound model identity and artifact verification.
- Rejection of versioned champion artifact mismatches.
- Status CSV cannot independently select another model.
- Verified bytes passed to existing model loading interface.
- Synthetic selection of a preapproved healthy rollback model.
- Rejection of retired, corrupted or unhealthy models.
- Suspension when monitoring evidence is insufficient or stale.
- Existing training and promotion restrictions preserved.

Acceptance:
- Existing retraining policy: 28/28 PASS.
- New lifecycle safety: 11/11 PASS.
- New loader safety: 5/5 PASS.
- Combined targeted acceptance: 44/44 PASS.
- Additional subtests: 5/5 PASS.
- New distinct Safety B tests: 16.
- Combined new Safety A and B tests: 27.
- Runtime: 1.09 seconds.
- Loader tests used mocked deserialization.

Accepted working-copy SHA-256 fingerprints:
- app/model_loader.py: cd0a5d5dceb83b780deec3878a7ec1758b6ea8adca28a9ea41586fd16523e154
- app/research_model_retraining_policy.py: 261aafffbef8301dd91c498a83777f3859cd686db403be60a6b824256eeee8fb
- tests/test_research_governance_workflow.py: 2eebc50dfd36949b538af55457457fa5540647cca96ba5c62f551b63263fa206
- tests/test_research_model_retraining_policy.py: 486c861fce3990a8ac9d4c0b86d60560d4a6edeb5c3041621910045402c87b57

Limitations:
- Actual champion file equality not tested against production data.
- No production model was deserialized during acceptance.
- No actual model rollback or champion replacement.
- Lifecycle anchors do not authenticate administrative authority.
- Operational security and independent safety enforcement pending.

At this checkpoint — Next: Safety C.
O7-A remains paused.
Observation clock NOT STARTED.

### Safety C/D - final synthetic safety integration

Targeted acceptance: 86/86 tests passed (58 controller and 28 reconciliation).
New tests: 11. Existing controller and reconciliation acceptance repeated only
because shared state transition and snapshot behavior changed.
Covered anchored journal creation, durable halt, stale head, conflicting writer,
tampering, missing store, policy binding, cancellation and exit, failed halt
persistence, lifecycle suspension, invalid lifecycle evidence and rollback review.
Synthetic fixture only; no actual model rollback or trading.

### O7-A dated universe and sector provenance [O7-A DATED SOURCE BINDING 2026-12-19]

18 new synthetic tests passed, including strict capture/replay and atomic
rejection. 28 previously accepted adjustment capture tests passed as targeted
regression for the changed shared capture path. Distinct O7-A acceptance grows
from 136 to 154. No production, provider, economic or model evaluation performed.

### O7-A FF12 reference mapping [O7-A APPROVED FF12 MAPPING 2026-12-19]

Owner approved the classification policy. Official reference definition verified
against reviewed mapping fingerprint, frozen configuration verified, 11 new
targeted mapping and source normalization tests passed. No prior suites repeated.
Distinct O7-A acceptance: 165/165. No prospective session or economic evaluation.

### O7-A source availability and reconciliation [2026-12-19 CHECKPOINT]

Limited actual read-only probe: 7/7 requests, three providers available,
6564 of 7053 directory NYSE/NASDAQ candidate pairs matched (93.1 percent),
489 unresolved and FF12 samples 3/3. No retained source content or
prospective observations. Actual-format reconciliation: 14/14 new
targeted tests passed; 179 distinct O7-A tests accumulated. No previous
accepted suite repeated; frozen configuration verified.

Pre-existing scanner metadata string parsing changes were preserved in a separate scoped commit before reconciliation.

### 2026-12-19 - O7-A qualified external timestamp chain binding

Fresh FreeTSA request on synthetic chain: certificate/CRL, nonce, digest, exact signer, request-window sanity, wrong-digest rejection, nonce substitution rejection and deterministic replay all passed. Signed UTC: 2026-12-20T00:36:06.882000+00:00. Original diagnostic archive SHA-256: b6f8456ccaeb80ac2bb6559df2f39a31136a33ffbfecb4d9b576907f7d2d7aff. Offline acceptance: 9 new tests and 1 changed-path compatibility regression passed. Distinct O7-A targeted acceptance: 188/188 PASS. No additional external requests. No economic observations were created.

### 2026-12-19 - O7-A original-byte acquisition ingress

Actual-format synthetic acquisition ingress acceptance: 10/10 new tests passed; distinct O7-A acceptance 198/198 PASS. Tests cover roster preservation, complete raw receipts and replay, missing observations, all-category action handling, request/page mismatches, chronology, duplicate JSON, tampering, rolling global request budget and closed authorization gates. No previously accepted suites repeated; no network requests, actual observations, production changes, training or trading.

### O7-A bounded real-data rehearsal - 2026-12-19
Bounded real-data diagnostic completed with partial coverage.

Market batches: 134/134 validated.
Stock histories: 6449/6564 validated.
Benchmark histories: 2/2 validated.
Independent diagnostic timestamp: VERIFIED.
SEC transfer cap reached.

See docs/O7_DATA_CONTRACT_REVIEW.md for evidence.
Operational readiness remains pending.
Observation clock remains stopped.

### 2026-12-19 - O7-A bounded SEC compression ingress

Measured SEC probe (3 issuers): 71,288 wire bytes / 516,804 decoded bytes, 86.21% reduction; no bulk archive downloaded. Offline compressed-evidence acceptance 7/7 PASS; distinct O7-A 205/205. Prior suites not repeated. Existing O6 fingerprints verified; no further network, collection, strategy execution or training.

### O7-A Quarantine Engineering Acceptance - 296/296

Offline synthetic quarantine engineering accepted.

- Cumulative targeted acceptance: 296/296 PASS.
- Versioned configuration amendment verified.
- Original frozen configuration preserved.
- Transactional quarantine capture and deterministic replay accepted.
- Legacy capture-workflow evaluation rejection accepted.
- Direct prospective evaluation quarantine rejection accepted.
- Quarantined evidence is not an economically valid observation.
- Independent identity and corporate-action completeness remain blocked.
- Operational authorization: NO.
- Observation clock: NOT STARTED.

Permanent acceptance record:
docs/O7_A_QUARANTINE_ACCEPTANCE.md

Offline quarantine engineering acceptance complete. Operational readiness remains blocked.

### O7-B Offline Monitoring Acceptance - 318/318

O7-B offline collection monitoring engineering accepted.

- Targeted acceptance: 22/22 PASS.
- Cumulative O7 acceptance: 318/318 PASS.
- Read-only quarantine-aware monitoring implemented.
- Recording, capture and economic coverage separated.
- Synthetic evidence contributes zero valid economic sessions.
- Existing capture and replay infrastructure reused.
- Frozen O6 and O7-A configurations preserved.
- Operational authorization remains closed.
- Observation clock remains NOT STARTED.

Detailed acceptance:
docs/O7_B_COLLECTION_MONITORING_ACCEPTANCE.md

O7-A operational launch and O7-B actual collection
monitoring remain deferred.

At this checkpoint — Next: O7-C offline interim assessment preparation,
without claiming actual observation completion.

Experiment scope: synthetic engineering acceptance.
No historical or prospective economic experiment executed.

### O7-C offline interim quality review

Parent fdd1d50. Targeted synthetic acceptance 15/15 PASS. Cumulative O7 engineering 333/333.
research_interim_review.review_interim uses O7-B replay at 2027-03-31, session 60.
The 57-capture count is descriptive. Missing reasons, unrecorded dates and the
longest gap are reported separately. Synthetic captures confer no economic credit.
Use a fixture store ending by the cutoff. Later evidence is rejected.
Portfolio drawdown, costs and comparisons remain unavailable pending verified
interim valuations. O7-C operational review remains pending. No early stopping,
optimization, extension, collection or execution authorized. Observation clock stopped.

### O7-D offline extended coverage review

Parent 4546428. Targeted synthetic acceptance 12/12 PASS. Cumulative O7 engineering 345/345.
research_extended_review.review_extended uses O7-B replay through 2027-06-25.
O7-C session accounting summarizes the first 60 and full 120 sessions.
For complete inventories, O6 capture_coverage checks both raw thresholds
(57 and 114). Unrecorded dates leave the joint result undetermined.
The prefix describes this store and does not prove a contemporaneous interim review.
Synthetic and quarantined records confer zero economic credit. No actual O7-D
observation, portfolio assessment, operational collection, extension or execution
is authorized by this check. The observation clock remains stopped.

### O7-E offline economic evidence review

Parent 4f41d86. Targeted synthetic acceptance 18/18 PASS. Cumulative O7 engineering 363/363.
research_economic_evidence.assess_reconciled is an optional fixture-only entry
point for previously generated results. Native O5-D replay must match the
execution manifest, captured dates and missing reasons. Reuses O7-D counting
logic, not an O7-B monitor fingerprint or an independently signed O7-D report.
The amendment is checked at review time. Prior application is not certified.
Both existing assessors remain unchanged. Tests include isolated comparisons,
real partial and quarantine store rejections and simulated dispatch to both
assessors. A complete real-store positive integration is still unverified.
No collection, strategy execution, training, trading or economic acceptance.
Observation clock stopped.

### O7-F synthetic statistical integration review

Parent 607f144. Targeted synthetic acceptance 2/2 PASS. Cumulative O7 engineering 365/365.
tests/test_research_statistical_path.py checks the base and provisional Fidelity
paths against one temporary SQLite O5-D fixture with 120 scheduled sessions,
114 synthetic captures and six declared gaps. Native capture, benchmark preparation,
execution, replay and O7-E assessment are exercised without test doubles.
The tests compare paired confidence limits to a block-sum calculation for all
four cost scenarios and block sizes 5, 10 and 20. No production code changed.
O7-E positive integration is covered for this fixture only. This does not
certify capture-time quarantine, market data, actual costs or profitability.
No operational observation, collection, training or trading authorized.
Observation clock stopped. O7-G decision rules remain subject to review.

### O7-G Offline Decision Reconciliation

Offline decision-policy reconciliation completed at parent
checkpoint 1094a59.

All 23 runtime decision-policy fields matched the approved policy.
Three approved record fingerprints were verified.
Cumulative O7 engineering acceptance remains 365/365.
No previous acceptance suites were repeated.

The existing decision implementation was preserved.
See docs/O7_G_DECISION_RECONCILIATION.md.

Prospective economic acceptance remains outstanding.
The observation clock has not started.
Independent assessment remains required.
All operational restrictions remain in force.

</details>

<details>
<summary>O8 provenance, dataset and statistical policy versions</summary>

> Historical record from `b13b863`, lines 6169–6476. Instructions, permissions and counts apply only to this checkpoint.

### O8-A Champion Provenance Reconciliation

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

### O8-B synthetic label reconciliation

Parent dc224df. Targeted synthetic checks 31/31 passed. O8-B remains open.
The two historical builders require both fifth-close return above 3 percent
and minimum next-five closing return above -5 percent. The latter compares
to the starting close. It is not an intraday or peak-to-trough drawdown.
The candidate builder can classify 100 to 103 as positive due to floating
point rounding. An exact decimal comparison flags this discrepancy.

Temporary candidate fixtures reproduced a shifted endpoint after a missing
feature date, exclusion at +100 percent, a 20-row future dependency and a
30-clean-row per-symbol minimum that depends on later history. The impact
on the champion's original training population remains unknown.

app/research_label_reconciliation.py compares an explicit pre-filter
inventory to candidate rows and independent price and feature close series.
It checks five subsequent supplied sessions, duplicates, split boundaries
and label agreement. A missing candidate has no assumed exclusion reason.
The fixture calendar is caller supplied and has no exchange certification.
No historical rules changed. No production integration or dataset approval.

Next inspect app/features.py and app/feature_engineering.py for point-in-time
availability and Momentum_Acceleration consistency. The November report
flagged a formula difference. Current definitions still require verification.
Universe provenance, independent calendars, historical label isolation and
selection bias remain unresolved. Preserve reserved October and model_v33.
Training, evaluation, trading and operational collection remain unauthorized.

### O8-B feature consistency audit

Parent d4ece78. All 17 new offline characterization tests passed.
O8-B targeted checks to date total 48 including 31 prior label checks.

Both current feature functions calculate Return_5D minus Return_20D.
The archived step386 backup in the reviewed export divides Return_20D
by four. The November report remains a historical observation.
The 20 builder values agree at scanner precision at four synthetic
cutoffs. Historical prefixes remained stable at three cutoffs after
appending or perturbing later bars. Scanner output rounds continuous
features, which can change inputs relative to full precision.

The initial scanner results row takes Volume and RVOL from the snapshot
and 18 other model inputs from history-derived features. A synthetic
snapshot demonstrates that these two values can diverge. Volume field
timestamps, subsequent ranking transformations and actual inference
inputs have not been independently reconciled. This does not establish
future-data leakage or its impact on predictions.

The as-of helper accepts an interior date gap when the row minimum is
met. Zero rolling volume and flat ranges can produce undefined ratios.
A passing characterization test documents behavior, including limitations.
The fixtures use weekdays and do not certify exchange session completeness.
Only extracted computation bodies are evaluated. Breakout, ranking,
models, external providers and historical datasets are outside this test.

O8-B remains open for input provenance, missing-value handling,
universe eligibility and historical isolation. No feature formula changes,
dataset approval, model fitting, deployment or operational authorization.

### O8-B offline input eligibility

Parent 44149a9. New synthetic checks 32/32 passed. O8 cumulative 80/80.
The offline review compares pre-ranking and post-ranking model inputs by
symbol, projects the predictor's ordered 20 fields and rejects nonfinite
values, duplicate keys and unmatched inventories. It verifies the supplied
daily close, volume, average and RVOL against a synthetic bar sequence.
The mean includes the latest completed bar and 19 earlier bars. The
scanner uses raw snapshot RVOL and rounded history-derived mean volume.
The audit requires quote <= collection <= decision, a stricter diagnostic
than the existing five-minute clock tolerance. Production rules are unchanged.

The fixtures exercise isolated Yahoo daily arithmetic, provenance validation,
relative strength and ranking using local substitutes for market data.
With synthetic SPY and with the empty-response fallback, the 20 inputs
remained unchanged. The fallback can still affect rank and selection.
This review does not certify benchmark timing or actual source availability.

Use review_inputs in app/research_input_eligibility.py only on fixtures.
Supply matching pre/post scanner frames, per-symbol histories with Symbol,
ISO Date, Close and Volume, snapshots, ordered expected session strings and
a UTC decision timestamp. The supplied schedule is not an exchange calendar
certification. Non-liquidity features are compared, not regenerated.
The review has no production call site. No operational, predictive or
training authorization. Preserve model_v33 and reserved evaluation data.
O8-B remains open for dataset eligibility and historical isolation.

### O8-B Dataset Eligibility Assessment

Offline dataset eligibility and leakage assessment completed.

O8 engineering acceptance 80/80.
Combined O7 and O8 engineering acceptance 445/445.

Accepted synthetic evidence covers label reconciliation,
feature consistency and prediction input integrity.

Historical dataset approval for retraining is withheld.

Outstanding limitations include historical outcome filtering,
label isolation, point-in-time universe coverage, original
dataset reproducibility and independent validation.

Permanent assessment in docs/O8_B_DATASET_ELIGIBILITY.md.

Next roadmap objective is O8-C chronological independent
validation design, limited to offline preparation.

Preserve model_v33, the registry, historical datasets,
reserved evaluation data and protected working sources.

No operational authorization is granted.
The observation clock remains stopped.

### O8-C offline chronological design review

Parent 1e1ded0. New synthetic design checks 34/34 passed.
Cumulative O8 engineering checks 114/114. Combined O7 and O8 total 479/479.
See docs/O8_C_CHAMPION_VALIDATION_DESIGN.md for the review draft.
The baseline stays model-independent. Declared exposure, prior-use,
schedule and paired-inventory checks confer no access or eligibility.
No holdout is allocated. Independent history and external timing proof,
approved analysis rules, dataset eligibility and O7 validation remain open.
O8-D stays blocked. Preserve reserved October 2026, the untracked preflight,
model_v33 and all existing operational restrictions.

### O8-C draft champion comparison

At parent cc56fdb, 29 new isolated synthetic checks passed.
Cumulative engineering checks reached 143 for O8 and 508 across O7 and O8.
See O8_C_CHAMPION_COMPARISON_PROPOSAL.md. The proposed model_v33 score
orders the same candidates before capacity limits. Baseline momentum
ordering remains intact. Paired interval checks use supplied fixtures only.
No empirical result or decision follows. Dataset approval remains withheld.
Next review the predictive diagnostics, independent holdout evidence,
sample adequacy, decision margin and risk rules before design approval.
O8-D remains blocked. No model access, training, collection, trading,
deployment or observation start is authorized.

### O8-C draft predictive diagnostics

At parent 6861f3c, 24 new offline synthetic checks passed.
Cumulative O8 engineering checks reached 167 and combined O7/O8 reached 532.
See O8_C_PREDICTIVE_DIAGNOSTICS.md for target maturity, missingness,
calibration, discrimination and limitations. Only fixture scores were used.
Next review independent holdout evidence, adequacy, decision margins and
risk rules. The design is a draft. Historical dataset approval remains
withheld. No O8-D access, training, deployment, trading or observation start.

### O8-C approved offline policy v1

Parent e5d4856. Owner approval covers offline implementation, synthetic
checks, documentation and scoped Git closure. All 36 new checks passed.
O8-C offline engineering closed at 123 checks, O8 at 203, O7 plus O8 at 568.
See O8_C_VALIDATION_POLICY_V1.json and O8_C_POLICY_ACCEPTANCE.md.
Synthetic decisions carry no operational authority. O8-D is blocked by
O7 disposition, data eligibility, independent holdout and access evidence,
power and adequacy review, dated freeze and separate evaluation authorization.
Preserve model_v33, reserved data and all operating restrictions.
No observation start, training, promotion, collection, trading or deployment.

### O8-D Offline Evaluation Policy Amendment

Synthetic engineering acceptance completed.
The original alternating return fixture produced a degenerate
primary bootstrap interval. A deterministic 12-session cycle
corrected the unresolved-decision fixture without changing
economic thresholds or validation rules.

Earlier power estimates do not establish adequacy under the
amended confidence level. Nominal multiplicity control must
not be interpreted as verified bootstrap calibration.

- Offline implementation: COMPLETE.
- Unique synthetic acceptance: 34/34 PASS.
- Final integrated regression: 11/11 PASS.
- Cumulative O7-O8 acceptance: 602/602 PASS.
- Minimum observation period: 120 trading sessions.
- Prespecified checkpoints: 120, 240 and 480 sessions.
- Maximum observation period: 480 sessions.
- Nominal familywise alpha: 0.05.
- Bonferroni per-checkpoint alpha: 1/60.
- Adjusted two-sided confidence: 59/60.
- Existing economic and risk thresholds preserved.
- Final unresolved valid evaluation: INCONCLUSIVE.
- Statistical adequacy: UNRESOLVED.
- Operational configuration freeze: BLOCKED.
- Observation clock: NOT STARTED.
- Operational authorization: NO.
- Champion model_v33 and October 2026 holdout protected.

Authoritative amendment specification:
docs/O8_D_VALIDATION_POLICY_V2.json

Detailed acceptance and limitations:
docs/O8_D_POLICY_ACCEPTANCE.md

### O8-D Version 3 Calibrated Statistical Policy

Independent simulation confirmed the 99.50% studentized
candidate under the prespecified simultaneous Monte Carlo
acceptance criteria. Calibration evidence is synthetic only.
Modest economic improvements may remain inconclusive even
at the maximum observation duration.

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

### 2026-12-20 - O8-D bounded exchange calendar

Offline bounded XNYS calendar engineering: ACCEPTED.

- Parent checkpoint: 3b003f2.
- Calendar dependency: exchange_calendars 4.13.3.
- Default coverage was insufficient for the illustrative 480-session horizon.
- Explicit calendar bounds implemented in the existing module.
- Session inventory, opening and closing times, early closures and label maturity checked.
- Existing calendar functions preserved.
- Targeted acceptance: 14/14 PASS.
- Cumulative O7-O8 engineering: 650/650 PASS.
- Version 3 statistical, economic and risk policies unchanged.
- Independent exchange-calendar accuracy remains unverified.
- Operational evaluation-gate integration remains pending.
- Illustrative dates are not approved evaluation dates.
- Observation clock: NOT STARTED.
- Operational authorization: NO.

### 2026-12-20 - O8-D V3 calendar binding

Offline calendar-binding integration: ACCEPTED.

- Parent checkpoint: e7d2469.
- Existing V3 implementation preserved through additive extension.
- Local XNYS schedule, timestamps and package version bound.
- Invalid calendar evidence prevents parent review.
- Valid delegation tested using a synthetic parent substitute.
- Actual parent BLOCKED decision preserved.
- Targeted acceptance: 14/14 PASS.
- Cumulative O7-O8 engineering: 664/664 PASS.
- Statistical, economic and risk policies unchanged.
- No complete exchange-dated economic evaluation performed.
- Independent exchange-calendar verification remains pending.
- Operational calendar and evidence-timing gates remain pending.
- Configuration frozen: NO.
- Observation clock: NOT STARTED.
- Operational authorization: NO.

</details>

<details>
<summary>FreeTSA, clock and revocation trust</summary>

> Historical record from `b13b863`, lines 6477–6761. Instructions, permissions and counts apply only to this checkpoint.

### 2026-12-20 - Official calendar and timestamp trust review

Public-documentation research completed within owner authorization.

#### NYSE verification

- Official reference interval: 2027-01-04 through 2028-11-28.
- Independently constructed calendar reference reconciled locally.
- Session dates: 480/480 PASS.
- Opening timestamps: 480/480 PASS.
- Closing timestamps: 480/480 PASS.
- Scheduled holiday exclusions: 17.
- Early closures: 3.
- Total calendar fields reconciled: 1440/1440 PASS.

Official sources reviewed on 2026-12-20:

https://www.nyse.com/trade/hours-calendars

https://ir.theice.com/press/news-details/2025/NYSE-Group-Announces-2026-2027-and-2028-Holiday-and-Early-Closings-Calendar/

The reviewed interval is illustrative, not an approved O8 window.
It overlaps the documented O7 evaluation interval.
Actual evaluation calendars require reconfirmation before launch.
Unexpected exchange closures remain outside this verification.

#### FreeTSA trust assessment

Official service policy updated 2026-12-16:

https://freetsa.org/freetsa.html

Certification practice statement:

https://www.freetsa.org/freetsa_cps.html

- Public service cost: zero.
- Published certificate file hashes match the existing qualification record.
- Provider-declared UTC accuracy: plus or minus 500 milliseconds.
- Certificate revocation information available through OCSP and CRL.
- No independent third-party audit or formal conformity assessment.
- No service-level availability guarantee.
- FreeTSA remains a provisional external timestamp provider.
- Operational timestamp trust acceptance remains pending.

Source links and review date are recorded; immutable external
publication snapshots were not established.

#### Disposition

- Engineering acceptance remains 664/664 PASS.
- Calendar reference reconciliation: 1440/1440 PASS.
- No additional timestamp requests performed.
- No economic, risk or statistical policy changes.
- Configuration frozen: NO.
- Observation clock: NOT STARTED.
- Operational authorization: NO.

### 2026-12-20 - O7-A conditional FreeTSA trust policy

Offline trust policy specification accepted.

- Parent checkpoint: 4e666ee.
- Policy: docs/O7_FREETSA_TRUST_POLICY_V1.json.
- Policy fingerprint: 372b7bc32ac405ad283c8b2b915847a27795dd572da8a27cb6c58338a0f288da.
- Owner-approved conditional provider acceptance.
- FreeTSA remains independently operated but unaudited.
- Maximum signed accuracy: 500 milliseconds.
- Conservative truncation allowance: 1 millisecond.
- Ten mandatory proof conditions.
- Missing, invalid, uncertain or late evidence blocks acceptance.
- Historical CRL evidence alone is insufficient.
- Synthetic reference decision acceptance: 23/23 PASS.
- Previous engineering acceptance: 664/664 PASS.
- Combined O7-O8 engineering and specification acceptance: 687/687 PASS.
- Existing cryptographic application modules unchanged.

The test-only evaluator uses synthetic proof declarations.
It does not independently verify actual evidence.

Runtime signed-accuracy extraction, contemporaneous revocation,
freshness rules and trusted receipt timing remain pending.

Operational trust accepted: NO.
Timestamp submission authorized: NO.
Configuration frozen: NO.
Observation clock: NOT STARTED.
Operational authorization: NO.

### 2026-12-20 - O7-A signed timestamp accuracy

Offline signed timestamp accuracy integration accepted.

- Parent checkpoint: bc85554.
- Existing verifier preserved through additive extension.
- Approved trust policy fingerprint enforced.
- Cryptographic verification precedes signed metadata acceptance.
- Original archived FreeTSA synthetic proof reused.
- Signed accuracy: 500 milliseconds.
- Conservative uncertainty: 501 milliseconds.
- Missing or invalid accuracy rejected.
- Unsupported ordering and timestamp precision rejected.
- Wrong timestamp imprint and altered trust policy rejected.
- Fixture-only operation enforced.
- Targeted acceptance: 14/14 PASS.
- Combined O7-O8 acceptance: 701/701 PASS.
- Initial test fixture newline formatting corrected.
- No new external timestamp requests.

Contemporaneous revocation, capture binding and trusted
receipt timing remain pending integration.

Historical CRL validation is not current revocation certification.
Operational trust accepted: NO.
Observation clock: NOT STARTED.
Operational authorization: NO.

### 2026-12-20 - O7-A CRL freshness verification

Offline CRL freshness verification accepted.

- Parent checkpoint: 69541dd.
- Existing verifier functions preserved.
- Qualification archive and trust policy bound.
- Caller-supplied CRL bytes fingerprinted.
- CRL validity window and synthetic freshness limit enforced.
- Pinned timestamp signer certificate status verified at reference time.
- Tampered, stale, expired and prematurely effective CRLs rejected.
- Archived CRL fails the illustrative one-hour freshness limit
  at the existing timestamp signing instant.
- Targeted acceptance: 14/14 PASS.
- Combined O7-O8 acceptance: 715/715 PASS.
- No operational freshness threshold selected.
- No current revocation status certified.
- No new timestamp or network requests performed.

Remaining work: OCSP verification, operational freshness
rule approval, capture binding and trusted receipt timing.

Operational trust accepted: NO.
Observation clock: NOT STARTED.
Operational authorization: NO.

### 2026-12-20 - O7-A offline OCSP verification

Offline OCSP verification accepted.

- Parent checkpoint: 9b2e5ed.
- Existing timestamp and CRL verifier functions preserved.
- Locally generated synthetic certificates and OCSP responses used.
- Response signature and certificate identity checked.
- Revoked, tampered, stale and expired responses rejected.
- Signed production, update and expiry times checked.
- Qualified FreeTSA certificate pins bound in a separate wrapper.
- Local synthetic signer cannot satisfy qualified FreeTSA verification.
- Targeted acceptance: 14/14 PASS.
- Combined O7-O8 acceptance: 729/729 PASS.
- No external OCSP or timestamp requests performed.

Limitations:
- Actual FreeTSA OCSP response compatibility remains unverified.
- SHA-256 certificate identifiers and signed nextUpdate required.
- Operational freshness threshold remains unapproved.
- OCSP nonce binding is not established by this offline path.
- OpenSSL wall-clock checks may restrict historical replay.
- No current or contemporaneous operational revocation status certified.

Remaining: integrated capture binding, trusted receipt timing,
operational freshness rule and prospective evidence qualification.

Operational trust accepted: NO.
Observation clock: NOT STARTED.
Operational authorization: NO.

### 2026-12-20 - O7-A integrated timestamp trust review

Offline timestamp trust integration accepted.

- Parent checkpoint: 9e6b77b.
- Existing capture binding functions preserved.
- Authentic archived FreeTSA receipt and synthetic SQLite chain reused.
- Signed metadata verified against reconstructed capture evidence.
- Timing declarations bound to the query, reply and capture digest.
- Conservative receipt-time reference boundaries calculated.
- CRL and OCSP verification paths connected.
- Missing evidence blocks the trust review.
- Invalid timing and stale revocation evidence rejected.
- Targeted acceptance: 16/16 PASS.
- Combined O7-O8 engineering and specification acceptance: 745/745 PASS.
- No new external timestamp or OCSP requests.

Limitations:
- Successful orchestration used a substituted upstream synthetic
  binding report and deliberately broad synthetic CRL freshness limit.
- Actual positive operational timing evidence was not established.
- Actual FreeTSA OCSP response compatibility remains unverified.
- Operational freshness thresholds remain unapproved.
- Independently verified capture and receipt timing remain pending.
- FreeTSA remains conditionally accepted but unaudited.

Offline trust integration is complete within the tested scope.
No operational trust verdict has been issued.

Observation clock: NOT STARTED.
Operational authorization: NO.

### 2026-12-20 - O7-A FreeTSA OCSP Version 2

Provider-specific OCSP compatibility amendment accepted.

- Parent checkpoint: 78b69bd.
- Version 2 fingerprint: b7b83c3ede6c2b4759002bb04446f9817140dc3e3906497945d2172c0571d2bf.
- Parent trust policy and strict nextUpdate path preserved.
- Approved maximum signed status age: 60 seconds.
- Missing nextUpdate accepted only under the Version 2 path.
- Signed producedAt and thisUpdate required.
- Cryptographic signer, certificate identity and status checks retained.
- Targeted synthetic acceptance: 14/14 PASS.
- Combined O7-O8 acceptance: 759/759 PASS.

Actual preserved FreeTSA response:

- Provider compatibility: PASS.
- Signed status age at recorded receipt: 0 seconds.
- Signed production age at recorded receipt: 0 seconds.
- nextUpdate: absent.
- Original one-request qualification preserved.
- Additional external requests: NONE.

Public qualification evidence archive:

tests/fixtures/o7_freetsa/OCSP_QUALIFICATION_PROOF.zip

SHA256: 73c7c06dcb47ce4f543ec43ece0418ddb18fcf3a65b6443cac9089ac3061fe43

Limitations:
- No independently certified receipt clock.
- No signed expiry or request-specific nonce binding.
- Historical replay remains subject to OpenSSL wall-clock constraints.
- Version 2 integration into capture trust review remains pending.
- No current operational revocation status certified.

Operational trust accepted: NO.
Observation clock: NOT STARTED.
Operational authorization: NO.

### 2026-12-20 - O7-A Version 2 capture trust integration

Offline Version 2 capture trust integration accepted.

- Parent Git checkpoint: f011ee4.
- Version 2 trust policy fingerprint:
  b7b83c3ede6c2b4759002bb04446f9817140dc3e3906497945d2172c0571d2bf.
- Existing Version 1 capture review preserved.
- Provider-specific OCSP without nextUpdate integrated.
- Maximum approved status age: 60 seconds.
- Conservative receipt-bound verification enforced.
- Timestamp binding, response and policy fingerprints verified.
- Missing, substituted, stale or unconfirmed evidence rejected.
- No fallback that bypasses Version 2 protections.
- Targeted integration acceptance: 14/14 PASS.
- Combined O7-O8 acceptance: 773/773 PASS.
- Previous acceptance suites not repeated.
- No additional external requests.

Archived provider compatibility applies to the preserved response
at its recorded local receipt reference. It does not certify current
revocation status or independently establish receipt timing.

Positive integration acceptance uses synthetic timing evidence.
Independent capture and receipt timing assurance remains pending.

Operational timestamp trust: NOT ACCEPTED.
Configuration frozen for prospective launch: NO.
Observation clock: NOT STARTED.
Operational authorization: NO.

</details>

<details>
<summary>O8–O11 offline controls and Scanner Desk</summary>

> Historical record from `b13b863`, lines 6762–6898. Instructions, permissions and counts apply only to this checkpoint.

### O8-E through O8-G | Offline synthetic review

O8-E registration 16/16, O8-F descriptive comparison 19/19 and O8-G fixture governance 20/20 passed. Cumulative O7-O8 engineering and specification checks 828/828. No training, promotion or rollback. Operational authorization remains NO. Observation clock not started.
Parent a8ca032. Earlier acceptance counts carried forward. O8-G uses synthetic checkpoint bytes and declared monitoring summaries. No real model, monitoring run or predictive superiority verified.

### O9 offline preparation | A-C, E and F

25 targeted synthetic checks passed across two local runs (13 earlier, 12 on retry). O9-D prohibited. O7 and O8 remain open for operational evaluation. No operational acceptance or observation start. See O9_OFFLINE_SAFETY.md.
Parent 7dc33d0. Prior 828 O7-O8 checks carried forward separately. Initial pending-cap fixture hit the duplicate-symbol guard. The corrected case uses two distinct synthetic symbols and verifies atomic rejection. No earlier passes repeated.

### O10-A through O10-G | Manual synthetic rehearsal

27 new offline checks passed. Previous reported count 853 carried forward, total 880. No scheduler enabled. O9-D and unattended execution remain blocked. See O10_OFFLINE_AUTOMATION.md.
Parent 113f248. Manual fixture acceptance only. No prior suites repeated. Provider and model monitoring inputs are synthetic.

### 2026-12-20 - O7-A evidence assurance offline acceptance

Synthetic engineering acceptance: policy 20/20, capture interface 9/9, native rejection 1/1. Affected regression: 71 passed and 5 subtests passed. No economic experiment or actual training performed.

Reference: docs/O7_A_EVIDENCE_ASSURANCE_V1.md

Policy fingerprint:
825248ba7328bbb9f4347f7d6026a9bc863eb646a962ba2d2daea5d1092bd5cb

Cumulative recorded acceptance: 910/910.
Not a fresh full-suite execution.

Operational authorization: NO.
Observation clock: NOT STARTED.
Budget: USD 0.
Existing operational restrictions remain in force.

### 2026-12-20 - O11 offline readiness acceptance

Checkpoint identifier: O11-OFFLINE-READINESS-20261220.

O11-A through O11-E offline readiness preparation accepted.
Targeted synthetic acceptance: 26/26 PASS in 4.48 seconds.
One non-blocking AnyIO pytest compatibility warning.
Cumulative recorded operational-development acceptance: 936/936.
This cumulative total is not a fresh full-suite execution.

Implementation:
- app/research_o11_offline.py
- tests/test_research_o11_offline.py
- docs/O11_OFFLINE_READINESS.md

Existing O9 and O10 safety and automation interfaces reused.
All sixteen mandatory readiness requirements represented.
Missing, altered and invalid synthetic evidence rejected or blocked.
Positive synthetic declarations cannot authorize live trading.

Offline readiness specification: ACCEPTED.
Actual operational readiness: NOT ESTABLISHED.
Independent external audit: PENDING AND MANDATORY.
O7 economic validation: PENDING.
O8 actual model eligibility: PENDING.
O9 controlled paper trading: NOT AUTHORIZED.
O10 production automation: NOT AUTHORIZED.
O11 live trading: NOT AUTHORIZED.

Frozen research configuration and protected champion preserved.
No actual market-data collection, credential access, broker connection,
model training, promotion, production scheduling, unattended execution,
paper trading or live trading authorized by this acceptance.

Observation clock: NOT STARTED.
Operational authorization: NO.
Budget: USD 0.

Next position: outstanding operational qualification requirements.
Do not reopen accepted offline components without a verified defect
or a new documented acceptance requirement.

### Scanner Desk V4 integration

Synthetic dashboard regression reproduces the V4 Windows HTML digest. No economic experiment was run. See docs/SCANNER_DESK.md. Observation remains off and trading remains disabled.

### Scanner Desk offline closure - 644d4b7

Native Windows dashboard acceptance passed 8/8 sections. Explicit rejection checks passed 13/13. Pre-commit and post-commit overview fingerprints matched. No actual economic experiment or model training occurred.

Implementation checkpoint:
644d4b71def9f5e41d68dee55c688b467aa93f93

Dashboard acceptance:
- Market Scanner: PASS.
- AI Research: PASS.
- Economic Evaluation interface: PASS.
- Portfolio Risk: PASS.
- Model Monitoring: PASS.
- Paper Simulation interface: PASS.
- Data Quality: PASS.
- Model Governance: PASS.

Unified synthetic dashboard connectivity: 8/8.
Explicit rejection checks: 13/13 PASS.
Acceptance evidence is from the recorded Windows run.

Economic decision: NOT_EVALUABLE.
Statistical uncertainty: NOT_ESTABLISHED.
Actual champion health: UNASSESSED.
Independent external audit: PENDING.

Operational authorization: NO.
Observation clock: NOT STARTED.
Market-data collection: NOT AUTHORIZED.
Model training and promotion: NOT AUTHORIZED.
Paper and live trading: NOT AUTHORIZED.
Budget: USD 0.

#### Recorded acceptance fingerprints

Overview HTML SHA256

    80a98a7a61c417fcf1044affc0c09e532bdd5f6e41eaeb326593ab4ab56b43de

Economic report fingerprint

    a1a6f9a02be22d3865f0865d436715121afe1b97a17154536c5f600242e46bed

#### Remaining calendar review

The planned January 4, 2027 evaluation start includes
eight October 2026 sessions in the preceding 50-session
window and seven in the inclusive rolling window.

January 14, 2027 clears October under both calculations.

This is a calendar observation only. No operational start
date is approved or changed by this documentation.
Other historical exclusions remain subject to review.

</details>

<details>
<summary>Option B calendar, simulator and economic results</summary>

> Historical record from `b13b863`, lines 6899–6996. Instructions, permissions and counts apply only to this checkpoint.

### Option B v1 conditional calendar

XNYS 2027-01-14 through 2027-07-08. Interim 2027-04-12.
Minimum 57/60 and 114/120. Original O6 freeze and examples preserved.
See docs/O6_D_OPTION_B_V1.json. No observation or trading authorized.

### 2026-12-24 - Option B synthetic history replay

Explicit Option B capture and replay passed targeted synthetic checks.
See docs/O6_D_OPTION_B_V1.md. Observation and trading remain disabled.

### Option B synthetic configuration binding v1

Scanner Desk verifies the 120-session synthetic binding. Operational qualification remains open.
Observation off. No collection or trading authorized.

### Option B Fidelity synthetic portfolio adapter v1

Synthetic engineering acceptance passed 4 execution scenarios, 11 configuration rejection cases and 6 fee tampering cases.
Reference: docs/O6_D_OPTION_B_V1.md
Synthetic scope only. Operational authorization disabled.

### Option B evidence-bound synthetic pipeline v1

Synthetic 120-session pipeline passed engineering acceptance across four cost scenarios and twenty random seeds per scenario. Synthetic economic rule decision FAIL.
Reference: docs/OPTION_B_SYNTHETIC_PIPELINE.md
Operational authorization disabled.

### Option B economic dashboard closure - 5350438

Accepted implementation checkpoint:
5350438920e92a06c7178c75c0b4e26f48e2c6ff

Scanner Desk economic dashboard integration COMPLETE.
Unified dashboard acceptance: 8/8 PASS.
Synthetic evidence processed: 120/120 sessions.
Execution and report fingerprint verification: PASS.

Retained report:
docs/OPTION_B_SYNTHETIC_REPORT_V1.json

Synthetic economic rule: FAIL.
Operational economic evaluation: NOT_EVALUABLE.

Primary synthetic results:
- Starting capital: USD 7000.
- Momentum net profit: USD 63.99.
- Momentum net return: 0.9141428571%.
- SPY net return: 4.8468178571%.
- QQQ net return: 8.34808%.
- Completed momentum trades: 12; minimum required: 30.
- SPY and QQQ excess-return requirements failed.
- SPY and QQQ positive statistical lower bounds failed.
- Profit factor undefined because no losing trades occurred.
- All 20 random seeds produced identical equity results.

These are synthetic fixture results, not actual champion
performance or operational economic evidence.

Preserve the failed result and all frozen thresholds.
No implementation defect has been established by this review.
No repeat synthetic execution is required.

O9, O10 and O11 accepted offline preparation remains closed.
Recorded cumulative acceptance: 936/936, not a fresh suite.
Later acceptance counts are not aggregated without reconciliation.

Current position:
Outstanding operational qualification requirements.

Remaining gates:
- Provider licensing and source qualification.
- Historical and holdout independence.
- Conditional calendar eligibility.
- Native Level 1 and Level 2 positive-path qualification.
- Independent capture and receipt timing.
- Independent external audit.
- O7 economic observation and disposition.
- O8 actual model eligibility and governance.

Option B conditional calendar:
2027-01-14 through 2027-07-08.
Interim: 2027-04-12.
No operational start date is approved.

Original configuration freeze: PRESERVED.
Champion model: PROTECTED.
Operational authorization: NO.
Observation clock: NOT STARTED.
Market-data collection: NOT AUTHORIZED.
Model training and promotion: NOT AUTHORIZED.
Production automation: NOT AUTHORIZED.
Paper and live trading: NOT AUTHORIZED.
Budget: USD 0.

This entry supersedes earlier pending dashboard integration
statements without altering historical acceptance records.

</details>

<details>
<summary>Archived replay, restricted research and pilot integration</summary>

> Historical record from `b13b863`, lines 6997–7168. Instructions, permissions and counts apply only to this checkpoint.

### O7-A archived capture compatibility - 238c54e

Review date: 2026-12-26.
Diagnostic execution: PASS, 1 test, 4.67 seconds.
One non-blocking AnyIO compatibility warning.

Archived manifest integrity: PASS.
Archived native workflow replay: REJECTED.
Reason: Unsupported capture workflow provenance.

Archived binding:
11a6e1d31b0af7f7b4eea02c2eff2dd0904e1aaa504087edcf39570374942747

Native binding:
cfdb37bb3d3fc8cd747c0a596a33f86461f862a0079036ea23063477cd1420c4

Session, sequence, captured_at, schema, status and snapshot match.
Head fingerprints and binding fingerprints differ.

The archived capture cannot qualify the current native workflow.
Preserve the archive and all provenance verification requirements.
No application defect established by this diagnostic.
Archived compatibility investigation complete.

Native Level 1 and Level 2 successful end-to-end verification
remains outstanding. Matching timestamp, timing and revocation
evidence remains necessary.

The diagnostic does not increase cumulative acceptance counts.
Existing offline acceptance remains preserved.

No external timestamp submission authorized.
No automatic assurance downgrade.
Original freeze and protected champion preserved.
Operational authorization: NO.
Observation clock: NOT STARTED.
Market collection, training and trading: DISABLED.
Budget: USD 0.

### 2026-12-26 - Restricted Level 1 and Scanner Desk consolidation

Baseline e58914763f408b166b071f3e31bc74e2cbb689bd.

#### Completed offline engineering

- f93d703 - Restricted Level 1 policy, 17/17.
- e8ffb97 - Historical cutoff reconciliation, 12/12.
- d0ff41b - Owner development cutoff reconfirmation.
- 6fc9eff - Synthetic clock evidence review, 25/25.
- df17246 - Historical session inventory, 16/16.
- 7f289de - Pre-start inventory continuity, 15/15.
- e589147 - Scanner Desk restricted readiness integration.

Five targeted synthetic suites passed 85/85 in total.
These counts are separate from earlier cumulative acceptance records.

#### Dashboard integrity

Scanner Desk integration and offline rendering passed.
Restricted Level 1, engineering acceptance, O11 safeguards,
launch readiness and Option B results verified 5/5.

Normalized overview HTML SHA256
cee9a14c2c8f449254bed17e87cc9f25c575478dd41247c08b449a64adb571f6

The saved Windows HTML contained 320 CRLF endings.
LF normalization reproduced the accepted snapshot exactly.
The accepted economic report was not regenerated.

#### Evidence and historical controls

The original unsubmitted timestamp request package was recovered.
Local and USB evidence copies passed fingerprint verification.

Original package SHA256
4c79464c0932c87e0b9ae62cd9cfd5f4480b313db038678ac4d65bc7ee19bf2b

Development observation cutoff remains 2026-12-19.
Owner reconfirmation recorded 2026-12-26.
The two initial 50-session windows share 49 sessions.
All 51 distinct dates are represented in synthetic continuity checks.
Actual historical independence remains unverified.
November 12 inventory and launch reconfirmation remain outstanding.

#### Restricted research policy

Personal non-commercial research and prospective economic
evaluation may seek separate Level 1 operational approval.
Independent external audit is deferred only for these purposes.

Audit remains mandatory before champion promotion,
operational paper trading, production automation or live trading.
Level 2 requirements and O11 safeguards remain unchanged.

#### Remaining qualification requirements

- Confirm provider retention evidence and permitted scope.
- Verify actual historical independence and holdout exclusions.
- Reconfirm calendar eligibility and development history at launch.
- Establish actual point-in-time data integrity.
- Verify native clock and monotonic timing evidence.
- Complete native timestamp and revocation qualification.
- Preserve frozen configuration, economic and statistical rules.
- Resolve applicable operational contract and cost requirements.
- Complete operational technical acceptance.
- Obtain separate explicit operational authorization.

#### Historical · Current disposition

Option B conditional period 2027-01-14 through 2027-07-08.
Original O6 freeze and champion protections preserved.
Synthetic economic decision FAIL preserved.
Prospective economic performance NOT_EVALUABLE.
Restricted Level 1 UNQUALIFIED.
O11 operational readiness BLOCKED.

No observation start, collection, external submission,
training, promotion, deployment, automation or trading
authorized by this closure. Budget USD 0.

Preserve unrelated local application and test edits.
Refresh the incremental USB backup after documentation closure.

### 2026-12-28 - O7-A restricted research integration

Engineering checkpoint 5c4aae509ffd87bb9c9d8d61d9e15adf4f3bd9e0.

- 265bee2 - Restricted Level 1 provisional execution costs. Synthetic acceptance 16/16.
- cda22a2 - Synthetic acquisition eligibility V2 and preserved native quarantine.
- 8494c1f - Provider-format synthetic acquisition integration. Acceptance 17/17.
- 5c4aae5 - Read-only Windows clock and Scanner Desk integration. Diagnostic checks 18/18 and integration tests 8/8.

Windows Time configuration uses delayed automatic startup and 1800-second polling. Automatic synchronization and restart recovery observed. Local diagnostics report synchronization. Absolute UTC accuracy and independent receipt remain unverified.

Restricted personal research may use provisional frozen costs. Empirical calibration and actual fee verification remain mandatory before economic certification, champion promotion, operational paper trading, production automation or live trading. Personal brokerage records remain excluded.

Native acquisition eligibility, provider retention evidence, historical independence, independent timing and operational data-contract verification remain outstanding. Launch reconfirmation and separate operational approval required.

Original freeze and champion preserved. Option B January 14 through July 8, 2027 remains conditional. Synthetic economic decision FAIL preserved. Operational evaluation remains blocked.

No observation, market-data collection, training, promotion, deployment, paper trading or live trading authorized. Budget USD 0.

### O9-K | Offline integration closed

O9-J passed 20/20 tests. All 13 resumed reports matched the uninterrupted synthetic control. No economic acceptance.
O9-D remains prohibited. Operations remain blocked. See [O9-K](O9_K_FINAL_CLOSURE.md).

### O7-A | Alpaca offline integration

Separate synthetic checks covered receipt binding, rollback, history gaps, adjustments and ranking. No economic or operational credit.
See [offline integration record](O7_A_OFFLINE_INTEGRATION.md).

### O7-A | Historical evidence snapshot

Windows logs record 16 timing self-checks, 18 classification tests and 9 Desk checks. No native observations.
See [consolidated closure](O7_A_CONSOLIDATED_CLOSURE.md).

### Scanner Desk | Offline UI acceptance (2026-12-29)

Windows evidence at dfbc1e1 covers 6/6 explanations, 9/9 loss scenarios and 216 unaffected layout checks. A separate 9/9 focused review resolved the three initial-row findings.
See [Scanner Desk acceptance](SCANNER_DESK.md).

### O7-A | 2024 Alpaca pilot (2026-12-29)

Windows pilot recorded 1,008 bars, 16 in-year cash dividends and the NVDA split after SPY reconciliation. No strategy outcome was measured.
V1 remains quarantined. Observation is off. See [pilot record](O7_A_NATIVE_PILOT_2024.md).

</details>

<details>
<summary>2024 pilot sensitivity and split stress</summary>

> Historical record from `b13b863`, lines 7169–7274. Instructions, permissions and counts apply only to this checkpoint.

### O7-A Limited Pilot Sensitivity Closure

Recorded: 2026-12-29
Source checkpoint: 63ff488
Accepted quarantine checkpoint: cb80531

#### Scope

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

#### Indicator impact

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

#### Mathematical signal impact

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

#### Quarantine assessment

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

#### Disposition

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

</details>

<details>
<summary>Qualification review before Q1, including evidence recovery</summary>

> Historical record from `b13b863`, lines 7275–7405. Instructions, permissions and counts apply only to this checkpoint.

### O7-A Qualification Review Closure - 2026-12-29

Source checkpoint: e368520.
Qualification review completed; operational qualification remains open.

- Original unsigned native evidence package recovered.
- Local and USB copies verified against historical fingerprints.
- Package integrity checks: 10/10 PASS across two copies.
- Replacement V2 not required; no replacement created.
- Windows local synchronization diagnostic: PASS.
- Owner development-history reconfirmation: 5/5 confirmed.
- Historical independence remains independently unverified.
- Point-in-time universe implementation reviewed.
- Actual point-in-time data qualification remains open.
- Option B synthetic prestart implementation confirmed.
- Timestamp Trust Policy V2 timing enforcement reviewed.
- Actual signed timestamp and operational timing remain pending.
- No new functional acceptance credit claimed.
- Prior acceptance records and frozen configuration preserved.
- Option B calendar remains conditional and unchanged.
- No operational launch or observation authorization.
- Budget USD 0.

#### Original native evidence recovery

Original package SHA256:
4c79464c0932c87e0b9ae62cd9cfd5f4480b313db038678ac4d65bc7ee19bf2b

Native binding SHA256:
cfdb37bb3d3fc8cd747c0a596a33f86461f862a0079036ea23063477cd1420c4

Unsigned RFC3161 query SHA256:
1937220f118859f47c13eeac4f773dea022d69cd2d402f196032eb0bf83a0d38

Qualification archive SHA256:
4a51b47c151f5c2afb3f892d35a2fb668a3963c6a9192af0a14a2105d5c90e17

Fixture commit:
f1b36a538bb3304b66d3a36d7cf1d951b830e5fa

Synthetic capture: 2027-01-04T22:00:00+00:00.
Sequence: 1.

Local and USB ORIGINAL/request.zip copies verified.
ZIP integrity, manifest, query and draft metadata passed.
No external submission or signed timestamp established.
The future synthetic capture declaration is not actual capture evidence.

#### Windows clock diagnostic

Diagnostic: LOCAL_SYNC_REPORTED.
Source: time.windows.com,0x9.
Reported age: 1080.2159505 seconds.
Phase offset: 0.0441665 seconds.
Root dispersion: 1.9349902 seconds.
Wall/monotonic elapsed difference: 9270200 ns.
Peer poll: 4096 seconds.
Peer authentication: NoAuth.

Local diagnostic PASS only.
Absolute accuracy, independent receipt and operational clock
qualification are not established.

#### Owner development-history reconfirmation

On 2026-12-29 the owner confirmed all five statements:

1. No new model training on actual market data after 2026-12-19.
2. Champion model not replaced or retuned.
3. Reserved holdout not used for training, optimization or model selection.
4. Option B evaluation dates not used for strategy development.
5. Subsequent synthetic tests and limited pilot did not change the
   champion model or frozen strategy rules.

Owner attestation only. Not independent historical verification.
Actual history independence and holdout exclusion remain open.
The declaration must be reconfirmed at launch.

#### Point-in-time and prestart review

Existing universe interfaces include security and session evidence,
eligibility evaluation, universe construction, SEC SIC/FF12
classification and source reconciliation.

Existing thresholds observed: minimum price USD 5,
minimum dollar volume USD 1000000, minimum warmup 50 sessions.

Implementation existence is not actual data qualification.
Historical listing, sector, availability, action completeness
and point-in-time integrity remain unverified.

Prestart implementation checkpoint: 7f289de.
Synthetic continuity review spans 51 distinct sessions and
49 common rows. November 12 inventory remains incomplete.
No actual prestart evidence accepted.

#### Timestamp trust policy review

FreeTSA V2 policy fingerprint:
b7b83c3ede6c2b4759002bb04446f9817140dc3e3906497945d2172c0571d2bf

Maximum OCSP status age: 60 seconds.
Historical replay CLI maximum age: 86400 seconds.
Signed producedAt and thisUpdate required.
Missing nextUpdate conditionally allowed under V2.

Existing conservative timing and binding enforcement reviewed.
The historical replay age is not an operational submission deadline.
No operational deadline established by the reviewed policy.
No independent receipt, actual revocation or operational trust certified.

#### Remaining blockers

- Actual historical independence and holdout exclusion.
- Actual point-in-time data qualification.
- Operational timing criteria and qualification.
- Matching signed timestamp and revocation evidence.
- Successful native assurance qualification.
- Actual Option B prestart continuity and launch reconfirmation.
- Separate restricted research authorization.

Option B remains conditional: 2027-01-14 through 2027-07-08.
No backfill, calendar change or observation start authorized.
No training, promotion, production automation, broker access,
paper trading or live trading authorized.

Application code unchanged.
Frozen configuration unchanged.
Existing acceptance tests not repeated.
No new acceptance count added.
Budget USD 0.

</details>

## 30 December 2026 | Q3 targeted provenance disposition

Source checkpoint b5622ef57b1be7a2e48e46bf9fd7c1c438deacb6.

Permanent assessment:
docs/Q3_HISTORICAL_PROVENANCE_REVIEW_V1.md

Assessment SHA256:
8fef1a332af2f7c0538ac6abedd586db81f8c83e9ded39d8e1d76c4d1a12a25a

The retained label inventory located seven datasets
and twenty-five metadata candidates.

The targeted review exported seven metadata files.
The working builder computes grouped five- and
twenty-observation forward dependencies before
required-column filtering.

The retained reconstruction manifest documents
research processing covering November dates.

Current and November 11 backup trade database
SHA256 values matched.

Actual historical label endpoints, complete prior-use
provenance and per-security warmup eligibility
remain unverified.

Targeted offline review COMPLETE.
Q3 qualification OPEN / BLOCKED.

No training, evaluation, collection or launch.

## 30 December 2026 | Q4 permanent qualification assessment

Source checkpoint:
3c31b2e7710a26c4dbd54ff215d6c7f34d3c683b

Permanent assessment:
docs/Q4_POINT_IN_TIME_QUALIFICATION_REVIEW_V1.md

Assessment SHA256:
cf1c65e72569d26cab87d6718fac4b3cd8e0e708151d68b0cf4d5b2418455043

Recovered previous Q4 records from a79c824 and 74745a6.

The prior static review verified 52 exported files:
20 application modules, 20 test files and 12 project records.

The retained Yahoo inventory reported zero of 4211
files complete across 34 required historical dates.

Twenty-five absent sessions affected 33 rolling windows.
These findings do not determine Alpaca availability.

Native universe membership, security identity,
classification, price availability, corporate actions
and adjustment provenance remain unverified.

Native V1 ranking remains quarantined.

The 2024 pilot supplies zero Option B observations.

Available offline review COMPLETE.
Q4 qualification OPEN / BLOCKED.

No raw archive rescan, repeated acceptance suite,
new provider request or operational approval.

## 30 December 2026 | Q5 final offline prestart assessment

Source checkpoint:
5c880fb9487a4788da8d3bad19252311a1d4596c

Permanent assessment:
docs/Q5_PRESTART_QUALIFICATION_REVIEW_V1.md

Assessment SHA256:
ec28b6708a39a56c0d5bf2a8e8f90cfc00cacaa32310d0012d65b9ad75800e48

Recovered historical Q5 records from 806c1b5 and a79c824.

Four governance documents matched their normalized
working copies.

The previous 13/13 dependency verification remains
recorded and was not repeated.

The conditional calendar and frozen Option B
configuration remain unchanged.

Actual prestart coverage, continuity and applicable
native qualification remain unverified.

The earlier conditional design approval record
is preserved without retrospective modification.

Available Q5 offline review COMPLETE.
Q5 qualification OPEN / BLOCKED.
Q6 operational approval NOT GRANTED.

Consolidated remaining requirements:
docs/Q_PHASE_LAUNCH_BLOCKERS_V1.md

No new acceptance credit, observation or authorization.

## 30 December 2026 | Windows clock functional review

Source checkpoint: b62e8ea.

Reference:
docs/Q2_WINDOWS_CLOCK_FUNCTIONAL_REVIEW_V1.md

Owner-provided elevated diagnostics confirmed
active NTP synchronization and a new successful
automatic synchronization at 15:09:59 local time.

Latest synchronization error: 0.
Peer reachability: 255.
Peer authentication: NoAuth.

Windows functional verification: PASS.
Independent UTC accuracy: NOT ESTABLISHED.
Native Q2 qualification: OPEN / BLOCKED.

No system settings changed.
No repeated acceptance tests.

## 30 December 2026 | Q2-F1 and Q2-F2

Source checkpoint:
6d02ea0d1068e6c8305ab333030d50f308a34f02

Completed static feasibility and receipt requirement reviews.

Reviewed exports:

- Q2_Native_Feasibility_6d02ea0.txt
- Q2_Receipt_Requirement_6d02ea0.txt

Findings:

- Q1 V1 explicitly requires independent receipt.
- Q1 V1 is bound to the Restricted Level 1 policy.
- External audit deferral does not waive independent receipt.
- Existing Q1 review accepts synthetic fixtures only.
- Synthetic success does not establish actual clock accuracy,
  independent receipt, eligibility or operational authorization.

Recorded Windows measurements versus Q1 limits:

- Sync age: 243.488858 / 1800 seconds.
- Absolute phase offset: 75.8349 / 100 milliseconds.
- Root dispersion: 181.76 / 2000 milliseconds.

All three available numerical comparisons are within limits.
This is not full Q1 acceptance or native clock qualification.

No qualifying free independent receipt mechanism has been
established. This does not prove that none exists.

The owner authorized offline feasibility analysis and
preparation of a proposed limited-assurance policy only.

Proposal:
docs/Q1_RESTRICTED_RESEARCH_EVIDENCE_POLICY_V2_PROPOSAL.md

Proposal SHA256:
ff492c0b6ef220319ddd5922b91760eaa52b0617f0c3ba21be6d309e19005649

Proposed alternative: locally recorded receipt evidence
for restricted personal noncommercial research only.

Independent receipt must remain explicitly unverified.
All eight timing limits and existing Level 2 requirements
are preserved in the proposal.

Native feasibility remains conditional on justified clock
uncertainty, matching cryptographic evidence, timely
revocation evidence and successful native integration.

No new acceptance tests executed.
No cumulative acceptance count adjustment.
No external requests.
No existing policy or implementation changes.

Q2-F1 feasibility review: COMPLETE.
Q2-F2 proposal preparation: COMPLETE.
Proposal approval: NOT GRANTED.
Native qualification: OPEN / BLOCKED.
Operational authorization: NO.
Observation: 0/120.
Budget: USD 0.

## 2026-12-30 | Q2-F3 offline acceptance

The owner approved the proposal recorded at `8ba61875043d743dfc0bbbf09bdce1ae4564776d`
after the earlier F2 review. Implementation checkpoint `132ba74e32e873f0c7bcafb51c20c9997e4008dc`.

The Windows console recorded two separate runs.

| Suite | Passed | Evidence exercised |
| --- | ---: | --- |
| Local receipt | 6/6 | Complete response, scope, deadline and mutations, including 10 passing subtests |
| Timing adapter | 12/12 | Eight inclusive limits, failure propagation, replay and parent checks with simulated assurance |
| OCSP integration | 1/1 | Locally signed OCSP fixture, synthetic TSA metadata and truncated response rejection |

Total 19/19 tests. Subtests are reported separately. The combined adapter and
OCSP run took 1.57 seconds. Failure injection tests exercise error handling.
They provide no fresh RFC3161 signature, signer or native clock evidence.

The explicit personal noncommercial Level 1 profile reports
`independent_receipt_time_verified=false`. The synthetic bound supplies no
independent UTC assurance. Q2 through Q5 remain open. Q6 remains unapproved.
No observations counted. Budget USD 0.

## 2026-12-30 | Q2-F4-F feasibility decision

The [F4-F decision](Q2_F4F_FEASIBILITY_DECISION_V1.md) consolidates five offline studies at
`0245c039d2e75eea7f5dd1a6e922dc791bd8ae6d`. Each report retains its separate arithmetic
results. No simulations are counted as new project acceptance or observations.

A requires justified rate and event bounds. B and C describe clock behavior
and precision. D can check consistency but cannot bound short excursions.
E avoids a rate estimate only with verified event order. The existing
records establish no complete native proof set at USD 0.
No new measurements or requests. Independent receipt remains unverified.

## 2026-12-30 | Q3-Q5 recovery evidence

Source checkpoint `378fb25101f6d32b4f666b4b74f1f609a69e088c`.
The [Recovery roadmap](Q3_Q5_OFFLINE_REMEDIATION_ROADMAP_V1.md) records the starting questions. The two subsequent reports
incorporate the owner's read-only Windows findings.

- [November inventory](Q3_Q5_NOVEMBER_RECOVERY_REVIEW_V1.md). Five file digests matched. Four staging files matched the
  current universe files. All 261 November 12 tags split into 110 additions,
  150 retained names and PIM, which was removed. Only 260 of 4,057 November
  roster names were covered. All 3,797 uncovered names were retained.
  The 191 cache tags partition into 153 retry, 37 targeted and SQFTW.
  Neither file dates nor these intersections establish execution time.
- [Quarantine reconciliation](Q3_Q5_QUARANTINE_RECONCILIATION_V1.md). The 31 available original digest references agreed across
  manifests. All 25 reconstructed source references matched recovery.
  The 17,081 original candidate rows partition by symbol into 12,332
  associated with reconstruction, 3,614 held and 1,135 without a result.
  No individual row migration or historical use was verified.
  Current KIDZ history matched the quarantined original. The candidate
  and cache are separate versions.

No acceptance results were added. No quarantine release or eligibility
decision followed. The original reports remain unchanged.


## Q2-C6 Independent Calendar Offline Closure V1

Status: OFFLINE CALENDAR COMPONENTS ACCEPTED.
Overall Q2 launch blocker remains OPEN.

Architecture:
- Independent O7 model-free evaluation calendar.
- O7 warmup: 50 sessions; evaluation: 120 sessions.
- O8 minimum warmup: 252 sessions.
- O8 checkpoints: 120, 240 and 480 sessions.
- Separate O7 and O8 evaluation windows.
- Five-session label-horizon calendar arithmetic.
- Versioned calendar dependency and consumer adapters.
- Six parent identities bound by integrity checks.
- Historical configurations and evidence preserved.

Recorded synthetic acceptance:
- Q2-C3: 4/4 PASS.
- Q2-C4A: 4/4 PASS.
- Q2-C4B: 7/7 PASS.
- Q2-C5: 6/6 PASS.
- Cumulative: 21/21 PASS.
- Existing acceptance tests not repeated during closure.

Accepted checkpoints:
- Calendar feasibility: d7397a5.
- Calendar candidate: 73632a9.
- Dependency binding: 101fe31.
- Consumer adapters: c6827ea.
- Integrated acceptance: 35ad570.

Remaining restrictions:
- Actual execution integration: NOT VERIFIED.
- Actual O7 completion: NOT VERIFIED.
- Shared warmup eligibility and independence: NOT QUALIFIED.
- Operational calendar dates: NOT APPROVED.
- Restricted Level 1: UNQUALIFIED.
- Operational authorization: NO.
- Observation: 0/120.
- O11 launch: BLOCKED.
- Trading: DISABLED.
- Remote synchronization: PENDING.
- Budget: USD 0.

Offline synthetic acceptance does not establish operational
readiness, actual label quality, independent evidence
qualification or permission to start observations.

Detailed record: docs/Q2_C6_CALENDAR_CLOSURE_V1.md.

## Q2-D2 Option B V2

Q2-D2 recorded 78 targeted passes. D2B-3D used two captured sessions and 118 gaps. D2B-4 confirmed the economic coverage veto with a separate fixture.

[Offline acceptance record](Q2_D2_OPTION_B_V2_CLOSURE.md)
