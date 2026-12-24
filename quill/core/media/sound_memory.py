"""The whole sound setup, remembered per item and saved under your own name.

Two of the sound effects round's items (winamp.md part 4):

* **Remember sound settings per item** -- Winamp's equalizer auto-load. A setup
  is kept for one book, one podcast show, or every item in one folder, and the
  Player loads it when that item opens. The book beats the folder, because it
  is the more particular choice.
* **Custom sound presets** -- the equalizer, Volume boost, Normalize, Skip
  silence and every effect, saved under a name you give.

Neither keeps Balance or Mono: those are about your ears, not the recording,
and someone who needs Mono needs it on every item. Nor do they keep Effects
off, which is a moment's comparison.

Kept in one small file beside the Player's other data
(``player_sound.json``), written atomically. wx-free, strict-typed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

from quill.core.media.sound_effects import SoundEffects
from quill.core.storage import read_json_or_default, write_json_atomic

__all__ = [
    "FILE_NAME",
    "SCOPE_BOOK",
    "SCOPE_FOLDER",
    "SCOPE_SHOW",
    "SoundMemory",
    "SoundSetup",
    "item_scopes",
]

FILE_NAME: Final = "player_sound.json"
SCOPE_BOOK: Final = "book"
SCOPE_SHOW: Final = "show"
SCOPE_FOLDER: Final = "folder"
_BAND_COUNT: Final = 10


@dataclass(frozen=True, slots=True)
class SoundSetup:
    """Everything that shapes the sound, apart from Balance and Mono."""

    gains: tuple[float, ...] = (0.0,) * _BAND_COUNT
    preset: str = "flat"
    boost_db: float = 0.0
    normalize: bool = False
    skip_silence: bool = False
    effects: SoundEffects = field(default_factory=SoundEffects)

    def to_dict(self) -> dict[str, Any]:
        return {
            "gains": [float(g) for g in self.gains],
            "preset": self.preset,
            "boost_db": float(self.boost_db),
            "normalize": bool(self.normalize),
            "skip_silence": bool(self.skip_silence),
            "effects": self.effects.to_dict(),
        }

    @classmethod
    def from_dict(cls, raw: object) -> SoundSetup | None:
        """Back from :meth:`to_dict`; None when *raw* is not a setup at all."""
        if not isinstance(raw, dict):
            return None
        try:
            gains = tuple(float(g) for g in raw.get("gains", ()))[:_BAND_COUNT]
            gains += (0.0,) * (_BAND_COUNT - len(gains))
            return cls(
                gains=gains,
                preset=str(raw.get("preset", "flat") or "flat"),
                boost_db=float(raw.get("boost_db", 0.0) or 0.0),
                normalize=bool(raw.get("normalize", False)),
                skip_silence=bool(raw.get("skip_silence", False)),
                effects=SoundEffects.from_dict(raw.get("effects")),
            )
        except (TypeError, ValueError):
            return None


def item_scopes(book_key: str, playing_path: str = "") -> list[tuple[str, str]]:
    """Where a setup can be remembered for what is playing, most particular first.

    ``(scope, key)`` pairs: an address is a podcast **show** (everything under
    the same folder of the same site); a file or a DAISY book is a **book**, and
    the folder it is in is the **folder**. A Playlist of loose tracks has a
    folder only when its tracks share one.
    """
    book = str(book_key or "").strip()
    playing = str(playing_path or "").strip() or book
    if not book and not playing:
        return []
    if "://" in book or "://" in playing:
        address = book if "://" in book else playing
        return [(SCOPE_SHOW, "show:" + address.rsplit("/", 1)[0])]
    if book.startswith("librivox:"):
        return [(SCOPE_BOOK, book)]
    scopes = [(SCOPE_BOOK, "book:" + _normal(book or playing))]
    folder = Path(playing).parent
    if str(folder) not in ("", "."):
        scopes.append((SCOPE_FOLDER, "folder:" + _normal(str(folder))))
    return scopes


def _normal(path: str) -> str:
    """A path as a key: one spelling for one place on Windows."""
    return str(Path(path)).replace("/", "\\").casefold()


class SoundMemory:
    """Remembered setups and named presets, in one file."""

    def __init__(self, path: Path) -> None:
        self._path = path
        raw = read_json_or_default(path, {})
        raw = raw if isinstance(raw, dict) else {}
        items = raw.get("items", {})
        presets = raw.get("presets", {})
        self._items: dict[str, dict[str, Any]] = dict(items) if isinstance(items, dict) else {}
        self._presets: dict[str, dict[str, Any]] = (
            dict(presets) if isinstance(presets, dict) else {}
        )

    def _save(self) -> None:
        write_json_atomic(self._path, {"items": self._items, "presets": self._presets})

    # -- per item ------------------------------------------------------------

    def remembered(self, scopes: list[tuple[str, str]]) -> tuple[str, str, SoundSetup] | None:
        """The first remembered setup among *scopes*: (scope, key, setup)."""
        for scope, key in scopes:
            setup = SoundSetup.from_dict(self._items.get(key))
            if setup is not None:
                return scope, key, setup
        return None

    def remember(self, key: str, setup: SoundSetup) -> None:
        self._items[key] = setup.to_dict()
        self._save()

    def forget(self, key: str) -> bool:
        """Forget *key*'s setup; False when nothing was remembered there."""
        if self._items.pop(key, None) is None:
            return False
        self._save()
        return True

    # -- named presets ---------------------------------------------------------

    def preset_names(self) -> list[str]:
        return sorted(self._presets, key=str.casefold)

    def preset(self, name: str) -> SoundSetup | None:
        return SoundSetup.from_dict(self._presets.get(name))

    def save_preset(self, name: str, setup: SoundSetup) -> None:
        self._presets[name.strip()] = setup.to_dict()
        self._save()

    def delete_preset(self, name: str) -> bool:
        if self._presets.pop(name, None) is None:
            return False
        self._save()
        return True
