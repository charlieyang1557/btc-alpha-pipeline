"""Sibling staging preserves a readable canonical parquet on publication failure."""
from __future__ import annotations

from contextlib import contextmanager
import os
from pathlib import Path
import tempfile
from collections.abc import Callable, Iterator

import pandas as pd
import pyarrow.parquet as pq


@contextmanager
def staged_parquet(path: Path, before_replace: Callable[[], object] | None = None) -> Iterator[Path]:
    """Promote only a closed, readable parquet; clean up on every failed path."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, filename = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".staging", dir=path.parent)
    os.close(fd)
    staging = Path(filename)
    try:
        yield staging
        pq.read_metadata(staging)  # reject an incomplete or non-Parquet write
        with staging.open("rb") as handle:
            os.fsync(handle.fileno())
        if before_replace is not None:
            before_replace()
        staging.replace(path)
    finally:
        staging.unlink(missing_ok=True)


def atomic_write_parquet(frame: pd.DataFrame, path: Path, *, before_replace: Callable[[], object] | None = None) -> None:
    with staged_parquet(path, before_replace=before_replace) as staging:
        frame.to_parquet(staging, engine="pyarrow", index=False)
