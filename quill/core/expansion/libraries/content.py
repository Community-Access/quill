"""Reading a library: a single file, or a folder with a manifest (IW-LIB-1, IW-LIB-8).

Two shapes, both plain data:

* **a single file** (``*.inkwell-library.json``), which is also what a web
  address serves::

      {"manifest": {"name": "...", "version": "1.4.0", ...},
       "abbreviations": [{"abbreviation": "sig", "expansion": "..."}, ...]}

* **a folder** holding ``inkwell-library.txt`` (the manifest, as ``key: value``
  lines) and ``abbreviations.json`` (the entries, in the same shape as an
  Inkwell export).

**Data only.** Nothing in a library is ever run: the two files are read as
JSON and text and nothing else in the folder is opened. Usage counts a
library carries are dropped, because a subscribed entry's statistics stay on
this computer (IW-LIB-8). Sizes are bounded, so a wrong file is refused rather
than read into memory whole.

Pure and wx-free; the only I/O is reading the paths it is given.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from pathlib import Path

from quill.core.abbreviations import Abbreviation
from quill.core.expansion.libraries.manifest import (
    MANIFEST_FILE,
    LibraryManifest,
    LibraryRefusedError,
    manifest_from_mapping,
    parse_manifest_text,
    refusal,
)

__all__ = [
    "ENTRIES_FILE",
    "LIBRARY_SUFFIX",
    "MAX_ENTRIES",
    "MAX_LIBRARY_BYTES",
    "LibraryContent",
    "library_files",
    "parse_library_bytes",
    "read_library_path",
]

#: A folder library's entries, beside its manifest.
ENTRIES_FILE = "abbreviations.json"
#: A single-file library's name ends with this.
LIBRARY_SUFFIX = ".inkwell-library.json"
#: The largest library read, in bytes, and the most entries kept.
MAX_LIBRARY_BYTES = 4 * 1024 * 1024
MAX_ENTRIES = 5000


@dataclass(slots=True)
class LibraryContent:
    """One library as it was read: its manifest and its entries."""

    manifest: LibraryManifest
    entries: list[Abbreviation] = field(default_factory=list)
    #: Entries left out, each with its reason, to say once.
    skipped: list[str] = field(default_factory=list)


def _read_bounded(path: Path) -> bytes:
    try:
        size = path.stat().st_size
    except OSError as error:
        raise LibraryRefusedError(f"{path.name} could not be read.") from error
    if size > MAX_LIBRARY_BYTES:
        raise LibraryRefusedError(
            f"{path.name} is larger than a library can be, so it was not read."
        )
    try:
        return path.read_bytes()
    except OSError as error:
        raise LibraryRefusedError(f"{path.name} could not be read.") from error


def _entries(rows: object, name: str) -> tuple[list[Abbreviation], list[str]]:
    from quill.core.abbreviations_store import entry_from_dict

    if not isinstance(rows, list):
        raise LibraryRefusedError(f"{name} has no list of abbreviations, so it was not added.")
    kept: list[Abbreviation] = []
    skipped: list[str] = []
    seen: set[str] = set()
    for index, raw in enumerate(rows):
        if len(kept) >= MAX_ENTRIES:
            skipped.append(f"Everything after the first {MAX_ENTRIES} entries was left out.")
            break
        if not isinstance(raw, dict):
            skipped.append(f"Entry {index + 1} is not an abbreviation.")
            continue
        try:
            entry = entry_from_dict(raw)
        except (TypeError, ValueError):
            skipped.append(f"Entry {index + 1} could not be read.")
            continue
        trigger = entry.abbreviation.strip()
        if not trigger:
            skipped.append(f"Entry {index + 1} has no trigger.")
            continue
        # A stable identity inside the library: its own id if it gave one,
        # else its trigger, so an update can say what changed.
        own_id = str(raw.get("id") or "").strip() or trigger.casefold()
        if own_id in seen:
            own_id = f"{own_id}#{index}"
        seen.add(own_id)
        kept.append(replace(entry, id=own_id, abbreviation=trigger, usage_count=0, last_used=""))
    return kept, skipped


def _checked(manifest: LibraryManifest) -> LibraryManifest:
    reason = refusal(manifest)
    if reason:
        raise LibraryRefusedError(reason)
    return manifest


def parse_library_bytes(data: bytes) -> LibraryContent:
    """A single-file library from its bytes (a file on disk, or a web address)."""
    if len(data) > MAX_LIBRARY_BYTES:
        raise LibraryRefusedError("That library is larger than a library can be.")
    try:
        raw = json.loads(data.decode("utf-8-sig"))
    except (UnicodeDecodeError, ValueError) as error:
        raise LibraryRefusedError(
            "That is not an Inkwell library: it could not be read as one."
        ) from error
    if not isinstance(raw, dict) or not isinstance(raw.get("manifest"), dict):
        raise LibraryRefusedError("That is not an Inkwell library: it has no manifest.")
    manifest = _checked(manifest_from_mapping(raw["manifest"]))
    entries, skipped = _entries(raw.get("abbreviations"), manifest.name)
    return LibraryContent(manifest=manifest, entries=entries, skipped=skipped)


def library_files(path: Path) -> list[Path]:
    """The files a library at *path* is read from: what is watched for changes."""
    if path.is_dir():
        return [path / MANIFEST_FILE, path / ENTRIES_FILE]
    if path.name.casefold() == MANIFEST_FILE:
        return [path, path.with_name(ENTRIES_FILE)]
    return [path]


def read_library_path(path: Path) -> LibraryContent:
    """The library at *path*: a folder, its manifest file, or a single file."""
    folder = path if path.is_dir() else None
    if folder is None and path.name.casefold() == MANIFEST_FILE:
        folder = path.parent
    if folder is None:
        if not path.is_file():
            raise LibraryRefusedError(f"{path} is not there any more.")
        return parse_library_bytes(_read_bounded(path))
    manifest_path = folder / MANIFEST_FILE
    if not manifest_path.is_file():
        raise LibraryRefusedError(
            f"The folder {folder.name} has no {MANIFEST_FILE}, so it is not a library."
        )
    manifest_bytes = _read_bounded(manifest_path)
    manifest = _checked(parse_manifest_text(manifest_bytes.decode("utf-8-sig", "replace")))
    entries_path = folder / ENTRIES_FILE
    if not entries_path.is_file():
        raise LibraryRefusedError(f"{manifest.name} has no {ENTRIES_FILE} beside its manifest.")
    try:
        raw = json.loads(_read_bounded(entries_path).decode("utf-8-sig"))
    except (UnicodeDecodeError, ValueError) as error:
        raise LibraryRefusedError(f"The entries of {manifest.name} could not be read.") from error
    rows = raw.get("abbreviations") if isinstance(raw, dict) else raw
    entries, skipped = _entries(rows, manifest.name)
    return LibraryContent(manifest=manifest, entries=entries, skipped=skipped)
