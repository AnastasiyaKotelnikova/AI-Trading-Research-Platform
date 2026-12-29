# O9-J | Synthetic failure and recovery

Base 3155422920a91937f2be79c0de5fee57c11079b4. The existing O9-H entry
point remains fresh-only. It shares its calculation and final reconciliation
with O9-J through _finish. O9-J uses the unchanged G preparation and gateway.
No policy, market input, broker or operational permission changes.

Call research_o9_j.cycle(config, evidence, path, fixture_mode=True) with a new
temporary .synthetic.sqlite3 path. For a controlled interruption add
interrupt_after=N (1 through 13). Retain Interrupted.head outside the journal.
Reopen the same file with expected_head set to that value and no interrupt.
The caller must keep the directory alive. Never infer a trusted checkpoint
from a damaged file. A missing or uncertain checkpoint requires stopping.
A fresh call uses exclusive creation. No journal is repaired or overwritten.

The fixed prefix hashes cover genesis and 13 O9-H commits. On resume, the
journal replays its chain. The expected head, sequence and fixed fixture must
agree. Historical snapshots rebuild session context without sending committed
commands. Remaining commands use the gateway with the preceding pinned head.
The final recovery, position checks, daily marks and net fee reconciliation
are shared with H. Changes to the fixture require explicit requalification.

Desk runs one controlled interruption after the partial SIMC entry, then
reopens the same temporary journal and completes seven commands. Errors
withhold the new snapshot and propagate. Earlier HTML files may remain.
Desk discards temporary state on exit. This exercise does not resume across
Desk launches or certify power loss, durable external anchoring, concurrent
writers or any operational trading. No observation clock starts.

Run python -B -m unittest discover -s tests -p test_research_o9_j.py -v
and python -B tests/test_scanner_desk.py with the committed pins.
Acceptance requires identical full reports after every boundary, no duplicate
dispatch, six fills, ten sessions, zero final positions and net 7064.0748
after the 0.12 assessment. All amounts are synthetic.
