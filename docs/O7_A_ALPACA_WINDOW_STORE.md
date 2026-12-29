# O7-A | Verified historical windows in temporary SQLite

Base e069605. This opt-in adapter combines inspect_window with the existing
Alpaca history store. The two accepted fictional windows and V1 quarantine
are unchanged. No data collection, operational SQLite import, adjustment,
observation, economic credit, training or trading is enabled.

## Offline sequence

1. Create a dedicated temporary store with research_alpaca_history_store.create.
   Retain the initial head separately. Use fixture_mode=True throughout.
2. For each bars request retain the report_fingerprint from inspect_window
   on detached page metadata and original bodies. Keep the original acquisition
   fingerprint separately. Do not generate expected fingerprints from suspect
   stored bytes. The test helper detached demonstrates this for fictional inputs.
3. Call research_alpaca_window_store.append(path, bundle, expected_source=source,
   expected_windows=anchors, expected_head=head, fixture_mode=True). The anchors
   map request IDs to window report fingerprints. Supply the canonical page
   metadata including ISO timestamps in the same form as the V1 report.
4. Retain each returned binding and binding_fingerprint outside SQLite,
   keyed by signal date, and the latest trusted head. An unchanged retry with
   the current head adds zero rows. Retain failed source inputs separately.
5. Call replay(path, expected_head=head, expected_bindings=receipts,
   fixture_mode=True). It checks all windows and the price index in one read
   transaction and repeats page validation from SQLite bytes. Missing receipts,
   changed sources, inconsistent normalized rows or a stale head stop review.

## Limits

The bridge checks completeness against the supplied plan. It cannot prove
the completeness of the market universe or authenticate a provider.
External receipts here are local consistency records without independent
timing or signatures. An interrupted external receipt save requires manual
review. No external receipt storage is automated. The temporary store is
unchanged and accepts canonical fixtures only. The older direct append API
does not run bridge checks. Use the bridge for this rehearsal.
The 50-session windows overlap for 17 dates. Two symbols produce 166 unique
raw observations. Neither simulated date changes the conditional calendar.
