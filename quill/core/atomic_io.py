"""Atomic file output for writers that stream or copy (family #3844).

``storage.write_*_atomic`` covers data already in memory. Three kinds of writer
need more: a **copy** of a file that exists elsewhere, a **tool that writes its
own output file** (ffmpeg, a synthesizer), and a **stream**. Each used to open
the final destination and write, so a crash, a cancel, a full disk or a failed
tool left a truncated file -- or deleted the good one first.

:func:`atomic_output` hands the caller a sibling temp path to write to; on a
clean exit the temp file replaces the destination in one step, and on any
exception it is removed and the destination is untouched.
"""

from __future__ import annotations

import os
import shutil
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

__all__ = ["atomic_copy", "atomic_output"]


@contextmanager
def atomic_output(path: Path, *, require_nonempty: bool = False) -> Iterator[Path]:
    """Yield a temp path beside *path*; move it onto *path* only on success.

    The temp name keeps *path*'s suffix, so a tool that picks its format from
    the extension (ffmpeg) still works. *require_nonempty* turns a missing or
    empty result into ``OSError`` rather than replacing a good file with it.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.stem}.{uuid.uuid4().hex[:12]}.part{path.suffix}")
    try:
        yield temp
        if not temp.is_file():
            raise OSError(f"nothing was written to {temp.name}")
        if require_nonempty and temp.stat().st_size == 0:
            raise OSError(f"{temp.name} is empty")
        os.replace(temp, path)
    except BaseException:
        temp.unlink(missing_ok=True)
        raise


def atomic_copy(source: Path, dest: Path) -> None:
    """Copy *source* to *dest* so *dest* is either whole or untouched."""
    with atomic_output(dest) as temp:
        shutil.copyfile(source, temp)
