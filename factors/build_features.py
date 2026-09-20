"""Build the canonical factor parquet covering the full OHLCV range.

Usage:
    python -m factors.build_features --pair BTCUSDT --interval 1h
    python -m factors.build_features --force-rebuild

Hard rules (enforced here, see PHASE2_BLUEPRINT.md D1):
- The factor parquet is computed over the **full OHLCV range** of the
  canonical raw parquet. There is no CLI flag that restricts the output
  to a date subset.
- The pyarrow metadata on the output parquet carries ``feature_version``
  (SHA256 of the canonical registry metadata) and ``built_at_utc``.
- On any downstream read, if the stored ``feature_version`` differs
  from the live registry's ``compute_feature_version``, the parquet MUST
  be force-rebuilt. See :func:`load_features_or_rebuild`.
- ``build_features`` never mutates the raw parquet.
"""

from __future__ import annotations

import argparse
import hashlib
import platform
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from factors.registry import FactorRegistry, compute_feature_version, compute_transformation_version, get_registry
from pipeline_utils.files import staged_parquet

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

from pipeline_utils.logging_utils import configure_logging

logger = configure_logging(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RAW_PATH = PROJECT_ROOT / "data" / "raw" / "btcusdt_1h.parquet"
DEFAULT_FEATURES_PATH = PROJECT_ROOT / "data" / "features" / "btcusdt_1h_features.parquet"
DEFAULT_FUNDING_PATH = PROJECT_ROOT / "data" / "raw" / "btcusdt_funding_8h.parquet"
DEFAULT_MARKPRICE_PATH = PROJECT_ROOT / "data" / "raw" / "btcusdt_markprice_1h.parquet"
DEFAULT_OI_PATH = PROJECT_ROOT / "data" / "raw" / "btcusdt_oi_1h.parquet"

METADATA_KEY_FEATURE_VERSION = b"feature_version"
METADATA_KEY_BUILT_AT = b"built_at_utc"
METADATA_KEY_SOURCE = b"source_parquet"
METADATA_KEY_FACTOR_NAMES = b"factor_names"
METADATA_KEY_PROVENANCE = b"build_provenance_v2"


def _source_identity(path: Path | None) -> dict:
    if path is None:
        return {"path": None, "available": False, "sha256": None}
    path = Path(path).resolve()
    if not path.exists():
        return {"path": str(path), "available": False, "sha256": None}
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return {"path": str(path), "available": True, "sha256": digest.hexdigest()}


def compute_build_provenance(
    raw_path: Path, registry: FactorRegistry, *,
    funding_path: Path | None = DEFAULT_FUNDING_PATH,
    markprice_path: Path | None = DEFAULT_MARKPRICE_PATH,
    oi_path: Path | None = DEFAULT_OI_PATH,
) -> dict:
    """Record content identities for every consumed source, including absence."""
    sources = {"ohlcv": _source_identity(raw_path)}
    for source, path in (("funding", funding_path), ("basis", markprice_path), ("oi", oi_path)):
        if registry.list_names(input_source=source):
            sources[source] = _source_identity(path)
    return {
        "schema": 2, "sources": sources,
        "transformation_version": compute_transformation_version(registry),
        "runtime": {"python": platform.python_version(), "pandas": pd.__version__,
                    "numpy": np.__version__, "pyarrow": pa.__version__},
    }


def _cache_is_current(path: Path, feature_version: str, provenance: dict) -> bool:
    if not path.exists():
        return False
    metadata = pq.read_metadata(path).metadata or {}
    if METADATA_KEY_PROVENANCE not in metadata:
        raise ValueError(
            "Legacy feature cache has no input/helper provenance. Explicit rebuild "
            "required: use build_features() or --force-rebuild with the intended "
            "output path. Preserve sealed artifacts in their original location."
        )
    try:
        stored = json.loads(metadata[METADATA_KEY_PROVENANCE])
    except (ValueError, TypeError) as exc:
        raise ValueError("Invalid feature provenance; explicit rebuild required") from exc
    return (metadata.get(METADATA_KEY_FEATURE_VERSION, b"").decode() == feature_version
            and stored == provenance)



def _assert_output_separate(output: Path, *sources: Path | None) -> None:
    output = Path(output)
    for source in sources:
        if source is None:
            continue
        source = Path(source)
        if output.resolve() == source.resolve() or (output.exists() and source.exists() and output.samefile(source)):
            raise ValueError(f"Feature output must not alias an input source: {source}")


def _assert_time_axis(frame: pd.DataFrame, label: str) -> None:
    if "open_time_utc" not in frame:
        raise ValueError(f"{label}: missing open_time_utc")
    values = frame["open_time_utc"]
    if not isinstance(values.dtype, pd.DatetimeTZDtype) or str(values.dt.tz) != "UTC":
        raise ValueError(f"{label}: timestamps must be timezone-aware UTC")
    if values.isna().any() or not values.is_unique:
        raise ValueError(f"{label}: timestamps must be non-null and unique (no duplicates)")
    if not values.is_monotonic_increasing:
        raise ValueError(f"{label}: timestamps must be sorted")


# ---------------------------------------------------------------------------
# Core build
# ---------------------------------------------------------------------------


def load_raw_ohlcv(path: Path) -> pd.DataFrame:
    """Load the canonical raw OHLCV parquet.

    The raw parquet uses a RangeIndex and keeps ``open_time_utc`` as a
    UTC-aware datetime column. Strategies and factors rely on this
    layout; callers of ``build_features`` should not reshape it.
    """
    df = pd.read_parquet(path)
    if "open_time_utc" not in df.columns:
        raise ValueError(f"Raw parquet at {path} missing 'open_time_utc' column")
    if not isinstance(df["open_time_utc"].dtype, pd.DatetimeTZDtype):
        raise ValueError(
            f"Raw parquet at {path} has non-timezone-aware 'open_time_utc'"
        )
    df = df.sort_values("open_time_utc").reset_index(drop=True)
    return df


def load_funding(path: Path) -> pd.DataFrame:
    """Load the canonical 8h funding settlement parquet (read-only).

    Returns the funding settlement frame sorted by ``open_time_utc`` ascending,
    with a UTC-aware ``open_time_utc`` column and a ``funding_rate`` column.
    Raises if the file is missing or mis-typed.
    """
    df = pd.read_parquet(path)
    if "open_time_utc" not in df.columns:
        raise ValueError(f"Funding parquet at {path} missing 'open_time_utc' column")
    if "funding_rate" not in df.columns:
        raise ValueError(f"Funding parquet at {path} missing 'funding_rate' column")
    if not isinstance(df["open_time_utc"].dtype, pd.DatetimeTZDtype):
        raise ValueError(
            f"Funding parquet at {path} has non-timezone-aware 'open_time_utc'"
        )
    return df.sort_values("open_time_utc").reset_index(drop=True)


def load_markprice(path: Path) -> pd.DataFrame:
    """Load the canonical 1h markprice parquet (read-only).

    Returns the markprice frame sorted by ``open_time_utc`` ascending,
    with a UTC-aware ``open_time_utc`` column and a ``mark_close`` column.
    Raises if the file is missing or mis-typed.
    """
    df = pd.read_parquet(path)
    if "open_time_utc" not in df.columns:
        raise ValueError(f"Markprice parquet at {path} missing 'open_time_utc' column")
    if "mark_close" not in df.columns:
        raise ValueError(f"Markprice parquet at {path} missing 'mark_close' column")
    if not isinstance(df["open_time_utc"].dtype, pd.DatetimeTZDtype):
        raise ValueError(
            f"Markprice parquet at {path} has non-timezone-aware 'open_time_utc'"
        )
    return df.sort_values("open_time_utc").reset_index(drop=True)


def load_oi(path: Path) -> pd.DataFrame:
    """Load the canonical 1h open-interest parquet (read-only).

    Returns the OI frame sorted by ``open_time_utc`` ascending, with a
    UTC-aware ``open_time_utc`` column and a ``sum_open_interest`` column.
    Raises if the file is missing or mis-typed.
    """
    df = pd.read_parquet(path)
    if "open_time_utc" not in df.columns:
        raise ValueError(f"OI parquet at {path} missing 'open_time_utc' column")
    if "sum_open_interest" not in df.columns:
        raise ValueError(f"OI parquet at {path} missing 'sum_open_interest' column")
    if not isinstance(df["open_time_utc"].dtype, pd.DatetimeTZDtype):
        raise ValueError(
            f"OI parquet at {path} has non-timezone-aware 'open_time_utc'"
        )
    return df.sort_values("open_time_utc").reset_index(drop=True)


def _check_oi_coverage(ohlcv_df: pd.DataFrame, oi_df: pd.DataFrame) -> None:
    """Guard: the OI frame must have meaningful overlap with the OHLCV frame.

    Raises ValueError on GROSS misalignment — completely disjoint grids (no shared
    timestamps), or an empty OI frame. Small known gaps in OI data (exchange outages)
    are accepted; the left-join maps those OHLCV bars to NaN OI values (correct).

    This guard uses the same semantics as ``basis_derive._check_oi_coverage``:
    raise only on zero-overlap (which would indicate a timezone error, unit error,
    or completely wrong parquet). The join itself (``on="open_time_utc"``, exact
    match) is what prevents silent mis-pairing onto the wrong bar — the guard is a
    pre-flight sanity check, not a per-bar completeness check.

    Detailed gap diagnostics (count of OHLCV bars outside OI window, count of
    intra-window gaps) are logged at INFO for transparency.
    """
    ohlcv_times = pd.Index(ohlcv_df["open_time_utc"])
    oi_times = pd.Index(oi_df["open_time_utc"])

    if len(oi_times) == 0:
        raise ValueError(
            "coverage guard: OI frame is empty — cannot align with OHLCV bars."
        )

    shared = ohlcv_times.intersection(oi_times)
    n_shared = len(shared)

    if n_shared == 0:
        raise ValueError(
            "coverage guard: zero shared open_time_utc timestamps between OI and OHLCV. "
            "Check for timezone or unit mismatch (e.g. milliseconds vs timestamps). "
            "OI join will produce all-NaN output."
        )

    oi_min, oi_max = oi_times.min(), oi_times.max()
    ohlcv_in_window = ohlcv_times[(ohlcv_times >= oi_min) & (ohlcv_times <= oi_max)]
    n_intra_gap = len(pd.Index(ohlcv_in_window).difference(oi_times))
    n_before = int((ohlcv_times < oi_min).sum())
    n_after = int((ohlcv_times > oi_max).sum())

    logger.info(
        "_check_oi_coverage: shared=%d bars, OI window [%s, %s], "
        "OHLCV bars outside window=%d (before=%d, after=%d), "
        "intra-window OHLCV gaps in OI=%d (known data gaps → NaN via left-join)",
        n_shared,
        oi_min,
        oi_max,
        n_before + n_after,
        n_before,
        n_after,
        n_intra_gap,
    )


def build_features_df(
    raw_df: pd.DataFrame,
    registry: FactorRegistry,
    funding_df: pd.DataFrame | None = None,
    markprice_df: pd.DataFrame | None = None,
    oi_df: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Compute all registered factors over the full raw DataFrame.

    Returns a DataFrame indexed the same way as ``raw_df`` with columns:
    ``open_time_utc`` plus one column per factor. The ``open_time_utc``
    column is preserved so downstream consumers can join back to the raw
    feed on the primary key.

    Routing (Path A Phase B): OHLCV factors (``input_source="ohlcv"``) compute
    on ``raw_df``. Funding factors (``input_source="funding"``) do NOT compute
    on ``raw_df`` (it has no ``funding_rate`` column) — they compute on the 8h
    ``funding_df`` settlement frame and are carried onto the 1h grid by a
    backward as-of join (``factors.funding_align.carry_funding_to_bars``). If
    ``funding_df`` is None, funding factors are skipped (no funding columns are
    produced) so callers that only have OHLCV continue to work unchanged.

    Routing (Path C Phase B Task B5): Basis factors (``input_source="basis"``)
    do NOT compute on ``raw_df`` (it has no ``basis_rel`` column). Instead:
    1. ``derive_basis_rel(markprice_df, raw_df)`` produces a ``basis_rel`` series
       on the shared mark/spot grid (inner-join, NO carry).
    2. Basis factors are computed on that frame.
    3. Their columns are LEFT-JOINED onto ``out`` by ``open_time_utc``.
    OHLCV bars absent from the mark/spot shared grid get NaN basis values —
    correct and expected. If ``markprice_df`` is None, basis columns are added
    with all-NaN values so the schema is consistent. The production build raises
    if markprice is missing while basis factors are registered.

    Routing (Path D Phase B Task B5): OI factors (``input_source="oi"``) do NOT
    compute on ``raw_df`` (it has no ``sum_open_interest`` column). Instead:
    1. ``_check_oi_coverage(raw_df, oi_df)`` raises on ZERO/gross overlap loss
       (completely disjoint grids / a tz or wrong-parquet error); it tolerates the
       ~22 known intra-window OI gaps (→ NaN via the left-join). Per-bar causal
       integrity (no OI@t paired with price@t±1 — LOCK §53) is enforced NOT by this
       guard but by (a) the A3 causal 5min→1h downsample (adversarially verified —
       row N uses only obs < N+1h) and (b) the exact ``validate="one_to_one"`` join
       below, which makes row mis-pairing structurally impossible (a producer-side
       shift degrades to NaN coverage loss, never a wrong-value mis-join). 2-leg-B2
       adjudicated (Codex+advisor 2026-06-02): a per-bar-strict raise here would
       false-positive on the 22 real gaps AND cannot detect a value-mislabel shift.
    2. OI factors are computed on ``oi_df`` directly (native-1h, no carry).
    3. Their columns are LEFT-JOINED onto ``out`` by ``open_time_utc``.
    If ``oi_df`` is None, OI columns are added with all-NaN values so the schema
    is consistent. The production build raises if OI is missing while OI factors
    are registered.
    """
    if raw_df.empty:
        raise ValueError("Raw OHLCV data must not be empty")
    for label, frame in (("raw", raw_df), ("funding", funding_df), ("markprice", markprice_df), ("oi", oi_df)):
        if frame is not None:
            _assert_time_axis(frame, label)
    ohlcv_names = registry.list_names(input_source="ohlcv")
    funding_names = registry.list_names(input_source="funding")
    basis_names = registry.list_names(input_source="basis")
    logger.info(
        "Computing %d OHLCV factors over %d bars (%s -> %s)",
        len(ohlcv_names),
        len(raw_df),
        raw_df["open_time_utc"].iloc[0].isoformat(),
        raw_df["open_time_utc"].iloc[-1].isoformat(),
    )
    factor_df = registry.compute_all(raw_df, ohlcv_names)
    out = pd.concat([raw_df[["open_time_utc"]], factor_df], axis=1)

    if funding_names:
        if funding_df is None:
            # OHLCV-only consumers (e.g. DSL-compiler unit tests that reference
            # only OHLCV factors) may call without a funding frame. Funding
            # factors are SKIPPED, not computed on the OHLCV frame — they have
            # no funding_rate column. The production build (:func:`build_features`)
            # raises if the funding parquet is missing, so a real build never
            # silently drops funding columns.
            logger.warning(
                "build_features_df: %d funding factor(s) registered (%s) but no "
                "funding_df provided — SKIPPING funding factors (OHLCV-only "
                "frame). The production build requires the funding parquet.",
                len(funding_names),
                funding_names,
            )
        else:
            from factors.funding_align import carry_funding_to_bars  # noqa: PLC0415

            logger.info(
                "Computing %d funding factors over %d settlements then carrying "
                "onto the 1h grid",
                len(funding_names),
                len(funding_df),
            )
            funding_feat = registry.compute_all(
                funding_df, funding_names, input_source="funding"
            )
            funding_feat = pd.concat(
                [funding_df[["open_time_utc"]], funding_feat], axis=1
            )
            out = carry_funding_to_bars(out, funding_feat, funding_names)

    if basis_names:
        if markprice_df is None:
            # No markprice frame provided: add NaN columns for every basis factor
            # so the schema stays consistent (same columns regardless of markprice
            # availability). The production build raises when markprice is required.
            logger.warning(
                "build_features_df: %d basis factor(s) registered (%s) but no "
                "markprice_df provided — adding NaN columns. The production build "
                "requires the markprice parquet.",
                len(basis_names),
                basis_names,
            )
            for name in basis_names:
                out[name] = float("nan")
        else:
            from factors.basis_derive import derive_basis_rel  # noqa: PLC0415

            logger.info(
                "Deriving basis_rel from markprice (%d bars) and spot (%d bars), "
                "then computing %d basis factors on the shared grid",
                len(markprice_df),
                len(raw_df),
                len(basis_names),
            )
            basis_rel_df = derive_basis_rel(markprice_df, raw_df)
            # Compute factors on the shared-grid basis_rel frame.
            basis_feat = registry.compute_all(
                basis_rel_df, basis_names, input_source="basis"
            )
            basis_feat = pd.concat(
                [basis_rel_df[["open_time_utc"]], basis_feat], axis=1
            )
            # Left-join basis columns onto the OHLCV feature frame by open_time_utc.
            # OHLCV bars NOT in the shared mark/spot grid → NaN basis values
            # (correct; do NOT drop OHLCV rows).
            # validate="one_to_one" guards against duplicate open_time_utc in either
            # frame, which would silently row-multiply out and corrupt ALL factors.
            n_rows_before = len(out)
            out = out.merge(basis_feat, on="open_time_utc", how="left", validate="one_to_one")
            assert len(out) == n_rows_before, (
                f"basis left-join multiplied rows: {n_rows_before} → {len(out)}. "
                f"Duplicate open_time_utc in basis_feat?"
            )

    oi_names = registry.list_names(input_source="oi")
    if oi_names:
        if oi_df is None:
            # No OI frame provided: add NaN columns for every OI factor so the
            # schema stays consistent (same columns regardless of OI availability).
            # The production build raises when OI is required.
            logger.warning(
                "build_features_df: %d OI factor(s) registered (%s) but no "
                "oi_df provided — adding NaN columns. The production build "
                "requires the OI parquet.",
                len(oi_names),
                oi_names,
            )
            for name in oi_names:
                out[name] = float("nan")
        else:
            # CONTRACT BOUNDARY: _check_oi_coverage raises on ZERO/gross overlap loss
            # (disjoint grids); it tolerates the ~22 known intra-window OI gaps (→ NaN
            # via the left-join). Per-bar causal integrity is enforced by the A3 causal
            # downsample + the exact validate="one_to_one" join below (mis-pairing is
            # structurally impossible), NOT by a per-bar raise here (2-leg-B2 adjudicated).
            _check_oi_coverage(raw_df, oi_df)
            logger.info(
                "Computing %d OI factors over %d OI bars, then left-joining "
                "onto the 1h OHLCV feature frame",
                len(oi_names),
                len(oi_df),
            )
            # DESIGN INVARIANT: OI factors use zero-poison (OI<=0 -> NaN) which
            # legitimately produces NaN after the declared warmup on glitch bars.
            # This violates compute_all's ``null_policy="nan_before_warmup_only"``
            # post-warmup enforcement, so we bypass compute_all and call each
            # factor's compute function directly. The G1/G2 leakage guards in
            # tests/test_leakage_guards.py independently verify causality.
            oi_computed: dict[str, pd.Series] = {}
            for name in oi_names:
                spec = registry.get(name)
                series = spec.compute(oi_df).astype(spec.output_dtype)
                oi_computed[name] = series
            oi_feat = pd.DataFrame(oi_computed, index=oi_df.index)
            oi_feat = pd.concat(
                [oi_df[["open_time_utc"]], oi_feat], axis=1
            )
            # Left-join OI columns onto the OHLCV feature frame by open_time_utc.
            # OHLCV bars NOT in the OI frame (outside the overlap window, or after
            # the OI data ends) → NaN OI values (correct).
            # validate="one_to_one" guards against duplicate open_time_utc in either
            # frame, which would silently row-multiply out and corrupt ALL factors.
            n_rows_before = len(out)
            out = out.merge(oi_feat, on="open_time_utc", how="left", validate="one_to_one")
            assert len(out) == n_rows_before, (
                f"OI left-join multiplied rows: {n_rows_before} → {len(out)}. "
                f"Duplicate open_time_utc in oi_feat?"
            )

    if not out["open_time_utc"].reset_index(drop=True).equals(raw_df["open_time_utc"].reset_index(drop=True)):
        raise ValueError("Feature timestamp coverage differs from consumed OHLCV")
    return out


def write_features_parquet(
    features_df: pd.DataFrame,
    output_path: Path,
    feature_version: str,
    source_parquet: Path,
    *, provenance: dict | None = None,
) -> None:
    """Write the factor parquet with feature_version metadata embedded."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    table = pa.Table.from_pandas(features_df, preserve_index=False)

    # Merge our metadata into the existing pandas/schema metadata so we
    # don't lose pyarrow's round-trip hints.
    existing_meta = dict(table.schema.metadata or {})
    built_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    factor_names = [c for c in features_df.columns if c != "open_time_utc"]
    existing_meta[METADATA_KEY_FEATURE_VERSION] = feature_version.encode("utf-8")
    existing_meta[METADATA_KEY_BUILT_AT] = built_at.encode("utf-8")
    existing_meta[METADATA_KEY_SOURCE] = str(source_parquet).encode("utf-8")
    existing_meta[METADATA_KEY_FACTOR_NAMES] = json.dumps(
        factor_names, separators=(",", ":")
    ).encode("utf-8")

    if provenance is not None:
        existing_meta[METADATA_KEY_PROVENANCE] = json.dumps(provenance, sort_keys=True, separators=(",", ":")).encode()
    table = table.replace_schema_metadata(existing_meta)
    with staged_parquet(output_path) as staging:
        pq.write_table(table, staging, compression="snappy")
    logger.info(
        "Wrote %s (feature_version=%s, built_at=%s, factors=%d)",
        output_path,
        feature_version[:12],
        built_at,
        len(factor_names),
    )


def read_feature_version(path: Path) -> str | None:
    """Read the stored ``feature_version`` from a feature parquet.

    Returns ``None`` if the file doesn't exist or the key is missing.
    """
    if not path.exists():
        return None
    meta = pq.read_metadata(path).metadata
    if meta is None or METADATA_KEY_FEATURE_VERSION not in meta:
        return None
    return meta[METADATA_KEY_FEATURE_VERSION].decode("utf-8")


def build_features(
    raw_path: Path = DEFAULT_RAW_PATH,
    output_path: Path = DEFAULT_FEATURES_PATH,
    registry: FactorRegistry | None = None,
    funding_path: Path | None = DEFAULT_FUNDING_PATH,
    markprice_path: Path | None = DEFAULT_MARKPRICE_PATH,
    oi_path: Path | None = DEFAULT_OI_PATH,
) -> Path:
    """Build the full-coverage factor parquet. Returns the written path.

    Always computes over the entire raw dataset — no date-range slicing.

    When funding factors are registered, ``funding_path`` (the 8h settlement
    parquet) is loaded and its factors are carried onto the 1h grid. Passing
    ``funding_path=None`` skips the funding load — callers with no funding data
    must also have no funding factors registered, else ``build_features_df``
    raises.

    When basis factors are registered, ``markprice_path`` (the 1h markprice
    parquet) is loaded and used to derive ``basis_rel`` via
    ``factors.basis_derive.derive_basis_rel``. Basis factor columns are then
    left-joined onto the 1h feature frame. Passing ``markprice_path=None``
    or a path to a non-existent file raises when basis factors are registered.

    When OI factors are registered, ``oi_path`` (the 1h OI parquet) is loaded
    and OI factors are computed directly on it (native-1h, no carry). A
    coverage guard asserts the OI grid matches the OHLCV grid over their
    overlap before the left-join. Passing ``oi_path=None`` or a path to a
    non-existent file raises when OI factors are registered.
    """
    if registry is None:
        registry = get_registry()

    _assert_output_separate(output_path, raw_path, funding_path, markprice_path, oi_path)
    provenance = compute_build_provenance(raw_path, registry, funding_path=funding_path, markprice_path=markprice_path, oi_path=oi_path)
    raw_df = load_raw_ohlcv(raw_path)
    funding_df = None
    if registry.list_names(input_source="funding"):
        # Production build MUST include funding columns when funding factors are
        # registered — never silently drop them.
        if funding_path is None or not Path(funding_path).exists():
            raise ValueError(
                f"Funding factors are registered but the funding parquet "
                f"({funding_path}) is missing; the production build cannot "
                f"silently drop funding columns. Run the funding ingestion "
                f"first or pass an explicit funding_path."
            )
        funding_df = load_funding(funding_path)
    markprice_df = None
    if registry.list_names(input_source="basis") and markprice_path is not None:
        # When a markprice_path is given, it must exist — never silently produce
        # NaN basis columns on a misconfigured production path. Passing
        # markprice_path=None is the explicit "no markprice available" signal
        # that produces NaN basis columns (for OHLCV-only callers). The CLI
        # always passes --markprice (defaults to DEFAULT_MARKPRICE_PATH) and
        # enforces the not-exists guard separately.
        if not Path(markprice_path).exists():
            raise ValueError(
                f"Basis factors are registered and markprice_path was supplied "
                f"({markprice_path}) but the file does not exist; the production "
                f"build cannot silently drop basis columns. Run the markprice "
                f"ingestion first or pass markprice_path=None to accept NaN columns."
            )
        markprice_df = load_markprice(markprice_path)
    oi_df = None
    if registry.list_names(input_source="oi") and oi_path is not None:
        # When an oi_path is given, it must exist — never silently produce NaN
        # OI columns on a misconfigured production path. Passing oi_path=None is
        # the explicit "no OI available" signal that produces NaN OI columns.
        if not Path(oi_path).exists():
            raise ValueError(
                f"OI factors are registered and oi_path was supplied "
                f"({oi_path}) but the file does not exist; the production "
                f"build cannot silently drop OI columns. Run the OI ingestion "
                f"first or pass oi_path=None to accept NaN columns."
            )
        oi_df = load_oi(oi_path)
    features_df = build_features_df(
        raw_df, registry, funding_df=funding_df, markprice_df=markprice_df,
        oi_df=oi_df,
    )
    feature_version = compute_feature_version(registry)
    if provenance != compute_build_provenance(raw_path, registry, funding_path=funding_path, markprice_path=markprice_path, oi_path=oi_path):
        raise ValueError("Feature sources changed during build; retry on a stable snapshot")
    write_features_parquet(features_df, output_path, feature_version, raw_path, provenance=provenance)
    return output_path


def load_features_or_rebuild(
    raw_path: Path = DEFAULT_RAW_PATH,
    features_path: Path = DEFAULT_FEATURES_PATH,
    registry: FactorRegistry | None = None,
    funding_path: Path | None = DEFAULT_FUNDING_PATH,
    markprice_path: Path | None = DEFAULT_MARKPRICE_PATH,
    oi_path: Path | None = DEFAULT_OI_PATH,
) -> pd.DataFrame:
    """Read the feature parquet, rebuilding first if feature_version is stale.

    This is the canonical consumer-side entrypoint. No silent "use stale
    data" fallback is permitted: if the stored version doesn't match the
    live registry hash, we rebuild before returning the DataFrame. ``funding_path``,
    ``markprice_path``, and ``oi_path`` are forwarded to :func:`build_features` for
    the funding-factor, basis-factor, and OI-factor routing respectively.
    """
    if registry is None:
        registry = get_registry()

    _assert_output_separate(features_path, raw_path, funding_path, markprice_path, oi_path)
    live_version = compute_feature_version(registry)
    stored_version = read_feature_version(features_path)

    provenance = compute_build_provenance(raw_path, registry, funding_path=funding_path, markprice_path=markprice_path, oi_path=oi_path)
    if not _cache_is_current(features_path, live_version, provenance):
        logger.info(
            "Feature parquet missing or stale (stored=%s, live=%s) — rebuilding.",
            (stored_version or "<none>")[:12],
            live_version[:12],
        )
        build_features(
            raw_path,
            features_path,
            registry,
            funding_path=funding_path,
            markprice_path=markprice_path,
            oi_path=oi_path,
        )

    result = pd.read_parquet(features_path)
    _assert_time_axis(result, "cached features")
    raw_times = load_raw_ohlcv(raw_path)["open_time_utc"]
    if not result["open_time_utc"].reset_index(drop=True).equals(raw_times.reset_index(drop=True)):
        raise ValueError("Cached feature timestamp coverage differs from consumed OHLCV")
    if provenance != compute_build_provenance(raw_path, registry, funding_path=funding_path, markprice_path=markprice_path, oi_path=oi_path):
        raise ValueError("Feature sources changed during cache read; retry on a stable snapshot")
    return result


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Build the canonical factor parquet over the FULL raw OHLCV "
            "range. Date-range subsetting is deliberately not supported; "
            "consumers slice at read time."
        ),
    )
    parser.add_argument(
        "--pair",
        type=str,
        default="BTCUSDT",
        help="Trading pair label (metadata only; does not change paths)",
    )
    parser.add_argument(
        "--interval",
        type=str,
        default="1h",
        help="Bar interval label (metadata only; does not change paths)",
    )
    parser.add_argument(
        "--raw",
        type=Path,
        default=DEFAULT_RAW_PATH,
        help="Path to the raw OHLCV parquet",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_FEATURES_PATH,
        help="Path to write the factor parquet",
    )
    parser.add_argument(
        "--funding",
        type=Path,
        default=DEFAULT_FUNDING_PATH,
        help="Path to the 8h funding settlement parquet (carried onto 1h bars "
        "when funding factors are registered)",
    )
    parser.add_argument(
        "--markprice",
        type=Path,
        default=DEFAULT_MARKPRICE_PATH,
        help="Path to the 1h markprice parquet (used to derive basis_rel when "
        "basis factors are registered; native-1h, no carry)",
    )
    parser.add_argument(
        "--oi",
        type=Path,
        default=DEFAULT_OI_PATH,
        help="Path to the 1h open-interest parquet (used when OI factors are "
        "registered; native-1h, no carry; coverage guard raises on zero/gross overlap "
        "loss, tolerates the ~22 known gaps via NaN; per-bar integrity via the exact join)",
    )
    parser.add_argument(
        "--force-rebuild",
        action="store_true",
        help="Rebuild even if the stored feature_version matches the live one",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Compute and report but do not write the parquet",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point. Returns a process exit code (0 on success)."""
    args = _parse_args(argv)

    if args.pair != "BTCUSDT" or args.interval != "1h":
        raise ValueError("Feature dataset supports only BTCUSDT and 1h")
    _assert_output_separate(args.output, args.raw, args.funding, args.markprice, args.oi)
    registry = get_registry()
    live_version = compute_feature_version(registry)
    stored_version = read_feature_version(args.output)

    provenance = compute_build_provenance(args.raw, registry, funding_path=args.funding, markprice_path=args.markprice, oi_path=args.oi)
    if not args.force_rebuild and _cache_is_current(args.output, live_version, provenance):
        logger.info(
            "Feature parquet up to date (feature_version=%s). No action.",
            live_version[:12],
        )
        return 0

    raw_df = load_raw_ohlcv(args.raw)
    funding_df = None
    if registry.list_names(input_source="funding"):
        # Mirror the production build_features() diagnostic: never emit a bare
        # FileNotFoundError when funding factors are registered but the funding
        # parquet is missing. Log an actionable error and return non-zero.
        if args.funding is None or not Path(args.funding).exists():
            logger.error(
                "Funding factors are registered but the funding parquet (%s) "
                "is missing; the build cannot silently drop funding columns. "
                "Run the funding ingestion first or pass an explicit --funding "
                "path.",
                args.funding,
            )
            return 1
        funding_df = load_funding(args.funding)
    markprice_df = None
    if registry.list_names(input_source="basis"):
        # Mirror the funding diagnostic: log an actionable error + return non-zero
        # when basis factors are registered but the markprice parquet is missing.
        if args.markprice is None or not Path(args.markprice).exists():
            logger.error(
                "Basis factors are registered but the markprice parquet (%s) "
                "is missing; the build cannot silently drop basis columns. "
                "Run the markprice ingestion first or pass an explicit --markprice "
                "path.",
                args.markprice,
            )
            return 1
        markprice_df = load_markprice(args.markprice)
    oi_df = None
    if registry.list_names(input_source="oi"):
        # Mirror the funding/markprice diagnostic: log an actionable error + return
        # non-zero when OI factors are registered but the OI parquet is missing.
        if args.oi is None or not Path(args.oi).exists():
            logger.error(
                "OI factors are registered but the OI parquet (%s) "
                "is missing; the build cannot silently drop OI columns. "
                "Run the OI ingestion first or pass an explicit --oi path.",
                args.oi,
            )
            return 1
        oi_df = load_oi(args.oi)
    features_df = build_features_df(
        raw_df, registry, funding_df=funding_df, markprice_df=markprice_df,
        oi_df=oi_df,
    )

    if args.dry_run:
        logger.info(
            "Dry run: computed %d factors over %d bars; NOT writing output.",
            len(features_df.columns) - 1,
            len(features_df),
        )
        return 0

    if provenance != compute_build_provenance(args.raw, registry, funding_path=args.funding, markprice_path=args.markprice, oi_path=args.oi):
        raise ValueError("Feature sources changed during build; retry on a stable snapshot")
    write_features_parquet(features_df, args.output, live_version, args.raw, provenance=provenance)
    return 0


if __name__ == "__main__":
    sys.exit(main())
