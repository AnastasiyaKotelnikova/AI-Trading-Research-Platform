# Alpaca Provider Qualification

Date: 2026-12-19
Phase: O4
Decision: CONDITIONALLY ACCEPTED
Provider: Alpaca Basic
Monthly market-data budget: $0

## Segment Results

- O4-A: COMPLETE - Basic account and credentials.
- O4-B: CONDITIONAL PASS - Personal non-commercial use.
- O4-C: PASS - API connectivity and feed access.
- O4-D: PASS - Historical coverage qualification sample.
- O4-E: PASS - Corporate-action qualification sample.
- O4-F: CONDITIONAL ACCEPTANCE.

## Technical Evidence

Historical feed: Delayed SIP
Latest quote feed: IEX
Historical adjustment: Raw
Minimum SIP delay: 15 minutes
Operational safety delay: 20 minutes
Provider rate limit: 200 requests/minute

Historical sample:
- Symbols: AAPL, MSFT, SPY
- Period: 2021-07-23 through 2026-12-18
- Valid observations: 4077
- Session coverage: 100 percent
- Missing sessions: 0
- Duplicate dates: 0
- Invalid OHLCV records: 0
- Pagination: PASS

Corporate-action sample:
- Cash dividends: 12
- Stock splits: 1
- NVDA 10-for-1 split: PASS
- Validation errors: 0

## Licensing Evidence

Public documentation supports personal non-commercial use.
Alpaca representative guidance supports local retention,
offline research, backtesting and derived research reports.

Sources:
https://files.alpaca.markets/disclosures/alpaca_terms_and_conditions.pdf
https://docs.alpaca.markets/us/v1.4.2/docs/about-market-data-api
https://forum.alpaca.markets/t/sip-data-collection/19863

Account-specific agreement review remains a limitation.
Public guidance is not account-specific written authorization.

## Usage Restrictions

- Strictly personal and non-commercial research.
- No redistribution or resale.
- No public market-data publication.
- No raw market data committed to GitHub.
- No credentials committed to GitHub.
- No paid subscription without explicit authorization.
- Persistent market-data collection remains gated.

## Remaining Limitations

- Full-universe coverage not certified.
- Independent price accuracy not certified.
- Reverse-split coverage not certified.
- Ticker identity continuity not certified.
- Corporate-action announcement timing not certified.
- Real-time consolidated SIP unavailable.
- IEX quotes are not consolidated market quotes.
- Account-specific retention conditions not independently verified.

## Integration Requirements

- Explicit feed configuration.
- Complete pagination.
- Exchange-session validation.
- Rate-limit protection.
- Fail-closed data validation.
- Corporate-action verification.
- Research and production data isolation.

## Protection Boundaries

No model training.
No champion replacement.
No reserved evaluation data modification.
No paper trading.
No live trading.
No production deployment.

## Next Phase

O5 - Operational Research Integration.

Provider acceptance permits offline integration preparation.
Persistent collection and operational execution require
separate authorization and applicable licensing confirmation.


## Alpaca permission | DONE | 2026-12-29

The owner confirmed permission for the existing personal research scope,
including local retention. Treat this requirement as complete. Do not ask
again for the permission email or screenshot for this scope.
See [owner confirmation](ALPACA_OWNER_CONFIRMATION.md).
