# O7-A offline data contract review

Reviewed the 35 exported files from 44462bdcdb90c1f7961b09890a6ab82c370f23d6.
Scope is limited to the supplied archive. Section 12 of the operational
research contract governs the review. O6 remains frozen. O7-A launch is blocked.

| Requirement | Evidence in the export | Remaining work |
|---|---|---|
| USD 0 per month | providers/alpaca.py defines zero budget and disables network and collection. | Check actual entitlement before any authorized acquisition. |
| Automated personal use | ALPACA_PROVIDER_QUALIFICATION.md records conditional acceptance. | Retain account-specific evidence for automated use and retention. The export contains no subsequent support reply. |
| Contemporaneous membership | research_universe.py checks membership date, availability and verification flag. | Establish a complete dated source including exclusions. |
| Canonical identity and ticker | research_universe.py checks duplicates and matches bars to IDs within a snapshot. | Verify dated ticker changes, reuse and identity continuity across sessions. |
| Adjusted signals | research_prospective_signals.py consumes adjusted closes. Alpaca history is raw. | Reconstruct or independently validate adjustment factors and the information available at each decision. |
| Raw execution | research_execution_integration.py checks the price basis. Alpaca declares raw SIP. | Reconcile actual fills' reference bars to source evidence if authorized. |
| Corporate actions | research_corporate_actions.py handles verified cash dividends and splits and blocks unsupported cases. | Establish event completeness, publication times and reverse-split coverage. |
| Sector | research_universe.py relies on supplied sector and flag. sector_provider.py lacks an as-of lookup and can return Unknown. | Require a dated, attributable classification source. Do not invoke the live helper. |
| Availability | research_signal_integration.py checks close, decision and next open. Alpaca separately sets a 20-minute safety delay. | Verify actual receipt times and revisions. A delay alone cannot establish receipt. |
| Fingerprints and provenance | research_evidence_integration.py captures request and result artifacts. SQLite verifies their integrity. | Match normalized fields to retained source content and establish provider authenticity. |
| Delisted records | Eligibility excludes delisted securities. Stored request includes declared securities. | Demonstrate preservation of past identities and records after removal from later rosters. |
| No retrospective replacement | SQLite reconstruction and caller-anchored head checks detect changes. | Establish independent timely anchoring for actual sessions. A local test signature does not establish timing. |

## New synthetic preflight

Call research_data_contract_preflight.preflight_signals with O5-D inputs,
fixture_mode=True and source_artifacts mapping lowercase SHA-256 digests to
nonempty bytes. The supplied source inventory must exactly cover the referenced
digests. These are additional checks on this opt-in path only. The original
capture and replay functions remain unchanged.

The wrapper checks typed flags, identity formatting, placeholder sectors,
approved exchanges, the Alpaca decision delay and the source byte inventory.
It fingerprints all supplied rows, including excluded securities, then calls
the existing O5-D signal generator. A digest match does not demonstrate that a
specific field was parsed from those bytes. The report grants no permissions.

The Git archive version of the contract has CRLF endings. LF normalization
reproduces the pinned SHA-256. Preserve the existing raw-byte binding check.
No production files, existing pins, historical data or reserved observations
are changed by this patch. Local acceptance results belong in a later checkpoint.

## 2026-12-19 - Synthetic preflight acceptance

Parent Git checkpoint: 44462bd.

Windows acceptance: 15/15 PASS.
Runtime: 1.52 seconds.
Warnings: one non-blocking anyio deprecation warning.

Combined O7-A targeted acceptance:
- Timestamp verification adapter: 10/10 PASS.
- Timestamp evidence binding: 12/12 PASS.
- Data-contract preflight: 15/15 PASS.
- Total: 37/37 PASS.

Accepted controls:
- Strict boolean verification flags.
- Rejection of placeholder verified sectors.
- Canonical identity and exchange-policy validation.
- Alpaca SIP 20-minute decision safety delay.
- Source byte fingerprint and inventory validation.
- Fingerprinting of excluded securities.
- Exchange calendar and early-close integration.

Remaining requirements:
- Preflight integration into evidence capture and replay.
- Point-in-time adjustment provenance.
- Cross-session security identity continuity.
- Contemporaneous sector provenance.
- Operational provider permissions evidence.
- Independent operational evidence timing and trust.
- Empirical execution-cost calibration.

Operational data-contract verification remains incomplete.
O6 frozen configuration remains protected.
Operational authorization remains closed.
Observation clock has NOT STARTED.

## 2026-12-19 - O7-A synthetic preflight capture integration

Status: COMPLETE - OFFLINE SYNTHETIC ENGINEERING

Implemented:
- Data contract validation before evidence capture.
- Atomic SQLite storage of source bytes, signal requests,
  signal results and preflight reports.
- Deterministic replay against supplied evidence anchors.
- Rejection of altered artifacts and inconsistent reports.
- Rejection of stale or missing chain-head fingerprints.
- Explicit missing-session handling.
- Dedicated synthetic O7 capture path.
- Existing O5 capture behavior preserved.

Acceptance:
- Timestamp verification: 10/10 PASS.
- Timestamp evidence binding: 12/12 PASS.
- Data contract preflight: 15/15 PASS.
- Preflight capture and replay: 13/13 PASS.
- Combined targeted acceptance: 50/50 PASS.

Implementation:
- app/research_preflight_capture.py
- tests/test_research_preflight_capture.py

Limitations:
- Source authenticity remains unverified.
- Adjustment provenance remains unverified.
- Independent operational timestamp trust remains unestablished.
- Provider licensing restrictions remain active.
- Empirical execution-cost calibration remains pending.

O6 frozen configuration preserved.
Operational authorization remains closed.
Economic acceptance remains unestablished.
Observation clock has not started.

Next: Reconcile remaining O7-A operational readiness
requirements against permanent project documentation.

## 2026-12-19 - O7-A synthetic source-field binding

Status: COMPLETE - OFFLINE SYNTHETIC ENGINEERING

Parent checkpoint: 3e92fcf.

Implemented:
- Canonical synthetic source-document verification.
- Security identity and classification field matching.
- Dated sector evidence checks.
- Raw and adjusted price field matching.
- Volume and observation-date verification.
- Declared source attribution and receipt chronology.
- Duplicate record and inconsistent field rejection.
- Deterministic source verification during evidence replay.

Implementation:
- app/research_source_binding.py
- tests/test_research_source_binding.py

Windows acceptance:
- Source-field binding: 13/13 PASS.
- Runtime: 13.37 seconds.
- Combined O7-A targeted acceptance: 63/63 PASS.
- Existing acceptance tests repeated: NONE.

Remaining requirements:
- Cross-session security identity continuity.
- Point-in-time adjustment-factor provenance.
- Actual contemporaneous universe and sector evidence.
- Corporate-action completeness and publication timing.
- Provider usage and retention permissions.
- Independent operational evidence timing and trust.
- Empirical execution-cost calibration.

Synthetic source matching does not establish actual
provider authenticity or operational data correctness.

O6 frozen configuration preserved.
Operational authorization remains closed.
Economic acceptance remains unestablished.
Observation clock has not started.

Next: O7-A cross-session security identity continuity
and preservation of historical security identities.

## 2026-12-19 - O7-A security identity continuity

Status: COMPLETE - OFFLINE SYNTHETIC ENGINEERING

Parent checkpoint: cc27c08.

Implemented:
- Cross-session canonical security identity tracking.
- Observed ticker change detection.
- Controlled ticker reuse after documented release.
- Delisting and historical identity preservation.
- Rejection of contradictory listing intervals.
- Protection against unauthorized identity reassignment.
- Identity preservation across roster omissions and gaps.
- Deterministic identity replay and fingerprinting.
- Rejected append leaves the synthetic store unchanged.

Implementation:
- app/research_identity_continuity.py
- tests/test_research_identity_continuity.py

Windows acceptance:
- Identity continuity: 17/17 PASS.
- Additional subtests: 5/5 PASS.
- Runtime: 12.08 seconds.
- Combined O7-A targeted acceptance: 80/80 PASS.
- Existing acceptance tests repeated: NONE.

Limitations:
- Actual provider identity verification remains pending.
- Observed ticker changes do not certify effective dates.
- Operational universe completeness remains unverified.
- Provider licensing restrictions remain active.
- Independent operational evidence trust remains pending.

O6 frozen configuration preserved.
Economic acceptance remains unestablished.
Operational authorization remains closed.
Observation clock has not started.

Next: O7-A point-in-time adjustment-factor provenance.
Preserve raw execution prices and prevent future
corporate-action information from entering past signals.

## O7-A ADJUSTMENT PROVENANCE ACCEPTANCE 2026-12-19

Status: SYNTHETIC IMPLEMENTATION AND TARGETED ACCEPTANCE COMPLETE.

Implemented:
- app/research_adjustment_provenance.py
- app/research_adjustment_capture.py
- tests/test_research_adjustment_provenance.py
- tests/test_research_adjustment_capture.py

Accepted controls:
- Point-in-time backward adjustment reconstruction.
- Forward and reverse split factors.
- Cash dividend adjustment factors.
- Future-effective action exclusion.
- Late action and coverage rejection.
- Raw execution price preservation.
- Canonical synthetic adjustment evidence.
- Corporate-action evidence fingerprint binding.
- Exchange-session and receipt chronology checks.
- Atomic adjustment-aware synthetic capture.
- Deterministic anchored replay.
- Multi-session append and identity continuity.
- Atomic rejection of invalid subsequent evidence.
- Fixture-only authorization safeguards.

Acceptance:
- Previous O7-A controls: 80/80 PASS.
- Adjustment reconstruction: 28/28 PASS.
- Adjustment capture and replay: 25/25 PASS.
- Multi-session integration: 3/3 PASS.
- New adjustment tests: 56/56 PASS.
- Combined O7-A acceptance: 136/136 PASS.
- Previously accepted tests repeated: NONE.
- AnyIO pytest deprecation warning: non-blocking.

Scope and limitations:
- Synthetic fixture acceptance only.
- Dedicated adjustment-aware capture path.
- Existing legacy capture interfaces remain unchanged.
- Actual provider authenticity remains unverified.
- Actual corporate-action completeness remains unverified.
- Cross-session corporate-action revision consistency
  has not been independently established.
- Historical ticker-to-action mapping remains restricted.
- Independent timestamp and anchor trust remain unresolved.
- Operational adjustment provenance is not certified.
- Economic acceptance remains unestablished.

Protected state:
- Frozen O6 configuration unchanged.
- Champion models unchanged.
- Production datasets unchanged.
- No network requests.
- No model training or promotion.
- No operational collection authorization.
- No execution authorization.
- Observation clock NOT STARTED.

Next:
Advance to the next unresolved O7-A operational data
contract requirement identified in the authoritative
O7 data contract review and segmented development plan.

Do not reopen accepted synthetic adjustment tests without
material evidence of a defect or a changed requirement.

## O7-A DATED UNIVERSE AND SECTOR SOURCE BINDING ACCEPTANCE [O7-A DATED SOURCE BINDING 2026-12-19]

Synthetic technical acceptance: COMPLETE.
New acceptance: 18/18 PASS; changed adjustment capture regression: 28/28 PASS.
Combined distinct targeted O7-A acceptance: 154/154 PASS.

The existing source binder and adjustment capture/replay interfaces were extended.
Separate canonical membership and sector snapshots declare the signal session,
publisher, complete inventory, observation and receipt timestamps, exchange scope
and sector taxonomy. The exact roster and classifications must match the dated
security evidence, including excluded securities; both receipts must precede
security evidence availability and the decision. Source bytes and digests are
retained in the existing anchored chain. Strict replay requires both sources and
rejects mixed legacy/roster-bound captures or changed publisher/taxonomy contracts.
Historical synthetic adjustment-only capture remains compatible, but cannot
satisfy strict roster-bound replay.

The undated scanner sector cache and existing universe builder were not modified.
No thresholds or frozen configuration were changed. Declared fixture completeness
does not prove actual provider coverage, membership, sector history, provider
authenticity, timestamp trust or independent operational evidence. Actual
contemporaneous membership and sector evidence remains an operational data gate.
No economic acceptance or operational authorization. Observation clock not started.

Next: reconcile remaining actual O7-A data-contract readiness gaps against the
existing segmented development plan; do not substitute synthetic evidence for
prospective observations or repeat accepted engineering without a material reason.

## O7-A approved sector classification source [O7-A APPROVED FF12 MAPPING 2026-12-19]

Owner approved SEC SIC to the published Fama-French 12-industry mapping for
future O7 research sector-risk grouping, subject to existing frozen configuration.
Imported and verified the official definition archive; retained its definition
digest and canonical numeric mapping digest in the existing research universe.
Added a pure SEC submissions normalizer that requires original source bytes,
matching source fingerprint, expected issuer CIK and exact ticker/exchange
association. Missing or malformed SIC is rejected, never assigned to Other.
11/11 new targeted tests passed. Cumulative distinct O7-A acceptance: 165/165.

This implements the selected mapping, not an independently authenticated SEC
acquisition pipeline. Receipt provenance, actual issuer/security mapping,
full-universe coverage, source timing, classification revisions and operational
capture remain unverified. Official FF12 portfolio construction is not being
replicated; its industry-range classification is applied only to future verified
SEC SIC evidence. No historical backfill, scanner cache replacement, capital
policy change, model change, operational collection or observation launch.

Official definition: https://mba.tuck.dartmouth.edu/pages/faculty/ken.French/ftp/Siccodes12.zip
Definition SHA256: 55b51d1dc6939a570cd866824e9d49a9b16c0ad6247286b676aca25af8c78409
Canonical mapping SHA256: fca48cafb7eed7035b411141b3ae7977492868ea5c107daf6137735620a53c11

Next: prepare actual dated source acquisition and cross-source identity mapping
without creating a second research pipeline.

## O7-A real-source availability and reconciliation [2026-12-19 CHECKPOINT]

Bounded owner-authorized read-only diagnostic (2026-12-19 local; UTC
2026-12-20 around 00:10): 7/7 GET requests; all three providers responded.
Nasdaq directory generation footer declared 2026-12-18 18:01 in both files.
First source had 5591 rows and other-listed source had 7721 rows.
The approved NYSE/NASDAQ non-ETF, non-test diagnostic subset had 7053
unambiguous directory pairs: 6640 intersected Alpaca active ID pairs, 6568
intersected SEC CIK pairs, 6564 intersected both (93.1 percent); 489 lacked
a unique three-source match. SEC FF12 issuer samples: AAPL/MSFT/IBM all
returned BusEq. These counts are diagnostic, not verified eligibility;
current source publication, full membership, common-stock type, listing
intervals and independent receipt timing were not certified. No raw data
was retained, no orders placed and no observation period started.

Implemented an actual-format, original-byte reconciliation in existing
metadata_builder and research_universe. Every directory row (including
excluded/unmatched/ambiguous rows) is represented; candidate rows are
matched by exact approved exchange and ticker, unique active Alpaca asset
ID and unique SEC CIK. Source-only pairs are separately reported. The
existing FF12 submission adapter derives classifications only after exact
identity and source receipt checks. Original source and submission
fingerprints and supplied receipt dates are reported. Directory generation
date must match the evaluated session, but the timezone and independent
timing are not certified. Missing classifications and symbol ambiguity
remain unresolved, not silently dropped. Directory names provide hints
only, not verified common-stock type or listing history. No candidate
is made eligible for signals or operational execution by this adapter.

14/14 new targeted tests accepted; cumulative distinct O7-A acceptance
179/179. Existing O6 configuration fingerprints verified before and after;
no prior test suites repeated, parallel pipelines or production changes.
Actual storage, acquisition coordination, source authenticity, event
completeness and independent receipt/anchor trust remain O7-A dependencies.
Next: prepare actual source acquisition and independent operational
evidence timing under existing authorization gates.

## 2026-12-19 - O7-A qualified external timestamp chain binding

Status: COMPLETE - SYNTHETIC EXTERNAL SIGNATURE BINDING.

A real FreeTSA signature was obtained for the canonical anchored synthetic SQLite manifest on 2026-12-19 EST (signed UTC 2026-12-20T00:36:06.882000+00:00). The one-request diagnostic passed all positive and negative checks. The original qualification archive remains unchanged. The compact new fixture contains only synthetic manifest and public RFC3161 query/reply; no market data or credentials. The existing verification and binding modules now replay that proof offline, including the pinned signer and archived CRL verification at the signed instant. 9/9 new tests and one local-signer compatibility regression passed; 188/188 distinct O7-A targeted tests are accepted.

Limitations: the signer is qualified within the accepted fixture trust scope only. Historical CRL verification is not current revocation status. The signing instant does not authenticate captured source content or local collection timestamps. No actual operational trust or data completeness is certified. No automatic renewal, rotation or persistent timestamp submission is authorized. Remaining rules in Sections 12-13 of the frozen operational research contract still apply.

O6 frozen configuration preserved. Economic acceptance unestablished. Operational authorization closed. Observation clock NOT STARTED.

## 2026-12-19 - O7-A original-byte acquisition ingress

Status: COMPLETE - OFFLINE ACTUAL-FORMAT ACQUISITION INGRESS.

The existing Alpaca provider and research capture workflow now derive a raw price and all-category action request plan from the accepted original-byte roster reconciliation and actual XNYS session calendar. The existing 50-session warmup is preserved. Transport batch size is 100; raw SIP USD bars use asof=- to avoid silently assuming remapped ticker identity. The request plan includes all corporate-action data-quality states and does not filter types. Each response binds the exact method, URL, parameters, pagination chain, HTTP status, local request and receipt time, and original SHA-256. The shared rolling request budget covers all pages. Per-symbol raw history reuses the accepted OHLCV/calendar validator. Unresolved histories, unknown action categories, missing fields, duplicates and future-effective actions remain visible. The single raw-byte bundle supports deterministic replay from an explicit fingerprint.

Official API references: https://docs.alpaca.markets/us/reference/stockbars and https://docs.alpaca.markets/us/reference/corporateactions-1 (reviewed 2026-12-19). The action endpoint can return incomplete records with data_quality=all and warns that availability can lag announcements. The request date window and completed pagination therefore cannot certify all effective actions. Neither missing bars nor an empty action response authorizes a signal. Candidate action normalization is explicitly unverified; publication, identity, eligibility and corporate-action coverage are not certified.

10/10 new targeted tests passed, 198/198 distinct O7-A targeted acceptance. No existing suite rerun; existing O6 fingerprints verified. No actual transport, credentials, persistent acquisition or independent timing certification. Existing O7 capture and timestamp gates remain intact. Actual venue/identity/classification and action completeness, independent contemporaneous trust and permission to collect remain launch dependencies. Observation clock NOT STARTED.

## O7-A bounded real-data rehearsal - 2026-12-19
Status: PARTIAL REAL-DATA DIAGNOSTIC COMPLETE.
Parent checkpoint: 1b4604c.
Reference session: 2026-12-18.

- Directory inventory: 13312 rows.
- Candidate securities: 7053.
- Exact three-source matches: 6564.
- Unresolved identities: 489.
- Market batches: 134/134 validated.
- Stock histories: 6449/6564 validated.
- Stock bar observations: 322450.
- Benchmark histories: 2/2 validated.
- Returned stock corporate actions: 2789.
- Unresolved corporate-action records: 398.
- SEC issuers received: 4252/5593.
- Derived classifications: 4177.
- SEC transfer limit reached as designed.
- External diagnostic timestamp: VERIFIED.
- Diagnostic manifest SHA256: 36bd78c56b948207215bab98cb5e8bbd817f49746b2a8376e42c6ac1ef0853cb

No raw market data retained.
No economic or operational certification granted.
O6 frozen configuration preserved.
Operational authorization remains closed.
Observation clock remains stopped.

Next: efficient dated classification refresh,
corporate-action evidence resolution and remaining
operational data-contract gates.
Do not repeat the full rehearsal without material reason.

## 2026-12-19 - O7-A bounded SEC compression ingress

Measured public SEC efficiency probe: bulk archive HEAD reported 1,586,836,656 bytes (1513.33 MiB). Three issuer GET responses (AAPL, MSFT, IBM) negotiated gzip; total 71,288 wire bytes versus 516,804 decoded bytes, 86.21 percent reduction. No ETag or Last-Modified was present in those sample issuer responses. The bulk archive was not downloaded; no datasets were saved. Results are sample measurements, not a full-universe performance certificate. Select explicit gzip/identity transport envelopes; do not assume conditional refresh or reuse stale classification without evidence.

The existing universe reconciliation and acquisition replay accept explicit content_encoding on individual SEC submission evidence. Original wire bytes are retained in the existing evidence package; exact decoded JSON bytes continue into the accepted SEC SIC-to-FF12 adapter. The manifest records both SHA-256 digests, sizes and encoding. Decompression is bounded to 2 MiB wire and 8 MiB decoded per explicit envelope; malformed/truncated/trailing or oversized gzip streams fail closed. Decode once per issuer. Legacy original-JSON evidence and replay schema remain unchanged. No additional application module or persistent storage path. This is offline ingress, not actual daily transport or completeness certification. Shared transport budgets and independent contemporaneous receipt trust still apply.

The previous bounded real-data rehearsal remains partial; no full rehearsal repeated. No operational authorization, raw data retention authorization or observation clock activation. Outstanding identity, corporate-action and actual contemporaneous coverage requirements remain.
