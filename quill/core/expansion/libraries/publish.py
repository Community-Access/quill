"""Export a group as a library: the whole team workflow, with no accounts (IW-LIB-9).

"Export Group as Library" writes a folder anybody can subscribe to:

* ``inkwell-library.txt`` -- the manifest, as lines a person can read;
* ``abbreviations.json`` -- the group's entries, without your usage counts;
* ``<name>.inkwell-library.json`` -- the same library as one file, to put on a
  web site for a web-address subscription.

Put the folder on a share, in OneDrive or Dropbox, or the single file on a
site; raise the version and export again, and everybody subscribed is told
what changed. Exporting at a version that is not newer than the one already
in the folder is refused, because nobody would be told.

``uses`` is worked out from the entries rather than asked, so a library that
presses keys always says so.

wx-free and strict-typed.
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

from quill.core.abbreviations import AUTOCORRECT_CATEGORY, Abbreviation, AbbreviationLibrary
from quill.core.expansion.libraries.content import ENTRIES_FILE, LIBRARY_SUFFIX
from quill.core.expansion.libraries.manifest import (
    MANIFEST_FILE,
    LibraryManifest,
    LibraryRefusedError,
    manifest_to_mapping,
    manifest_to_text,
    newer,
    parse_manifest_text,
    parse_version,
    refusal,
    version_text,
)

__all__ = [
    "exportable_groups",
    "export_group",
    "folder_name",
    "next_version",
    "published_version",
    "uses_of",
]

_USE_MARKS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "fields",
        (
            "${field:",
            "${input:",
            "${area:",
            "${number:",
            "${datefield:",
            "${choice:",
            "${choices:",
            "${optional:",
            "${if:",
            "${repeat:",
        ),
    ),
    ("dates", ("${date", "${time", "${day}", "${month}", "${year}")),
    ("calc", ("${calc:",)),
    (
        "formatting",
        ("${bold}", "${italic}", "${underline}", "${link:", "${list}", "${numbered list}"),
    ),
    ("clipboard", ("${clipboard}",)),
    ("nesting", ("${abbr:", "${snippet:")),
    ("folders", ("${folder:",)),
    ("keys", ("${key:",)),
    ("waits", ("${wait:",)),
)


def uses_of(entries: Sequence[Abbreviation]) -> tuple[str, ...]:
    """What *entries* reach for, as the manifest's ``uses`` words, in a fixed order."""
    found: list[str] = []
    for word, marks in _USE_MARKS:
        if any(mark in entry.expansion.lower() for entry in entries for mark in marks):
            found.append(word)
    if any(entry.pattern for entry in entries):
        found.append("patterns")
    return tuple(found)


def exportable_groups(library: AbbreviationLibrary) -> list[str]:
    """Every named group with entries, sorted; AutoCorrect is not a group to share."""
    return sorted(
        {
            a.category
            for a in library.abbreviations
            if a.category and a.category != AUTOCORRECT_CATEGORY
        },
        key=str.casefold,
    )


def folder_name(name: str) -> str:
    """A library's name as a folder name: letters, digits, spaces and dashes."""
    cleaned = re.sub(r"[^\w\- ]+", "", name, flags=re.UNICODE).strip()
    return cleaned[:80] or "Library"


def published_version(folder: Path) -> str:
    """The version already in *folder*, or ``""`` when nothing was published there."""
    try:
        text = (folder / MANIFEST_FILE).read_text(encoding="utf-8-sig")
    except OSError:
        return ""
    return parse_manifest_text(text).version


def next_version(current: str) -> str:
    """The version after *current*: its last number raised; 1.0.0 to start."""
    parsed = parse_version(current)
    if parsed is None:
        return "1.0.0"
    padded = (*parsed, 0, 0)[:3] if len(parsed) < 3 else parsed
    return version_text((*padded[:-1], padded[-1] + 1))


def _shared(entry: Abbreviation) -> dict[str, object]:
    from quill.core.abbreviations_store import entry_to_dict

    row = entry_to_dict(replace(entry, usage_count=0, last_used="", category=""))
    for private in ("usage_count", "last_used", "category"):
        row.pop(private, None)
    return row


def export_group(
    library: AbbreviationLibrary,
    group: str,
    parent: Path,
    *,
    name: str,
    version: str,
    author: str = "",
    description: str = "",
) -> Path:
    """Write *group* as a library folder under *parent*; returns the folder.

    Refused, with the reason, when the group is empty, the manifest would not
    be accepted by Inkwell itself, or the version is not newer than the one
    already published there.
    """
    members = [a for a in library.abbreviations if a.category == group]
    if not members:
        raise LibraryRefusedError(f"The {group} group has no abbreviations to export.")
    manifest = LibraryManifest(
        name=" ".join(name.split()) or group,
        version=version.strip(),
        author=" ".join(author.split()),
        description=" ".join(description.split()),
        uses=uses_of(members),
    )
    reason = refusal(manifest)
    if reason:
        raise LibraryRefusedError(reason)
    folder = parent / folder_name(manifest.name)
    before = published_version(folder)
    if before and not newer(manifest.version, before):
        raise LibraryRefusedError(
            f"The library in that folder is already at {before}. Raise the version, "
            f"to {next_version(before)} or later, so the people subscribed are told."
        )
    from quill.core.storage import write_json_atomic, write_text_atomic

    folder.mkdir(parents=True, exist_ok=True)
    rows = [_shared(entry) for entry in members]
    write_json_atomic(folder / ENTRIES_FILE, {"abbreviations": rows}, sort_keys=False)
    single = {"manifest": manifest_to_mapping(manifest), "abbreviations": rows}
    write_text_atomic(
        folder / f"{folder_name(manifest.name)}{LIBRARY_SUFFIX}",
        json.dumps(single, indent=2, ensure_ascii=False) + "\n",
    )
    # The manifest last: a subscriber who sees it changed reads entries already written.
    write_text_atomic(folder / MANIFEST_FILE, manifest_to_text(manifest))
    return folder
