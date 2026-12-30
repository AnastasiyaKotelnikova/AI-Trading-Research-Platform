# Q2-F4-A | Can the local receipt be bounded in UTC?

30 December 2026 · Personal noncommercial research · USD 0
Reference checkpoint reported by owner — `0245c039d2e75eea7f5dd1a6e922dc791bd8ae6d`

**Decision — conditional mathematical feasibility. Native qualification remains blocked.**
The saved Windows readings supply no defensible absolute UTC error bound for
capture or receipt. A verified timestamp could anchor an interval for a single
exchange if its issuance can be placed between two bounded local events.
The necessary measurements and trust assumptions are presently unqualified.

This is an offline proposal for review. It changes no policy, code, settings,
calendar or authorization. It grants no actual assurance, ranking credit or
observation. Q2–Q5 remain open. Q6 is unapproved. Launch blocked at 0/120.

## 1. What the retained measurements establish

The last successful Windows status supplied by the owner reported one active
peer, NoAuth, stratum 5 and zero service and peer errors. A previous reading
reported stale data. A later success cannot validate the earlier interval.

| Quantity | Reported | Inclusive Q1 maximum | Remaining margin at that reading |
| --- | ---: | ---: | ---: |
| Sync age | 243.4888580 s | 1800 s | 1556.5111420 s |
| Absolute phase offset | 75.8349 ms | 100 ms | 24.1651 ms |
| Root dispersion | 181.7600 ms | 2000 ms | 1818.2400 ms |

The sync age must still be assessed at sample end. The separate console time
is not a paired event sample. Root delay was 81.2396 ms. Adding absolute
offset, dispersion and half that delay gives 298.2147 ms. **Do not adopt
this sum as an error bound.** No retained evidence establishes bounds on
source bias, path asymmetry, host corrections or event readout. These fields
can also describe overlapping contributions.

For a wall clock W(t) = t + b with constant unknown bias b and an ideal
monotonic clock M(t) = t, the elapsed disagreement is zero for every b.
A source sharing that bias can also report small phase error. Two endpoint
checks can miss a forward jump followed by a compensating rollback.
Thus even perfect elapsed agreement cannot identify absolute UTC accuracy.
Neither the 50 ms elapsed limit nor the 1000 ms timestamp limit supplies
a native bound on the local clock.

## 2. Proposed exchange-specific method

Use explicit restricted Level 1 local receipt only. Keep Windows health
and all parent checks as mandatory gates. Use the signed event to constrain
event times, without assuming equal request and response travel times.
This method cannot certify the Windows clock globally.

### Events and prerequisites

- C is the actual capture event bound to the immutable manifest and chain head.
- Q is a bounded marker after C and before the earliest possible transmission
  of the fresh bound request. Require a fresh unpredictable nonce, one exchange,
  original query and unambiguous matching response. A retry or an earlier
  transmission invalidates this placement unless separately resolved.
- S is token generation within the verified signed interval [Slo, Shi].
  Require successful RFC3161 signature, nonce, imprint, signer, chain,
  accuracy and applicable revocation checks. Trust in the signer's UTC bound
  is a separate assumption. A signature alone cannot establish its accuracy.
- R is complete response availability to the designated client, including
  unambiguous framing. Bracket the final read. Preserve the full bytes and
  byte count. A later timestamp after parsing only gives an upper marker.
  Hashing a stored file later cannot recover R.

The required physical order is C ≤ Q ≤ S ≤ R. The local process, event
placement and counter continuity must be trustworthy under the restricted
threat model. A fabricated local trace, compromised host, replay, ambiguous
framing or unbounded delay between the event and marker defeats the claim.
No independent witness observes R. The signed event cannot independently
corroborate the same signer's time or establish provider or security audit.

### Converting counter differences to elapsed intervals

Use integer nanoseconds and exact rational arithmetic. For each event i
retain a counter bracket [mi_lo, mi_hi] covering its event, widened for
read resolution, sampling, conversion and marker placement. Require a known
single counter domain with verified continuity. For ordered events i,j let

    dmin = max(0, mj_lo - mi_hi)
    dmax = mj_hi - mi_lo
    Dlo(i,j) = floor(dmin / (1 + rho))
    Dhi(i,j) = ceil(dmax / (1 - rho))

Here 0 ≤ rho < 1 bounds fractional counter rate error over the entire
interval relative to UTC elapsed time on an unambiguous time scale.
The model assumes (1 − rho) Δt ≤ ΔM ≤ (1 + rho) Δt. Inverting the inequalities
gives the displayed bounds. Reject contradictory brackets. An unknown rate
limit, unaccounted sleep, counter reset, clock-domain change, ambiguous
UTC conversion or unbounded jump prevents use. Require evidence covering
the whole interval, including wall-clock changes relevant to manifest times.
A continuity ID and two readings alone cannot establish those properties.
Do not insert a default oscillator specification or a zero latency estimate.

### Enclosing UTC instants

Given the physical order, S − C lies between Dlo(C,Q) and Dhi(C,R).
Likewise 0 ≤ R − S ≤ Dhi(Q,R). Therefore conservative outer bounds are

    Clo = Slo − Dhi(C,R)            Chi = Shi − Dlo(C,Q)
    Rlo = Slo                       Rhi = Shi + Dhi(Q,R)

These intervals deliberately retain uncertainty about where signing occurred.
Do not replace a receipt bound with the midpoint. For a contemporaneous
wall reading W at an event with UTC interval [L,H], the possible clock error
W − UTC lies in [W − H, W − L], widened by any remaining readout uncertainty.
This describes one event only. A symmetric diagnostic radius is the larger
absolute endpoint. Any conversion to a symmetric format must retain both
endpoints. Never pass these values as SYNTHETIC_FIXED_BOUND_V1 native data.

A separately justified UTC interval may constrain an event only if it
actually covers the same event and all its trust assumptions hold. Empty
intersection requires investigation. Do not narrow the interval using a
deadline, an asserted manifest time or an OCSP acceptance window.

## 3. Compatibility with the existing checks

Preserve the eight Q1 limits. Check sync age at sample end, absolute phase
offset, root dispersion and wall/monotonic disagreement at 1800 s, 100 ms,
2 s and 50 ms respectively. Keep conservative TSA uncertainty ≤1000 ms and
the stricter provider accuracy and truncation rules. Preserve the signed
upper and receipt upper deadlines of 60 s and 120 s from manifest capture.
OCSP status age and production age must each be within [0,60] seconds at
every required reference, with all existing signature and expiry rules.

- Preserve the original manifest timestamp M and the parent requirement
  M ≤ capture upper ≤ Slo. Check M for consistency with the capture evidence.
  Never rewrite M. The proposed interval must independently establish
  Chi ≤ Slo. For this construction that entails Dlo(C,Q) ≥ Shi − Slo.
  A failure to establish separation is inconclusive about actual ordering.
  Keep the gate blocked. Do not introduce waiting or alter the schedule.
- Keep all existing deadline checks against M and the declared deadline.
  For feasibility also report Shi − Clo and Rhi − Clo. These conservative
  stress checks account for an early true capture and can double-count
  shared uncertainty. They are proposed diagnostics only. Any unresolved
  disagreement prevents a qualification recommendation.
- Round lower bounds down and upper bounds up to microseconds for the V2
  declaration. Apply the existing whole-second outward OCSP rounding.
  Verify the same signer and response at all required endpoints. Keep
  signing-time revocation checks separate. Never select a convenient
  reference or substitute historical status for contemporaneous evidence.
- Preserve REJECT for invalid, missing or unbound evidence and QUARANTINE
  for valid evidence failing applicable timing or substantive gates.
  Keep stricter parent rejections. No fallback, late acceptance or backfill.

The current adapter accepts fixtures only. Its synthetic local uncertainty
cap is separate from the signed timestamp limit. This proposal establishes
no native local cap, approved counter rate, or authority to change the adapter.

## 4. Reproducible arithmetic examples

All times below are artificial seconds on a common scale. They do not describe
a host measurement, real token, OCSP response or successful policy review.
Use S = 100 s, signed uncertainty ±0.501 s, rho = 1/10000 and a total
counter-difference allowance of ±0.001 s per pair, already including both
endpoint errors. The rate and allowance are hypothetical. For each measured
difference d use dmin = max(0,d − 0.001) and dmax = d + 0.001 in seconds.

| Quantity | Case A | Case B |
| --- | ---: | ---: |
| Measured C to Q | 2 s | 1 s |
| Measured Q to R | 0.4 s | 0.4 s |
| Clo | 97.097759875 | 98.097859885 |
| Chi | 98.502199881 | 99.502099891 |
| Slo | 99.499000000 | 99.499000000 |
| Shi | 100.501000000 | 100.501000000 |
| Rlo | 99.499000000 | 99.499000000 |
| Rhi | 100.902040105 | 100.902040105 |
| Shi − Clo | 3.403240125 | 2.403140115 |
| Rhi − Clo | 3.804280230 | 2.804180220 |
| Chi ≤ Slo | Yes | No, overlap 3.099891 ms |

Case A satisfies the illustrated separation and duration inequalities only.
Case B shows why short durations alone are insufficient. The smallest
measured C-to-Q difference meeting separation here is 1.003100200 s.
One nanosecond less fails. These values are a sensitivity example only.

Both receipt intervals round outward to [99.499000, 100.902041] s and
require OCSP references at 99 and 101 s. If both signed status times were
41 s, ages would be 58 and 60 s. Moving one to 40 s gives 59 and 61 s
for that field and fails freshness. This is arithmetic only.

Offline arithmetic check — exact rational inversion enclosed the true
elapsed duration in 9009 constructed combinations. The grid used 1001
durations from 0 to 10 s in 10 ms increments, three rate factors
0.9999, 1 and 1.0001, and additive errors −1, 0 and +1 ms.
This validates the example calculation only. It supplies no empirical
evidence for these rate or sampling assumptions.

## 5. Outstanding evidence and decision

| Needed for a future review | Current finding |
| --- | --- |
| Defensible counter rate and event brackets | No supported worst-case values in the supplied records |
| Continuous capture-to-receipt trace | Windows diagnostic brackets service queries only |
| Fresh matched signed exchange | Existing synthetic and historical records cannot establish this exchange |
| Full response and fresh signer evidence | No native linked set at the required endpoints |
| Permission and policy compatibility | No acquisition, implementation or policy amendment authorized here |

The next technical question is whether retained platform evidence can justify
a worst-case counter rate and sampling envelope for the specific clock domain.
If it cannot, leave uncertainty unknown. Further Windows status snapshots
alone cannot close this gap. No provider calls or native trials are proposed
under the present authorization.

Preserve Q1 V1, all Level 2 requirements, original cryptographic checks,
Q3 independence, holdouts, Q4 point-in-time integrity, Q5 prestart gates,
O6 freeze, model_v33, trainer, calendar, economics and statistical rules.
Independent receipt remains unverified. No collection, training or trading.

### Offline basis

Owner-supplied Windows diagnostics, F3 acceptance output and F3-D commit log.
Reviewed exported copies of the Windows clock functional review,
research_windows_clock_v1.py, research_clock_evidence.py, research_q1_timing_v1.py,
research_timestamp_binding.py, research_local_receipt_v1.py, research_q1_timing_v2.py,
the Q1 V1 and V2 timing documents, the approved proposal and O7-A assurance
requirements. The full Windows checkout was not independently inspected.
No external research, system sampling or existing project tests were performed.
