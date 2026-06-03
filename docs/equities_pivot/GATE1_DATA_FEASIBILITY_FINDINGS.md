# Equities Pivot — Gate-1 Data-Feasibility Findings (INTERIM)

**Status:** INTERIM — Gate-1 verdict = **CONDITIONAL-PASS** (data is obtainable; pivot NOT killed on data grounds). Resolves to PASS/KILL once Charlie confirms the conditional facts below. NOT a SEAL; no Phase Marker advance.
**Date:** 2026-06-03 UTC
**Branch:** `equities-data-feasibility-scoping`
**Criteria locked by:** [2026-06-03-equities-data-feasibility-criteria-lock.md](../superpowers/specs/2026-06-03-equities-data-feasibility-criteria-lock.md) (committed `74c7d07d` BEFORE this research ran)
**Evidence:** background research workflow `wf_5e0f7d2a-8b7` (6 parallel web-grounded researchers → synthesis → 2 adversarial verifiers; ~794k tokens). Verification legs confirmed load-bearing facts against primary sources and caught 2 calibration errors (folded below).
**Verification placement:** the workflow's internal 2-leg adversarial verification (web/primary-source-grounded) serves as the verification for this *interim* result. The formal external **Codex + advisor 2-leg is reserved for the Gate-1 SEAL** once Charlie resolves the conditional facts (a substantive committed verdict) — running it now on already-primary-source-confirmed facts would be saturation.

---

## Verdict

**CONDITIONAL-PASS.** Clean, survivorship-free, point-in-time US equity data **clearly exists and is obtainable** on at least one path. The data-feasibility kill-gate does **not** fire. The pivot survives Gate 1 — conditional on Charlie confirming that ONE path is clean for him (most likely his pending WRDS account).

**Critical framing (locked):** this is **GATE 1 of 2 — necessary, not sufficient.** A clean-data PASS says only that good data is obtainable. It says nothing about whether a market-neutral cross-sectional equity factor has edge after costs/crowding/decay/borrow — the same alpha-origination + confirmation-power walls that froze the BTC frame apply with equal force and are tested at **Gate 2** (pre-registered).

---

## Per-criterion matrix (primary WRDS/CRSP vs retail fallback)

| | Criterion | WRDS/CRSP+Compustat+CCM | Retail fallback (best single-vendor) |
|---|---|---|---|
| H1 | Survivorship-free universe | **satisfied** (32k+ active+inactive, permanent PERMNO) | partial→ok (Sharadar 16k+, Norgate 25,222 delisted) |
| H2 | Delisting returns signed | **satisfied** (CIZ DelRet + DelRetMissType flag) + construction obligation | **UNKNOWN** — needs spot-check (see below) |
| H3 | PIT universe + add/drop | **satisfied** (full-universe reconstruct or S&P500 tables) | partial→ok (Norgate beats CRSP on PIT Russell) |
| H4 | Total-return correctness | **satisfied** (ret/DlyRet gold standard) | partial (footguns: Sharadar `closeadj` not `close`; Norgate TR not default) |
| H5 | History + breadth | **satisfied** (NYSE 1925, 1000s of names) | satisfied (Sharadar 1998+, Norgate 1990+) |
| H6 | PIT liquidity floor | **satisfied** | satisfied |
| H7 | PIT sector (GICS) | **satisfied** (Compustat co_hgic + WRDS INDCLASS, PIT-correct) | **partial** (retail GICS appears current-only, mild look-ahead) |
| H8 | Identifier stability (if fusing) | **satisfied** (CCM link table, canonical) | not_satisfied → **mitigation: don't fuse; use ONE vendor** |
| H9 | Retail-affordable (research) | **satisfied** (~$0 via UIUC, IF approved+licensed) | satisfied (Norgate ~$630/yr, EODHD ~$1k/yr, Sharadar low-hundreds/mo) |
| S1 | PIT fundamentals filing-lag (soft) | satisfied (Compustat RDQ) | partial (Sharadar `datekey`) |
| S2 | As-first-reported/vintage (soft) | **partial** (needs separate Compustat Snapshot module) | partial (Sharadar AR/MR dimensions — maybe better than WRDS if Snapshot absent) |
| F1 | License scope (forward, record-only) | research-only, NOT commercial/live (confirmed 4 layers) | Non-Pro = personal-use; Pro upgrade for live |
| F2 | Short-borrow realism (forward → Gate 2) | unavailable (institutional Markit/broker domain) | unavailable |

---

## Recommended architecture

- **Primary (if WRDS clears):** CRSP (prices/returns/universe/delisting/liquidity, H1–H6) + Compustat (PIT-GICS H7, fundamentals S1, vintage S2 *if Snapshot licensed*), joined via the **CCM link table** (the ONE case where fusion is clean — the bridge is documented + itself survivorship-clean). Gold standard, ~$0 marginal cost.
- **Fallback (if WRDS stalls/lacks modules):** do **NOT** fuse retail vendors (H8 fails — no permanent ID). Use ONE integrated vendor — **Sharadar** (SEP+SF1+SP500 joined on `permaticker`; native AR/MR vintage for S2; `datekey` for S1) is the strongest single-vendor option; **Norgate** (~$630/yr) is the strongest survivorship-free price+membership backbone (beats CRSP on PIT Russell) but lacks fundamentals + PIT-GICS.
- **Explicit exclusions:** never **Polygon** for cross-sectional (delisted-metadata/dividend traps); never **yfinance/Yahoo** for go/no-go numbers (survivorship-fatal, ~75% of 10-yr-ago names missing — prototyping plumbing only).

---

## Two calibration corrections from adversarial verification (adopted)

1. **CRSP missing-delisting-return magnitude was overstated.** The "~99.8% of performance delistings have a missing return" is Shumway's **1990s** figure, *not* current CRSP. Tobek-Hronec (2018): **~13% of all delistings missing as of 2017** — an order-of-magnitude improvement. The construction obligation (read `DelRetMissType`; impute ~−30% NYSE/AMEX, ~−55% Nasdaq per Shumway-Warther, or reason-coded) **stands**, but the magnitude is far smaller today. (CIZ auto-impute-vs-NaN behavior is unverified — check in actual access.)
2. **Retail "stops at last traded price" is too uniform.** **Norgate** captures terminal economics in the *price path* (bankruptcies trend toward zero; mergers near takeover value) — better than first implied. **EODHD** genuinely stops at the delisting point (worst case). The industry-wide liquidation-value problem is real, so the spot-check remains the right resolution — but Norgate is stronger on H2 than the synthesis first stated.

---

## What Charlie must resolve (the conditional hinge — none web-resolvable)

1. **[BLOCKING / access]** Will the **pending UIUC WRDS account be approved** for a CS (non-business) master's doing *independent* research? Documented happy-path is instructor-set-up class accounts; individual registration is faculty/doctoral. Likely needs a faculty/RA sponsor. Contacts: `bis@library.illinois.edu`; Matias Carrasco Kind (Gies Data Science Research Services).
2. **[DECISIVE / modules]** Does UIUC's license include: (a) **CRSP stock files WITH delisting-event fields** (UIUC FAQ warns "not every section within CRSP is subscribed to"); (b) **Compustat + the CCM link**; (c) ideally **Compustat Snapshot / Point-in-Time** for S2 vintage (independently droppable — Dartmouth ended it 2025, so "WRDS exists" does NOT settle it).
3. **[REGARDLESS of WRDS, if retail in play]** A **3–5 ticker delisting-return spot-check** on a Sharadar free sample / Norgate 3-week trial: at least one bankruptcy that went to ~$0 (Lehman/WaMu) + one cash merger. Confirm terminal return is correctly signed (bankruptcy ~ −100%; merger ~ premium). If a series just stops at a non-zero distressed price → that vendor's short leg is biased.
4. **[F1 forward — log now]** Both research licenses are **research-only**; any live deployment needs a separate commercial data license (and CRSP cannot be carried on departure). A real research→live discontinuity to bank, not a Gate-1 blocker.
5. **[H9 pricing]** Confirm current (June-2026) Sharadar Non-Professional SEP+SF1 price (paywalled; ~$80–120/mo is training-knowledge only).

---

## Open unknowns / unverified flags (carry to SEAL)
- UIUC account approval + exact module entitlement (items 1–2) — entirely Charlie's; the whole CONDITIONAL turns on this.
- Retail H2 (signed terminal delisting return) — no vendor *documents* a DLRET-equivalent; Norgate price-path capture is forum/practitioner evidence, not vendor spec → spot-check.
- Retail H7 PIT-correctness (current-only claim is training-knowledge → reclassified-name vintage diff).
- CRSP CIZ auto-impute-vs-NaN behavior for still-missing delisting returns.
- Exact Sharadar Non-Pro $ (paywalled).
- The over-precise CRSP-subscription-agreement article numbers (Art 1.2/2.2/1.9) — substance confirmed at 4 layers, article numbers unverified.

---

## Codex cross-model review (2026-06-03)

A Codex (GPT) cross-model leg reviewed the committed verdict (run synchronously; a first attempt stalled per the documented Codex no-show mode, retried clean). It **CONFIRMS** the verdict (CONDITIONAL-PASS — "the data problem does not kill the equities pivot") and the recommended architecture ("no materially better cheap clean option is visible"). Cross-model convergence with the Claude-family workflow on both. Its additions (none change the verdict; all are build-time obligations or wording precision):

- **[Most important — a NEW catch] Terminal-return double-counting.** In CRSP CIZ, the delisting return is *folded into* `DlyRet`. Naively *also* appending the separate `DelRet` would **double-count** the terminal return. So the risk is bidirectional: the old literature warns about *missing/omitted* delisting returns (under-counting); CIZ's design creates a *double-counting* trap if joined naively. Codex's bottom line: terminal-return semantics is the single most under-weighted issue — the build gate needs **known-answer ticker-level delisting tests** (this sharpens our V1/V3 + H2 spot-check into THE first build check).
- **[Wording precision — F1]** Say "UIUC/**WRDS academic access** is research-only," NOT "CRSP cannot be commercial." CRSP itself *can* be commercially licensed — so live deployment = commercially licensing CRSP/Compustat (a cost gate), not "the data becomes unusable."
- **[Don't over-claim H7]** Compustat PIT-GICS via INDCLASS is "good enough for sector neutralization if licensed," but is not an "as-first-reported vintage guarantee" — fine for H7, don't conflate with S2.
- **[Build-time data obligations, none Gate-1-killing if handled explicitly]** index reconstitution *announcement-vs-effective* date; ticker-reuse/as-of mapping (CRSP PERMNO solves it; retail permaticker needs as-of validation); **signal/execution timing — CRSP daily *open* coverage has historical limitations** (relevant to this project's signal-at-close/execute-next-open convention); dual-class/ADR/ETF/CEF/REIT **universe policy** (decide PERMNO-vs-PERMCO + share-class + ADR/fund exclusions before any backtest); freeze **raw vendor snapshots + release dates + hashes** (CRSP and vendor histories get revised).
- **[Flag]** Codex did NOT independently confirm the specific "~13% missing as of 2017" (Tobek-Hronec) figure — confidence medium; the *direction* (massive improvement vs the 1990s 99.8%) holds. Keep the number flagged. Also: "Norgate beats CRSP on PIT Russell" is true for *Russell-constituent coverage only*, not overall data quality.

**2-leg status:** Codex (cross-model) now confirms + the workflow's internal web-grounded verification = cross-model convergence on the verdict. The `quant-research-advisor` leg can be added at the Gate-1 SEAL (post-Charlie-confirmation) or on request.

## Next
- Gate 1 resolves to **PASS** the moment Charlie confirms a clean path (most likely: WRDS approved + includes CRSP+Compustat+CCM → instant PASS at ~$0).
- Then the next register (per the LOCK) is **Gate 2 — the economic-edge gate** (net-of-cost, post-decay, liquidity-filtered factor retains deployable IR?), where the alpha-origination + confirmation-power + short-borrow (F2) questions are tested. A clean-data PASS is **not** a pivot-go.
- At the Gate-1 SEAL (post-confirmation), run the formal external Codex + advisor 2-leg on the committed verdict.
