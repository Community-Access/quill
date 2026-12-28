"""One remembered copy, and the words that describe it (parity.md section 6, Part 2).

An entry is text or a list of files. Pictures are a later item: the plan
describes them ("Image, 1024 by 768, from Edge"), but the first release keeps
text and file lists only, so nothing here stores image bytes.

Every entry is described in a few words before its content, because a list of
clipboard text read aloud is a wall of words: "Link: example.com", "3 files",
"Text, 4 lines". :func:`spoken_summary` adds the first few words after that,
which is what paste recent and the history list say.

The text in an entry is the person's: :class:`HistoryEntry` never puts it in
its ``repr``, so a log line or a traceback cannot carry it.

Pure and wx-free.
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import PureWindowsPath
from urllib.parse import urlsplit

__all__ = [
    "EntryKind",
    "HistoryEntry",
    "describe",
    "new_entry_id",
    "preview_words",
    "spoken_summary",
]

#: How many words of an entry are said after its description.
PREVIEW_WORDS = 8


class EntryKind(StrEnum):
    """What an entry holds."""

    TEXT = "text"
    FILES = "files"


def new_entry_id() -> str:
    """A fresh entry id: 32 lowercase hexadecimal characters, like Clipman's."""
    return secrets.token_hex(16)


@dataclass(slots=True)
class HistoryEntry:
    """One remembered copy.

    *text* is the copied text; for a file list it is the paths, one per line,
    so search and paste both work on what a person would type. *files* keeps
    the paths themselves. *origin* is ``""`` for a copy Inkwell saw and
    ``"clipman"`` for an entry brought in from a Clipman snapshot.
    """

    entry_id: str
    kind: EntryKind
    text: str
    created_ms: int
    last_used_ms: int
    files: tuple[str, ...] = ()
    name: str = ""
    pinned: bool = False
    copy_count: int = 1
    source_program: str = ""
    origin: str = ""
    group: str = field(default="")

    def __repr__(self) -> str:  # the words are the person's: never in a log line
        return (
            f"HistoryEntry(id={self.entry_id!r}, kind={self.kind.value}, "
            f"<{len(self.text)} characters>, pinned={self.pinned})"
        )

    def content_key(self) -> tuple[str, str]:
        """What makes two copies "the same" for de-duplication."""
        return (self.kind.value, self.text)

    def to_mapping(self) -> dict[str, object]:
        return {
            "id": self.entry_id,
            "kind": self.kind.value,
            "text": self.text,
            "files": list(self.files),
            "name": self.name,
            "pinned": self.pinned,
            "created_ms": self.created_ms,
            "last_used_ms": self.last_used_ms,
            "copy_count": self.copy_count,
            "source_program": self.source_program,
            "origin": self.origin,
            "group": self.group,
        }

    @classmethod
    def from_mapping(cls, raw: object) -> HistoryEntry | None:
        """An entry from its saved shape, or None for anything unusable."""
        if not isinstance(raw, dict):
            return None
        text = raw.get("text")
        entry_id = raw.get("id")
        if not isinstance(text, str) or not text or not isinstance(entry_id, str) or not entry_id:
            return None
        try:
            kind = EntryKind(str(raw.get("kind", EntryKind.TEXT.value)))
        except ValueError:
            return None
        files_raw = raw.get("files", [])
        files = (
            tuple(str(item) for item in files_raw if isinstance(item, str))
            if isinstance(files_raw, list)
            else ()
        )
        return cls(
            entry_id=entry_id,
            kind=kind,
            text=text,
            created_ms=_as_int(raw.get("created_ms")),
            last_used_ms=_as_int(raw.get("last_used_ms")),
            files=files,
            name=str(raw.get("name", "") or ""),
            pinned=raw.get("pinned") is True,
            copy_count=max(1, _as_int(raw.get("copy_count"), 1)),
            source_program=str(raw.get("source_program", "") or ""),
            origin=str(raw.get("origin", "") or ""),
            group=str(raw.get("group", "") or ""),
        )


def _as_int(value: object, default: int = 0) -> int:
    if isinstance(value, bool):
        return default
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    return default


def _single_line(text: str) -> str:
    return text.strip() if "\n" not in text.strip() else ""


def _link_host(text: str) -> str:
    """The host of *text* when the whole of it is one web address, else ``""``."""
    candidate = _single_line(text)
    if not candidate or any(ch.isspace() for ch in candidate):
        return ""
    try:
        parts = urlsplit(candidate)
    except ValueError:
        return ""
    if parts.scheme.lower() not in ("http", "https") or not parts.hostname:
        return ""
    host = parts.hostname
    return host[4:] if host.startswith("www.") else host


def _looks_like_path(text: str) -> bool:
    candidate = _single_line(text).strip('"')
    if len(candidate) < 3:
        return False
    if candidate.startswith("\\\\"):
        return True
    return candidate[1:3] == ":\\" and candidate[0].isalpha()


def describe(entry: HistoryEntry) -> str:
    """What kind of thing *entry* is, in a few words, before any of its content."""
    if entry.kind is EntryKind.FILES:
        count = len(entry.files)
        if count == 1:
            return f"File: {PureWindowsPath(entry.files[0]).name or entry.files[0]}"
        return f"{count} files"
    host = _link_host(entry.text)
    if host:
        return f"Link: {host}"
    if _looks_like_path(entry.text):
        return f"Path: {_single_line(entry.text).strip(chr(34))}"
    lines = entry.text.strip("\n").count("\n") + 1
    return "Text, 1 line" if lines == 1 else f"Text, {lines} lines"


def preview_words(text: str, words: int = PREVIEW_WORDS) -> str:
    """The first *words* words of *text* on one line, with "..." when there are more."""
    parts = text.split()
    if len(parts) <= words:
        return " ".join(parts)
    return " ".join(parts[:words]) + "..."


def spoken_summary(entry: HistoryEntry) -> str:
    """What paste recent and the history list say for *entry*.

    A named entry is said by its name, then what kind of thing it is; an
    unnamed one by its kind and its first few words. A link or a path already
    says everything in its description, so its words are not repeated.
    """
    kind = describe(entry)
    if entry.name:
        return f"{entry.name}, {kind}"
    if entry.kind is EntryKind.FILES or kind.startswith(("Link:", "Path:")):
        return kind
    return f"{kind}: {preview_words(entry.text)}"
