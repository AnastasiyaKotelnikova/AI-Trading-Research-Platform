# O7-A provider-format synthetic acquisition review

Base cda22a2e0a81502676bd212c600bd07def25828b. Scope is offline testing.
This opt-in check has no scheduler, broker, submission or data collection path.

## Reproduce

Run python -B -m unittest tests.test_provider_fixture_v2 in the isolated checkout.
Use app.research_provider_fixture_v2.fixture(day, scenario, fixture_mode=True)
and retain the ledger bytes, original bundle and both expected anchors separately.
Call review(**inputs, fixture_mode=True). Retain the report fingerprint separately
for replay(**inputs, expected_report=anchor, fixture_mode=True). A failed replay
requires the original retained evidence. Never replace an anchor to clear it.
The module works in memory. It provides no independent storage or receipt service.

## What is checked

Two fictional directory entries, assets, SEC issuer filings and raw price histories
pass through the existing source reconciliation, provider validators, acquisition
assembly, V1 replay and quarantine. A second reconstruction rejects substituted
bytes even if a caller recalculates the acquisition fingerprint. The expected FF12
groups are NoDur and Durbl. The existing V2 ledger's integer sector values are
fictional codes for these two listings only. Both histories must match all 50
dates, volumes, closes and the bundle receipt time. Complete clean fixtures pass
through existing V2 inventory, quarantine and ranking. The flat fixture yields
no candidates. Any returned action is outside this example. Empty action pages
alone never establish completeness. Only the canonical synthetic ledger supplies
the fictional no-action calendar. Unknown use, holdouts and missing coverage
must still block ranking or reject review.

The January 14, 2027 example retains 33 pending dates. March 4 is a test input
only. It does not change the conditional calendar, approve a missed start or
permit backfill. A successful synthetic result has no economic credit. The
existing Scanner Desk V2 notice and the saved economic decision remain unchanged.

## Boundaries

The fictional sources and reference share code. Matching them cannot prove
authenticity, publication timing, actual membership, historical independence,
real corporate-action coverage, or provider permission. All native acquisitions
remain quarantined. V1, the original freeze, cost policy and thresholds are
unchanged. No observation, training, promotion, trading or execution is approved.
Budget USD 0.
