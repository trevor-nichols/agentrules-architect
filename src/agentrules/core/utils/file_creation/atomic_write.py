"""Atomic file write helpers."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path


def atomic_write_text(path: Path, content: str, *, encoding: str = "utf-8", overwrite: bool = True) -> None:
    """Write ``content`` to ``path`` atomically.

    With ``overwrite=False``, raise FileExistsError if the destination already
    exists, even if it appeared while the temporary file was being written.
    """

    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    temp_file = Path(tmp_path)
    try:
        with os.fdopen(fd, "w", encoding=encoding) as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        if overwrite:
            os.replace(temp_file, path)
        else:
            # Publish the complete file in one step without replacing another writer's file.
            os.link(temp_file, path)
    finally:
        if temp_file.exists():
            try:
                temp_file.unlink()
            except OSError:
                pass

