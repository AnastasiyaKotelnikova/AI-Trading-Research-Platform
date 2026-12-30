# Q2-F4-F | Decision on native timing feasibility

30 December 2026 · Personal noncommercial research · USD 0
Baseline reported by owner `0245c039d2e75eea7f5dd1a6e922dc791bd8ae6d`

**GO for closing the offline study. NO-GO for native qualification, evidence acquisition or launch.**
No candidate presently establishes both a defensible UTC enclosure and a complete, policy-compatible chain for the same capture and client receipt. The reviewed records establish no qualified zero-cost native route. This conclusion is limited to available evidence. It does not establish that every future zero-cost solution is impossible.

**Practical recommendation.** Stop repeated timing simulations on the same assumptions. Keep the approved [Q1 V2 fixture profile](Q1_OPERATIONAL_TIMING_POLICY_V2.md) and the F3 results. Reopen Q2 when evidence described below becomes available. Do not initiate provider requests, introduce artificial delays or modify the frozen capture to obtain a favorable result.

## Comparison under the same criteria

The five studies address different parts of the same problem. Each was assessed for event-level UTC containment, reliance on clock assumptions, compatibility with the existing proof and what remains unproved at USD 0.

| Study | What survives scrutiny | Missing evidence or counterexample | Recommended use |
| --- | --- | --- | --- |
| [A · One signed exchange](Q2_F4A_CLOCK_UNCERTAINTY_PROPOSAL_V1.md) | A signed event and bounded elapsed durations can enclose capture and receipt without symmetric network delay. | No qualified rate envelope, marker placement or continuous trace. The 100 ppm and 1 ms example supplies no native bound. | Retain as conditional arithmetic. |
| [B · Windows timing](Q2_F4B_WINDOWS_CLOCK_FEASIBILITY_V1.md) | Local status supports a clock-health veto. Python version and timer resolution affect the analysis. | The diagnostic spans service queries. No bound on absolute UTC bias or scheduler delays follows from that sample. | Keep diagnostics separate from proof. |
| [C · QPC](Q2_F4C_QPC_DESIGN_V1.md) | Raw tick brackets and outward rounding can reduce quantization error. | A stable nominal frequency does not bound actual rate. Simulating +500 ppm under a 100 ppm assumption missed true duration by nearly 48 ms. | Consider only as a measurement component for A if missing bounds are justified. |
| [D · Multiple intervals](Q2_F4D_INTERVAL_RATE_REVIEW_V1.md) | A fitted interval can expose inconsistent anchors or constrain an average rate. | A 60 ms local excursion can disappear between anchors. Common signer bias leaves slopes unchanged. | Consistency diagnostic only. Never transfer a fitted average to a short event. |
| [E · Direct event brackets](Q2_F4E_DIRECT_EVENT_BRACKETING_V1.md) | Verified causal placement can enclose individual events without a local rate estimate. | No evidence of exact client ordering or auxiliary-token compatibility. A commitment can establish possession elsewhere. Current V2 accepts synthetic inputs only. | First concept to reassess if existing causal evidence emerges. No implementation recommended now. |

The original V1 independent receipt route remains available in principle. No qualifying independent witness was established in the reviewed records. V2 local receipt is an explicit limited-assurance choice for restricted personal noncommercial research. Independent receipt remains unverified. There is no automatic fallback from V1, Level 2 or a failed review.

## Why the most promising concept still stops

Let A precede actual capture C, B follow final capture, S be the original signing event, R complete receipt by this client and D a subsequent issuance that depends on that exact completion. Only a trustworthy chain A ≤ C ≤ B ≤ S ≤ R ≤ D justifies the illustrative outer bounds [Alo,Bhi] and [Slo,Dhi]. Signatures on unrelated messages do not establish the chain. Earlier data can be packaged later. A different client can possess a reply earlier.

For the F4-E construction, Bhi ≤ Slo requires at least 1.002 s between B and S centers at ±501 ms. The synthetic symmetric radius around the recorded local completion E must be at least max(E − Slo, Dhi − E). With the same uncertainty on S and D, a 1 s fixture radius can cover the outer interval only if the center gap is at most 998 ms and the fixed E lies in the allowable range. At an 800 ms gap this leaves ±99 ms around the midpoint. These are illustrative compatibility tests only. Never recenter the recorded event. The fixture radius is separate from TSA uncertainty and confers no native approval.

This construction adds dependencies whose trust, validation, cost, freshness and termination remain unresolved. There is no supported rule here that exempts auxiliary tokens from applicable requirements. QPC precision cannot repair an unproved causal link. More anchors cannot establish client identity. No calendar change, retry or delayed commitment cures a missed deadline.

## Evidence needed to reconsider

These questions organize the existing requirements. They create no new governing policy. A credible answer to a specific gap can justify reopening its review. A full native recommendation would require a compatible answer to every applicable item.

| Item | Evidence needed | Present finding |
| --- | --- | --- |
| Event identity | Immutable capture manifest, chain head, real observation provenance, original request and complete reply, nonce, hashes, byte count, unambiguous framing and correct client boundary linked to one exchange. | No matching native set established. |
| UTC enclosure | For A/C, supported clock-domain rate and placement bounds over the actual interval. For E, independently defensible causal bounds covering both actual capture and full receipt, including any auxiliary trust requirements. | Neither route established. D cannot substitute. |
| Local continuity | Same boot and clock domain, paired readings spanning capture and receipt, order and uncertainty including sampling and conversion, treatment of pauses, resets, clock steps and ambiguous records. | Windows synchronization alone is insufficient. |
| Signed time and revocation | Verified RFC3161 signature, pinned signer and chain, nonce, imprint, provider accuracy, signing-time revocation and contemporaneous signed OCSP covering all outward-rounded endpoints under the applicable expiry rules. | F3 used synthetic TSA metadata and a locally signed OCSP fixture. Older archives cannot fill the gap. |
| Policy and cost | Reconcile exact evidence with applicable parent contracts and the approved profile, including any auxiliary proofs, verified access and retention within USD 0. Preserve all stricter requirements. | No approved native verifier or demonstrated end-to-end zero-cost workflow. |
| Authority | Separate owner authorization before acquisition or native work. Operational approval remains separate after substantive gates. | Neither granted. |

No native acquisition is requested by this report. Existing evidence may be reconsidered only within the authorized scope. A method change, integration work or new policy decision requires appropriate separate authority.

## Limits and governance retained

| Inclusive Q1 check | Maximum |
| --- | ---: |
| Sync age at sample end | 1800 s |
| Absolute phase offset | 100 ms |
| Root dispersion | 2 s |
| Absolute UTC versus monotonic elapsed disagreement | 50 ms |
| Conservative TSA uncertainty | 1000 ms |
| Manifest capture to signed upper | 60 s |
| Manifest capture to receipt upper | 120 s |
| OCSP status and production age at each required reference | 60 s each |

Preserve stricter provider rules, signed accuracy and truncation treatment, original manifest and declared deadlines, outward rounding and all cryptographic checks. Missing or invalid evidence remains REJECT. Valid evidence failing applicable timing remains QUARANTINE subject to stricter parent rejection. This feasibility decision is not a native verifier result.

Q1 V1 and Level 2 independent receipt, provider audit and security audit requirements remain unchanged. Keep Q3 historical independence and holdouts, Q4 point-in-time integrity and quarantine, Q5 prestart and calendar, O6 freeze, protected model_v33 and trainer, economic and statistical rules. No backfill, training, promotion, automation or trading. Q2–Q5 open. Q6 unapproved. Launch blocked. Observation 0/120.

## Evidence accounting

F3 implementation `132ba74` recorded 19 targeted passes across two runs plus 10 subtests. The prior F4 studies reported the following distinct arithmetic checks. They are not additive project tests or observed success rates.

| Study | Previously reported calculation |
| --- | --- |
| A | 9,009 elapsed enclosures under assumed bounds |
| B | 505 threshold pairs |
| C | 7,488 interval enclosures, ten boundary pairs, six invalid inputs |
| D | 9,720 joint fits with a second calculation on the same grid |
| E | 50,625 order cases, including 24,271 feasible and 26,354 inconsistent, plus 56 radius cases and 15 isolated comparisons |

F4-F consolidates the linked reports and the supplied F3 records. No new simulations, external research, native measurements or application test runs were needed. The following SHA-256 values identify the five source reports in A–E order after CRLF to LF normalization. Companion simulation scripts remain separate from this documentation commit.

```text
A e9ea1bf3696480144ded29303ea4bcc19e47c99ac757b16c703b29b042933b0a
B 44b2fece5a5dddea01942939715019f9e5510e4fae95adb953454530e17d1349
C c81efcbee9b66d3df6c40d2c4ee1362169b63b97da6f335e40cf9583c5661357
D 589175770236f0375bb119ad3ba625a57bfbd08fbc2e62ce6c458fe82001ca92
E 04cd57241ae0322d3608826f4872a24b33f3e3eda3ae7e3b5aeb23b171919e08
```
