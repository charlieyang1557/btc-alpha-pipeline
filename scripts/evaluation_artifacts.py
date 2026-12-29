"""Integrity checks and failure-safe publication for evaluation reports."""
from __future__ import annotations

import csv
import hashlib
import json
import os
import shutil
import tempfile
from contextlib import contextmanager
from dataclasses import replace
from functools import wraps
from pathlib import Path


def validate_output_paths(output_dir: Path, sources=()) -> Path:
    """Reject source aliases before any output or registry mutation."""
    output = Path(output_dir)
    if output.is_symlink():
        raise ValueError(f"Output must not be a symlink: {output}")
    output = output.resolve()
    for source in sources:
        source = Path(source).resolve()
        if output == source or output in source.parents or source in output.parents:
            raise ValueError(f"Output and source paths overlap: {output}, {source}")
    return output


@contextmanager
def staged_output_dir(output_dir: Path, *, sources=(), force: bool = False, on_publish=None):
    """Build beside the destination, preserving the previous report on failure.

    Directory promotion uses a rollback backup because replacing a nonempty
    directory is not portable. Callers must serialize writes to a destination.
    """
    output = validate_output_paths(output_dir, sources)
    if output.exists() and (not output.is_dir() or (any(output.iterdir()) and not force)):
        raise FileExistsError(f"Output {output} exists and is non-empty; use force=True")
    output.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=f".{output.name}.stage-", dir=output.parent))
    backup = None
    try:
        yield stage
        if output.exists():
            backup = Path(tempfile.mkdtemp(prefix=f".{output.name}.previous-", dir=output.parent))
            backup.rmdir()
            os.replace(output, backup)
        try:
            os.replace(stage, output)
            if on_publish is not None:
                on_publish(output)
        except BaseException:
            if output.exists():
                shutil.rmtree(output)
            if backup is not None:
                os.replace(backup, output)
                backup = None
            raise
        if backup is not None:
            shutil.rmtree(backup)
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def publish_staged_registry(staged_db: Path, target_db: Path, *, replace_parent: str | None = None):
    """Commit only a validated run's rows; preserve unrelated registry history.

    The producer uses a private SQLite database while it builds artifacts. This
    callback runs after directory promotion, while the previous directory is
    still available for rollback. SQLite failures roll back both publication
    and row replacement. Hard process termination between resources requires
    operator recovery from the retained directory backup.
    """
    import sqlite3
    from backtest.experiment_registry import create_table, get_connection, validate_run_identifiers

    if not staged_db.exists():
        return
    source = sqlite3.connect(staged_db)
    try:
        if not source.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='runs'").fetchone():
            return
        cursor = source.execute("SELECT * FROM runs")
        columns = [item[0] for item in cursor.description]
        rows = cursor.fetchall()
    finally:
        source.close()
    if not rows:
        return
    # Bulk publication bypasses insert_run. Validate the whole cohort before replacement.
    for row in rows:
        validate_run_identifiers(dict(zip(columns, row, strict=True)))
    destination = get_connection(target_db)
    try:
        create_table(destination)
        destination.execute("BEGIN IMMEDIATE")
        if replace_parent is not None:
            destination.execute("DELETE FROM runs WHERE run_id=? OR parent_run_id=?",
                                (replace_parent, replace_parent))
        names = ",".join('"' + name.replace('"', '""') + '"' for name in columns)
        placeholders = ",".join("?" for _ in columns)
        destination.executemany(f"INSERT INTO runs ({names}) VALUES ({placeholders})", rows)
        destination.commit()
    except BaseException:
        destination.rollback()
        raise
    finally:
        destination.close()


def atomic_report(*, source_keys=(), multi_regime=False):
    """Apply staging to a keyword-only report producer returning a dataclass."""
    def decorate(function):
        @wraps(function)
        def wrapped(**kwargs):
            output = Path(kwargs["output_dir"])
            sources = [kwargs[key] for key in source_keys]
            if multi_regime:
                sources += [p for ri in kwargs["regime_inputs"]
                            for p in (ri.unfiltered_dir, ri.filtered_dir)]
            with staged_output_dir(output, sources=sources, force=kwargs.get("force", False)) as stage:
                result = function(**dict(kwargs, output_dir=stage, force=False))
                if (stage / "holdout_summary.json").exists():
                    validate_run(stage)
                    write_candidate_manifest(stage)
            return replace(result, output_dir=output)
        return wrapped
    return decorate


def artifact_digest(run_dir: Path) -> str:
    """Content identity, independent of where an immutable run is copied."""
    digest = hashlib.sha256()
    paths = [run_dir / "holdout_summary.json", run_dir / "holdout_results.csv"]
    paths += sorted(run_dir.glob("*/holdout_summary.json"))
    for path in paths:
        digest.update(str(path.relative_to(run_dir)).encode())
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def validate_run(run_dir: Path, *, expected_regime: str | None = None) -> dict:
    """Require exact CSV/JSON membership and self-consistent run provenance."""
    run_dir = Path(run_dir)
    aggregate = json.loads((run_dir / "holdout_summary.json").read_text())
    manifest_path = run_dir / "candidate_manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text())
        expected_paths = {"holdout_summary.json", "holdout_results.csv"}
        expected_paths.update(str(p.relative_to(run_dir)) for p in run_dir.glob("*/holdout_summary.json"))
        if manifest.get("schema_version") != 1 or set(manifest.get("files", {})) != expected_paths:
            raise ValueError("Candidate manifest membership differs from run files")
        for name, expected_hash in manifest["files"].items():
            if hashlib.sha256((run_dir / name).read_bytes()).hexdigest() != expected_hash:
                raise ValueError(f"Candidate manifest content hash differs: {name}")
    candidates = {}
    for path in sorted(run_dir.iterdir()):
        if not path.is_dir() or path.name.startswith("_"):
            continue
        summary = json.loads((path / "holdout_summary.json").read_text())
        candidate_hash = summary.get("hypothesis_hash")
        if not candidate_hash or candidate_hash in candidates or path.name != candidate_hash:
            raise ValueError(f"Invalid or duplicate candidate identity in {path}")
        candidates[candidate_hash] = summary
        for key in ("source_batch_id", "run_id", "current_git_sha", "regime_key", "regime_label"):
            # Filtered JSONs intentionally inherit the original per-candidate run_id.
            if key == "run_id" and aggregate.get("derived_from_run_id"):
                if summary.get(key) != aggregate["derived_from_run_id"]:
                    raise ValueError(f"Filtered candidate source identity differs: {candidate_hash}")
                continue
            if key in aggregate and summary.get(key) != aggregate[key]:
                raise ValueError(f"candidate source identity differs for {candidate_hash}: {key}")
    with (run_dir / "holdout_results.csv").open(newline="") as stream:
        hashes = [row.get("hypothesis_hash") for row in csv.DictReader(stream)]
    if len(hashes) != len(set(hashes)) or set(hashes) != set(candidates):
        raise ValueError(f"CSV/JSON candidate membership differs in {run_dir}")
    if aggregate.get("counts", {}).get("total") != len(candidates):
        raise ValueError(f"Aggregate candidate count differs in {run_dir}")
    if expected_regime is not None:
        declared = aggregate.get("regime_key")
        if declared is None:
            trusted = json.loads(Path(__file__).with_name("legacy_evaluation_identity.json").read_text())
            declared = trusted.get(artifact_digest(run_dir))
        if declared != expected_regime:
            raise ValueError(f"Artifact regime identity {declared!r} does not match {expected_regime!r}")
        from backtest.wf_lineage import REGIME_KEY_LABEL_MAPPING
        if "regime_label" in aggregate and aggregate["regime_label"] != REGIME_KEY_LABEL_MAPPING[expected_regime]:
            raise ValueError("Artifact regime label contradicts its requested regime")
        if "regime_window" in aggregate:
            from backtest.engine import _load_regime_block_config
            block = _load_regime_block_config(regime_key=expected_regime)
            window = aggregate["regime_window"]
            if window.get("start") != block["start"] or (block["end"] is not None and window.get("end") != block["end"]):
                raise ValueError("Artifact regime window contradicts its requested regime")
    return candidates


def write_candidate_manifest(run_dir: Path):
    """Bind the complete published candidate set and summary bytes to one run."""
    paths = [run_dir / "holdout_summary.json", run_dir / "holdout_results.csv"]
    paths.extend(sorted(run_dir.glob("*/holdout_summary.json")))
    manifest = {"schema_version": 1, "files": {
        str(path.relative_to(run_dir)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in paths
    }}
    (run_dir / "candidate_manifest.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")


def validate_filtered_source(source: Path, filtered: Path):
    """A filter may select candidates but must not substitute their results."""
    for path in Path(filtered).glob("*/holdout_summary.json"):
        original = Path(source) / path.parent.name / path.name
        if not original.exists() or original.read_bytes() != path.read_bytes():
            raise ValueError(f"Filtered candidate differs from source identity: {path.parent.name}")
