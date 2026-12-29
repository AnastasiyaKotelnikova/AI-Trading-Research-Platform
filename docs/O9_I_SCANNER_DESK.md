# O9-I Scanner Desk

Run python -I -B scripts/scanner_desk.py from the repository root after
O9-G and O9-H have been committed. The existing Desk launcher now runs one
fixed offline cycle. No server, live inputs or broker controls are available.

The historical V4 reference is retained. The committed loader resolves five
explicit O9 dependencies by Git blob ID alongside the existing dashboard pins.
The cycle uses a fresh temporary directory with a single allowed journal.
Rendering runs after the journal write window closes. An error stops the run
without publishing a fallback account. The journal is discarded on exit.

Candidate cards estimate sizing at the close. Simulated trades shows the
next-open orders, partial cancellation, execution prices, exits, daily net
equity and cash after each fill. The unified account and risk sections show
the original journal before sell assessments. The cycle panel deducts the
provisional assessment once. Option B results remain independent.

Run python -B tests/test_scanner_desk.py for the isolated snapshot, V4
baseline, dashboard gates and cycle rejection checks. No observation,
economic acceptance or operational authorization follows from this fixture.
