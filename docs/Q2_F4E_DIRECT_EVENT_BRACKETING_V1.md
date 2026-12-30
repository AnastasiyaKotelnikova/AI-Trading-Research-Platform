# Q2-F4-E | Direct UTC brackets for capture and complete receipt

30 December 2026 · Offline mathematical feasibility · USD 0
Owner-reported reference commit `0245c039d2e75eea7f5dd1a6e922dc791bd8ae6d`

**Decision.** A valid before/after causal chain can enclose a specific event without an oscillator-rate estimate. The exported Q1 V2 implementation has no native path for these intervals. No reviewed evidence establishes the required chain, truthful event placement, or qualification of auxiliary timestamps. Keep Q2 blocked.

This is a paper model, not a request protocol, policy amendment or recommendation to submit evidence. All times and intervals are simulated. No signed material was acquired, generated or cryptographically checked. No project tests or host measurements were run.

## 1. What two signed timestamps can establish

Let the genuine issuance instants of two accepted tokens lie in [L1,H1] and [L2,H2]. Suppose a separate causal argument establishes issuance 1 ≤ event E ≤ issuance 2. Transitivity then gives

    L1 ≤ E ≤ H2.

The inward interval [H1,L2] is unsafe. The first token may have been issued at L1, and the event may occur before H1. Overlapping signed intervals do not themselves establish or disprove causal order. If L1 > H2, the evidence contradicts the asserted order. Verified signatures on two unrelated messages do not put E between them.

This reasoning depends on correct signed UTC enclosures, including declared accuracy and conversion. A common signer error can move both bounds. A digest binds particular bytes. It does not prove when a market observation occurred, who possessed the bytes or when a designated client finished receiving them. The client and the event definition remain part of the trust model.

## 2. Preserving the existing primary binding

Use A, B, S and D for four hypothetical issuance **events**, possibly at the same authority. C is actual capture, R is complete client receipt of the original S response. M is the unchanged manifest timestamp. The illustrative order is

    A ≤ C ≤ B ≤ S ≤ R ≤ D.

| Link | Evidence that would have to exist | Failure of an unbound claim |
| --- | --- | --- |
| A to C | A fresh unpredictable contribution from A must precede the capture process, with trustworthy linkage to that actual observation | Adding A to old data can date assembly alone |
| C to B | B must depend on the final immutable capture, manifest and chain head | A draft or unrelated hash cannot date the final capture |
| B to S | Preserve the original S query and capture binding with verifiable order and no earlier replay | Two signed times cannot substitute for binding verification |
| S to R | Exact fresh query, verified signed response, unambiguous complete framing and client event evidence | Token issuance cannot establish full delivery |
| R to D | A later commitment must depend on the complete original reply and the correct receipt record after completion at that client | Another actor can hold the reply before the designated client receives it |

These dependencies are assumptions under examination. Their compatibility with the frozen capture format has not been established. Never relabel an auxiliary token as the original S proof, replace a capture, change the manifest, or reconstruct earlier evidence. A later token may constrain existence of a commitment. It does not supply Level 2 independent receipt. If each auxiliary token itself needs another witnessed receipt under applicable requirements, adding tokens has no established termination rule. No exemption is assumed.

### Why a single pair is insufficient for the entire review

With A before capture, S on capture, and D after receipt, valid outer bounds are C in [Alo, Shi] and R in [Slo, Dhi]. For nonzero S uncertainty, Shi > Slo. C ≤ S does not establish C ≤ Slo. The existing parent requires M ≤ capture_upper ≤ Slo. For example, S in [103.499,104.501] permits C = 104.200 and S = 104.300 when the other constraints allow. Using Slo as the capture upper bound would discard that possibility.

An additional B can establish a tighter upper bound without using clock rate. In this construction retain the full bounds

    C in [Alo, Bhi]                 R in [Slo, Dhi]
    M ≤ Bhi ≤ Slo                  Bhi = center_B + uncertainty_B.

With ±501 ms at B and S, center_S − center_B must be at least 1.002 s for this separation test. This is a mathematical sensitivity threshold. There is no instruction to wait or change a schedule. Four events are one sufficient construction for the inequalities under the assumptions, not a universal minimum. An independently established capture upper bound could render B redundant.

## 3. Exact check of order and outer bounds

For any finite ordered chain of events with independent closed intervals [li,hi], the smallest possible time of event i is the maximum of all lower endpoints through i. The largest is the minimum of all upper endpoints from i onward. A crossing proves inconsistency. Otherwise the two resulting monotone endpoint sequences are themselves feasible and attain the extrema. This proves tight projections under order alone. Additional dependencies may restrict feasibility further.

An exhaustive simulation tested all 15 possible closed integer intervals over times 0 through 4 for each of A, B, S and D. C and R were free within the grid. For each of 50,625 combinations, an independent enumeration examined all 210 nondecreasing six-event assignments. Projected endpoints and feasibility matched in every case.

| Result | Count |
| --- | ---: |
| At least one causal assignment | 24,271 |
| No causal assignment | 26,354 |
| Projection mismatches | 0 |

These are deterministic grid counts. Feasibility means that an order is possible. It does not authenticate the order. The following compatibility checks retain the full outer bounds without clipping to deadlines or choosing convenient OCSP references.

## 4. The current symmetric receipt constraint

The exported local synthetic validator requires lower and upper bounds E − u and E + u, centered on recorded completion E. The record and clock envelope must agree and the fixture method is SYNTHETIC_FIXED_BOUND_V1. V2 additionally requires positive uncertainty. For [L,H] = [Slo,Dhi], the least symmetric cover is

    u_required = max(E − L, H − E).

For the existing synthetic 1 s radius cap, a cover exists exactly when H − 1 s ≤ E ≤ L + 1 s. The necessary width test H − L ≤ 2 s is insufficient for a fixed E. With ±501 ms for S and D and g = center_D − center_S ≥ 0, this width is g + 1.002 s. Thus g ≤ 0.998 s is necessary for this particular symmetric cover. For g = 0.800 s, E must lie within 99 ms of the interval midpoint. Additional uncertainty can only reduce this margin. The 998 ms is a gap between declared centers in this example, not a network latency limit, policy amendment or independent UTC guarantee.

Never move E to the midpoint. The minimum cover describes a mathematical requirement. It does not justify a value of u, qualify an uncertainty method, or make a native record acceptable. The synthetic local 1 s cap and the 1,000 ms TSA uncertainty limit are different checks.

### Worked example in seconds

A = 100, B = 102, S = 104 and D = 104.800 are simulated centers. Each has ±0.501 s uncertainty. M = 101. The capture enclosure is [99.499,102.501]. The signed interval is [103.499,104.501]. The separation margin is 0.998 s. The receipt enclosure is [103.499,105.301].

| Quantity | Recorded E = 104.400 | Recorded E = 104.800 |
| --- | ---: | ---: |
| Least symmetric radius | 0.901 s | 1.301 s |
| Fits synthetic local radius only | Yes | No |
| Symmetric upper time | 105.301 | 106.101 |
| Whole-second OCSP references | 103 and 106 | 103 and 107 |
| Upper receipt less M | 4.301 s | 5.101 s |
| Upper receipt less earliest capture | 5.802 s | 6.602 s |

The second column of results illustrates failure even though the same two outer receipt endpoints remain available. The signed upper time less M is 3.501 s and less earliest capture is 5.002 s. These examples test selected inequalities only. No actual or synthetic project acceptance is claimed.

## 5. Deadlines, freshness and possible failure

Keep the parent signed and receipt upper checks against M, the declared deadline, original capture provenance and any stricter parent conditions. In addition, examining Shi − Alo and covered receipt upper − Alo tests worst-case physical elapsed time. A discrepancy is a reason to withhold a feasibility recommendation. It does not authorize replacing M or imposing new policy.

For example, with A at 100, B at 159 and S at 161, hidden captures at 100.5 or 101.5 both satisfy the same event order but imply true signing delays of 60.5 or 59.5 s. Existence of a favorable realization cannot establish timely performance for all realizations.

Outward rounding first to microseconds and then whole seconds retains the earliest and latest required OCSP references. For references 103 and 106, a simulated producedAt of 104 is already too late for the lower endpoint. If both status times are 103, the age-only comparisons yield 0 and 3 s. Enforce both signed ages in [0,60] at all required references, applicable expiry and signer verification. Receipt of D and its own verification do not retroactively repair stale S evidence.

The simulation checked 56 symmetric-cover cases and 15 isolated comparisons at one ns below, on and above five boundaries (separation, fixed-center radius, OCSP age rounding, signed upper deadline and receipt upper deadline). Some isolated arithmetic vectors deliberately violate other constraints. They are not full valid fixtures.

## 6. Decision and limits

The rate-free enclosure is useful for specific, causally bracketed events. It neither bounds Windows clock performance between them nor removes mandatory local UTC and monotonic evidence. The decisive gap is proof that the correct client completed the correct response before the later commitment, together with trustworthy linkage to the actual capture. An extra timestamp on a reply alone does not close either gap.

Retain the eight limits unchanged — sync age 1,800 s, absolute phase 100 ms, root dispersion 2 s, elapsed disagreement 50 ms, conservative timestamp uncertainty 1,000 ms, capture to signed upper 60 s, capture to receipt upper 120 s and OCSP ages 60 s. Preserve provider accuracy, all RFC3161, nonce, imprint, chain, signature, revocation and continuity checks. Retain REJECT for missing or invalid evidence, QUARANTINE for valid evidence failing the applicable limits, and any stricter parent rejection. No automatic downgrade or late acceptance.

Original Q1 V1 and all Level 2 requirements remain intact. Q2–Q5 remain open. Preserve historical independence, holdouts, point-in-time integrity, O6 freeze, champion, trainer, economics, statistics and calendar. Q6 unapproved. No launch, 0/120.

## Reproduction and basis

Companion file `Q2_F4E_Synthetic.py` uses only Python integer arithmetic and standard-library enumeration. Optional offline reproduction with `python -I -B -S Q2_F4E_Synthetic.py` prints JSON. No installation, project imports, timestamps, credentials, external requests or file writes.

Basis — supplied project exports of research_timestamp_binding._synthetic_timing_window, research_local_receipt_v1.review, research_q1_timing_v2._evaluate, Q1 V2 policy and approved proposal, plus F4-A through F4-D. The full current Windows checkout was not inspected. No changes to project, system or policy.
