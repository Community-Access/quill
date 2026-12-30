"""Prepare Cast files next to their destinations before replacing live state."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from quill.core.podcasts import public_collection_library as guarded
from quill.core.podcasts.public_collection_release import require_shared_payload
from quill.core.safe_archive import MAX_TOTAL_UNCOMPRESSED

_Revision = tuple[int, int, int]


def _revision(path: Path) -> _Revision | None:
    try:
        stat = path.stat()
    except FileNotFoundError:
        return None
    return stat.st_ino, stat.st_size, stat.st_mtime_ns


@dataclass
class _Entry:
    target: Path
    staged: Path
    previous: Path | None
    original: _Revision | None
    settings: bool
    written: _Revision | None = None


def restore_files(
    archive: ZipFile,
    files: list[tuple[ZipInfo, Path, bool]],
    write: Callable[[Path, bytes], None],
    *,
    guarded_snapshot: guarded.Snapshot | None = None,
) -> None:
    """Stage all reads, then roll back prior replacements on a failed write.

    A new edit by another window wins over rollback. Retain its predecessor
    in the staging directory and report where to recover it.
    """
    folders: dict[Path, Path] = {}
    entries: dict[Path, _Entry] = {}
    committed: list[_Entry] = []
    retain: set[Path] = set()
    try:
        for info, target, settings in files:
            if target in entries:
                raise OSError(f"Duplicate file in the backup: {target.name}")
            if settings and info.file_size > MAX_TOTAL_UNCOMPRESSED:
                raise OSError(f"Settings file too large to restore: {target.name}")
            if settings and target.name == guarded.FILENAME and info.file_size > guarded.MAX_BYTES:
                raise guarded.GuardedLibraryError("The guarded backup exceeds its size budget.")
            parent = target.parent
            if parent not in folders:
                parent.mkdir(parents=True, exist_ok=True)
                folders[parent] = Path(tempfile.mkdtemp(prefix=".cast-restore-", dir=parent))
            folder = folders[parent]
            staged = folder / f"new-{len(entries)}"
            original = _revision(target)
            with archive.open(info) as src, staged.open("xb") as dest:
                shutil.copyfileobj(src, dest, length=1024 * 1024)
            if settings:
                if target.name == guarded.FILENAME:
                    if guarded_snapshot is None or info.file_size > guarded.MAX_BYTES:
                        raise guarded.GuardedLibraryError("The guarded restore was not reviewed.")
                    guarded_payload = guarded.staged_restore_bytes(
                        guarded_snapshot, staged.read_bytes()
                    )
                    staged.write_bytes(guarded_payload)
                value = json.loads(staged.read_bytes())
                if not isinstance(value, (dict, list)):
                    raise ValueError(f"Invalid settings in {target.name}")
                if (
                    target.name != guarded.FILENAME
                    and isinstance(value, dict)
                    and (value.get("format") == guarded.FORMAT or "guarded_subscriptions" in value)
                ):
                    raise ValueError("Guarded subscriptions must remain in their private file")
                if target.name == "podcasts_library.json" and (
                    not isinstance(value, dict) or not isinstance(value.get("shows", []), list)
                ):
                    raise ValueError("Invalid podcast library")
                if target.name == "podcasts_library.json":
                    try:
                        require_shared_payload(value)
                    except ValueError as error:
                        raise OSError(str(error)) from error
                del value
            previous = None
            if original is not None:
                previous = folder / f"old-{target.name}"
                shutil.copy2(target, previous)
            entries[target] = _Entry(target, staged, previous, original, settings)

        for item in entries.values():
            if _revision(item.target) != item.original:
                raise OSError(f"{item.target.name} changed during restore. Please try again.")
            if item.settings:
                if item.target.name == guarded.FILENAME:
                    if (
                        guarded_snapshot is None
                        or guarded.load(item.target.parent) != guarded_snapshot
                    ):
                        raise guarded.GuardedLibraryError(
                            "The guarded library changed during restore."
                        )
                write(item.target, item.staged.read_bytes())
            else:
                os.replace(item.staged, item.target)
            committed.append(item)
            item.written = _revision(item.target)
    except Exception as error:
        for item in reversed(committed):
            try:
                if item.written is None or _revision(item.target) != item.written:
                    retain.add(item.staged.parent)
                elif item.previous is None:
                    item.target.unlink()
                else:
                    os.replace(item.previous, item.target)
            except OSError:
                retain.add(item.staged.parent)
        if retain:
            paths = ", ".join(str(path) for path in sorted(retain))
            raise OSError(f"Restore interrupted. Check the recovery copies in {paths}.") from error
        raise
    finally:
        for folder in folders.values():
            if folder not in retain:
                shutil.rmtree(folder, ignore_errors=True)
