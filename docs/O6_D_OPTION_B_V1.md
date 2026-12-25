## Option B v1 conditional calendar

XNYS 2027-01-14 through 2027-07-08. Interim 2027-04-12.
Minimum 57/60 and 114/120. Original O6 freeze and examples preserved.
See docs/O6_D_OPTION_B_V1.json. No observation or trading authorized.

Pre-start window 2026-11-02 through 2027-01-13. No October dates.
Previously inspected November and December history is restricted to
point-in-time indicator initialization. Holdout and independence rules prevail.
Session eligibility cannot establish actual availability or independent receipt.
Independent dates, history eligibility and operational binding remain pending.
No launch, extension, backfill or model training. Missed start needs new approval.
Budget USD 0. Economic acceptance remains unestablished.
Amendment SHA256 276a3a1f7a4f3b33a677203d13114cac16ce1d2451aa234e322afbb26e76900f

## 2026-12-24 - Option B synthetic history replay

Windows acceptance used two synthetic symbols with 50 sessions each.
One session persisted in temporary SQLite storage and replayed twice
with identical results. Separate JSON declarations were restored and
checked against the original digest. Temporary evidence was removed.

- Rolling windows 9/9. Historical input rejections 8/8.
- Purpose and timing rejections 5/5. Missing classification rejected.
- Pre-capture rejections 7/7. Replay rejections 6/6.
- History fingerprint 02156468caf63145de1e4f7f85ceea9d8a63bc97d69c273ec4a4404510114063
- Replay fingerprint 638fa412d00627ea3882aba93339b44fd22477260b268e3cd13634a8579c0bb4

The explicit capture_option_b and replay_option_b functions in
app/research_option_b_history.py use caller-supplied declarations
and a digest. Legacy routes remain unchanged. Independent evidence
and durable retention of declarations remain open. The original
freeze and conditional calendar are preserved. No operational
authorization, observation, training, promotion or trading. Budget USD 0.

## Option B synthetic configuration binding v1

Native reconstruction passed for January 14 through July 8, 2027.
All 22 altered manifest fields were rejected. Nine authority and status checks passed.
The original O6 engine and frozen records are unchanged.

Manifest in docs/O6_OPTION_B_SYNTHETIC_BINDING_V1.json

Binding fingerprint
0788bcc9c8419fcd35e1278fdda461df75eeebc88318c6b0603d88bdd404f645

Scanner Desk checks the manifest against the freeze, amendment and schedule verification.

The synthetic configuration preserves the original strategy,
execution assumptions, uncertainty requirements and random seeds.
Operational data-contract qualification remains outstanding.
Observation off. No collection or trading authorized.

## Option B Fidelity synthetic portfolio adapter v1

The permanent Option B Fidelity portfolio adapter was
accepted against the existing synthetic execution engine.

Implementation
- app/research_option_b_fidelity.py
- tests/test_research_option_b_fidelity.py

Conditional evaluation calendar
- Start 2027-01-14
- Interim 2027-04-12
- Final 2027-07-08
- Fixed evaluation inventory of 120 sessions

Targeted synthetic acceptance
- Native execution scenarios 4/4 PASS
- Distinct scenario fingerprints 4/4 PASS
- Configuration rejection 11/11 PASS
- Fee tampering rejection 6/6 PASS
- Authorization restrictions PASS

The primary execution assumption remains 10 bps per side.
Sensitivity scenarios remain 5, 10, 25 and 50 bps.
The provisional Fidelity sell assessment remains unchanged.

Option B binding fingerprint
0788bcc9c8419fcd35e1278fdda461df75eeebc88318c6b0603d88bdd404f645

Fidelity configuration fingerprint
afc8c36b7c8c56ecfe035b3d638cd6fd28cb1e02129f9179d30f45493afad76d

The adapter verifies synthetic portfolio execution and fee
accounting. Its summary fingerprint covers the summary only.

End-to-end evidence replay, matched benchmark integration
and Option B economic assessment remain outstanding.

Actual regulatory fee qualification and empirical execution
cost calibration remain unresolved.

Original freeze and protected implementation preserved.
Operational authorization remains disabled.
Observation clock remains unstarted.
No market-data acquisition, model training, promotion,
broker connection, paper trading or live trading authorized.
Budget USD 0.

## Option B evidence-bound synthetic pipeline v1

Option B synthetic evidence replay, Fidelity execution,
matched benchmark comparison and economic assessment
integration completed.

Engineering acceptance
- Synthetic evidence generation 120/120 PASS
- Execution and history rejection 9/9 PASS
- Four execution-cost scenarios PASS
- Twenty random benchmark seeds per scenario PASS
- Six portfolio comparisons per scenario
- Economic assessment rejection 5/5 PASS
- Native synthetic pipeline PASS
- Temporary evidence cleanup PASS

Conditional research calendar
- Start 2027-01-14
- Interim 2027-04-12
- Final 2027-07-08

Execution fingerprint
bd6cecf40ec6a94a0b5fca53baa2c3e3568929d925e8ae20bb2d1376f56b1dfd

Report fingerprint
c5787b7958c258007ebafab5782d247c5a9de4d79cba9964fe97d1ea0c635154

Synthetic rule decision: FAIL
Operational decision: NOT_EVALUABLE_OPERATIONALLY

The negative synthetic economic decision is preserved.
No economic acceptance or profitability claim is established.
No strategy thresholds or frozen configurations were changed.

The integration uses synthetic O5-D research evidence.
Independent historical verification and external receipt
timing remain outstanding.

Actual regulatory fees and empirical execution costs
remain unresolved. Independent external audit and separate
operational authorization remain mandatory.

Observation clock remains unstarted.
Market-data acquisition, model training, promotion,
broker access, paper trading and live trading remain disabled.
Budget USD 0.

Implementation reference
docs/OPTION_B_SYNTHETIC_PIPELINE.md
