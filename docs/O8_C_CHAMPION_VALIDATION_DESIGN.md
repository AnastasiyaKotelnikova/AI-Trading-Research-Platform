# O8-C | Chronological independent validation design

**Review draft at main 1e1ded0. No evaluation window assigned.**

The question is whether adding the unchanged model_v33 to the validated
non-ML strategy improves outcomes on the same future opportunities.
O8-B withheld historical dataset approval. O7 prospective validation is
outstanding. This document proposes a design for review. It grants no
permission to collect observations, load a model, fit, score, backtest,
trade, promote, roll back, deploy or start the observation clock.

## 1. Evidence and boundaries

| Evidence | Consequence for O8 |
|---|---|
| O8-A champion audit | Preserve model_v33 and its registry. Historical test F1 informed model selection. Treat those outcomes as development evidence. |
| O8-B eligibility assessment | Retain the historical dataset restriction. The 80 synthetic checks provide engineering evidence only. |
| O7-A development exclusion | Six categories have an owner-attested cutoff of 2026-12-19. Their start dates are unknown. Full inventory and external verification remain outstanding. Reconfirm before launch. |
| Reserved October 2026 | Keep sealed. Do not read observations, use labels, build warm-up features from this period or calculate diagnostics against it. |
| O7 evaluation from 2027-01-04 through 2027-06-25 | Preserve the existing schedule. These dates do not allocate an O8 holdout. |

Reference identities from the project records

- Champion SHA256 `85ce7c1d09b856cef35d014094e4be1af1354ed371d2d124fce52117f28250ce`
- Registry SHA256 `24b86d0478e25c9c0d739a8fb7417fd0389abe78739c8d50e954ce25a0c5a2d8`
- Frozen O6 configuration `86269fa742e4e6a5855ba30fdef7bcbc5a30e4c3cdba2e43b54bbd1e2bbde2c6`
- O7 exclusion record `41508d81850f8d71ff1770e9003ab21329b0c380741af8950c12dee07129bcfc`

The O7 exclusion record identifies earlier versions of mutable project
documents. Compare hashes against archived, contemporaneous bytes. Record
unavailable evidence as unresolved. Preserve the original attestation.

## 2. Proposed chronology

1. Inventory all uses of actual outcomes for feature development, historical
   validation, model development, model selection, prior inspection and
   strategy development. Include failed trials and any later O7 inspection.
   Record both event time and the date the outcome became available.
2. Freeze the complete decision procedure before observing holdout outcomes.
   Record a time-stamped manifest of the model, registry, dependencies, feature
   implementation and order, universe rules, cost assumptions, score-to-action
   mapping, non-ML comparator, evaluation code and analysis plan. Preserve
   source bytes for relevant working files even when Git HEAD differs.
3. Prefer a fresh, separately approved prospective window after O7 review
   and the latest development exposure. No date is automatically eligible.
   If O7 results influenced a design choice, exclude those observations from
   independent testing. A simultaneous shared-window comparison would need
   prior approval, independent preregistration and isolation before access.
4. Fix the actual exchange calendar, start, end and session count before
   access. Reconfirm exclusion and independence at launch. If evidence is
   incomplete, inconsistent or stale, keep the holdout sealed.

No fitting or calibration applies to the frozen champion. Any tuning of a
threshold, scoring rule or feature definition belongs to development and
requires a new freeze before independent evaluation. Challenger work has
its own authorization boundary under O8-E.

## 3. Session alignment and leakage controls

For an ordered exchange schedule S, a signal at S[i] needs the five
subsequent scheduled closes S[i+1] through S[i+5]. Join on security identity
and session. A missing bar cannot shift the endpoint to a later observation.

- Use only features with source timestamps at or before the decision.
  Validate the availability of every required lookback observation, including
  the 252-bar high. A row count alone cannot establish session continuity.
- Reconcile all 20 ordered features with the frozen contract, including
  volume source, rounding and undefined ratios. Preserve original inputs.
  Block mismatched identities, nonfinite inputs and ambiguous action coverage.
- Keep the eligible opportunity inventory before observing outcomes. Record
  every missing input, quarantine, abstention and missing label separately.
  A later return, a 20-session availability test or a full-history row count
  must not determine the initial opportunity list.
- Preserve the intended label definition for review. The fifth close must
  exceed 103% of the base close and all five future closes must exceed 95%
  of the base close. Predeclare comparison precision and adjudicate historical
  floating-point differences before approving implementation.
- Purge a prior partition's example if any required outcome crosses its
  boundary or is unavailable at the next decision freeze. Check actual
  per-security endpoints. Predeclare any extra embargo separately.
- Under the proposed no-tail design, N scheduled sessions provide at most
  max(0, N-5) fully contained signal dates per security before missingness.
  Keep the last five signal dates in the inventory as structurally immature.
  With 120 sessions this would allow at most 115 such dates. This illustration
  does not set O8 duration or change O7 daily economic coverage.

## 4. Paired comparison and analysis

Freeze a single rule describing exactly how champion scores change selection
or sizing. Compare the resulting strategy with the same non-ML rule without
that intervention. Keep eligibility, decision times, capital, execution
assumptions, benchmarks, costs and restrictions identical. Preserve dates
where only one arm trades. Missing scores, fallback benchmark values and
unavailable valuations require explicit treatment before evaluation.

| Analysis | Proposed outputs |
|---|---|
| Prediction | Class prevalence, score coverage, ROC-AUC, precision-recall summary, calibration and Brier score. Report precision, recall and F1 only at a prefrozen threshold. |
| Incremental economic value | Paired daily net return difference between the two arms, with costs, drawdown, turnover, exposures and trade counts for each. |
| Reliability | Missingness by cause, quarantines, score availability, source delays and drift. Separate these from performance claims. |

Proposed primary economic estimand is mean paired daily net return difference.
Report uncertainty using a preregistered method that retains cross-sectional
dependence within a session and serial dependence across sessions, including
overlapping five-session labels. Do not treat stock rows as independent.
Approve sample adequacy, primary endpoints, inference parameters, multiplicity
treatment and decision margins before access. O7 statistical settings do not
automatically become O8 approval criteria.

## 5. One-time review and enforcement

Use a versioned, immutable evaluation identifier. Record authorized access
and consumption before outcomes are revealed. Refuse re-use after a failed
or partial reveal. An audited deterministic replay of an identical frozen
report supplies reproducibility evidence only. It adds no independent sample.
No favorable early stopping, selective extension or outcome-driven changes.

| State | Required response |
|---|---|
| Design incomplete, prior exposure unknown, authorization absent or dataset withheld | Block access and record why. Current state. |
| Eligible design independently reviewed and explicitly authorized | Only the separately scoped O8-D procedure may proceed. |
| Data insufficient or outcome unavailable after authorized access | Record the limitation under prefrozen rules. No imputation or automatic extension. |
| Completed comparison | Preserve results for independent review and O8-G governance. No automatic promotion or rollback. |

## 6. O8-C synthetic controls and remaining requirements

The initial validation design and future protocol require a new independent
period, documented model identity, matching comparisons and explicit gates.
The existing prospective validator requires MODEL_INDEPENDENT. It validates
the baseline without granting approval. The separate comparison declaration
does not alter that protocol or insert a model into the frozen O7 workflow.

research_champion_design.review_design extends the structural review with
declared identity, chronology, six category cutoffs, a separate post-O7
window, prior use conflicts and paired opportunity checks. The proposed
post-O7 rule requires preparation no later than freeze, a freeze after the
O7 window, and reconfirmation between freeze and the first scheduled date.
Require a declared prior-outcome cutoff covering at least the O7 end date.
A category with missing ranges blocks this conservative fixture design.

The 252-row warm-up and evaluation schedules use caller-supplied weekdays.
An opportunity means a pre-outcome security identifier in a session. Empty
sessions stay on the schedule. Paired inventories are synthetic examples
for later reconciliation, not a frozen list of future constituents.
No label is observed. Horizon dates only describe potential maturity.
The O8-B source and feature checks remain separate prerequisites.

The preflight script reads and hashes the historical candidate and inspects
training code. It cannot establish row-level independence and is not run.
Its existing untracked working copy stays outside this change.

Fingerprints compare supplied inputs to caller-held anchors. They do not
establish the authenticity or completeness of a history, prove that a
declaration was made before access, or enforce single use across invocations.
A real evaluation would require independently preserved source and time
evidence, an approved exchange calendar, access controls, a persistent
consumption record and verification of the actual paired observations.
The fixture history check rejects declared prior uses only.

All dates, thresholds and fingerprints created by tests are illustrative.
No O8 holdout is selected. No predictive or economic threshold is adopted.
Design review and O8-D authorization remain outstanding.
