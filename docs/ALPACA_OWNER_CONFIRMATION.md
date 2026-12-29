# Alpaca permission | DONE

On 2026-12-29 the owner reconfirmed receipt of Alpaca permission and
directed closure of the outstanding personal research permission and
retention item. This is an owner attestation. No independent review of
license terms or account correspondence is claimed. This update supersedes
earlier pending reminders for that scope. No commercial rights are inferred.

The frozen O6 snapshot remains historical. The current project status and
Scanner Desk record the owner decision separately. No operational flag,
data collection, timestamp submission, training, observation, scheduling,
broker connection, paper or live trading is enabled.

## Next technical work

The V1 adapter in app/research_acquisition_eligibility_v2.py enforces
quarantine. app/research_acquisition_quarantine.py passes coverage_verified
as false and records identity and event verification as false. Empty
event pages cannot establish complete coverage. Preserve the V1 behavior.

For a separate offline eligibility path, first bind each symbol and session
to listing identity, dated sector information, original source fingerprints,
availability at decision time and corporate-action coverage. Check for
missing pages, unresolved events, ticker changes and adjustment provenance.
Keep missing evidence blocked. Apply prior-use and holdout checks before
ranking. No real data may be acquired under this documentation change.
