# Should we invest in multi-asset crypto ranking?

2027-01-01 UTC · Feasibility assessment · **Defer spending and development.**

Even a free, complete history of the example exchange would leave less than a 50% chance of confirming the proposed minimum advantage under the central assumptions. Actual coverage is less certain. A portfolio engine would resolve neither limitation. Keep the idea on file without buying data, building the engine or running a market test.

This extends the [offline review](CRYPTO_CROSS_SECTIONAL_FEASIBILITY.md) with a decision threshold, calendar bounds and checks of public documentation. No market series were downloaded, no vendor dataset was audited and no strategy returns were measured. The assumptions below are open for review. The [BTC freeze](POST_PATHD_FREEZE_NOTE.md), paused equities work and existing evaluation rules stay in force.

## 1. What advantage would justify the work?

Consider one weekly, unlevered, long-only ranking on Binance spot with USDT as the common quote. For illustration, equally weight the top group by trailing momentum. Compare with all eligible assets equally weighted. Both portfolios use the same historically knowable universe, cutoff, cash, constraints and exit rules. Use completed information at the UTC cutoff and trade only at a later eligible opportunity. This isolates selection better than a BTC-only comparison. Size, liquidity and market exposure could still explain a difference.

Use the annualized arithmetic mean of the paired **net** return difference divided by its annualized volatility (tracking error, TE). This is the active information ratio (IR). As a working minimum, carry forward **IR 0.50** from the offline review. It asks for one unit of expected net advantage per two units of active risk, leaving a margin above merely breaking even. It is a judgment for screening, with no claim that the user has adopted it or that a strategy can earn it. At TE of 10%, 15% or 20%, that means 5, 7.5 or 10 percentage points (pp) of annual net excess respectively.

Both sides trade. For fully invested portfolios with weekly one-way turnover of 30% and 5% measured from drifted weights, extra annual cost in return units is approximately `2 × 52 × (0.30 × strategy cost − 0.05 × benchmark cost)`. Enter each all-in per-side cost as a decimal. The factor of two counts sales and purchases. The table holds TE at 15%.

| Strategy / benchmark cost per side (bps) | Extra annual cost (pp) | Gross annual excess needed for net IR 0.50 (pp) |
|---|---:|---:|
| 7 / 7 | 1.82 | 9.32 |
| 15 / 15 | 3.90 | 11.40 |
| 30 / 30 | 7.80 | 15.30 |
| 30 / 15 | 8.58 | 16.08 |

Seven bps is the legacy convention. Fifteen is a spot planning anchor. Thirty stresses less liquid trades. These linear scenarios assume constant turnover and omit compounding, opening and terminal trades, cash changes and exceptional losses. A real estimate needs actual notional traded on each side. Any incremental annual fixed expense divided by capital further raises the gross requirement if the hurdle must cover that expense. No capital size, budget or cost estimate is inferred here.

## 2. Could the available history settle that question?

Ask whether the net IR clears **0.50**. Give the idea a favorable true IR of **1.00**, twice the hurdle, for planning only. For one comparison, one-sided 5% size, 80% target power, known TE and independent normal increments, write `g = true IR − hurdle` and let T denote independent years. With m comparisons and a Bonferroni adjustment, use the standard normal CDF Φ and quantile z.

- Power to clear the hurdle is `Φ(g × √T − z(1 − 0.05/m))`.
- The true IR needed for 80% power is `hurdle + (z(1 − 0.05/m) + z(0.80)) / √T`.
- With a gap of 0.50 this takes **25 whole years** for one test, 36 for three or 47 for ten. For one test with true IR 1.00, changing the hurdle to 0.25 or 0.75 requires 11 or 99 years. Testing against zero would take only seven years and would leave the economic question open.

The [exchange launch](https://www.binance.com/en/blog/from-our-ceo/2435011738702007817) bounds this venue's calendar. [Tardis's coverage notes](https://docs.tardis.dev/historical-data-details/binance) distinguish early major pairs from all spot pairs. Count from the start of each stated day until 2027-01-01 00:00 UTC, exclusive, using 365.25 days per year. Treat every day as usable with independent return increments for this optimistic comparison. Calculations use unrounded spans.

| Scenario | Years | Power at true IR 1.00 vs 0.50 | True IR for 80% power | Gross excess for that IR, 15 / 15 bps and 15% TE (pp/year) |
|---|---:|---:|---:|---:|
| Five independent years, hypothetical | 5.00 | 29.9% | 1.612 | 28.08 |
| Vendor all-pair recording from 2021-03-05 | 5.83 | 33.1% | 1.530 | 26.85 |
| Vendor major pairs from 2019-03-30, incomplete universe | 7.76 | 40.0% | 1.393 | 24.79 |
| Entire exchange lifetime from 2017-07-14 | 9.47 | 45.8% | 1.308 | 23.52 |

These are calendar scenarios for one comparison. The vendor dates describe that service only. A diversified, tradable USDT basket on opening day has not been established. Listings, lookbacks, gaps, publication lags and prior research exposure can all reduce usable history. Check the [exposure ledger](../operations/DATASET_EXPOSURE.md) before proposing dates. Prior BTC use, including the forward window, must be reconciled with any new design. Neither automatic reuse nor a blanket exclusion of every overlapping asset follows. **Independent usable years remain unknown.** More assets may diversify risk but cannot multiply the length of a paired portfolio series.

For a sense of decision risk, call a result inconclusive when the one-sided 95% lower and upper bounds straddle 0.50. With five years and true IR 1.00, this occurs about **69.8%** of the time. At exactly the hurdle the chance is 90% by construction. Failure to clear the hurdle alone cannot rule out an advantage. No tolerance for uncertainty has been adopted for crypto.

Two sensitivities explain what could change the economics. With five years, 30 / 15 bps raises the gross requirement for 80% power to **32.76 pp**. Conversely, if pairing reduces TE to 10% while keeping an absolute net floor of 7.5 pp, the requirement at 15 / 15 bps drops to **22.52 pp**. Holding both IR assumptions fixed instead leaves the required years unchanged.

## 3. Can we reconstruct the universe, exits and execution costs?

**Partial public evidence, insufficient for a decision backtest.** The following checks pair official notices with data documentation. They establish specific scheduled events and limitations. The frequency of missing events, actual fills and realized recoveries remain unknown.

| Need | What the public sources establish | Remaining work before relying on it |
|---|---|---|
| Historical constituents | [Binance public files](https://github.com/binance/binance-public-data) document spot bars and trades. [Exchange information](https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md) describes current trading rules. [Vendor metadata](https://docs.tardis.dev/api/instruments-metadata-api) distinguishes recording dates from trading status, warns of reused symbols and incomplete older fields, and restricts access. | Reconstruct dated instrument identities, listings, suspensions, resumptions and removals including dead names. Record when each version was knowable. Reconcile independent event records with tradability at each cutoff. A first or last recorded trade alone cannot do this. |
| Terminal exits | YFII/USDT was [scheduled to open](https://www.binance.com/en-AE/support/announcement/detail/ac34042b96d04b5e8464613f27567353) on 2020-09-01 at 11:00 UTC. The [removal notice](https://www.binance.com/en-NG/support/announcement/detail/f43511a4c1d347a8a2dd1efbdd2fe716) set cessation at 2023-08-22 03:00 UTC. A 2023-11-24 amendment clarified that stablecoin conversion was uncertain. | Preserve original and amended publication times. Do not backdate a clarification, assume an exit at the final print or assign a payout without evidence. Retain unfilled holdings and bound unresolved recoveries for both portfolios. |
| Unit changes | After [BNX/USDT listing](https://www.binance.com/en/support/announcement/detail/0337a0095c5b47f09a4882b6af624bdd), the [redenomination plan](https://www.binance.com/en/support/announcement/detail/4d23ada51a2e4fa182835c77d51ba1a9) scheduled suspension at 2023-02-16 03:00 UTC and reopening at 2023-02-24 08:00 UTC under the same symbol, with 100 new units per old unit. | Check effective events, order cancellations and eligibility. Reconcile quantities and prices across the break. A gap can represent a conversion. Raw prices spanning this event cannot be used directly for momentum. |
| Execution and capacity | [Fee changes](https://www.binance.com/en-NG/support/announcement/detail/be13a645cca643d28eab5b9b34f2dc36) put BTC/USDT back on tiered fees from 2023-03-22 00:00 UTC. [Order filters](https://github.com/binance/binance-spot-api-docs/blob/master/filters.md) constrain size and notional. [Tardis](https://docs.tardis.dev/historical-data-details/binance) describes historical book updates and snapshots. | Verify point-in-time fees, promotions, filters and sequence-complete depth at the delayed order time. Estimate spread, impact, partial fills, capacity and stress exits separately for each portfolio. Bars alone cannot price these trades. |

For example, if the strategy is two percentage points overweight a failed asset and its recovery is 50 percentage points below the assumption, the paired return falls by one percentage point in that event. An underweight reverses the sign. Excluding the asset from both histories does not generally cancel the bias. Stop if credible recovery or cost bounds change the decision.

## 4. Is there a case for proceeding anyway?

There is a research rationale. [Liu, Tsyvinski and Wu](https://www.nber.org/papers/w25882) identify a cross-sectional momentum factor in a broader study. [Ammann and coauthors](https://alexandria.unisg.ch/entities/publication/ed11eb12-4cd1-4e08-b3a4-f577ad6e4a66) find sensitivity to survival and delisting assumptions, particularly for equal weighting, and no positive one-week momentum relationship after correction. Neither study answers this single-venue, long-only, cost-adjusted comparison. Weekly rebalancing need not mean a one-week lookback.

The recommendation could change with a substantially stronger credible effect. For example, transplanting the old favorable **daily** sensitivity of IR 1.387 into this weekly comparison would give 86.1% power over the entire venue lifetime but only 69.0% over the vendor's all-pair span. That number came from assumed breadth, turnover and costs in a different model. There is no independent evidence here to support that transfer.

**Defer further investment.** There is no reason to pay for data or build the shared-cash engine while the central case lacks sufficient history even under ideal coverage. The strategy's edge remains unknown. The next useful evidence would be an independently justified effect range and a demonstrably usable window that together could settle the economic decision.

1. Before revisiting acquisition, agree on the comparison, minimum net advantage, plausible alternative, trial family and acceptable uncertainty. Show adequate power for defensible assumptions and eligible dates without choosing a factor from its test results. For perspective, even the full advertised all-pair span would require a true net IR of about 1.53 for 80% power against 0.50. Review the design independently and validate error rates with dependence, changing membership and estimated TE under [methodology §40](../discipline/METHODOLOGY_NOTES.md) before formal use.
2. Only if the case survives and the user separately approves, audit coverage without examining strategy returns. Reconcile historical rosters, dead names, changes of units and stressed trading costs at the intended size. Require traceable records or bounds that preserve the decision. A different vendor can improve coverage within the venue's lifetime.
3. Reconsider engineering only if both issues clear. The [implementation review](CRYPTO_CROSS_SECTIONAL_FEASIBILITY.md) identifies shared cash, concurrent orders and instrument-level accounting as prerequisites. Require a separately approved design and synthetic tests before any market experiment.

## Reproduce the scenarios offline

Run `python -m doctest docs/phase5/CRYPTO_CROSS_SECTIONAL_INVESTMENT_DECISION.md` in a clean copy. These examples check arithmetic only.

```pycon
>>> from datetime import date
>>> from math import ceil, sqrt
>>> from statistics import NormalDist
>>> costs = [104 * (0.30 * a - 0.05 * b) / 100 for a, b in [(7, 7), (15, 15), (30, 30), (30, 15)]]
>>> [(round(c, 2), round(c + 0.50 * 15, 2)) for c in costs]
[(1.82, 9.32), (3.9, 11.4), (7.8, 15.3), (8.58, 16.08)]
>>> cdf, z = NormalDist().cdf, NormalDist().inv_cdf
>>> k = [z(1 - .05 / m) + z(.8) for m in (1, 3, 10)]
>>> [ceil((a / .50)**2) for a in k]
[25, 36, 47]
>>> [ceil((k[0] / (1.00 - floor))**2) for floor in (.25, .75, 0)]
[11, 99, 7]
>>> starts = [date(2021, 3, 5), date(2019, 3, 30), date(2017, 7, 14)]
>>> years = [5.] + [(date(2027, 1, 1) - d).days / 365.25 for d in starts]
>>> needed = [.50 + k[0] / sqrt(t) for t in years]
>>> [(round(t, 2), round(100 * cdf(.50 * sqrt(t) - z(.95)), 1), round(ir, 3), round(ir * 15 + costs[1], 2)) for t, ir in zip(years, needed)]
[(5.0, 29.9, 1.612, 28.08), (5.83, 33.1, 1.53, 26.85), (7.76, 40.0, 1.393, 24.79), (9.47, 45.8, 1.308, 23.52)]
>>> [round(100 * (cdf(z(.95) - g * sqrt(5)) - cdf(-z(.95) - g * sqrt(5))), 1) for g in (.50, 0)]
[69.8, 90.0]
>>> round(needed[0] * 15 + costs[3], 2), round(7.5 + 10 * k[0] / sqrt(5) + costs[1], 2)
(32.76, 22.52)
>>> [round(100 * cdf((1.387 - .50) * sqrt(t) - z(.95)), 1) for t in (years[-1], years[1])]
[86.1, 69.0]

```
