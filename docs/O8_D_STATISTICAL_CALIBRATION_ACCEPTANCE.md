# O8-D Statistical Calibration Acceptance

Independent synthetic candidate confirmation: PASS.

- Parent Git checkpoint: 66aa7b9.
- Candidate: studentized moving-block bootstrap.
- Confidence: 99.50%.
- Block length: 10.
- Bartlett HAC lag: 10.
- Bootstrap replications: 10000.
- Bootstrap seed: 42.
- Independent simulation seed: 20261224.
- Independent synthetic paths: 12000.
- Scenario acceptance: 18/18.
- Numerical equivalence and safety: 18/18.
- Simultaneous Monte Carlo endpoints: 54.
- False acceptance upper bound: 2.8014%.
- False rejection upper bound: 2.6758%.
- Joint coverage lower bound: 95.7383%.

## Evidence

Report: O8-D_Final_Confidence_Confirmation/confirmation_report.json
SHA256: c13e6f53dfa15a8d80e72b9dd27e1c8e848f1f58bee4cd7a5042611412244ead

## Limitations

Calibration acceptance applies only to the tested synthetic
distribution and dependence scenarios. It does not establish
actual champion performance, market-regime robustness, data
eligibility, sample adequacy or operational readiness.

The report checksum establishes local content integrity,
not independent timestamping or immutable storage.

## Scenario results

| Distribution | Rho | SD bp | FA upper | FR upper | Coverage lower | MDE80 bp |
|---|---:|---:|---:|---:|---:|---:|
| GAUSSIAN | 0.0 | 10 | 1.9011% | 2.6758% | 96.0969% | 3.708 |
| GAUSSIAN | 0.0 | 25 | 1.9011% | 2.6758% | 96.0969% | 6.270 |
| GAUSSIAN | 0.0 | 50 | 1.9011% | 2.6758% | 96.0969% | 10.540 |
| GAUSSIAN | 0.3 | 10 | 2.6127% | 1.7673% | 96.2776% | 4.262 |
| GAUSSIAN | 0.3 | 25 | 2.6127% | 1.7673% | 96.2776% | 7.655 |
| GAUSSIAN | 0.3 | 50 | 2.6127% | 1.7673% | 96.2776% | 13.310 |
| GAUSSIAN | 0.6 | 10 | 2.1641% | 2.0333% | 96.4593% | 5.281 |
| GAUSSIAN | 0.6 | 25 | 2.1641% | 2.0333% | 96.4593% | 10.202 |
| GAUSSIAN | 0.6 | 50 | 2.1641% | 2.0333% | 96.4593% | 18.403 |
| STUDENT_T5 | 0.0 | 10 | 2.6758% | 2.1641% | 95.8575% | 3.697 |
| STUDENT_T5 | 0.0 | 25 | 2.6758% | 2.1641% | 95.8575% | 6.242 |
| STUDENT_T5 | 0.0 | 50 | 2.6758% | 2.1641% | 95.8575% | 10.484 |
| STUDENT_T5 | 0.3 | 10 | 2.4858% | 1.8344% | 96.3381% | 4.287 |
| STUDENT_T5 | 0.3 | 25 | 2.4858% | 1.8344% | 96.3381% | 7.717 |
| STUDENT_T5 | 0.3 | 50 | 2.4858% | 1.8344% | 96.3381% | 13.434 |
| STUDENT_T5 | 0.6 | 10 | 2.8014% | 2.1641% | 95.7383% | 5.288 |
| STUDENT_T5 | 0.6 | 25 | 2.8014% | 2.1641% | 95.7383% | 10.220 |
| STUDENT_T5 | 0.6 | 50 | 2.8014% | 2.1641% | 95.7383% | 18.439 |

## Disposition

- Candidate calibration: ACCEPTED within tested synthetic scope.
- Version 2 policy: unchanged.
- Version 3 amendment: owner approved and implemented.
- Configuration frozen: NO.
- Observation clock: NOT STARTED.
- Operational authorization: NO.

## Version 3 Engineering Acceptance

- Version 3 policy fingerprint: c1fffa487769da514247f2641a56e9cf48faba1ee0086654ff0b89d6a2e5353f
- Statistical acceptance: 14/14 PASS.
- Integrated acceptance: 20/20 PASS.
- Total new engineering acceptance: 34/34 PASS.
- Cumulative O7-O8 acceptance: 636/636 PASS.
- Degenerate intervals cannot issue economic acceptance.
- Missing critical evidence is blocked.
- Verified risk rejection retains precedence over valid evidence shortfalls.
- Existing authorization restrictions remain unchanged.
