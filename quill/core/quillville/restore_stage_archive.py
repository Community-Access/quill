"""One atomic, backwards-readable family restore archive and its approved identity."""

from __future__ import annotations

import hashlib
import json
import os
import zipfile
import zlib
from dataclasses import dataclass
from pathlib import Path

from quill.core.quillville.backup import (
    FORMAT_VERSION,
    MANIFEST_NAME,
    BackupContents,
    describe_backup,
)
from quill.core.safe_archive import DecompressionBombError, check_zip_safety
from quill.core.storage import retry_on_transient_lock

_PREFIX = b"QUILL-STAGED-RESTORE/1\n"
_FAMILY_PREFIX = b"QUILL-STAGED-RESTORE/"
_MAX_COMMENT = 8192
_MAX_BACKUP = 256 * 1024 * 1024
_MAX_ARCHIVE = _MAX_BACKUP + 4 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class RestoreReview:
    contents: BackupContents
    fingerprint: str


def _fingerprint(path: Path) -> str:
    if path.stat().st_size > _MAX_ARCHIVE:
        raise ValueError("Family backup is too large.")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def review_restore_source(path: Path) -> RestoreReview | None:
    """Validate complete bytes before showing or relying on the app inventory."""
    try:
        fingerprint = _fingerprint(path)
        with zipfile.ZipFile(path) as archive:
            check_zip_safety(archive, max_total=_MAX_BACKUP)
            names = archive.namelist()
            if len(set(names)) != len(names) or archive.testzip():
                return None
            manifest = json.loads(archive.read(MANIFEST_NAME))
            if (
                not isinstance(manifest, dict)
                or type(manifest.get("format")) is not int
                or not 1 <= manifest["format"] <= FORMAT_VERSION
            ):
                return None
            contents = describe_backup(path)
            if contents is None:
                return None
            declared = {f"apps/{name}" for name in contents.files}
            actual = {name for name in names if name.startswith("apps/") and not name.endswith("/")}
            if actual != declared:
                return None
            for name in declared:
                # A backup carries text and sounds too (format 2); JSON must parse.
                if name.lower().endswith(".json"):
                    json.loads(archive.read(name))
        if (
            not contents.apps
            or len({key for key, _name in contents.apps}) != len(contents.apps)
            or _fingerprint(path) != fingerprint
        ):
            return None
        return RestoreReview(contents, fingerprint)
    except (
        DecompressionBombError,
        OSError,
        KeyError,
        ValueError,
        TypeError,
        RuntimeError,
        NotImplementedError,
        EOFError,
        zipfile.BadZipFile,
        zlib.error,
    ):
        return None


def _valid_basename(name: object) -> bool:
    return (
        isinstance(name, str)
        and 0 < len(name) <= 255
        and name not in (".", "..")
        and not any(char in name for char in ("/", "\\", ":"))
        and not any(ord(char) < 32 for char in name)
    )


def copy_approved_archive(source: Path, temp: Path) -> None:
    """Copy only bounded bytes; a source growing during copy is refused."""
    total = 0
    with source.open("rb") as incoming, temp.open("wb") as outgoing:
        while chunk := incoming.read(1024 * 1024):
            total += len(chunk)
            if total > _MAX_ARCHIVE:
                raise ValueError("Family backup is too large.")
            outgoing.write(chunk)


def stage_comment(path: Path, source_name: str, review: RestoreReview) -> None:
    """Put the exact source display name and approved app keys into the temporary ZIP."""
    if not _valid_basename(source_name):
        raise ValueError("Invalid family backup filename.")
    comment = _PREFIX + json.dumps(
        {"source": source_name, "apps": [key for key, _name in review.contents.apps]},
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    if len(comment) > _MAX_COMMENT:
        raise ValueError("Family restore approval is too large.")
    with zipfile.ZipFile(path, "a") as archive:
        archive.comment = comment


def staged_source_name(path: Path, review: RestoreReview, legacy_note: Path) -> str | None:
    """Return the approved source basename; reject malformed/mismatched legacy notes."""
    try:
        with zipfile.ZipFile(path) as archive:
            comment = archive.comment
        apps: list[str] | list[list[str]]
        if comment.startswith(_FAMILY_PREFIX):
            if not comment.startswith(_PREFIX) or len(comment) > _MAX_COMMENT:
                return None
            raw = json.loads(comment[len(_PREFIX) :].decode("utf-8"))
            apps = [key for key, _name in review.contents.apps]
        else:
            if not legacy_note.exists():
                return path.name
            if legacy_note.stat().st_size > _MAX_COMMENT:
                return None
            raw = json.loads(legacy_note.read_text(encoding="utf-8"))
            apps = [list(item) for item in review.contents.apps]
        if (
            not isinstance(raw, dict)
            or not _valid_basename(raw.get("source"))
            or raw.get("apps") != apps
        ):
            return None
        return str(raw["source"])
    except (OSError, ValueError, UnicodeError, zipfile.BadZipFile):
        return None


def publish_family_restore_archive(temp: Path, archive: Path) -> None:
    """Durable same-directory atomic replacement; older app readers use this ZIP."""
    with temp.open("rb+") as stream:
        stream.flush()
        os.fsync(stream.fileno())
    retry_on_transient_lock(lambda: temp.replace(archive))


def move_family_restore_archive(source: Path, target: Path) -> None:
    """Claim or retain one exact ZIP without replacing any recovery archive."""
    if target.exists():
        raise FileExistsError("Family restore recovery copy already exists.")
    source.rename(target)
