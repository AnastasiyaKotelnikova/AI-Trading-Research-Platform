# O9 offline fixture integration

O9-A defines a closed synthetic profile without a broker, endpoint or credentials.
This is an offline configuration exercise only. It cannot verify account permissions.
O9-D is prohibited. No paper or live account is selected.

O9-B and O9-C reuse SyntheticPaperGateway and SyntheticPaperJournal. Opt in
at fixture creation with o9_cap set to a positive integer dollar amount.
Existing uncapped fixtures remain supported outside the bounded review.
The cap is reconstructed from genesis. Use dispatch(request, expected_head=...)
for synthetic mutations. Journal.apply checks the previous head inside its
write transaction, including for retries. The user must retain the last
trusted head separately. A stale writer must reconcile before retrying.
The controller checks projected holdings and pending reservations.
Test amounts ($7,000 synthetic cash and a $1,000 cap) and deliberately
permissive percentage limits isolate the absolute cap. They are not approvals.

A committed halt_new_exposure with timestamp and reason replays through the
controller. Pending buy fills and new buys are blocked. Cancellation and
simulated exits remain available. There is no resume command. A stale head,
unavailable database or failed commit can prevent a halt from being recorded.
Treat any such failure as a stop condition. Do not assume independent shutdown.
The journal cannot prevent direct access by code in the same process.

O9-E reuses the dashboard and its independent reconciliation calculation.
Review a recover response with the separately retained expected journal head
and controller policy fingerprint. A head from a newly recovered journal alone
cannot authenticate its history. Temporary SQLite storage is not immutable.
The report describes fixture balances, reservations, positions, pending orders,
realized and unrealized P&L. No economic decision follows from fixture results.

O9-F always reports BLOCKED. Outstanding requirements include O7 and O8
disposition, authorized broker configuration and permissions, independent risk
and policy enforcement, a single protected execution path, independently anchored
audit history, emergency shutdown under storage failure, broker reconciliation,
operational monitoring and separate owner authorization. The synthetic tests
establish none of these operational permissions. No account connection, model
change or observation clock is part of this package.
