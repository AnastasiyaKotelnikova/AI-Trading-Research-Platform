# AI Trading Research Platform

<!-- q1-offline-3867822 -->
## 2026-12-29 - Q1 offline checkpoint

### Progress against the original sequence

O4 ended with conditional provider acceptance. O5 integration and the O6 freeze
are in place. The active milestone remains O7-A. The [Q1 to Q6 steps](ROADMAP.md)
are preparation for that milestone. Q1 offline checks are complete.

O7-B monitoring and O8 to O11 offline components were prepared ahead of their
operational milestones. Preserve the original decision sequence. Actual observations,
economic assessment, model comparison, operational paper trials and readiness
decisions each require their own evidence. No observation has started.

Earlier entries below describe previous checkpoints. The update above takes precedence for current progress.

# Segmented Development Plan

Version: 1.0
Purpose: Permanent master plan for short, independently managed development chats.

## 1. Development Workflow

Development is divided into phases, segments and individual chat sessions.

Each chat should ideally contain:
- One clearly defined objective.
- One to three related execution steps.
- Exact PowerShell commands or complete Python files when required.
- Acceptance criteria and actual results.
- An updated CHAT_HANDOFF.md checkpoint.

Target: approximately 5–15 messages per chat where practical.
This is a working target, not a reason to stop unfinished validation.

The local project documentation is the permanent source of truth.
ChatGPT memory and previous conversations are not authoritative project records.

## 2. Accepted Engineering Baseline

The existing engineering development cycle is complete.
Completed engineering milestones must not be restarted without material evidence of a defect.

Previously recorded engineering baseline:
- Cumulative accepted engineering tests: 1,869.
- Market-data infrastructure: engineering complete.
- Scanner and indicators: engineering complete.
- AI and ML infrastructure: engineering complete.
- Backtesting infrastructure: engineering complete.
- Portfolio and risk management: engineering complete.
- Model governance and monitoring: engineering complete.
- Synthetic paper-trading infrastructure: engineering complete.
- Research dashboard: engineering complete.
- Engineering closure checkpoint: LOCAL-ENGINEERING-CLOSURE-32A4D17EFFD9.

These are historical acceptance records, not claims of a newly executed full test suite.

The current project objective is operational qualification and validation,
not rebuilding completed engineering infrastructure.

## 3. Operational Roadmap

| Phase | Objective | Status at plan creation |
|---|---|---|
| O1 | Market-data diagnostics | Complete with restrictions |
| O2 | Economic validation readiness | Assessment complete |
| O3 | Operational research contract | Approved |
| O4 | Market-data provider qualification | Current phase |
| O5 | Operational research integration | Pending |
| O6 | Research configuration freeze | Complete (conditional research design) |
| O7 | Prospective economic validation | Pending |
| O8 | AI/ML champion revalidation | Pending |
| O9 | Controlled paper trading | Pending |
| O10 | Operational automation | Pending |
| O11 | Live trading readiness | Deferred; separate authorization |

The current recorded development position in the supplied planning baseline is O4.3.1.
Verify the latest repository checkpoint before treating that position as current.

## 4. Phase O4 — Market-Data Provider Qualification

Objective: Establish a reliable, legally usable, zero-cost market-data source.

Segments:
- O4-A: Alpaca account and Basic subscription verification.
- O4-B: Data licensing, storage and usage permissions.
- O4-C: Limited API technical qualification after authorization.
- O4-D: Historical coverage, completeness and freshness.
- O4-E: Corporate actions, splits, dividends and ticker identity.
- O4-F: Final provider qualification decision.

Completion gate:
Provider suitability established, or limitations formally documented
and an alternative selected.

Restrictions:
- No paid subscriptions without explicit approval.
- No account creation or provider contact without authorization.
- No API requests, downloads or external spending without authorization.
- Preserve the $0 external-service budget.

## 5. Phase O5 — Operational Research Integration

Objective: Connect completed research infrastructure to qualified market data.

Segments:
- O5-A: Provider integration.
- O5-B: Operational data-integrity gates.
- O5-C: Point-in-time research-universe eligibility.
- O5-D: Operational strategy signal generation.
- O5-E: Realistic simulated trade execution.
- O5-F: Persistent, independently anchored evidence.
- O5-G: SPY, QQQ, cash, liquidity and random benchmarks.
- O5-H: Bootstrap confidence intervals and economic assessment.
- O5-I: Operational research dashboard and charts.
- O5-J: Final integration acceptance.

Completion gate:
All integration requirements accepted with reproducible evidence.
Reuse existing accepted modules. Do not rebuild completed infrastructure.

## 6. Phase O6 — Research Configuration Freeze

Objective: Establish a fixed, reproducible experiment before profitability evaluation.

Segments:
- O6-A: Strategy and portfolio configuration.
- O6-B: Approved economic acceptance thresholds.
- O6-C: Transaction costs and benchmark rules.
- O6-D: Fixed prospective evaluation calendar.
- O6-E: Configuration fingerprints and formal experiment approval.

Completion gate:
Configuration is documented, fingerprinted, reproducible and approved.

The existing 12 approved policies remain the foundation.
Do not reconsider them without material evidence or explicit user request.

## 7. Phase O7 — Prospective Economic Validation

Objective: Determine whether the strategy demonstrates credible economic value
using previously unseen market observations.

Segments:
- O7-A: Authorized prospective observation launch.
- O7-B: Collection monitoring and evidence integrity.
- O7-C: 60-session interim quality and risk assessment.
- O7-D: Extended observation through 120 trading sessions.
- O7-E: Returns, drawdown, profit factor and cost assessment.
- O7-F: Confidence intervals and benchmark comparisons.
- O7-G: Economic decision: accept, reject or inconclusive.

Completion gate:
The predefined evaluation protocol is completed and independently assessed.

Rules:
- No early stopping because results look favorable.
- No retrospective threshold optimization.
- Do not substitute historical or synthetic observations for future observations.
- Actual collection requires explicit authorization.
- Calendar time cannot be replaced by additional coding.

## 8. Phase O8 — AI/ML Champion Revalidation

Objective: Establish whether AI improves the validated research strategy.

Segments:
- O8-A: model_v33 provenance and compatibility audit.
- O8-B: Dataset eligibility, labels and leakage protection.
- O8-C: Chronological independent validation design.
- O8-D: Authorized champion predictive and economic evaluation.
- O8-E: Separately authorized challenger research.
- O8-F: Champion versus challenger versus non-ML comparison.
- O8-G: Formal model governance decision.

Completion gate:
Reproducible evaluation and documented governance decision.

Restrictions:
- Protect the existing champion artifact and registry.
- No automatic retraining.
- No champion promotion, replacement or rollback without explicit authorization.
- Do not confuse predictive metrics with economic profitability.

## 9. Phase O9 — Controlled Paper Trading

Objective: Establish realistic broker-connected operational behavior
without risking actual capital.

Segments:
- O9-A: Paper account and broker configuration.
- O9-B: Order lifecycle and reconciliation integration.
- O9-C: Position sizing and portfolio capital protection.
- O9-D: Separately authorized paper-trading launch.
- O9-E: Execution and portfolio performance monitoring.
- O9-F: Operational acceptance decision.

Completion gate:
Documented operational readiness and separately authorized paper operation.

Synthetic testing does not establish broker-connected paper-trading readiness.
Paper trading is not live trading.

## 10. Phase O10 — Operational Automation

Objective: Make the platform increasingly autonomous while maintaining control.

Segments:
- O10-A: Daily research scheduling.
- O10-B: Data freshness and provider failure monitoring.
- O10-C: Model performance and drift monitoring.
- O10-D: Controlled challenger and retraining governance.
- O10-E: Automated dashboard and reports.
- O10-F: Recovery and backup automation.
- O10-G: Reliability and unattended-operation acceptance.

Completion gate:
Documented reliability, recovery, monitoring and authorization controls.

No production scheduling or unattended execution without explicit authorization.

## 11. Phase O11 — Live Trading Readiness

Objective: Determine whether the system is sufficiently reliable for real capital.

Segments:
- O11-A: Final capital and operational risk review.
- O11-B: Broker production execution readiness.
- O11-C: Emergency controls, kill switch and failure recovery.
- O11-D: Technical and economic deployment review.
- O11-E: Final explicit authorization decision.

Completion gate:
All technical, economic, operational, legal and risk requirements reviewed.
Live trading remains optional and requires separate explicit user authorization.
Passing a readiness assessment never grants trading authorization automatically.

## 12. Mandatory Development Control Protocol

Every development chat must follow:

PROJECT POSITION:
- Latest verified Git commit and branch.
- Current local Git status.
- Relevant authoritative documentation.
- Latest accepted checkpoint.
- Current blocker and authorization boundary.

NEXT ACTION:
- Existing verified roadmap step or segment.
- Objective and reason.
- Files affected.
- Expected result.

EXECUTION:
- Exact PowerShell commands.
- Complete code where required.
- Read-only preflight when state is unknown.
- No destructive or unrelated operations.

ACCEPTANCE:
- Explicit PASS, FAIL or BLOCKED.
- Actual command and test results.
- Evidence and files changed.
- Updated documentation and next checkpoint.

Never invent step numbers or claim unverified completion.
Do not repeatedly request readiness confirmation when authorization is already clear.

## 13. Permanent Safety and Preservation Rules

- No live trades.
- No brokerage order execution without separate explicit authorization.
- No paid services or external spending without approval.
- No external data collection without authorization.
- No production pipeline execution without authorization.
- No model fitting, retraining, promotion or deployment without authorization.
- Protect champion models, production data and historical experiment evidence.
- Do not use git reset --hard or git clean -fd.
- Do not use blanket git add .
- Do not commit or push without reviewing the exact changes and obtaining authorization.
- Never use /MIR or /PURGE for USB backups without approval.
- Preserve historical records and accepted engineering milestones.

## 14. Chat Handoff Procedure

At the end of every development segment:
1. Record the actual objective and outcome.
2. Record verified step numbers and checkpoint identifiers.
3. Record changed files and acceptance evidence.
4. Record unresolved blockers and authorization limits.
5. Identify exactly one next action.
6. Update docs/CHAT_HANDOFF.md.
7. Keep the handoff approximately 50–100 lines.
8. Ensure a new chat can continue without relying on previous conversations.

The master plan changes only when the roadmap or approved scope materially changes.
The chat handoff changes after every development segment.

## 15. Source-of-Truth Documentation

Existing project documents remain authoritative for their established purposes:
- PROJECT_STATUS.md
- ROADMAP.md
- DEVELOPMENT_RULES.md
- ARCHITECTURE.md
- AI_PROJECT_MEMORY.md
- MODEL_HISTORY.md
- EXPERIMENT_LOG.md
- CHANGELOG.md
- NEXT_CHAT_START_GUIDE.md
- SESSION_STATE.md
- OPERATIONAL_RESEARCH_CONTRACT.md, if present
- FINAL_ENGINEERING_HANDOFF.md

This plan organizes work; it does not silently supersede these records.
Conflicts must be reconciled against the latest verified evidence.

## 16. Plan Governance

Plan version: 1.0.
The phase and segment labels are organizational labels, not substitutes for
existing verified engineering or operational step identifiers.

No phase is automatically authorized merely because it appears in this plan.
Every operational action remains subject to its existing approval requirements.

## O4 Provider Qualification Closure - 2026-12-19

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

Current roadmap position:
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


## AUTONOMOUS-SAFETY-GOVERNANCE-2026-12-19

### Mandatory safety integration across existing operational phases

No new operational phase is introduced.

O7 - Prospective Economic Validation:
- Preserve the frozen research configuration.
- Maintain evidence integrity and applicable monitoring requirements.
- Do not interrupt prospective validation for unrelated development.
- Do not change observation methodology without governed review.

O8 - AI/ML Champion Revalidation:
- Reuse accepted model governance and monitoring components.
- Verify drift detection and controlled retraining recommendations.
- Establish independent promotion and rollback authorization.
- Preserve champion protection and reserved evaluation data.

O9 - Controlled Paper Trading:
- Verify independent risk and capital authorization.
- Enforce a single authorized execution path.
- Establish emergency shutdown and reconciliation.
- Verify protected policies, credentials and audit evidence.
- Complete applicable safety acceptance before paper execution.

O10 - Operational Automation:
- Verify process and operating-system permission isolation.
- Enforce restricted credentials and protected configuration.
- Verify unattended monitoring, failure handling and recovery.
- Prevent unauthorized model, policy and execution changes.
- Complete applicable safety gates before autonomous operation.

O11 - Live Trading Readiness:
- Require independent software and security review.
- Independently verify financial calculations and execution controls.
- Verify broker permissions and emergency shutdown.
- Require economic acceptance and explicit owner authorization.

Applicable protections must be accepted before the activity
they protect begins, regardless of phase placement.

Independent external audit remains mandatory before live trading.

Use DEVELOPMENT_RULES.md as the authoritative safety policy.

Do not create duplicate modules or repeat accepted test suites
without material evidence or a new acceptance requirement.

Current O7-A work remains unchanged.
No operational authorization is granted by this update.
