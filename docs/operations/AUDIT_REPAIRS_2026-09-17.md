# Repository audit repair record

User authorization: “go ahead and fix,” following the repository-wide audit. Base commit: `03613bab7bfd1d632adde23ba55a9f5d416d1cfc`. Implementation branch: `codex/audit-fixes-20260917`. Changes were developed and tested in an isolated worktree before transfer to the original checkout.

## Repairs and evidence

| Audit area | Implemented contract | Regression evidence |
|---|---|---|
| Deferred orders and holding time | One pending order, terminal notification cleanup, actual-fill holding clock across DSL/baselines | `test_audit_execution.py`: delayed entries/exits, cancellations, no unintended shorts |
| Missing/stale features | Explicit coverage errors; content, helper-code, runtime and source-availability provenance | `test_feature_freshness.py`, `test_audit_execution.py` |
| OI replacement and data identity | Reject partial/invalid history, archive prior data, staged promotion; only supported instrument/venue/interval | `test_audit_data_integrity.py` |
| Mark candles and validators | Complete-interval cutoff, overlap refresh, finite positive mark/index prices | `test_audit_data_integrity.py` |
| Other ingestion boundaries | Atomic OHLCV writes, empty funding normalization, sanitized errors and actual UTC logging | `test_audit_data_integrity.py` |
| Equities H2 | Terminal-event/total-return evidence required; price-only records are INCOMPLETE | `test_equities_spotcheck.py`, `test_audit_agent_contracts.py` |
| API accounting | Transactional reserves cover request/retry bounds; one retry layer; unknown charges retain reserve | `test_audit_agent_contracts.py`, Stage-2/D7 suites |
| Response retention | Distinct immutable critic calls, successful-attempt path/hash, shared validated replay/consumer resolver | `test_audit_agent_contracts.py` |
| Report and registry publication | Reject input aliases; clean staged output; merge private registry only with completed output; rollback on failure | `test_audit_evaluation_repairs.py` |
| Candidate/regime evidence | Exact membership, duplicate-selection rejection, regime/window checks, filtered-source byte identity, hashed manifest | `test_audit_evaluation_repairs.py`, filter/comparison suites |
| Phase-4 closeout | Exact unique cohort and locked stratum denominators | `test_phase4_closeout.py`, `test_audit_evaluation_repairs.py` |
| Missing diagnostics | Indeterminate survives calculation, JSON and narrative rendering | `test_audit_statistics.py` |
| Train occupancy | Actual per-bar positions; independent disjoint train runs with gated indicator preload | `test_audit_execution.py`, Path A/C/D runner suites |
| Public engine lineage | One run ID; duplicate caller IDs fail before overwriting artifacts; exclusive trade-file creation | `test_audit_execution.py`, registry suites |
| Walk-forward opt-out | Real write-disable contract instead of a `/dev/null` SQLite target | `test_audit_execution.py` |
| Statistical implementation | Daily-source bootstrap cadence; order-invariant conservative handling of tied maximum Sharpes | `test_audit_statistics.py` |
| Historical rubric validator | Validate complete designated bucket values, including invalid/lowercase/compound labels | `test_audit_evaluation_repairs.py` |
| Infrastructure | Explicit wheel contents/resources, exact Python-3.11 dependency environment, external install smoke, CI with explicit fixture availability | `test_packaging_contract.py`, `tools/verify_installed_package.py` |
| Original three baseline failures | Temporary compiler/feature paths; required test identities instead of a global count; PSR-only 1e-15 tolerance with exact decisions/other fields | Evaluator, compatibility and Tier-6 tests |

Independent Python/code review found additional duplicate-ID, failure-publication, budget-abort labeling, and Stage2a artifact-collision issues. These were repaired with regression checks. Tests use synthetic or existing fixed local fixtures and mocked API transports; no paid API calls or live trades were made.

## Preservation and compatibility

Locked configuration and tracked research artifacts remain byte-unchanged. The canonical OHLCV/mark/OI snapshots were checked against the original checkout. Existing untracked user files, including the original local `AGENTS.md`, were preserved.

The legacy factor `feature_version` stays compatible with historical records. New caches carry an additional provenance version. A legacy cache without dependency provenance is now rejected until explicitly rebuilt; preserve its old bytes if it supports a sealed experiment. Tests build into temporary paths rather than deleting production manifests/caches.

CSV decisions and non-PSR Tier-6 fields remain exact in the sealed-result regression; only normal-CDF probabilities allow a `1e-15` absolute cross-platform rounding tolerance. Historical artifacts themselves are not rewritten. Historical comparison support is restricted to explicitly registered content digests where old artifacts lack regime metadata.

SQLite/report publication handles ordinary exceptions and assumes one writer per destination. A hard process termination between directory rename and registry commit can require recovery from the retained previous-directory backup; this is not a distributed transaction. Trade CSVs may remain as unreferenced evidence after a later failure.

## Research limits

These repairs do not prove every historical run was unaffected or approve a deployment. A bounded impact review must use the run's actual input snapshots and order history before replaying an affected result in a new namespace. BTC remains frozen. The equities draft still needs terminal-return data evidence, a selected economic estimand/benchmark, and a pinned uncertainty/multiplicity/power contract.

Current references: [operating state](../CURRENT_STATE.md), [exposure ledger](DATASET_EXPOSURE.md), [interpretation errata](AUDIT_ERRATA_2026-09-17.md).

## Final verification

- Full strict offline suite with the existing local historical fixtures: **3,635 passed, 10 skipped, 2 expected failures** in 666.34 seconds. API transports were mocked. The historical registry was copied into the isolated test checkout using SQLite's read-only-source backup procedure.
- Fresh Python 3.11 environment without system-site packages: all **62 pinned dependencies** installed, `pip check` passed, and the final wheel installed successfully. Isolated imports, the eight bundled configuration files, registry/DSL/provenance resources, and the validators CLI passed outside the checkout.
- Wheel SHA-256: `7e8d9bdf1f23d0cabd510b29c68f413995459c38248d7dc727e750a2ca84ace7`. All 191 shipped source/resource files matched the tested worktree bytes.
- Undefined-name, use-before-assignment, and syntax checks passed across implementation, tooling, and new regression modules. `git diff --check` passed.
- Follow-up test isolation: the G6 historical-registry check now skips absent fixtures without creating an empty database and opens existing evidence read-only. Its regression failed before the change; an independent post-change run of both affected test modules passed **18 tests**. Production code did not change after the full suite and final wheel build.
- Full clean-checkout CI profile in that fresh pinned environment: **3,536 passed, 109 skipped, 2 expected failures** in 470.67 seconds. Declared private-data contracts skip only when their required local fixtures are absent; ordinary pytest remains strict. An earlier clean-copy run failed two checks because a prior test had left an empty registry; the read-only G6 follow-up above fixes that repeatability issue.
- Transfer uses per-file preimage and reviewed-payload hashes, an original-source backup, and post-copy verification. Existing unrelated work is excluded from the repair manifest.

The strict suite emitted four pandas deprecation warnings from the existing `pct_change()` default behavior; they are not test failures. Missing-data regression checks passed. The two expected failures cover the existing DS8 policy gap: whether missing `hypothesis_hash`/`batch_id` must always be rejected or remain allowed for hand-written Phase-1 baselines. Their strict expected-failure markers remain; this repair does not silently choose a new metadata policy. The ten deliberate leakage-test skips cover reversal-invariant factors whose causality is checked separately. Neither category is counted as passing tests.

On 2026-12-29, the user approved the rule that `batch_id` and `hypothesis_hash` must both be present or both be absent except for `batch_summary`, and the two expected-failure markers were removed (the rule enforces pairing only and does not require every DSL run to have identifiers).
