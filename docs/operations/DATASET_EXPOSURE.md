# Dataset exposure ledger

Initial inventory: 2026-09-17. This records the minimum exposure established by existing files; it is not an exhaustive prompt/history audit. Date splits in `config/environments.yaml` remain unchanged.

| Dataset or period | Established use | Interpretation and permitted role |
|---|---|---|
| BTC 2020–2021 and 2023 | Strategy development and walk-forward screening; 2020 and 2021 also evaluated in PHASE2C_8.1 | Development evidence. Repeated regime reports are not independent, unseen confirmation. Disjoint train runs reset broker state and use preload only for indicators. |
| BTC 2022 | Fixed regime stress gate, including `data/phase2c_evaluation_gate/audit_v1` | Previously evaluated holdout. Orchestrator-only results must not enter generation prompts. Any resulting manual/model feedback must be logged before further reuse. |
| BTC 2024 | Validation and the PHASE2C_7.1 `audit_2024_v1` evaluation, later multi-regime comparison | Previously examined validation data. “UNSPENT” in post-Path-D power-study documents means not used to redesign that study's confirmation gate; it cannot mean never examined by the project. |
| BTC 2025 | Reserved test split; the audit established no unauthorized strategy evaluation | Do not infer a complete no-access attestation from the audit. A future use needs an explicit exposure/feedback inventory and the existing one-shot rules. |
| BTC 2026 forward | Phase-4 forward persistence and Phase-5 diagnostic attribution | The consumed forward window is already evidence. New timestamps are only potentially fresh; record acquisition cutoff, prior inspection, and feedback before defining a successor holdout. |
| Equities history | Feasibility/design documents and known-event spot-check workflow | A data-quality check is distinct from strategy performance testing. Before locking a confirmatory window, record exactly which vendor snapshots, results, and derived diagnostics have been inspected. |

For each future use record: immutable snapshot hash; start/end/cutoff; experiment family and run ID; first and subsequent access dates; inspected outputs; human/model/prompt/parameter feedback; allowed future role; responsible decision record. Unknown exposure stays unknown until investigated. A new candidate hash does not make a previously used dataset unseen.

References: [split contract](../../config/environments.yaml), [Phase-2C_7.1](../phase2c/PHASE2C_7_1_PLAN.md), [freeze note](../phase5/POST_PATHD_FREEZE_NOTE.md). The stored run directories are the direct evidence for the 2022/2024 uses above.
