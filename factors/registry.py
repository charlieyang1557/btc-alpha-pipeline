"""Factor registry with feature_version governance (Phase 2A, D1).

Owns:
- ``FactorSpec``: metadata describing a single factor (name, category,
  warmup, inputs, output dtype, compute callable, docstring, null policy).
- ``FactorRegistry``: holds registered factors, guards against duplicate
  names, enforces the top-level-callable requirement, and can compute all
  factors on a DataFrame.
- ``compute_feature_version(registry)``: deterministic SHA256 of the
  registry's canonical metadata. The compute function's source (via
  ``inspect.getsource``) is part of the hash; docstrings are excluded.

Hard rules enforced here (see PHASE2_BLUEPRINT.md D1):
- Registered compute functions MUST be top-level named callables. Lambdas,
  nested functions, and dynamically-generated callables are rejected at
  registration time because ``inspect.getsource`` is not stable on them.
- Factor outputs MAY be NaN only before their declared ``warmup_bars``.
  After warmup, NaN is a build failure — ``compute_all`` raises rather
  than silently continuing.
- ``null_policy`` only allowed value in D1 is ``"nan_before_warmup_only"``.
"""

from __future__ import annotations

import ast
import hashlib
import inspect
import json
import textwrap
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Literal

import pandas as pd

# ---------------------------------------------------------------------------
# FactorSpec
# ---------------------------------------------------------------------------

NullPolicy = Literal["nan_before_warmup_only"]


@dataclass(frozen=True)
class FactorSpec:
    """Metadata for one registered factor.

    Attributes:
        name: Unique factor name (e.g. ``"rsi_14"``).
        category: Category label (e.g. ``"momentum"``).
        warmup_bars: Number of leading bars that may be NaN. Declared
            explicitly, never inferred from parameters.
        inputs: OHLCV column names the compute function reads (e.g.
            ``["close"]``). Documented for audit; the compute function
            receives the full DataFrame.
        output_dtype: Expected output dtype as a string (e.g.
            ``"float64"``).
        compute: Top-level named callable ``(DataFrame) -> Series``.
            Must be defined at module scope; lambdas and nested functions
            are rejected.
        docstring: Non-empty human docstring. Excluded from feature_version
            hash.
        null_policy: Only ``"nan_before_warmup_only"`` permitted in D1.
        input_source: Which input frame the compute function reads. ``"ohlcv"``
            (default) factors compute on the 1h OHLCV bar frame; ``"funding"``
            (Path A Phase B) factors compute on the 8h funding settlement frame
            and are carried onto the 1h grid downstream. The build and the
            leakage guards route a factor to its matching frame by this field.
            It is a routing concern only — deliberately EXCLUDED from
            ``canonical_metadata`` / ``feature_version`` (the factor's identity
            comes from its name + compute source + warmup + inputs + dtype).
        input_period_bars: How many 1h bars one row of the factor's input frame
            spans on the carried 1h grid. ``1`` (default) for OHLCV factors
            (computed natively on the 1h grid). For funding factors computed on
            the 8h settlement series and CARRIED onto the 1h grid, one settlement
            row spans 8 1h bars, so ``input_period_bars=8`` (BTCUSDT 8h funding /
            1h bars). The compiler's bar-equivalent warmup for a factor is
            ``warmup_bars * input_period_bars`` — a 270-settlement funding warmup
            is NaN on the 1h grid until ~270*8 = 2160 bars. Like ``input_source``
            this is a routing/warmup-unit concern only and is deliberately
            EXCLUDED from ``canonical_metadata`` / ``feature_version`` (it does
            not change the factor's computed values, only the carried-grid
            warmup accounting).
    """

    name: str
    category: str
    warmup_bars: int
    inputs: list[str]
    output_dtype: str
    compute: Callable[[pd.DataFrame], pd.Series]
    docstring: str
    null_policy: NullPolicy = "nan_before_warmup_only"
    input_source: str = "ohlcv"
    input_period_bars: int = 1

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("FactorSpec.name must be non-empty")
        if not self.category:
            raise ValueError("FactorSpec.category must be non-empty")
        if self.warmup_bars < 0:
            raise ValueError(f"warmup_bars must be >= 0, got {self.warmup_bars}")
        if not self.inputs:
            raise ValueError("FactorSpec.inputs must be non-empty")
        if self.output_dtype not in {"float64", "int64"}:
            raise ValueError(
                f"FactorSpec.output_dtype must be 'float64' or 'int64', "
                f"got {self.output_dtype!r}"
            )
        if not self.docstring or not self.docstring.strip():
            raise ValueError(f"Factor {self.name!r} missing non-empty docstring")
        if self.null_policy != "nan_before_warmup_only":
            raise ValueError(
                f"Factor {self.name!r}: null_policy must be "
                f"'nan_before_warmup_only' in D1, got {self.null_policy!r}"
            )
        if self.input_source not in {"ohlcv", "funding", "basis", "oi"}:
            raise ValueError(
                f"Factor {self.name!r}: input_source must be 'ohlcv', "
                f"'funding', 'basis', or 'oi', got {self.input_source!r}"
            )
        # CONTRACT GAP: widening this Literal/set requires updating the
        # build_features_df routing branch and the test_oi_build_routing.py
        # contract-widen test in the same PR. (Path D Phase B Task B5 widens
        # to add "oi"; a future axis "X" must add a routing branch for X.)
        if self.input_period_bars < 1:
            raise ValueError(
                f"Factor {self.name!r}: input_period_bars must be >= 1, got "
                f"{self.input_period_bars}"
            )
        _assert_top_level_callable(self.compute, self.name)


_FULL_SERIES_REDUCERS = frozenset({"mean", "std", "sum", "rank"})
# Attribute names that, when seen as the *receiver* of one of the reducers
# above, mean the reducer is a windowed/causal reduction and is ALLOWED.
_WINDOWED_RECEIVERS = frozenset({"rolling", "ewm", "expanding"})


def _assert_no_future_ops(fn: Callable, factor_name: str) -> None:
    """Static AST scan rejecting future-touching ops in a factor's source.

    Banned:
      - ``shift(k)`` with a negative integer literal ``k`` (look-ahead).
      - ``bfill`` / ``backfill`` calls.
      - ``fillna(method='bfill')`` / ``fillna(method='backfill')``.
      - ``rolling(..., center=True)`` (uses trailing AND leading bars).
      - bare ``expanding()`` with no ``min_periods`` argument.
      - full-Series reducers ``.mean()/.std()/.sum()/.rank()`` whose
        receiver is NOT a ``rolling/ewm/expanding(...)`` call (i.e. a
        global aggregation over the whole series).

    Allowed: ``rolling(N).mean()``, ``ewm(span=N, adjust=False).mean()``,
    ``expanding(min_periods=N).mean()``, positive ``shift(k)``.

    This is a CONSERVATIVE static check: it inspects the compute function's
    own source via ``inspect.getsource`` + ``ast``. It cannot follow calls
    into helper functions, which is acceptable because factor compute
    functions are required to be self-contained top-level callables (see
    :func:`_assert_top_level_callable`). Compute PRIMITIVES in
    ``factors/operators.py`` are deliberately NOT registered, so this
    scanner never runs against them. Only the positional form ``shift(-k)``
    is scanned: a non-literal argument (``K = -1; series.shift(K)``) or the
    keyword form (``series.shift(periods=-1)``) passes this static check
    silently — factor authors must use the positional literal form. The G2
    truncation-invariance sentinel (``tests/test_leakage_guards.py``) is the
    behavioral backstop that catches any shift-based future read regardless
    of syntactic form.
    ``groupby(...).mean()/.std()/.sum()/.rank()`` will be REJECTED as a
    full-series aggregation because only ``rolling``/``ewm``/``expanding``
    receivers are recognised as windowed; this is intentional given the
    corpus is uniformly rolling/ewm-based.

    Raises ``ValueError`` naming the offending construct.
    """
    src = textwrap.dedent(inspect.getsource(fn))
    tree = ast.parse(src)

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not isinstance(func, ast.Attribute):
            continue
        attr = func.attr

        # shift(<negative literal>)
        if attr == "shift" and node.args:
            arg = node.args[0]
            if (
                isinstance(arg, ast.UnaryOp)
                and isinstance(arg.op, ast.USub)
                and isinstance(arg.operand, ast.Constant)
                and isinstance(arg.operand.value, (int, float))
            ):
                raise ValueError(
                    f"Factor {factor_name!r}: negative shift() is a "
                    f"look-ahead op: detected shift(-{arg.operand.value!r})."
                )

        # bfill / backfill
        if attr in ("bfill", "backfill"):
            raise ValueError(
                f"Factor {factor_name!r}: {attr}() back-fills from future "
                f"bars and is prohibited."
            )

        # fillna(method='bfill'|'backfill')
        if attr == "fillna":
            for kw in node.keywords:
                if (
                    kw.arg == "method"
                    and isinstance(kw.value, ast.Constant)
                    and kw.value.value in ("bfill", "backfill")
                ):
                    raise ValueError(
                        f"Factor {factor_name!r}: fillna(method="
                        f"{kw.value.value!r}) back-fills from future bars."
                    )

        # rolling(..., center=True)
        if attr == "rolling":
            for kw in node.keywords:
                if (
                    kw.arg == "center"
                    and isinstance(kw.value, ast.Constant)
                    and kw.value.value is True
                ):
                    raise ValueError(
                        f"Factor {factor_name!r}: rolling(center=True) reads "
                        f"leading (future) bars and is prohibited."
                    )

        # bare expanding() — no min_periods bound excluding future bars
        if attr == "expanding":
            has_minp = any(kw.arg == "min_periods" for kw in node.keywords)
            has_posarg = len(node.args) >= 1
            if not has_minp and not has_posarg:
                raise ValueError(
                    f"Factor {factor_name!r}: bare expanding() is prohibited; "
                    f"use expanding(min_periods=N)."
                )

        # full-series reducer not chained off a windowed receiver
        if attr in _FULL_SERIES_REDUCERS:
            recv = func.value
            windowed = (
                isinstance(recv, ast.Call)
                and isinstance(recv.func, ast.Attribute)
                and recv.func.attr in _WINDOWED_RECEIVERS
            )
            if not windowed:
                raise ValueError(
                    f"Factor {factor_name!r}: full-series .{attr}() is a "
                    f"global aggregation; use a windowed "
                    f"rolling/ewm/expanding(min_periods=) reduction instead."
                )


def _assert_top_level_callable(fn: Callable, factor_name: str) -> None:
    """Reject lambdas, nested functions, and dynamically-generated callables.

    ``inspect.getsource`` is only reliable for top-level named functions
    across Python versions. Non-top-level callables would make
    ``feature_version`` non-deterministic.
    """
    if not callable(fn):
        raise TypeError(f"Factor {factor_name!r}: compute must be callable")

    qualname = getattr(fn, "__qualname__", "")
    name = getattr(fn, "__name__", "")

    if name == "<lambda>":
        raise TypeError(
            f"Factor {factor_name!r}: lambdas are prohibited. "
            f"Use a top-level `def` in a module."
        )
    # __qualname__ for nested/local functions contains "<locals>".
    if "<locals>" in qualname:
        raise TypeError(
            f"Factor {factor_name!r}: nested/local functions are prohibited. "
            f"Use a top-level `def` in a module (qualname={qualname!r})."
        )
    # Dynamically-generated callables without a real source file.
    module = inspect.getmodule(fn)
    if module is None or not getattr(module, "__file__", None):
        raise TypeError(
            f"Factor {factor_name!r}: compute must be defined in a real "
            f"source module; dynamically-generated callables are prohibited."
        )
    # inspect.getsource must succeed now so registration fails loudly, not
    # at feature_version computation time.
    try:
        inspect.getsource(fn)
    except (OSError, TypeError) as exc:
        raise TypeError(
            f"Factor {factor_name!r}: inspect.getsource failed ({exc}). "
            f"compute must be a top-level named function with retrievable source."
        ) from exc


# ---------------------------------------------------------------------------
# FactorRegistry
# ---------------------------------------------------------------------------


@dataclass
class FactorRegistry:
    """Holds registered factors. Order of registration is preserved but
    outputs of :meth:`canonical_metadata` are sorted by name for
    determinism."""

    _specs: dict[str, FactorSpec] = field(default_factory=dict)

    def register(self, spec: FactorSpec) -> None:
        """Register a factor. Duplicate names are rejected.

        G1 leakage gate: the compute function's source is statically scanned
        for future-touching operations before the factor is admitted.
        """
        if spec.name in self._specs:
            raise ValueError(
                f"Factor name collision: {spec.name!r} already registered"
            )
        _assert_no_future_ops(spec.compute, spec.name)
        self._specs[spec.name] = spec

    def get(self, name: str) -> FactorSpec:
        if name not in self._specs:
            raise KeyError(f"Unknown factor: {name!r}")
        return self._specs[name]

    def list_names(self, input_source: str | None = None) -> list[str]:
        """Sorted factor names. When ``input_source`` is given, return only
        factors tagged with that source (e.g. ``"ohlcv"`` or ``"funding"``);
        when ``None`` (default), return every registered factor."""
        names = sorted(self._specs.keys())
        if input_source is None:
            return names
        return [n for n in names if self._specs[n].input_source == input_source]

    def max_warmup(self, names: list[str]) -> int:
        """Maximum BAR-EQUIVALENT warmup across the given factor names.

        The bar-equivalent warmup of a factor is ``warmup_bars *
        input_period_bars``. For OHLCV factors (``input_period_bars=1``) this is
        just ``warmup_bars``, unchanged. For funding factors computed on the 8h
        settlement series and carried onto the 1h grid
        (``input_period_bars=8``), a 270-settlement warmup is NaN on the 1h grid
        until ~270*8 = 2160 bars, so the compiler must gate trading until the
        carried column is warm. Returning the bar-equivalent here is what makes
        the compiled ``WARMUP_BARS`` reflect the carried-grid warmup.

        Returns 0 for an empty list. Unknown names raise KeyError.
        """
        if not names:
            return 0
        return max(
            self.get(n).warmup_bars * self.get(n).input_period_bars for n in names
        )

    def compute_all(
        self,
        df: pd.DataFrame,
        names: list[str] | None = None,
        input_source: str = "ohlcv",
    ) -> pd.DataFrame:
        """Compute the listed factors (or all of one ``input_source``) on ``df``.

        The input DataFrame is not mutated. The returned DataFrame has the
        same index as ``df`` and one column per factor.

        Routing: when ``names`` is ``None``, compute only factors whose
        ``input_source`` matches the ``input_source`` argument (default
        ``"ohlcv"``). This keeps the OHLCV build/test path computing exactly the
        OHLCV factors — funding factors (``input_source="funding"``) never reach
        an OHLCV frame, which has no ``funding_rate`` column. Pass
        ``input_source="funding"`` with the 8h settlement frame to compute the
        funding factors. When ``names`` is given explicitly, those exact factors
        are computed regardless of ``input_source`` (caller's responsibility to
        pass a frame they can read).

        Post-warmup NaN is a build failure: raises ValueError naming the
        offending factor.
        """
        if names is None:
            names = self.list_names(input_source=input_source)

        out: dict[str, pd.Series] = {}
        n_rows = len(df)

        for name in names:
            spec = self.get(name)
            series = spec.compute(df)
            if not isinstance(series, pd.Series):
                raise TypeError(
                    f"Factor {name!r} compute returned "
                    f"{type(series).__name__}, expected pd.Series"
                )
            if len(series) != n_rows:
                raise ValueError(
                    f"Factor {name!r} returned {len(series)} rows, "
                    f"expected {n_rows}"
                )
            if not series.index.equals(df.index):
                raise ValueError(
                    f"Factor {name!r} returned a Series with a different "
                    f"index than the input DataFrame"
                )
            series = series.astype(spec.output_dtype)

            # Enforce null policy: NaN only allowed before warmup.
            if spec.warmup_bars < n_rows:
                post_warmup = series.iloc[spec.warmup_bars :]
                if post_warmup.isna().any():
                    first_bad_pos = int(post_warmup.isna().to_numpy().argmax())
                    raise ValueError(
                        f"Factor {name!r} produced NaN after warmup "
                        f"(warmup_bars={spec.warmup_bars}, first bad offset "
                        f"after warmup={first_bad_pos}). "
                        f"Null policy {spec.null_policy!r} forbids this."
                    )
            out[name] = series

        return pd.DataFrame(out, index=df.index)

    def menu_for_prompt(self) -> str:
        """Formatted factor menu string (used by the Phase 2B Proposer).

        Safe to call now — it contains no prompt-contamination material.
        """
        lines = ["# Available factors", ""]
        for name in self.list_names():
            spec = self._specs[name]
            summary = spec.docstring.strip().splitlines()[0]
            lines.append(
                f"- {spec.name} [{spec.category}, warmup={spec.warmup_bars}]: "
                f"{summary}"
            )
        return "\n".join(lines)

    def canonical_metadata(self) -> dict:
        """Deterministic metadata dict used for feature_version hashing.

        Per factor (sorted by name):
            - name
            - category
            - warmup_bars
            - inputs (sorted for determinism)
            - output_dtype
            - null_policy
            - compute_source_sha256 (SHA256 of :func:`_source_without_docstring`
              applied to the compute function)

        The function's embedded docstring is stripped before hashing so
        editing a docstring does NOT bump ``feature_version`` — this
        matches the CLAUDE.md hard constraint. The ``FactorSpec.docstring``
        field is likewise excluded from the metadata.
        """
        meta: dict[str, dict] = {}
        for name in sorted(self._specs.keys()):
            spec = self._specs[name]
            source_stripped = _source_without_docstring(spec.compute)
            source_sha = hashlib.sha256(
                source_stripped.encode("utf-8")
            ).hexdigest()
            meta[name] = {
                "name": spec.name,
                "category": spec.category,
                "warmup_bars": spec.warmup_bars,
                "inputs": sorted(spec.inputs),
                "output_dtype": spec.output_dtype,
                "null_policy": spec.null_policy,
                "compute_source_sha256": source_sha,
            }
        return meta


def _source_without_docstring(fn: Callable) -> str:
    """Return the compute function's source with its embedded docstring stripped.

    Uses :func:`ast.parse` + :func:`ast.unparse` so the output is a canonical
    representation that ignores formatting noise (e.g. re-flowing the
    docstring would otherwise alter the source). ``ast.unparse`` is
    deterministic within a Python minor version, which is sufficient
    for single-machine research reproducibility.

    This function is NOT part of the public registry API; it is an
    implementation detail of :meth:`FactorRegistry.canonical_metadata`.
    """
    raw = inspect.getsource(fn)
    # Dedent in case the function was written with leading indentation
    # (unlikely for our top-level functions, but safe).
    src = textwrap.dedent(raw)
    tree = ast.parse(src)
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            # Strip embedded docstring.
            if (
                node.body
                and isinstance(node.body[0], ast.Expr)
                and isinstance(node.body[0].value, ast.Constant)
                and isinstance(node.body[0].value.value, str)
            ):
                node.body = node.body[1:]
                if not node.body:
                    node.body = [ast.Pass()]
            # Normalize function name — factor identity comes from
            # FactorSpec.name, not the def name.
            node.name = "_compute"
    return ast.unparse(tree)


# ---------------------------------------------------------------------------
# feature_version
# ---------------------------------------------------------------------------


def compute_feature_version(registry: FactorRegistry) -> str:
    """SHA256 of the registry's canonical metadata, JSON-serialized.

    JSON is emitted with ``sort_keys=True`` and no whitespace variance so
    the hash is stable across Python runs. Full hex digest is returned;
    callers can truncate if they wish.
    """
    meta = registry.canonical_metadata()
    payload = json.dumps(meta, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def compute_transformation_version(
    registry: FactorRegistry, *, dependency_paths: list[Path] | None = None,
) -> str:
    """Hash complete factor/helper transformations without changing legacy IDs.

    ``feature_version`` stays compatible with sealed manifests. New feature
    provenance separately binds all factors package source (including primitives,
    module-local helpers, alignment and the builder), custom compute modules, and
    routing metadata. Comments/docstrings do not change this hash. The broad
    dependency set intentionally prefers an unnecessary rebuild to stale values.
    """
    if dependency_paths is None:
        package = Path(__file__).resolve().parent
        paths = {path.name: path for path in package.glob("*.py")}
        for name in registry.list_names():
            fn = registry.get(name).compute
            source = inspect.getsourcefile(fn)
            if source is not None:
                path = Path(source).resolve()
                paths.setdefault(f"compute:{fn.__module__}", path)
    else:
        paths = {str(index): Path(path) for index, path in enumerate(dependency_paths)}
    sources = {}
    for name, path in sorted(paths.items()):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if (node.body and isinstance(node.body[0], ast.Expr)
                        and isinstance(node.body[0].value, ast.Constant)
                        and isinstance(node.body[0].value.value, str)):
                    node.body = node.body[1:]
        canonical = ast.dump(tree, include_attributes=False)
        sources[name] = hashlib.sha256(canonical.encode()).hexdigest()
    payload = {
        "schema": "factor_transform_v2",
        "feature_version": compute_feature_version(registry),
        "sources": sources,
        "routing": {name: {"input_source": registry.get(name).input_source,
                           "input_period_bars": registry.get(name).input_period_bars}
                    for name in registry.list_names()},
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


# ---------------------------------------------------------------------------
# register_factors — singleton bootstrap
# ---------------------------------------------------------------------------


_GLOBAL_REGISTRY: FactorRegistry | None = None


def get_registry() -> FactorRegistry:
    """Return the process-wide registry, lazily bootstrapped with the 23
    core factors on first access.

    Tests that need a fresh registry should construct ``FactorRegistry()``
    directly instead of using this helper.
    """
    global _GLOBAL_REGISTRY
    if _GLOBAL_REGISTRY is None:
        registry = FactorRegistry()
        _bootstrap_core_factors(registry)
        _GLOBAL_REGISTRY = registry
    return _GLOBAL_REGISTRY


def reset_registry() -> None:
    """Force the global registry to re-bootstrap on next ``get_registry``.

    Only used by tests that mutate registered functions.
    """
    global _GLOBAL_REGISTRY
    _GLOBAL_REGISTRY = None


def _bootstrap_core_factors(registry: FactorRegistry) -> None:
    """Register the 37 core factors on the given registry.

    The original D1 set had 14 factors. D5 (Baselines in DSL) promoted 4
    additional factors from the deferred list to support the
    volatility_breakout and mean_reversion baselines:
    ``close``, ``sma_24``, ``bb_upper_24_2``, ``zscore_48``.
    Task 6 (Path B) added 5 factors: ``intrabar_push``, ``range_over_atr``,
    ``cdf_realized_vol_720``, ``decay_linear_close_48``, ``decay_linear_close_168``.
    Task B5 (Path C) added 5 basis factors (``input_source="basis"``; native-1h,
    NO carry): ``basis_sign``, ``basis_ewm_240``, ``basis_ewm_480``,
    ``basis_pct_rank_2160``, ``basis_ewm_240_pctrank_2160``.
    Task B5 (Path D) added 4 OI factors (``input_source="oi"``; native-1h,
    NO carry): ``oi_sign``, ``oi_velocity_ewm_240``, ``oi_pct_rank_2160``,
    ``oi_velocity_ewm_240_pctrank_2160``. ``oi_sign`` is LOCK-registered for
    factor-family completeness but referenced by NO hypothesis.

    Factor modules are imported here (not at top-level) to avoid import
    cycles with anything that may eventually import ``factors/__init__.py``.
    """
    # Local imports guarded inside the function — see docstring.
    from factors import (  # noqa: PLC0415
        basis,
        funding,
        momentum,
        moving_averages,
        oi,
        price,
        returns,
        structural,
        volatility,
        volume,
    )

    for spec in (
        price.SPEC_CLOSE,
        price.SPEC_INTRABAR_PUSH,
        returns.SPEC_RETURN_1H,
        returns.SPEC_RETURN_24H,
        returns.SPEC_RETURN_168H,
        moving_averages.SPEC_SMA_20,
        moving_averages.SPEC_SMA_24,
        moving_averages.SPEC_SMA_50,
        moving_averages.SPEC_EMA_12,
        moving_averages.SPEC_EMA_26,
        moving_averages.SPEC_DECAY_LINEAR_CLOSE_48,
        moving_averages.SPEC_DECAY_LINEAR_CLOSE_168,
        volatility.SPEC_BB_UPPER_24_2,
        volatility.SPEC_ZSCORE_48,
        volatility.SPEC_REALIZED_VOL_24H,
        volatility.SPEC_ATR_14,
        volatility.SPEC_RANGE_OVER_ATR,
        volatility.SPEC_CDF_REALIZED_VOL_720,
        momentum.SPEC_RSI_14,
        momentum.SPEC_MACD_HIST,
        volume.SPEC_VOLUME_ZSCORE_24H,
        structural.SPEC_HOUR_OF_DAY,
        structural.SPEC_DAY_OF_WEEK,
        # Path A Phase B funding factors (input_source="funding"; computed on
        # the 8h settlement frame and carried onto the 1h grid by the build).
        funding.SPEC_FUNDING_SIGN,
        funding.SPEC_FUNDING_EWM_30,
        funding.SPEC_FUNDING_EWM_60,
        funding.SPEC_FUNDING_PCT_RANK_270,
        # Path A Phase C: the H2 funding regime axis (rolling-270 percentile of
        # the span-30 funding EWM); input_source="funding" like the rest.
        funding.SPEC_FUNDING_EWM_30_PCTRANK_270,
        # Path C Phase B (Task B5): 5 native-1h basis factors (input_source="basis";
        # no carry — basis_rel is already on the 1h grid; windows are ×8 relative
        # to the Path A funding analogs: 30/60/270 settlements → 240/480/2160 bars).
        basis.SPEC_BASIS_SIGN,
        basis.SPEC_BASIS_EWM_240,
        basis.SPEC_BASIS_EWM_480,
        basis.SPEC_BASIS_PCT_RANK_2160,
        basis.SPEC_BASIS_EWM_240_PCTRANK_2160,
        # Path D Phase B (Task B5): 4 native-1h OI factors (input_source="oi";
        # no carry — OI is native-1h; windows follow the Path C basis convention:
        # 240/2160 bars match the basis_ewm_240/basis_pct_rank_2160 analogs).
        # oi_sign is LOCK-registered for factor-family completeness but referenced
        # by NO hypothesis (per the Task B5 LOCK rationale in CLAUDE.md).
        oi.SPEC_OI_SIGN,
        oi.SPEC_OI_VELOCITY_EWM_240,
        oi.SPEC_OI_PCT_RANK_2160,
        oi.SPEC_OI_VELOCITY_EWM_240_PCTRANK_2160,
    ):
        registry.register(spec)
