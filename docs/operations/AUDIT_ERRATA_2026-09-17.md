# Audit corrections to historical interpretations and open design

These corrections accompany software repairs. Historical source documents and numerical artifacts are retained. The corrections below govern reuse of those claims; they do not turn a negative result into a positive result or authorize new data access.

## Engine-comparison spike

The [external-repository survey](../discussion/2026-05-11_external_repos_survey.md) and its vectorbt spike compared all vectorbt trade records with Backtrader's completed trades. An open vectorbt record's end-of-series mark is not an executed liquidation. Compare closed trades with closed trades, preserve the Status column, and compare outstanding quantity, cash, marked equity, orders, and fees separately. Suppressing an actual final exit signal is not a remedy for different reporting conventions.

The spike's `r * (1-f)**2 - 1` return proxy differs from net proceeds divided by commission-inclusive entry cash, `r * (1-f)/(1+f) - 1`. At `f=0.0007, r=1.16`, their difference is about `5.67605e-7`; it is a return-definition difference, not floating-point noise. Use matched cashflows before selecting numerical tolerances. The old outputs have not been regenerated. See the [vectorbt trade API](https://vectorbt.dev/api/portfolio/trades/) for open/closed record semantics.

## Statistical screens

PHASE2C_14's observed success-rate threshold of 2.07% is an operational screen. The historical reference sample's Wilson lower endpoint does not turn a new sample's point estimate into a 5% non-regression test. A successor comparison must predefine the estimand, noninferiority margin, treatment of both samples' uncertainty and dependence, and decision rule. Retain the historical screening result with that restricted interpretation.

A minimum trade count establishes activity, not statistical significance or adequate power. Historical trade-count-based Sharpe uncertainty is a heuristic and must not substitute for return-series uncertainty with serial dependence and multiplicity accounted for.

The [Tier-6 promotion note](../phase5/R6_1_TIER_6_PROMOTION_CLASS_NOTE.md) incorrectly explains independence conservatism through the variance of a maximum. For two equicorrelated standard normals with correlation `rho >= 0`, write `Xi = sqrt(rho) Z0 + sqrt(1-rho) Zi`. Then `Var(max Xi) = 1 - (1-rho)/pi`, which increases with correlation; the expected maximum decreases. Expected maxima, variances, and critical quantiles are different quantities. This correction does not alter the implemented `N=18, rho=0` calculation or its sealed outcome.

The [Phase-5 clarification note](../phase5/PHASE5_A_CLARIFICATION_NOTE.md) describes comparing an aggregate 17-of-22 binomial p-value to `0.05/22` as individual-strategy inference. That is still one aggregate test with a stricter cutoff. Individual Bonferroni-adjusted claims require valid candidate-specific p-values; this arithmetic does not produce them or fix dependence between candidate outcomes.

The PHASE2C_15 all-theme success table measures overall batch behavior. It cannot isolate whether a particular theme's zero-trade rate comes from a prompt or sampling variation. A future diagnostic needs per-theme denominators, zero-trade and rejection reasons, and a controlled prompt comparison or a mechanistic DSL test. Market outcomes used to choose prompts become development evidence.

Daily empirical-bootstrap cells must draw daily returns with a block length stated in days. The repaired implementation uses complete UTC daily compounding; the historical daily cells mixed hourly observations with daily labels. Hourly headline results are not changed by that particular cadence correction. Do not reuse old daily empirical cells as daily evidence.

The simplified historical DSR evaluator now breaks tied maximum Sharpes conservatively by the largest primary heuristic p-value, then candidate hash. This removes row-order dependence; it does not validate the trade-count approximation or create a population-level hypothesis test. The newer Tier-6 evaluator is a separate implementation.

## Equities data corrections

The [data criteria lock](../superpowers/specs/2026-06-03-equities-data-feasibility-criteria-lock.md) statement that adjustment factors cancel in return ratios is invalid when the adjustment factor changes between dates. A 2:1 split taking a raw quote from 100 to 50 is not a −50% investment return. Construction must account for splits, distributions, delistings, and vendor adjustment semantics exactly once, with known-answer fixtures before research use. This correction does not select a vendor or rewrite the locked source document.

The repaired H2 harness requires explicit terminal-event and total-return evidence. A low bankruptcy price or a merger quote near consideration remains insufficient. Filing, OTC continuation, cancellation, payment date, and terminal proceeds are distinct events. Price-only SEP records produce INCOMPLETE; a successful price download cannot certify the vendor's terminal-return treatment. Known-event spot checks remain limited checks, not proof of complete historical coverage.

A current-only sector map cannot estimate historical reclassification rates without an independent historical reference. The draft's proposed reclassification check therefore needs that reference, with dates and coverage. If unavailable, precommit to omitting sector neutralization, or explicitly study a current-classification proxy as a separate biased construction. Do not describe it as point-in-time or select the fallback after viewing performance.

## Required corrections before locking the equities draft

The [July draft](../superpowers/specs/2026-06-15-equities-confirmatory-backtest-preregistration-design.md) remains unlocked. The following defines the missing decision contract without choosing a benchmark or economic bar on the user's behalf:

1. Select one primary economic estimand and benchmark. For absolute Sharpe improvement, estimate the paired difference with joint resampling; for benchmark-relative IR, use active returns. For regression alpha, define the return series, regressors, intercept, units, and uncertainty estimator explicitly. Remove the undefined phrase “DSR-deflated alpha t”: a Sharpe adjustment cannot be applied to a regression t-statistic by renaming it.
2. Pin the economic threshold, family of hypotheses, estimator, serial-dependence assumptions, resampling/HAC settings, and multiplicity correction before performance access. If alpha is chosen, use a specified alpha confidence procedure and a compatible family-wise procedure; if a Sharpe-based gate is chosen, fully specify its own adjustment. An enumerated trial count alone is not an uncertainty procedure.
3. Use an uncertainty-aware three-way decision: the adjusted confidence set wholly above the economic threshold supports advancement; wholly below supports failure to clear that bar; overlap is inconclusive. Data-verification failures are INVALID and underpowered designs are INDETERMINATE. A point estimate below the bar alone is not conclusive refutation. Retain turnover/capacity/data gates as separate necessary conditions.
4. Simulate size and power for that exact estimator, threshold, dependence model, multiplicity, and actual binding horizon, including relevant non-Gaussian cases. Pin the acceptance targets before running the strategy. Retrospective power cannot repair an inconclusive result.
5. Record all choices and the exposure inventory in the pin artifact before the binding window is opened. Pre-registration lock and research execution remain separate decisions under the existing project contract.

These are substantive open design choices, not a software claim of a validated equities strategy. No threshold, immutable date split, sealed gate, or historical conclusion was changed as part of the repair.
