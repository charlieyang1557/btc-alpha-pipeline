# Gate-1 Retail Fallback — Delisting-Return Spot-Check Protocol (turnkey)

**Status:** Protocol for Charlie to execute (or for me to run if given a free-sample API key). Resolves Gate-1 **H2** (delisting returns present + correctly signed) on a retail fallback vendor, so the equities path is **not blocked on WRDS**. WRDS-independent.
**Date:** 2026-06-15 UTC
**Parent:** Gate-1 findings [`docs/equities_pivot/GATE1_DATA_FEASIBILITY_FINDINGS.md`](GATE1_DATA_FEASIBILITY_FINDINGS.md) (item #3, "REGARDLESS of WRDS").

---

## Purpose

Gate-1 left **H2 (signed delisting returns) UNKNOWN** for retail vendors. This 3–5 ticker check resolves it on a free sample / trial. **PASS** → the retail fallback path is clean on H2 → Gate-1 can resolve to PASS without WRDS. **FAIL** → that vendor's delisting handling is biased (drop it).

## Vendors (free access)

- **Sharadar SEP** (US equity prices, survivorship-free) via Nasdaq Data Link free sample / low-cost tier.
- **Norgate Data** (3-week trial; strong survivorship-free price + membership backbone).
- Avoid **yfinance / Polygon** for this check (known delisting/dividend traps).

## Pre-committed test tickers (fixed before looking — anti-cherry-pick)

**Bankruptcies** → expect terminal total return ≈ **−100%** (or near), NOT a series that silently stops at a non-zero distressed price:
- Lehman Brothers (**LEH**, 2008)
- Washington Mutual (**WAMUQ**, 2008)
- *(optional)* Enron (**ENE**, 2001)

**Cash mergers/acquisitions** → expect terminal value at/near the **cash takeout price** (a premium), correctly captured:
- Twitter (**TWTR**, 2022, $54.20 cash)
- Activision Blizzard (**ATVI**, 2023, $95 cash)

## What to check (per ticker)

1. Does the vendor's **total-return** series extend THROUGH the delisting with a terminal return, or does it silently **stop** at the last traded (non-zero) price?
2. Is the terminal return correctly **signed** — bankruptcy ≈ −100%; cash merger ≈ final at the cash price?
3. **Return-field semantics:** confirm you're reading the TOTAL-RETURN field (Sharadar: `closeadj` / dividend-adjusted, NOT raw `close`; Norgate: enable Total Return, not the default). Watch for any double-counting of the terminal return (Codex's CIZ trap, relevant by analogy).

## Pass / fail

- **PASS** (H2 clean for this vendor): ≥1 bankruptcy ≈ −100% **AND** ≥1 cash merger at premium, correctly signed.
- **FAIL:** series just stop at a non-zero price, or terminal returns wrong/missing → that vendor's delisting handling is biased → drop it for go/no-go data.

## Relevance note (honest)

H2 is **most** critical for a SHORT book (which we are NOT building). For the **long-only** book (the memo's CONDITIONAL test), delisting returns still matter — a long position in a name that goes bankrupt must register the −100%, not truncate — so this check remains valid, but its severity is lower than for shorts. WRDS/CRSP remains the **preferred** path; this only clears the **fallback** so the confirmatory backtest is not hard-blocked on the account.
