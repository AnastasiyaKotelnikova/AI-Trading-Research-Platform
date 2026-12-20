# O8-C v1 | Offline validation policy

The owner approved the proposed policy for offline implementation, synthetic
acceptance, documentation and scoped Git closure at parent e5d4856. This record
supersedes pending policy language in the earlier O8-C drafts for this scope.
The original design and comparison helpers retain their standalone limitations.
The v1 wrapper applies the approved rules. O6, O7 and model governance remain unchanged.

Canonical policy SHA-256 via protocol_fingerprint

`941d8095c619089669ff99925f79b530d9b66d36e5dd2655f9b93d62ff3550d1`

## Design and evidence

Keep model_v33 frozen. Compare its raw probability ranking with the non-ML
momentum strategy on the same eligible universe before portfolio limits.
Apply the same approved execution costs and all capital protections.
Keep October 2026 sealed. Use only a fresh independent post-O7 prospective
window. No holdout reuse, early stopping, selective extension, threshold
tuning or retrospective optimization. Record consumption before any reveal,
including partial access. A replay supplies no new independent observations.

The fixture entry point review_policy requires fixture_mode=True, the v1
JSON object, a synthetic bundle and a caller-held fingerprint of that bundle.
See the integrated test factory for the complete input format. Gates represent
hypothetical conditions only. A hash binds bytes or canonical values and cannot
prove prior registration, trusted time, access control or external independence.
History counts declare at least 252 bars for every candidate. Real continuity,
input lineage, eligibility, costs, risk compliance and score origin remain
unverified. Turnover inputs and daily net returns are supplied fixtures.

## Requirements and conventions

- Require at least 120 scheduled sessions, 114 captures per 120 and paired
  valuations on every date. Interpret 114/120 as a 95% floor if a longer
  schedule is prospectively specified. No dates or extension are approved.
- Preserve explicitly missed sessions with reasons and no candidates.
  Require all scores and every mature five-session label. Keep immature
  dates in score coverage. Require 1,000 mature labels and 100 per class.
  Report ROC-AUC, average precision, Brier score and ten-bin calibration
  descriptively. No predictive cutoff enters the economic decision.
- Require a separate power and adequacy review before freezing the sample.
  Counts alone cannot establish adequacy. Account for serial dependence,
  overlapping labels and same-session clustering.
- Use the mean paired daily net return difference, champion minus baseline.
  Use a 95% non-circular moving-block percentile interval, primary length 10,
  sensitivity lengths 5 and 20, 10,000 replications and seed 42.
  Sensitivities cannot change the verdict. Compare bounds rounded to 15
  decimal places in fractional units to suppress floating-point noise.
- Measure maximum drawdown as a positive peak-to-trough loss from compounded
  net returns, including initial capital. Compare champion minus baseline.
  Sum session turnover fractions on the same basis for both arms. Zero
  baseline turnover makes the relative test undefined and prevents acceptance.

## Decision order

1. BLOCKED for failed independence, integrity, eligibility or permission checks.
   Contradictory records and invalid anchors fail closed. A missing required
   record differs from an explicitly declared data gap.
2. REJECT for a verified additional drawdown above 2 percentage points or
   turnover more than 25% above baseline. Equality is allowed. A verified
   breach takes priority over inadequate sample counts. Incomplete score
   or return inputs prevent the paired replay and risk verification.
3. INSUFFICIENT_EVIDENCE for incomplete coverage, inadequate counts, undefined
   relative turnover, unavailable interval or failed adequacy review.
4. ACCEPT only when the primary lower bound exceeds 0.0002 per session.
   REJECT if the upper bound is at or below 0.0002. Otherwise INCONCLUSIVE.

## Offline acceptance and handoff

36 new checks passed before installation. O8-C totals 123, O8 totals 203
and O7 plus O8 totals 568 cumulative engineering checks. No prior suite was
rerun. Synthetic decisions have no operational effect.

O8-C offline engineering is closed. O8-D remains blocked. Require independent
O7 disposition, eligible data, an independent exposure and holdout audit,
a dated freeze after adequacy review, verified controls and separate
authorization before actual evaluation. No dataset approval, real scoring,
collection, model changes, trading, deployment or observation start.
