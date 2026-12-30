# Q2-F4-B | Windows clock feasibility

30 December 2026 · Reference checkout reported by owner `0245c039d2e75eea7f5dd1a6e922dc791bd8ae6d`

**Decision — retain the native block.** Documentation supports using monotonic differences for elapsed time. It does not establish the rate error, event placement or continuous execution of this host for a specific exchange. The 100 ppm and 1 ms assumptions in F4-A remain sensitivity inputs. No numeric native uncertainty is assigned.

Scope is public technical documentation and offline arithmetic. No host query, clock sampling, evidence acquisition, system change, implementation, policy amendment, repository write or operational approval. USD 0. This analysis is a standalone companion to Q2-F4-A.

## 1. Which clock is relevant?

The exported `app/research_windows_clock_v1.py` samples `time.time_ns()` and then `time.monotonic_ns()` before and after local service queries (lines 78, 90, 93). The calls are sequential. The sample brackets a diagnostic. It supplies no C, Q or R marker for an actual exchange. The exported `research_q1_timing_v2.py` checks matching sample endpoints and strict receipt order. Its input remains synthetic.

| Question | Evidence and consequence |
| --- | --- |
| Does the nanosecond interface give nanosecond resolution? | Python 3.11 specifies integer units and monotonic differences. It provides clock implementation and resolution metadata, without a machine-specific accuracy guarantee [1]. |
| Which API underlies the reported version? | Under standard Windows CPython 3.11.9, expect GetTickCount64 for monotonic time and GetSystemTimeAsFileTime for wall time. Python documents the move to QPC and the precise wall API in 3.13 [2]. This is a version-based inference. The installed binary was not inspected. |
| How small is a tick? | Microsoft describes typical GetTickCount64 resolution of 10–16 ms [3]. A maximum error of 16 ms does not follow. Short intervals can yield identical readings. Preserve strict ordering checks. |
| Would QPC resolve uncertainty? | QPC is a distinct higher-resolution interval clock. Its reported frequency is fixed at boot. It is independent of UTC. Microsoft distinguishes resolution, quantization, access costs, oscillator tolerance and stability. Cross-thread order within one tick can be ambiguous [4]. No switch is proposed here. |
| Can scheduling delay be capped at 1 ms? | A Windows thread can be interrupted or preempted [5]. No reviewed source supplies such a cap for delivery, Python dispatch, reading a clock or parsing a complete response. API read cost alone excludes much of this path. |
| Do advancing timestamps establish uninterrupted execution? | GetTickCount64 and QPC count suspended time [4,6]. Unbiased interrupt time excludes sleep and hibernation [7]. Comparing domains can flag inconsistencies, subject to quantization and read skew. Agreement alone cannot exclude a short suspension, a process pause or a restored virtual machine. |

A nominal counter frequency converts ticks into reported seconds. No reviewed source gives a worst-case UTC-relative rate for this complete Windows counter path on the owner's system. The oscillator examples in [4] cannot assign a bound to GetTickCount64. Even for QPC, typical crystal tolerances and illustrative rare deviations do not certify a particular host. Small phase offset and root dispersion do not supply the missing rate bound.

## 2. Separating uncertainty terms

Use C for actual capture, Q for the pre-transmission marker, S for signed issuance and R for complete client receipt, as in F4-A. Require the same fresh bound exchange, trusted local ordering and validated signed interval [Slo, Shi]. The following derivation assumes elapsed time on a continuous scale and valid conversion to UTC.

For measured counter difference d, true duration T, rate limit rho with 0 ≤ rho < 1 and total pair allowance B in counter-time units, suppose

    (1 − rho) T − B ≤ d ≤ (1 + rho) T + B.

Then, in integer nanoseconds,

    Dlo = max(0, floor((d − B)/(1 + rho)))
    Dhi = ceil((d + B)/(1 − rho)).

Reject contradictory order or missing bounds. This calculation assumes the rate limit holds throughout the interval. A jump cannot be absorbed into an unsupported average rate. Use the appropriate allowance for each pair.

**Quantization.** In an ideal common floor quantizer of step h, each error lies in (−h,0], so the difference error has magnitude below h. With independent symmetric endpoint bounds ±h, the pair bound instead reaches 2h. Neither model is established for the host. For a purely illustrative 15.625 ms grid, readings at 15,624,999 ns and 15,625,000 ns differ by 15,625,000 ns after flooring, despite 1 ns of elapsed time. Two readings within one bin can also coincide. This counterexample defeats a general 1 ms inference from the interface.

**Sampling and scheduling.** A fixed scheduling allowance can be avoided for some events. If an operation provably contains the event, keep the full interval between counter reads bracketing the operation. A preemption inside it widens that interval automatically. Widen the readings for remaining quantization and conversion errors only once. No midpoint or assumed half-delay is justified. A read after processing supplies only an upper marker for an earlier event. A buffered reply might already have arrived before a final read begins. For receipt, use an established causal lower bound such as Slo if the exact byte-arrival event cannot be bracketed more tightly. Require complete framing and identity with the verified bytes. A late upper marker can force a block even when physical arrival was timely.

**Continuity.** A future review would need evidence of one boot and clock domain, correct event order, sample coverage, and exclusion or bounded treatment of suspension, resets and discontinuities. With two elapsed counters, a difference exceeding their combined error budgets is evidence against the common continuous model. A smaller discrepancy cannot prove continuity. A constant UTC bias cancels from elapsed differences. A wall jump and reversal may cancel too. The Q1 50 ms comparison remains in force and supplies no accuracy allowance.

## 3. Numerical sensitivity

For F4-A, Chi = Shi − Dlo(C,Q), and the conservative separation test requires Chi ≤ Slo. With W = Shi − Slo and integer B, the smallest measured difference satisfying this particular inequality is

    d_min = B + ceil(W × (1 + rho)).

This is a mathematical threshold only. It does not prescribe waiting, retrying or changing the calendar. Use the F4-A illustration W = 1,002,000,000 ns (±501 ms). If the measured C-to-Q duration is exactly 1 s, even perfect elapsed measurements cannot establish separation using this construction.

| Hypothetical B per pair | Rate in ppm | Minimum measured C to Q (s) | Dhi − d at d = 120 s (ms) | Rhi for F4-A (s) |
| ---: | ---: | ---: | ---: | ---: |
| 1 ms | 100 | 1.003100200 | 13.001301 | 100.902040105 |
| 16 ms | 100 | 1.018100200 | 28.002801 | 100.917041605 |
| 32 ms | 100 | 1.034100200 | 44.004401 | 100.933043205 |
| 32 ms | 500 | 1.034501000 | 92.046024 | 100.933216109 |
| 52 ms | 500 | 1.054501000 | 112.056029 | 100.953226114 |
| 100 ms | 500 | 1.102501000 | 160.080041 | 101.001250126 |

Every row is hypothetical. The fourth column isolates elapsed conversion using a measured 120 s, independently of the F4-A example. It is neither the 50 ms wall versus monotonic test nor an extension of the 120 s receipt deadline. For the final column, Shi = 100.501 s, Rlo = 99.499 s, measured Q to R = 0.4 s and Rhi = Shi + Dhi(Q,R). The table applies the same illustrative B to each pair for comparison.

**Effect on freshness.** The first five examples round outward to whole-second OCSP endpoints 99 and 101. The final row requires 99 and 102. At a hypothetical signed status time of 41 s the upper age changes from 60 to 61 s. The latter fails the age requirement. Preserve all other signer, production-time, expiry and signature checks. Never clip uncertainty to force a pass.

**Effect of rate alone.** At 100 ppm with B = 0, the upper duration excess for measured 2, 60 and 120 s is 0.200021, 6.000601 and 12.001201 ms. Short exchanges can be dominated by placement and quantization. No exchange duration makes an unsupported rate assumption valid.

**Arithmetic verification.** Using exact rational arithmetic, for each p in {0,30,50,100,500} ppm and integer B from 0 through 100 ms, calculate d_min above. Verify

    floor((d_min − B) × 1,000,000 / (1,000,000 + p)) ≥ W
    floor((d_min − 1 ns − B) × 1,000,000 / (1,000,000 + p)) < W.

All 505 boundary pairs satisfied both inequalities. These are mathematical checks, not Windows measurements or project acceptance tests.

## 4. Disposition

Retain F4-A as a conditional model. A later design review can examine whether pre-existing evidence supports a rate envelope for the actual counter and event brackets for the same exchange. If either remains unsupported, report unknown. Do not assume the limits in the table, transfer QPC specifications to another clock, infer UTC from elapsed consistency or treat local receipt as independent.

All eight Q1 limits, V1 and Level 2 remain unchanged. The 1000 ms limit concerns conservative timestamp uncertainty. It cannot be allocated to an unqualified local clock. Preserve the existing synthetic cap separately, all trust and revocation requirements, historical independence, point-in-time integrity, O6 freeze, champion, holdouts, calendar, economics and statistical requirements.

Q2 native qualification remains blocked. Q3–Q5 remain open. Q6 has no approval. Observation 0/120. No external evidence transaction, new data collection, training or trading.

## Official sources

1. [Python 3.11 — time, monotonic_ns and get_clock_info](https://docs.python.org/3.11/library/time.html#time.monotonic_ns)
2. [Python 3.13 — Windows time implementation changes](https://docs.python.org/3.13/whatsnew/3.13.html#time)
3. [Microsoft — GetTickCount64, remarks](https://learn.microsoft.com/en-us/windows/win32/api/sysinfoapi/nf-sysinfoapi-gettickcount64)
4. [Microsoft — Acquiring high-resolution time stamps, FAQ and accuracy discussion](https://learn.microsoft.com/en-us/windows/win32/sysinfo/acquiring-high-resolution-time-stamps)
5. [Microsoft — Always Preemptible and Always Interruptible](https://learn.microsoft.com/en-us/windows-hardware/drivers/kernel/always-preemptible-and-always-interruptible)
6. [Python PEP 418 — Windows counter semantics, historical reference](https://peps.python.org/pep-0418/#windows-gettickcount-gettickcount64)
7. [Microsoft — QueryUnbiasedInterruptTime](https://learn.microsoft.com/en-us/windows/win32/api/realtimeapiset/nf-realtimeapiset-queryunbiasedinterrupttime)
