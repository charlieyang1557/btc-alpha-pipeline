"""Adversarial artifact-boundary regressions from the September audit."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts import compare_multi_regime as compare
from scripts import run_phase2c_evaluation_gate as gate
from scripts.build_phase4_closeout import derive_counts_per_stratum
from scripts.filter_evaluation_gate import apply_trade_count_filter
from scripts.stage2d_self_check import HarnessState, gate_FMT_03


def make_run(path: Path, regime: str = "v2.regime_holdout", hashes=("a" * 16,)):
    path.mkdir(parents=True, exist_ok=True)
    result = SimpleNamespace(
        passing_criteria={"min_sharpe": -0.5, "max_drawdown": 0.25,
                          "min_total_return": -0.15, "min_total_trades": 5},
        sharpe_ratio=1.0, max_drawdown=0.1, total_return=0.1,
        total_trades=40, regime_holdout_passed=True,
    )
    summaries = []
    for i, h in enumerate(hashes, 1):
        candidate = {"hypothesis_hash": h, "position": i, "theme": "momentum",
                     "name": h, "wf_test_period_sharpe": 1.0}
        summary = gate._per_candidate_summary(
            candidate=candidate, head_sha="03613bab7bfd1d632adde23ba55a9f5d416d1cfc",
            source_batch_id="batch", run_id=path.name, regime_key=regime,
            holdout_result=result, lifecycle_state="holdout_passed",
            error_message=None, wall_clock_seconds=0,
        )
        (path / h).mkdir(exist_ok=True)
        (path / h / "holdout_summary.json").write_text(json.dumps(summary))
        summaries.append(summary)
    aggregate = gate._aggregate_summary_dict(
        summaries=summaries, head_sha="03613bab7bfd1d632adde23ba55a9f5d416d1cfc",
        source_batch_id="batch", run_id=path.name, universe="audit",
        explicit_hashes=None, run_started_utc="2026-01-01T00:00:00Z",
        run_finished_utc="2026-01-01T01:00:00Z", regime_key=regime,
    )
    (path / "holdout_summary.json").write_text(json.dumps(aggregate))
    gate._write_aggregate_csv(summaries, path / "holdout_results.csv")
    return path


@pytest.mark.parametrize("overlap", ["same", "ancestor", "symlink"])
def test_filter_force_preserves_overlapping_input(tmp_path, overlap):
    source = make_run(tmp_path / "parent" / "source")
    original = (source / "holdout_summary.json").read_bytes()
    output = source if overlap == "same" else source.parent
    if overlap == "symlink":
        output = tmp_path / "alias"
        output.symlink_to(source, target_is_directory=True)
    with pytest.raises(ValueError, match="overlap|symlink"):
        apply_trade_count_filter(primary_dir=source, output_dir=output, force=True)
    assert (source / "holdout_summary.json").read_bytes() == original


def test_filter_failure_preserves_previous_output(tmp_path):
    source = make_run(tmp_path / "source")
    (source / "holdout_summary.json").write_text("{invalid")
    output = tmp_path / "output"
    output.mkdir()
    (output / "previous").write_text("valid prior report")
    with pytest.raises(ValueError):
        apply_trade_count_filter(primary_dir=source, output_dir=output, force=True)
    assert (output / "previous").read_text() == "valid prior report"


def test_filter_rejects_stale_candidate_not_in_csv(tmp_path):
    source = make_run(tmp_path / "source")
    stale = source / ("b" * 16)
    stale.mkdir()
    summary = json.loads((source / ("a" * 16) / "holdout_summary.json").read_text())
    summary["hypothesis_hash"] = "b" * 16
    summary["source_batch_id"] = "old-batch"
    (stale / "holdout_summary.json").write_text(json.dumps(summary))
    with pytest.raises(ValueError, match="candidate|membership|count"):
        apply_trade_count_filter(primary_dir=source, output_dir=tmp_path / "output")


def test_comparison_rejects_one_run_relabelled_as_two_regimes(tmp_path):
    source = make_run(tmp_path / "source")
    with pytest.raises(ValueError, match="regime|reused|distinct"):
        compare.apply_multi_regime_comparison(
            regime_inputs=[compare.RegimeInput(key, source, source) for key in
                           ("v2.regime_holdout", "v2.validation")],
            output_dir=tmp_path / "output",
        )


def test_comparison_rejects_filtered_candidate_from_different_source(tmp_path):
    a = make_run(tmp_path / "a")
    af = make_run(tmp_path / "af")
    b = make_run(tmp_path / "b", "v2.validation")
    bf = make_run(tmp_path / "bf", "v2.validation")
    changed = bf / ("a" * 16) / "holdout_summary.json"
    summary = json.loads(changed.read_text())
    summary["holdout_metrics"]["sharpe_ratio"] = 99
    changed.write_text(json.dumps(summary))
    with pytest.raises(ValueError, match="filtered|source|identity"):
        compare.apply_multi_regime_comparison(
            regime_inputs=[compare.RegimeInput("v2.regime_holdout", a, af),
                           compare.RegimeInput("v2.validation", b, bf)],
            output_dir=tmp_path / "output",
        )


@pytest.mark.parametrize("rows", [[("a", "1"), ("a", "1")], [("a", "1")],
                                  [("a", "1"), ("b", "0"), ("extra", "1")]])
def test_closeout_rejects_duplicate_missing_or_extra_candidates(tmp_path, rows):
    path = tmp_path / "results.csv"
    with path.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["hypothesis_hash", "holdout_sharpe"])
        writer.writerows(rows)
    with pytest.raises(ValueError, match="duplicate|missing|unexpected|membership"):
        derive_counts_per_stratum(path, {"a": "A", "b": "B"})


def test_overlapping_prefixes_cannot_select_candidate_twice():
    args = SimpleNamespace(candidate_hashes="aaaaaaaa,aaaaaaaaaaaaaaaa", universe=None)
    with pytest.raises(ValueError, match="duplicate|already selected"):
        gate._resolve_candidate_universe(args, [{"hypothesis_hash": "a" * 16}])


@pytest.mark.parametrize("bucket", ["EXTREME", "VERY-HIGH", "high", "HIGH or EXTREME"])
def test_svr_bucket_gate_rejects_unknown_complete_tokens(bucket):
    state = HarnessState(expectations_text=(
        "## §E3 — Multi-Tier Test-Retest Grid\n"
        "| Pos | Expected 2d bucket |\n|---|---|\n"
        f"| 17 | {bucket} |\n"
    ))
    assert gate_FMT_03(state).status == "FAIL"


def test_forced_evaluation_replaces_candidate_set(tmp_path, monkeypatch):
    old = make_run(tmp_path / "run", hashes=("b" * 16,))
    replacement = make_run(tmp_path / "fixture")
    summary = json.loads((replacement / ("a" * 16) / "holdout_summary.json").read_text())
    candidate = {k: summary[k] for k in
                 ("hypothesis_hash", "position", "theme", "name", "wf_test_period_sharpe")}

    def evaluate(**kwargs):
        updated = dict(summary, run_id=kwargs["run_id"], source_batch_id="batch")
        destination = kwargs["output_dir"] / updated["hypothesis_hash"]
        destination.mkdir(parents=True)
        (destination / "holdout_summary.json").write_text(json.dumps(updated))
        return updated

    monkeypatch.setattr(sys, "argv", ["gate", "--universe", "audit",
        "--source-batch-id", "batch", "--run-id", "run", "--output-root", str(tmp_path), "--force"])
    monkeypatch.setattr(gate, "enforce_corrected_engine_lineage", lambda: summary["current_git_sha"])
    monkeypatch.setattr(gate, "_load_corrected_candidates", lambda _: [candidate])
    monkeypatch.setattr(gate, "_evaluate_one_candidate", evaluate)
    assert gate.main() == 0
    assert [p.parent.name for p in old.glob("*/holdout_summary.json")] == ["a" * 16]
    filtered = tmp_path / "filtered"
    result = apply_trade_count_filter(primary_dir=old, output_dir=filtered)
    assert result.included_count == 1


def test_filter_manifest_detects_tampering(tmp_path):
    from scripts.evaluation_artifacts import validate_run
    source = make_run(tmp_path / "source")
    output = tmp_path / "filtered"
    apply_trade_count_filter(primary_dir=source, output_dir=output)
    validate_run(output, expected_regime="v2.regime_holdout")
    candidate = output / ("a" * 16) / "holdout_summary.json"
    candidate.write_text(candidate.read_text() + " ")
    with pytest.raises(ValueError, match="hash differs"):
        validate_run(output)


def test_comparison_validates_window_before_replacing_previous_report(tmp_path):
    source = make_run(tmp_path / "source")
    summary_path = source / "holdout_summary.json"
    summary = json.loads(summary_path.read_text())
    summary["regime_window"] = {"start": "2024-01-01", "end": "2024-12-31"}
    summary_path.write_text(json.dumps(summary))
    other = make_run(tmp_path / "other", "v2.validation")
    output = tmp_path / "output"
    output.mkdir()
    (output / "prior").write_text("untouched")
    with pytest.raises(ValueError, match="regime window"):
        compare.apply_multi_regime_comparison(
            regime_inputs=[compare.RegimeInput("v2.regime_holdout", source, source),
                           compare.RegimeInput("v2.validation", other, other)],
            output_dir=output, force=True,
        )
    assert (output / "prior").read_text() == "untouched"


def test_publication_rollback_restores_prior_report(tmp_path, monkeypatch):
    from scripts import evaluation_artifacts as artifacts
    output = tmp_path / "output"
    output.mkdir()
    (output / "prior").write_text("untouched")
    replace = artifacts.os.replace

    def fail_stage(source, destination):
        if ".stage-" in Path(source).name:
            raise OSError("simulated promotion failure")
        return replace(source, destination)

    monkeypatch.setattr(artifacts.os, "replace", fail_stage)
    with pytest.raises(OSError, match="promotion failure"):
        with artifacts.staged_output_dir(output, force=True) as stage:
            (stage / "new").write_text("replacement")
    assert (output / "prior").read_text() == "untouched"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["output"]


def _registry_row(db_path, run_id, parent=None, notes="original"):
    from backtest.experiment_registry import create_table, get_connection, insert_run
    connection = get_connection(db_path)
    try:
        create_table(connection)
        insert_run(connection, {"run_id": run_id, "parent_run_id": parent,
                                "strategy_name": "synthetic", "strategy_source": "manual",
                                "notes": notes})
    finally:
        connection.close()


def test_unpaired_staged_identifiers_rejected_before_publication(tmp_path: Path) -> None:
    """An invalid staged child must not replace an existing cohort."""
    import sqlite3
    from contextlib import closing

    from scripts.evaluation_artifacts import publish_staged_registry

    target = tmp_path / "registry.sqlite"
    stage = tmp_path / "staged.sqlite"
    _registry_row(target, "parent")
    _registry_row(stage, "parent", notes="replacement")
    _registry_row(stage, "child", parent="parent")
    with closing(sqlite3.connect(stage)) as conn:
        conn.execute("UPDATE runs SET batch_id = 'batch' WHERE run_id = 'child'")
        conn.commit()
    with pytest.raises(ValueError, match="hypothesis_hash"):
        publish_staged_registry(stage, target, replace_parent="parent")
    with closing(sqlite3.connect(target)) as conn:
        assert conn.execute("SELECT run_id, notes FROM runs").fetchall() == [("parent", "original")]


def test_failed_registry_publication_rolls_back_directory_and_rows(tmp_path):
    import sqlite3
    from scripts.evaluation_artifacts import staged_output_dir, publish_staged_registry
    db = tmp_path / "registry.sqlite"
    _registry_row(db, "collision")
    output = tmp_path / "output"
    output.mkdir()
    (output / "prior").write_text("untouched")
    with pytest.raises(sqlite3.IntegrityError):
        with staged_output_dir(output, force=True,
                on_publish=lambda final: publish_staged_registry(final / "_registry.sqlite", db)) as stage:
            _registry_row(stage / "_registry.sqlite", "new")
            _registry_row(stage / "_registry.sqlite", "collision", notes="replacement")
    assert (output / "prior").read_text() == "untouched"
    with sqlite3.connect(db) as connection:
        assert connection.execute("SELECT run_id, notes FROM runs").fetchall() == [("collision", "original")]


def test_successful_registry_publication_replaces_only_matching_cohort(tmp_path):
    import sqlite3
    from scripts.evaluation_artifacts import staged_output_dir, publish_staged_registry
    db = tmp_path / "registry.sqlite"
    _registry_row(db, "parent")
    _registry_row(db, "old-child", "parent")
    _registry_row(db, "unrelated")
    output = tmp_path / "output"
    with staged_output_dir(output,
            on_publish=lambda final: publish_staged_registry(final / "_registry.sqlite", db,
                                                            replace_parent="parent")) as stage:
        _registry_row(stage / "_registry.sqlite", "parent", notes="replacement")
        _registry_row(stage / "_registry.sqlite", "new-child", "parent")
    with sqlite3.connect(db) as connection:
        assert set(connection.execute("SELECT run_id FROM runs").fetchall()) == {
            ("parent",), ("new-child",), ("unrelated",)}
