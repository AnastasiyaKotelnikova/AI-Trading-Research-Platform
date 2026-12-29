# O7-A | Read-only synthetic action and price reconciliation

Base 31eaf78. The module research_alpaca_adjustments uses the existing
V1 quarantine, detached bar window fingerprints and validate_adjustments.
It checks a separate synthetic ledger against original provider-format
action pages. API candidates remain unverified. Only the separate synthetic
ledger supplies explicit fixture assertions. A matching digest establishes
consistency only. Keep source, window, ledger and store anchors separately.

review accepts a bundle, expected_source, expected_windows, ledger,
expected_ledger and fixture_mode=True. See tests/test_alpaca_adjustments.py
for the example format. Require exactly the two fictional asset identities,
one complete coverage declaration per asset, 50 adjusted closes per asset,
an offset-aware availability timestamp and one matching ledger entry per
reported event. Missing coverage blocks even when action pages are empty.
Unsupported or unresolved events, out-of-window dates, late evidence and
price mismatches raise errors. No partial results are returned.

For the flat USD 20 fixture, earlier closes become USD 10 after a 2-for-1
split, USD 100 after a 1-for-5 reverse split, or USD 19 for a USD 1 cash
dividend. The ex-date close stays raw. These are separate in-memory examples.
No positions, dividend receivables or portfolio balances are calculated.

replay uses the temporary store path, expected_head, the selected window
receipt, ledger, expected_ledger and fixture_mode=True. It verifies the
store and selected binding in one read transaction. The existing SQLite
allowlist still covers no-event fixtures only. No action-bearing bundle
is written, and raw bars are never overwritten with adjusted closes.

This optional review cannot prove provider completeness, security continuity
across CUSIP changes, publication timing or eligibility for ranking.
Operational data ingestion, observation, economic credit, training and
trading remain disabled. No external calls. Budget USD 0.
