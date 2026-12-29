# Equities Long-Only Confirmatory Backtest — Pre-Registration DESIGN (DRAFT v2)

## Paused as of 2026-12-29 UTC

**Do not buy data, lock the design or run a backtest.** The [current decision](../../CURRENT_STATE.md) supersedes the proposed next steps below. Section 3.7 requires adequate power before a run. The [research memo](../../equities_pivot/DEEP_RESEARCH_GO_NO_GO_v1.md) considered 25 or more years and an effect near 0.5. Only post-publication years count for this decision, about 16 years using 2010 as an illustrative start. Longer vendor histories can support diagnostics only. The design cannot reliably distinguish the effects of interest. The existence of an edge remains unresolved.

**Feasibility check.** For illustration, compare the portfolio with an equally weighted passive portfolio subject to the same liquidity screen. Use net active returns and annualized information ratio (IR), the ratio of annualized active return to tracking error. Assume independent monthly observations, a normal approximation and standard error `1/√T` for T years. These calculations use no market observations and settle none of the choices in §§3.5–3.7.

| Illustrative search | One-sided level per direction | Minimum IR detectable against zero at 80% power | Inconclusive probability per portfolio for true IR in [0, 0.30] |
|---|---:|---:|---:|
| One portfolio | 5% | 0.62 | 62–70% |
| Ten portfolios, Bonferroni | 0.5% | 0.85 | 91–95% |

For this check, 0.30 is an illustrative minimum worthwhile IR. The outcome is inconclusive when the lower one-sided bound is at or below zero and the upper one-sided bound is at or above 0.30. The probability peaks at IR 0.15. Detecting a positive IR alone cannot establish that the portfolio clears an economic threshold. A future design still needs the decision rule and dependence checks in the [audit errata](../../operations/AUDIT_ERRATA_2026-09-17.md).

**Reopen only after a revised design demonstrates at most about 20% inconclusive probability across that entire interval.** With a single test, detecting IR 0.30 against zero at 80% power takes about 69 years. Meeting the stronger worst-case target takes 87 whole years under this approximation. Reconsider data only after the design meets that target.

The paired Sharpe comparison in §3.5b is a separate illustration. Portfolio and passive Sharpe ratios of 0.5 and 0.4–0.5 imply a gap of at most 0.1. Assuming jointly Gaussian monthly returns, correlation 0.90–0.98 and a common annual Sharpe near 0.5 under the null, the detectable gap over 16 years is about **0.13–0.28** at one-sided 5% and 80% power for one comparison.

**Execution prerequisite.** Repair position sizing before using this engine for equities. Sizing a buy for 99% of cash at the signal close can trigger a `Margin` rejection on a next-open gap up of about 0.94% with the default 7 bps per side. The engine now logs and counts such orders. The sizing rule remains unchanged. Omit sector neutralization while historical sector classifications are unavailable.

## Historical draft and audit notes

**2026-09-17 audit addendum:** Before LOCK, apply the [statistical and data corrections](../../operations/AUDIT_ERRATA_2026-09-17.md). In particular, §3.5's “DSR-deflated alpha t” is undefined, §3.10 requires historical sector evidence, and §4's below-bar outcome needs an uncertainty-aware decision. This draft remains unapproved.

**Draft v2 remains unlocked.** Any future run requires separate user authorization and Gate-1 evidence. The proposals below remain for historical context.
**Date:** 2026-06-15 UTC (v1); 2026-07-02 UTC (v2 fold)
**Branch:** `equities-data-feasibility-scoping`
**Parents:** [direction spec](2026-06-15-cross-sectional-alpha-go-no-go-direction-design.md); [criteria LOCK](2026-06-03-equities-data-feasibility-criteria-lock.md); deep-research memo [`docs/equities_pivot/DEEP_RESEARCH_GO_NO_GO_v1.md`](../../equities_pivot/DEEP_RESEARCH_GO_NO_GO_v1.md) (SPLIT verdict).
**2-leg provenance (v2):** formal external 2-leg run 2026-07-02 per v1 §5 — Codex leg verdict **NOT-READY** (11 findings); advisor leg verdict **LOCK-READY-WITH-CHANGES** (9 findings, 4 gating). The two changelists converge on the same core gaps; the divergent verdict labels are semantics (both mean "fold, then LOCK"). v2 folds every convergent finding. Items that are genuinely Charlie's decisions are presented as **pre-enumerated menus** to be chosen AT the LOCK register (§3.5a, §3.5b), so the choice is a pre-committed philosophy, not a number picked after any preliminary reading.

---

## 1. Purpose

The deep-research SPLIT verdict KILLed the short-leg-dependent / microcap book (earned) and **warranted a cheap, refutation-powered, pre-registered confirmatory backtest of the LONG-ONLY, liquidity-filtered, diversification-first ensemble.** This document pre-registers that test's design **BEFORE any equity data is touched** (anti-hindsight), so the eventual run cannot be rationalized after seeing results.

**Refutation framing:** the test is cheap and refutation-powered — if the ensemble nets at-or-below the pre-registered bar OOS, that is a **clean earned negative at near-zero cost** (the most likely outcome per the memo's low-confidence-it-clears prior). The point is a definitive yes/no, not a deployment.

## 2. Discipline

Pre-commit now the decisions that prevent hindsight (factor set, liquidity-floor principle, deployable bar, DSR-N surface, kill line, verification gates). Genuinely data-dependent *calibrations* (exact floor thresholds, exact cost bps) are flagged **"pin at build, pre-OOS"** — pinned via the **pin-artifact mechanism of §3.9** (committed file + recorded sha + harness hash-assert) before the OOS window is touched, not after. Nothing here is locked until Charlie registers a LOCK.

## 3. Pre-registered design

### 3.1 Universe & liquidity floor (HARD)
US common stocks, survivorship-free, PIT-reconstructed (Gate-1 H1/H3). **Liquidity floor** that excludes the un-harvestable high-spread microcap tail (Thread 1): e.g., price ≥ $5 **AND** trailing dollar-ADV ≥ a threshold **AND** market-cap above a percentile. Exact thresholds pinned at build pre-OOS (§3.9); the **principle** (a floor removing the un-investable tail) is locked now. Universe policy (share-class/dual-class, ADR, fund/REIT exclusions) is pinned at LOCK (Codex Gate-1 build obligation).

### 3.2 Factor set (HARD — small, anti-DOF)
A SMALL pre-registered set of slowest-decaying, low-turnover, **long-leg-dominant** factors — candidates: {12−1 momentum, value (book/market or earnings yield), profitability/quality, low-volatility (long leg)}. **At LOCK, "candidates" is replaced by the exact binding list with, per factor: formula, lookback, accounting/filing lag, winsorization rule, and missing-data rule** — no "or" branches survive the LOCK (2-leg convergent). Every definitional variant *considered* in reaching the binding list is enumerated in the pin-file and counted in DSR-N (§3.6). **No post-hoc additions.**

### 3.3 Construction (HARD)
Long-only (or long-tilt — one binding choice at LOCK), liquidity-filtered, **sector-neutralized** (PIT GICS, Gate-1 H7; **retail-fallback degraded mode pre-committed in §3.10**), **diversification-first** equal-or-risk-weighted (one binding choice at LOCK) ensemble across the factor set. **NO free-running regime/HMM classifier** (Thread 2: timing loses to diversification + multiplies DOF). At most **ONE** pre-registered, economically-motivated, cost-aware conditioner (factor valuation spread OR own-volatility — one binding choice at LOCK), counted in DSR-N. Rebalance frequency pinned at LOCK **and counted in DSR-N** (§3.6).

### 3.4 Costs & execution (HARD)
Realistic **retail** transaction costs + spread + (where modellable) impact at retail size. Cost model (bps/side) pinned at LOCK. Execution convention: **signal at close, execute next session** (no same-bar look-ahead), consistent with project execution discipline. **Missing-open fill rule pinned at LOCK** (historical daily *open* coverage has known limitations — Gate-1 Codex note): if the next-session open is missing/unreliable, the pre-committed fallback fill price (e.g. next-session close) applies, stated as a pinned assumption (mirrors the BTC zero-volume fill-deferral discipline).

### 3.5 Deployable bar (HARD — the key correction from the memo's 2-leg)
Set on the **equities frame's OWN economics**, NOT BTC's imported ~1.0 single-asset Sharpe bar.

**3.5a Supersession clause (2-leg convergent, explicit not silent):** the LOCK of this document **supersedes the criteria-LOCK §4 provisional kill line ("net IR below ~1.0 → DON'T-BUILD") for the long-only frame**. That provisional line was imported from BTC's single-asset economics before the memo's methodology leg reopened the bar; the supersession is recorded here so the override is on the record per the project's document-conflict-priority discipline. Gate-2's *structure* (net-of-cost, post-publication, liquidity-filtered, pre-committed kill line) is unchanged — this confirmatory backtest **is** Gate 2's execution vehicle for the long-only book; only the bar's *value/definition* is re-set.

**3.5b Bar-definition menu (Charlie chooses ONE at LOCK — philosophy first, number visible against the ~0.5 prior):**
- **Option A — absolute margin over passive:** net Sharpe ≥ benchmark Sharpe + m (m pinned, e.g. +0.2). *Prior read: central ~0.5 book vs long-run passive ~0.4–0.5 → borderline; honest but coarse.*
- **Option B — alpha t-stat on the residual:** DSR-deflated alpha t ≥ 2.0 from a regression on the benchmark(s) spanning the book's passive exposures. *Strictest; a size/beta tilt cannot masquerade as edge (advisor lean).*
- **Option C — benchmark-relative IR:** net active return / tracking error ≥ k (k pinned, e.g. 0.5). *Standard active-management framing.*

**Benchmark (one primary, chosen at LOCK):** the honest counterfactual must match the book's incidental exposures — the advisor lean is an **equal-weight passive book of the SAME liquidity-filtered universe** (matches size/universe; only the factor tilt differs), with SPY reported as a secondary reference only (cap-weighted; beating it partly on the size premium is not factor alpha). The margin/metric applies to the primary benchmark only.

### 3.6 Multiplicity / DSR-N (HARD — operational counting rule, 2-leg convergent)
The DSR trial count **N must cover the FULL pre-registered search surface**, counted by explicit enumeration in the pin-file (§3.9):

> N = (factor subsets considered) × (per-factor definitional variants considered) × (liquidity-floor tuples considered) × (rebalance frequencies considered) × (conditioner choices considered, incl. "none")

This is the `hypotheses_attempted`-not-`approved` discipline transposed to pre-registration: N counts the surface *considered*, not the single configuration chosen. N is pinned at LOCK; any later widening voids the pre-registration.

### 3.7 OOS window & power (HARD — binding window resolved, Codex catch)
**Binding evaluation window = the post-publication / decayed era** (exact start pinned at LOCK, e.g. post-2010 or factor-specific post-publication dates), per the criteria-LOCK Gate-2 pre-commitment — **not** the full multi-decade history, which contains the anomaly-rich pre-publication era that inflates published numbers. The longer history (≥20–25 yr) is used ONLY for (i) the V1 known-answer gate and (ii) non-binding diagnostics; it cannot rescue a post-publication failure. Equities have **no immutable touch-once lock**, so the BTC confirmation-power wall does not bind — but power must be *demonstrated, not assumed*: compute the **MDE on the net-of-retail-cost return series** (not the gross factor spread) **at the actual pinned DSR-N and the binding window's actual T**, with the estimator (HAC/block-bootstrap choice) pinned at LOCK. **Under-power rule (pre-committed):** if the computed MDE exceeds the bar's target band, the run's negative outcome is reported **INDETERMINATE-UNDER-POWER**, not KILL and not PASS (§40.1 category-error avoidance) — and the design must be revised before running, since an underpowered confirmatory test is not worth firing.

### 3.8 Verification gates (HARD — Gate-1 LOCK V0–V3, build-time; mechanical thresholds)
Pre-committed build gates, with **numeric tolerances pinned at LOCK** (not judgment calls — Codex): **V1** known-answer (rebuild 12−1 momentum → correct sign; Sharpe within a pinned band of the published order of magnitude; identifiable 2009 momentum crash within a pinned drawdown/timing window); **V2** leakage tripwire (deliberately future-peeking variant must exceed a pinned Sharpe, e.g. ≫3; the clean pipeline must stay below a pinned ceiling); **V3** survivorship A/B (full universe vs survivors-only must diverge by more than a pinned margin, esp. shorts/crisis decades — and V3 is only interpretable AFTER the H2 delisting spot-check has PASSED on the data path in use). Plus the **terminal-return semantics** check (CIZ/`DlyRet` double-counting trap; delisting returns captured once, correctly signed). **Vendor-specific gates on the retail path** (2-leg convergent): total-return field semantics (Sharadar `closeadj` vs `close`; dividend/spinoff treatment), GICS-vintage look-ahead check (§3.10), single-vendor no-fusion assertion (H8), and **raw vendor snapshot + release date + sha256 frozen** before any run (vendor histories get revised).

### 3.9 Pin-artifact mechanism (HARD — new in v2; 2-leg convergent, highest-leverage)
All "pin at build, pre-OOS" calibrations (exact floor thresholds, cost bps, factor definitions, benchmark + bar per §3.5, turnover/capacity caps per §3.11, DSR-N enumeration per §3.6, OOS window start, V-gate tolerances, missing-open fill rule) are written to a **single committed pin-file** (`docs/equities_pivot/CONFIRMATORY_BACKTEST_PINS_v1.md`) **before the binding OOS window is read**; the commit sha is recorded, input data snapshot hashes are recorded alongside, and the **run harness asserts the pin-file's hash matches the recorded sha before touching OOS data** (structural gate, mirroring `check_wf_semantics_or_raise` / the §37.1-gate pattern). The pin commit includes a **no-peek attestation** (what data had been viewed at pin time). Any post-OOS change to a pin is then a visible new commit against a sealed hash — pre-registration by mechanism, not honor system.

### 3.10 Retail-fallback degraded mode (HARD — new in v2; pre-committed, not improvised)
If Gate-1 resolves via the **retail fallback** (single-vendor; Gate-1 matrix: H7 sector data current-only, H2 pending spot-check):
- **Sector neutralization:** run a bounded **reclassification-rate check** on the current-GICS map over the binding window; if the induced look-ahead is immaterial under a pinned threshold, neutralize on it (recorded as a degraded proxy); **else drop sector-neutralization and re-state the tested construction explicitly** as long-only-without-sector-neutral — on the record, in the pin-file, before the run. Improvising after seeing which data path resolved is a hindsight surface; this clause closes it.
- **V-gates:** re-specified for single-vendor per §3.8 (V3 gated on the H2 spot-check PASS; no cross-vendor fusion).
- **H2:** the retail path is usable only after the delisting spot-check (protocol + harness: `scripts/equities_spotcheck.py`) returns PASS on the vendor in use.

### 3.11 Turnover & capacity gates (HARD — new in v2; advisor F3)
A "pass" must not come from an untradeable corner: pre-register (i) an **annualized two-way turnover ceiling** (pinned at LOCK; the §3.2 low-turnover thesis makes this binding-but-free), and (ii) a **capacity floor** — the book must clear the bar with position sizes ≤ a pinned fraction of each name's trailing dollar-ADV at the retail size the §3.4 cost model assumes. Both are HARD pass-gates: clearing the bar while violating either is a FAIL-for-deployability, reported as such.

## 4. Pre-committed outcomes (anti-hindsight)

- **CLEARS** the pre-registered bar (post-cost, post-DSR-N, binding OOS window, turnover/capacity gates honored) → a candidate worth a **future build register** (not an auto-build).
- **BORDERLINE** (at the bar) → reported inconclusive; no build.
- **BELOW the bar / ≤0 OOS** → **clean earned negative** ("the long-only retail residual does not clear a sensible bar"); the most likely outcome per the memo's prior — pre-committing makes it a clean result, not a failure.
- **INDETERMINATE-UNDER-POWER** (§3.7: computed MDE above the target band) → no verdict; design revised before any run.
- Any verification gate (V1–V3, vendor gates) fails → pipeline broken; fix before any verdict.

## 5. Governance

DRAFT v2; **not LOCKED**. The RUN is a separate future Charlie register, gated on Gate-1 resolving to PASS (WRDS or clean retail fallback). **Locking this design does NOT constitute a build register**: the confirmatory-backtest RUN uses this design under its own register, and a *deployable* build requires its own separate register **even on a PASS** (advisor F7). Authorizes nothing; the BTC freeze stands; reviewer/2-leg convergence is advisory only. The formal external Codex + advisor 2-leg recommended by v1 **ran 2026-07-02** (verdicts + adjudication in the header); the remaining open items at the LOCK register are exactly the **menus of §3.5b** (bar definition + primary benchmark) and the **pinned numbers** enumerated in §3.9.
