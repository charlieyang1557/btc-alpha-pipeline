# Multi-asset crypto ranking — offline feasibility review

2026-12-30 UTC · planning only · **Defer the portfolio build and any market test.**

Ranking coins answers a different question from timing BTC. A small spot portfolio is technically plausible, but we have no verified point-in-time universe, executable cost history or adequate independent confirmation window for it. The earlier optimistic calculation also falls well short of the old confirmation test. None of this establishes whether a ranking signal exists. This review uses repository documents, code and arithmetic only. No prices, returns, market counts or vendor claims were checked.

## What the earlier decision actually covers

The [freeze](POST_PATHD_FREEZE_NOTE.md) leaves relative ranking untested. In particular, a negative result for directional basis does not resolve the value of **relative** basis. The [direction memo, §2](../superpowers/specs/2026-06-15-cross-sectional-alpha-go-no-go-direction-design.md) deferred crypto. Its rough 15–20 liquid names, 1.4–3.6 gross IR and 4–6 build cycles were planning estimates. The paused US equities program does not authorize a switch.

The [power study, Half B](EVAL_GATE_POWER_STUDY.md) used a separate daily grid of 15–25 names, information coefficient (IC) 0.02–0.05, pairwise correlation 0.7–0.9, rank persistence 0.5–0.9 and one-way turnover 30–70%. There was no measured panel. Reproducing the favorable corner with the [original formulas](../../backtest/eval_power.py) gives the following sensitivity.

| Model at 25 names and correlation 0.7 | Effective names | Gross annual IR | Net annual IR |
|---|---:|---:|---:|
| Equicorrelation, 25 / (1 + 24 × 0.7) | 1.404 | 0.801 | 0.253 |
| Generous sensitivity, 25 × 0.3 + 0.7 | 8.200 | 1.934 | 1.387 |

Gross = 0.05 × √(effective names × 365 × (1 − 0.5)). Cost drag = 2 × 0.0015 × 0.30 × 365 / 0.60 = 0.5475 in the old model's units, assuming 60% annual volatility. For historical context, the old roughly 105-day hourly DSR-FWER minimum detectable annual Sharpe was 4.63 for one hypothesis and 6.22 for three at 80% power. The old comparison used these as reference hurdles. Neither is a calibrated hurdle for a new active portfolio.

Return correlation measures common risk imperfectly. A benchmark-relative portfolio can cancel common moves. Neither effective-name formula is a bound on independent forecast errors. More names may improve diversification, but multiplying calendar years by symbols overstates the information in a single portfolio return series.

## A concrete question for any later proposal

**Could a long-only, unlevered spot ranking beat a tradable, equal-weight portfolio drawn from exactly the same eligible names after both pay costs?** This is a candidate comparison for scoping. No factor, venue, threshold, rebalance schedule or date is locked.

- Use one venue and quote currency, with eligibility determined before ranking. An illustrative low-complexity candidate ranks trailing price momentum at a weekly UTC cutoff and equally weights the top group. The comparator holds the entire eligible basket on the same schedule. Give both portfolios identical initial cash, trade constraints and exit rules. Report the paired net return difference, its tracking error and their annualized ratio (active IR). Check sensitivity to BTC exposure, market beta, size, liquidity, sector concentration and outlier names. A BTC-only comparison confounds selection with taking altcoin risk.
- Relative basis requires matched historical spot and perpetual instruments, contract changes and migrations, timestamped marks and funding conventions. Dated futures would also require roll rules. A market-neutral long/short variant also needs borrow or funding availability, margin, liquidations and stress fills. Neither is a free extension of the spot case. Count every alternative actually searched in the trial family.
- Require historical instrument IDs, listings, delistings, renames, migrations, trading halts, fee and lot rules, quote conversions and availability timestamps. Exclude stablecoin substitutes, levered tokens and duplicate exposures by a rule knowable then. Apply lagged liquidity, history and order-size screens using only completed data. Today's surviving tickers cannot reconstruct membership. Audit dead names against independent event records. Missing delisting proceeds need documented conservative bounds. If plausible bounds change the decision, stop.
- Rank on completed data available by the common cutoff. Allow for publication lag and use each venue's first eligible **later** fill. Keep unfilled, halted and unpriced holdings in the ledger, reserve their cash, and flag unresolved valuations. Never fill gaps from future prices or erase the losing name. Predefine what happens when too few names qualify. Apply the same treatment to the benchmark. Historical availability, capacity and the usable number of names remain unknown.

## How much gross excess return would be needed?

Illustrative turnover per rebalance is 30% for the strategy and 5% for the benchmark. For fully invested portfolios, one-way turnover is half the sum of absolute weight changes from **drifted** weights. At a common cost of c per side and F rebalances per year, extra annual drag is approximately `2 × c × F × (0.30 − 0.05)`. For changes in cash use actual buys plus sells. A future cost model must price each portfolio separately with fees, spreads, impact, capacity and stressed exits. These are linear sensitivities holding turnover constant across frequencies, without compounding or initial and terminal trading.

| Rebalances per year | Cost per side | Gross excess to break even | Gross excess for net IR 0.50 at 15% tracking error |
|---:|---:|---:|---:|
| 52 | 7 bps | 1.820% | 9.320% |
| 52 | 15 bps | 3.900% | 11.400% |
| 52 | 30 bps | 7.800% | 15.300% |
| 365 | 7 bps | 12.775% | 20.275% |
| 365 | 15 bps | 27.375% | 34.875% |
| 365 | 30 bps | 54.750% | 62.250% |

Seven bps is the engine convention, 15 is the earlier spot planning anchor and 30 is a stress assumption. The last column adds 0.50 × 15% = 7.5 percentage points. No observed cost or attainable excess return is implied. Lower trading frequency also changes signal decay and independent breadth.

## Can a future sample answer the question?

For an illustrative one-sided 5% test with 80% power, known tracking error and independent normal increments, the detectable annual **net active IR above the null** is approximately `(z(1 − 0.05/m) + z(0.80)) / √T` for m Bonferroni-adjusted comparisons and T independent years. This is a planning screen, separate from the prior Sharpe test.

| Comparisons | 1 year | 3 years | 5 years | 10 years | Whole years for IR 0.50 vs zero | Whole years for IR 1.00 vs zero |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2.486 | 1.436 | 1.112 | 0.786 | 25 | 7 |
| 3 | 2.970 | 1.715 | 1.328 | 0.939 | 36 | 9 |
| 10 | 3.417 | 1.973 | 1.528 | 1.081 | 47 | 12 |

Even five independent years would fall short of 80% power at a true IR of 1.00 against zero for a single comparison. To test an IR of 1.00 against an economic floor of 0.50, use the **Whole years for IR 0.50 vs zero** column because the two comparisons have the same effect size. Serial dependence, overlapping positions, common shocks, selection, changing token membership and uncertain tracking error require design-specific power checks. The US equities uncertainty target is specific to that proposal. No crypto target has been agreed.

## Implementation gap and decision

[run_backtest](../../backtest/engine.py) adds one feed, records one position series and pairs closing fills with the oldest entry across its book. The [DSL](../../strategies/dsl_compiler.py) looks up factors by timestamp and tracks one pending order. The [gap repair](../../backtest/execution_model.py) protects individual fractional entries. Applying it in a loop would give earlier symbols priority over shared cash.

Before any build, require all of the following evidence in order.

1. **Decision and power.** Agree on benchmark, minimum worthwhile net edge, tolerance for an inconclusive result, trial count and a genuinely available independent horizon. Check the [exposure ledger](../operations/DATASET_EXPOSURE.md) before proposing dates. Respect existing splits and prior exposure, including the used forward window. Stop if plausible effects remain below detectable levels. Independently review the design and validate its error rates under dependence before treating a calculation as conclusive, following [§40](../discipline/METHODOLOGY_NOTES.md).
2. **Data and economics.** If separately authorized, first audit instrument histories and coverage without inspecting strategy returns. Demonstrate recoverable exits, common-clock availability, executable size and a credible gross edge budget after differential costs. Stop if survivors are the only reconstructible universe or unresolved costs could reverse the conclusion.
3. **Execution feasibility.** Specify a panel keyed by instrument and availability time, per-symbol orders and lots, shared cash reservations, simultaneous allocation, explicit residual cash, deterministic partial fills and an independently reconciled benchmark. Before any market test, require synthetic checks for symbol-order invariance, one halted coin, delisting, simultaneous gaps, fee and lot rounding, insufficient cash and conservation of portfolio value.

**Recommendation remains defer.** The first two requirements lack evidence. Revisit only with separate authorization and a plausible path through both. No panel acquisition, strategy implementation, split change, preregistration or real-data test follows from this memo.

## Reproduce the arithmetic offline

Run `python -m doctest docs/phase5/CRYPTO_CROSS_SECTIONAL_FEASIBILITY.md` from a clean copy. The examples use only Python's standard library.

```pycon
>>> from math import ceil, sqrt
>>> from statistics import NormalDist
>>> names = [25 / (1 + 24 * .7), 25 * .3 + .7]
>>> drag = 2 * .0015 * .30 * 365 / .60
>>> gross = [.05 * sqrt(n * 365 * .5) for n in names]
>>> [(round(n, 3), round(g, 3), round(g - drag, 3)) for n, g in zip(names, gross)]
[(1.404, 0.801, 0.253), (8.2, 1.934, 1.387)]
>>> extra = [2 * bps / 10000 * f * (.30 - .05) for f in (52, 365) for bps in (7, 15, 30)]
>>> [(round(d * 100, 3), round((d + .5 * .15) * 100, 3)) for d in extra]
[(1.82, 9.32), (3.9, 11.4), (7.8, 15.3), (12.775, 20.275), (27.375, 34.875), (54.75, 62.25)]
>>> z = NormalDist().inv_cdf
>>> k = [z(1 - .05 / m) + z(.8) for m in (1, 3, 10)]
>>> [[round(a / sqrt(t), 3) for t in (1, 3, 5, 10)] for a in k]
[[2.486, 1.436, 1.112, 0.786], [2.97, 1.715, 1.328, 0.939], [3.417, 1.973, 1.528, 1.081]]
>>> [[ceil((a / gap)**2) for gap in (.5, 1.)] for a in k]
[[25, 7], [36, 9], [47, 12]]

```
