# Current operating state

Updated 2026-12-29 UTC. This index supersedes older status descriptions in README and CLAUDE.md. Sealed research decisions and execution and date-split settings remain in force.

- **BTC research remains frozen.** The recorded Path A–D and evaluation-layer conclusions do not establish a deployable edge. See [freeze decision](phase5/POST_PATHD_FREEZE_NOTE.md) and [phase history](phase_marker_history.md).
- **US equities research is paused.** No data purchase, design lock or backtest. The [draft design](superpowers/specs/2026-06-15-equities-confirmatory-backtest-preregistration-design.md) uses only post-publication evidence for a decision. Its illustrative window from 2010 provides about 16 years. Changing vendors cannot resolve the shortfall in statistical power. Whether an edge exists remains open.
- **The current software work repairs research validity.** [Repair scope](superpowers/plans/2026-09-17-audit-repairs.md) covers data identity/freshness, safe publication, execution state, API accounting, evaluation evidence, diagnostics, and reproducible installation. A fixed engine does not retroactively validate old runs.
- **Deployment is not implemented.** `risk/`, `paper_trading/`, and `live/` remain future-stage scaffolding.

## What would reopen equities research

The feasibility calculation uses annualized net active return divided by tracking error (information ratio, IR) against an equally weighted portfolio with the same liquidity screen. With independent monthly returns, a normal approximation, one-sided 5% tests and 80% power against zero, the minimum detectable IR is **0.62** for one portfolio or **0.85** after Bonferroni adjustment for ten. Detecting IR 0.30 against zero takes about **69 years** for one test.

**Before reconsidering data**, propose a design with at most about **20%** probability of an inconclusive outcome at every true IR from 0 to 0.30. In the draft's illustrative calculation, uncertainty means the evidence can neither establish a positive IR nor rule out 0.30. Over 16 years the probability per portfolio is **62–70%** for one test or **91–95%** after adjustment for ten. The single-test approximation needs **87 whole years** to meet the 20% target. These are planning assumptions. The benchmark and economic threshold remain open.

**Position sizing still needs repair before equities use.** The engine sizes a buy for 99% of cash at the signal close. With the default 7 bps per side, a gap up of about 0.94% at the next open can exhaust cash and cause rejection. Warnings and `BacktestResult.order_failure_counts` now expose failures. Sizing and fills are unchanged.

Gate-1 evidence and the [audit corrections](operations/AUDIT_ERRATA_2026-09-17.md) still apply. Price proximity alone cannot pass the H2 delisting gate. Omit sector neutralization without historical classifications.

## Operating boundaries

Preserve sealed artifacts and immutable configs. Use a new output namespace for corrected results, temporary registries/manifests for tests, and an explicit dataset snapshot. Existing feature caches without input provenance now require an explicit rebuild into the intended output path; retain the old cache when it is evidence for a sealed run.

New evaluation runs publish an explicit candidate manifest with file hashes. Comparison checks CSV/JSON membership, regime identity, and byte-identical filtered candidates. Two historical runs without regime metadata have a narrow, content-addressed adapter in `scripts/legacy_evaluation_identity.json`; copying their exact bytes is supported, changing or relabeling them is not. This adapter encodes known historical provenance rather than claiming those old files themselves recorded their dates.

The [dataset exposure ledger](operations/DATASET_EXPOSURE.md) distinguishes prior use from reuse within a later experimental family. Read it before describing a period as unspent.

## Before reusing an affected historical result

Identify the runner, code commit, raw and feature snapshots, order history, and output manifest. Assess whether the run encountered deferred fills, stale or missing features, incomplete auxiliary data, missing diagnostic pairs, open terminal positions, or duplicate/mixed artifacts. A finding's existence is not proof that a sealed result changed. Preserve the original; any necessary replay must have a new identity and a separately authorized research scope.

No new market experiment, live trading, paid API batch, or retuning is part of these repairs.
