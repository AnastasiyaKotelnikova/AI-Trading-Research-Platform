# O7-A | Read-only SQLite integration with the prospective scanner

Base 4be7837. This optional adapter connects the accepted synthetic window
store to the existing provider fixture review and prospective signal engine.
No changes to the Desk, legacy Yahoo path, scheduler, database schema or
trading code. There is no automatic scanner launch or operational input.

Use research_alpaca_scanner.scan with a dedicated temporary path, current
externally retained expected_head, selected window receipt, explicit
expected_scenario and fixture_mode=True. Retain the output report fingerprint
separately and pass it to replay as expected_report. Keep the intended scenario
selection outside the database. The base head alone cannot authenticate absence
of an action scenario. Never change the intended selection after a failure.

For an explicitly selected base example pass expected_scenario=None and
supply the pinned V2 fictional ledger and expected_ledger. The original
provider bytes and normalized rows are verified against the canonical fixture.
The V2 review reconciles them with the ledger, checks history and quarantine,
and invokes the existing scanner only for eligible synthetic input. The price
series coincide only in this complete synthetic no-event case. Indicators use
adjusted closes. Dollar volume uses raw close and volume. The report shows
metrics and fictional order of symbols without emitting order approvals.

For an action example pass the retained scenario anchor and omit the base
ledger arguments. The stored scenario is replayed in the same read transaction.
The report summarizes the adjustment effects. The whole batch remains blocked
from ranking. Missing or unexpected scenarios, changed anchors or corrupt
evidence stop the request. There is no fallback to the other input path.

The January 14 fixture has 33 pending dates. March 4 is a test date only.
The rising fixture ranks SIMB then SIMA. The flat fixture has no candidates.
The split, reverse split and dividend examples each change 48 earlier SIMA
closes while leaving SIMB unchanged. These are software checks only.
Native V1 remains quarantined. No observation, economic credit, collection,
training, paper trading or live trading. No independent assurance is implied.
