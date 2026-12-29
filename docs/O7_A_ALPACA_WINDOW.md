# O7-A | Historical bars page review

Use app.research_alpaca_window.inspect_window(manifest, bodies,
expected_manifest=anchor, fixture_mode=True) only for authorized offline
rehearsals. No HTTP client, file access to market archives, credential input,
database insertion, live data validation or ranking is enabled by this step.
The prior SQLite test store still accepts only its canonical fixtures.

The manifest contains day (Option B signal session), symbols (canonical sorted
batch), decision_at (offset timestamp) and pages in request order. Each page
has method, url, params, requested_at, received_at, http_status and body_sha256.
Use the exact metadata from the established Alpaca batch planner and the
response body bytes in the same order. Keep the protocol_fingerprint of
the manifest separately. Never reconstruct missing times or trust a new
digest calculated from a disputed response. The test module demonstrates
fabricated single and split responses.

The existing validator checks raw daily SIP requests, exchange sessions,
20-minute minimum delay, page tokens, chronology and price integrity.
The additional report counts missing, extra and duplicate dates separately
from price errors for each requested symbol. A symbol omitted from the reply
has all 50 sessions missing. A ticker absent from the request is outside the
scope. One invalid history withholds normalized rows for the entire batch.
Malformed input and transport inconsistencies raise errors.

Complete raw rows carry their source page digest and receipt time. Completeness
does not prove source authenticity, coverage of corporate actions, identity,
historical independence, independent timing or operational eligibility.
No backfill, calendar change, observation, training or trading is authorized.
