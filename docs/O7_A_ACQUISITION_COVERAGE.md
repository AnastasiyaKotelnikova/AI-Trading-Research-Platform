# O7-A | Acquisition coverage review

Offline comparison only. This optional module reads a V1 acquisition in
memory and calls review_v1 with the existing benchmark and position restrictions.
Pass the original acquisition anchor as expected_source and retain the
inventory fingerprint independently as expected_inventory. Never regenerate
a trusted anchor from the candidate in a real review.

The inventory has source (acquisition fingerprint) and rows. Each row carries
symbol, session, asset ID in asset, exchange, issuer cik, sector, bar_hash
(protocol fingerprint of the normalized bar), available_at (UTC or offset
time when the combined evidence was available), prior_use, holdout, actions
and adjustment_factor. See tests/test_acquisition_coverage.py for examples.
The tests derive synthetic rows for controlled fault injection only.

The narrow agreement case covers a stable listing and sector, UNUSED history,
no holdout, explicit empty daily event lists and unit factor expressed as "1".
A changed listing, dated classification, non-unit factor or action requires
review. An empty provider response cannot supply the daily declaration.
Pending dates count once across symbols. Review issues at batch level as well
as by_symbol. Invalid anchors and duplicate keys raise exceptions.

Agreement compares declarations to the snapshot. It cannot authenticate
history, establish complete event coverage, prove receipt time, resolve
actual corporate actions or release quarantine. V1 remains unchanged.
No ranking, economic credit, observation, collection or trading is enabled.
No calendar change. March 4 is a test fixture only.
