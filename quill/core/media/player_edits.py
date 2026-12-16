"""Guarded replacement of an edited local recording, including Windows sharing locks."""

from __future__ import annotations

import hashlib
import os
import shutil
import stat
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from quill.core.file_lock import guarded_write
from quill.core.paths import app_data_dir


@dataclass(frozen=True, slots=True)
class Revision:
    device: int
    inode: int
    size: int
    modified: int
    changed: int


def revision(path: Path) -> Revision:
    """Bind an edit to the file that was opened, including a later delayed swap."""
    info = path.stat()
    if not path.is_file() or path.is_symlink() or info.st_nlink != 1:
        raise OSError("Choose a regular file with no other links.")
    if not info.st_mode & stat.S_IWUSR:
        raise OSError("This file is read-only.")
    return Revision(info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _lock(path: Path) -> Path:
    root = app_data_dir() / "Player" / "edit-locks"
    root.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(os.fsencode(os.path.normcase(path.absolute()))).hexdigest()
    return root / (key + ".lock")


@dataclass(frozen=True, slots=True)
class PreparedEdit:
    path: Path
    original: Revision
    copy: Path
    edited: Revision

    def install(self) -> bool:
        """False means the copy is still pending. Never retry over a changed file."""
        with guarded_write(self.path, lock_path=_lock(self.path), require_lock=True):
            if revision(self.path) != self.original or revision(self.copy) != self.edited:
                raise OSError("The recording or the edited copy changed. Neither was replaced.")
            try:
                os.replace(self.copy, self.path)
            except PermissionError:
                return False
        return True

    def discard(self) -> None:
        if self.copy.exists() and revision(self.copy) == self.edited:
            self.copy.unlink()


def prepare_edit(
    path: Path, expected: Revision, update: Callable[[Path], bool]
) -> PreparedEdit | None:
    """Edit a private sibling so replacement stays on one volume. No original writes."""
    if revision(path) != expected:
        raise OSError("This file changed while editing. Reopen it before saving.")
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".quill-edit-", suffix=path.suffix)
    staged = Path(name)
    keep = False
    try:
        with os.fdopen(fd, "wb") as target, path.open("rb") as source:
            shutil.copyfileobj(source, target, 1024 * 1024)
        if revision(path) != expected:
            raise OSError("This recording changed before it could be saved.")
        if not update(staged):
            return None
        if staged.stat().st_size == 0:
            raise OSError("The edited recording is empty.")
        shutil.copymode(path, staged)
        with staged.open("rb+") as stream:
            os.fsync(stream.fileno())
        edited = revision(staged)
        keep = True
        return PreparedEdit(path, expected, staged, edited)
    finally:
        if not keep:
            staged.unlink(missing_ok=True)


def place_new_file(temp: Path, dest: Path) -> None:
    """Expose only a complete new file. Never replace an unexpected sibling."""
    if os.name == "nt":
        os.rename(temp, dest)  # Windows rename fails on an existing destination
    else:
        os.link(temp, dest)
        temp.unlink()
