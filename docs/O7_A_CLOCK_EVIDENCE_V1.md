# O7-A offline clock evidence review

The optional app.research_clock_evidence.review entry point wraps restricted
Level 1 review. It leaves the original interface, approvals and freeze intact.
Use tests/test_clock_evidence.py for the normalized synthetic input shape.
Retain the expected clock and request fingerprints separately. A fingerprint
detects changes against an existing reference and cannot authenticate a source.

UTC fields are Unix nanoseconds. Both monotonic readings must come from one
continuous clock. The modeled last good synchronization must precede or equal
the start. Service error 2 blocks even when the peer reports success. The
December 26 snapshot at 7:34 PM exhibited that combination.

The 1,800-second age and 50-millisecond elapsed difference boundaries are
synthetic test examples only. They carry no operational approval. Elapsed
difference measures clock continuity, not absolute UTC accuracy. The source
label is a fixture value and provides no authentication.

This module does not sample Windows, change polling, certify time accuracy,
prove independent receipt or collect market data. Native capture, validated
clock uncertainty, operational timing criteria and separate authorization
remain outstanding. All parent restrictions apply. No Level 2 fallback.
No project launch, submission, training or trading. Budget USD 0.
