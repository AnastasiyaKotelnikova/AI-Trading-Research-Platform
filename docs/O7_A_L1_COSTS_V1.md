# Restricted Level 1 execution costs V1

Owner approval on 2026-12-27 against 8ce84e5.

## Approved scope

Personal non-commercial prospective research may use the existing
frozen provisional execution-cost assumptions and sensitivity cases.

Personal brokerage records are excluded.

## Preserved assumptions

- Standard commission USD 0.
- Provisional sell assessment USD 0.03 per USD 1000.
- Existing upward cent rounding per executed sell order.
- Primary slippage 10 basis points per side.
- Sensitivity scenarios 5, 10, 25 and 50 basis points per side.
- No separate SEC or FINRA fee double counting.

## Deferred requirements

Only empirical execution-cost calibration and actual regulatory
fee verification may be deferred.

Both remain mandatory before the first of:

- Economic certification.
- Champion promotion.
- Operational paper trading.
- Production automation.
- Live trading.

All other safeguards and qualification requirements remain mandatory.

## Implementation

Use app.research_l1_costs_v1.review with synthetic clock inputs only.
The review reuses the existing fee configuration verifier,
clock evidence review and restricted Level 1 assurance review.

The output records provisional cost treatment separately.
The original O6 configuration and verification flags remain unchanged.

The existing synthetic economic FAIL decision remains preserved.
Estimated profitability cannot establish economic certification.

## Authorization boundaries

This amendment creates no operational execution interface.
Separate operational authorization remains mandatory.

No external submissions, market-data collection, observation start,
model training, promotion, deployment, broker access,
paper trading or live trading are authorized.

Budget USD 0.
