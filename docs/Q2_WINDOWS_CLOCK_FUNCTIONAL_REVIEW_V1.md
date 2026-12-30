# Q2 Windows Clock Functional Review V1

Date: 2026-12-30

Source checkpoint:
b62e8eae3de67f71f41e6b725585e357b3c7041d

## Disposition

Windows automatic synchronization: FUNCTIONAL PASS.
Native timing qualification: OPEN / BLOCKED.

The assessment is based on owner-provided Windows
diagnostic output. No independent UTC accuracy
measurement was performed.

## Windows configuration

- W32Time service: Running.
- Startup mode: Automatic.
- Service status: OK.
- Time zone: Eastern Standard Time.
- UTC offset: -05:00.
- NtpClient enabled: 1.
- InputProvider: 1.
- Type: NTP.
- NtpServer: time.windows.com,0x9.
- SpecialPollInterval: 1800 seconds.
- MinPollInterval: 10.
- MaxPollInterval: 15.
- NTP server provider: Disabled.
- ForceSynchronizeTime task: Enabled.
- SynchronizeTime task: Previously reported disabled.

Enabled task triggers do not independently establish
that the corresponding scheduled task is enabled.

## Successful synchronization

Previous successful synchronization:
2026-12-30 14:39:59 local time.

Latest successful synchronization:
2026-12-30 15:09:59 local time.

A new successful synchronization was observed
30 minutes after the previous successful sync.

No manual synchronization was requested during
the diagnostic procedure.

Latest peer status:

- State: Active.
- Mode: Client.
- Peer stratum: 4.
- Local stratum: 5.
- Reachability: 255.
- ValidDataCounter: 8.
- Resolve Attempts: 0.
- LastSyncError: 0.
- Authentication: NoAuth.

Latest local status:

- Leap Indicator: 0.
- State Machine: Sync.
- Last Sync Error: 0.
- Root Delay: 0.0812396 seconds.
- Root Dispersion: 0.1817600 seconds.
- Phase Offset: 0.0758349 seconds.
- Time since Last Good Sync: 243.4888580 seconds.
- Reported poll interval: 2048 seconds.

Local diagnostic timestamp:
2026-12-30T15:14:09.6004584-05:00

Corresponding UTC timestamp:
2026-12-30T20:14:09.6004584+00:00

## Previous error disposition

The earlier stale time data error was followed
by a successful synchronization.

The earlier DNS warning was followed by valid
NTP data and successful synchronization.

The elevated configuration query succeeded.

The earlier event-display timestamp discrepancy
was not independently reconciled against raw
event XML. Current local and UTC timestamps agree.

## Functional conclusion

The observed Windows configuration supports
working automatic synchronization.

No service restart, registry change, server
replacement, additional task activation or
manual synchronization is presently justified.

No claim of long-term stability is established.

## Assurance limitations

The peer reports NoAuth.

Local NTP measurements do not independently
certify UTC accuracy.

This review does not establish:

- Authenticated time-source qualification.
- Native capture-time evidence.
- Independent receipt evidence.
- Matching RFC3161 timestamp evidence.
- Applicable contemporaneous revocation evidence.
- Compliance with all Q1 timing thresholds.
- Native Level 1 or Level 2 qualification.

Preserve all existing assurance requirements.

Reconfirm applicable clock conditions at any
future authorized native capture.

No new operational authorization is granted.

System settings modified: NO.
Existing tests repeated: NONE.
Operational authorization: NO.
Observation: 0/120.
Launch: BLOCKED.
Budget: USD 0.
