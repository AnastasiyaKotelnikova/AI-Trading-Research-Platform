# Offline Alpaca-format history storage

Base 1312379. Owner-confirmed Alpaca permission remains recorded. This module
does not connect to a provider. It accepts only two canonical fictional SIMA
and SIMB windows in clean or flat form from research_provider_fixture_v2.
No Yahoo files, credentials, live prices, holdout observations or model files
are read. The dates are synthetic examples and confer no calendar approval.

Use create, append and verify in app/research_alpaca_history_store.py with
fixture_mode=True and a dedicated temporary file ending in
.alpaca.synthetic.sqlite3 outside the repository. Keep the creation head,
each successful append head and expected acquisition fingerprints outside
the store. Supply the last trusted head for each operation after creation.
Never replace a trusted head from an unverified database.

Each window retains the complete source bytes and normalized acquisition
report. Replay uses the V1 quarantine and acquisition coverage checks with
an empty independent inventory. Missing daily declarations stay unresolved.
Historical prices are raw. The index stores asset ID, session, symbol,
OHLCV and first source day. Original pages preserve later receipts.
Identical retries with a current head are idempotent. Newer windows add
only unseen observations. A different value for an existing key rolls back
the entire append. Retain any rejected input separately for investigation.
No correction, gap filling, backdating or historical eligibility is implied.

Two flat windows of 100 rows overlap by 34 rows. The expected index has
166 rows over 83 sessions. The append order does not count as observation
continuity. Verification rebuilds the full index and chain on every append.
The design exercises correctness on small samples. Production capacity,
durability across power loss and independent anchoring remain unverified.
No archive is installed or populated by the test. Real ingestion, ranking,
economic credit, observation, training and trading remain disabled.
