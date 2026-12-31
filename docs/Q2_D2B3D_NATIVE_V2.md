# Q2-D2B-3D — Native synthetic integration

Base 926203c3317fa65ace09271f000626c201850622. One targeted test uses the existing synthetic calendar candidate, V2 binding, temporary SQLite capture and replay, per-security history review, benchmark preparation and Fidelity engine. The test uses no mocks. Dates belong only to the fixture.

Of 120 ordered session records, sessions 1 and 118 have synthetic requests with two securities and 50 observations each. The other 118 explicitly record missing evidence. Complete synthetic execution prices are separate from signal evidence. Both coverage gates must remain false. This bounded case exercises ordinary and forced exits while limiting repeated calendar reconstruction.

The test checks the four cost scenarios, six portfolio curves per scenario, seeds 42 through 61, positive sell assessments, liquidation, fingerprints and closed permissions. A pass establishes integration for this sparse fixture only. Full-coverage execution, economic assessment, actual eligibility and shared warmup qualification remain unverified. Q2 remains open. No collection, observation, model use or trading is authorized.
