"""The temporary file Open Diff in Default App hands to another program (#4699 D129).

The diff used to go to a fresh ``mkstemp`` file in the shared temp folder on
every press and was never removed: each open left a copy of the pull request's
code behind, indefinitely. Now:

* every diff is written to QUILL's own ``quill-pr-diffs`` folder under the
  temp folder (``mkstemp``: private to this user, never an existing file);
* a write that fails part-way removes its half-written file;
* the files this session wrote are removed when QUILL exits (the other
  program has read the diff by then; a file it still holds is left for the
  next sweep), and every open first sweeps copies older than a day that an
  earlier session could not remove.

Only files this module names (``pr-<number>-*.diff`` in its own folder) are
ever deleted. wx-free.
"""

from __future__ import annotations

import atexit
import os
import tempfile
import threading
import time
from pathlib import Path

__all__ = [
    "STALE_AFTER_SECONDS",
    "diff_folder",
    "remove_session_diffs",
    "sweep_stale",
    "write_diff_file",
]

STALE_AFTER_SECONDS = 24 * 60 * 60
_PREFIX = "pr-"
_SUFFIX = ".diff"

_lock = threading.Lock()
_session: list[Path] = []
_registered = False


def diff_folder(base: Path | None = None) -> Path:
    """QUILL's own folder for diffs opened in another program."""
    return (base if base is not None else Path(tempfile.gettempdir())) / "quill-pr-diffs"


def _ours(path: Path) -> bool:
    return path.name.startswith(_PREFIX) and path.name.endswith(_SUFFIX) and path.is_file()


def sweep_stale(folder: Path, *, now: float | None = None) -> int:
    """Remove this module's diffs in *folder* older than a day. Returns how many."""
    cutoff = (time.time() if now is None else now) - STALE_AFTER_SECONDS
    removed = 0
    try:
        entries = list(folder.iterdir())
    except OSError:
        return 0
    for entry in entries:
        try:
            if _ours(entry) and entry.stat().st_mtime < cutoff:
                entry.unlink()
                removed += 1
        except OSError:
            continue
    return removed


def write_diff_file(number: int | str, text: str, *, base: Path | None = None) -> Path:
    """Write *text* to a new private diff file and return its path.

    Raises :class:`OSError` if it cannot be written; no partial file remains.
    """
    folder = diff_folder(base)
    folder.mkdir(parents=True, exist_ok=True)
    sweep_stale(folder)
    safe_number = "".join(ch for ch in str(number) if ch.isalnum())[:20] or "x"
    handle, name = tempfile.mkstemp(prefix=f"{_PREFIX}{safe_number}-", suffix=_SUFFIX, dir=folder)
    path = Path(name)
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(text.encode("utf-8"))
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    _remember(path)
    return path


def _remember(path: Path) -> None:
    global _registered
    with _lock:
        _session.append(path)
        if not _registered:
            atexit.register(remove_session_diffs)
            _registered = True


def remove_session_diffs() -> int:
    """Remove every diff this session wrote (best effort). Returns how many."""
    with _lock:
        paths, _session[:] = list(_session), []
    removed = 0
    for path in paths:
        try:
            path.unlink()
            removed += 1
        except FileNotFoundError:
            continue
        except OSError:
            continue  # still held open elsewhere: the next sweep takes it
    return removed
