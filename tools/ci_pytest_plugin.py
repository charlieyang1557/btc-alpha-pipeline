"""Opt-in CI profile for integration contracts requiring untracked local assets.

Ordinary pytest remains strict. This plugin never changes an assertion or a
production path; it labels only known private-asset integration tests as skipped
when their fixtures are absent from a clean checkout. Synthetic tests still run.
"""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RAW = "data/raw/btcusdt_1h.parquet"
PAYLOAD = "raw_payloads/batch_4f894318-eb69-48b5-95ef-e22abe3ecdd1/attempt_0032_response.txt"

_FIXTURE_ASSETS = {
    "btc_parquet_path": (RAW,),
    "dsl_bollinger_zscore_reversion": (PAYLOAD,),
    "dsl_monday_dip_buy": ("raw_payloads/batch_phase2c_15_main_fire_combined/attempt_0873_response.txt",),
}
# These contracts access private fixtures directly instead of through shared
# pytest fixtures. Git-history checks are deliberately NOT excluded; CI fetches
# full history so archived-artifact byte-identity tests continue to run.
_TEST_ASSETS = {
    "tests/test_eval_power_mc.py::test_bootstrap_arm_recovers_mde": (RAW,),
    "tests/test_eval_power_mc.py::test_bootstrap_recovers_injected_sharpe": (RAW,),
    "tests/test_regime_holdout.py::TestRegimeHoldoutBoundaryAnchor::test_regime_holdout_equity_curve_starts_at_initial_capital": (RAW,),
    "tests/test_t1_4_backward_compat.py::TestT1_4_B3_LegitimateFlowsAndOptOutSemantic::test_b3_1_run_backtest_chain_propagates_lc_to_writer": (RAW,),
    "tests/test_t1_4_backward_compat.py::TestT1_4_B3_LegitimateFlowsAndOptOutSemantic::test_b3_3_walk_forward_outer_wrapper_default_normalization": (RAW,),
    "tests/test_t1_5_smoke_end_to_end.py::TestT1_5_SmokeEndToEndPipeline::": (RAW,),
    "tests/test_b_c_narrow_v4_reproducibility.py::TestG4ParquetIntegrity::": ("backtest/experiments.db",),
}


def pytest_addoption(parser):
    parser.addoption("--without-local-research-data", action="store_true", default=False,
                     help="Skip declared integration contracts only when their private fixtures are absent")


def pytest_collection_modifyitems(config, items):
    if not config.getoption("without_local_research_data", default=False):
        return
    for item in items:
        required = set()
        for fixture in item.fixturenames:
            required.update(_FIXTURE_ASSETS.get(fixture, ()))
        for prefix, assets in _TEST_ASSETS.items():
            if item.nodeid.startswith(prefix):
                required.update(assets)
        missing = sorted(path for path in required if not (ROOT / path).is_file())
        if missing:
            item.add_marker(pytest.mark.skip(reason="CI profile requires local research asset(s): " + ", ".join(missing)))
