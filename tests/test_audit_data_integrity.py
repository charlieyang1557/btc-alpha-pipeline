"""Offline adversarial regression coverage for audit D1–D9."""
from datetime import datetime, timezone
import logging
import sys
from unittest.mock import Mock

import numpy as np
import pandas as pd
import pytest

from ingestion import funding_incremental_update as fu
from ingestion import incremental_update as spot
from ingestion import markprice_incremental_update as mp
from ingestion import markprice_reconcile as mr
from ingestion import oi_bulk_download as ob
from ingestion import oi_incremental_update as oi
from ingestion.validators import validate_markprice


def mark_frame(start="2020-01-01", periods=1, price=100.0, source="ccxt_binance"):
    times = pd.date_range(start, periods=periods, freq="h", tz="UTC").as_unit("ms")
    return pd.DataFrame({"open_time_utc": times, "mark_close": price,
                         "index_close": 100.0, "source": pd.array([source] * periods, dtype="string"),
                         "ingested_at_utc": times})


def oi_frame(start="2020-01-01", periods=1, value=100.0):
    frame = mark_frame(start, periods, source="binance_vision")
    return frame.rename(columns={"mark_close": "sum_open_interest", "index_close": "sum_open_interest_value"}).assign(sum_open_interest=value)


@pytest.mark.parametrize("module", [spot, fu, mp, oi])
@pytest.mark.parametrize("via_env", [False, True])
def test_proxy_logs_do_not_expose_credentials(module, via_env, monkeypatch, caplog):
    proxy = "http://audit-user:audit-password@proxy.example:8080/private-secret?token=query-secret#frag-secret"
    exchange = Mock()
    factory = Mock(return_value=exchange)
    monkeypatch.setattr(module.ccxt, "binance", factory)
    if via_env:
        monkeypatch.setenv("CCXT_PROXY", proxy)
    with caplog.at_level(logging.INFO):
        module.create_exchange("binance", proxy=None if via_env else proxy)
    assert factory.call_args.args[0]["proxies"]["https"] == proxy
    for secret in ["audit-user", "audit-password", "private-secret", "query-secret", "frag-secret"]:
        assert secret not in caplog.text
    assert "proxy.example" in caplog.text


@pytest.mark.parametrize("module,arguments", [
    (spot, ["--pair", "ETHUSDT"]), (spot, ["--interval", "5m"]),
    (spot, ["--exchange", "binanceus"]), (fu, ["--exchange", "bybit"]),
    (mp, ["--exchange", "bybit"]), (oi, ["--exchange", "bybit"]),
    (ob, ["--pair", "ETHUSDT", "--start", "2020-01"]),
])
def test_incompatible_dataset_identity_fails_before_io(module, arguments, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["ingestion", *arguments])
    monkeypatch.setattr(pd, "read_parquet", Mock(side_effect=AssertionError("must reject before read")))
    if hasattr(module, "create_exchange"):
        monkeypatch.setattr(module, "create_exchange", Mock(side_effect=AssertionError("network must not run")))
    monkeypatch.setattr(ob, "_download_day", Mock(side_effect=AssertionError("network must not run")))
    with pytest.raises((ValueError, SystemExit)):
        module.main()


@pytest.mark.parametrize("value", [np.nan, np.inf, -np.inf, 0.0, -1.0, "bad"])
@pytest.mark.parametrize("column", ["mark_close", "index_close"])
def test_markprice_validator_rejects_unusable_prices(value, column):
    df = mark_frame()
    df[column] = value
    assert validate_markprice(df)["ok"] is False


@pytest.mark.parametrize("mutation", ["null_pk", "null_ingested", "naive_ingested", "off_hour"])
def test_markprice_validator_rejects_invalid_metadata(mutation):
    df = mark_frame()
    if mutation == "null_pk":
        df.loc[0, "open_time_utc"] = pd.NaT
    elif mutation == "null_ingested":
        df.loc[0, "ingested_at_utc"] = pd.NaT
    elif mutation == "naive_ingested":
        df["ingested_at_utc"] = df["ingested_at_utc"].dt.tz_localize(None)
    else:
        df["open_time_utc"] += pd.Timedelta(minutes=1)
    assert validate_markprice(df)["ok"] is False


def test_funding_normalized_empty_exits_cleanly(tmp_path, monkeypatch):
    canonical, output = tmp_path / "funding.parquet", tmp_path / "update.parquet"
    mark_frame().to_parquet(canonical)
    old = canonical.read_bytes()
    monkeypatch.setattr(fu, "CANONICAL_PATH", canonical)
    monkeypatch.setattr(fu, "UPDATE_PATH", output)
    monkeypatch.setattr(fu, "create_exchange", Mock())
    monkeypatch.setattr(fu, "fetch_all_funding", Mock(return_value=[{"timestamp": 1577836800000, "fundingRate": None}]))
    monkeypatch.setattr(sys, "argv", ["funding"])
    assert fu.main() == 0
    assert not output.exists()
    assert canonical.read_bytes() == old


def test_markprice_drops_open_bar_then_ingests_final_close_once(tmp_path, monkeypatch):
    canonical, output = tmp_path / "mark.parquet", tmp_path / "update.parquet"
    mark_frame("2024-01-01 09:00").to_parquet(canonical)
    monkeypatch.setattr(mp, "CANONICAL_PATH", canonical)
    monkeypatch.setattr(mp, "UPDATE_PATH", output)
    monkeypatch.setattr(mp, "create_exchange", Mock())
    monkeypatch.setattr(sys, "argv", ["mark"])
    clock = Mock(wraps=datetime)
    monkeypatch.setattr(mp, "datetime", clock)
    clock.now.return_value = datetime(2024, 1, 1, 10, 30, tzinfo=timezone.utc)
    t9, t10 = [int(pd.Timestamp(t, tz="UTC").timestamp() * 1000) for t in ["2024-01-01 09:00", "2024-01-01 10:00"]]
    fetch = Mock(return_value=([[t9, 0, 0, 0, 100.1, 0], [t10, 0, 0, 0, 101.0, 0]], [[t9, 0, 0, 0, 100.0, 0], [t10, 0, 0, 0, 100.0, 0]]))
    monkeypatch.setattr(mp, "fetch_all_markprice", fetch)
    assert mp.main() == 0
    first = pd.read_parquet(output)
    assert list(first.open_time_utc) == [pd.Timestamp(t9, unit="ms", tz="UTC")]
    assert fetch.call_args.args[3] == t9  # deliberate one-bar overlap
    clock.now.return_value = datetime(2024, 1, 1, 11, 1, tzinfo=timezone.utc)
    fetch.return_value[0][1][4] = 102.0
    assert mp.main() == 0
    merged, _ = mr.reconcile_markprice(pd.read_parquet(canonical), pd.read_parquet(output))
    assert len(merged) == 2 and merged.open_time_utc.is_unique
    assert merged.mark_close.tolist() == [100.1, 102.0]


def test_markprice_reconcile_rejects_unfinished_bar():
    future = (pd.Timestamp.now(tz="UTC").floor("h") + pd.Timedelta(hours=1)).isoformat()
    with pytest.raises(ValueError, match="closed|partial|unfinished"):
        mr.reconcile_markprice(mark_frame(), mark_frame(future))


def _bulk_context(tmp_path, monkeypatch, *, force=False):
    output = tmp_path / "oi.parquet"
    oi_frame(periods=2).to_parquet(output)
    monkeypatch.setattr(ob, "OUTPUT_PATH", output)
    monkeypatch.setattr(ob, "generate_day_keys", Mock(return_value=["2020-01-01", "2020-01-02"]))
    monkeypatch.setattr(sys, "argv", ["oi", "--start", "2020-01", *(["--force"] if force else [])])
    return output


def test_oi_existing_canonical_requires_explicit_force(tmp_path, monkeypatch):
    output = _bulk_context(tmp_path, monkeypatch)
    before = output.read_bytes()
    download = Mock(return_value=oi_frame())
    monkeypatch.setattr(ob, "_download_day", download)
    assert ob.main() == 1
    download.assert_not_called()
    assert output.read_bytes() == before


@pytest.mark.parametrize("failure", ["missing_day", "invalid", "coverage_loss", "write"])
def test_oi_failed_overwrite_preserves_canonical(tmp_path, monkeypatch, failure):
    output = _bulk_context(tmp_path, monkeypatch, force=True)
    before = output.read_bytes()
    frames = [oi_frame(periods=2), oi_frame("2020-01-02")]
    if failure == "missing_day":
        frames[1] = None
    if failure == "invalid":
        frames[0]["sum_open_interest"] = -1.0
    if failure == "coverage_loss":
        frames[0] = oi_frame(periods=1)
    monkeypatch.setattr(ob, "_download_day", Mock(side_effect=frames))
    if failure == "write":
        def broken_write(self, path, **kwargs):
            from pathlib import Path
            Path(path).write_bytes(b"partial")
            raise OSError("disk full")
        monkeypatch.setattr(pd.DataFrame, "to_parquet", broken_write)
    assert ob.main() == 1
    assert output.read_bytes() == before
    assert not list(tmp_path.glob("*.staging"))


def test_oi_successful_force_archives_previous_bytes(tmp_path, monkeypatch):
    output = _bulk_context(tmp_path, monkeypatch, force=True)
    before = output.read_bytes()
    monkeypatch.setattr(ob, "_download_day", Mock(side_effect=[oi_frame(periods=2), oi_frame("2020-01-02")]))
    assert ob.main() == 0
    assert len(pd.read_parquet(output)) == 3
    assert any(p.read_bytes() == before for p in (tmp_path / "archive").glob("*.parquet"))


def test_ohlcv_failed_write_never_truncates_canonical(tmp_path, monkeypatch):
    from ingestion import reconcile as rec
    from tests.test_reconcile import make_ohlcv_df
    existing, update = tmp_path / "raw.parquet", tmp_path / "update.parquet"
    make_ohlcv_df("2020-01-01", 2).to_parquet(existing)
    make_ohlcv_df("2020-01-02", 2).to_parquet(update)
    before = existing.read_bytes()
    monkeypatch.setattr(rec, "ARCHIVE_DIR", tmp_path / "archive")
    monkeypatch.setattr(rec, "QUALITY_DIR", tmp_path / "quality")
    monkeypatch.setattr(sys, "argv", ["reconcile", "--existing", str(existing), "--new", str(update)])
    def broken_write(self, path, **kwargs):
        from pathlib import Path
        Path(path).write_bytes(b"partial")
        raise OSError("disk full")
    monkeypatch.setattr(pd.DataFrame, "to_parquet", broken_write)
    with pytest.raises(OSError, match="disk full"):
        rec.main()
    assert existing.read_bytes() == before
    assert not list(tmp_path.glob("*.staging"))


def test_utc_formatter_ignores_host_timezone(monkeypatch):
    import time
    from pipeline_utils.logging_utils import UTCFormatter
    previous = __import__("os").environ.get("TZ")
    try:
        monkeypatch.setenv("TZ", "America/Los_Angeles")
        time.tzset()
        record = logging.LogRecord("test", logging.INFO, "", 0, "message", (), None)
        record.created = 0
        formatter = UTCFormatter("%(asctime)s %(message)s", "%Y-%m-%dT%H:%M:%SZ")
        assert formatter.format(record).startswith("1970-01-01T00:00:00Z")
    finally:
        if previous is None:
            monkeypatch.delenv("TZ", raising=False)
        else:
            monkeypatch.setenv("TZ", previous)
        time.tzset()


@pytest.mark.parametrize("module", [spot, fu, mp, oi])
def test_network_error_with_proxy_secret_is_a_clean_cli_failure(tmp_path, monkeypatch, caplog, module):
    canonical = tmp_path / "canonical.parquet"
    mark_frame().to_parquet(canonical)
    monkeypatch.setattr(module, "CANONICAL_PATH", canonical)
    monkeypatch.setattr(module, "create_exchange", Mock(side_effect=module.ccxt.NetworkError("http://name:password@host/?apiKey=raw-secret")))
    monkeypatch.setattr(sys, "argv", ["incremental"])
    assert module.main() == 1
    assert "password" not in caplog.text and "raw-secret" not in caplog.text


def test_oi_default_range_contains_only_completed_days(monkeypatch):
    clock = Mock(wraps=datetime)
    clock.now.return_value = datetime(2024, 2, 10, 12, tzinfo=timezone.utc)
    monkeypatch.setattr(ob, "datetime", clock)
    days = ob.generate_day_keys("2024-02")
    assert days == [f"2024-02-{day:02}" for day in range(1, 10)]


def test_existing_z_formatter_is_corrected_before_ingestion_logs(monkeypatch):
    import os
    import time
    from pipeline_utils.logging_utils import configure_logging
    previous = os.environ.get("TZ")
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s %(message)s", "%Y-%m-%dT%H:%M:%SZ"))
    monkeypatch.setattr(logging.getLogger(), "handlers", [handler])
    try:
        monkeypatch.setenv("TZ", "America/Los_Angeles")
        time.tzset()
        configure_logging("audit.embedded.ingestion")
        record = logging.LogRecord("audit.embedded.ingestion", logging.INFO, "", 0, "message", (), None)
        record.created = 0
        assert handler.format(record).startswith("1970-01-01T00:00:00Z")
    finally:
        if previous is None:
            monkeypatch.delenv("TZ", raising=False)
        else:
            monkeypatch.setenv("TZ", previous)
        time.tzset()
