# Next-Program Research Direction — High-Power Go/No-Go on Retail Cross-Sectional Alpha

**Status:** DIRECTION (brainstorming output, Charlie-approved 2026-06-15). This document **fixes the research direction / altitude** for the next program. It **authorizes nothing operational** — no workflow fire, no build, no data purchase, no spend. It does **not** un-freeze the BTC frame.
**Date:** 2026-06-15 UTC
**Branch:** `equities-data-feasibility-scoping` (off `main @ 05323e9e`; continuous with the equities Gate-1 work that lives here)
**Charlie-registered:** 2026-06-15 — brainstorming session: chose **Altitude B** ("买个确定答案,KILL 也算赢"), chose **(i)** "let evidence recommend the gate," approved folding the on-chain data-feasibility side-check in, and approved writing + committing this spec.
**Relationship to the post-Path-D freeze:** This is a freeze **"deferred-open / structurally-different frame."** Per anti-pre-emption, approving this direction does **not** authorize the deep-research workflow or any build — each is a separate future Charlie register. The BTC single-asset frame's strategic freeze stands ([`docs/phase5/POST_PATHD_FREEZE_NOTE.md`](../../phase5/POST_PATHD_FREEZE_NOTE.md)).

---

## 1. Where we are (the motivation)

The BTC single-asset **directional long/flat** frame is frozen under **two** earned binding constraints:
1. **Alpha-source** — OHLCV (Path B), funding (A), basis (C), open-interest (D) recombination each produced an earned-negative; the directional recombination path adds no rescue.
2. **Confirmation-power** — the forward_2026 gate is *refutation-powered, not confirmation-powered*: its 80%-power MDE (~4.63 N\*=1 / ~6.22 N\*=3 ann Sharpe) sits 3–4× above the deployable ~1–1.5 band; a Monte-Carlo measured a real ~1.5-Sharpe edge clearing the live gate only ~20% (N\*=1) / ~5% (N\*=3) of the time.

Constraint #2 is the structural lever this direction targets: **breadth × history**. A single instrument over a ~105-day hourly OOS is structurally under-powered to confirm a modest edge. A genuine cross-section of hundreds–thousands of names over decades of daily history is the cheapest place to obtain a **high-power, definitive** answer (by the fundamental law, IR ≈ IC·√breadth; breadth=1 was a root cause).

**Closed in this session (direction-level, not a formal seal):** the remaining single-asset BTC moves —
- **short legs** and **continuous sizing** are *not data problems* (existing data; bottleneck is a borrow/funding cost model entangled with the already-refuted Path A axis, and added DOF) → **out of scope**;
- **on-chain** *is* a data-quality problem → retained only as a cheap data-feasibility side-check (Thread 3).

---

## 2. The direction (Altitude B)

> **Run a high-power Go/No-Go on the question: does retail-accessible systematic *cross-sectional* alpha still exist, net of realistic cost / crowding / decay? Use US equities as the measuring instrument (max breadth × history), with a principled, regime-aware evaluation gate. A clean KILL / DON'T-BUILD is a valid and valuable outcome.**

- **Altitude B** (go/no-go; buy certainty cheaply). **Altitude A** ("pick the frame and go deep on equities") is a **subset** of B — B's highest-power instrument *is* equities cross-sectional, so A's frame choice falls out automatically; the only difference is mindset (A bets it works; B buys a definitive answer and accepts KILL). **Altitude C** (reconsider the *edge type* — execution/microstructure, event-driven, macro, or non-alpha goals) is **kept on the corner**: not entered now, but explicitly acknowledged as the natural next question *if* B also returns KILL, so a KILL is read as "this well is dry," not "everything failed."
- **crypto-multi (cross-sectional rank) is de-prioritized**, not chosen: theoretically the right structure, but the investable universe (~15–20 liquid names) gives a fundamental-law IR ceiling (~1.4–3.6 **gross**; IC 0.02–0.05, N~15–20 — distinct from the power study's Half-B **net** IR 0.25–1.39, both below the ~4.63 bar) structurally below the project's own confirmation bar before cost; its strongest factor (basis) was single-asset-refuted *as a directional signal* (its cross-sectional-rank use is untested — structurally inexpressible single-asset — but the IR-ceiling argument de-prioritizes crypto-multi regardless); ~4–6-cycle engine build. (Per the post-Path-D feasibility study, DEFER.)
- **Options is out of scope** (per the equities criteria LOCK §5): a larger, tail-risk-heavy program, only if equities cross-sectional earns it.

This direction inherits and continues the equities pivot already at **Gate 1 = CONDITIONAL-PASS** ([`docs/equities_pivot/GATE1_DATA_FEASIBILITY_FINDINGS.md`](../../equities_pivot/GATE1_DATA_FEASIBILITY_FINDINGS.md)) and **Gate 2 pre-registered** ([2026-06-03-equities-data-feasibility-criteria-lock.md](2026-06-03-equities-data-feasibility-criteria-lock.md)).

**Contingency — CONDITIONAL-PASS is not PASS.** The equities instrument rests on a data foundation *not yet confirmed clean on any single path*: per the Gate-1 findings, the whole conditional turns on Charlie confirming either (a) his **pending UIUC WRDS account** is approved AND includes CRSP-with-delisting + Compustat + CCM, OR (b) a clean retail-vendor **H2 delisting-return spot-check** (currently UNKNOWN). If Gate-1 resolves to **KILL** (no clean path), this direction's primary instrument is void and Altitude C / crypto-multi become the live fallbacks. **The deep-research register must not be scoped assuming clean equity data is confirmed** — its threads (§3) are external-evidence / literature surveys that do **not** require the WRDS account (so they are a valid use of the wait), but any *build* does.

---

## 3. Research threads (what the future deep-research workflow must answer)

The deep-research workflow is a **separate future register**; this section pre-scopes *what it should answer*, not a trigger to run it.

### Thread 1 — Edge-survival evidence (the Gate-2 economic question, externally sourced)
Do standard cross-sectional factors (momentum / value / quality / low-vol, or a small pre-registered composite) retain a **deployable net-of-cost IR** in the **post-publication (decayed) era**, on a **liquidity-filtered** universe, after a short-side borrow haircut? Gather fresh, cited external evidence; the honest prior (per the LOCK) is net-retail IR ~0.4–0.7, **below** the deployable ~1.0 band. **This external evidence sharpens the prior and informs decision (a) — whether to open a build register — but does NOT substitute for or pre-empt Gate 2, whose net-IR verdict requires actually running the factor on the clean (WRDS-gated) pipeline.**

### Thread 2 — Gate design (Charlie's (i): let evidence recommend; today's regime conjecture folded in)
**Robust all-weather vs regime-conditional**, and how to keep the gate honest if we admit conditional edges. Survey, **literature-level only**:
- **The principled bias–variance middle = shrinkage / partial pooling (hierarchical / empirical-Bayes).** Estimate each regime's edge **shrunk toward the global mean, with shrinkage strength learned from data** — the James-Stein answer to "neither force all regimes identical (high bias / your 'too strict' complaint) nor let each regime overfit its subsample (high variance / gate too loose)." This is the most apt tool for the *gate* question.
- **Regime-aware multiplicity correction** — selective / post-selection inference (e.g., Benjamini-Bogomolov for hierarchical hypotheses); inflate the Deflated-Sharpe trial count N by the regime-conditioning DOF; purged/embargoed CV (López de Prado). The direct defense against "test more regimes → gate goes too loose."
- **HMM / Kalman surveyed as regime-*definition / tracking* tools only**, NOT as the gate fix. Honest caveats to verify: HMMs on returns mostly recover *volatility* regimes (a simple realized-vol filter is more robust); regime *prediction* OOS ≪ in-sample *filtering*; Kalman tracks smooth drift but "alpha drifting" and "noise being chased" produce near-identical filtered estimates; both add DOF.

**Honest ceiling (pre-committed):** no statistical machinery creates information absent from the data — splitting T into K regimes leaves ~T/K per regime. These methods **price the cost honestly and use data efficiently; they do not escape the confirmation-power wall.** The most likely finding is "the disciplined regime-aware gate still says KILL — but now we *know* it's KILL, not merely gate-rejected."

**Anti-methodology-theater guard:** Thread 2 is a **bounded literature/methodology survey** that informs the gate's *design*. Building an HMM/Kalman/hierarchical-Bayes gate **before any candidate alpha exists** is the "rigor-theater on a dead cohort" trap the project has repeatedly caught (cf. B-iii eval-layer + estimand-deployability, both closed as build-now confirmation-power levers). No build in this thread.

### Thread 3 — On-chain BTC data-feasibility (cheap side-check, folded in)
Is **high-quality, point-in-time-consistent** on-chain flow data (exchange in/out-flows, etc.) obtainable cheaply and cleanly? **Good → retain as a future single-asset option; bad → drop immediately.** This is a data-availability/quality check only (mirrors the equities Gate-1 logic) — **BTC-axis, not equities; it rides along only as a cheap binary data-feasibility check, not an alpha investigation.** If on-chain data passes, the on-chain *alpha* program is a **separate future register** (the freeze classifies on-chain as a structurally-different frame). Short-legs / continuous-sizing are explicitly **excluded** (not data questions).

---

## 4. Success criteria

A defensible, evidence-backed recommendation on:
- **(a)** whether to open a *build* register for an equities cross-sectional research program;
- **(b)** what gate design (robust vs regime-conditional; if conditional, the shrinkage + multiplicity machinery to keep it honest);
- **(c)** on-chain: retain-as-option vs drop.

**A clean "DON'T-BUILD / the well is dry" is a valid success** — it ends or redirects the search honestly (→ Altitude C becomes the live question) rather than leaking effort into a deployment that wouldn't survive.

---

## 5. Pre-committed outcomes (anti-hindsight)

- **Thread 1 most likely:** net-of-cost IR below the deployable band → equities cross-sectional **DON'T-BUILD** is the *expected* result; pre-committing makes a negative a clean finding, not a failure.
- **Thread 2 most likely:** a disciplined regime-aware gate **prices the conditioning cost and still rejects** → confirms constraint #2 rather than rescuing it.
- **Thread 3 most likely:** retail on-chain data fails the PIT/quality bar → drop.
- If Threads 1–2 *do* surface a credibly deployable, honestly-gated edge → that earns a **future build register** at its own boundary, not an automatic build.

None of these outcomes un-freezes BTC or authorizes a build by itself.

---

## 6. Governance / authorization

- This document **fixes a direction only.** It authorizes: (a) writing + committing this spec. Nothing else.
- The **deep-research workflow is a separate future Charlie register** (its threads, breadth, and any spend are scoped then).
- Any **build** (equities data pipeline, cross-sectional engine, market-neutral execution, paper-trading infra) is a separate future register at its own boundary.
- The **BTC strategic freeze stands**; the equities pivot itself remains **unauthorized** beyond the read-only research already registered.
- **Reviewer / 2-leg convergence is advisory only** and authorizes nothing. Only Charlie-register authorizes operational fires.
- **Paper-trading infrastructure** is noted as deferred: it is BTC-execution-shaped and largely non-transferable to a cross-sectional / market-neutral equities frame, so it is **not** built until the deployment frame is chosen.

---

## 7. What runs next (NOT fired by this document)

On a **future Charlie register**: scope the deep-research workflow (Threads 1–3) → run it → synthesize a Go/No-Go recommendation → adversarial 2-leg verification of load-bearing claims → Charlie's binding read. Then, only if warranted, a separate build register.
