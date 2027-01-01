# Rolling synthetic acquisitions V2

Parent 7a5edf5. Offline only. V1 remains responsible for the two anchored
prestart and first-signal windows. This extension checks subsequent captures
in the existing 120-session synthetic schedule with the same two fictional
securities. It requires the first signal and at least one later capture.

## Use

1. Keep the V1 initial source and first.prepare link pin. For each later
   captured day supply a separate acquisition bundle and pin, the exact
   50-session no-event ledger and pin, dated securities, Q4 pack, plan
   and independent plan pin. Use research_alpaca_q4_v2.prepare_later in
   fixture mode. Retain its link pin separately before replay. Preparation
   alone does not check cross-session continuity or grant acceptance.
2. Append the returned record and artifacts with capture_session, retaining
   each original prefix head and timing proof. Preserve explicit missing
   sessions in the SQLite chain. A later history row cannot fill a missing
   decision. Retain all original bundles and independent anchors separately.
3. Call replay with initial, later keyed by captured session after the first,
   expected_links and proofs keyed by all captures, path, expected_head,
   fixture_mode=True and optional Option B V2 execution_inputs. Do not derive
   expected pins from replay. Any exception blocks acceptance.

V1 checks original provider bytes, roster, pagination, the 20-minute delay
and V1 quarantine. Rolling replay also compares full overlapping OHLCV
values and ties every acquisition link to its stored record. Q4 checks
shared declarations, availability and artifact bytes. O7 verifies each
captured prefix under the existing timing rules before Option B projection.
No trust verifier is replaced in the application.

## Acceptance and limits

The new suite covers sessions 1, 2 and 4 with 117 explicit gaps including
session 3. It checks the Option B V2 cost path and requires coverage failure.
The test fixture simulates timestamp and OCSP responses. It exercises neither
a live provider nor actual qualification. No full-coverage claim follows.
Roster changes, actual corporate actions and missing first signals are
outside this adapter. Empty action pages never establish actual coverage.

No operational dates, model access, data collection, trading, observation
or ranking credit. Preserve V1 quarantine, frozen configuration, historical
exclusions, holdouts, statistical and economic rules. Q2-Q5 open. Q6 unapproved.
Observation 0/120. USD 0.
