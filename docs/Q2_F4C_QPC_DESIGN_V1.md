# Q2-F4-C | High-resolution event timing with QPC

30 December 2026 · Offline design and simulation · USD 0
Owner-reported baseline `0245c039d2e75eea7f5dd1a6e922dc791bd8ae6d`

**Finding.** A high-resolution counter can narrow the uncertainty attributable to tick size. The material reviewed does not establish a worst-case counter rate, continuous execution or trustworthy event placement on this computer. Retain the Q2 native block. This document proposes no policy change or deployment.

## What Windows provides

Microsoft documents a boot-stable QueryPerformanceFrequency (QPF) shared across processors [1]. QueryPerformanceCounter (QPC) measures elapsed ticks on a local clock. Its nominal frequency can differ from the oscillator frequency. Microsoft describes 10 MHz as one possible configuration, discrete tick uncertainty, cross-thread ambiguity near a tick, and inclusion of time in standby or hibernation [2]. Windows allows preemption [3]. These properties do not establish UTC accuracy or an upper bound on event handling delay.

The F4-B review identified the version difference for the supplied Python 3.11.9 environment [4]. The proposed domain would use raw QPC tick pairs with their own QPF. Never subtract an existing monotonic_ns value from QPC ticks, alias a service diagnostic to an exchange, assume 10 MHz, or infer a rate tolerance from the nominal tick frequency. No Python upgrade or API call is part of this study.

## Event design for review only

1. Preserve one clock domain, boot identity, counter frequency, process continuity and ordered event identifiers. Bracket every relevant wall-clock read between two counter samples. Use same-thread ordering where feasible. For another thread require causal ordering and a supported synchronization uncertainty model. Near-equal cross-thread readings alone cannot establish order.
2. Define C as the immutable capture instant. Its bracket must enclose capture itself. Define Q as a marker before the earliest transmission of that exact fresh query and after capture. The bracket for Q must be proven to precede transmission. Require a fresh nonce, unique exchange and retained byte identities.
3. S is actual signing in the verified interval [Slo, Shi]. R is complete receipt at the specified client boundary. A post-read counter after complete framing supplies an upper marker. A pre-read counter can be later than arrival when data were buffered. In that case retain the lower UTC bound Slo from causality. The simulation uses only the post-receipt upper marker for the UTC upper bound.
4. Carry the entire uncertain marker span. A pause inside a proven bracket broadens it. Delays outside a bracket need separate bounds. Do not subtract estimated scheduling cost. Unknown placement, unaccounted suspension, restart, reset, ambiguous framing or an unsupported rate precludes qualification. A monotonic trace alone cannot exclude these conditions.
5. Retain separate anchors for the original manifest, request, reply, clock trace, policy, revocation bytes and all trust inputs. Independently enforce the existing clock health, signed accuracy, RFC3161 signature, imprint, nonce, pinned signer, chain and revocation checks. A local trace cannot establish independent receipt.

## Exact interval arithmetic

For ordered, non-overlapping event brackets A = [a0,a1], B = [b0,b1] in raw ticks, define f as QPF in ticks per second, N = 1,000,000,000 and rho as a hypothetical maximum fractional rate error throughout the interval. The synthetic model assumes one continuous counter with common floor quantization. The two endpoint fractional errors differ by less than one tick. Allow one tick per difference, in addition to the explicit bracket widths. This does not bound arbitrary timestamping delays or unknown cross-domain errors.

    lower_ticks = max(0, b0 − a1 − 1)
    upper_ticks = b1 − a0 + 1
    Dlo(A,B) = floor(N × lower_ticks / (f × (1 + rho)))
    Dhi(A,B) = ceil (N × upper_ticks / (f × (1 − rho)))

Subtract raw tick counts before conversion. Retain exact rational factors until directed rounding to integer ns. Given C ≤ Q ≤ S ≤ R, the F4-A outer enclosures remain

    Clo = Slo − Dhi(C,R)       Chi = Shi − Dlo(C,Q)
    Rlo = Slo                  Rhi = Shi + Dhi(Q,R)

Preserve the original manifest M and check consistency. Existing ordering requires M ≤ capture upper ≤ Slo. For this construction, Chi ≤ Slo requires Dlo(C,Q) ≥ W, where W = Shi − Slo. The smallest tick gap b0 − a1 meeting this inequality for positive W is 1 + ceil(W × f × (1 + rho) / N). This is an analytical limit, never a direction to delay, retry or change the capture.

Keep the manifest deadlines and original declared deadline. Shi − Clo and Rhi − Clo are sensitivity checks only. Round receipt out to microseconds, then to the required whole-second OCSP references. No comparison may narrow bounds to make a gate pass.

## Synthetic findings

All times below are invented for arithmetic. Use f = 10 MHz (100 ns nominal ticks), S = 100 s, signed interval [99.499, 100.501] s, and nominal Q-to-R distance 0.400 s. The latter is extended by a variable upper-marker delay. Each row assumes a rate bound without asserting one for the host.

| Assumed ppm | First separating C–Q distance (ticks) | Nominal seconds | Last extra ticks preserving upper reference 101 |
| ---: | ---: | ---: | ---: |
| 0 | 10,020,001 | 1.0020001 | 989,999 |
| 30 | 10,020,302 | 1.0020302 | 989,849 |
| 50 | 10,020,502 | 1.0020502 | 989,749 |
| 100 | 10,021,003 | 1.0021003 | 989,500 |
| 500 | 10,025,011 | 1.0025011 | 987,504 |

**Resolution sensitivity.** At 100 ppm, the F4-B hypothetical 16 ms total pair allowance required 1.0181002 s. With one 100 ns tick and zero additional placement uncertainty the threshold is 1.0021003 s. The 15.9999 ms difference is conditional on replacing that entire allowance. It is not a measured improvement. At 1.000 s the new construction still misses separation by 2.100090 ms. At 1.010 s it clears separation by 7.898910 ms. Measurement uncertainty outside the bracket could erase that margin.

**Freshness sensitivity.** With C–Q = 1.010 s and 100 ppm, take a hypothetical signed status time of 41 s. The lower reference is 99 s, giving age 58 s. The upper reference behaves as follows.

| Extra marker ticks | Rhi (s) | Upper reference (s) | Upper age (s) |
| ---: | ---: | ---: | ---: |
| 0 | 100.901040105 | 101 | 60 |
| 989,500 | 101.000000000 | 101 | 60 |
| 989,501 | 101.000000101 | 102 | 61 |

The final tick crosses a rounding boundary. A valid signed response would still need independent production-age, status-age, expiry and signer checks. This example evaluates only one age field. The 98.95 ms nominal margin applies only to these invented inputs.

**Counterexample.** For 120 true seconds at +500 ppm, a 10 MHz counter advances 1,200,600,000 ticks. Assuming ±100 ppm yields [120.047995100, 120.072007301] s. The true value falls outside by 47.9951 ms. Even perfect continuity and exact tick conversion do not repair an invalid rate assumption.

## Reproducibility and scope

The companion Q2_F4C_Synthetic.py is standalone arithmetic, independent of Windows and the project. It reads no clock and writes results to standard output. Optional reproduction with Python 3.11 uses `python -I -B -S Q2_F4C_Synthetic.py`. No installation is required.

- The forward model quantized synthetic elapsed time at four illustrative frequencies, 13 rate-limit and actual-rate combinations, three fractional phases, twelve true durations and four bracket pads. All 7,488 enclosures contained the constructed duration. Raw tick origins exceeded 2^53.
- For each of five rate limits the script checked the separation boundary and one tick below, plus the freshness boundary and one tick above. All ten boundary pairs behaved as predicted.
- Six invalid input examples were refused, covering missing rate, zero frequency, declared discontinuity, reversed bracket, overlapping order and rate at unity. Refusing a supplied discontinuity flag does not detect an actual pause.
- The separate wrong-rate test confirmed loss of containment. The grid does not test arbitrary clock jumps, real scheduling, the integrity of the host or cryptographic evidence.

No native evidence, source edits, system changes, policy amendments or project acceptance runs. No new local uncertainty cap. Preserve all eight Q1 limits and stricter parent checks, V1, Level 2, Q3–Q5, O6, model_v33, holdouts, historical and point-in-time controls, economics, statistics and calendar. Q6 remains unapproved. Observation 0/120. Launch blocked.

## References

1. [Microsoft — QueryPerformanceFrequency](https://learn.microsoft.com/en-us/windows/win32/api/profileapi/nf-profileapi-queryperformancefrequency)
2. [Microsoft — Acquiring high-resolution time stamps](https://learn.microsoft.com/en-us/windows/win32/sysinfo/acquiring-high-resolution-time-stamps)
3. [Microsoft — Always Preemptible and Always Interruptible](https://learn.microsoft.com/en-us/windows-hardware/drivers/kernel/always-preemptible-and-always-interruptible)
4. [Python — Windows clock changes in 3.13](https://docs.python.org/3.13/whatsnew/3.13.html#time)
5. Project basis — Q2_F4A_CLOCK_UNCERTAINTY_PROPOSAL_V1.md, Q2_F4B_WINDOWS_CLOCK_FEASIBILITY_V1.md and exported Q1 V2 timing materials.
