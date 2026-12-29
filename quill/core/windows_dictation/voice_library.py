"""The shared abbreviations and clip slots, read for insert by voice (IW-TXT-4).

QUILL Transcribe's "insert abbreviation sig" and "insert clip 3" use the same
entries Quill Inkwell expands, in the same order, read from the family's own
files in the shared data folder:

* **your own abbreviations** (``abbreviations.json``), then **each subscribed
  library** in the order you set (``inkwell_libraries.json`` and the kept
  copies beside it), joined exactly as Inkwell joins them
  (:func:`quill.core.expansion.libraries.layering.layered_library`): a trigger
  an earlier layer answers to is left out of every later one;
* the **snippet library**, only so an abbreviation that brings one in
  (``${snippet:name}``) is put together as Inkwell would;
* the **twelve clip slots** (``copy_tray.json``), which are Inkwell's clip
  slots and QUILL's Copy Tray: one set, with the names you gave them.

**Read-only, always.** Nothing here writes, moves or repairs a file. A damaged
file is read as far as it can be and otherwise treated as empty -- Inkwell and
QUILL keep their own recovery, and a voice command is not the place to start
one. A subscribed library is never fetched: only the copy Inkwell already
keeps is read, so this module makes no network call.

The reads can be slow on a synced or network folder, so they are meant for a
worker thread (:func:`fresh_voice_library`); the result is a snapshot the UI
thread matches against without touching the disk.

Pure and wx-free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

from quill.core.copy_tray import CopyTray
from quill.core.storage import read_json

if TYPE_CHECKING:
    from quill.core.abbreviations import AbbreviationLibrary
    from quill.core.expansion.libraries.content import LibraryContent
    from quill.core.expansion.libraries.store import Subscription
    from quill.core.snippets import SnippetLibrary

__all__ = [
    "ClipSlot",
    "VoiceLibrary",
    "fresh_voice_library",
    "library_stamp",
    "load_voice_library",
]

#: The files whose change means the snapshot is stale, relative to the data folder.
_WATCHED = (
    "abbreviations.json",
    "inkwell_libraries.json",
    "copy_tray.json",
)

Stamp = tuple[tuple[str, int, int], ...]


@dataclass(frozen=True, slots=True)
class ClipSlot:
    """One clip slot: its number, its text (``""`` when empty) and its name."""

    number: int
    text: str
    label: str = ""

    def __repr__(self) -> str:  # never the text, which may be private
        return f"ClipSlot({self.number}, <{len(self.text)} characters>, {self.label!r})"


@dataclass(slots=True)
class VoiceLibrary:
    """One read of everything insert by voice can reach. Never saved."""

    #: Your entries, then each subscription's, in Inkwell's order.
    library: AbbreviationLibrary
    #: Ids of subscribed entries switched off because they press keys or wait
    #: and keys are not allowed for their library (IW-LIB-8).
    held_back: frozenset[str] = frozenset()
    snippets: SnippetLibrary | None = None
    slots: tuple[ClipSlot, ...] = ()
    #: The watched files' sizes and times when this was read.
    stamp: Stamp = field(default=())


def _stat(path: Path) -> tuple[str, int, int]:
    try:
        info = path.stat()
    except OSError:
        return (path.name, -1, 0)
    return (path.name, int(info.st_size), int(info.st_mtime_ns))


def library_stamp(data_dir: Path) -> Stamp:
    """Sizes and times of every file a snapshot is read from: cheap to take."""
    from quill.core.expansion.libraries.store import CACHE_DIR
    from quill.core.snippets import _SNIPPETS_RELATIVE_PATH

    found = [_stat(data_dir / name) for name in (*_WATCHED, _SNIPPETS_RELATIVE_PATH)]
    cache = data_dir / CACHE_DIR
    try:
        kept = sorted(cache.glob("*.json"))
    except OSError:
        kept = []
    found.extend(_stat(path) for path in kept)
    return tuple(found)


def _user_library(data_dir: Path) -> AbbreviationLibrary:
    """Your own abbreviations, read without any repair. A missing file is the
    built-in starter set, as it is in Inkwell and QUILL."""
    from quill.core.abbreviations import (
        _ABBREVIATIONS_FILE,
        AbbreviationLibrary,
        _make_default_library,
    )
    from quill.core.abbreviations_store import entry_from_dict

    path = data_dir / _ABBREVIATIONS_FILE
    if not path.exists():
        return _make_default_library()
    data = read_json(path, default=None)
    rows = data.get("abbreviations") if isinstance(data, dict) else None
    library = AbbreviationLibrary(version=1, abbreviations=[])
    if not isinstance(rows, list) or not isinstance(data, dict):
        return library
    for raw in rows:
        if isinstance(raw, dict):
            try:
                library.abbreviations.append(entry_from_dict(raw))
            except Exception:  # noqa: BLE001 - keep the entries that can be read
                continue
    groups = data.get("disabled_groups")
    if isinstance(groups, list):
        library.disabled_groups = [g.strip() for g in groups if isinstance(g, str) and g.strip()]
    return library


def _layers(data_dir: Path) -> tuple[list[tuple[Subscription, LibraryContent]], set[str]]:
    """Each subscription with its kept copy, in order, and the entries held back."""
    from quill.core.expansion.libraries import store
    from quill.core.expansion.libraries.builtin import builtin_library
    from quill.core.expansion.libraries.layering import held_back, library_entry_id

    raw = read_json(data_dir / store.STORE_FILE, default=None)
    rows = raw.get("subscriptions") if isinstance(raw, dict) else None
    layers: list[tuple[Subscription, LibraryContent]] = []
    held: set[str] = set()
    if not isinstance(rows, list):
        return layers, held
    seen: set[str] = set()
    for row in rows:
        sub = store._sub_from(row) if isinstance(row, dict) else None
        if sub is None or sub.id in seen:
            continue
        seen.add(sub.id)
        content = (
            builtin_library(sub.source)
            if sub.kind == "builtin"
            else store.load_content(data_dir, sub.id)
        )
        if content is None:
            continue  # never fetched here: only the copy Inkwell keeps
        layers.append((sub, content))
        held.update(
            library_entry_id(sub.id, entry.id) for entry in content.entries if held_back(entry, sub)
        )
    return layers, held


def _snippets(data_dir: Path) -> SnippetLibrary | None:
    from quill.core.snippets import _SNIPPETS_RELATIVE_PATH, snippet_library_from_dict

    payload = read_json(data_dir / _SNIPPETS_RELATIVE_PATH, default=None)
    if not isinstance(payload, dict):
        return None
    try:
        return snippet_library_from_dict(payload)
    except Exception:  # noqa: BLE001 - nesting a snippet is the rare case
        return None


def _slots(data_dir: Path) -> tuple[ClipSlot, ...]:
    tray = CopyTray(data_dir)  # reads copy_tray.json; writes nothing until told to
    return tuple(
        ClipSlot(number, str(slot.text or ""), str(slot.label or ""))
        for number, slot in tray.all_slots()
    )


def load_voice_library(data_dir: Path) -> VoiceLibrary:
    """Read everything insert by voice reaches. File reads: call on a worker."""
    from quill.core.expansion.libraries.layering import layered_library

    stamp = library_stamp(data_dir)  # before the reads, so a change during them shows next time
    layers, held = _layers(data_dir)
    joined = layered_library(_user_library(data_dir), layers)
    return VoiceLibrary(
        library=joined,
        held_back=frozenset(held),
        snippets=_snippets(data_dir),
        slots=_slots(data_dir),
        stamp=stamp,
    )


def fresh_voice_library(data_dir: Path, known: Stamp | None) -> VoiceLibrary | None:
    """A new snapshot when a watched file changed since *known*, else ``None``.

    The worker's whole job: a look at a few file times, and the reads only
    when something changed."""
    if known is not None and library_stamp(data_dir) == known:
        return None
    return load_voice_library(data_dir)
