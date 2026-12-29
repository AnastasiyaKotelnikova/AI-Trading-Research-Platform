# Optional Windows Time check

Base 8494c1f403cdebba397ca1ec30d702f2a6534c7d. Offline diagnostics only.
From the repository root, run python -I -B scripts/scanner_desk.py --clock
for a one-time reading, or python -I -B app/research_windows_clock_v1.py --check
for JSON. A blocked JSON diagnostic returns exit code 2. No refresh, clock
changes, time server requests or observation captures are performed. The panel
appears only with --clock. Default Scanner Desk output stays reproducible.
The optional HTML includes local diagnostic details in its temporary file.

The English Windows parser expects one configured peer and US date formatting.
Missing, malformed, stale and contradictory responses block the diagnostic.
The inherited 1800 second and 50 millisecond examples only compare reported
age and elapsed clock intervals. Offset, dispersion, peer polling and peer
authentication are displayed for review. A reported sync can coexist with
NoAuth or an out-of-range peer poll value. No absolute accuracy guarantee.

review_with_clock accepts the existing synthetic research_clock_evidence.review
arguments. It keeps the original review and local sample separate. Either may
block the combined diagnostic. No sample can upgrade a fixture, qualify a
provider, prove independent receipt or authorize operation. The panel displays
only the local sample. Observation, submissions, training and trading remain off.
