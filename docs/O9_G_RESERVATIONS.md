# Scanner Desk synthetic reservations

At base 1400e52, research_o9_g.reserve consumes the third return value of
scanner_desk.native and the verified Desk configuration. Call only with
fixture_mode=True and a fresh temporary path ending in .synthetic.sqlite3.
Run before the read-only HTML phase. This segment does not modify Desk rendering.

The three fictional next-session opens are 41.00, 66.50 and 27.50 USD.
The historical Desk close-based sizing cards remain illustrations.
O6 sizing uses a conservative one-share Fidelity sell assessment at the stop.
The journal supports entry reservations here. Its generic cost configuration
does not charge the sell assessment. Do not extend this run to sales until
the per-order assessment is accounted for in execution, ledger and replay.

Each command commits separately. On error discard the temporary run and
publish no snapshot. A new run starts empty. Reopening and replaying a
partially committed batch is tested separately with retained journal heads.
No broker, observation start, performance claim or operational approval.

Run from the repository root with the project environment active.

    python -B -m unittest discover -s tests -p test_research_o9_g.py -v
