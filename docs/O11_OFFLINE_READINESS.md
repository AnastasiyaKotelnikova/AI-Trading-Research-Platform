# O11 offline readiness and independent audit preparation

O11-A through O11-E are represented by the requirement inventory in
`app/research_o11_offline.py`. This is a manual synthetic review only.
The O10 restore interface replays existing O8/O9/O10 checks; no execution
path or risk controller is duplicated. Retain expected digests separately.
A digest verifies consistency, not independent provenance. All operational
requirements remain unverified even if every synthetic declaration is true.

## Independent audit evidence required

- A: owner-approved real capital limits, independently tested enforcement and financial calculations.
- B: broker permission evidence, protected execution path, reconciliation and legal review.
- C: independent emergency shutdown, storage-failure recovery and externally anchored audit history.
- D: actual O7 economic, O8 model, O9 paper and O10 automation dispositions; independent software/security review.
- E: separate explicit owner authorization after all prerequisites are reviewed.

For each requirement the independent reviewer must retain the reviewed version,
source evidence, test procedure, findings, unresolved exceptions and signed disposition.
No actual evidence, independent audit, broker qualification or launch authorization
is established by this package. No real capital amount is approved.

## Future-Only O7 and O10 offline reconciliation V1

The O11 inventory and its original O10 restore call remain unchanged.
For O11-D, app/research_o10_o7_v1.py separately reviews the O7 synthetic
chain. This record supplies neither economic acceptance nor automation
qualification. The O9 synthetic recovery review does not establish actual
paper trading approval or results. O11-A through O11-E remain blocked.

Use prepare_source with supplied synthetic roster inputs, response pages,
a retained bundle pin and a separately pinned ledger. It reuses the existing
acquisition assembler. Preparation alone cannot clear quarantine. Use the
O7 workflow V1 reconciliation, missing record and append procedures described
in O7_WORKFLOW_V1.md. Keep the original anchors and bytes separately.

Pass the O7 replay arguments excluding fixture_mode and execution_inputs
as inputs to replay_history with fixture_mode=True. The adapter delegates
verification to O7 and Q4. A gap stays missing. A hold carries forward from
the affected window. A capture records fixture history only. The O10
backup_fixture and restore_fixture functions in this adapter compare the
review bytes and head against a fresh replay. They do not restore a database
or run the O8/O9 rehearsal. No scheduler, dispatch or ranking release.

The six integration cases in tests/test_research_o10_o7_v1.py cover the
fixture gate, execution override, both source anchors, missing-window
recovery and mixed history with a held transition. Timing and OCSP evidence
in the mixed fixture are simulated. Q2–Q5 remain open. Q6 is unapproved.
Observation remains 0/120. The O6 freeze, model_v33, retained evidence and
historical restrictions are unchanged. No operations are authorized.
