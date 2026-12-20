"""Optional Windows uninstall receipts for newly created custom-folder JSON.

Each manifest entry lives beside the machine's storage pointer, outside the
shared folder. A separate NTFS stream binds it to the actual file. Unsupported
volumes and lost metadata deliberately leave files behind.
"""

from __future__ import annotations

import hashlib
import os
import tempfile
import uuid
from pathlib import Path

_STREAM = ":QuillOwnerV1"


def manifest_for(path: Path) -> Path | None:
    if os.name != "nt" or not path.is_absolute() or path.suffix != ".json":
        return None
    from quill.core.storage_mode import custom_path, storage_mode_path

    pointer = storage_mode_path()
    if pointer is None or path.parent == pointer.parent or path.parent != custom_path():
        return None
    if path.parent.resolve() != path.parent or pointer.parent.resolve() != pointer.parent:
        return None
    folder = pointer.parent / "owned-files-v1"
    if folder.resolve() != folder:
        return None
    return folder / path.name


def mark(path: Path, token: str) -> None:
    Path(str(path) + _STREAM).write_bytes(token.encode("ascii"))


def marker(path: Path) -> str:
    return Path(str(path) + _STREAM).read_bytes().decode("ascii")


def _digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verified(path: Path, record: Path) -> bool:
    try:
        if not path.is_file() or path.stat().st_nlink != 1 or path.resolve() != path:
            return False
        token, digest, original = record.read_text(encoding="utf-8").split("|", 2)
        return (
            original == str(path)
            and len(token) == 32
            and marker(path) == token
            and digest == _digest(path)
        )
    except (OSError, ValueError, RuntimeError):
        return False


def prepare(path: Path, staged: Path) -> tuple[Path, str] | None:
    """Attach proof to the staged file, never to an existing user file."""
    try:
        record = manifest_for(path)
        if record is None:
            return None
        try:
            path.lstat()
        except FileNotFoundError:
            pass
        else:
            if not verified(path, record):
                return None
        token = uuid.uuid4().hex
        digest = _digest(staged)
        mark(staged, token)
        return record, f"{token}|{digest}|{path}"
    except (OSError, ValueError, RuntimeError):
        return None


def commit(receipt: tuple[Path, str] | None) -> None:
    """Record only a completed save. Missing evidence must never break a save."""
    if receipt is None:
        return
    record, value = receipt
    try:
        record.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=record.parent, delete=False) as stream:
            temp = Path(stream.name)
            stream.write(value.encode("utf-8"))
        try:
            temp.replace(record)
        finally:
            temp.unlink(missing_ok=True)
    except (OSError, ValueError):
        return
