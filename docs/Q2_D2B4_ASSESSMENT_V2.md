# Q2-D2B-4 — Option B economic assessment V2

Base b982c174e8807c807c5148bc5f3af53a7828a72a. The offline adapter assesses an existing V2 execution result. The caller supplies the candidate, calendar binding, consumers, Option B binding and expected fingerprints separately. Retain the expected fingerprints independently of the result under review. The adapter reconstructs the binding, evidence envelope and coverage. It checks history report fingerprints without replaying the store or certifying provenance.

The existing Fidelity scenario checks, O6 thresholds and paired moving-block bootstrap remain in use. Only 10 bps determines the synthetic decision. Failure of either coverage gate yields FAIL. Economic acceptance and operational permissions remain false.

The 19 targeted cases use a synthetic upstream fixture with two captured sessions, 118 gaps and complete valuation prices. Replay, history projection and benchmark preparation are substituted. The fixture invokes the fixed Fidelity scheduler directly for each portfolio. The assessment uses the native V2 calendar chain, cost verification, six portfolio metrics, four scenarios and 10,000 bootstrap replications per configured block length. A passing test expects a negative synthetic decision. This suite does not certify full capture coverage, economic performance or operational readiness.
