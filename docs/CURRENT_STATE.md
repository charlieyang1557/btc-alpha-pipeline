# Current operating state

Updated 2026-09-17 for the repository-wide audit repairs. This index supersedes older **current-status descriptions**, including README's former Path-3 marker and CLAUDE.md's opening Phase-2A paragraph. It does not replace sealed research decisions, authorize a new experiment, or change execution/date-split configuration.

- **BTC research remains frozen.** The recorded Path A–D and evaluation-layer conclusions do not establish a deployable edge. See [freeze decision](phase5/POST_PATHD_FREEZE_NOTE.md) and [phase history](phase_marker_history.md).
- **Equities work is at data feasibility and draft design.** The [confirmatory design](superpowers/specs/2026-06-15-equities-confirmatory-backtest-preregistration-design.md) is not locked. Price proximity alone cannot pass the H2 delisting gate. Gate-1 evidence and the statistical choices identified in the [audit errata](operations/AUDIT_ERRATA_2026-09-17.md) remain prerequisites to a confirmatory run.
- **The current software work repairs research validity.** [Repair scope](superpowers/plans/2026-09-17-audit-repairs.md) covers data identity/freshness, safe publication, execution state, API accounting, evaluation evidence, diagnostics, and reproducible installation. A fixed engine does not retroactively validate old runs.
- **Deployment is not implemented.** `risk/`, `paper_trading/`, and `live/` remain future-stage scaffolding.

## Operating boundaries

Preserve sealed artifacts and immutable configs. Use a new output namespace for corrected results, temporary registries/manifests for tests, and an explicit dataset snapshot. Existing feature caches without input provenance now require an explicit rebuild into the intended output path; retain the old cache when it is evidence for a sealed run.

New evaluation runs publish an explicit candidate manifest with file hashes. Comparison checks CSV/JSON membership, regime identity, and byte-identical filtered candidates. Two historical runs without regime metadata have a narrow, content-addressed adapter in `scripts/legacy_evaluation_identity.json`; copying their exact bytes is supported, changing or relabeling them is not. This adapter encodes known historical provenance rather than claiming those old files themselves recorded their dates.

The [dataset exposure ledger](operations/DATASET_EXPOSURE.md) distinguishes prior use from reuse within a later experimental family. Read it before describing a period as unspent.

## Before reusing an affected historical result

Identify the runner, code commit, raw and feature snapshots, order history, and output manifest. Assess whether the run encountered deferred fills, stale or missing features, incomplete auxiliary data, missing diagnostic pairs, open terminal positions, or duplicate/mixed artifacts. A finding's existence is not proof that a sealed result changed. Preserve the original; any necessary replay must have a new identity and a separately authorized research scope.

No new market experiment, live trading, paid API batch, or retuning is part of these repairs.
