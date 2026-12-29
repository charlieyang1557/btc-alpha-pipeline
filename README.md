# BTC Alpha Pipeline

## What this found

Of 993 LLM-generated candidates, 39 passed a four-regime risk-and-performance screen (3.9%; Wilson 95% interval: 2.9% to 5.3%). [Screening results](docs/closeout/PHASE2C_15_RESULTS.md).  
At modeled trading costs of 15 bps per side, neither group met the pre-registered forward-persistence criterion: 11/22 and 7/17 had positive Sharpe, below the required 17 and 13. [Forward results](docs/closeout/PHASE4_RESULTS.md).  
Of six pre-registered diagnostic checks, only cost drag triggered; the other explanations were not ruled out. [Diagnostic results](data/phase5_diagnostic/execution_session_1_v1/execution_summary.md).

A quantitative research pipeline for discovering, testing, and validating BTC trading
strategies.

The system combines data ingestion, backtesting, AI-assisted hypothesis generation,
and pre-registered evaluation. It is research software, not a production trading bot.

## Current Status

The single-asset directional BTC research frame is **frozen**, as recorded in the
[June 2, 2026 decision](docs/phase5/POST_PATHD_FREEZE_NOTE.md). Subsequent strategy
investigations did not produce a confirmable edge in the tested configurations.
A later [power study](docs/phase5/EVAL_GATE_POWER_STUDY.md), checked with Monte Carlo
simulation, also found that the project's confirmation gate had limited power for
modest edges under the available out-of-sample designs. This does not establish
that no edge exists.

The [estimand-deployability study](docs/phase5/ESTIMAND_DEPLOYABILITY_CONFIRMATION.md)
closed the proposed evaluation-layer change as a build-now option. Additional
forward data and structurally different research approaches remain deferred
possibilities, not active commitments. See [CLAUDE.md](CLAUDE.md) and the
[phase history](docs/phase_marker_history.md) for the full decision record.

US equities research is paused, and [docs/CURRENT_STATE.md](docs/CURRENT_STATE.md) has the latest project status.

Selected completed work:

- Validated BTC/USDT hourly OHLCV ingestion from Binance Vision and CCXT
- Parquet-based market data storage with schema and quality checks
- Backtrader-based single-run and walk-forward backtesting infrastructure
  (corrected walk-forward engine sealed at `wf-corrected-v1`)
- Experiment registry for run tracking and reproducibility
- Baseline strategies and manual trade-audit workflows
- Factor library, strategy DSL, hypothesis hashing, regime holdout integration
- AI-assisted hypothesis mining: Proposer + Critic + budgeted orchestrator,
  with deterministic stub + live Sonnet backends (Phase 2B D6/D7)
- Evaluation-gate cycle (Phase 2C): single- and multi-regime evaluation,
  multiple-testing and Sharpe deflation screens, methodology consolidation,
  breadth-expansion fire, main-fire cohort (PHASE2C_3 through PHASE2C_15)
- Forward-persistence test (Phase 4): pre-registered binomial tests on the
  PHASE2C_15 cohort over a 2026-01-01 forward window at 15 bps per side.
  **Result: no forward persistence detected at the pre-registered success
  criterion.** Sealed at tag `phase4-forward-test-v1`.
- Diagnostic attribution (Phase 5): six pre-registered per-mode indicators
  applied to the Phase 4 null result. **Result: only the cost-drag indicator
  triggered (Wilcoxon `p = 1.82e-12`).** Other modes were not detected,
  rather than ruled out. Sealed at tag `phase5-diagnostic-execution-v1`.
- Evaluation-gate power study and Monte Carlo validation: limited confirmation
  power for modest edges under the available out-of-sample designs.
- Estimand-deployability confirmation: the proposed evaluation-layer change
  did not meet the pre-registered build threshold.

Parked (complete but not merged):

- Phase 2.5 — combined factor bandit + semantic dedup. Implementation,
  cross-track e2e, and arc-level closeout sealed on a side branch; awaiting
  batch cadence resumption before merging. See [docs/parked/PARKED_BRANCHES.md](docs/parked/PARKED_BRANCHES.md).

Not yet:

- Production live trading
- Capital allocation automation
- Public performance claims
- A polished demo UI

## Reproducible checks

Use Python 3.11 and `python -m pip install -r requirements-ci.txt`, then
`python -m pip install --no-deps --no-build-isolation -e .` for the tested
runtime. The lock includes the offline engine/agent/test dependencies;
optional historical vectorbt spikes use the separate `research` extra.

`python -m pytest -q` runs the suite. Tests requiring archived local market
snapshots or recovered API payloads need those exact fixtures; CI does not
fetch or regenerate them. Synthetic regression tests exercise the repaired
contracts without paid calls or live trading. The CI workflow also builds a
wheel and checks imports, bundled configuration, and CLI help outside the
source checkout. Clean CI uses
`python -m pytest -q -rs -p tools.ci_pytest_plugin --without-local-research-data`;
the availability profile skips only explicitly declared missing private fixtures.
Plain pytest remains strict, and available fixtures are still tested.

## Why This Exists

Most trading-system projects fail quietly because the backtest is too permissive:
signals accidentally see future data, execution assumptions are too generous, or
hundreds of variants are mined until one looks good by chance.

BTC Alpha Pipeline is built around the opposite bias: make the research process
auditable before treating any strategy as promising.

Core design principles:

- Signals are computed on bar N and execute on bar N+1 open.
- All timestamps are UTC.
- Costs are explicitly modeled.
- Train, validation, holdout, and test boundaries are treated as research constraints.
- Strategy candidates are tracked through reproducible hashes and registry records.
- Batch-level results are evaluated with multiple-testing controls.

## Architecture

```text
btc-alpha-pipeline/
|-- ingestion/        # Binance Vision and CCXT data ingestion
|-- config/           # Execution conventions, schemas, and environment splits
|-- data/             # Parquet market data, features, results, and reports
|-- backtest/         # Backtesting engine, metrics, registry, audit tools
|-- factors/          # Feature and factor computation
|-- strategies/       # Baseline strategies and DSL strategy definitions
|-- agents/           # AI proposer, critic, orchestrator, and budget ledger
|-- docs/             # Phase plans, closeouts, methodology notes, decisions
|-- risk/             # Future position sizing and allocation layer
|-- paper_trading/    # Future simulated-live execution layer
`-- live/             # Future live execution layer
```

## Tech Stack

- Python 3.11+
- pandas, NumPy, PyArrow
- Backtrader
- SQLite
- CCXT
- Pydantic
- pytest
- Anthropic SDK for the AI-assisted hypothesis workflow

## Project Phases

- **Phase 0** — data infrastructure (sealed)
- **Phase 1A** — single-run backtest validation (sealed)
- **Phase 1B** — walk-forward orchestration and baseline evaluation (sealed)
- **Phase 2A** — factor library, strategy DSL, hypothesis hash, regime holdout plumbing (sealed)
- **Phase 2B** — AI-assisted hypothesis generation, critic filtering, budgeted orchestration (sealed through D7 Stage 2d)
- **Phase 2C** — evaluation gates, corrected walk-forward lineage, multi-regime
  evaluation, multiple-testing and Sharpe-deflation screens, methodology
  consolidation, breadth-expansion, main-fire cohort (sub-phases 1-15 sealed)
- **Phase 2.5** — factor bandit + semantic dedup (parked on side branch)
- **Phase 4** — forward-persistence test (sealed; null result at 15 bps per side)
- **Phase 5** — diagnostic attribution cycle (sealed; cost-drag indicator triggered)
- **Path 3** — methodology consolidation (see phase history)
- **Subsequent research** — single-asset strategy investigations, confirmation-power
  analysis, and evaluation-layer studies; see Current Status above
- **Deferred directions** — additional forward data and separately scoped research approaches

## Getting Started

For the complete tested engine/agent/development environment (Python 3.11):

```bash
python -m pip install -r requirements-ci.txt
python -m pip install --no-deps --no-build-isolation -e .
```

For an unpinned development installation, the equivalent feature extras are
`.[dev,phase1,phase2]`. Use the lock for reproducing verification results.

Run the test suite:

```bash
pytest
```

Build feature data after market data is available:

```bash
python -m factors.build_features --pair BTCUSDT --interval 1h
```

## Key Docs

Project rules and operating context:

- [CLAUDE.md](CLAUDE.md) — project operating rules and current phase marker
- [data_dictionary.md](data_dictionary.md) — data schemas and column definitions
- [Methodology Notes](docs/discipline/METHODOLOGY_NOTES.md) — research discipline principles
- [Phase Marker History](docs/phase_marker_history.md) — sealed phase history
- [Parked Branches](docs/parked/PARKED_BRANCHES.md) — completed work awaiting merge

Phase blueprints:

- [Phase 0 Blueprint](blueprint/PHASE0_BLUEPRINT.md) — data infrastructure plan
- [Phase 1 Blueprint](blueprint/PHASE1_BLUEPRINT.md) — backtesting plan
- [Phase 2 Blueprint](blueprint/PHASE2_BLUEPRINT.md) — AI-assisted research design

Results and research decisions:

- [Phase 2C-15 Results](docs/closeout/PHASE2C_15_RESULTS.md) — main-fire cohort
- [Phase 4 Results](docs/closeout/PHASE4_RESULTS.md) — forward-persistence test
- [Phase 5 Scoping Decision](docs/phase5/PHASE5_SCOPING_DECISION.md)
- [Phase 5 Diagnostic Sub-spec](docs/phase5/PHASE5_DIAGNOSTIC_SUBSPEC.md)
- [Phase 5 Results](docs/closeout/PHASE5_RESULTS.md) — diagnostic attribution
- [Path 3 Scoping Decision](docs/path3/PATH3_METHODOLOGY_CONSOLIDATION_SCOPING_DECISION.md)
- [Path 3 Sub-spec](docs/path3/PATH3_METHODOLOGY_CONSOLIDATION_SUBSPEC.md)
- [WF Test Boundary Semantics](docs/decisions/WF_TEST_BOUNDARY_SEMANTICS.md) — corrected-engine consumption discipline
- [Post-Path-D Freeze Decision](docs/phase5/POST_PATHD_FREEZE_NOTE.md) — scope and reasons for pausing this research frame
- [Evaluation-Gate Power Study](docs/phase5/EVAL_GATE_POWER_STUDY.md) — confirmation-power analysis and Monte Carlo validation
- [Estimand-Deployability Confirmation](docs/phase5/ESTIMAND_DEPLOYABILITY_CONFIRMATION.md) — evaluation-layer follow-up and no-build result

## Disclaimer

This is research software, not financial advice. Nothing in this repository should be
interpreted as a recommendation to trade BTC or any other asset.
