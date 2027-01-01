"""Regression coverage for protected years inside new Proposer batch IDs."""

from collections.abc import Callable
from functools import partial
from pathlib import Path
from types import ModuleType
from unittest.mock import Mock
from uuid import UUID

import pytest

from agents.proposer import (
    batch_id,
    stage2a_smoke,
    stage2b_batch,
    stage2c_batch,
    stage2d_batch,
)
from agents.proposer.prompt_builder import build_prompt


# The second group triggered the original failure. A year inside a longer
# hex group, as in CLEAN, must still pass the word-boundary rules unchanged.
COLLISION = UUID("8c00720a-2025-4a1c-9593-e70032ea0ae1")
CLEAN = UUID("8c002025-a2b3-4a1c-9593-e70032ea0ae1")


@pytest.mark.parametrize(
    ("stage", "run"),
    [
        (stage2a_smoke, stage2a_smoke.run_stage2a),
        (stage2b_batch, stage2b_batch.run_stage2b),
        (stage2c_batch, stage2c_batch.run_stage2c),
        (stage2d_batch, stage2d_batch.run_stage2d),
    ],
    ids=["2a", "2b", "2c", "2d"],
)
def test_new_batch_skips_year_collisions(
    stage: ModuleType,
    run: Callable[..., dict],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Exercise actual dry runs without replacing the ledger's UUID source."""
    draw = Mock(side_effect=[
        COLLISION,
        UUID("8c00720a-2022-4a1c-9593-e70032ea0ae1"),
        UUID("8c00720a-2024-4a1c-9593-e70032ea0ae1"),
        CLEAN,
    ])
    monkeypatch.setattr(batch_id, "uuid4", draw)
    monkeypatch.setattr(stage, "LEDGER_PATH", tmp_path / "budget.db")
    monkeypatch.setattr(stage, "RAW_PAYLOAD_DIR", tmp_path / "payloads")

    summary = run(dry_run=True)

    assert summary["batch_id"] == str(CLEAN)
    assert draw.call_count == 4


def test_repeated_collisions_stop_before_batch_creation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A broken UUID source cannot spin or start a batch with an unsafe ID."""
    draw = Mock(side_effect=[COLLISION] * batch_id._MAX_ATTEMPTS)
    monkeypatch.setattr(batch_id, "uuid4", draw)
    ledger = tmp_path / "budget.db"
    payloads = tmp_path / "payloads"

    with pytest.raises(RuntimeError, match="batch ID"):
        stage2d_batch.run_stage2d(
            dry_run=True, _ledger_path=ledger, _payload_dir=payloads,
        )

    assert draw.call_count == batch_id._MAX_ATTEMPTS
    assert not ledger.exists()
    assert not payloads.exists()


def test_supplied_id_is_preserved_and_still_audited(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    """An existing ID cannot be replaced or exempted from full prompt checks."""
    draw = Mock(side_effect=AssertionError("unexpected new batch ID"))
    monkeypatch.setattr(batch_id, "uuid4", draw)

    with pytest.raises(SystemExit) as exc:
        stage2d_batch.run_stage2d(
            dry_run=True,
            _batch_id=str(COLLISION),
            _ledger_path=tmp_path / "budget.db",
            _payload_dir=tmp_path / "payloads",
        )

    output = capsys.readouterr().out
    assert exc.value.code == 1
    assert f"batch_id={COLLISION}" in output
    assert "ABORT: leakage audit at call 1" in output
    draw.assert_not_called()


@pytest.mark.parametrize("year", ["2022", "2024", "2025"])
def test_protected_year_in_prompt_still_aborts(
    year: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A real prompt finding must abort immediately, without drawing another ID."""
    draw = Mock(side_effect=[CLEAN])
    monkeypatch.setattr(batch_id, "uuid4", draw)
    ledger = tmp_path / "budget.db"
    monkeypatch.setattr(stage2a_smoke, "LEDGER_PATH", ledger)
    monkeypatch.setattr(
        stage2a_smoke, "build_prompt",
        partial(build_prompt, approved_examples=(f'{{"description":"Use {year} data"}}',)),
    )

    with pytest.raises(SystemExit) as exc:
        stage2a_smoke.run_stage2a(dry_run=True)

    output = capsys.readouterr().out
    assert exc.value.code == 1
    assert "ABORT: leakage audit failed" in output
    assert year in output.split("ABORT:")[-1]
    draw.assert_called_once_with()
    assert not ledger.exists()
