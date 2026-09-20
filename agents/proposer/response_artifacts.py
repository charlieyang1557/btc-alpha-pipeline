"""Resolve selected proposer attempts without rewriting historical evidence."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Mapping


def selected_response_metadata(path: Path) -> dict[str, str]:
    """Portable identity persisted alongside a successful per-call record."""
    return {
        "selected_response_path": path.name,
        "selected_response_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def resolve_response_path(
    batch_dir: Path, position: int, call_record: Mapping | None = None,
) -> Path:
    """Use verified selection when present; adapt immutable legacy attempts.

    Legacy transport errors have explicit infrastructure/model prefixes. A
    content response terminates the old retry loop, so the last non-transport
    payload is the selected attempt even if malformed (do not hide errors).
    """
    base = Path(batch_dir).resolve()
    record = call_record
    if record is None:
        summaries = [base / name for name in (
            "stage2d_summary.json", "stage2c_summary.json", "stage2b_summary.json",
        ) if (base / name).exists()]
        if len(summaries) > 1:
            raise ValueError("ambiguous proposer summaries in batch directory")
        record = {}
        if summaries:
            payload = json.loads(summaries[0].read_text(encoding="utf-8"))
            matches = [call for call in payload.get("calls", []) if call.get("position") == position]
            if len(matches) != 1:
                raise ValueError(f"expected one summary record for position {position}")
            record = matches[0]
    selected = record.get("selected_response_path")
    digest = record.get("selected_response_sha256")
    if selected is not None or digest is not None:
        if not isinstance(selected, str) or not isinstance(digest, str):
            raise ValueError("selected response requires both path and SHA-256 digest")
        relative = Path(selected)
        path = (base / relative).resolve()
        if relative.is_absolute() or not path.is_relative_to(base):
            raise ValueError("selected response path escapes outside batch directory")
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("selected response hash mismatch")
        return path

    primary = base / f"attempt_{position:04d}_response.txt"
    attempts: list[tuple[int, Path]] = [(0, primary)] if primary.is_file() else []
    for path in base.glob(f"attempt_{position:04d}_retry_*_response.txt"):
        try:
            retry = int(path.name.split("_retry_", 1)[1].split("_", 1)[0])
        except ValueError:
            continue
        attempts.append((retry, path))
    if not attempts:
        raise FileNotFoundError(f"no response payload for call {position:04d} under {base}")
    attempts.sort(key=lambda pair: pair[0], reverse=True)
    for _, path in attempts:
        text = path.read_text(encoding="utf-8").lstrip()
        if not text.startswith(("[infrastructure]", "[model]")):
            return path
    return attempts[0][1]


def load_response_text(
    batch_dir: Path, position: int, call_record: Mapping | None = None,
) -> str:
    return resolve_response_path(batch_dir, position, call_record).read_text(encoding="utf-8")
