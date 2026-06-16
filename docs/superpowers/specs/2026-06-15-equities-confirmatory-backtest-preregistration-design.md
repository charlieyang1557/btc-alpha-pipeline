# Equities Long-Only Confirmatory Backtest — Pre-Registration DESIGN (DRAFT)

**Status:** DRAFT — pre-registration **NOT yet locked**. Awaiting Charlie review + 2-leg + a LOCK register. **Authorizes nothing**; the actual backtest RUN is a separate future Charlie register, **gated on Gate-1 data resolution** (WRDS, or a clean retail fallback per the spot-check protocol).
**Date:** 2026-06-15 UTC
**Branch:** `equities-data-feasibility-scoping`
**Parents:** [direction spec](2026-06-15-cross-sectional-alpha-go-no-go-direction-design.md); [criteria LOCK](2026-06-03-equities-data-feasibility-criteria-lock.md); deep-research memo [`docs/equities_pivot/DEEP_RESEARCH_GO_NO_GO_v1.md`](../../equities_pivot/DEEP_RESEARCH_GO_NO_GO_v1.md) (SPLIT verdict).

---

## 1. Purpose

The deep-research SPLIT verdict KILLed the short-leg-dependent / microcap book (earned) and **warranted a cheap, refutation-powered, pre-registered confirmatory backtest of the LONG-ONLY, liquidity-filtered, diversification-first ensemble.** This document pre-registers that test's design **BEFORE any equity data is touched** (anti-hindsight), so the eventual run cannot be rationalized after seeing results.

**Refutation framing:** the test is cheap and refutation-powered — if the ensemble nets at-or-below the pre-registered bar OOS, that is a **clean earned negative at near-zero cost** (the most likely outcome per the memo's low-confidence-it-clears prior). The point is a definitive yes/no, not a deployment.

## 2. Discipline

Pre-commit now the decisions that prevent hindsight (factor set, liquidity-floor principle, deployable bar, DSR-N surface, kill line, verification gates). Genuinely data-dependent *calibrations* (exact floor thresholds, exact cost bps) are flagged **"pin at build, pre-OOS"** — pinned in writing before the OOS window is touched, not after. Nothing here is locked until Charlie registers a LOCK.

## 3. Pre-registered design

### 3.1 Universe & liquidity floor (HARD)
US common stocks, survivorship-free, PIT-reconstructed (Gate-1 H1/H3). **Liquidity floor** that excludes the un-harvestable high-spread microcap tail (Thread 1): e.g., price ≥ $5 **AND** trailing dollar-ADV ≥ a threshold **AND** market-cap above a percentile. Exact thresholds pinned at build pre-OOS; the **principle** (a floor removing the un-investable tail) is locked now.

### 3.2 Factor set (HARD — small, anti-DOF)
A SMALL pre-registered set of slowest-decaying, low-turnover, **long-leg-dominant** factors — candidates: {12−1 momentum, value (book/market or earnings yield), profitability/quality, low-volatility (long leg)}. The exact list + each factor's definition is pinned at LOCK. **No post-hoc additions** (additions inflate the DSR-N surface, §3.6).

### 3.3 Construction (HARD)
Long-only (or long-tilt), liquidity-filtered, **sector-neutralized** (PIT GICS, Gate-1 H7), **diversification-first** equal-or-risk-weighted ensemble across the factor set. **NO free-running regime/HMM classifier** (Thread 2: timing loses to diversification + multiplies DOF). At most **ONE** pre-registered, economically-motivated, cost-aware conditioner (factor valuation spread OR own-volatility), counted in DSR-N. Rebalance frequency pinned at LOCK.

### 3.4 Costs (HARD)
Realistic **retail** transaction costs + spread + (where modellable) impact at retail size. Cost model (bps/side) pinned at LOCK. Execution convention: **signal at close, execute next session** (no same-bar look-ahead), consistent with project execution discipline.

### 3.5 Deployable bar (HARD — the key correction from the 2-leg)
Set on the **equities frame's OWN economics**, NOT BTC's imported ~1.0 single-asset Sharpe bar. Pre-commit: net-of-retail-cost risk-adjusted return (Sharpe/IR) that **beats a passive benchmark** (e.g., SPY buy-and-hold and/or an equal-weight passive equity book) by a pre-set margin, accounting for the book's lower capacity/complexity. Exact benchmark + margin + threshold pinned at LOCK. *(Honest prior: central net-IR ~0.5; the bar decides clear vs fail — which is precisely why it must be pre-registered, not imported.)*

### 3.6 Multiplicity / DSR-N (HARD)
The DSR trial count **N must cover the FULL pre-registered search surface** — factor-selection choices + liquidity-floor choices + the conditioner — **not just the conditioner** (methodology-leg finding). N pinned at LOCK.

### 3.7 OOS & power (HARD)
Use the long daily history (decades; e.g., ≥20–25 yr) as genuine OOS — equities have **no immutable touch-once lock**, so the BTC confirmation-power wall does not bind here. Compute the **equities-specific MDE at the actually-available T** BEFORE asserting any power constraint. OOS window + MDE/power target pinned at LOCK.

### 3.8 Verification gates (HARD — Gate-1 LOCK V0–V3, build-time)
Pre-committed build gates: **V1** known-answer (rebuild 12−1 momentum → right sign, order of magnitude, 2009 crash); **V2** leakage tripwire (a deliberately future-peeking variant must light up; the clean pipeline must not); **V3** survivorship A/B (full universe vs survivors-only must diverge materially). Plus the **terminal-return semantics** check (Codex's CIZ double-counting trap; confirm delisting returns are captured once, correctly signed).

## 4. Pre-committed outcomes (anti-hindsight)

- **CLEARS** the pre-registered bar (post-cost, post-DSR-N, OOS) → a candidate worth a **future build register** (not an auto-build).
- **BORDERLINE** (at the bar) → reported inconclusive; no build.
- **BELOW the bar / ≤0 OOS** → **clean earned negative** ("the long-only retail residual does not clear a sensible bar"); the most likely outcome per the memo's prior — pre-committing makes it a clean result, not a failure.
- Any verification gate (V1–V3) fails → pipeline broken; fix before any verdict.

## 5. Governance

DRAFT; **not LOCKED**. The RUN is a separate future Charlie register, gated on Gate-1 resolving to PASS (WRDS or clean retail fallback). Authorizes nothing; the BTC freeze stands; reviewer/2-leg convergence is advisory only. A formal external Codex + advisor 2-leg is recommended on this DRAFT **before** Charlie registers the LOCK.
