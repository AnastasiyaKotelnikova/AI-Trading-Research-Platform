# Project memory

## Durable decisions

The research question is whether a model-independent momentum portfolio
produces credible returns after costs and whether adding ML improves those
returns. Test these questions separately. Preserve historical failures,
quarantined inputs and inconclusive outcomes.

- [Owner confirmation](ALPACA_OWNER_CONFIRMATION.md) covers existing restricted
  personal, non-commercial Alpaca research and local retention. Do not request
  the same confirmation again. Reassess any change of scope separately.
- Use delayed SIP history and distinguish IEX quotes. Preserve raw observations,
  split and dividend evidence, identity continuity and dated membership.
  Quarantine unresolved actions before ranking.
- Treat 19 December 2026 as the declared development cutoff. Protect October
  2026 and exclude inspected 2–12 November observations from independent evaluation.
  The 29 December owner statements do not establish historical independence.
- Preserve the original O6 calendar for replay. Use the separate conditional
  Option B record for prestart review. Never move an observation into a gap.

## Frozen design

The [freeze record](O6_RESEARCH_CONFIGURATION_FREEZE.json) identifies two different fields.

| Field | Recorded value |
| --- | --- |
| `record_fingerprint` | `4488fa83140d76545ce727443310443a8abdd22207ab1a1a074ab63760ecd0c0` |
| `configuration_fingerprint` | `86269fa742e4e6a5855ba30fdef7bcbc5a30e4c3cdba2e43b54bbd1e2bbde2c6` |

The [approved portfolio](O6_STRATEGY_PORTFOLIO_CONFIGURATION.json) starts at
USD 7,000 with at most five positions. Apply a 5% stop, 10% target and a
tenth-session close exit after stop and target checks. The five-session,
8% target combination belongs to legacy fixtures. Preserve both contexts.

[Fidelity assumptions](O6_FIDELITY_COST_CONFIGURATION.json) remain provisional.
Use 10 bps per side as primary and 5, 10, 25 and 50 bps for sensitivity.
Keep the sell assessment separate from slippage and avoid double counting.
Restricted Level 1 permits provisional costs within its approved scope.
Actual fee verification and empirical calibration remain required for economic
certification and later operational decisions. Exclude personal brokerage records.

## Model governance

Protect `data/models/champion_model.pkl`, the registry and trainer.
[O8-A](O8_A_CHAMPION_PROVENANCE.md) reconciled model_v33 to 100 trees and
maximum depth 15. Earlier descriptions of 500 trees and depth 20 are superseded.
The original selection used test F1. Historical ROC-AUC 0.669, F1 0.467,
win rate 46.7% and average return +0.448% cannot establish independent performance.
Keep model_v27 retired and excluded. No automatic training or promotion.

## Safety and continuity

Independent audit deferral applies only to restricted personal research and
prospective economic evaluation. Audit remains mandatory before promotion,
operational paper trading, production automation or live trading. Preserve
Level 2 controls and all O11 safeguards. [Development rules](DEVELOPMENT_RULES.md)
govern safety. Follow [project status](PROJECT_STATUS.md) for current decisions.

The [experiment log](EXPERIMENT_LOG.md) retains the detailed evidence.
Use `git show b13b863:docs/AI_PROJECT_MEMORY.md` for the prior full narrative.
