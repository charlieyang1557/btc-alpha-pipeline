"""The offline install profile excludes historical data and optional research spikes."""
from pathlib import Path
import tomllib

from packaging.requirements import Requirement
import pytest

ROOT = Path(__file__).resolve().parent.parent


def test_package_discovery_is_an_explicit_source_allowlist():
    config = tomllib.loads((ROOT / "pyproject.toml").read_text())
    packages = config["tool"]["setuptools"]["packages"]["find"]["include"]
    assert "pipeline_utils" in packages and "config" in packages
    assert all("*" not in name and not name.startswith(("data", "raw_payloads", "docs", "tests")) for name in packages)
    resources = config["tool"]["setuptools"]["package-data"]
    assert resources["config"] == ["*.yaml"]
    assert "dsl_baselines/*.json" in resources["strategies"]


def test_ci_lock_covers_active_extras_without_vectorbt():
    config = tomllib.loads((ROOT / "pyproject.toml").read_text())
    lines = (ROOT / "requirements-ci.txt").read_text().splitlines()
    pins = {req.name.lower().replace("_", "-"): next(iter(req.specifier)).version
            for line in lines if line and not line.startswith("#")
            for req in [Requirement(line)]}
    requirements = list(config["project"]["dependencies"])
    extras = config["project"]["optional-dependencies"]
    for extra in ("dev", "phase1", "phase2"):
        requirements.extend(extras[extra])
    for text in requirements:
        req = Requirement(text)
        assert pins[req.name.lower().replace("_", "-")] in req.specifier
    assert "vectorbt" not in pins
    assert any(Requirement(item).name == "vectorbt" for item in extras["research"])


def test_installed_equities_script_declares_its_dotenv_dependency():
    config = tomllib.loads((ROOT / "pyproject.toml").read_text())
    declared = {Requirement(item).name for item in config["project"]["optional-dependencies"]["phase2"]}
    assert "python-dotenv" in declared
    assert "python-dotenv==" in (ROOT / "requirements-ci.txt").read_text()


def test_ci_profile_is_opt_in_and_does_not_hide_available_asset_tests(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from tools import ci_pytest_plugin as plugin
    monkeypatch.setattr(plugin, "ROOT", tmp_path)
    marks = []
    item = SimpleNamespace(nodeid="tests/test_t1_5_smoke_end_to_end.py::TestT1_5_SmokeEndToEndPipeline::test_AAA_canonical_parquet_exists", fixturenames=[], add_marker=marks.append)
    disabled = SimpleNamespace(getoption=lambda *args, **kwargs: False)
    plugin.pytest_collection_modifyitems(disabled, [item])
    assert not marks
    enabled = SimpleNamespace(getoption=lambda *args, **kwargs: True)
    plugin.pytest_collection_modifyitems(enabled, [item])
    assert len(marks) == 1 and "local research asset" in marks[0].kwargs["reason"]
    marks.clear()
    asset = tmp_path / plugin.RAW
    asset.parent.mkdir(parents=True)
    asset.write_bytes(b"available fixture")
    plugin.pytest_collection_modifyitems(enabled, [item])
    assert not marks


def test_ci_profile_runs_each_fixture_when_its_actual_assets_exist(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from tools import ci_pytest_plugin as plugin
    monkeypatch.setattr(plugin, "ROOT", tmp_path)
    enabled = SimpleNamespace(getoption=lambda *args, **kwargs: True)
    for fixture, declared in plugin._FIXTURE_ASSETS.items():
        # A fixture path denotes a complete path, never individual characters.
        assets = (declared,) if isinstance(declared, str) else declared
        for asset_name in assets:
            path = tmp_path / asset_name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"available fixture")
        marks = []
        item = SimpleNamespace(nodeid="tests/example.py::test_fixture", fixturenames=[fixture], add_marker=marks.append)
        plugin.pytest_collection_modifyitems(enabled, [item])
        assert not marks, fixture


def test_missing_g6_registry_skips_without_creating_a_file(tmp_path, monkeypatch):
    from backtest import experiment_registry
    from tests.test_b_c_narrow_v4_reproducibility import (
        TestG6RegistryParentChildIntegrity,
    )

    registry_path = tmp_path / "experiments.db"
    monkeypatch.setattr(experiment_registry, "DEFAULT_DB_PATH", registry_path)
    gate = TestG6RegistryParentChildIntegrity()
    for _ in range(2):
        with pytest.raises(pytest.skip.Exception, match="registry"):
            gate.test_g6_registry_parent_child_integrity_after_fire()
        assert not registry_path.exists()
