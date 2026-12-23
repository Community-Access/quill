"""Reversible local session-library organization."""

from __future__ import annotations

import json
import shutil
import stat
import zipfile
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from quill.core.atomic_io import atomic_output

BACKUP_FORMAT = "quill-scan-library-backup"
BACKUP_VERSION = 1
MAX_BACKUP_FILES = 10_000
MAX_BACKUP_BYTES = 8 * 1024**3
MAX_BACKUP_RATIO = 200


@dataclass(frozen=True, slots=True)
class LibraryLocation:
    root: Path
    backups: Path
    trash: Path


def library_location(root: Path) -> LibraryLocation:
    root = Path(root).expanduser()
    return LibraryLocation(root=root, backups=root / ".quill-backups", trash=root / ".quill-trash")


def ensure_library(root: Path) -> LibraryLocation:
    location = library_location(root)
    location.root.mkdir(parents=True, exist_ok=True)
    location.backups.mkdir(parents=True, exist_ok=True)
    location.trash.mkdir(parents=True, exist_ok=True)
    return location


def backup_session(session: Path, root: Path) -> Path:
    session = Path(session)
    location = ensure_library(root)
    if session.suffix.casefold() != ".qscan" or not session.is_file():
        raise FileNotFoundError("Choose an existing .qscan session.")
    target = location.backups / session.name
    counter = 2
    while target.exists():
        target = location.backups / f"{session.stem}-{counter}{session.suffix}"
        counter += 1
    shutil.copy2(session, target)
    return target


def trash_session(session: Path, root: Path) -> Path:
    session = Path(session)
    location = ensure_library(root)
    if session.suffix.casefold() != ".qscan" or not session.is_file():
        raise FileNotFoundError("Choose an existing .qscan session.")
    target = location.trash / session.name
    counter = 2
    while target.exists():
        target = location.trash / f"{session.stem}-{counter}{session.suffix}"
        counter += 1
    shutil.move(str(session), str(target))
    return target


def restore_session(trash_item: Path, root: Path) -> Path:
    trash_item = Path(trash_item)
    location = ensure_library(root)
    if not trash_item.is_file() or not trash_item.is_relative_to(location.trash):
        raise FileNotFoundError("Choose an item in the session library trash.")
    target = location.root / trash_item.name
    counter = 2
    while target.exists():
        target = location.root / f"{trash_item.stem}-{counter}{trash_item.suffix}"
        counter += 1
    shutil.move(str(trash_item), str(target))
    return target


def trashed_sessions(root: Path) -> tuple[Path, ...]:
    location = library_location(root)
    return tuple(sorted(location.trash.glob("*.qscan"))) if location.trash.is_dir() else ()


def empty_trash(root: Path) -> int:
    """Permanently remove only `.qscan` files in the library's private trash."""
    items = trashed_sessions(root)
    for item in items:
        item.unlink()
    return len(items)


def backup_library(root: Path, target: Path, *, overwrite: bool = False) -> int:
    """Create a verified, atomic ZIP of every saved library session.

    The ZIP is written and checked beside *target*, then moved onto it in one
    step, so an existing backup the person agreed to replace (*overwrite*) is
    either replaced whole or left exactly as it was.
    """
    location = ensure_library(root)
    target = Path(target)
    if target.exists() and not overwrite:
        raise FileExistsError("Choose a new library backup filename.")
    paths = sorted(
        path
        for path in location.root.rglob("*.qscan")
        if not any(
            part in {".quill-trash", ".quill-backups"}
            for part in path.relative_to(location.root).parts
        )
    )
    if not paths:
        raise ValueError("The selected library has no saved sessions to back up.")
    with atomic_output(target, require_nonempty=True) as staged:
        with zipfile.ZipFile(staged, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(
                "manifest.json",
                json.dumps({
                    "format": BACKUP_FORMAT,
                    "version": BACKUP_VERSION,
                    "sessions": [path.relative_to(location.root).as_posix() for path in paths],
                }),
                compress_type=zipfile.ZIP_STORED,
            )
            for path in paths:
                archive.write(
                    path,
                    f"sessions/{path.relative_to(location.root).as_posix()}",
                    compress_type=zipfile.ZIP_STORED,
                )
        with zipfile.ZipFile(staged) as archive:
            if archive.testzip() is not None:
                raise ValueError("The library backup failed its integrity check.")
    return len(paths)


def restore_library(backup: Path, root: Path) -> tuple[int, int]:
    """Restore valid sessions without overwriting existing or trashed files."""
    backup = Path(backup)
    location = ensure_library(root)
    restored = skipped = 0
    from quill.io.scanning.session import read_session

    with zipfile.ZipFile(backup) as archive:
        try:
            manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
        except (KeyError, UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ValueError("This is not a QUILL Scan library backup.") from error
        if (
            not isinstance(manifest, dict)
            or manifest.get("format") != BACKUP_FORMAT
            or manifest.get("version") != BACKUP_VERSION
        ):
            raise ValueError("This library backup is damaged or made by a newer version.")
        members = [
            member for member in archive.infolist() if member.filename.startswith("sessions/")
        ]
        if not members or len(members) > MAX_BACKUP_FILES:
            raise ValueError("This library backup has an invalid file count.")
        total = 0
        for member in members:
            mode = member.external_attr >> 16
            relative = Path(member.filename.removeprefix("sessions/"))
            if (
                (mode and stat.S_ISLNK(mode))
                or relative.is_absolute()
                or ".." in relative.parts
                or relative.suffix.casefold() != ".qscan"
                or "\\" in member.filename
            ):
                raise ValueError("This library backup contains an unsafe session path.")
            if member.compress_size and member.file_size / member.compress_size > MAX_BACKUP_RATIO:
                raise ValueError("This library backup expands unusually far and was refused.")
            total += member.file_size
            if total > MAX_BACKUP_BYTES:
                raise ValueError("This library backup is too large to restore.")
        with TemporaryDirectory(prefix="quill-scan-library-restore-") as temporary:
            staging = Path(temporary)
            for member in members:
                relative = Path(member.filename.removeprefix("sessions/"))
                target = location.root / relative
                if target.exists():
                    skipped += 1
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                staged = staging / f"{member.filename.count('/')}-{uuid_name(relative)}"
                with archive.open(member) as source, staged.open("wb") as output:
                    shutil.copyfileobj(source, output, 1024 * 1024)
                with TemporaryDirectory(prefix="quill-scan-restore-check-") as check:
                    try:
                        read_session(staged, Path(check))
                    except (OSError, ValueError):
                        staged.unlink(missing_ok=True)
                        skipped += 1
                        continue
                shutil.move(str(staged), str(target))
                restored += 1
    return restored, skipped


def uuid_name(path: Path) -> str:
    from hashlib import sha256

    return sha256(path.as_posix().encode("utf-8")).hexdigest() + ".qscan"
