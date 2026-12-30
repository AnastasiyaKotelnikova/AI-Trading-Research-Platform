# Q1 V2 | Restricted local receipt

The owner approved the proposal at 8ba61875043d743dfc0bbbf09bdce1ae4564776d
for F3 offline implementation. This decision supersedes the pending proposal
status for that scope only. The original proposal and V1 remain preserved.

Call app.research_q1_timing_v2.review explicitly with fixture_mode=True,
profile RESTRICTED_LEVEL_1_LOCAL_RECEIPT and purpose PERSONAL_NONCOMMERCIAL.
Only a preselected restricted Level 1 fixture may use this alternative.
No routing from failed independent receipt checks or Level 2 is provided.
Level 2 still requires independent receipt and provider and security audits.

Preserve original inputs and separate expected anchors. The bundle anchor
uses research_local_receipt_v1.fp over profile, purpose, policy_sha256,
evidence (the expected V1 supplementary evidence fingerprint), receipt
(the receipt fingerprint) and clock (the local envelope fingerprint).
The test builder creates these anchors for synthetic examples only.
Recomputing anchors from untrusted material cannot establish provenance.

The adapter takes query and complete response bytes from the same V1 proof.
It binds the V1 clock readings and manifest capture instant to the local
envelope. Synthetic UTC uncertainty is a positive fixture assumption only.
Lower and upper completion bounds round outward to microseconds before
the existing whole-second OCSP endpoint checks. The parent validates the
capture chain, RFC3161 token, imprint, nonce, pinned signer, accuracy and
applicable revocation evidence. All eight inclusive limits and stricter
parent requirements apply. Missing or invalid evidence yields REJECT.
Valid out-of-limit results and substantive parent blocks yield QUARANTINE.
A retry cannot repair the original deadline. Preserve the original record.

SYNTHETIC_LOCAL_TIMING_PASS grants no assurance level or operational credit.
Local records cannot establish independent receipt, authenticated UTC,
host integrity, framing authenticity or provider and security audits.
The unit suite uses a simulated assurance boundary including failure
injection. The integration test uses synthetic TSA metadata with the
existing locally signed OCSP fixture. Neither qualifies native evidence.

Q2 through Q5 remain open. Preserve historical independence, holdouts,
point-in-time integrity, corporate action quarantine, provider restrictions,
O6 freeze, model_v33, trainer, calendar, economic and statistical rules.
Native clock uncertainty, contemporaneous revocation and fresh evidence
require separate review and authorization. No network, collection, training,
promotion, automation or trading. Q6 remains unapproved. Launch blocked.
Observation 0/120. Budget USD 0.
