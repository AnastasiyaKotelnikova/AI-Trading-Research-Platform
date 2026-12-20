# O8-B Dataset Eligibility and Leakage Assessment

## 1. Disposition

Offline engineering assessment completed.

Historical dataset approval for retraining is withheld.

Independent predictive and economic revalidation remains
pending. No operational authorization is granted.

Parent Git checkpoint fa5ae9f.

## 2. Accepted engineering evidence

| Component | Git checkpoint | Tests |
|---|---|---:|
| Champion provenance audit | dc224df | Documentation audit |
| Label reconciliation | d4ece78 | 31 |
| Feature consistency | 44149a9 | 17 |
| Input eligibility | fa5ae9f | 32 |

O8 targeted engineering acceptance totals 80/80.

Combined O7 and O8 engineering acceptance totals 445/445.

These are accumulated engineering results.
No previous acceptance suites were repeated for closure.

## 3. Historical label definition

The existing historical builders require both conditions.

- Fifth subsequent closing return greater than 3 percent.
- Minimum next-five closing return greater than -5 percent
  relative to the starting close.

The second condition uses closing prices.
It does not establish intraday drawdown or execution outcomes.

Synthetic characterization identified these limitations.

- Missing observations can displace the five-row horizon.
- Floating-point arithmetic can alter strict threshold results.
- Returns at or above 100 percent are excluded.
- Five-session eligibility depends on twenty-row availability.
- The minimum thirty-clean-row requirement depends on later
  observations within each symbol history.

The historical impact remains unquantified.
No retrospective dataset changes were made.

## 4. Feature consistency

The primary training and prediction schemas contain
twenty ordered features.

Both current feature implementations calculate momentum
acceleration as Return_5D minus Return_20D.

Earlier documentation describing a divided twenty-day
return is retained as a historical observation.

The reviewed archived scanner backup contains the divided
formula. No current formula adjustment was required.

Synthetic checks established agreement at scanner precision
for the tested examples and verified stability under later
row perturbations at selected cutoffs.

Scanner rounding can change values relative to full
historical precision.

Zero rolling volume and flat price ranges can produce
undefined ratios.

## 5. Prediction input provenance

Yahoo daily volume uses the latest completed bar.
Daily relative volume uses that bar divided by the mean
of the latest twenty completed bars including that bar.

The scanner assembles Volume and RVOL from the snapshot
and eighteen other champion inputs from historical features.

The offline input review checks feature integrity,
symbol alignment, supplied session continuity, daily
liquidity values, timestamp ordering and preservation
through synthetic ranking transformations.

The review remains fixture-only.

Actual benchmark availability, independent source timing
and runtime production integration remain unverified.

The relative strength implementation can substitute zero
when the benchmark is unavailable. This can affect ranking
even when primary model inputs remain unchanged.

## 6. Historical validation limitations

The original training implementation selected between
candidate algorithms using testing F1.

Historical predictive metrics cannot establish independent
validation of the selected model.

The original label horizon has not been independently
reconstructed against immutable training inputs.

The protected working trainer contains improved chronological
partitioning and purge intervals. These improvements do not
retroactively validate the original champion.

Historical universe completeness, survivorship bias,
security identity continuity, corporate actions and
point-in-time feature availability remain unresolved.

## 7. Dataset eligibility requirements

Future dataset approval requires documented evidence of:

- Point-in-time security and universe eligibility.
- Immutable source identity and acquisition provenance.
- Consistent feature definitions and availability times.
- Explicit label construction and exact outcome boundaries.
- Complete exchange-session horizon validation.
- Chronological training, validation and independent testing.
- Label isolation at every partition boundary.
- Documented handling of missing and extreme observations.
- Protection against future-outcome-based population selection.
- Reproducible dataset and configuration fingerprints.
- Independently reviewed evaluation eligibility.

No new economic thresholds or performance requirements
are introduced by this documentation.

## 8. Protected resources

Preserve model_v33 and its registry.
Preserve historical datasets and existing source artifacts.
Preserve the accepted working training implementation.
Preserve the reserved October 2026 evaluation window.
Preserve the O6 frozen research configuration.
Preserve the O7-A quarantine amendment.
Preserve the closed research experiment disposition.

No training, retraining, model loading, prediction,
promotion, replacement, rollback, historical backtesting,
paper trading, live trading or production deployment
is authorized by this assessment.

The prospective observation clock remains stopped.

## 9. Next roadmap objective

O8-C chronological independent validation design.

Prepare the offline validation design and identify reusable
chronological safeguards.

No actual champion evaluation or dataset consumption
is authorized by this transition.

O7 prospective economic validation remains outstanding.
