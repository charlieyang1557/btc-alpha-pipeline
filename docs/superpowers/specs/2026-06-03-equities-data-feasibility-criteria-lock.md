# Equities Cross-Sectional Pivot — Data-Feasibility Criteria LOCK

**Status:** LOCKED (pre-registration anchor)
**Charlie-registered:** 2026-06-03 UTC ("确认上面的门槛（3 way convergence）" + "第二道经济边际关 … 要" + "register 启动 research - go")
**Branch:** `equities-data-feasibility-scoping` (off `main @ 05323e9e`)
**Relationship to the post-Path-D freeze:** This is the FIRST scoping step of the equities cross-sectional pivot — a freeze "deferred-open / structurally-different frame." Per anti-pre-emption, this register authorizes **only** (a) locking these criteria and (b) a read-only data-availability research cycle. It does **NOT** un-freeze the BTC frame and does **NOT** authorize any build, data purchase, WRDS-account usage for research, or spend. The pivot remains unauthorized; even a double-PASS (Gate 1 + Gate 2) only earns a *future* build-register at its own boundary.

---

## 1. Purpose & the core discipline

Charlie's framing (2026-06-02/03): *"没有高质量的干净数据，所有的 model 和结论都是自欺欺人的 … 如果我们连好的 data 都没有，我们其实可以直接否定掉。"*

Data is the #1 silent-failure risk for an equities cross-sectional backtest (survivorship / point-in-time leakage produce fake alpha that passes every test that isn't built to catch them). So data feasibility is run **first**, as the cheapest **binary, external, un-massageable** kill-gate. These criteria are **locked before researching what is available**, so a mediocre dataset cannot be rationalized into "good enough" after the fact.

Provenance: criteria are the **3-way convergence** of the main thread + a cross-model (Codex/GPT) leg + the `quant-research-advisor` (Claude) leg (2-leg review dispatched 2026-06-03). Where the legs diverged (data-license scope), the adjudication is recorded inline.

---

## 2. THE HEADLINE: a clean-data PASS is gate 1 of 2, not "pivot viable"

Both review legs converged on this and it is the most important framing:

> The data-feasibility gate de-risks the **silent** failure ("fake alpha from broken data"). It is **structurally silent** on the deeper wall — the **same alpha-origination wall that froze the BTC frame**, now in equity clothes. Standard cross-sectional factors (momentum / value / quality / low-vol) are the **most replicated, most crowded, most decayed** signals in existence *precisely because* CRSP made them reproducible 30 years ago. Clean CRSP data buys the statistical power to faithfully **confirm an edge that may already have decayed to ~zero net of cost.** And the residual un-crowded edge tends to live in the small-cap / illiquid / hard-to-borrow tail — exactly where the honest liquidity floor (H6) and short-borrow reality (F2) eat it.

Therefore Gate 1 (data) is logged as **necessary-not-sufficient**, and **Gate 2 (economic edge) is pre-registered now** (Section 4) as the anti-rationalization companion. **A clean-data PASS must NOT be read as a pivot-viable PASS.**

---

## 3. GATE 1 — Locked data-feasibility criteria

PASS of Gate 1 = **all HARD KILL criteria met** at acceptable research-phase cost. SOFT/FAMILY criteria only narrow which factor families are allowed; they do not kill the pivot. FORWARD constraints are recorded, not gated. VERIFICATION gates are procedures that gate the *build*, not the data purchase.

### HARD KILL — fail any → reject the equities pivot now
- **H1. Survivorship-free tradable universe** — dead/delisted names present *in the cross-section* across the full history (not just survivors in today's file).
- **H2. Delisting returns present + correctly signed** — the terminal return *through* delisting (bankruptcy → large negative; merger → premium). Separate from H1: H1 can pass while H2 silently fails (series truncated before the delisting window). *Note: even CRSP has documented missing-delisting-return bias (Shumway 1997) — verify the correction is applied.*
- **H3. PIT-reconstructable tradable universe** with add/drop history; the membership source *itself* survivorship-clean. Reframed away from licensed index-constituent membership toward "all common stocks above a liquidity floor, PIT-reconstructed" — avoids importing both a license problem and a survivorship problem.
- **H4. Total-return correctness** — dividends reinvested on correct ex-dates + **spinoff** handling. (Narrowed from the original "corporate-action-correct": split / ordinary-dividend *adjustment-factor perfection* is **demoted to a non-criterion** for return-ranking strategies — adjustment factors cancel in return ratios. Dividends, delisting returns, and spinoffs do NOT cancel and stay hard.)
- **H5. Sufficient history AND breadth** — ≥ ~10–15 yrs daily **and** ≥ several hundred simultaneously-tradable names per rebalance *across the full history*. Breadth is the cross-sectional analog of T; too few names recreates the confirmation-power wall in the cross-section. (Year/Sharpe figures are floors, not exact targets — re-derive the IR math at design.)
- **H6. Liquidity/tradability floor reconstructable PIT** — price + ADV/dollar-volume filters so phantom-microcap alpha is excludable. Data-*usability*, not data-existence.
- **H7. PIT sector classification for neutralization** — GICS-equiv., PIT-correct (reclassifications are themselves PIT events). Required to build a market-neutral book *at all*. Beta/size are computable from prices → not separate kills.
- **H8. Identifier-mapping stability** — CONDITIONAL: hard kill **only if the architecture fuses sources** (stable time-aware ID + documented linking table, e.g. CRSP-Compustat CCM). Moot if a single source covers prices+delisting+universe.
- **H9. Retail-affordable for the RESEARCH phase** — within a pre-set ceiling. The one legitimately-TBD number: set after the research prices the surface (per Charlie: research requirements + costs first, then decide budget). Provisional anchor: reject if research-phase access *requires* an institutional (non-student) subscription.

### SOFT / FAMILY gates — fail → narrow factor families, pivot survives
- **S1. PIT fundamentals, filing-date lag** — fail kills fundamental-*timing* families; price/return families proceed.
- **S2. As-first-reported (vintage) fundamentals** — fail kills value/quality/accruals families; price families proceed. (Different axis from S1: even with the right filing date, using the later *restated* value leaks the future.)
- **S3. Reconciled trading-day calendar/holiday source** — low severity; a pipeline property.

**Charlie scope decision (2026-06-03):** value/quality extension — *[to confirm]*. If "price-momentum MVP first," S1/S2 are not in scope for the MVP gate.

### FORWARD constraints — record now, do NOT gate the research
- **F1. License scope** — academic CRSP/WRDS is almost certainly **research/education-only, not commercial/live** `[UNVERIFIED — verify with WRDS terms]`. **Adjudicated divergence:** Codex wanted separate cost-caps inside the kill-gate; the advisor wanted it pulled out. **Resolved (advisor):** it does not make the *research* infeasible, so it must not reject a research-viable pivot — recorded as a forward/deployment constraint. *Live deployment* would require commercial re-sourcing (a separate future cost gate before any capital).
- **F2. Short-side borrow realism** — borrow availability/cost is institutional/out-of-retail-scope; realized short returns will be worse than backtest by an unknown haircut. Economic, not data.

### VERIFICATION gates — procedures that gate the BUILD, not the data purchase
- **V0. Vendor methodology documented** — delisting-return / adjustment / universe methodology published & checkable. Brochure claims of "PIT" / "survivorship-free" are NOT verification.
- **V1. Known-answer reproduction** — rebuild 12-1 momentum (needs only prices + delisting + universe): **right sign, right order of magnitude, crash in the right decade (2009)**. Do NOT demand the exact published Sharpe (an honest liquidity filter should make it weaker; chasing the exact number tempts tuning-to-leak).
- **V2. Leakage tripwire** — build a *deliberately* future-peeking variant (rank on *next* period's return); confirm it lights up (Sharpe ≫ 3) AND the correct pipeline does not. A pipeline that can't distinguish leaked from clean is silently broken.
- **V3. Survivorship A/B** — run the factor on the full universe vs survivors-only; they MUST diverge materially (survivor-only better, esp. shorts + crisis decades). Identical → "survivorship-free" data isn't actually feeding dead names into the cross-section.

---

## 4. GATE 2 — Economic-edge gate (PRE-REGISTERED per Charlie 2026-06-03; execution is a FUTURE register)

Pre-committed now as the anti-rationalization companion to Gate 1. **Endorsed-and-pre-registered ≠ authorized to execute** — its run is a separate future Charlie register.

**Question:** After building the clean (Gate-1-PASS) pipeline, does a **net-of-realistic-cost, post-publication-era (e.g. post-2010), liquidity-filtered** standard cross-sectional factor (or small pre-registered composite) retain a **deployable** information ratio — or does the only surviving edge live in un-investable tails?

**Pre-committed structure (precise threshold + factor set ratified at Gate-2 execution register):**
- Net of: realistic transaction costs + spread + (where modellable) impact, at retail size; plus an explicit short-side borrow haircut (F2).
- Window: post-publication era (decayed regime), NOT the full in-sample history that inflates published numbers.
- Universe: liquidity-filtered (H6), so the measured edge is *investable*.
- **Provisional kill line:** if net IR sits **below the deployable band (~1.0)** — or if the only edge above it requires names excluded by H6/F2 — then **DON'T-BUILD**. (This is the *expected* outcome per the 2026-06-02 analysis: net-retail IR after crowding/decay was estimated ~0.4–0.7. Pre-committing the kill line makes a negative a clean result, not a failure.)

---

## 5. Pre-committed outcomes (anti-hindsight)

- **Gate 1 FAIL** (any HARD KILL unmet at acceptable cost) → **clean KILL of the equities pivot.** No build, no further gates.
- **Gate 1 PASS** → proceed to a *future register* for Gate 2 (economic edge). A Gate-1 PASS is explicitly **gate 1 of 2**, NOT pivot-viable.
- **Gate 2 FAIL** → **DON'T-BUILD** (edge real-but-dead / un-investable). Expected outcome; pre-committed so it is not rationalized away.
- **Gate 2 PASS** → a *future register* for the build (data pipeline + cross-sectional engine + market-neutral execution), at its own boundary.
- **Options:** OUT of scope of this entire register. "Cross-sectional ranking on options" is a distinct, larger, tail-risk-heavy program — a separate future register only if equities cross-sectional earns it.

---

## 6. The research that now runs (read-only, Charlie-registered 2026-06-03)

Determines whether an accessible source (or fusion) satisfies the Gate-1 criteria, primarily:
- **Primary path:** UIUC WRDS → CRSP + Compustat + CCM link + a PIT GICS/sector source. (WRDS confirmed available at UIUC; Charlie's account **pending approval**.) Map CRSP/Compustat against H1–H8 + S1/S2.
- **Fallback path:** retail vendors (Sharadar, Norgate, others) mapped against the same criteria + cost — for contingency if WRDS access is denied/limited, and for the eventual commercial-license (live) need (F1).
- **Fusion necessity** (H8) + identifier-mapping (CCM) reality.
- **What Charlie must confirm directly** once his WRDS account is approved: which modules his access includes (CRSP, Compustat, CCM, IBES/GICS), and the license terms (F1).

Output: a per-criterion PASS / KILL / UNKNOWN matrix (primary + fallback) → a Gate-1 PASS / KILL / CONDITIONAL recommendation → 2-leg adversarial verification of the load-bearing vendor/license facts before Charlie acts. **The research authorizes nothing; the Gate-1 verdict is a future Charlie register.**

---

## 7. Governance summary

- This document **locks evaluation criteria + pre-registers Gate 2 + authorizes a read-only research cycle.** Nothing else.
- The equities pivot itself is **NOT authorized**; the BTC frame's strategic freeze stands.
- Reviewer / 2-leg convergence is **advisory only** and authorizes nothing.
- Anti-pre-emption: do not let the "structure's all here" engineering intuition skip a register boundary; the cost premise is itself something the research must falsify. A scoping/research register never bundles the build that might follow.
