# AI Trading Research Platform
# CHAT HANDOFF

Last updated: 2026-12-19.

## Current position

Phase: O5 - Operational research integration.

O5-A - Provider Integration: COMPLETE.
O5-B - Data Integrity: COMPLETE.
O5-C - Research Universe: COMPLETE.
O5-D - Signal Integration: COMPLETE.

Next: O5-E - Realistic simulated trade execution.

Git checkpoint: obtain actual HEAD using git log -1.
O5-D parent checkpoint: a6b8e46.
GitHub push and USB backup: deferred.

## Latest acceptance

O5-D: 41/41 targeted synthetic tests passed.
Execution time: 1.85 seconds.
Zero failures.
One non-blocking dependency warning.

Files:
- app/research_signal_integration.py
- tests/test_research_signal_integration.py

Accepted integration:
- Point-in-time research universe eligibility.
- Existing prospective momentum signal generator.
- Completed-session timing.
- Canonical security identity and sector mapping.
- Deterministic ranking and provenance fingerprints.
- Synthetic-only authorization safeguards.

## Next objective

O5-E - Realistic simulated trade execution.

Reuse existing accepted execution and capital-protection
infrastructure.

Integrate the accepted O5-D synthetic signal output.

Follow approved operational research contract:
- Simulated starting capital USD 7000.
- Real capital committed USD 0.
- Earliest entry at following exchange session open.
- Whole shares only.
- No margin or leverage.
- No duplicate active positions or repeated-signal increases.
- Maximum concurrent positions 5.
- Maximum position weight 20 percent.
- Maximum total exposure 90 percent.
- Minimum cash reserve 10 percent.
- Maximum sector exposure 40 percent.
- Maximum planned risk per trade 1 percent.
- Maximum aggregate planned risk 5 percent.
- Stop loss 5 percent.
- Profit target 10 percent.
- Maximum holding period 10 exchange sessions.
- Entry session counts as session one.
- Conservative stop-first same-bar handling.
- Adverse opening price for gaps through stops.
- Reject missing entry prices.
- Never fabricate execution prices.
- Block unresolved corporate-action evidence.
- Base commission assumption USD 0.
- Base slippage 10 basis points per side.

Reconcile unresolved execution semantics against existing
accepted infrastructure. Do not invent policy thresholds.

Do not implement O5-F persistent evidence storage.

## Restrictions

Market-data budget: USD 0.
Offline synthetic development only.
No network requests or dataset downloads.
No persistent market-data collection.
No production modifications or pipeline execution.
No historical backtesting or prospective operational execution.
No model training, promotion or replacement.
Preserve model_v33 and reserved evaluation data.
No paper or live trading.
No GitHub push without authorization.

Provider licensing and retention restrictions remain active.
Operational data certification is not established.
Configuration is not frozen.

## Development protocol

Follow docs/DEVELOPMENT_RULES.md.
Follow docs/SEGMENTED_DEVELOPMENT_PLAN.md.
Follow docs/OPERATIONAL_RESEARCH_CONTRACT.md.

Use actual Git and documentation evidence.
Do not repeat completed acceptance tests.
Do not invent policy thresholds or step identifiers.
Reuse existing accepted infrastructure.

Required response structure:
PROJECT POSITION / NEXT ACTION / EXECUTION / ACCEPTANCE.

Complete one segment per chat.
Update documentation and local Git checkpoint at closure.
