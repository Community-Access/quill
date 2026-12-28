"""Clip slots from anywhere, and paste recent (parity.md section 6, Part 2; 9.2).

**Clip slots are QUILL's Copy Tray.** The plan is explicit: the twelve slots
already exist, and what Inkwell adds is keys to store into, paste from and
speak a slot from any program. So :class:`ClipSlots` wraps
:class:`quill.core.copy_tray.CopyTray` rather than keeping a second set --
QUILL, QUILL Lite and Inkwell see the same twelve. A **pinned** slot is
protected: storing into it is refused with a sentence, never done quietly.

**Paste recent** is the logic behind Alt+Shift+1 to Alt+Shift+0:
:func:`recent_position` turns the pressed key into a position (1 to 10) and
:func:`recent_sentence` says the first few words and what kind of item it is.

Pure and wx-free.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from quill.core.clipboard_history.keys import normalise_chord
from quill.core.clipboard_history.model import HistoryEntry, preview_words, spoken_summary

__all__ = [
    "ClipSlots",
    "SlotPaste",
    "TrayLike",
    "empty_recent_sentence",
    "recent_position",
    "recent_sentence",
]


class _SlotLike(Protocol):
    text: str
    label: str
    pinned: bool


class TrayLike(Protocol):
    """The Copy Tray methods the slots use (duck-typed for tests)."""

    SLOT_COUNT: int

    def copy_to(self, slot: int, text: str) -> None: ...

    def paste_from(self, slot: int) -> str: ...

    def slot(self, n: int) -> _SlotLike: ...


@dataclass(frozen=True, slots=True)
class SlotPaste:
    """A slot's text to paste (``""`` when there is none) and what to say."""

    text: str
    sentence: str

    def __repr__(self) -> str:
        return f"SlotPaste(<{len(self.text)} characters>)"


def _slot_name(number: int, label: str) -> str:
    return f"Slot {number}, {label}" if label else f"Slot {number}"


class ClipSlots:
    """Store into, paste from and speak the Copy Tray's slots."""

    def __init__(self, tray: TrayLike) -> None:
        self._tray = tray

    @property
    def count(self) -> int:
        return int(self._tray.SLOT_COUNT)

    def _check(self, number: int) -> str:
        if not 1 <= number <= self.count:
            return f"There is no slot {number}. The slots are 1 to {self.count}."
        return ""

    def store(self, number: int, text: str) -> str:
        """Put *text* in slot *number*; a pinned slot refuses."""
        problem = self._check(number)
        if problem:
            return problem
        if not text:
            return "The clipboard has no text to store."
        slot = self._tray.slot(number)
        if slot.pinned and slot.text:
            return (
                f"{_slot_name(number, slot.label)} is pinned, so it was not replaced. "
                "Unpin it in the Copy Tray first."
            )
        self._tray.copy_to(number, text)
        return f"Stored in {_slot_name(number, slot.label).lower()}: {preview_words(text, 5)}"

    def paste(self, number: int) -> SlotPaste:
        problem = self._check(number)
        if problem:
            return SlotPaste("", problem)
        slot = self._tray.slot(number)
        if not slot.text:
            return SlotPaste("", f"Slot {number} is empty.")
        return SlotPaste(slot.text, _slot_name(number, slot.label))

    def speak(self, number: int) -> str:
        problem = self._check(number)
        if problem:
            return problem
        slot = self._tray.slot(number)
        if not slot.text:
            return f"Slot {number} is empty."
        return f"{_slot_name(number, slot.label)}: {slot.text}"


def recent_position(chord: str, keys: Sequence[str]) -> int:
    """Which recent entry (1 to 10) *chord* pastes, or 0 when it is not one of *keys*."""
    pressed = normalise_chord(chord)
    if not pressed:
        return 0
    for index, key in enumerate(keys, start=1):
        if key and normalise_chord(key) == pressed:
            return index
    return 0


def recent_sentence(position: int, entry: HistoryEntry) -> str:
    """What paste recent says: the position, then the item and its first words."""
    return f"{position}: {spoken_summary(entry)}"


def empty_recent_sentence(position: int, size: int, *, enabled: bool) -> str:
    """Why paste recent had nothing at *position*."""
    if not enabled:
        return (
            "Clipboard history is off, so there is nothing to paste. "
            "Turn it on in Preferences to keep what you copy."
        )
    if size == 0:
        return "The clipboard history is empty."
    held = "1 entry" if size == 1 else f"{size} entries"
    return f"Nothing at {position}. The history holds {held}."
