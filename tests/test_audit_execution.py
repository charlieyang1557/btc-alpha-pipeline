"""Synthetic production-broker regressions for the September execution audit."""
import logging
from datetime import date, datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import backtrader as bt
import numpy as np
import pandas as pd
import pytest

from backtest import engine
from backtest.execution_model import configure_cerebro
from strategies.dsl import StrategyDSL
from strategies.dsl_compiler import compile_dsl_to_strategy


class OrderProbe(bt.Analyzer):
    def __init__(self):
        self.positions = []
        self.submitted = []
        self.cancelled = []

    def notify_order(self, order):
        if order.status == order.Submitted:
            self.submitted.append((order.isbuy(), len(self.strategy)))
        elif order.status == order.Canceled:
            self.cancelled.append((order.isbuy(), len(self.strategy)))

    def next(self):
        self.positions.append(self.strategy.position.size)


def compiled(*, entry_op="==", entry_value=1, max_hold=None):
    dsl = StrategyDSL.model_validate({
        "name": "audit_synthetic", "description": "Synthetic lifecycle regression",
        "entry": [{"conditions": [{"factor": "hour_of_day", "op": entry_op, "value": entry_value}]}],
        "exit": [{"conditions": [{"factor": "hour_of_day", "op": ">=", "value": 2 if max_hold is None else 100}]}],
        "position_sizing": "full_equity", "max_hold_bars": max_hold,
    })
    return compile_dsl_to_strategy(dsl, write_manifest=False)


def run_synthetic(cls, volumes, *, features=None, prices=None, params=None):
    idx = pd.date_range("2020-01-01", periods=len(volumes), freq="h")
    prices = np.full(len(idx), 100.0) if prices is None else prices
    bars = pd.DataFrame({"open": prices, "high": prices, "low": prices,
                         "close": prices, "volume": volumes}, index=idx)
    c = bt.Cerebro()
    configure_cerebro(c)
    c.adddata(bt.feeds.PandasData(dataname=bars))
    kwargs = dict(params or {})
    if hasattr(cls, "_DSL"):
        kwargs["features_df_override"] = features if features is not None else pd.DataFrame({
            "open_time_utc": idx.tz_localize("UTC"), "hour_of_day": np.arange(len(idx)),
        })
    c.addstrategy(cls, **kwargs)
    c.addanalyzer(engine.EquityCurveCollector, _name="equity")
    c.addanalyzer(engine.TradeCollector, _name="trades")
    c.addanalyzer(OrderProbe, _name="probe")
    return c.run()[0]


def test_deferred_exit_never_opens_short():
    strat = run_synthetic(compiled(), [1, 1, 1, 0, 0, 1, 1, 1])
    assert strat.position.size == 0
    assert min(strat.analyzers.probe.positions) >= 0
    assert len(strat.analyzers.trades.get_trades()) == 1


def test_deferred_entry_single_order_and_hold_clock_starts_at_fill():
    strat = run_synthetic(compiled(entry_op="<=", entry_value=3, max_hold=2),
                          [1, 1, 0, 0, 1, 1, 1, 1])
    trades = strat.analyzers.trades.get_trades()
    assert len(trades) == 1
    assert sum(buy for buy, _ in strat.analyzers.probe.submitted) == 1
    assert pd.Timestamp(trades[0]["entry_time_utc"]).hour == 4
    assert pd.Timestamp(trades[0]["exit_time_utc"]).hour == 6
    assert strat.position.size == 0


def test_cancelled_deferred_entry_releases_pending_state():
    strat = run_synthetic(compiled(entry_op=">=", entry_value=1, max_hold=1),
                          [1, 1] + [0] * 26 + [1] * 4)
    assert strat.analyzers.trades.get_trades()
    assert min(strat.analyzers.probe.positions) >= 0
    assert len(strat.analyzers.probe.cancelled) == 1
    assert sum(buy for buy, _ in strat.analyzers.probe.submitted) <= 3


def _engine_warnings(caplog: pytest.LogCaptureFixture) -> list[str]:
    """Exclude separate broker diagnostics such as zero-volume deferral warnings."""
    return [
        r.getMessage() for r in caplog.records
        if r.name == engine.__name__ and r.levelno == logging.WARNING
    ]


def test_cancelled_deferred_exit_retries_one_close_without_losing_hold_clock(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A canceled exit is reported once and the replacement still closes the entry."""
    strat = run_synthetic(compiled(), [1, 1, 1] + [0] * 26 + [1] * 3)
    assert len(strat.analyzers.trades.get_trades()) == 1
    assert min(strat.analyzers.probe.positions) >= 0
    assert len(strat.analyzers.probe.cancelled) == 1
    assert sum(not buy for buy, _ in strat.analyzers.probe.submitted) == 2
    assert strat._entry_bar is None
    assert strat.analyzers.trades.get_order_failure_counts()["Canceled"] == 1
    warning, = _engine_warnings(caplog)
    assert "Canceled" in warning and "SELL" in warning


@pytest.mark.parametrize("baseline,params,prices", [
    ("momentum", {"lookback_period": 1, "entry_threshold": .01}, [100, 110, 110, 90, 80, 70, 70, 70]),
    ("mean_reversion", {"zscore_period": 2, "entry_z": -.5, "exit_z": .5}, [110, 100, 100, 110, 120, 130, 140, 140]),
    ("volatility_breakout", {"bb_period": 2, "num_std": .5}, [100, 110, 110, 90, 80, 70, 70, 70]),
])
def test_baseline_deferred_exit_is_long_flat(baseline, params, prices):
    engine._ensure_strategies_loaded()
    strat = run_synthetic(engine.STRATEGY_REGISTRY[baseline], [1, 1, 1, 1, 0, 0, 1, 1],
                          prices=prices, params=params)
    assert min(strat.analyzers.probe.positions) >= 0


def test_sma_crossover_deferred_exit_does_not_accumulate_on_repeated_crosses():
    from strategies.baseline.sma_crossover import SMACrossover
    strat = run_synthetic(SMACrossover, [1, 1, 1, 1, 1, 0, 0, 0, 1, 1],
                          prices=[100, 90, 100, 110, 90, 110, 90, 110, 90, 90],
                          params={"fast_period": 1, "slow_period": 2})
    assert min(strat.analyzers.probe.positions) >= 0


def test_missing_current_feature_row_fails_instead_of_leaving_position_open():
    idx = pd.date_range("2020-01-01", periods=8, freq="h", tz="UTC")
    features = pd.DataFrame({"open_time_utc": idx, "hour_of_day": range(8)}).drop(index=3)
    with pytest.raises(ValueError, match="Missing required feature row"):
        run_synthetic(compiled(), [1] * 8, features=features)


def test_continuous_comparison_does_not_require_unused_previous_feature_row():
    idx = pd.date_range("2020-01-01", periods=8, freq="h", tz="UTC")
    features = pd.DataFrame({"open_time_utc": idx, "hour_of_day": range(8)}).drop(index=0)
    strat = run_synthetic(compiled(), [1] * 8, features=features)
    assert len(strat.analyzers.trades.get_trades()) == 1


def test_cross_comparison_requires_previous_feature_row():
    idx = pd.date_range("2020-01-01", periods=8, freq="h", tz="UTC")
    features = pd.DataFrame({"open_time_utc": idx, "hour_of_day": range(8)}).drop(index=0)
    with pytest.raises(ValueError, match="Missing required feature row"):
        run_synthetic(compiled(entry_op="crosses_above"), [1] * 8, features=features)


def test_equity_collector_preserves_terminal_position():
    class BuyHold(bt.Strategy):
        def next(self):
            if len(self) == 1:
                self.buy(size=1)
    strat = run_synthetic(BuyHold, [1] * 10)
    positions = strat.analyzers.equity.get_positions()
    assert list(positions) == [0] + [1] * 9
    assert positions.index.equals(strat.analyzers.equity.get_equity_curve().index)


@pytest.mark.parametrize("module", ["patha", "pathc", "pathd"])
def test_train_floors_use_actual_positions_and_reset_each_window(monkeypatch, module):
    import importlib
    runner = importlib.import_module(f"scripts.{module}_run_verdict")
    calls = []
    def run(**kwargs):
        calls.append(kwargs)
        year = kwargs["end_date"].year
        idx = pd.date_range(f"{year}-01-01", periods=10, freq="h", tz="UTC")
        return SimpleNamespace(equity_curve=pd.Series(100., index=idx), trades=[],
                               positions=pd.Series([0.] + [1.] * 9, index=idx))
    windows = [(pd.Timestamp(f"{y}-01-01"), pd.Timestamp(f"{y}-12-31")) for y in (2020, 2023)]
    result = runner.compute_train_floors({"H2": compiled()._DSL}, run, windows)
    assert len(calls) == 2
    assert result["H2"]["zero_fraction"] == pytest.approx(.1)
    assert all(issubclass(c["strategy_cls"], bt.Strategy) for c in calls)
    assert calls[1]["start_date"].year == 2022  # indicator preload only, decisions gated
    assert calls[0]["end_date"].year == 2020


class SyntheticIdle(bt.Strategy):
    STRATEGY_NAME = "audit_idle"


@pytest.mark.parametrize("next_open, margin", [(102.0, 1), (100.5, 0)])
def test_gap_reports_margin_without_changing_fills(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture,
    next_open: float, margin: int,
) -> None:
    """Use the production sizer and broker on both sides of the cash limit."""
    idx = pd.date_range("2020-01-01", periods=6, freq="h", tz="UTC")
    prices = [100., 100., next_open, 101., 101., 101.]
    bars = pd.DataFrame({key: prices for key in ("open", "high", "low", "close")})
    bars["open_time_utc"] = idx.astype("datetime64[ms, UTC]")
    bars["volume"] = 1.
    path = tmp_path / "gap.parquet"
    bars.to_parquet(path, index=False)
    features = pd.DataFrame({"open_time_utc": idx, "hour_of_day": idx.hour})
    monkeypatch.setattr(engine, "RESULTS_DIR", tmp_path / "results")
    result = engine.run_backtest(
        compiled(), idx[0].to_pydatetime(), idx[-1].to_pydatetime(),
        strategy_params={"features_df_override": features}, parquet_path=path,
        write_registry=False,
    )
    warnings = _engine_warnings(caplog)
    # Backtrader strips the UTC timezone and the DSL skips the first bar for warmup.
    assert pd.to_datetime(result.positions.index, utc=True).equals(idx[1:])
    if margin:
        assert result.trades == []
        assert result.trade_csv_path is None
        assert result.positions.eq(0).all()
        assert result.equity_curve.eq(10_000.).all()
        assert len(warnings) == 1
        assert "Margin" in warnings[0] and "BUY" in warnings[0]
        assert "2020-01-01T01:00:00Z" in warnings[0]
    else:
        trade, = result.trades
        assert (trade["entry_price"], trade["exit_price"], trade["size"]) == (next_open, 101., 99.)
        assert list(result.positions) == [0., 99., 0., 0., 0.]
        assert warnings == []
    assert result.order_failure_counts == {
        "Margin": margin, "Rejected": 0, "Expired": 0, "Canceled": 0,
    }


def test_order_failure_counts_distinct_orders_only(caplog: pytest.LogCaptureFixture) -> None:
    """Repeated terminal notifications and interim states must not inflate counts."""
    collector = run_synthetic(SyntheticIdle, [1] * 4).analyzers.trades
    for status in (bt.Order.Rejected, bt.Order.Expired, bt.Order.Rejected):
        order = bt.BuyOrder(simulated=True, price=100., size=1)
        for state in (bt.Order.Submitted, bt.Order.Accepted, bt.Order.Partial, status):
            order.status = state
            collector.notify_order(order)
        collector.notify_order(order.clone())
    assert collector.get_trades() == []
    assert collector.get_order_failure_counts() == {
        "Margin": 0, "Rejected": 2, "Expired": 1, "Canceled": 0,
    }
    warnings = _engine_warnings(caplog)
    assert len(warnings) == 3
    assert sum("Rejected" in msg for msg in warnings) == 2
    assert sum("Expired" in msg for msg in warnings) == 1


def synthetic_engine_feed(monkeypatch):
    idx = pd.date_range("2020-01-02", periods=4, freq="h")
    bars = pd.DataFrame({"open": 100., "high": 100., "low": 100., "close": 100., "volume": 1.}, index=idx)
    monkeypatch.setattr(engine.ParquetFeed, "from_parquet", lambda **kw: bt.feeds.PandasData(dataname=bars))
    monkeypatch.setattr(engine, "_save_trade_csv", lambda *a: None)


@pytest.mark.parametrize("filled", [False, True])
def test_public_run_backtest_registers_callers_lineage_id(monkeypatch, tmp_path, filled):
    import hashlib
    import sqlite3
    from backtest.artifact_schema import LineageContext
    synthetic_engine_feed(monkeypatch)
    artifact = tmp_path / "synthetic.parquet"
    artifact.write_bytes(b"synthetic artifact identity")
    lc = LineageContext(
        run_id="caller-run", hypothesis_hash="synthetic-hash", source_batch_id="synthetic-batch",
        regime_key="v2.regime_holdout", engine_commit="synthetic-engine", current_git_sha="synthetic-current",
        execution_config_path="config/execution.yaml", execution_config_sha256="synthetic-config",
        parquet_data_sha256="synthetic-data", returns_per_bar_path=artifact.name if filled else "",
        returns_per_bar_sha256=hashlib.sha256(artifact.read_bytes()).hexdigest() if filled else "",
        T_obs=3, parent_run_id=None,
    )
    kwargs = {"artifact_dir": tmp_path} if filled else {}
    result = engine.run_backtest(SyntheticIdle, datetime(2020, 1, 2, tzinfo=timezone.utc),
                                 datetime(2020, 1, 3, tzinfo=timezone.utc),
                                 db_path=tmp_path / "runs.db", lineage_context=lc, **kwargs)
    assert result.run_id == lc.run_id
    assert result.positions.index.equals(result.equity_curve.index)
    with sqlite3.connect(tmp_path / "runs.db") as conn:
        assert conn.execute("SELECT run_id FROM runs").fetchone()[0] == lc.run_id


def test_walk_forward_cli_no_registry_completes_without_any_writer(monkeypatch, tmp_path):
    import sys
    synthetic_engine_feed(monkeypatch)
    monkeypatch.setattr(engine, "STRATEGY_REGISTRY", {"audit_idle": SyntheticIdle})
    monkeypatch.setattr(engine, "generate_walk_forward_windows", lambda *a: [
        (date(2020, 1, 1), date(2020, 1, 1), date(2020, 1, 2), date(2020, 1, 2))])
    def forbidden(**kwargs):
        pytest.fail("--no-registry must skip every registry write")
    monkeypatch.setattr(engine, "_write_to_registry", forbidden)
    monkeypatch.setattr(sys, "argv", ["backtest.engine", "--strategy", "audit_idle", "--mode", "walk-forward", "--no-registry"])
    assert engine.main() == 0


@pytest.mark.parametrize("module", ["patha", "pathc", "pathd"])
def test_train_windows_actual_engine_reset_preload_and_terminal_exposure(monkeypatch, module):
    import importlib
    runner = importlib.import_module(f"scripts.{module}_run_verdict")
    dsl = compiled(entry_op=">=", entry_value=0, max_hold=720)._DSL
    def feed(**kwargs):
        idx = pd.date_range(kwargs["fromdate"], kwargs["todate"], freq="h")
        return bt.feeds.PandasData(dataname=pd.DataFrame({
            "open": 100., "high": 100., "low": 100., "close": 100., "volume": 1.}, index=idx))
    monkeypatch.setattr(engine.ParquetFeed, "from_parquet", feed)
    monkeypatch.setattr(engine, "_save_trade_csv", lambda *a: None)
    results = []
    def run(**kwargs):
        idx = pd.date_range(kwargs["start_date"], kwargs["end_date"], freq="h", tz="UTC")
        kwargs["strategy_params"] = {"features_df_override": pd.DataFrame({
            "open_time_utc": idx, "hour_of_day": idx.hour})}
        result = engine.run_backtest(**kwargs)
        results.append(result)
        return result
    windows = [(pd.Timestamp(d), pd.Timestamp(d)) for d in ("2021-12-31", "2023-01-01")]
    floors = runner.compute_train_floors({"H2": dsl}, run, windows)
    assert floors["H2"]["zero_fraction"] == pytest.approx(1 / 24)
    assert floors["H2"]["n_trades"] == 0
    assert all(r.positions.iloc[-1] > 0 for r in results)
    # Indicator-only preload in the excluded year is flat; the first allowed
    # decision cannot fill until the following hourly open.
    second = results[1].positions
    assert second.loc[:"2023-01-01 00:00"].eq(0).all()


@pytest.mark.parametrize("write_registry,has_trades", [(True, True), (True, False), (False, True)])
def test_reused_lineage_id_preserves_existing_run(monkeypatch, tmp_path, write_registry, has_trades):
    import sqlite3
    from backtest.artifact_schema import LineageContext

    class OneTrade(bt.Strategy):
        STRATEGY_NAME = "audit_identity_retry"

        def next(self):
            if has_trades and len(self) == 1:
                self.buy(size=1)
            if has_trades and len(self) == 3:
                self.close()

    prices = [100., 100., 101., 101., 101.]

    def feed(**kwargs):
        idx = pd.date_range("2020-01-02", periods=5, freq="h")
        bars = pd.DataFrame({key: prices for key in ("open", "high", "low", "close")}, index=idx)
        bars["volume"] = 1.
        return bt.feeds.PandasData(dataname=bars)

    monkeypatch.setattr(engine.ParquetFeed, "from_parquet", feed)
    monkeypatch.setattr(engine, "RESULTS_DIR", tmp_path / "results")
    lc = LineageContext(
        run_id="existing-run", hypothesis_hash="synthetic-hash", source_batch_id="synthetic-batch",
        regime_key="v2.regime_holdout", engine_commit="synthetic-engine", current_git_sha="synthetic-current",
        execution_config_path="config/execution.yaml", execution_config_sha256="synthetic-config",
        parquet_data_sha256="synthetic-data", returns_per_bar_path="", returns_per_bar_sha256="",
        T_obs=4, parent_run_id=None,
    )
    kwargs = dict(strategy_cls=OneTrade, start_date=datetime(2020, 1, 2, tzinfo=timezone.utc),
                  end_date=datetime(2020, 1, 3, tzinfo=timezone.utc), db_path=tmp_path / "runs.db",
                  lineage_context=lc, write_registry=write_registry)
    first = engine.run_backtest(**kwargs)
    original = first.trade_csv_path.read_bytes() if has_trades else None
    prices[:] = [200., 200., 201., 201., 201.]
    with pytest.raises(FileExistsError, match="already exists"):
        engine.run_backtest(**kwargs)
    if has_trades:
        assert first.trade_csv_path.read_bytes() == original
    if write_registry:
        with sqlite3.connect(tmp_path / "runs.db") as conn:
            assert conn.execute("SELECT COUNT(*) FROM runs").fetchone()[0] == 1


def test_trade_csv_publication_never_overwrites_existing_identity(monkeypatch, tmp_path):
    monkeypatch.setattr(engine, "RESULTS_DIR", tmp_path)
    path = engine._save_trade_csv("collision", [{"entry_price": 100.}])
    original = path.read_bytes()
    with pytest.raises(FileExistsError):
        engine._save_trade_csv("collision", [{"entry_price": 200.}])
    assert path.read_bytes() == original
    assert list(tmp_path.iterdir()) == [path]
