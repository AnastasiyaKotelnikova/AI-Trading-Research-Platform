# O7-A restricted Level 1 research amendment V1

The owner approved this policy on December 26, 2026 against commit
6629add7b23d421338351e8d60b586f3b17d7e1d. Its implementation is offline only.

## Decision

Personal, non-commercial research and prospective economic evaluation may
seek separate operational approval under Level 1. The independent external
audit may be deferred for these two purposes. It must be complete before
the first of champion promotion, operational paper trading, production
automation or live trading. Each activity still requires its own approval.
This clarifies audit timing for Option B. No other restriction is relaxed.

Level 2 retains the independent receipt witness, provider audit and independent
security audit requirements. No Level 2 request can fall back to Level 1.
A project audit, provider audit and receipt witness make different claims.
No Level 1 result certifies any of them. Describe any eventual Level 1
research as limited-assurance personal research without independent audit.

## Unchanged conditions

Preserve the original O6 freeze, conditional calendar, holdouts, champion,
existing evidence and O7/O8 economic, risk and statistical requirements.
Enforce the original synchronized UTC, monotonic timing, original bytes,
source fingerprints, provider permission and corporate-action quarantine
checks. Retention permission, history independence, calendar eligibility,
point-in-time integrity and operational technical acceptance remain required.
The existing V2 timestamp and revocation checks remain mandatory. Preserve
all requirements for independently anchored evidence. A local clock or a
timestamp alone cannot prove independent receipt. No extension or backfill.

## Interface and boundaries

The offline entry point is app.research_restricted_level_1.review. Supply
fixture_mode=True, a synthetic request, its separately retained protocol
fingerprint and the original Level 1 assurance inputs. See request_for in
tests/test_restricted_level_1.py for the input shape. The adapter verifies
the policy and parent fingerprints and invokes review_evidence_assurance_v1,
which runs the V2 trust check. Invalid inputs raise exceptions. Missing
substantive checks block the fixture. A synthetic pass has no actual assurance
level. Caller-supplied flags cannot establish real-world facts. Report hashes
support reproducibility and do not authenticate a caller.

The V1 parent remains synthetic only. This amendment grants no permission
to submit evidence, collect data, start observation, access brokers, execute
strategies, train, promote, deploy, automate or trade. No application entry
point or scheduler is enabled. Budget remains USD 0.

## Verification and handoff

Run the two test_restricted_level_1 modules with pytest. The unit cases
substitute the V2 review. The integration cases use the existing synthetic
V2 fixtures, including substituted timestamp metadata and local OCSP material.
Neither test suite certifies native timing, independent receipt or provider
authenticity. Do not add their counts to historical cumulative totals.

Before any prospective run, establish actual eligibility and supporting
evidence, complete native qualification appropriate to the requested level,
verify independent timing requirements, and obtain separate explicit
operational authorization. Preserve the pending Windows automatic sync check,
provider retention review and historical independence review. January 14,
2027 remains conditional. No observation clock has started.
