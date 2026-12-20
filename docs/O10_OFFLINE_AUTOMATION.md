# O10 | Manual synthetic automation rehearsal

The only entry points are pure Python calls in app/research_o10_offline.py.
There is no service, job registration, external notification, model job,
broker client, account selection or launch switch. All actual operations remain
blocked. No production or unattended readiness is claimed.

## A and B | Timing and provider status

Call replay_day with fixture_mode=True, a synthetic plan, an observation,
the exact O8-G and O9 fixture arguments without nested mode switches and
independently retained expected digests. Use digest on each of plan and
observation and on the mapping of governance and recovery report fingerprints.
Only explicit UTC is accepted. The daily window is inclusive and must lie
within one UTC date. The synthetic age parameter is a positive integer of
at most one day. The 60 seconds in tests is illustrative. A missing or
invalid contract aborts review. Failed, timed out or stale input generates
a review alert. No downstream action is dispatched in any state.

replay_history checks the digest of the ordered list of expected plan hashes.
Each date appears once per supplied history, with no unlisted gaps. This
does not lock simultaneous processes, validate exchange sessions, establish
an independent clock or prevent replay across separate invocations.

## C and D | Monitoring and owner controls

Replay the committed O8 governance fixture and the O9 closed recovery review.
Both dates must match the planned session and neither may be in the future.
O8 health and drift inputs are synthetic declarations. Provider availability
is also declared. No collection or live performance checks run. Warnings,
critical drift, gaps, challenger review and blocked exposure are recorded.
No decision authorizes model fitting, promotion, replacement or rollback.
OWNER_REVIEW_ONLY requests examination of alerts, never permission to retrain.

## E and F | Report and recovery

The output includes an escaped HTML table and a fingerprinted daily record.
backup_fixture returns canonical report bytes and a chain head. Retain the
inputs, approved schedule digest and head independently. restore_fixture
replays the parent checks and requires exact archive equality. Reject any
mismatch and preserve the original evidence. Tests use a temporary file.
No database backup, production restore or externally immutable storage is
provided. A same-source digest alone cannot establish authenticity.

## G | Remaining work

The tests exercise manual replay and simulated failures. FIXTURE_COMPLETE
only means that this synthetic report has no review alerts. Operational
decision is always BLOCKED. OS isolation, real scheduling and concurrency,
provider monitoring, verified model telemetry, automated recovery, independent
audit storage, access controls and unattended reliability remain unverified.
Existing daily, update and retraining scripts were not invoked or certified.
O7 and O8 operational gates remain open. O9-D is prohibited. O11 deferred.
