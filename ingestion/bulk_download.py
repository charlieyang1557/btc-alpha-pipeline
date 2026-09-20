"""
Bulk download historical BTC/USDT 1h klines from Binance Vision.

Downloads monthly ZIP archives from https://data.binance.vision/,
parses CSVs, concatenates, renames columns to match schema, adds
source and ingested_at_utc metadata, runs validators, and saves
to data/raw/btcusdt_1h.parquet.

Usage:
    python -m ingestion.bulk_download --pair BTCUSDT --interval 1h --start 2020-01
    python -m ingestion.bulk_download --pair BTCUSDT --interval 1h --start 2020-01 --end 2024-12
    python -m ingestion.bulk_download --pair BTCUSDT --interval 1h --start 2020-01 --dry-run
"""

from __future__ import annotations

import argparse
import io
import shutil
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import requests

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

from pipeline_utils.logging_utils import configure_logging

logger = configure_logging(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_PATH = PROJECT_ROOT / "data" / "raw" / "btcusdt_1h.parquet"
ARCHIVE_DIR = PROJECT_ROOT / "data" / "raw" / "archive"
QUALITY_DIR = PROJECT_ROOT / "data" / "quality"

BASE_URL = "https://data.binance.vision/data/spot/monthly/klines"

# Binance Vision kline CSV has no header; these are the column names in order
BINANCE_CSV_COLUMNS = [
    "open_time",
    "open",
    "high",
    "low",
    "close",
    "volume",
    "close_time",
    "quote_volume",
    "trade_count",
    "taker_buy_base",
    "taker_buy_quote",
    "ignore",
]

COLUMNS_TO_KEEP = [
    "open_time",
    "open",
    "high",
    "low",
    "close",
    "volume",
    "quote_volume",
    "trade_count",
]

# Known Binance Vision CSV header names (may vary across months).
# Maps known header variants → our canonical column names.
_HEADER_ALIASES: dict[str, str] = {
    "open_time": "open_time",
    "Open time": "open_time",
    "Open Time": "open_time",
    "open": "open",
    "Open": "open",
    "high": "high",
    "High": "high",
    "low": "low",
    "Low": "low",
    "close": "close",
    "Close": "close",
    "volume": "volume",
    "Volume": "volume",
    "close_time": "close_time",
    "Close time": "close_time",
    "Close Time": "close_time",
    "quote_volume": "quote_volume",
    "Quote asset volume": "quote_volume",
    "quote_asset_volume": "quote_volume",
    "trade_count": "trade_count",
    "count": "trade_count",
    "Number of trades": "trade_count",
    "number_of_trades": "trade_count",
    "taker_buy_base": "taker_buy_base",
    "Taker buy base asset volume": "taker_buy_base",
    "taker_buy_base_asset_volume": "taker_buy_base",
    "taker_buy_volume": "taker_buy_base",
    "taker_buy_quote": "taker_buy_quote",
    "Taker buy quote asset volume": "taker_buy_quote",
    "taker_buy_quote_asset_volume": "taker_buy_quote",
    "taker_buy_quote_volume": "taker_buy_quote",
    "ignore": "ignore",
    "Ignore": "ignore",
}

# Range for valid ms-since-epoch timestamps: 2017-01-01 to 2035-01-01
_MIN_VALID_MS = 1_483_228_800_000  # 2017-01-01 00:00 UTC
_MAX_VALID_MS = 2_051_222_400_000  # 2035-01-01 00:00 UTC


def _infer_ts_unit(value: object) -> str | None:
    """Infer timestamp unit (ms, us, ns, s) from a numeric value's magnitude.

    Binance Vision CSVs have historically used milliseconds, but newer
    files (2025+) may use microseconds. This function detects the unit
    by digit count / magnitude:
        10 digits  → seconds
        13 digits  → milliseconds
        16 digits  → microseconds
        19 digits  → nanoseconds

    Args:
        value: A scalar numeric value (int, float, or string).

    Returns:
        "s", "ms", "us", "ns", or None if unrecognizable.
    """
    try:
        v = int(float(str(value)))
    except (ValueError, TypeError, OverflowError):
        return None

    if v <= 0:
        return None

    # Check by range: which unit puts the value in 2017-2035?
    if _MIN_VALID_MS <= v <= _MAX_VALID_MS:
        return "ms"
    if _MIN_VALID_MS * 1_000 <= v <= _MAX_VALID_MS * 1_000:
        return "us"
    if _MIN_VALID_MS * 1_000_000 <= v <= _MAX_VALID_MS * 1_000_000:
        return "ns"
    if _MIN_VALID_MS // 1_000 <= v <= _MAX_VALID_MS // 1_000:
        return "s"
    return None


def _normalize_ts_column(df: pd.DataFrame, col: str) -> pd.DataFrame:
    """Normalize a timestamp column to milliseconds, auto-detecting the unit.

    If the column is already in ms, no change. If in us or ns, divides
    down to ms. Logs the detected unit for transparency.

    Args:
        df: DataFrame containing the timestamp column.
        col: Column name to normalize.

    Returns:
        DataFrame with the column normalized to ms.
    """
    if col not in df.columns or len(df) == 0:
        return df

    sample = df[col].iloc[0]
    unit = _infer_ts_unit(sample)

    if unit is None:
        logger.warning(
            "Cannot infer timestamp unit for %s (sample=%s)", col, sample
        )
        return df

    if unit == "ms":
        return df  # already correct
    elif unit == "us":
        logger.info("  %s is in microseconds, converting to ms", col)
        df[col] = df[col] // 1_000
    elif unit == "ns":
        logger.info("  %s is in nanoseconds, converting to ms", col)
        df[col] = df[col] // 1_000_000
    elif unit == "s":
        logger.info("  %s is in seconds, converting to ms", col)
        df[col] = df[col] * 1_000

    return df


def _looks_like_epoch_timestamp(value: object) -> bool:
    """Check if a value looks like an epoch timestamp in any supported unit.

    Args:
        value: A scalar value from a DataFrame cell.

    Returns:
        True if value resolves to a valid timestamp in s, ms, us, or ns.
    """
    return _infer_ts_unit(value) is not None


def _map_header_columns(raw_columns: list[str]) -> dict[str, str] | None:
    """Try to map CSV header names to our canonical column names.

    Args:
        raw_columns: Column names as read from the CSV header.

    Returns:
        Rename dict {raw_name: canonical_name}, or None if mapping failed
        (fewer than 8 of our required columns matched).
    """
    rename_map = {}
    for col in raw_columns:
        col_stripped = col.strip()
        if col_stripped in _HEADER_ALIASES:
            rename_map[col] = _HEADER_ALIASES[col_stripped]
    # Require at least the 8 columns we keep
    mapped_targets = set(rename_map.values())
    required = {"open_time", "open", "high", "low", "close", "volume",
                "quote_volume", "trade_count"}
    if required.issubset(mapped_targets):
        return rename_map
    return None


def _find_timestamp_column(df: pd.DataFrame) -> str | None:
    """Auto-detect which column contains epoch timestamps (any unit).

    Checks the first row of each column for values that look like
    epoch timestamps in s, ms, us, or ns.

    Args:
        df: Raw DataFrame to inspect.

    Returns:
        Column name containing timestamps, or None.
    """
    if len(df) == 0:
        return None
    first_row = df.iloc[0]
    for col in df.columns:
        if _looks_like_epoch_timestamp(first_row[col]):
            return col
    return None


def generate_month_keys(start: str, end: str | None = None) -> list[str]:
    """Generate list of YYYY-MM month strings from start to end.

    Args:
        start: Start month in YYYY-MM format (e.g. "2020-01").
        end: End month in YYYY-MM format. If None, uses current month.

    Returns:
        List of month strings in YYYY-MM format.
    """
    start_year, start_month = map(int, start.split("-"))
    if end:
        end_year, end_month = map(int, end.split("-"))
    else:
        now = datetime.now(timezone.utc)
        end_year = now.year
        end_month = now.month

    months: list[str] = []
    year, month = start_year, start_month
    while (year, month) <= (end_year, end_month):
        months.append(f"{year:04d}-{month:02d}")
        month += 1
        if month > 12:
            month = 1
            year += 1
    return months


def download_month(pair: str, interval: str, month_key: str) -> pd.DataFrame | None:
    """Download and parse a single monthly kline ZIP from Binance Vision.

    Args:
        pair: Trading pair (e.g. "BTCUSDT").
        interval: Candle interval (e.g. "1h").
        month_key: Month in YYYY-MM format.

    Returns:
        DataFrame with parsed kline data, or None if the month is not available.
    """
    filename = f"{pair}-{interval}-{month_key}.zip"
    url = f"{BASE_URL}/{pair}/{interval}/{filename}"

    logger.info("Downloading %s ...", url)
    try:
        resp = requests.get(url, timeout=60)
    except requests.RequestException as e:
        logger.warning("Network error downloading %s: %s", month_key, e)
        return None

    if resp.status_code == 404:
        logger.warning("Month %s not available (404), skipping", month_key)
        return None
    if resp.status_code != 200:
        logger.warning("HTTP %d for %s, skipping", resp.status_code, month_key)
        return None

    try:
        with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
            csv_names = [n for n in zf.namelist() if n.endswith(".csv")]
            if not csv_names:
                logger.warning("No CSV found in %s", filename)
                return None

            with zf.open(csv_names[0]) as csv_file:
                # Some Binance Vision CSVs have a header row, others don't.
                # Peek at the first line to detect which format we have.
                first_line = csv_file.readline().decode("utf-8", errors="replace")
                csv_file.seek(0)

                first_field = first_line.strip().split(",")[0]
                has_header = not first_field.replace(".", "").replace("-", "").isdigit()

                if has_header:
                    df = pd.read_csv(csv_file, header=0)
                    # Try name-based mapping first (robust to column reordering)
                    header_map = _map_header_columns(list(df.columns))
                    if header_map:
                        df = df.rename(columns=header_map)
                        logger.debug("  Mapped columns by name for %s", month_key)
                    else:
                        # Fallback: positional rename
                        logger.debug(
                            "  Header name mapping failed for %s, "
                            "falling back to positional (columns: %s)",
                            month_key, list(df.columns),
                        )
                        df.columns = BINANCE_CSV_COLUMNS[: len(df.columns)]
                else:
                    # Count fields in the first data line to handle
                    # CSVs with more columns than our schema expects
                    n_fields = len(first_line.strip().split(","))
                    if n_fields > len(BINANCE_CSV_COLUMNS):
                        # Extra trailing columns — read all, then drop extras
                        col_names = BINANCE_CSV_COLUMNS + [
                            f"_extra_{i}" for i in range(n_fields - len(BINANCE_CSV_COLUMNS))
                        ]
                    else:
                        col_names = BINANCE_CSV_COLUMNS[:n_fields]
                    df = pd.read_csv(csv_file, header=None, names=col_names)

                # Force timestamp columns to int64 to prevent
                # float64 precision loss on large ms-epoch values
                for col in ["open_time", "close_time"]:
                    if col in df.columns:
                        df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")

                # Sanity check: verify open_time contains valid epoch timestamps.
                # If not, try to auto-detect which column has the timestamps.
                if "open_time" in df.columns and len(df) > 0:
                    sample = df["open_time"].iloc[0]
                    if not _looks_like_epoch_timestamp(sample):
                        logger.warning(
                            "  %s: open_time value %s is not a valid epoch timestamp, "
                            "scanning columns ...",
                            month_key, sample,
                        )
                        ts_col = _find_timestamp_column(df)
                        if ts_col and ts_col != "open_time":
                            logger.warning(
                                "  %s: found timestamps in column '%s', swapping",
                                month_key, ts_col,
                            )
                            df["open_time"], df[ts_col] = (
                                df[ts_col].copy(),
                                df["open_time"].copy(),
                            )
                            df["open_time"] = pd.to_numeric(
                                df["open_time"], errors="coerce"
                            ).astype("Int64")
                        else:
                            logger.warning(
                                "  %s: could not find timestamp column, "
                                "data may be misaligned (columns: %s)",
                                month_key, list(df.columns),
                            )

                # Normalize timestamp units (us/ns/s → ms).
                # Binance Vision CSVs from 2025+ use microseconds instead
                # of milliseconds. This must happen before process_dataframe()
                # which assumes ms.
                df = _normalize_ts_column(df, "open_time")
                df = _normalize_ts_column(df, "close_time")
    except (zipfile.BadZipFile, Exception) as e:
        logger.warning("Error parsing %s: %s", filename, e)
        return None

    logger.info("  Parsed %d rows for %s", len(df), month_key)
    return df


def process_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Transform raw Binance CSV data to match the project schema.

    Keeps only required columns, renames open_time to open_time_utc,
    converts ms timestamps to timezone-aware UTC datetimes, adds
    source and ingested_at_utc metadata columns.

    Args:
        df: Raw concatenated DataFrame from Binance Vision CSVs.

    Returns:
        Processed DataFrame matching config/schemas.yaml.
    """
    # Keep only required columns
    df = df[COLUMNS_TO_KEEP].copy()

    # Rename open_time → open_time_utc
    df = df.rename(columns={"open_time": "open_time_utc"})

    # Convert ms timestamp to timezone-aware UTC datetime
    df["open_time_utc"] = pd.to_datetime(df["open_time_utc"], unit="ms", utc=True)

    # Sanity check: all timestamps must be in a reasonable range (2017-2035).
    # Bad column alignment or wrong unit produces years like 58217.
    min_valid = pd.Timestamp("2017-01-01", tz="UTC")
    max_valid = pd.Timestamp("2035-01-01", tz="UTC")
    bad_mask = (df["open_time_utc"] < min_valid) | (df["open_time_utc"] > max_valid)
    n_bad = int(bad_mask.sum())
    if n_bad > 0:
        # Log sample of bad values to help diagnose column alignment issues
        bad_samples = df.loc[bad_mask, "open_time_utc"].head(5)
        logger.error(
            "DROPPING %d of %d rows with out-of-range timestamps. "
            "Sample bad values: %s. "
            "This likely indicates a CSV column alignment or unit problem.",
            n_bad, len(df), list(bad_samples),
        )
        df = df[~bad_mask].reset_index(drop=True)

    # Ensure correct dtypes
    for col in ["open", "high", "low", "close", "volume", "quote_volume"]:
        df[col] = df[col].astype("float64")
    df["trade_count"] = df["trade_count"].astype("int64")

    # Enforce ms resolution on open_time_utc per schemas.yaml
    df["open_time_utc"] = df["open_time_utc"].astype("datetime64[ms, UTC]")

    # Add metadata columns with schema-compliant dtypes
    df["source"] = pd.array(["binance_vision"] * len(df), dtype="string")
    df["ingested_at_utc"] = pd.Timestamp.now(tz="UTC").floor("ms")
    df["ingested_at_utc"] = df["ingested_at_utc"].astype("datetime64[ms, UTC]")

    # Sort by primary key
    df = df.sort_values("open_time_utc").reset_index(drop=True)

    # Deduplicate (shouldn't happen but safety net)
    before = len(df)
    df = df.drop_duplicates(subset=["open_time_utc"], keep="first").reset_index(drop=True)
    after = len(df)
    if before != after:
        logger.warning("Removed %d duplicate rows", before - after)

    return df


def main() -> int:
    """CLI entry point for bulk download.

    Returns:
        Exit code: 0 on success, 1 on validation failure.
    """
    parser = argparse.ArgumentParser(description="Bulk download OHLCV data from Binance Vision")
    parser.add_argument("--pair", type=str, default="BTCUSDT", help="Trading pair")
    parser.add_argument("--interval", type=str, default="1h", help="Candle interval")
    parser.add_argument("--start", type=str, required=True, help="Start month (YYYY-MM)")
    parser.add_argument("--end", type=str, default=None, help="End month (YYYY-MM), default=now")
    parser.add_argument("--dry-run", action="store_true", help="List months but don't download")
    parser.add_argument(
        "--output", type=str, default=str(OUTPUT_PATH), help="Output parquet path"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help=(
            "Override the CLAUDE.md rule that only reconcile.py modifies "
            "the canonical dataset. Use only for explicit re-bootstrap; "
            "the existing canonical is archived to data/raw/archive/ before "
            "overwrite. Normal updates should use incremental_update.py + "
            "reconcile.py."
        ),
    )
    args = parser.parse_args()

    if args.pair != "BTCUSDT" or getattr(args, "interval", "1h") != "1h" or getattr(args, "exchange", "binance") != "binance":
        raise ValueError("This dataset supports only BTCUSDT, 1h, Binance global")

    month_keys = generate_month_keys(args.start, args.end)
    logger.info("Will download %d months: %s to %s", len(month_keys), month_keys[0], month_keys[-1])

    if args.dry_run:
        for mk in month_keys:
            print(f"  Would download: {args.pair}/{args.interval}/{mk}")
        return 0

    # Download all months
    all_dfs: list[pd.DataFrame] = []
    for mk in month_keys:
        df = download_month(args.pair, args.interval, mk)
        if df is not None:
            all_dfs.append(df)

    if not all_dfs:
        logger.error("No data downloaded")
        return 1

    logger.info("Concatenating %d monthly DataFrames ...", len(all_dfs))
    raw_df = pd.concat(all_dfs, ignore_index=True)
    logger.info("Total raw rows: %d", len(raw_df))

    # Process to match schema
    df = process_dataframe(raw_df)
    logger.info("Processed rows: %d", len(df))
    logger.info(
        "Date range: %s to %s",
        df["open_time_utc"].iloc[0],
        df["open_time_utc"].iloc[-1],
    )

    # Run validators
    from ingestion.validators import save_report, validate_ohlcv

    report = validate_ohlcv(df)
    report["file_checked"] = str(args.output)

    logger.info("Validation status: %s", report["overall_status"])
    for check_name, result in report["checks"].items():
        status = result.get("passed", None)
        count = result.get("count", None)
        if status is not None:
            logger.info("  %-25s %s", check_name, "PASS" if status else "FAIL/WARN")
        elif count is not None:
            logger.info("  %-25s %d flagged", check_name, count)

    # Save validation report (always, even on failure)
    QUALITY_DIR.mkdir(parents=True, exist_ok=True)
    save_report(report, QUALITY_DIR, prefix="bulk_validation")

    # Block write on fatal validation failure
    if report["overall_status"] == "FAIL":
        logger.error("Validation FAILED — refusing to write parquet. Review quality report.")
        return 1

    # Save parquet only after validation passes.
    # Canonical-write protection per CLAUDE.md ("Raw data is NEVER modified
    # by any process other than reconcile.py"): if the output path already
    # exists, refuse to overwrite unless --force is explicitly set; if
    # --force is set with an existing canonical, archive the existing file
    # before atomic-promote of the new one. All paths use staging-then-
    # atomic-rename for safety against mid-write crash.
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if output_path.exists() and not args.force:
        logger.error(
            "Refusing to overwrite existing canonical file: %s. "
            "Per CLAUDE.md, only reconcile.py modifies the canonical "
            "dataset. For normal updates, use:\n"
            "  python -m ingestion.incremental_update --pair %s --interval %s\n"
            "  python -m ingestion.reconcile --existing %s --new %s\n"
            "If you genuinely need to re-bootstrap (e.g. data corruption "
            "recovery), re-run with --force; the existing canonical will "
            "be archived to %s/ before overwrite.",
            output_path,
            args.pair,
            args.interval,
            output_path,
            output_path.with_suffix(".update.parquet"),
            ARCHIVE_DIR,
        )
        return 1

    if output_path.exists() and args.force:
        # Override case: user is explicitly overriding the CLAUDE.md rule.
        # Archive the existing canonical to data/raw/archive/ before
        # overwrite. Mirrors the archive_file() pattern in reconcile.py.
        ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        archive_name = f"{output_path.stem}_{timestamp}{output_path.suffix}"
        archive_path = ARCHIVE_DIR / archive_name
        shutil.copy2(output_path, archive_path)
        logger.warning(
            "--force override: existing canonical %s archived to %s. "
            "This bypasses the CLAUDE.md rule that only reconcile.py "
            "modifies the canonical dataset; the archive is the recovery "
            "path if the override turns out to have been a mistake.",
            output_path,
            archive_path,
        )

    # Atomic-promote: write to staging path, then rename to canonical.
    # Path.replace() is atomic on POSIX when source and destination are on
    # the same filesystem (which they are, both under data/raw/).
    staging_path = output_path.with_suffix(output_path.suffix + ".staging")
    df.to_parquet(staging_path, engine="pyarrow", index=False)
    staging_path.replace(output_path)
    logger.info("Saved %d rows to %s", len(df), output_path)

    return 0


if __name__ == "__main__":
    sys.exit(main())
