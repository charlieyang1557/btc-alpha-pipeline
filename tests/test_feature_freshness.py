"""Feature provenance, content invalidation, and helper dependency regressions."""
import shutil
from dataclasses import replace

import pandas as pd
import pytest

from factors import build_features as bf
from factors.registry import FactorRegistry, FactorSpec, compute_feature_version


def close_factor(frame):
    return frame["close"]


def funding_factor(frame):
    return frame["funding_rate"]


def oi_factor(frame):
    return frame["sum_open_interest"]


def basis_factor(frame):
    return frame["basis_rel"]


def registry_for(source="ohlcv"):
    registry = FactorRegistry()
    fn, column = {"ohlcv": (close_factor, "close"), "funding": (funding_factor, "funding_rate"),
                  "basis": (basis_factor, "basis_rel"), "oi": (oi_factor, "sum_open_interest")}[source]
    registry.register(FactorSpec("value", "test", 0, [column], "float64", fn, "test", input_source=source))
    return registry


def raw_frame(n=2):
    return pd.DataFrame({"open_time_utc": pd.date_range("2020-01-01", periods=n, freq="h", tz="UTC"),
                         "close": [100.0 + i for i in range(n)]})


@pytest.mark.parametrize("change", ["append", "correction", "path"])
def test_raw_content_or_path_change_invalidates_cache(tmp_path, change):
    raw, output = tmp_path / "raw.parquet", tmp_path / "features.parquet"
    raw_frame().to_parquet(raw)
    registry = registry_for()
    bf.build_features(raw, output, registry)
    before = output.read_bytes()
    if change == "append":
        raw_frame(3).to_parquet(raw)
    elif change == "correction":
        raw_frame().assign(close=[100.0, 999.0]).to_parquet(raw)
    else:
        other = tmp_path / "alternate.parquet"
        shutil.copyfile(raw, other)
        raw = other
    result = bf.load_features_or_rebuild(raw, output, registry)
    assert output.read_bytes() != before
    if change == "append":
        assert len(result) == 3
    elif change == "correction":
        assert result.value.iloc[1] == 999.0


@pytest.mark.parametrize("source,argument,column", [
    ("funding", "funding_path", "funding_rate"), ("basis", "markprice_path", "mark_close"),
    ("oi", "oi_path", "sum_open_interest"),
])
def test_auxiliary_only_correction_invalidates_cache(tmp_path, source, argument, column):
    raw, auxiliary, output = (tmp_path / f"{name}.parquet" for name in ["raw", "aux", "features"])
    raw_frame().to_parquet(raw)
    frame = raw_frame().rename(columns={"close": column})
    frame.to_parquet(auxiliary)
    registry = registry_for(source)
    kwargs = {argument: auxiliary}
    bf.build_features(raw, output, registry, **kwargs)
    previous = pd.read_parquet(output).value.copy()
    frame[column] += 1.0
    frame.to_parquet(auxiliary)
    current = bf.load_features_or_rebuild(raw, output, registry, **kwargs).value
    assert not current.equals(previous)


def test_explicit_absence_to_present_invalidates_cache(tmp_path):
    raw, auxiliary, output = (tmp_path / f"{name}.parquet" for name in ["raw", "oi", "features"])
    raw_frame().to_parquet(raw)
    raw_frame().rename(columns={"close": "sum_open_interest"}).to_parquet(auxiliary)
    registry = registry_for("oi")
    bf.build_features(raw, output, registry, oi_path=None)
    assert pd.read_parquet(output).value.isna().all()
    assert bf.load_features_or_rebuild(raw, output, registry, oi_path=auxiliary).value.notna().all()


def test_unchanged_content_reuses_cache(tmp_path, monkeypatch):
    raw, output = tmp_path / "raw.parquet", tmp_path / "features.parquet"
    raw_frame().to_parquet(raw)
    registry = registry_for()
    bf.build_features(raw, output, registry)
    before = output.read_bytes()
    monkeypatch.setattr(bf, "build_features", lambda *args, **kwargs: pytest.fail("fresh cache rebuilt"))
    assert len(bf.load_features_or_rebuild(raw, output, registry)) == 2
    assert output.read_bytes() == before


def test_legacy_current_hash_requires_explicit_migration(tmp_path):
    raw, output = tmp_path / "raw.parquet", tmp_path / "features.parquet"
    raw_frame().to_parquet(raw)
    registry = registry_for()
    bf.write_features_parquet(bf.build_features_df(raw_frame(), registry), output, compute_feature_version(registry), raw)
    before = output.read_bytes()
    with pytest.raises(ValueError, match="legacy|provenance|explicit"):
        bf.load_features_or_rebuild(raw, output, registry)
    assert output.read_bytes() == before


def test_transformation_version_tracks_helpers_and_excludes_docstrings(tmp_path):
    from factors.registry import compute_transformation_version
    dependency = tmp_path / "operators.py"
    dependency.write_text('"""old docs"""\ndef helper(x):\n    """docs"""\n    return x + 1\n')
    registry = registry_for()
    first = compute_transformation_version(registry, dependency_paths=[dependency])
    dependency.write_text('"""new docs"""\ndef helper(x):\n    """different docs"""\n    return x + 1\n')
    assert compute_transformation_version(registry, dependency_paths=[dependency]) == first
    dependency.write_text('def helper(x):\n    return x + 2\n')
    assert compute_transformation_version(registry, dependency_paths=[dependency]) != first


def test_routing_metadata_changes_transformation_identity():
    from factors.registry import compute_transformation_version
    registry = registry_for()
    before = compute_transformation_version(registry)
    registry._specs["value"] = replace(registry.get("value"), input_period_bars=8)
    assert compute_transformation_version(registry) != before


def test_duplicate_raw_timestamp_rejected_before_publication(tmp_path):
    raw, output = tmp_path / "raw.parquet", tmp_path / "features.parquet"
    pd.concat([raw_frame(), raw_frame().iloc[[0]]]).to_parquet(raw)
    with pytest.raises(ValueError, match="duplicate|unique"):
        bf.build_features(raw, output, registry_for())
    assert not output.exists()


def test_cli_detects_changed_inputs(tmp_path, monkeypatch):
    raw, output = tmp_path / "raw.parquet", tmp_path / "features.parquet"
    raw_frame().to_parquet(raw)
    registry = registry_for()
    monkeypatch.setattr(bf, "get_registry", lambda: registry)
    args = ["--raw", str(raw), "--output", str(output)]
    assert bf.main(args) == 0
    raw_frame(3).to_parquet(raw)
    assert bf.main(args) == 0
    assert len(pd.read_parquet(output)) == 3


@pytest.mark.parametrize("alias_kind", ["same", "symlink", "hardlink"])
def test_feature_output_cannot_alias_a_source(tmp_path, alias_kind):
    import os
    raw = tmp_path / "raw.parquet"
    raw_frame().to_parquet(raw)
    output = raw if alias_kind == "same" else tmp_path / "features.parquet"
    if alias_kind == "symlink":
        output.symlink_to(raw)
    if alias_kind == "hardlink":
        os.link(raw, output)
    before = raw.read_bytes()
    with pytest.raises(ValueError, match="source|input|alias"):
        bf.build_features(raw, output, registry_for())
    assert raw.read_bytes() == before
