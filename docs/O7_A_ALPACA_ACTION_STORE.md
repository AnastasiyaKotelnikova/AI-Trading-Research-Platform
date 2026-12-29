# O7-A | Synthetic action scenario storage

Base ffcecab. Offline, optional, temporary SQLite only. No broker, provider,
market archive, credential or production access. V1 remains quarantined.

Start with an accepted raw history fixture and a receipt from
research_alpaca_window_store.append. Use research_alpaca_action_store.append
with the current separately retained expected_head, original window receipt,
and the same fixture arguments as research_alpaca_adjustments.review. Supply
fixture_mode=True. The test module demonstrates the full sequence.

The action-bearing example is a separate hypothetical scenario. The original
window has an empty action response. Both remain distinct. The new table
links a single scenario to one base day by a foreign key. Roster and original
price bytes must match. Only the action response may differ. One synthetic
page with events is supported. The row retains original event bytes, the
scenario report, its external source and ledger fingerprints, the synthetic
ledger and a binding to the base and reconstructed adjustment result.
A different scenario for the same day needs a separate temporary fixture.
An exact retry is idempotent. A failed transaction is rolled back.

Keep the returned scenario_anchor separately, alongside the base receipt and
current raw history head. Call replay with expected_scenario set to that
external anchor, expected_head, receipt and fixture_mode=True. The raw history
head covers only the original history. Its verification alone does not check
this extension. Replay reconstructs the selected scenario from the original
roster and price evidence and the stored action page in one read transaction.
Missing or altered evidence stops review. Independent immutable storage and
power loss recovery are unverified.

No adjusted prices overwrite raw bars. The module does not resolve real
identity changes, prove corporate action completeness, update portfolios,
rank symbols or start observation. The scenarios have no economic credit.
