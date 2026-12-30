# Q3–Q5 | Quarantine and reconstruction reconciliation

30 December 2026 · Read-only assessment · USD 0
Owner-reported baseline `378fb25101f6d32b4f666b4b74f1f609a69e088c`

**Close the manifest accounting review. Keep quarantine in force.** All 34 symbol records and their 17,081 reported candidate ML rows can be assigned to a group. The counts are from the original quarantine inventory. They do not establish which individual rows were reconstructed, used for training or eligible for evaluation.

## Reconciliation

| Membership | Symbols | Original ML rows | Share |
| --- | ---: | ---: | ---: |
| Reconstructed with preliminary pass | 25 | 12,332 | 72.20% |
| Held despite preliminary pass | 3 | 1,475 | 8.64% |
| Held for review | 2 | 1,946 | 11.39% |
| Held after failure | 1 | 193 | 1.13% |
| Absent from the recovery result map | 3 | 1,135 | 6.64% |
| Total | 34 | 17,081 | 100.00% |

The six held names account for 3,614 original rows. Together with three names without results they account for 4,749. The 31 recovery entries include 28 preliminary passes, two reviews and one failure. The reconstructed group contains no review or failed entry. All 31 available original fingerprints agreed across manifests and all 25 reconstructed source references agreed with recovery hashes. These are cross-record comparisons, not fresh verification of every underlying file.

## Exceptions and next evidence

| Symbols and original ML rows | Recorded disposition | Minimum useful next record |
| --- | --- | --- |
| BTOC 278, CTNT 423, GRML 774 | PRELIMINARY_PASS and explicitly held | Contemporaneous selection or exclusion rule, decision log or named exception explaining the hold |
| DFSC 978, MSLE 968 | QUARANTINED_REVIEW and held | Individual review findings with dated source and adjustment evidence |
| HCWC 193 | FAILED and held | Sanitized error category from the retained result and a linked run record. No retry. |
| CSAI 100, ONFO 703, SMXT 332 | No entry in this recovery result map | Original named request list or an execution ledger. The integer requested_symbols cannot establish individual inclusion or omission. |

All five held entries with row counts have equal reported original and recovered counts and a last date of 11 November 2026. Neither fact explains selection. The screening metadata contains upward_ratio, downward_ratio and minimum_each_direction. Their names alone cannot establish individual defects or a hold rule.

## KIDZ and the November coverage question

KIDZ belongs to the 25 reconstructed names. Its 32 original ML rows remain covered by quarantine. The current history matched the quarantined original. The separate 404-row research candidate matched the reconstruction source reference. The current cache differed from both. No replacement, release or historical model use follows from this.

The quarantine and recovery manifests report creation times of 22 November 2026 at 19:49:38.042158 and 20:08:35.794636 UTC, respectively. Their separation is 18 minutes 57.752478 seconds. These report times cannot date the earlier OHLC retry or establish availability on 12 November.

## Disposition and scope

Use new dated records only to resolve the corresponding gap. Without a decision record, keep the reason unknown. Do not rerun the reconciliation on unchanged inputs. Q3 still requires actual prior-use and label endpoint evidence. Q4 still requires original point-in-time evidence and native ranking remains quarantined. Q5 still requires real prestart coverage and continuity. Keep Q2 independently blocked, Q6 unapproved and observations at 0/120.

Basis — owner-supplied source identity, complete provenance chain and exception governance outputs, and the held_symbols list in Q3_Targeted_Provenance_b5622ef.txt, lines 1451–1456. The supplied Q3–Q5 text exports contain the held list but no separate named explanation for the three preliminary passes. The current Windows checkout was not independently inspected. No acceptance reruns, project edits, market requests, model training, policy changes or operational authority.
