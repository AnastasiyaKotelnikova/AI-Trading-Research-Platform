## Option B v1 conditional calendar

XNYS 2027-01-14 through 2027-07-08. Interim 2027-04-12.
Minimum 57/60 and 114/120. Original O6 freeze and examples preserved.
See docs/O6_D_OPTION_B_V1.json. No observation or trading authorized.

Pre-start window 2026-11-02 through 2027-01-13. No October dates.
Previously inspected November and December history is restricted to
point-in-time indicator initialization. Holdout and independence rules prevail.
Session eligibility cannot establish actual availability or independent receipt.
Independent dates, history eligibility and operational binding remain pending.
No launch, extension, backfill or model training. Missed start needs new approval.
Budget USD 0. Economic acceptance remains unestablished.
Amendment SHA256 276a3a1f7a4f3b33a677203d13114cac16ce1d2451aa234e322afbb26e76900f

## 2026-12-24 - Option B synthetic history replay

Windows acceptance used two synthetic symbols with 50 sessions each.
One session persisted in temporary SQLite storage and replayed twice
with identical results. Separate JSON declarations were restored and
checked against the original digest. Temporary evidence was removed.

- Rolling windows 9/9. Historical input rejections 8/8.
- Purpose and timing rejections 5/5. Missing classification rejected.
- Pre-capture rejections 7/7. Replay rejections 6/6.
- History fingerprint 02156468caf63145de1e4f7f85ceea9d8a63bc97d69c273ec4a4404510114063
- Replay fingerprint 638fa412d00627ea3882aba93339b44fd22477260b268e3cd13634a8579c0bb4

The explicit capture_option_b and replay_option_b functions in
app/research_option_b_history.py use caller-supplied declarations
and a digest. Legacy routes remain unchanged. Independent evidence
and durable retention of declarations remain open. The original
freeze and conditional calendar are preserved. No operational
authorization, observation, training, promotion or trading. Budget USD 0.
