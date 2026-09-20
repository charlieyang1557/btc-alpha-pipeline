"""Run with an installed wheel, outside the checkout: python -I <this-file>."""
from importlib import import_module, resources
from pathlib import Path
import sys


def main() -> None:
    import factors
    from backtest.slippage import load_execution_config
    from factors.registry import get_registry
    from ingestion.validators import load_schema

    installed = Path(factors.__file__).resolve()
    if Path(sys.prefix).resolve() not in installed.parents:
        raise AssertionError(f"Expected wheel installed in active environment, got {installed}")
    for module in (
        "agents.proposer.sonnet_backend", "agents.critic.d7b_live", "backtest.engine",
        "phase5.admissibility", "pipeline_utils.logging_utils", "scripts.compare_multi_regime",
        "strategies.dsl_compiler", "scripts.equities_spotcheck",
    ):
        import_module(module)
    config = resources.files("config")
    yaml_files = sorted(path.name for path in config.iterdir() if path.name.endswith(".yaml"))
    assert len(yaml_files) == 8, yaml_files
    assert load_execution_config() and load_schema()
    assert get_registry().list_names()
    baseline = resources.files("strategies").joinpath("dsl_baselines/sma_crossover.json")
    assert baseline.is_file()
    assert resources.files("scripts").joinpath("legacy_evaluation_identity.json").is_file()
    print("Installed wheel imports, default config reads, factor registry, and bundled resources passed.")


if __name__ == "__main__":
    main()
