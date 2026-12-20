# O8-C | Proposed champion comparison

**Review copy for main cc56fdb. No dates, thresholds, or execution approved.**

## Question and intervention

Does replacing the order of already eligible momentum candidates with an
order based on the frozen model_v33 score improve daily net portfolio
returns under the same portfolio rules?

1. Generate one immutable pre-ranking opportunity inventory per session.
   Preserve the O6 common-stock universe, point-in-time identity, sector,
   price, liquidity, positive 20-session momentum and trend checks. Apply
   O7-A quarantine and any benchmark and open-position restrictions first.
   Record unavailable sessions and exclusions with reasons before outcomes.
2. Baseline sorts by descending unrounded momentum, then ascending symbol.
   The proposed comparison sorts by descending unrounded positive-class
   score, then descending unrounded momentum, then ascending symbol.
   Verify the class mapping to Successful_Trade=1. Use only the protected
   model_v33 artifact. Reject mixed units, percentage display values,
   rounding before ranking, missing or duplicate identities, nonfinite
   scores and values outside [0, 1]. A zero is valid only when observed.
3. Use the complete eligible list before position limits in both arms.
   Changing only exact momentum ties could yield identical portfolios even
   when the model distinguishes most candidates. No weight, score cutoff,
   calibration, historical predictor, feedback adjustment or fallback
   benchmark enters this proposed ordering.
4. Keep an opportunity when a score is unavailable. Flag its reason and
   block the primary comparison until the prespecified completeness rule
   is satisfied. Do not silently exclude the name from both arms, replace
   it, assign zero or drop the day. A genuinely empty eligible list is a
   valid no-entry session. Carry and value existing positions as usual.

The historical and scanner feature lists agree in order. The original
training precision and data lineage still require verification. Freeze
one point-in-time feature implementation and price basis before scoring.
Keep the 50-session baseline warm-up distinct from the champion's 252-bar
requirement. Do not retrospectively restrict the baseline to securities
with long histories. A coverage shortfall is a reported limitation.

## Economic comparison

Use two separate ledgers initialized to USD 7,000. Use the same verified
opportunity IDs, schedule, source evidence, costs, capital limits and
execution engine. Let subsequent holdings diverge through ranking and
the same portfolio constraints. Do not require identical executed trades.
Preserve five positions maximum, 20% per position, 90% exposure, 10%
cash reserve, 40% sector cap, 1% per-trade risk and 5% portfolio risk.
Apply next-open entry, 5% stop, 10% target and tenth-session close exit
with the entry session counted as one. Preserve all other approved O6
execution conventions, including same-bar stop priority and final-session
rules. Do not inherit the old five-session, 8% synthetic defaults.

Proposed primary statistic is the arithmetic mean of champion daily net
return minus baseline daily net return. A positive value favors the
champion. Pair dates before subtraction. Retain valid zero-return and
one-arm-only trading days. Do not impute valuations. Report the number
of dates, changed orders, changed holdings, turnover, costs, drawdowns,
exposure, trade counts, profit concentration and benchmark results.
Distinguish a zero difference with identical portfolios from evidence
that the model's probabilities lack predictive information.

Proposed uncertainty calculation uses a paired non-circular moving-block
percentile bootstrap of session differences, 95% two-sided intervals,
10-session primary blocks, 5 and 20 as sensitivity analyses, 10,000
replications and seed 42. Use one predeclared primary cost configuration
and report sensitivity results descriptively. These settings would reuse
the O6 statistical convention subject to separate O8 review. The existing
O6 function requires a fixed portfolio inventory. Never relabel SPY, QQQ
or another benchmark to represent the champion. Verify any shared
resampling implementation against synthetic known differences.

Before access, approve a minimum practical improvement delta, a minimum
sample and coverage plan, and risk guardrails. Under the proposed rule,
once eligibility and adequacy checks pass, a lower bound above delta
supports incremental value subject to risk review. An upper bound at or
below delta rules out an improvement above that margin under the plan.
Otherwise report inconclusive. Missing critical evidence blocks a verdict.
No result automatically authorizes trading, retraining or promotion.

## Predictive diagnostics

Evaluate the five-session target on the full pre-ranking opportunity
inventory with mature labels, including untraded candidates. The held-out
target is positive only when the fifth close exceeds 103% of the base
close and every next-five close exceeds 95% of that base. Resolve rounding
and adjustment semantics before access. Never substitute later bars for
missing sessions. Account for missing outcomes and the last five immature
dates separately. Economic valuations keep their own full schedule.

Report prevalence, score coverage, ROC-AUC, average precision, Brier score
and a calibration summary. Mark undefined metrics unavailable. Preserve
within-session dependence and overlapping outcomes in uncertainty work.
No probability threshold is selected from evaluation results. AUC does
not measure incremental net portfolio returns.

## Controls and implementation prerequisites

The O8-C review validates fixture declarations. It does not establish
real dates, verified history or access control. Preserve October 2026 and
keep O7 outcomes out of independent O8 testing. Require evidence that all
warm-up inputs were permitted and available. Record who could access each
outcome and when. Require independent history review, O7 disposition,
dataset approval, an untouched period, a single-use access record,
prefrozen analysis and intervention fingerprints, and separate O8-D
authorization before any actual scoring.

## Offline implementation boundary

The existing version comparison requires two models with predictions.
The baseline supplies no model probability. Keep that comparison separate.

The fixture checker binds the design report, score convention, shared
candidate inventory, ranking orders and supplied daily net fractions.
It checks a subset of O6 conventions and requires both ledgers to cite
the same execution specification. Fixture costs are illustrative.
The return row's order references that date's signal inventory for audit.
It makes no claim that these signals earned that day's returns.

These synthetic checks cannot establish real source timestamps, full score
precision, class mapping, upstream eligibility, executed holdings, fees,
predictive performance or the cause of any supplied return difference.
The two-block minimum only exercises the interval implementation.
A separate six-portfolio synthetic calculation checks numerical agreement
with existing moving-block code. No benchmark is replaced by the champion.
