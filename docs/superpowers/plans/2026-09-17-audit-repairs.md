# Repository audit repairs implementation plan

**Authorization:** User approved the 2026-09-17 audit's proposed repairs with “go ahead and fix.” This implements correctness repairs; it does not authorize new market experiments, paid API batches, live trading, or changes to locked research splits/costs.

**Architecture:** Keep the current Python/Parquet/SQLite/Backtrader architecture. Strengthen existing boundaries with input snapshot identities, order lifecycle tracking, staged publication, explicit candidate/regime provenance, and indeterminate statistical states. Preserve sealed results and append interpretation errata rather than rewriting past verdicts.

**Working branch:** `codex/audit-fixes-20260917`, based on `03613bab7bfd1d632adde23ba55a9f5d416d1cfc`. Existing untracked files in the user's original checkout remain untouched.

## Independent implementation groups

1. **Data and feature integrity** — `ingestion/`, `factors/`, corresponding tests; owner data worker.
   - Reproduce stale input caches, partial/invalid OI replacement, unfinished mark candles, wrong dataset identity, invalid mark prices, null funding, unsafe canonical writes, and secret/time logging.
   - Bind caches to content identities for all dependencies; validate and stage data promotion; enforce supported dataset identity; sanitize logs and make their timestamps UTC.
   - Add focused regression tests before code and run the relevant ingestion/factor suite.
2. **Execution and statistics** — `strategies/`, `backtest/`, `phase5/`, Path A/C/D runners, corresponding tests; owner engine worker.
   - Reproduce pending-order accumulation and missing-feature exposure; track actual order/fill state and fail explicitly on required-data gaps.
   - Capture per-bar positions; isolate disjoint training windows; fix lineage run IDs and registry-disable plumbing.
   - Preserve undefined diagnostics, render unavailable values safely, correct bootstrap cadence, and make the historical evaluator's tie decision deterministic and conservative.
   - Add adversarial regression tests and run affected engine/strategy/statistics suites.
3. **Agent reliability and equities evidence** — `agents/`, `scripts/equities_spotcheck.py`, corresponding tests; owner agent worker.
   - Reproduce underestimated budget reservations, unknown-usage release, nested retries, reused critic artifacts, and lost successful responses.
   - Use unique immutable call artifacts, one retry owner, safe reservations, and explicit selected-response metadata with legacy compatibility.
   - Redact credential-bearing errors and require actual terminal-event evidence for the equities check; insufficient data is INCOMPLETE.
   - Add mocked API/evidence regressions; make no real API calls. Coordinate response resolution with the root-owned evaluation consumers.
4. **Evaluation artifacts and reproducibility** — reporting/evaluation scripts not assigned above, packaging/CI, current documentation; owner root.
   - Protect input/output paths; stage replacement output; validate exact candidate membership, unique selections, regime provenance, and filtered-source lineage.
   - Fix the historical SVR-label validator and route response readers through the selected-response helper.
   - Repair package discovery/resources; document and lock a supported environment; establish CI. Repair the three diagnosed baseline-test failures without weakening research invariants.
   - Add current status, exposure/interpretation notes, and linked errata. Keep equities design choices explicitly unratified where they require a future research decision.

## Verification and handoff

- [x] Regression tests demonstrate each reproduced failure before the corresponding code change.
- [x] Focused suites pass for each independent group.
- [x] Python/code review of every group's changes; resolve actionable findings.
- [x] Full offline suite passes in the isolated checkout; no paid or live calls.
- [x] Build wheel and verify installation/import/CLI outside the source tree in a clean environment.
- [x] Verify locked configs, raw datasets, and sealed result artifacts remain unchanged.
- [x] Apply the verified source/document/test changes to the original checkout without overwriting unrelated work.
- [x] Deliver a repair-to-test map and disclose any remaining limits or research choices.
