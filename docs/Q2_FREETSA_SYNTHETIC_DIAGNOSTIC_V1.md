# Q2 synthetic timing diagnostic | 2026-12-31

Q2 remains OPEN. The single authorized synthetic run is complete. No retry is authorized.
Project baseline `4a081d6572c5b4f7465256b0803d6c3857eba8fe`.

## Original diagnostic

One OCSP POST followed by one RFC 3161 FreeTSA POST returned HTTP 200 each.
The timestamp request used the digest of 32 random synthetic bytes.
The original verifier reported SYNTHETIC_SIGNATURE_AND_POINT_CHECKS_PASSED.
The offline review checked integrity and local consistency without repeating signature verification.

- Windows reported root dispersion 3.8294753 s both before and after the run, above the 2 s limit.
  Phase offset was 15.1873 ms. Sync ages were 74.7478652 and 75.7792469 s.
- The signed interval was 05:22:55.346 through 05:22:56.348 UTC, including 500 ms
  signed accuracy and 1 ms allowance. Local capture preceded its lower edge by 450.0448 ms.
  Wall and monotonic elapsed times were 998.4026 and 1000 ms, differing by 1.5974 ms.
- OCSP thisUpdate and producedAt were both 05:22:55 UTC. At the two local reference
  points the ages were 0 and 1 s. nextUpdate was absent. Nonce binding was unverified.
  These point comparisons do not establish coverage over the full uncertainty interval.

## Later Windows status

The owner supplied a separate console reading outside the evidence inventory.
Windows reported last successful sync at 00:51:40 local time on 2026-12-31.
The reading came 186.002625 s after that sync. Source was time.windows.com,0x9,
stratum 5, last sync error 0, phase offset 8.6157 ms and root dispersion 1.8327653 s.
This single reading meets the dispersion threshold only for that sample.
It cannot qualify the earlier exchange or demonstrate sustained accuracy.

## Remaining limits

Absolute UTC error and continuity, independent receipt timing and native capture
remain unverified. No joint qualification, policy change or operational approval.
Observation clock unstarted (0/120). Trading disabled. Cost USD 0.

## Local evidence references

Only SHA256 references are recorded. Raw artifacts remain outside the repository.

- inventory.json (19 entries) `8cf3031f34862a5b63843d93bc1b2305ee8a7632a00c93e0d627909d906752ce`
- Q2-Offline-Review-8cf3031f.json `ed57e5202faa23a037f81e24ae09264825941de2068aaf58b242ea5d8f1f617e`
