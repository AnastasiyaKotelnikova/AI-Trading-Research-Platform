# AI Trading Research Platform roadmap

## 2026-12-30 | Q3-Q5 recovery evidence

| Gate | Evidence retained | What remains open |
| --- | --- | --- |
| Q3 | [Quarantine reconciliation](Q3_Q5_QUARANTINE_RECONCILIATION_V1.md) | Establish dated prior use, label dependencies, source identity and holdout exclusions |
| Q4 | [November inventory](Q3_Q5_NOVEMBER_RECOVERY_REVIEW_V1.md) | Verify contemporaneous roster, prices, availability, classification and corporate actions |
| Q5 | Prior 13/13 configuration match | Reconcile 50 warmup sessions and 49 common rows per asset after applicable evidence becomes available |

The [Recovery roadmap](Q3_Q5_OFFLINE_REMEDIATION_ROADMAP_V1.md) sets priorities. The linked follow-ups supersede its pending
file-identity and membership comparisons only. Q3 and Q4 evidence can be
reviewed in parallel. Q5 depends on applicable Q2-Q4 evidence. Preserve
the conditional calendar and require separate Q6 approval. No backfill.

## 2026-12-30 | Q2-F4-F feasibility decision

| Work | Disposition |
| --- | --- |
| Q2-F4-A through F | Offline comparison complete. See the [F4-F decision](Q2_F4F_FEASIBILITY_DECISION_V1.md). |
| Q2 native evidence | Blocked pending new evidence and separate authorization. |
| Q3 through Q5 | Open. Preserve history, integrity and prestart requirements. |
| Q6 | Unapproved. No launch or observations. |

The earlier F3 milestone remains valid. No schedule change or backfill.

## 2026-12-30 | Q2-F3 offline acceptance

| Milestone | State | Remaining condition |
| --- | --- | --- |
| Q2-F3 restricted [Q1 V2](Q1_OPERATIONAL_TIMING_POLICY_V2.md) | Offline implementation complete at `132ba74` | Retain 19 passing tests and 10 subtests as synthetic evidence |
| Q2-F4 native evidence | Blocked | Justify clock uncertainty and obtain separate approval before acquisition |
| Q3 through Q5 | Open | Resolve history, data integrity and prestart requirements |
| Q6 | Unapproved | Separate owner decision after substantive gates |

The F2 proposal decision is complete for offline work. No launch, backfill
or calendar change. Observation 0/120. Budget USD 0.


**29 December 2026 | O7-A in progress | Q2 next | 0 of 120 sessions**

The offline timing policy passed all 19 synthetic tests. The next decision is
whether the available timestamp, revocation and receipt evidence qualifies for
restricted personal research. Observation has not started. Prospective returns
and the incremental value of model_v33 remain unknown.

## Before the first observation

| Step | Status | Evidence or decision needed |
| --- | --- | --- |
| Q1. Timing policy | **Complete offline** | [Policy V1](Q1_OPERATIONAL_TIMING_POLICY_V1.md) integrated at `3867822`. All five committed files verified. |
| Q2. Native timing | **Offline reviewed / blocked** | Match the capture, signed timestamp, OCSP evidence and independent receipt to the same binding. Document any gaps. |
| Q3. Historical independence | **Offline reviewed / blocked** | Confirm development history, holdout exclusions and the eligibility of indicator initialization data. |
| Q4. Point-in-time integrity | **Offline reviewed / blocked** | Confirm identity, availability and corporate-action treatment for each applicable security and session. |
| Q5. Option B prestart | **Offline reviewed / blocked** | Recheck the conditional calendar, data permissions, configuration freeze and remaining technical prerequisites. |
| Q6. Restricted Level 1 | **Not approved** | Record a separate owner decision before any prospective collection. |

**Q2 evidence reopening conditions.** Review existing local evidence offline. A signed timestamp
alone cannot establish independent receipt. If evidence is missing, record the
gap. No external submissions, late acceptance or backfill are approved.

## Progress against the original plan

| Phase | Completed work | Remaining milestone |
| --- | --- | --- |
| O4. Market data | Alpaca Basic conditionally accepted | Confirm eligibility for the intended prospective use. |
| O5. Integration | Offline provider, integrity, universe, signals, simulated execution, evidence, benchmarks and economic assessment integrated | Demonstrate the workflow on eligible prospective observations after approval. |
| O6. Configuration | Strategy and provisional execution costs frozen | Preserve the freeze and holdouts. Document any approved amendments separately. |
| O7. Prospective evaluation | O7-B monitoring implemented offline. Q1 timing checks accepted. | Finish O7-A qualification, then collect authorized observations and assess net returns, risk and benchmark comparisons. |
| O8. Champion revalidation | Evaluation methodology and offline checks prepared | Compare model_v33 with the non-ML strategy on eligible data. No automatic retraining or promotion. |
| O9. Paper trading | Synthetic cycle, ledger, reconciliation and Scanner Desk views implemented | Obtain required approvals and audit before operational paper trials. |
| O10. Automation | Offline integration and recovery preparation completed | Demonstrate operational controls and obtain separate production approval. |
| O11. Live readiness | Offline readiness assessment prepared | Resolve outstanding safety and audit requirements. Live trading remains disabled. |

## Evaluation schedule and constraints

The Option B window of **14 January to 8 July 2027** is conditional. A missed
start requires a new decision. The plan calls for a quality and risk review
at 60 sessions and an initial economic evaluation at 120. No early acceptance
based on favorable returns. An inconclusive result is possible. The O8 validation
policy has separate checkpoints at 120, 240 and 480 sessions.

The budget remains **USD 0**. No operational collection, training, promotion,
production scheduling, broker access, paper trading or live trading is authorized.
The independent audit requirements for later activities remain in force.

## Supporting records

- [Project status](PROJECT_STATUS.md) and [current handoff](CHAT_HANDOFF.md)
- [Segmented development plan](SEGMENTED_DEVELOPMENT_PLAN.md) and [experiment log](EXPERIMENT_LOG.md)
- [Previous roadmap preserved at df93aa9](https://github.com/AnastasiyaKotelnikova/AI-Trading-Research-Platform/blob/df93aa950e395e133dee5157535fe44adab09306/docs/ROADMAP.md)

For the previous version offline, run `git show df93aa9:docs/ROADMAP.md`.

## 2026-12-30 | Consolidated qualification review

Available Q1-Q5 offline reviews are complete.

See [consolidated launch blockers](Q_PHASE_LAUNCH_BLOCKERS_V1.md).

Q2-Q5 remain open and blocked.
Q6 remains not approved.

Resume affected qualification work only when
materially new evidence or an approved requirement
change justifies it.

No operational authorization or calendar amendment.
Observation: 0/120. Budget: USD 0.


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

The offline Option B V2 adapters are available. Native timing, historical independence, point-in-time integrity and prestart qualification remain open.

[Offline acceptance record](Q2_D2_OPTION_B_V2_CLOSURE.md)
