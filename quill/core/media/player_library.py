"""Player's local playlists and listening shortcuts. The queue has its own file.

Names are labels, never filenames. The current list, named lists, favourites
and recent items are one atomic snapshot, so a rename also updates the active
name. Playback positions still come from PositionStore.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from quill.core.media.player_sound import ListeningChoices, SoundChoice
from quill.core.media.up_next_entry import UpNextEntry
from quill.core.radio.play_queue import normalize_repeat_mode

FILE_NAME = "player_library.json"
MAX_RECENT = 50


def _items(value: object) -> tuple[UpNextEntry, ...]:
    if not isinstance(value, list):
        return ()
    return tuple(e for e in map(UpNextEntry.from_dict, value) if e is not None)


def _temporary(item: UpNextEntry) -> bool:
    """Keep signed stream URLs out of local history and automatic playlist saves."""
    return "://" in item.path and any(c in item.path for c in "?#")


def _name(value: object) -> str:
    return " ".join(value.split()) if isinstance(value, str) else ""


@dataclass(frozen=True, slots=True)
class SavedPlaylist:
    entries: tuple[UpNextEntry, ...] = ()
    shuffle: bool = False
    repeat: str = "off"
    order: tuple[int, ...] = ()
    whole_book: bool = False
    sound: SoundChoice = SoundChoice()

    @property
    def mode(self) -> str:
        words = ["Shuffle"] if self.shuffle else []
        if self.repeat in ("all", "one"):
            words.append("Repeat " + self.repeat)
        return ", ".join(words) or "Sequential"

    def data(self) -> dict[str, object]:
        entries = [entry.to_dict() for entry in self.entries if not _temporary(entry)]
        return {
            "items": entries,
            "shuffle": self.shuffle,
            "book": self.whole_book,
            "sound": self.sound.data(),
            "repeat": self.repeat,
            "order": list(self.order) if len(entries) == len(self.entries) else [],
        }

    @classmethod
    def read(cls, raw: Any) -> SavedPlaylist:
        if not isinstance(raw, dict):
            return cls()
        entries = _items(raw.get("items"))
        order = raw.get("order")
        if (
            not isinstance(order, list)
            or not all(type(i) is int for i in order)
            or sorted(order) != list(range(len(entries)))
        ):
            order = []
        return cls(
            entries,
            raw.get("shuffle") is True,
            normalize_repeat_mode(raw.get("repeat")),
            tuple(order),
            raw.get("book") is True,
            SoundChoice.read(raw.get("sound")),
        )


class PlayerLibrary:
    """One in-memory library for one running Player. No sync, no server."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.playlists: dict[str, SavedPlaylist] = {}
        self.active = ""
        self.unnamed = SavedPlaylist()
        self.recent: tuple[UpNextEntry, ...] = ()
        self.favourites: tuple[UpNextEntry, ...] = ()
        self.problem = ""
        self.sound = ListeningChoices()
        self._load()

    @property
    def current(self) -> SavedPlaylist:
        return self.playlists.get(self.active, self.unnamed)

    @property
    def names(self) -> list[str]:
        return sorted(self.playlists, key=str.casefold)

    def _load(self) -> None:
        try:
            raw = json.loads((self.folder / FILE_NAME).read_text(encoding="utf-8"))
            if not isinstance(raw, dict) or raw.get("version") != 1:
                raise ValueError("Unknown Player library")
        except FileNotFoundError:
            return
        except (OSError, ValueError, RecursionError):
            # Do not overwrite an unreadable or future library with an empty one.
            self.problem = (
                "Could not read the Player library. Changes will stay in memory this session."
            )
            return
        self.sound = ListeningChoices(raw.get("sound"))
        lists = raw.get("playlists")
        if isinstance(lists, dict):
            for name, data in lists.items():
                if _name(name) and isinstance(data, dict):
                    self.playlists[_name(name)] = SavedPlaylist.read(data)
        active = _name(raw.get("active"))
        self.active = active if active in self.playlists else ""
        self.unnamed = SavedPlaylist.read(raw.get("current"))
        self.recent = _items(raw.get("recent"))[:MAX_RECENT]
        self.favourites = _items(raw.get("favourites"))

    def _write(self) -> None:
        if self.problem:
            return
        from quill.core.persistence_outcome import guarded_write, retry_with
        from quill.core.storage import write_json_atomic

        path = self.folder / FILE_NAME
        data = {
            "version": 1,
            "sound": self.sound.data(),
            "active": self.active,
            "current": self.unnamed.data(),
            "playlists": {name: record.data() for name, record in self.playlists.items()},
            "recent": [e.to_dict() for e in self.recent],
            "favourites": [e.to_dict() for e in self.favourites],
        }
        with retry_with(self._write):
            guarded_write("QUILL Player library", path, lambda: write_json_atomic(path, data))

    def remember(self, item: UpNextEntry) -> None:
        # A stream query can carry a signed, temporary access URL. Do not add
        # that address to automatic history or echo it in Recent.
        if _temporary(item):
            return
        entries = (item, *(e for e in self.recent if e.path != item.path))[:MAX_RECENT]
        if entries != self.recent:
            self.recent = entries
            self._write()

    def clear_recent(self) -> None:
        self.recent = ()
        self._write()

    def toggle_favourite(self, item: UpNextEntry) -> bool:
        if _temporary(item):
            raise ValueError("A temporary web link cannot be saved as a favourite.")
        kept = tuple(e for e in self.favourites if e.path != item.path)
        added = kept == self.favourites
        self.favourites = (item, *kept) if added else kept
        self._write()
        return added

    def folders(self) -> list[Path]:
        return list(
            dict.fromkeys(
                Path(e.path).parent for e in (*self.recent, *self.favourites) if "://" not in e.path
            )
        )

    def save_sound(self, choice: SoundChoice) -> None:
        """Write item and folder choices with the list's own override."""
        record = replace(self.current, sound=choice)
        if self.active:
            self.playlists[self.active] = record
        else:
            self.unnamed = record
        self._write()

    def save_current(self, record: SavedPlaylist, *, detached: bool = False) -> None:
        if not detached and self.current == record:
            return
        if detached:
            self.active = ""
        if self.active:
            self.playlists[self.active] = record
        else:
            self.unnamed = record
        self._write()

    def _checked(self, name: str, old: str = "") -> str:
        name = _name(name)
        if not name:
            raise ValueError("Type a name for the playlist.")
        if any(label != old and label.casefold() == name.casefold() for label in self.playlists):
            raise ValueError("That playlist name is in use. Choose another.")
        return name

    def create(self, name: str, record: SavedPlaylist) -> str:
        name = self._checked(name)
        self.playlists[name] = record
        self.active = name
        self._write()
        return name

    def rename(self, old: str, name: str) -> str:
        name = self._checked(name, old)
        self.playlists[name] = self.playlists.pop(old)
        if self.active == old:
            self.active = name
        self._write()
        return name

    def delete(self, name: str) -> None:
        if name == self.active:
            self.unnamed = self.current
            self.active = ""
        del self.playlists[name]
        self._write()

    def open(self, name: str) -> SavedPlaylist:
        record = self.playlists[name]
        self.active = name
        self._write()
        return record
