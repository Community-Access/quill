"""Copy-then-switch-then-delete for a Data Folder move (issue #615 follow-up).

A move used to be a ``shutil.move`` per top-level entry. Onto another drive
that is a copy followed by a delete, so a failure part way through one entry
left a half-copied folder at the destination; the next launch then refused
the whole move with "<name> already exists at the destination", forever.

The move is now three phases, and the old data outlives every failure:

1. **Copy** every entry into the destination, under a manifest
   (``.quill-move-in-progress.json``) naming the source and the entries this
   move owns there. The manifest is written *before* the first byte is
   copied, so a retry after any interruption knows which destination entries
   are its own half-finished work (removed and copied again) and which belong
   to somebody else (refused, untouched).
2. **Verify** the copy against the source -- every file present, same size --
   and only then let the caller switch the active location.
3. **Delete** the old copies, after the switch. A file that cannot be removed
   is reported, never fatal: the move has already happened.

Wx-free, like the rest of ``quill.core``.
"""

from __future__ import annotations

import os
import shutil
from contextlib import suppress
from functools import partial
from pathlib import Path

from quill.core.storage import read_json, retry_on_transient_lock, write_json_atomic

MOVE_MANIFEST_NAME = ".quill-move-in-progress.json"


def _remove(path: Path) -> None:
    """Delete a file, link or folder tree (no-op when already gone)."""
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    elif os.path.lexists(path):
        path.unlink()


def _copy_file(source: str, dest: str) -> object:
    # Looked up at call time so a test can stand in for a failing drive.
    return shutil.copy2(source, dest)


def _copy_entry(source: Path, dest: Path) -> None:
    def copy() -> None:
        _remove(dest)  # a previous attempt's partial copy, owned by this move
        if source.is_dir() and not source.is_symlink():
            shutil.copytree(source, dest, symlinks=True, copy_function=_copy_file)
        else:
            _copy_file(str(source), str(dest))

    retry_on_transient_lock(copy)


def _tree_sizes(root: Path) -> dict[str, int]:
    """Relative path -> size for every file under ``root`` (or ``root`` itself)."""
    if not root.is_dir() or root.is_symlink():
        return {"": root.lstat().st_size}
    sizes: dict[str, int] = {}
    for folder, _dirs, files in os.walk(root):
        for name in files:
            path = Path(folder) / name
            sizes[str(path.relative_to(root))] = path.lstat().st_size
    return sizes


def _owned_entries(manifest: Path, source: Path) -> set[str]:
    """Entries an earlier, unfinished copy from ``source`` left at the destination."""
    document = read_json(manifest, default=None)
    if not isinstance(document, dict) or document.get("source") != str(source):
        return set()
    entries = document.get("entries")
    if not isinstance(entries, list):
        return set()
    return {name for name in entries if isinstance(name, str) and name}


def copy_into(source: Path, target: Path, names: list[str]) -> None:
    """Phases 1 and 2: copy ``names`` from ``source`` into ``target`` and verify.

    Raises ``FileExistsError`` before touching anything when ``target`` holds
    an entry this move does not own. On any other failure the partial copy is
    removed where possible; whatever cannot be removed stays listed in the
    manifest, so the next attempt overwrites it instead of refusing.
    """
    target.mkdir(parents=True, exist_ok=True)
    manifest = target / MOVE_MANIFEST_NAME
    owned = _owned_entries(manifest, source)
    conflicts = [n for n in names if os.path.lexists(target / n) and n not in owned]
    if conflicts:
        raise FileExistsError(f"{conflicts[0]} already exists at the destination")
    owned |= set(names)
    write_json_atomic(manifest, {"source": str(source), "entries": sorted(owned)})
    try:
        for name in sorted(owned - set(names)):
            _remove(target / name)  # left by an earlier attempt, gone from the source
        for name in names:
            _copy_entry(source / name, target / name)
        for name in names:
            if _tree_sizes(source / name) != _tree_sizes(target / name):
                raise OSError(f"The copy of {name} at {target} does not match the original")
    except (OSError, RuntimeError, ValueError):
        discard_copy(target, names)
        raise


def discard_copy(target: Path, names: list[str]) -> None:
    """Best-effort removal of this move's copies, then of the manifest.

    The manifest goes only when every copy did, so a leftover is still owned.
    """
    leftover = False
    for name in names:
        try:
            _remove(target / name)
        except OSError:
            leftover = True
    if not leftover:
        with suppress(OSError):
            (target / MOVE_MANIFEST_NAME).unlink(missing_ok=True)


def finish_copy(target: Path) -> None:
    """After the switch: the destination is the active folder, not a copy in progress."""
    with suppress(OSError):
        (target / MOVE_MANIFEST_NAME).unlink(missing_ok=True)


def delete_originals(source: Path, names: list[str]) -> list[str]:
    """Phase 3: remove the old copies. Returns the names that could not be removed."""
    remaining: list[str] = []
    for name in names:
        try:
            retry_on_transient_lock(partial(_remove, source / name))
        except (OSError, RuntimeError):
            remaining.append(name)
    return remaining
