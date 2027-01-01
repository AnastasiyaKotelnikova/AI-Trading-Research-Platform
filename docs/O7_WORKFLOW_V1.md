# O7 consolidated offline workflow V1

Parent bdd3997. Personal, noncommercial synthetic scope. The existing fixed
roster path is unchanged. This module adds reconciliation and safe handling of
exceptions. It does not release an exception to the ranking engine.

## Inputs and replay

1. Use the existing V2 prestart context. Retain independently anchored sources
   by day starting with the final warmup day. Each entry contains the original
   Alpaca-format bundle and pin plus a separately retained ledger and
   expected_ledger fingerprint. Keep original bytes outside Git. Never derive
   an expected anchor from a replay. The fixture builder illustrates the schema.
2. Call research_o7_workflow_v1.reconcile in fixture mode with the context and
   sources available so far. Retain its report fingerprint and each window link.
   The existing V1 quarantine reviewer replays the original acquisition.
   The identity timeline uses asset IDs, issuer checks and dated declarations.
   Absence never releases a ticker. An observed change is not proof of its
   real effective date. Preserve explicit additions, absences and changes.
3. Supply complete detached coverage, original event IDs, verified synthetic
   event declarations, availability and all 50 adjusted closes per security.
   Original candidates remain unverified. Match event type, amount or ratio,
   payment and effective date. The original adjustment validator reconstructs
   factors. Compare raw OHLCV and effective event inventories by asset and
   session across overlapping windows. A later action may change earlier
   adjusted prices without rewriting the earlier decision. Unknown, missing,
   ambiguous, stale or inconsistent evidence cannot grant acceptance.
4. For a missing decision, use missing with the actual fixture time and that
   day's window link if available. Append with capture_session and no artifacts.
   The reason commits to the detached link or explicitly records no decision.
   Retain the original head. Never convert a completed gap to a capture.
   This is a new chain format for missing reasons. Keep older stores unchanged.
5. For supported captures use the existing first or rolling preparation and
   SQLite append with independent per-session link, plan and timing anchors.
   Call replay with the full evidence, original expected_head and expected_review.
   Use initial=None when the first signal is missing. The later, expected_links
   and proofs maps must account exactly for their applicable captures.
   A gap-only prefix can be reviewed. With captures, all 120 session records
   are required. O7 checks the original captured prefixes through Q4 and Q1
   before the derived Option B view. No proof or credit for a missing session.

## Disposition

A missing first decision with independently preserved first-window evidence can
precede a later fixture capture. Without the required window, only the gap
record is supported. No invented window, backfill or calendar shift.
Roster transitions, delisting declarations and actions place the affected
window on hold. No automatic restart, reassignment of positions, trading
adjustment or later capture through a hold. Conflicts raise an exception.
No execution inputs are permitted with a hold or without captures. Do not
interpret FIXTURE_REPLAY as eligibility, coverage or operational approval.

## Targeted acceptance and final offline assessment

15 new synthetic tests cover identity changes, absence and return, ticker reuse
with and without declared release, splits, dividends, adjusted prices, changed
event history, original bytes, timing, substitution, missing first decisions
and closed permissions. The integrated chain has one capture at sequence 2
and 119 gaps. Sequence 3 has a rename and split. It stays under review.
The positive timing route simulates TSA and OCSP responses. No cost suite
rerun, full-coverage claim or operational provider verification.

- Q2 remains open. The earlier V2 diagnostic covers a synthetic write only.
  Local receipt and UTC assumptions remain. All eight timing controls apply.
- Q3 remains open. Real historical non-use and eligibility require dated
  evidence by security. No historical source is excluded by this review.
- Q4 remains open. Reconciliation is implemented for synthetic evidence.
  Native provider coverage, ticker-effective dates, verified corporate actions
  and post-change ranking and position continuity remain unqualified.
- Q5 remains open. Preserve separately pinned 50-session windows, 49 shared
  rows, 51 dates, actual availability and the 57/60 and 114/120 gates.
- Q6 remains a separate owner decision. No approved operational dates.
  Preserve V1 quarantine, O6, historical evidence, holdouts, O8 and all
  economic and statistical rules. No operational collection, model access,
  training, prediction or trading. Observation 0/120. USD 0.

Next decision concerns the disposition of affected sessions and positions
before any native integration. No automatic release or additional service trial.
