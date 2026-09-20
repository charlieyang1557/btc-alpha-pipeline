"""Reconcile existing and new mark-price data into the canonical parquet.

Mirrors ingestion/funding_reconcile.py for the 1h mark-price series:
1. Archive the current canonical mark-price file (copy, before overwrite).
2. Load existing + new DataFrames.
3. Concatenate, sort, deduplicate on open_time_utc (prefer binance_vision).
4. Validate the merged result via validate_markprice.
5. Save as the new canonical mark-price file.

Mark-price is a distinct file from OHLCV and funding, so there is no
cross-venue OHLCV interaction here — only binance_vision (bulk) and
ccxt_binance (incremental) ever appear, and the source priority resolves
any PK conflict.

Usage:
    python -m ingestion.markprice_reconcile --existing data/raw/btcusdt_markprice_1h.parquet --new data/raw/btcusdt_markprice_1h_update.parquet
    python -m ingestion.markprice_reconcile --existing data/raw/btcusdt_markprice_1h.parquet --new data/raw/btcusdt_markprice_1h_update.parquet --dry-run
"""

from __future__ import annotations

import argparse
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from ingestion.validators import save_report, validate_markprice

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

from pipeline_utils.logging_utils import configure_logging

logger = configure_logging(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ARCHIVE_DIR = PROJECT_ROOT / "data" / "raw" / "archive"
QUALITY_DIR = PROJECT_ROOT / "data" / "quality"

# Source priority for deduplication. Lower number = preferred.
# "binance_vision" is the bulk historical archive (ground truth).
# "ccxt_binance" is the live incremental Binance global API.
SOURCE_PRIORITY = {"binance_vision": 0, "ccxt_binance": 1}


def archive_file(file_path: Path, archive_dir: Path | None = None) -> Path | None:
    """Archive the current canonical mark-price file before overwriting.

    Creates a timestamped copy in `archive_dir` (default data/raw/archive/).

    Args:
        file_path: Path to the canonical mark-price parquet file.
        archive_dir: Directory to write the timestamped snapshot to.

    Returns:
        Path to the archived file, or None if source doesn't exist.
    """
    if not file_path.exists():
        logger.warning("No file to archive: %s", file_path)
        return None

    archive_dir = ARCHIVE_DIR if archive_dir is None else archive_dir
    archive_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    archive_name = f"{file_path.stem}_{timestamp}{file_path.suffix}"
    archive_path = archive_dir / archive_name

    # Copy (not move) — keep the original until merge succeeds.
    shutil.copy2(file_path, archive_path)
    logger.info("Archived %s -> %s", file_path.name, archive_path)
    return archive_path


def reconcile_markprice(
    existing_df: pd.DataFrame,
    new_df: pd.DataFrame,
) -> tuple[pd.DataFrame, dict]:
    """Merge existing and new mark-price data with source-priority deduplication.

    Args:
        existing_df: Current canonical mark-price DataFrame.
        new_df: New rows to merge in.

    Returns:
        Tuple of (merged DataFrame, stats dict). Output PK is unique + sorted.
    """
    # Capture one UTC cutoff for both inputs; never promote unfinished closes.
    cutoff = pd.Timestamp(datetime.now(timezone.utc))
    for label, frame in (("existing", existing_df), ("incoming", new_df)):
        report = validate_markprice(frame)
        if not report["ok"]:
            raise ValueError(f"Invalid {label} markprice data: {report['errors']}")
        if (frame["open_time_utc"] + pd.Timedelta(hours=1) > cutoff).any():
            raise ValueError(f"{label} markprice contains an unfinished/partial candle; only closed bars can reconcile")
    rows_before = len(existing_df)
    rows_new = len(new_df)

    combined = pd.concat([existing_df.assign(_incoming=0), new_df.assign(_incoming=1)], ignore_index=True)
    combined = combined.sort_values("open_time_utc").reset_index(drop=True)

    # Deduplicate on open_time_utc, keeping binance_vision over ccxt_binance.
    combined["_source_priority"] = combined["source"].map(SOURCE_PRIORITY).fillna(99)
    combined = combined.sort_values(
        ["open_time_utc", "_source_priority", "_incoming"], ascending=[True, True, False], kind="stable"
    ).reset_index(drop=True)
    combined = combined.drop_duplicates(subset=["open_time_utc"], keep="first")
    combined = combined.drop(columns=["_source_priority", "_incoming"])
    combined = combined.sort_values("open_time_utc").reset_index(drop=True)

    rows_deduped = rows_before + rows_new - len(combined)

    stats = {
        "rows_before": rows_before,
        "rows_new": rows_new,
        "rows_deduped": rows_deduped,
        "rows_after": len(combined),
    }
    return combined, stats


def main() -> int:
    """CLI entry point for mark-price reconciliation.

    Returns:
        Exit code: 0 on success, 1 on failure.
    """
    parser = argparse.ArgumentParser(description="Reconcile existing and new mark-price data")
    parser.add_argument(
        "--existing", type=str, required=True, help="Path to existing canonical mark-price parquet"
    )
    parser.add_argument("--new", type=str, required=True, help="Path to new mark-price data parquet")
    parser.add_argument("--dry-run", action="store_true", help="Show stats but don't save")
    args = parser.parse_args()

    existing_path = Path(args.existing)
    new_path = Path(args.new)

    if not existing_path.exists():
        logger.error("Existing file not found: %s", existing_path)
        return 1
    if not new_path.exists():
        logger.error("New file not found: %s", new_path)
        return 1

    logger.info("Loading existing: %s", existing_path)
    existing_df = pd.read_parquet(existing_path)
    logger.info("  Existing rows: %d", len(existing_df))

    logger.info("Loading new: %s", new_path)
    new_df = pd.read_parquet(new_path)
    logger.info("  New rows: %d", len(new_df))

    try:
        merged_df, stats = reconcile_markprice(existing_df, new_df)
    except ValueError as exc:
        logger.error("Refusing markprice reconciliation: %s", exc)
        return 1

    logger.info("Reconciliation stats:")
    logger.info("  Rows before:  %d", stats["rows_before"])
    logger.info("  Rows new:     %d", stats["rows_new"])
    logger.info("  Rows deduped: %d", stats["rows_deduped"])
    logger.info("  Rows after:   %d", stats["rows_after"])

    report = validate_markprice(merged_df)
    report["file_checked"] = str(existing_path)
    logger.info("Validation ok: %s", report["ok"])
    for err in report["errors"]:
        logger.error("  ERROR: %s", err)
    for warn in report["warnings"]:
        logger.warning("  WARN: %s", warn)

    QUALITY_DIR.mkdir(parents=True, exist_ok=True)
    save_report(report, QUALITY_DIR, prefix="markprice_reconcile_validation")

    if args.dry_run:
        logger.info("Dry run — not saving")
        return 0

    if not report["ok"]:
        logger.error(
            "Merged data FAILED validation — refusing to overwrite canonical file. "
            "Review quality report."
        )
        return 1

    # Archive current file only after validation passes.
    archive_file(existing_path)

    # Atomic-promote: write to staging, then rename (mirrors funding_reconcile).
    staging_path = existing_path.with_suffix(existing_path.suffix + ".staging")
    merged_df.to_parquet(staging_path, engine="pyarrow", index=False)
    staging_path.replace(existing_path)
    logger.info("Saved %d rows to %s", len(merged_df), existing_path)

    return 0


if __name__ == "__main__":
    sys.exit(main())
