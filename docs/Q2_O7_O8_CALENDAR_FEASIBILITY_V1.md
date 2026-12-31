# Q2 - O7/O8 Calendar Feasibility Review V1

Review date: 2026-12-30

Source checkpoint:
526e0045e631fec5056472f0c99089085b67ab23

## Disposition

TECHNICAL_REVIEW_COMPLETE
CONDITIONAL_CALENDAR_ARITHMETIC_COMPLETE
CALENDAR_AMENDMENT_NOT_APPROVED
OPERATIONAL_ELIGIBILITY_UNVERIFIED
Q2_LAUNCH_BLOCKER_OPEN

## Confirmed technical findings

- O7 uses MODEL_INDEPENDENT_LONG_ONLY_MOMENTUM.
- O7 strategy warmup requires 50 sessions.
- SMA50 requires 50 sessions.
- Momentum20 requires 21 sessions.
- Liquidity requires 20 sessions.
- No direct O7 dependency on model_v33 was identified.
- Benchmark integration shares the strategy warmup constant.
- Inspected synthetic SPY and QQQ reference functions
  require matching evaluation-session price series.
- No additional 252-session market benchmark warmup
  was identified in those functions.
- O8 champion design requires at least 252 warmup sessions.
- O8 evaluation must follow O7.
- O8 freeze and reconfirmation must satisfy post-O7 chronology.
- The inspected O8 design validator does not explicitly
  prohibit overlap between O8 warmup and O7 evaluation.
- Such overlap is not independently qualified or approved.
- Option B calendar, protocol, snapshot and manifest
  fingerprints must remain protected.

## Calendar conflicts

### Legacy O8 boundary

The synthetic O8 design validator contains:

    O7_END = date(2027, 6, 25)

The existing Option B synthetic final session is
2027-07-08.

The legacy boundary therefore differs from the
Option B synthetic calendar by 13 calendar days.

A future versioned design must bind O8 chronology
to the applicable approved O7 completion boundary.

No existing implementation was changed.

### Protected period

The existing Option B synthetic warmup begins
2026-11-02 and ends 2027-01-13.

It intersects the protected 2026-11-02 through
2026-11-12 period.

Actual calendar eligibility remains unverified.
The existing calendar is not operationally approved.

## Calendar calculation environment

- Exchange: XNYS
- Local package: exchange_calendars
- Package version: 4.13.3
- Independent exchange verification: NO
- Market data accessed: NO
- Project source imported: NO
- Protected model artifacts accessed: NO

## Conditional candidate calendars

| Milestone | Scenario A | Scenario B | Scenario C |
|---|---|---|---|
| Warmup start | 2027-01-04 | 2027-02-01 | 2027-03-01 |
| O7 warmup end | 2027-03-16 | 2027-04-13 | 2027-05-10 |
| O7 evaluation start | 2027-03-17 | 2027-04-14 | 2027-05-11 |
| O7 interim 60 | 2027-06-10 | 2027-07-09 | 2027-08-05 |
| O7 final 120 | 2027-09-07 | 2027-10-04 | 2027-10-29 |
| O8 warmup end | 2028-01-03 | 2028-01-31 | 2028-02-28 |
| O8 conditional start | 2028-01-04 | 2028-02-01 | 2028-02-29 |
| O8 checkpoint 120 | 2028-06-26 | 2028-07-24 | 2028-08-18 |
| O8 checkpoint 240 | 2028-12-14 | 2029-01-12 | 2029-02-09 |
| O8 checkpoint 480 | 2029-11-29 | 2029-12-27 | 2030-01-25 |

All scenarios preserve:

- O7 warmup: 50 sessions.
- O7 evaluation: 120 sessions.
- O8 warmup: 252 sessions.
- O8 candidate checkpoints: 120, 240 and 480 sessions.
- O7/O8 evaluation overlap: zero sessions.
- Conditional O8 warmup/O7 evaluation overlap: 120 sessions.

## Recommended architecture - not approved

Separate model-independent O7 evaluation from
O8 champion revalidation.

Preserve the original O6 freeze, Option B V1,
O8 validation policy and historical evidence.

Consider a versioned prospective calendar with
independent warmup requirements and an explicit
post-O7 completion binding.

Scenario A is the earliest calculated candidate.
It is not selected or approved by the owner.

The candidate dates do not authorize data collection,
prediction, model access or strategy execution.

## Outstanding requirements

- Complete historical exposure and independence qualification.
- Independently verify the applicable exchange calendar.
- Qualify any shared warmup observations.
- Resolve the O8 five-session label horizon.
- Verify post-O7 freeze and reconfirmation feasibility.
- Preserve all applicable Q2-Q6 launch requirements.
- Obtain separate owner approval for versioned changes.
- Obtain separate operational authorization before collection.
- Apply the existing missed-start policy without backfill.

If a candidate start is missed, do not retroactively
activate its observation clock.

## Governance status

- Frozen configuration modified: NO
- Existing calendar modified: NO
- Existing source modified: NO
- Existing acceptance tests repeated: NONE
- Calendar amendment approved: NO
- Restricted Level 1: UNQUALIFIED
- Operational authorization: NO
- Collection authorization: NO
- Observation clock: NOT STARTED
- O7 observation: 0/120
- Model training authorization: NO
- Champion promotion authorization: NO
- Paper trading authorization: NO
- Live trading authorization: NO
- O11 launch: BLOCKED
- Budget: USD 0

## Next action

Owner review of the proposed calendar architecture.

If separately authorized, prepare a versioned offline
calendar design, dependency binding and targeted
synthetic acceptance plan.

This document records offline review findings only.
It does not close Q2 or grant operational permission.
