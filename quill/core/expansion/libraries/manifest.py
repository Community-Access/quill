"""A library's manifest: its name, version and what it needs (IW-LIB-1).

A library is a folder or a single file with a small manifest::

    name: Accessibility Support Replies
    version: 1.4.0
    author: Community Access
    description: Stock replies for the help desk
    min_inkwell: 1.2
    uses: fields, keys

Two lines of it are promises Inkwell keeps rather than descriptions:

* ``min_inkwell`` -- a library that needs a newer Inkwell is **refused**, with
  the reason said, rather than added and mis-expanded.
* ``uses`` -- what the library reaches for. A word Inkwell does not know is a
  feature it does not have, so that is refused too; ``keys`` and ``waits``
  are the powerful ones, and entries that use them stay off until they are
  allowed for that library (IW-LIB-8).

Words, not punctuation: the manifest is read by people as well as by Inkwell.

Pure and wx-free.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass

from quill.core.error_codes import CodedError

__all__ = [
    "KNOWN_USES",
    "MANIFEST_FILE",
    "POWERFUL_USES",
    "SUPPORTED_LEVEL",
    "LibraryManifest",
    "LibraryRefusedError",
    "manifest_from_mapping",
    "manifest_to_mapping",
    "manifest_to_text",
    "newer",
    "parse_manifest_text",
    "parse_version",
    "refusal",
    "version_text",
]

#: The library features this code reads, as a version. Not the installed
#: app's version (GATE-OWNVER): what decides whether a library can be read is
#: which features this code has, and that is a fact about the code.
SUPPORTED_LEVEL: tuple[int, ...] = (1, 0, 0)

#: A folder library's manifest, beside its ``abbreviations.json``.
MANIFEST_FILE = "inkwell-library.txt"

#: Every word ``uses`` may say. Anything else is a feature this Inkwell lacks.
KNOWN_USES: frozenset[str] = frozenset({
    "text",
    "fields",
    "dates",
    "calc",
    "formatting",
    "clipboard",
    "nesting",
    "patterns",
    "folders",
    "keys",
    "waits",
})

#: Uses that press keys or pause, so they are asked about before they are on.
POWERFUL_USES: frozenset[str] = frozenset({"keys", "waits"})

_VERSION = re.compile(r"^\d{1,6}(?:\.\d{1,6}){0,3}$")
_FIELDS = ("name", "version", "author", "description", "min_inkwell", "uses")


class LibraryRefusedError(CodedError, ValueError):
    """A library that cannot be added or updated; ``args[0]`` is said."""

    code = "QUILL-CORE-EXPANSION-LIBRARY-REFUSED"
    user_hint = "Ask whoever publishes the library, or update Quill Inkwell."


@dataclass(frozen=True, slots=True)
class LibraryManifest:
    name: str
    version: str
    author: str = ""
    description: str = ""
    min_inkwell: str = ""
    uses: tuple[str, ...] = ()

    @property
    def powerful(self) -> tuple[str, ...]:
        """The powerful features declared, in the order written."""
        return tuple(word for word in self.uses if word in POWERFUL_USES)


def parse_version(text: str) -> tuple[int, ...] | None:
    """``"1.4.0"`` as ``(1, 4, 0)``; ``None`` for anything that is not one."""
    cleaned = str(text or "").strip()
    if not _VERSION.match(cleaned):
        return None
    return tuple(int(part) for part in cleaned.split("."))


def _padded(version: tuple[int, ...]) -> tuple[int, ...]:
    return (*version, 0, 0, 0, 0)[:4]


def newer(a: str, b: str) -> bool:
    """Whether version *a* is later than *b* (an unreadable one is never newer)."""
    first, second = parse_version(a), parse_version(b)
    if first is None:
        return False
    if second is None:
        return True
    return _padded(first) > _padded(second)


def version_text(version: tuple[int, ...]) -> str:
    return ".".join(str(part) for part in version)


def _uses(raw: object) -> tuple[str, ...]:
    if isinstance(raw, (list, tuple)):
        words = [str(word) for word in raw]
    else:
        words = str(raw or "").split(",")
    found: list[str] = []
    for word in words:
        folded = " ".join(word.split()).casefold()
        if folded and folded not in found:
            found.append(folded)
    return tuple(found)


def manifest_from_mapping(raw: Mapping[str, object]) -> LibraryManifest:
    """A manifest from its stored fields; every one but name and version defaults."""

    def text(key: str) -> str:
        value = raw.get(key, "")
        return " ".join(str(value if value is not None else "").split())

    return LibraryManifest(
        name=text("name"),
        version=text("version"),
        author=text("author"),
        description=text("description"),
        min_inkwell=text("min_inkwell"),
        uses=_uses(raw.get("uses", ())),
    )


def parse_manifest_text(text: str) -> LibraryManifest:
    """The ``key: value`` lines of a folder library's manifest.

    Blank lines and lines starting with ``#`` are skipped; a key this build
    does not know is ignored, so a newer manifest still reads.
    """
    fields: dict[str, object] = {}
    for line in str(text or "").splitlines():
        stripped = line.strip().lstrip("﻿")
        if not stripped or stripped.startswith("#") or ":" not in stripped:
            continue
        key, _sep, value = stripped.partition(":")
        key = key.strip().casefold().replace(" ", "_")
        if key in _FIELDS and key not in fields:
            fields[key] = value.strip()
    return manifest_from_mapping(fields)


def manifest_to_mapping(manifest: LibraryManifest) -> dict[str, object]:
    found: dict[str, object] = {"name": manifest.name, "version": manifest.version}
    for key in ("author", "description", "min_inkwell"):
        value = getattr(manifest, key)
        if value:
            found[key] = value
    if manifest.uses:
        found["uses"] = list(manifest.uses)
    return found


def manifest_to_text(manifest: LibraryManifest) -> str:
    """The manifest as the lines a person reads (and :func:`parse_manifest_text` reads)."""
    lines = [f"name: {manifest.name}", f"version: {manifest.version}"]
    for key in ("author", "description", "min_inkwell"):
        value = getattr(manifest, key)
        if value:
            lines.append(f"{key}: {value}")
    if manifest.uses:
        lines.append("uses: " + ", ".join(manifest.uses))
    return "\n".join(lines) + "\n"


def refusal(manifest: LibraryManifest, level: tuple[int, ...] = SUPPORTED_LEVEL) -> str:
    """Why *manifest* cannot be used, as one sentence; ``""`` when it can."""
    if not manifest.name:
        return "This library has no name in its manifest, so it was not added."
    who = manifest.name
    if parse_version(manifest.version) is None:
        return (
            f"{who} has no version number Inkwell can read, so it was not added. "
            "A version is numbers and dots, such as 1.4.0."
        )
    if manifest.min_inkwell:
        needed = parse_version(manifest.min_inkwell)
        if needed is None:
            return f"{who} asks for a version of Quill Inkwell that is not a number."
        if _padded(needed) > _padded(level):
            return (
                f"{who} needs Quill Inkwell {manifest.min_inkwell} or later, and this "
                f"one reads libraries up to {version_text(level)}, so it was not added."
            )
    unknown = [word for word in manifest.uses if word not in KNOWN_USES]
    if unknown:
        listed = ", ".join(unknown)
        return f"{who} uses {listed}, which Quill Inkwell does not have, so it was not added."
    return ""
