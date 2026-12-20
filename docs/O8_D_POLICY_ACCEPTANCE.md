# O8-D Evaluation Policy Amendment

## Status

Offline implementation and targeted synthetic acceptance completed.
Operational configuration freeze and execution remain blocked.

## Policy lineage

- Parent milestone: O8-C.
- Parent Git checkpoint: c0e0f54.
- Parent policy: O8-C-V1.
- Parent policy fingerprint:
  941d8095c619089669ff99925f79b530d9b66d36e5dd2655f9b93d62ff3550d1
- Version 2 policy fingerprint:
  4e804e312c8182b458e5fbfb85a9655a1c0f32d1b4f29397c2d4e8b604af4b53

## Approved amendment

- Minimum observation period: 120 trading sessions.
- Prespecified evaluation checkpoints: 120, 240 and 480 sessions.
- Maximum observation period: 480 sessions.
- One prospective evaluation window.
- Append-only evidence across checkpoints.
- No checkpoint skipping.
- No unscheduled economic testing.
- No continuation after a terminal decision.
- No retrospective optimization.
- Existing economic and risk thresholds preserved.
- Final unresolved valid evaluation: INCONCLUSIVE.

## Statistical control

- Nominal familywise alpha: 0.05.
- Bonferroni allocation across three checkpoints.
- Per-checkpoint alpha: 1/60.
- Two-sided confidence: 59/60.
- Primary moving-block length: 10.
- Sensitivity block lengths: 5 and 20.
- Bootstrap replications: 10000.
- Random seed: 42.
- Economic margin: 2 basis points per session.

The primary adjusted interval governs the economic decision.
Sensitivity intervals are descriptive.

## Engineering acceptance

- Initial statistical acceptance: 9/9.
- Initial integrated policy acceptance: 11/11.
- Multi-checkpoint acceptance: 14/14.
- Total unique O8-D acceptance: 34/34.
- Previous cumulative O7-O8 acceptance: 568/568.
- Updated cumulative O7-O8 acceptance: 602/602.

Regression executions do not increase the unique acceptance count.

## Implementation inventory

- app/research_champion_statistics_v2.py
- app/research_champion_checkpoint_v2.py
- app/research_champion_design_v2.py
- app/research_champion_policy_v2.py
- docs/O8_D_VALIDATION_POLICY_V2.json
- tests/test_research_champion_policy_v2.py
- tests/test_research_champion_multicheckpoint_v2.py

## Statistical limitations

The earlier power assessment used the original confidence level.
It does not establish power under the amended checkpoint policy.

Bonferroni allocation provides nominal multiplicity control.
Actual coverage and error control depend on calibration of the
underlying moving-block bootstrap intervals.

Synthetic acceptance identified a degenerate interval when an
alternating return series canceled within complete bootstrap blocks.
The unresolved-decision fixture was corrected to use a non-degenerate
12-session cycle. Production decision rules were not relaxed.

Operational statistical adequacy remains unverified.

Synthetic schedules and fingerprints do not independently establish
exchange-calendar correctness, prospective registration, trusted
timestamps, data provenance or independence.

## Remaining operational prerequisites

- Amended statistical power and calibration assessment.
- Independent O7 disposition.
- Eligible prospective data and independent exposure audit.
- Verified exchange-calendar schedule.
- Verified holdout independence and evidence provenance.
- Dated configuration freeze following adequacy review.
- Separate explicit operational authorization.

## Restrictions

- Champion model_v33 remains protected.
- October 2026 holdout remains sealed.
- No production data modification.
- No operational data collection authorized.
- No model training or retraining authorized.
- No model promotion or deployment authorized.
- No operational prediction authorized.
- No trading authorized.
- Observation clock not started.
- Configuration not frozen.
- Operational economic verdict not issued.
