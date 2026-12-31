# Q2-D2B-3C — Option B synthetic execution V2

Base commit ee7f4905a366016b6f64d6c7baf77d030b156969. The new run_bound_execution entry point joins V2 evidence replay, per-security review and Fidelity portfolios. Existing entry points and frozen records remain unchanged.

Each captured request must identify unique tickers. Every reviewed security must cover the same 50 sessions. The projection takes the latest availability timestamp for each row across all reviewed securities on that day. Each portfolio receives only its signal dates. The manifest binds the source labels, full security report set, projection, evidence replay and execution inputs. Four cost scenarios each include momentum, liquidity, 20 random seeds and SPY, QQQ and cash references.

The 13 isolated tests use one captured request and 119 explicit missing sessions. They exercise the V2 evidence and history adapters with synthetic time, mocked binding reconstruction, replay, configuration, input hashing, benchmark preparation, market references and portfolio engine. They check dispatch and rejection behavior. Coverage remains below threshold. Native SQLite replay, actual calendar and engine integration, performance and economic assessment remain unverified. Full runs repeat parent verification for each portfolio and signal date.

No operational dates or permissions are granted. Shared warmup and historical eligibility remain unverified. Q2 remains open. Observation is 0/120. Trading is disabled. Budget is USD 0.
