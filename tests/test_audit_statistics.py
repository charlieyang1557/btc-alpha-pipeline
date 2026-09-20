"""Offline regressions for missing diagnostics, cadence and heuristic ties."""
import json
import logging

import numpy as np
import pandas as pd
import pytest

from backtest import eval_power_mc
from backtest.evaluate_dsr import CandidateInput, compute_simplified_dsr
from phase5.execute_diagnostic import _json_safe, extract_detections_and_states, render_summary
from phase5.execute_session2 import SEALED_SUBSPEC_COMMIT, run_session2
from phase5.labels.ambiguity_disposition import evaluate_case_a
from phase5.labels.multi_mode_rules import assemble_multi_mode_labels
from phase5.modes.signal_decay import compute_signal_decay
from phase5.modes.cost_drag import compute_cost_drag
from phase5.modes.cohort_weakness import compute_cohort_weakness


def cohort(value=float("nan")):
    return pd.DataFrame([{"hypothesis_hash": "synthetic", "theme": "calendar_effect",
                         **{f"holdout_{r}_sharpe": value for r in (
                             "bear_2022", "validation_2024", "eval_2020_v1", "eval_2021_v1")}}])


@pytest.mark.parametrize("mode", ["signal_decay", "cost_drag", "cohort_weakness"])
def test_missing_mode_stays_indeterminate_through_json_and_session2(tmp_path, mode):
    c = cohort()
    forward = pd.DataFrame({"hypothesis_hash": ["synthetic"], "holdout_sharpe": [np.nan]})
    if mode == "signal_decay":
        result = compute_signal_decay(c, forward)
    elif mode == "cost_drag":
        result = compute_cost_drag(c, {bps: forward for bps in (7, 13, 15, 17)})
    else:
        result = compute_cohort_weakness(c, {r: {} for r in ("bear_2022", "audit_2024", "eval_2020", "eval_2021")})
    assert result["detected"] is None
    assert result["indeterminate_reason"]
    modes = {m: {"detected": False} for m in ("signal_decay", "cost_drag", "cohort_weakness",
             "andgate_overfit", "success_metric_mismatch", "regime_change")}
    modes[mode] = result
    detections, nan_modes, suspended = extract_detections_and_states(modes)
    multi = assemble_multi_mode_labels(detections, nan_modes=nan_modes, suspended_modes=suspended)
    ambiguity = evaluate_case_a(detections, nan_modes=nan_modes, suspended_modes=suspended)
    envelopes = {
        "indicator_outputs.json": {"mode_results": modes},
        "multi_mode_labels.json": {"multi_mode_labels": multi},
        "ambiguity_disposition.json": {"case_a_evaluation": ambiguity},
    }
    for filename, envelope in envelopes.items():
        envelope["sealed_subspec_commit"] = SEALED_SUBSPEC_COMMIT
        (tmp_path / filename).write_text(json.dumps(_json_safe(envelope), allow_nan=False))
    out = run_session2(tmp_path, tmp_path / "out", dry_run=True, logger=logging.getLogger(__name__))
    assert out["admissibility_result"]["substantive"]["admissible"] is None
    assert "real-data-NaN" in out["narrative_result"]["narrative_markdown"]


def test_finite_zero_signal_deltas_remain_valid_negative():
    result = compute_signal_decay(cohort(1.), pd.DataFrame({
        "hypothesis_hash": ["synthetic"], "holdout_sharpe": [1.]}))
    assert result["detected"] is False
    assert result["n_effective"] == 0


def test_finite_zero_cost_correlations_remain_valid_negative():
    forward = {bps: pd.DataFrame({"hypothesis_hash": ["synthetic"], "holdout_sharpe": [score]})
               for bps, score in zip((7, 13, 15, 17), (2., 4., 1., 3.))}
    result = compute_cost_drag(cohort(1.), forward)
    assert result["detected"] is False
    assert result["n_effective"] == 0


def test_summary_handles_explicit_indeterminate_without_numeric_fields():
    names = ("signal_decay", "cost_drag", "cohort_weakness", "andgate_overfit",
             "success_metric_mismatch", "regime_change")
    modes = {name: {"detected": None, "indeterminate_reason": "no finite observations"} for name in names}
    detections, nan_modes, suspended = extract_detections_and_states(modes)
    multi = assemble_multi_mode_labels(detections, nan_modes=nan_modes, suspended_modes=suspended)
    ambiguity = evaluate_case_a(detections, nan_modes=nan_modes, suspended_modes=suspended)
    summary = render_summary(modes, multi, ambiguity)
    assert "indeterminate" in summary.lower()
    assert "not detected" not in summary
    assert "0 modes detected at canonical binary register" not in summary


def test_daily_bootstrap_loader_uses_complete_utc_daily_close_returns(monkeypatch):
    dates = pd.date_range("2020-01-01", periods=96, freq="h", tz="UTC")
    logprice = np.cumsum(np.arange(96) / 10000.)
    frame = pd.DataFrame({"open_time_utc": dates, "close": np.exp(logprice)})
    monkeypatch.setattr(pd, "read_parquet", lambda *a, **kw: frame)
    source, sigma = eval_power_mc._load_real_returns0(ppy=365)
    expected = np.diff(logprice[[23, 47, 71, 95]])
    np.testing.assert_allclose(source, expected - expected.mean(), atol=1e-12)
    assert sigma == pytest.approx(expected.std())


def test_validation_routes_cadence_specific_sources_and_block_units(monkeypatch):
    calls = []
    monkeypatch.setattr(eval_power_mc, "_load_real_returns0", lambda ppy=8760: (np.array([ppy, -ppy]), 1.))
    monkeypatch.setattr(eval_power_mc, "_sharpe_targets", lambda *a: [("zero", 0.)])
    def bootstrap(source0, sigma, T, pb, rng, block_len=24):
        calls.append((source0[0], T, block_len))
        return np.ones(T)
    monkeypatch.setattr(eval_power_mc, "inject_bootstrap", bootstrap)
    monkeypatch.setattr(eval_power_mc, "detection_rate", lambda inject, ss, T, m, rng: {"probe": len(inject(rng))})
    eval_power_mc.run_validation(m=1)
    assert calls == [(8760, 2527, 24), (8760, 2527, 24), (365, 105, 1), (365, 105, 1)]


def test_simplified_dsr_maximum_ties_are_order_independent_and_conservative(monkeypatch):
    monkeypatch.setattr("backtest.evaluate_dsr._fire_rs3_guard_on_path", lambda *a, **kw: None)
    def candidate(name, sharpe, trades):
        return CandidateInput(name, sharpe, trades, "/unused/synthetic.json", name, "synthetic", "holdout_passed")
    low = candidate("low_trades", 3.3, 5)
    high = candidate("high_trades", 3.3, 1000)
    rest = [candidate(f"other_{i}", -1. if i % 2 else 1., 20) for i in range(152)]
    a = compute_simplified_dsr([low, high, *rest], 198)
    b = compute_simplified_dsr([high, low, *reversed(rest)], 198)
    assert a.population_disposition == b.population_disposition == "inconclusive"
    assert a.population_argmax_hash == b.population_argmax_hash == "low_trades"
    assert a.sensitivity_table == b.sensitivity_table
