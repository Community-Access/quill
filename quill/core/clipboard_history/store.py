"""The clipboard history itself, encrypted at rest (parity.md section 6, Part 2).

Newest first. A repeat of something already kept moves it to the top rather
than adding it again, and keeps its name and pin. When the history is full the
oldest **unpinned** entry goes; pinned entries are never evicted and never
expire. With ``keep_days`` set, unpinned entries older than that go too.

**Never written in plain text.** The whole history is serialised, handed to a
:class:`Protector` (DPAPI on Windows, scoped to the signed-in user:
:class:`quill.platform.windows.clipboard_history_windows.DpapiProtector`) and
only the protected token reaches the disk. With no protector -- not Windows,
or DPAPI unavailable -- the history lives in memory only and says so
(:attr:`HistoryStore.persistent`), rather than falling back to a readable file.

Pictures are kept beside it, one protected file each
(:class:`quill.core.clipboard_history.images.ImageStore`), and go when their
entry goes; at most :data:`~quill.core.clipboard_history.images.MAX_IMAGES_KEPT`
are kept, the oldest unpinned first.

A file that cannot be read back (another account's, damaged) is moved aside
with :func:`quill.core.storage.quarantine_damaged`, never overwritten, and the
history starts empty with :attr:`HistoryStore.load_problem` saying why.

Pure and wx-free. Thread-safe: the listener thread adds while the UI reads.
"""

from __future__ import annotations

import json
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from quill.core.clipboard_history.images import (
    IMAGES_FOLDER,
    MAX_IMAGES_KEPT,
    ImageStore,
    image_digest,
)
from quill.core.clipboard_history.model import EntryKind, HistoryEntry, new_entry_id
from quill.core.error_codes import CodedError
from quill.core.list_search import SearchTerms
from quill.core.storage import quarantine_damaged, read_json_or_default, write_json_atomic

__all__ = [
    "HISTORY_FILENAME",
    "AddResult",
    "HistoryStore",
    "HistoryStoreError",
    "Protector",
]

HISTORY_FILENAME = "clipboard_history.json"
_FORMAT = "quill-clipboard-history"
_VERSION = 1
_DAY_MS = 86_400_000


class HistoryStoreError(CodedError):
    """The history file exists but cannot be decrypted or understood."""

    code = "QUILL-CORE-CLIPHIST-STORE-UNREADABLE"
    user_hint = "The clipboard history started empty; the old file was kept beside it."


class Protector(Protocol):
    """Encrypts text for the disk and back. DPAPI on Windows."""

    def protect(self, text: str) -> str: ...

    def unprotect(self, token: str) -> str: ...


@dataclass(frozen=True, slots=True)
class AddResult:
    """What one :meth:`HistoryStore.add` did."""

    entry: HistoryEntry
    added: bool
    moved_to_top: bool


def _now_ms() -> int:
    return int(time.time() * 1000)


class HistoryStore:
    """Newest-first clipboard history with pins, names, search and an encrypted file."""

    def __init__(
        self,
        path: Path,
        protector: Protector | None,
        *,
        max_entries: int,
        keep_days: int = 0,
        clock: Callable[[], int] | None = None,
    ) -> None:
        self._path = path
        self._protector = protector
        self._max_entries = max(1, max_entries)
        self._keep_days = max(0, keep_days)
        self._clock = clock or _now_ms
        self._entries: list[HistoryEntry] = []
        self._lock = threading.RLock()
        self._images = ImageStore(path.parent / IMAGES_FOLDER, protector)
        self.load_problem = ""
        self._load()

    # -- facts --

    @property
    def path(self) -> Path:
        return self._path

    @property
    def persistent(self) -> bool:
        """Whether the history survives a restart (an encrypted file is possible)."""
        return self._protector is not None

    def __len__(self) -> int:
        with self._lock:
            return len(self._entries)

    def entries(self) -> list[HistoryEntry]:
        """Every entry, newest first."""
        with self._lock:
            return list(self._entries)

    def recent(self, position: int) -> HistoryEntry | None:
        """The *position*-th most recent entry, counted from 1, or None."""
        with self._lock:
            if 1 <= position <= len(self._entries):
                return self._entries[position - 1]
            return None

    def get(self, entry_id: str) -> HistoryEntry | None:
        with self._lock:
            return next((e for e in self._entries if e.entry_id == entry_id), None)

    def image_data(self, entry_id: str) -> bytes | None:
        """The picture of image entry *entry_id*, or None when it is not kept."""
        entry = self.get(entry_id)
        if entry is None or entry.kind is not EntryKind.IMAGE:
            return None
        return self._images.get(entry_id)

    def search(self, query: str) -> list[HistoryEntry]:
        """Entries whose name, text or source holds *query*'s words, in any order."""
        terms = SearchTerms(query)
        with self._lock:
            return [
                entry
                for entry in self._entries
                if terms.found_in_fields((entry.name, entry.text, entry.source_program))
            ]

    # -- changes --

    def set_limits(self, *, max_entries: int, keep_days: int) -> None:
        with self._lock:
            self._max_entries = max(1, max_entries)
            self._keep_days = max(0, keep_days)
            if self._trim():
                self._save()

    def add(
        self,
        text: str,
        *,
        kind: EntryKind = EntryKind.TEXT,
        files: tuple[str, ...] = (),
        source_program: str = "",
        name: str = "",
        origin: str = "",
        group: str = "",
        pinned: bool = False,
    ) -> AddResult:
        """Keep *text* at the top; a repeat moves the existing entry instead."""
        now = self._clock()
        with self._lock:
            for index, entry in enumerate(self._entries):
                if entry.kind is kind and entry.text == text:
                    entry.last_used_ms = now
                    entry.copy_count += 1
                    if name and not entry.name:
                        entry.name = name
                    entry.pinned = entry.pinned or pinned
                    moved = index != 0
                    if moved:
                        del self._entries[index]
                        self._entries.insert(0, entry)
                    self._save()
                    return AddResult(entry=entry, added=False, moved_to_top=moved)
            entry = HistoryEntry(
                entry_id=new_entry_id(),
                kind=kind,
                text=text,
                created_ms=now,
                last_used_ms=now,
                files=files,
                name=name.strip(),
                pinned=pinned,
                source_program=source_program,
                origin=origin,
                group=group,
            )
            self._entries.insert(0, entry)
            self._trim()
            self._save()
            return AddResult(entry=entry, added=True, moved_to_top=False)

    def add_image(
        self, data: bytes, *, width: int, height: int, source_program: str = ""
    ) -> AddResult | None:
        """Keep a picture at the top; None when it could not be saved.

        The same picture copied again moves its entry to the top, as a repeated
        text does.
        """
        digest = image_digest(data)
        now = self._clock()
        with self._lock:
            for index, entry in enumerate(self._entries):
                if entry.kind is EntryKind.IMAGE and entry.image_digest == digest:
                    entry.last_used_ms = now
                    entry.copy_count += 1
                    if index:
                        del self._entries[index]
                        self._entries.insert(0, entry)
                    self._save()
                    return AddResult(entry=entry, added=False, moved_to_top=index != 0)
            entry = HistoryEntry(
                entry_id=new_entry_id(),
                kind=EntryKind.IMAGE,
                text="",
                created_ms=now,
                last_used_ms=now,
                source_program=source_program,
                image_width=width,
                image_height=height,
                image_bytes=len(data),
                image_digest=digest,
            )
            if not self._images.put(entry.entry_id, data):
                return None
            self._entries.insert(0, entry)
            self._trim()
            self._save()
            return AddResult(entry=entry, added=True, moved_to_top=False)

    def set_pinned(self, entry_id: str, pinned: bool) -> bool:
        return self._change(entry_id, lambda entry: setattr(entry, "pinned", pinned))

    def rename(self, entry_id: str, name: str) -> bool:
        """Name an entry; an empty name clears it, so it is said by its words again."""
        return self._change(entry_id, lambda entry: setattr(entry, "name", name.strip()))

    def touch(self, entry_id: str) -> bool:
        """Note that an entry was just used (pasted), without moving it."""
        now = self._clock()
        return self._change(entry_id, lambda entry: setattr(entry, "last_used_ms", now))

    def delete(self, entry_id: str) -> bool:
        with self._lock:
            for index, entry in enumerate(self._entries):
                if entry.entry_id == entry_id:
                    del self._entries[index]
                    self._save()
                    return True
            return False

    def clear(self, *, keep_pinned: bool = False) -> int:
        """Remove every entry (or every unpinned one). Returns how many went."""
        with self._lock:
            before = len(self._entries)
            self._entries = [e for e in self._entries if keep_pinned and e.pinned]
            self._save()
            return before - len(self._entries)

    def wipe(self) -> None:
        """Forget everything, in memory and on disk: what turning history off does."""
        with self._lock:
            self._entries = []
            self._path.unlink(missing_ok=True)
            self._images.wipe()

    def _change(self, entry_id: str, change: Callable[[HistoryEntry], None]) -> bool:
        with self._lock:
            entry = next((e for e in self._entries if e.entry_id == entry_id), None)
            if entry is None:
                return False
            change(entry)
            self._save()
            return True

    def _trim(self) -> bool:
        """Apply the age and size limits. Returns whether anything went."""
        removed = False
        if self._keep_days:
            cutoff = self._clock() - self._keep_days * _DAY_MS
            kept = [e for e in self._entries if e.pinned or e.last_used_ms >= cutoff]
            removed = len(kept) != len(self._entries)
            self._entries = kept
        images = [i for i, e in enumerate(self._entries) if e.kind is EntryKind.IMAGE]
        excess = len(images) - MAX_IMAGES_KEPT
        if excess > 0:
            unpinned = [i for i in images if not self._entries[i].pinned]
            doomed = set((unpinned or images)[-excess:])
            self._entries = [e for i, e in enumerate(self._entries) if i not in doomed]
            removed = True
        while len(self._entries) > self._max_entries:
            index = next(
                (i for i in range(len(self._entries) - 1, -1, -1) if not self._entries[i].pinned),
                None,
            )
            if index is None:
                # Every entry pinned: the limit still holds, so the oldest goes.
                index = len(self._entries) - 1
            del self._entries[index]
            removed = True
        return removed

    # -- the file --

    def _save(self) -> None:
        self._images.keep_only({
            entry.entry_id for entry in self._entries if entry.kind is EntryKind.IMAGE
        })
        if self._protector is None:
            return
        payload = json.dumps(
            {"entries": [entry.to_mapping() for entry in self._entries]},
            ensure_ascii=False,
            separators=(",", ":"),
        )
        token = self._protector.protect(payload)
        write_json_atomic(self._path, {"format": _FORMAT, "version": _VERSION, "protected": token})

    def _load(self) -> None:
        if self._protector is None:
            return
        if not self._path.exists():
            self._images.adopt(set())  # pictures left by a history that is gone
            return
        raw = read_json_or_default(self._path, None)
        try:
            if (
                not isinstance(raw, dict)
                or raw.get("format") != _FORMAT
                or raw.get("version") != _VERSION
                or not isinstance(raw.get("protected"), str)
            ):
                raise HistoryStoreError("The clipboard history file is not in a known format.")
            try:
                document = json.loads(self._protector.unprotect(raw["protected"]))
            except (OSError, ValueError, UnicodeError) as exc:
                raise HistoryStoreError(
                    "The clipboard history file could not be decrypted for this account."
                ) from exc
            rows = document.get("entries") if isinstance(document, dict) else None
            if not isinstance(rows, list):
                raise HistoryStoreError("The clipboard history file has no entries list.")
        except HistoryStoreError as problem:
            self.load_problem = problem.user_message()
            quarantine_damaged(self._path)
            return
        entries = [
            entry
            for entry in map(HistoryEntry.from_mapping, rows)
            if entry is not None
            and (entry.kind is not EntryKind.IMAGE or self._images.has(entry.entry_id))
        ]
        seen: set[tuple[str, str]] = set()
        self._entries = []
        for entry in entries:
            if entry.content_key() not in seen:
                seen.add(entry.content_key())
                self._entries.append(entry)
        self._images.adopt({
            entry.entry_id for entry in self._entries if entry.kind is EntryKind.IMAGE
        })
        self._trim()
