# O9-H synthetic cycle

Call research_o9_h.cycle(config, evidence, path, fixture_mode=True) before
read-only rendering. Use the verified Desk policy, native sample and a fresh
temporary .synthetic.sqlite3 path. The cycle runs O9-G once. Discard the
temporary run on any error. It does not resume an interrupted batch.

The fixture buys 32 SIMA, 20 SIMB and 30 of 48 SIMC shares, canceling 18.
SIMA reaches its target on day one. SIMB gaps below its stop on day two.
SIMC exits at the tenth close. Fictional daily bars are defined in _bar.
Entry and gap decisions use opening prices. Daily threshold events are
recorded at close using the existing exit convention. Logical fill events
follow order events by a microsecond. This does not model market latency.

The unchanged gateway_before_sell_assessment includes slippage but excludes
the provisional sell assessment. It must be identified as such in Desk.
Use net for after-assessment balances and transactions. Each sale closes
one position in one fill. Reinvestment and partial sales are unsupported.
The assessment is rounded up per order and deducted once in the derived
report. It does not alter the generic journal or the frozen cost policy.
Daily marks are reconstructed from fixture bars by build_paper_ledger.
Final recovery rechecks journal state and reconstructs net results.
The fixed example ends with 7064.1948 USD before assessments and 7064.0748
after them. This is a software fixture with no economic acceptance.

Scanner Desk rendering is a separate integration step. No operational
authority, observation start, broker or market data is involved.
