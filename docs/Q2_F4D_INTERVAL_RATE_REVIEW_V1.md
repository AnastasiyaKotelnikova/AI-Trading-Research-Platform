# Q2-F4-D | What multiple signed time intervals can establish

30 December 2026 · Offline mathematical assessment · USD 0
Reference checkpoint reported by owner — `0245c039d2e75eea7f5dd1a6e922dc791bd8ae6d`

**Decision.** Multiple exchanges can constrain the average rate between signing events. Under a constant-rate hypothesis they can narrow a joint rate interval or contradict that hypothesis. They cannot establish the worst rate inside an unobserved short interval or guarantee the next exchange. Do not replace the unqualified rate in F4-A through F4-C with this estimate.

This study uses invented numerical intervals in place of already verified token metadata. No signature, timestamp, certificate, clock, host or network operation was used as evidence. The simulation does not perform cryptographic verification. The numbers below are mathematical results conditional on stated assumptions.

## 1. Inputs and trust boundary

For each exchange i assume a true signing event within UTC interval [Li, Ui]. The event must also occur within a local counter interval [Xi, Yi]. Before any future use, require a unique fresh bound request, unambiguous complete response, authenticated matching nonce and imprint, pinned signer and chain, signed accuracy, applicable revocation evidence, clock continuity and trusted event placement. A timestamp signature authenticates what the signer asserted. The UTC enclosure also depends on the signer's accuracy assumption.

Use a proven pre-transmission marker as the lower local bound and a post-completion marker as the upper bound. Preserve both widths, including conversion and placement uncertainty. No half-round-trip correction. No claim that the signer observed client receipt. Multiple observations from one signer may share errors.

The model uses nominal local nanoseconds x and true time t, both on continuous scales. In the simulation a floor counter at 10 MHz yields nominal 100 ns ticks. The lower reading is rounded down and the upper reading widened by one full tick. This covers quantization in that model. No additional tick is added a second time. Hardware frequency, suspension and actual event brackets remain unknown.

## 2. Two different questions

For ordered, separated UTC and counter intervals i then j, the elapsed nominal time divided by elapsed true time satisfies

    (Xj − Yi)/(Uj − Li) ≤ average rate(i,j) ≤ (Yj − Xi)/(Lj − Ui).

Each such bound concerns its own pair, even if the rate varies. When UTC intervals touch or overlap, do not divide by a nonpositive lower duration. A finite upper bound may be unavailable.

For a stronger hypothetical model let x = a t + b with one positive constant a and one common offset b throughout all exchanges. Each observation permits

    Xi − a Ui ≤ b ≤ Yi − a Li.

A simultaneous fit exists exactly when the largest lower offset is at most the smallest upper offset. Equivalently, for every ordered pair including reverse order,

    a (Lj − Ui) ≤ Yj − Xi.

Positive coefficients give upper bounds, negative coefficients give lower bounds and a zero coefficient requires a nonnegative right-hand side. Intersect with a > 0. Use exact rationals until presentation. This is exact feasibility for the interval rectangles under the affine model. It is not a statistical confidence interval or a validation of the model. Additional physical dependencies could further constrain feasibility.

An empty intersection flags an inconsistency. It cannot tell which assumption failed. Retain all records and investigate. Never silently remove a conflicting token. An unbounded intersection cannot supply a finite rate cap. A nonempty set can include a high rate or conceal large short-term variation.

## 3. Sensitivity to separation

For the illustrative two-anchor case, signed centers are D seconds apart with each half-width 0.501 s. Nominal center separation also equals D. Each exchange has a local marker 0.2 s before signing and another 0.2 s after. The combined UTC allowance is W = 1.002 s, and the combined local allowance is B = 0.4000001 s. For D > W,

    a_low = (D − B)/(D + W)
    a_high = (D + B)/(D − W)
    signed deviation in ppm = 1,000,000 × (a − 1).

| D | Minimum ppm | Maximum ppm |
| --- | ---: | ---: |
| 60 seconds | −22,982.855 | 23,763.519 |
| 120 seconds | −11,586.586 | 11,781.711 |
| 30 minutes | −778.456 | 779.323 |
| 1 hour | −389.336 | 389.553 |
| 4 hours | −97.354 | 97.368 |
| 24 hours | −16.227 | 16.227 |

For this centered example only, the interval fits within ±100 ppm when D ≥ W + (B + W)/0.0001 = 14,021.003 seconds (3 h 53 min 41.003 s). One nanosecond below fails the algebraic inequality. This is a sensitivity boundary, not a waiting period, proposed collection schedule or guaranteed tolerance. Longer separations also increase exposure to changes in rate or continuity. The Q1 60 s and 120 s limits still apply within each individual exchange. Future observations cannot retroactively qualify an earlier event.

## 4. Do more observations help?

The synthetic grid covers six spans, five actual constant rates (−500, −100, 0, 100, 500 ppm), 27 triples of signed center errors (each −501, 0 or +501 ms), four symmetric one-way marker offsets (0, 10, 200 or 500 ms) and three counter phases (0, 37 or 99 ns). A zero offset is a limiting mathematical case. All 9,720 true constant rates fell inside the fitted interval. A separate computation using direct pair quotients matched all 9,720 joint fits on this separated grid.

Adding a midpoint narrowed at least one endpoint in 1,800 cases and left 7,920 unchanged. These counts describe a deterministic grid, not probabilities. A fourth observation can help when its placement is more precise. With centers at 0, 600, 13,800 and 14,400 seconds, the outer two use ±1 s local brackets and the inner two ±10 ms.

| Observations used | Feasible deviation in ppm |
| --- | --- |
| Outer two | [−208.457724, +208.486736] |
| All four | [−77.418373, +77.430128] |

Extra observations cannot widen the feasible set under the same model. Averaging uncertainty down by the square root of the count would require assumptions absent here.

## 5. Counterexamples that determine the decision

**Unobserved rate variation.** Signing centers are at 0, 7,200 and 14,400 s with the standard ±0.2 s local brackets. Compare a perfect counter with a counter running +500 ppm from second 3,000 to 3,120, then −500 ppm from 3,120 to 3,240 and normally otherwise. Both counters produce identical observations at all three anchors. The second counter gains 60 ms then loses 60 ms. It remains monotonic and continuous. The constant-rate fit is approximately [−97.354, +97.368] ppm in both cases.

During the fast segment 120 true seconds yield 120.060 nominal seconds. Applying the fitted upper rate and allowing one tick would incorrectly infer a minimum duration of about 120.048311 s. That excludes the true 120 s by more than 48 ms. The fit cannot be reused as a worst-case short-term drift bound. Reversing the rate excursion can hide late completion.

**Common bias.** Shifting every signed center by the same 10 s changes the fitted offset but preserves the slope set exactly. This deliberately violates absolute UTC containment and demonstrates the inability of a rate check to detect shared signer bias.

**Inconsistency and overlap.** Shifting only the midpoint by 4 s in the four-hour example produces an empty affine intersection. Two centers only 1 s apart with ±501 ms signed uncertainty admit no finite upper rate in the illustrated model. Neither result justifies a fallback.

## 6. Implications for the project

Use interval fitting as a possible offline consistency diagnostic only. If a later review seeks a short-term guarantee, it must supply additional evidence such as a justified bound on local rate variation or trusted event-specific UTC brackets tight enough to apply the existing checks directly. More observations alone do not supply either. For example, if a differentiable clock rate r is independently known to obey |r(t) − r(s)| ≤ K|t − s|, its departure from its average over an interval of length D is at most KD/2 within that interval, by integrating the inequality. No supported K is available here. No extrapolation is authorized.

Q1 V1, Level 2, all eight timing limits, cryptographic and revocation checks, O6 freeze, protected champion, holdouts, independence, point-in-time integrity, economics, statistics and calendar remain unchanged. Independent receipt is unverified. No native qualification or operational approval. Q2–Q5 remain open, Q6 unapproved, launch blocked, observation 0/120.

## Reproduction

Companion file — `Q2_F4D_Synthetic.py`. Optional command in a folder containing the file — `python -I -B -S Q2_F4D_Synthetic.py`. It uses only Python standard-library arithmetic and prints JSON. No project import, network, native timing, token generation or file writes. The main grid and counterexamples run in the companion. The second direct-quotient check was a separate offline verification.

Basis — the owner's project records and Q2-F4-A, F4-B and F4-C reports. All conclusions above follow from the displayed model. No new external research was required.
