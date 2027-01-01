# Future-Only O7 | Q3-Q5 offline review, 2027-01-01

Source checkpoint `c0ebd4ff7560ff758ca750e4134185f3e299af64`. Personal, noncommercial use.
This review records implementation boundaries and evidence gaps. It changes no gate.

## Q3 | Development history

The [owner statement](Q3_O7_OWNER_RECONFIRMATION_V2.json) reconfirms
2026-12-19 through the statement on 2026-12-31. It does not cover later
activity or certify any security. Reconfirm at launch and whenever usage changes.
The cutoff must precede the first warmup session. No dates are approved here.

| Dependency | Static finding | Remaining evidence |
|---|---|---|
| Direct | The frozen strategy is model independent. The reviewed signal function uses supplied price and volume rows. No champion or training dataset is a required argument to that formula. | Identify every actual input by source version, security, session, availability and permitted purpose. Establish complete inventory and disjointness from prior use. |
| Indirect | The formula cannot establish how the roster, adjustments, classification or prior research choices were selected. | Trace upstream sources, inspection, selection and derived inputs. Flag conflicts and unknowns individually. |
| Five observations | No forward five-observation target is consumed in the inspected signal formula. | For potentially shared history, verify actual origin, five-observation endpoint and intervening inputs against the run and partition. |
| Twenty observations | Momentum uses the close 20 sessions earlier. The historical forward shift could affect dataset inclusion even without a direct date match. | Trace actual ordered rows through the twentieth observation and all intervening inputs. Never substitute exchange-day arithmetic. |

The path inspected is research_alpaca_q4_v1.prepare through
research_evidence_integration_v2.prepare, research_signal_integration.generate_research_signals
and research_prospective_signals.generate_prospective_signals. The latter checks
availability by decision, computes trailing momentum, SMA20, SMA50 and liquidity.
The labels in research_option_b_security_history_v2 are independence and holdout
declarations. They do not establish historical training-label lineage.

The V2 prestart validator accepts synthetic declarations for direct, indirect,
label_5 and label_20. A supplied ABSENT flag and digest do not prove absence.
No source is excluded by this review. Missing records remain UNKNOWN.
The nine no-match symbol searches establish only the search result. Preserve
the 261 tags, 25 reconstructed and six held histories, 16,408 unresolved test
dates and October holdout findings. Resume targeted recovery only for new
evidence or a specific unresolved dependency. No broad historical rerun.

## Q4 | Source evidence and the engineering boundary

The inspected Alpaca bridge requires sequence 1, fictional SIMA/SIMB listings,
two anchored acquisitions, a 20-minute safety delay and explicit no-event
declarations. It checks pagination and shared bar consistency. Its replay
accepts only first-signal proofs. General Q4 sequence support does not extend
this adapter to later provider sessions. Empty pages do not establish coverage.
The bridge retains V1 quarantine and does not establish provider authenticity.

Before relying on a native route, identify or supply a separately authorized
path for dated roster changes, delistings, ticker lineage, classification,
original prices, revisions, action and adjustment evidence, availability and
subsequent sessions. Bind each decision to the same SQLite chain and applicable
Q2 proof. Preserve missing-session handling. Never relax the fixture gates.
The historical 25 absent sessions affecting 33 windows and the November 12
membership gap remain unresolved for affected uses. All 17,081 rows stay quarantined.

## Q5 | Two stages

1. After the final warmup close and before the next open, verify 50 authorized
   sessions per security. Retain the independently anchored prestart window.
   FIRST_SIGNAL_PENDING does not establish continuity.
2. After the first signal close, independently anchor its 50 rows and compare
   all 49 shared rows exactly across 51 distinct sessions, including source
   references and prior-use declarations. Reconcile roster changes explicitly.
   The fixture match has no operational effect.

Reconfirm current permission, governing configuration, technical readiness and
applicable Q2-Q4 findings before use. No repeat of prior 13/13 checks here.
The 120-session O7 rules and 57/60 and 114/120 coverage gates remain. O8 is
separate. No shared warmup approval. No economic or statistical changes.

## Disposition

Q2 V2 diagnostic passed under local assumptions. Native timing remains open.
Q3 independence, Q4 native integrity and Q5 actual continuity remain open.
Q6 unapproved. No calendar, backfill, collection, model use, training,
prediction, ranking, observation or trading authorization. 0/120. USD 0.

Next offline decision: locate any existing native path for later sessions and
map its evidence inputs before proposing code. Do not infer repository-wide
absence from the reviewed subset. No additional timestamp trial indicated.

## Sources

[Applicability](Q3_Q5_FUTURE_ONLY_O7_V1.md) | [Provenance](Q3_HISTORICAL_PROVENANCE_REVIEW_V1.md) |
[Recovery roadmap](Q3_Q5_OFFLINE_REMEDIATION_ROADMAP_V1.md) | [Timing record](Q2_DIAGNOSTIC_V2_ACCEPTANCE.md)

Retained metadata exports, SHA256 of supplied copies

- Label inventory `ba5daaa6f9013d7e6befe6a0af4fa9c37bad189bc2b7c1ef8a5b6b9bede6ea18`
- Targeted provenance `ec3c82e555c22ff3ac8fc48d7b0ffbb01af14b65674fb547b1e493cb67f207f9`
- Historical decision recovery `c79688a2af0a098b7968f49133a3cd540d3e1541d5789de2d1729d350903d158`
