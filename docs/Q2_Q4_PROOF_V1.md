# Q2 and Q4 proof replay V1

Offline synthetic first signal only. Parent bd89789. No submission, retry, new calendar or operational approval.

Use research_q2_q4_proof_v1.prepare on the original Q4 SQLite prefix immediately
after its first capture. Supply the independent snapshot, head and previously
pinned plan. Retain the exact returned O7A_SYNTHETIC_CHAIN_V1 bytes and SHA256.
The derived Option B view, final head with gaps and isolated diagnostic manifest
are different objects. Preparation alone grants no trust.

For replay supply the independently retained binding, plan, Q1 V2 bundle pin,
context, full head, original timing structure and raw RFC 3161 query, reply and
OCSP bytes. Only the two binary fields in assurance_inputs may be omitted when
supplying the bytes separately. Preserve the original request, full response,
clock envelope, receipt, declaration pins, original source bundles and Q4 links.
Never derive expected anchors from an untrusted replay. Q4 checks the original
prefix through O7 and Q1 before the Option B projection. The parent checks the
timestamp imprint, nonce, signer, certificate, revocation at required endpoints,
availability, deadline, quarantine and all eight timing thresholds. Any exception
blocks acceptance. No backfill or retrospective credit.

The new suite checks one synthetic capture and 119 explicit gaps. The positive
routing case simulates TSA metadata and OCSP. Separate tests exercise real offline
verification of an archived signature against its own imprint, rejection against
the Q4 imprint, stale OCSP rejection and rejection through both verifier boundaries.
The OCSP rejection test does not establish fresh status. The archived response can
fail the existing OpenSSL 86400-second CLI check before the 60-second policy check.
Neither limit changes. No successful live proof for this chain is claimed.

Local receipt and UTC accuracy remain assumptions. No independent receipt,
certified UTC, OCSP nonce binding or signed expiry claim. No observation, ranking,
model, trading or launch permission. Q2-Q5 open, Q6 unapproved, 0/120, USD 0.
Frozen configurations, historical evidence, quarantine, holdouts and statistical
rules remain unchanged.
