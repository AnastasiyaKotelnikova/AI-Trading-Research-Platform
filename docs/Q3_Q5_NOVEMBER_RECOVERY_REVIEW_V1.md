# Q3–Q5 | November 2026 recovery evidence

30 December 2026 · Standalone addendum to Q3_Q5_OFFLINE_REMEDIATION_ROADMAP_V1.md
Owner-reported baseline `378fb25101f6d32b4f666b4b74f1f609a69e088c`

**Disposition.** Close the question of how the 261 current file tags partition across the two saved tradable lists and retry group, conditional on the same unchanged snapshots. Keep actual historical membership, availability, prior use and qualification open. No repair is proposed.

## Inventory reconciliation

The owner reported five matching file hashes for the four backup lists and the KIDZ reconstruction candidate. The four staged lists matched their current counterparts byte for byte. The source listings carry creation strings for 29 June and 12 November 2026 at 18:01, with no timezone supplied. The tradable CSV files themselves had no reported creation footer. The roster comparison is a comparison of saved versions. Intraday availability, effective membership and actual use require separate evidence.

| Saved tradable-list relationship | All symbols | Current history includes 12 November | Without that date |
| --- | ---: | ---: | ---: |
| Added | 110 | 110 | 0 |
| Retained | 3,947 | 150 | 3,797 |
| Removed | 150 | 1 (PIM) | 149 |
| November list, added plus retained | 4,057 | 260 | 3,797 |

The final row is a subtotal. The older list has 4,097 symbols. No 12 November tag was outside both lists. Coverage of the November list is 260/4,057 or 6.41%. All 3,797 missing dates are in the retained group. Removing PIM or filling DIT would leave the broad gap unresolved.

Of 153 retry tags, 151 have a current 12 November row. They comprise 150 retained tags and PIM. DIT and PAPL were the two retry exceptions. The retry group contains no additions. The 110 additions and the 151 covered retry tags are disjoint subsets of the reported 261 and exhaust that set. The earlier 110 tags outside the prior backup groups therefore coincide with the additions if the snapshots are unchanged. The comparison does not establish which process wrote a row.

Of the 110 additions, 109 also had a current 11 November row. Since only one of all 261 lacked that earlier date, all 151 covered retry tags had both dates in current history. Historical date labels alone cannot establish when these rows became available.

The 191 cache backup tags split into 153 retry, 37 targeted and SQFTW alone. The sets are disjoint. This is a file inventory, separate from November list coverage.

## Five exception traces

Each cell gives the reported row count and last date in 2026. The before-update and before-retry summaries match for the first four symbols. SQFTW has no retry copy. No targeted-cache copy was found for any of the five.

| Symbol | Before update | Cache before repair | Current history | Current cache | History row count less current cache |
| --- | --- | --- | --- | --- | ---: |
| KIDZ | 325 · Jul 23 | 403 · Nov 11 | 404 · Nov 12 | 404 · Nov 12 | 0 |
| PIM | 1,254 · Jul 21 | 1,254 · Nov 11 | 1,335 · Nov 12 | 1,255 · Nov 12 | +80 |
| PAPL | 682 · Jul 23 | 759 · Nov 10 | 760 · Nov 11 | 760 · Nov 11 | 0 |
| DIT | 1,254 · Jul 21 | 1,254 · Nov 11 | 1,334 · Nov 11 | 1,254 · Nov 11 | +80 |
| SQFTW | 1 · Jul 17 | 2 · Nov 11 | 1 · Jul 17 | 2 · Nov 11 | −1 |

- KIDZ matches the reconstruction candidate in count and first and last dates. Only the candidate's hash was matched to its manifest. Equality of all three files is unproved.
- PIM and DIT both have history starting 22 July 2021 and cache starting 12 November 2021. The earlier start could account for the 80-row difference. Only a date-set comparison can show whether all 80 precede the cache window. PIM is outside the November list. DIT remained listed.
- PAPL was removed. Its history and cache end on 11 November. Removal is insufficient to explain the missing row, since removed PIM has one.
- SQFTW has a November 11 cache row absent from current history. Both end before November 12. Preserve the discrepancy. No inference about exclusion, instrument type or eligibility follows.

All inspected, present files reported zero duplicate dates and zero invalid date strings under the supplied parser. That parser checked the shape of date prefixes. It did not validate prices, row contents, exchange calendars or source authenticity. The folder labels and count changes do not date a write or demonstrate a causal repair.

## Decision and next evidence

1. **Q3.** Keep the membership comparison. Prioritize existing dated run manifests or logs tying an exact source version to the November update, retry and universe installation. Seek start/end timestamps with timezone, per-symbol outcomes, input and output digests and as-of roster identity. For historical model use, separately require run-to-dataset linkage, per-security future-label endpoints, prior-use history and holdout exclusions. Unknown stays unknown.
2. **Q4.** Preserve native V1 quarantine. The 3,797-symbol finding concerns a single date and one saved list. The separate earlier source finding of 25 absent sessions affecting 33 windows remains open. Never sum those counts. Seek previously unreviewed contemporaneous originals with dated identity, decision-time availability, revisions, classifications and corporate-action coverage. A later cache cannot substitute.
3. **Q5.** November 12 is shared by both initial windows and affects the first eight signal windows. Preserve the 13/13 historical configuration result. Actual coverage and identical common rows and declarations for 49 shared sessions still need evidence. No backfill or calendar amendment.
4. **Stop rule.** Without new dated records, pause attribution. A further comparison of these summaries cannot establish historical timing. Q2 remains independently blocked. Q6 remains unapproved.

Basis is the owner-supplied hash, staging, cross-match, recovery-group and exception-date outputs plus the prior roadmap. The Windows files were not directly inspected here. No repository write, acceptance rerun, external request, price evaluation, training or operational authorization. Observation 0/120. USD 0.
