"""Delete the temporary screen/clipboard captures QUILL writes for OCR and AI."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path


def discard_capture(path: Path | None) -> None:
    """Delete a capture QUILL wrote to the temp folder (best effort).

    Only ever called with a path the capture helpers returned, never with a
    file the user chose. A locked or already-gone file is ignored.
    """
    if path is None:
        return
    try:
        path.unlink(missing_ok=True)
    except OSError:
        pass


@contextmanager
def discard_capture_after(path: Path) -> Iterator[Path]:
    """Yield *path*, then delete it on completion, cancellation or error."""
    try:
        yield path
    finally:
        discard_capture(path)
