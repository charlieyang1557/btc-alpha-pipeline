# Equities Cross-Sectional — Deep-Research Go/No-Go Memo (v1, INTERIM)

**Status:** Research output (background workflow `wf_fa36a638-fc7`, 2026-06-15 UTC; 11 agents, ~1.07M tokens, 7 web-grounded researchers -> synthesis -> 2-leg adversarial verification -> finalize). **NOT a decision/seal; authorizes nothing.** Produced under [`docs/superpowers/specs/2026-06-15-cross-sectional-alpha-go-no-go-direction-design.md`](../superpowers/specs/2026-06-15-cross-sectional-alpha-go-no-go-direction-design.md). Internal 2-leg verification (source-check + methodology-skeptic) folded; a formal external Codex+advisor 2-leg is reserved for any decision SEAL. Charlie's binding read pending.

*(The leading paragraphs are the finalizer's adjudication of the two verification legs; the memo proper begins at `# MEMO (FINAL)`.)*

---

I'll produce the final memo. This is a finalization/editing task on already-gathered material with two verification reports in hand, so I'll work solo and write directly. Let me reason carefully through what each skeptic caught and what survives.

The source-verify leg is PASS-WITH-MINOR-NOTES: two LOW notes, both about provenance/transparency, neither load-bearing. Easy to fold in.

The method-verify leg is the substantive one: CHALLENGE-SUSTAINED-IN-PART. It does not overturn the whole memo, but it materially weakens one half. Let me extract precisely what it establishes versus what it asserts, so I don't over- or under-correct.

What the method skeptic actually establishes (and I judge correct):
- The BTC confirmation-power wall was caused by a **governance-specific** constraint: a ~105-day OOS forced by the immutable 2024-val/2025-test splits. That's documented in the project's own artifacts. Equities have no such immutable touch-once lock and have decades of daily history. So "the wall transfers and is WORSE" (draft link #3) is **causally inverted** — equities *relax* the binding constraint. This is the strongest finding and I judge it correct and well-grounded.
- Link #2 ("gate cannot rescue it" via regime-conditional timing) attacks a construction the memo itself rejects (free-running regime timing). It does not load-bear against the *static long-only diversified* book. Correct.
- Therefore the "each link independently sufficient / over-determined" framing is an over-claim. After removing the inverted link and the strawman, only link #1 (net IR ~0.5 < ~1.0 bar) load-bears for the long-only book.
- The ~1.0 deployable bar is **imported from BTC's single-asset Sharpe frame** and never justified for a diversified retail equity book. At a properly-set retail bar (~0.5–0.6), the central ~0.5 estimate is *at* the line, not clearly below.
- The right disposition for the long-only book is a **cheap, refutation-powered, pre-registered confirmatory backtest** over 20+ years — which is exactly the memo's own "untested-not-exhausted" fallback, wrongly declined on the refuted gate-power grounds.
- Two valid secondary points: possible decay double-counting in the prose (Chen-Velikov post-pub 9bps already contains M-P decay); DSR-N must count the implicit factor-selection + floor-choice search surface, not just the single conditioner.

What survives the challenge (skeptic concedes):
- Thread 1 net-of-cost / short-side facts are high-confidence and correct.
- The KILL of the **short-leg-dependent / microcap-illiquid** book is earned.
- Thread 2's qualitative anti-regime-timing conclusion is statistically sound.
- Thread 3 (on-chain) is untouched.

What the skeptic asserts but does NOT fully establish (I should not over-concede):
- It says ≥25yr daily history "confirms a 0.5 edge at 80% power" and CRSP/Compustat has it "for price-based factors." That's directionally right but carries real caveats the skeptic itself names (survivorship, PiT, and crucially that a *net-of-realistic-retail-cost* 0.5 IR over 25yr is not the same as a gross factor-spread series). The MDE arithmetic (0.5 needs ~25yr daily N*=1, ~45yr N*=3) is plausible but not verified in-file. So the correct fold is: the gate-power objection **flips from "confirmation-limited, don't bother" to "plausibly confirmation-capable, so run the cheap test"** — not "the gate definitely clears." I'll calibrate accordingly.

Net effect on the recommendation: the integrated verdict must split. The **short-dependent / microcap book stays DON'T-BUILD (earned)**. The **long-only liquidity-filtered diversified ensemble moves from "DON'T-BUILD with a fallback we decline" to "CONDITIONAL — run the cheap pre-registered confirmatory backtest"**, because the reason for declining it (the transferred wall) was refuted. That is the honest outcome: the skeptics *weakened the case for the blanket DON'T-BUILD* and *strengthened the case for a bounded build/test on the long-only book*. I'll say that plainly per the instructions.

Now I'll write the final memo.

# MEMO (FINAL) — Go/No-Go: US-Equities Cross-Sectional Factor Strategy (Solo/Retail)

**Date:** 2026-06-15 · **Decision owner:** Charlie · **Frame under evaluation:** retail-scale, single-account US-equities cross-sectional factor book · **Standing context:** the BTC frame is under a confirmation-power FREEZE; this is the registered "structurally-different frame" candidate, NOT an authorization. · **Status:** finalized after two adversarial verification legs (source-check PASS-with-minor-notes; methodology CHALLENGE-SUSTAINED-IN-PART). The methodology leg materially revised the headline — see §Verification notes.

**Headline (revised post-verification):** **SPLIT verdict.**
- **DON'T-BUILD** the **short-leg-dependent / microcap-illiquid cross-sectional book** — earned, high-confidence (the edge lives behind exactly the two frictions a retail account cannot cross).
- **CONDITIONAL-BUILD-TEST** the **long-only, liquidity-filtered, diversification-first ensemble** — the draft's blanket DON'T-BUILD of *this* construction was **rationalized, not earned**. Its decisive justification (an imported "confirmation-power wall") was refuted by the project's own artifacts. The correct disposition is a **cheap, pre-registered, refutation-powered confirmatory backtest**, not a paper KILL.

This is an honest downgrade of the draft's certainty: the skeptics did **not** rescue a deployable edge, but they **did** dismantle the reasoning that justified refusing to even test the long-only residual. I say so plainly below.

---

## 1. THREAD 1 — Edge survival NET of cost/crowding/decay

**Finding: the surviving cross-sectional equity edge is REAL but located precisely behind the two frictions a retail account cannot cross.** This is the strongest-evidenced thread; every load-bearing number traces to a cited primary source (all marked `high`), and the source-verification leg confirmed each figure.

- **Net-of-cost level.** Chen-Velikov (JFQA 2023, 204 anomalies): average anomaly nets **~4 bps/mo**, strongest **~10 bps**, combinations **~20 bps** — before price impact. Gross waterfall **68 → 44 (costs) → 9 (post-pub) → 4 (post-2005)** bps.
- **Decay.** McLean-Pontiff (JF 2016, 97 predictors): **−26% out-of-sample, −58% post-publication**, ~32% of the decline from crowding. A solo researcher works from the *published* (most-decayed) set by construction. **(See Verification notes: the prose must not double-count this against the Chen-Velikov "9 bps post-pub" figure, which already embeds publication decay.)**
- **Edge location = un-harvestability.** Hou-Xue-Zhang: **64% of 447 anomalies go insignificant** once microcaps are down-weighted (85% at t>3); microcap factor spreads are **2–4×** large-cap (value 28.2% vs 12.5%). A liquidity floor strips out exactly the high-spread names ($10M trade: ~5 bps liquid vs ~220 bps illiquid).
- **Short-side trap.** Muravyev-Pearson-Pollet (JF 2025, 162 anomalies): L-S **+0.14%/mo gross → −0.01%/mo net of borrow**; profit is "due to the short leg." Drechsler-Drechsler: anomalies **effectively disappear within the 80% of cheap-to-borrow stocks.** S3: ~80% of names are NOT general collateral. Retail short alpha nets to ~flat.
- **The reachable residual is the weak half.** Long-only, liquidity-filtered (Blitz et al.: long legs subsume short legs) sits in an honest net-IR band that is **below the deployable ~1.0** but **not zero**.

**Calibrated net-IR prior (corrected to the cited band):** retail-reachable (long-only, liquidity-filtered, post-decay, post-cost, pre-impact) book at **net IR ≈ 0.4–0.7, central ~0.5**. *(The draft's 0.3 floor extended below the evidence; aligned to the JSON's cited 0.4–0.7 per the source-check note.)* The short-inclusive "textbook" book is **net IR ≈ 0** at retail.

**What this thread does and does NOT establish.** It establishes — high-confidence — that (i) the short-dependent book nets to ~0 (a valid KILL), and (ii) the reachable long-only residual is *modest* (~0.5), not large. It does **NOT** by itself establish that ~0.5 is "undeployable" — that conclusion depends entirely on where the deployable bar is set, which §4 now treats as an open, frame-specific question rather than an inherited constant. Confidence: **high** on the facts; the *deployability verdict* is deferred to §4.

---

## 2. THREAD 2 — Gate design: robust-all-weather vs regime-conditional

**Recommendation (unchanged, statistically sound): robust, always-on, equal-risk factor ENSEMBLE (diversification-first). Do NOT build a free-running regime classifier.** The methodology leg explicitly concurs with this thread's qualitative conclusion.

- **Shrinkage is the correct middle** between complete-pooling (biased all-regime gate) and no-pooling (overfit per-regime gate). Empirical-Bayes base-rate evidence (Chinco-Neuhierl-Weber, JFE 2021) implies the **correct shrinkage intensity is HIGH** — close to unconditional. Asness/AQR: "sin a little."
- **Shrinkage prices conditioning; it does not create edge.** Honest factor-timing studies land **~0.1 Sharpe** gross in-sample (valuation-spread timing 0.49 vs 0.40 unconditional). The "pro-regime" jump-model showcase reports only **IR ~0.4–0.5 with NO transaction costs, OOS unspecified.**
- **Multiplicity makes it strictly worse.** Benjamini-Bogomolov: naive inference after data-selected regimes drives conditional error toward ~1.0; each regime split multiplies the DSR trial count. Regime conditioning is a multiple-testing **amplifier**, not a filter.
- **Timing vs diversification:** a **static, equal/risk-weighted diversified multi-factor portfolio captures ~90% of achievable premium** with far lower turnover and a far smaller overfitting surface (Asness et al.; Ilmanen-Israel-Moskowitz). "Timing the Factor Zoo" (300+ factors, 1926–2020): realistic costs make vol-managed timing unprofitable for every factor **except the market** — and vol-management is the *lowest*-turnover conditioning, so HMM-style timing is strictly worse.

**Verdict for this project:** use shrinkage as a **KILL-discipline guard**; allow **at most ONE pre-registered, economically-motivated, cost-aware conditioning variable** (factor valuation spread or own-volatility), **counted explicitly in the DSR trial count** — never a free-running regime/HMM classifier.

**DSR-N correction (methodology leg, sustained).** Counting only the single conditioner **under-counts multiplicity.** The harder, implicit search surface is the researcher's **pre-data degrees of freedom: which factors enter the ensemble, and which liquidity floor is chosen.** The pre-registered DSR trial count **must reflect the full surface (factor-selection + liquidity-floor + conditioner)**, not just the lone conditioner — otherwise the recommended gate would itself manufacture the false positive it warns against.

**Critical scope clarification (methodology leg, sustained).** This thread's anti-timing argument bears on **regime-conditional** constructions. It does **NOT** load-bear against a **static long-only diversified** book, which needs no regime classifier. The draft's integrated chain improperly used this thread to argue against the long-only book; that is corrected in §4.

**Confidence flags:** affirmative-recommendation and multiplicity claims `high`. Specific magnitudes weaker and flagged: ~0.1 Sharpe-delta and 15–32% shrinkage-lift figures `medium`; the regime-detection-fails-OOS Sharpe numbers (−1.65 over 2023–24, −3.52 in 2023) the researcher itself flagged as "indicative, not a fetched table" — directional only, **not load-bearing.**

---

## 3. THREAD 3 — On-chain BTC data: KEEP or DROP

**DROP near-term; KEEP only as a thin, deferred option — and note it is largely ORTHOGONAL to this equities decision.** (On-chain is a BTC-frame input; its relevance here is whether it could rescue the *frozen* BTC frame, not the equities build.) Untouched by the methodology leg; source-check confirmed all facts.

- **The popular series are mutable.** CryptoQuant flow API **explicitly disclaims PiT accuracy** (weekly retroactive revisions, Tue 00:00 UTC) → look-ahead, inflated IR. Glassnode standard + entity-adjusted metrics are **silently recomputed historically**; the vendor documents a revised-data "illusion of profitability that reverses on PiT data."
- **True PiT is gated and shallow.** Only Glassnode Professional (**~$999/mo**) is append-only, with **vintages only from 2024** (platform-wide July 2025) → **2020–2023 PiT backtest impossible.** Cheaper tiers ($0–49) and CryptoQuant ($109–799) disable/withhold PiT. Coin Metrics Community disables the PiT parameter.
- **Even clean PiT carries 3–7% cross-vendor disagreement**, a structural Coinbase blind spot (non-reusing addresses), and noise at large moves (internal-transfer contamination).
- **Relevance is decaying:** ETFs moved ~1.28M BTC (~6.5% of supply) off-chain mid-2025; inflows are increasingly rebalancing.

**Why DROP:** fails on consistency (mutable), cost (~$999/mo for the only defensible source), access (retail tiers lack PiT), and depth (no PiT pre-2024). Does **not** establish a deployable edge; weakly supports caution. KEEP as a deferred option **only if** the BTC frame ever un-freezes AND a PiT-immutable feed is budgeted. Confidence: **high** on PiT/cost facts; `medium` only on the least-transparent vendors (Santiment, Nansen), which we recommend against anyway.

---

## 4. INTEGRATED RECOMMENDATION — Decision (a) [REVISED]

The draft recommended a blanket **DON'T-BUILD** on a chain it declared "over-determined" (each link "independently sufficient"). **The methodology leg refuted that framing,** and I have folded the correction. The honest integrated picture:

**Reasoning chain, re-graded:**

1. **Edge survival — partially load-bearing, correctly.** Short-dependent book nets ~0 → **valid KILL of that construction.** Long-only residual nets ~0.4–0.7 (central ~0.5) → *modest*, but its deploy-ability turns on the bar (link 4). (Thread 1, `high`.) **SUSTAINED for the short book; INSUFFICIENT alone to kill the long book.**
2. **"Gate cannot rescue it" — STRAWMAN against the long book.** This attacked regime-conditional timing, which the memo *itself rejects.* A static diversification-first book needs no regime classifier, so this link does not load-bear against it. **REMOVED from the long-book chain.**
3. **"Confirmation-power wall transfers and is WORSE" — REFUTED (the draft's declared load-bearing link).** The BTC wall was caused by a **governance-specific** constraint: a forced ~105-day OOS under the **immutable** 2024-val/2025-test splits in `config/environments.yaml`. The project's own `EVAL_GATE_POWER_STUDY.md` states the one BUILD-viable arm (`daily_3yr·N*=1`, MDE 1.44) is **governance-blocked, not physically impossible.** **US equities have no immutable touch-once lock and offer decades of daily history as genuine OOS.** The binding constraint that produced the BTC wall **does not exist in the equities frame.** The draft's claim that the wall "transfers, worse" **inverts the causal structure.** **REMOVED / REVERSED.**
4. **Deployable bar — MIS-SPECIFIED in the draft.** The ~1.0 IR bar is a **single-bet hurdle imported from BTC's single-asset Sharpe frame** and never justified for a *diversified, low-turnover, capacity-light retail equity book*. At a properly-set retail bar (~0.5–0.6, vs a passive alternative), the central ~0.5 estimate is **at the line, not clearly below it.** **OPEN — must be pre-registered on the equities frame's own economics before any verdict.**

**What this does to the verdict — split and honest:**

- **Short-leg-dependent / microcap-illiquid cross-sectional book → DON'T-BUILD (earned, high-confidence).** Nets to ~0 at retail; the edge is structurally un-harvestable (microcap illiquidity + hard-to-borrow shorts; a liquidity floor removes exactly the high-spread names). No surviving link supports a deployable target here. This KILL is *earned*, not rationalized.

- **Long-only, liquidity-filtered, diversification-first ensemble → CONDITIONAL: run a cheap, pre-registered, refutation-powered confirmatory backtest.** The draft's refusal to test it rested on links #2 (strawman) and #3 (refuted). With those removed, only a *modest-edge / unset-bar* picture remains — and the project's own methodology (§40.1, "refutation-powered ≠ confirmation-powered") cuts the **other** way for equities: a 20+yr static long-only backtest is **cheap and refutation-powered** (if it nets ≤0 OOS, that is a clean earned negative at near-zero cost; if borderline-positive, it surfaces a candidate). There is **no scarce touch-once equity holdout to protect**, so the BTC option-value/budget-preservation argument **does not transport.** This is precisely the memo's own "untested-not-exhausted" fallback — which the draft wrongly declined.

**Decision label (revised):** **DON'T-BUILD the short-dependent book (earned); CONDITIONAL-RUN-CHEAP-TEST on the long-only diversified book (Charlie-binding-read pending).** This is **not** BUILD-REGISTER for a deployable target — no link establishes a *deployable* edge — but it is **also not** the blanket paper DON'T-BUILD the draft proposed. The warranted next action is a bounded confirmatory test, not a deployment.

**Pre-registration requirements before that test (so the gate we recommend is honest):**
- Pre-register the **factor set, liquidity floor, and the single cost-aware conditioner** *before* touching OOS; set **DSR N over the full search surface** (factor-selection + floor + conditioner), per §2.
- Pre-register the **deployable bar on the equities frame's own economics** (net-of-retail-cost Sharpe + capacity, vs a passive benchmark), **not** BTC's imported ~1.0.
- Compute the **equities-specific MDE at the actually-available T** (decades of daily history) before asserting any power constraint binds. *Caveat (not over-claiming): the skeptic's arithmetic (~25yr daily for 0.5 at N\*=1, ~45yr at N\*=3) is plausible but unverified in-file, and CRSP/Compustat depth carries survivorship/PiT caveats and is a gross-spread series, not a net-of-retail-cost one. The claim folded here is the weaker, correct one — the power objection plausibly **dissolves**, not that the gate **certainly clears**.*

**Precisely scoped, non-foreclosing (per project discipline):**
- NOT "no equity edge exists" — the academic edge is real and `high`-confidence; the short-dependent slice is **un-harvestable at retail**, a stronger and different claim than "absent."
- **Foreclosed for deployment:** the short-leg-dependent cross-sectional book (un-harvestable); free-running HMM/regime classifiers (DoF trap); any on-chain-dependent backtest on mutable feeds (look-ahead).
- **Untested-not-exhausted, now ELEVATED to a warranted cheap test (not merely parked):** the static long-only liquidity-filtered ensemble; the single pre-registered conditioner; non-US / less-crowded universes.
- Decay must be counted **once** (the ~0.5 prior already applies post-publication decay; do not re-deduct M-P on top of Chen-Velikov's post-pub figure). Retail's structural access to **low-turnover, slowest-decaying factors** (value/quality/low-vol) is a mitigant the draft under-weighted.

**Confidence summary:**
- Thread 1 facts **high**; short-book KILL **high**.
- Thread 2 qualitative conclusion **high**; supporting magnitudes **medium** (flagged, non-load-bearing); DSR-N correction **high**-confidence and material.
- Thread 3 **high** on PiT/cost facts.
- Long-book disposition: **CONDITIONAL, medium-high** that a cheap confirmatory test is the correct next step; **low** that it will clear a properly-set bar (central prior ~0.5 is *at*, not above, a plausible retail bar). The blanket DON'T-BUILD is **downgraded** — the skeptics weakened it.

**Single sharpest line (revised):** the short-leg-dependent cross-sectional edge is real but lives behind microcap illiquidity and hard-to-borrow shorts — frictions a retail account cannot cross — so **that** book is a DON'T-BUILD; but the long-only diversified residual was killed in the draft on an **imported BTC power-wall that does not exist in equities**, so the honest action there is a **cheap pre-registered confirmatory backtest**, not a paper KILL.

---

## Verification notes

Two adversarial legs ran against the draft. Summary of what each caught and how it was resolved.

### Leg 1 — Source-verification (verdict: PASS-WITH-MINOR-NOTES)
Found **no critical or high-severity defects.** Every load-bearing number traces correctly to a cited source (Chen-Velikov, McLean-Pontiff, Hou-Xue-Zhang, Muravyev-Pearson-Pollet, Drechsler-Drechsler, S3, the timing/diversification studies, and all on-chain facts). Confidence tiers were faithfully carried; no hallucinated citations were introduced by the memo. Two LOW notes, both **resolved**:
1. **Net-IR lower bound.** The draft's "0.3–0.7" extended below the JSON's cited "0.4–0.7" band. **Resolution:** aligned to **0.4–0.7, central ~0.5** throughout (§1). Non-load-bearing (the conclusion only needs the relation to the bar, now treated as open).
2. **Cross-frame "~20%/~5%" figure provenance.** It comes from the project's **sealed record** (CLAUDE.md / `POST_PATHD_FREEZE_NOTE.md`), not the research JSON. **Resolution:** the figure is no longer used as a *transferable* premise (see Leg 2); where BTC power facts appear they are explicitly attributed to the project artifacts (`EVAL_GATE_POWER_STUDY.md`, `config/environments.yaml`).

### Leg 2 — Adversarial methodology skeptic (verdict: CHALLENGE-SUSTAINED-IN-PART)
This leg **materially changed the memo.** It mounted the strongest case that the blanket DON'T-BUILD was wrong, grounded in the project's own power-study artifacts. What it caught, and disposition:

- **CRITICAL — the "confirmation-power wall transfers, worse" link is causally inverted (SUSTAINED).** The BTC wall came from a **governance-specific** forced ~105-day OOS under immutable splits; the one BUILD-viable arm was **governance-blocked, not impossible.** Equities have no such lock and decades of daily OOS. **Resolution:** the draft's declared load-bearing link (#3) is **removed and reversed** in §4; the cross-frame "wall" no longer justifies refusing the long-only test.
- **HIGH — imported BTC cross-sectional IR ceiling (0.25/1.39) is a no-panel placeholder (SUSTAINED).** It was a *ceiling* built from assumed IC/ρ because no BTC multi-asset panel exists; equities *have* a real panel, so the quantity must be **measured**, not imported. **Resolution:** the BTC ceiling is **dropped** from the equities reasoning; cross-sectional IR is flagged as an empirical quantity to estimate from CRSP/Compustat.
- **HIGH — KILL not honestly held; chain falsely "over-determined" (SUSTAINED).** After removing the inverted link and the regime-timing strawman (#2), only link #1 load-bears against the long book — and it alone does not kill it. **Resolution:** §4 re-graded each link explicitly; the verdict is **split** rather than a blanket KILL.
- **HIGH — deployable ~1.0 bar mis-specified (SUSTAINED).** Imported from BTC's single-asset Sharpe frame; never justified for a diversified retail book. **Resolution:** the bar is reopened (§4) and must be **pre-registered on the equities frame's own economics** before any verdict; at ~0.5–0.6 the central estimate is *at* the line.
- **MEDIUM — decay double-counting in prose (SUSTAINED, narrow).** Chen-Velikov's post-pub 9 bps already embeds publication decay; citing McLean-Pontiff −58% as a *separate* strike inflates the rhetorical case. **Resolution:** §1 and §4 now state decay is counted **once**; the under-weighted low-turnover-retail mitigant is noted.
- **MEDIUM — confirmation-power asymmetry argues FOR a cheap test (SUSTAINED).** Refutation is cheap even when confirmation is hard; with no scarce equity holdout to protect, the budget-preservation rationale does not transport. **Resolution:** §4 adopts the **cheap refutation-powered backtest** as the warranted action.
- **LOW — DSR-N must include the implicit factor-selection + floor search surface (SUSTAINED).** **Resolution:** folded into §2 as a pre-registration requirement.

**Where I did NOT fully concede (calibration, not capitulation):** the skeptic asserts ≥25yr daily history *confirms* a 0.5 edge at 80% power and that CRSP/Compustat supplies it. That is directionally right but rests on in-file-unverified MDE arithmetic and glosses survivorship/PiT caveats and the gross-vs-net-of-retail-cost distinction. I folded the **weaker, defensible** version: the power objection **plausibly dissolves** for equities, which **warrants the cheap test** — not that the gate **certainly clears.** The skeptic also explicitly **conceded** Threads 1 (short-side facts), 2 (anti-regime-timing), and 3 stand, and that the **short-dependent book's KILL is earned.**

**Net effect on the case for a build (stated plainly, per the brief):** the skeptics did **not** produce a deployable edge, and they **strengthened** the KILL of the short-dependent book. But they **weakened** the draft's case for a blanket DON'T-BUILD: the long-only diversified book was killed in the draft on a refuted gate-power transfer and an unjustified imported bar. The honest outcome is **less certainty, not more** — a split verdict that *kills the short book* and *converts the long book from "declined fallback" to "warranted cheap confirmatory test."*

---

## Final recommendations (calibrated)

**(a) Build-register decision.**
**DON'T-BUILD the short-leg-dependent / microcap cross-sectional book** — *earned, **high** confidence.* **For the long-only, liquidity-filtered, diversification-first ensemble: do NOT register a deployable build, but DO authorize (via a future Charlie register) a single cheap, pre-registered, refutation-powered confirmatory backtest** — *recommended action **medium-high** confidence; that it clears a properly-set bar **low** confidence (central prior ~0.5 sits at, not above, a plausible retail bar).* This is a deliberate downgrade of the draft's blanket DON'T-BUILD: the methodology leg showed that refusal rested on a refuted premise.

**(b) Gate design.**
**Robust, always-on, equal-risk diversified ensemble; shrink hard (HIGH intensity); at most ONE pre-registered, economically-motivated, cost-aware conditioner; NO free-running HMM/regime classifier.** Critically, **set DSR N over the full pre-registered search surface (factor-selection + liquidity-floor + conditioner), not just the conditioner.** — *high confidence; this is the most robust part of the analysis and survived the challenge intact.*

**(c) On-chain BTC data.**
**DROP near-term.** Fails on mutability (look-ahead), cost (~$999/mo for the only PiT-defensible source), retail access (cheaper tiers lack PiT), and depth (no PiT pre-2024). **KEEP only as a thin deferred option**, contingent on the BTC frame un-freezing AND a PiT-immutable feed being budgeted. Orthogonal to the equities decision. — *high confidence on the PiT/cost facts; medium only on the least-transparent vendors, which we recommend against regardless.*