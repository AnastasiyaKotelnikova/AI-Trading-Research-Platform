# O7-A | Dated identity and sector review

Use app.research_dated_classification.review with fixture_mode=True and
the existing acquisition coverage inputs. See tests/test_dated_classification.py.
This optional comparison runs after V1 quarantine. It never feeds ranking.

Supply a separately anchored manifest with inventory (the inventory digest),
taxonomy (FF12_TAXONOMY) and rows keyed by symbol and session. Each includes
asset, exchange, cik, received_at and sha256 of the retained synthetic SEC
submission bytes. Supply documents keyed by SHA256. Identical bytes may be
reused only with a distinct dated declaration for each session. Keep the
expected manifest digest separate. The tests construct anchors for fault
injection only.

The fixture convention requires receipt on that UTC date by both the
inventory availability timestamp and the decision. This is not a production
timing policy. The adapter cross-checks the listing against the roster and
inventory and derives FF12 from the document. A different SIC within the same
sector requires review. A mismatched association or sector rejects the input.
A matching declaration cannot clear a holdout or other coverage issue.

This checks consistency only. The asset association and receipt times are
declarations. No proof of publication, historical identity, independent timing
or provider authenticity follows. No ETF classification inference. No native
2024 evidence, market requests, launch, collection, model changes or trading.
The separate 2024 pilot package remains pinned to 9e63194. Do not reset
the working branch or bypass its checkpoint to run it after this commit.
