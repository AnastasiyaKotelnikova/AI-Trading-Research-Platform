# Separate Q2 technical diagnostic V1

Parent b656f6d. Personal noncommercial synthetic checks only. No network client,
submission, retry, approved dates, real data, model use, execution or trading.

## Two time domains

Use research_q2_diagnostic_v1.capture with fixture_mode=True, a new external
*.synthetic.sqlite3 path and the original Q4 prepare inputs including independently
retained plan, scope, binding and prestart pins. Q4 reconstructs the synthetic
sources, decision and candidates. O7 checks the original session and prestart.
The simulation retains its own XNYS dates, availability and strict decision cutoff.
A separate event brackets the new SQLite write with host UTC and monotonic
readings. This measures local storage, not when the simulated decision occurred.
No time argument or existing store is accepted for capture.

Retain the returned event and its local.fp SHA256 independently at creation.
The diagnostic imprint covers the unique run, original prefix digest, head,
plan, timing policy and actual write interval. Use canonical compact sorted
ASCII JSON as in local.fp. Do not send these records or any digest under this
offline approval. Keep the original SQLite file, Q4 inputs and all pins.
verify_capture checks reconstruction only. Never replace a missing anchor
with a value computed from a replay.

## Offline proof review

review takes the same inputs and event pair, unmodified RFC 3161 query, reply
and OCSP bytes, and independently retained evidence and local.fp(evidence).
Evidence keys are clock, receipt, before, after and ocsp_sha256. Use the Q1 V2
local envelope and complete response record with continuity_id equal to the run,
capture_utc_ns equal to event.start and capture_binding_sha256 equal to the
event digest. Supply measured clock samples at the envelope boundaries with
source, running, leap, stratum, service_error, peer_error, sync_age_ns, phase_ns
and dispersion_ns. Preserve original readings separately. All ages and durations
are integer nanoseconds. Failure, malformed evidence or any exception blocks use.

Original signer, imprint, nonce, certificate, archived revocation and V2 OCSP
checks apply to the diagnostic event, including conservative receipt endpoints.
The eight Q1 limits are loaded from the pinned policy. Local clock samples and
receipt uncertainty are assumptions. No certified UTC, independent receipt,
OCSP nonce or signed expiry is established. The diagnostic invokes no research
qualification, cannot replace a signed O7 decision and gives zero observation or
ranking credit. No fallback, retrospective acceptance or quarantine release.

Tests use actual host bracketing in a disposable store. The positive timing
route simulates clock, receipt and both external verifier responses. Real
verifiers reject invalid bytes. No fresh external proof has been established.
Q2-Q5 remain open. Q6 unapproved. 0/120. USD 0.
