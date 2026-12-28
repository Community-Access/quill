"""Append mode, speak the clipboard and clear it (parity.md section 6, Part 2; 9.2).

**Append mode**: while it is on, each copy is *added* to what the clipboard
already holds, behind a separator the person chooses, instead of replacing
it. Turning it on starts from whatever is on the clipboard at that moment, so
the first copy joins it rather than silently discarding it. The joined text is
written back by Inkwell -- an own write, which the history does not record --
and the history keeps each piece as it was copied.

**Speak the clipboard** says what is there: its kind, then its text, up to a
limit, so a long document on the clipboard does not talk for ten minutes.

Pure and wx-free: the sentences and the joining. The clipboard itself is the
caller's (:class:`.service.ClipboardHistoryService`).
"""

from __future__ import annotations

from quill.core.clipboard_history.config import separator_label
from quill.core.clipboard_history.model import EntryKind, HistoryEntry, describe

__all__ = [
    "SPEAK_LIMIT",
    "AppendMode",
    "cleared_sentence",
    "speak_sentence",
]

#: How many characters Speak the Clipboard says before it stops and counts the rest.
SPEAK_LIMIT = 2000


class AppendMode:
    """Joins each new copy onto what the clipboard held."""

    def __init__(self) -> None:
        self._on = False
        self._text = ""

    def __repr__(self) -> str:
        return f"AppendMode(on={self._on}, <{len(self._text)} characters>)"

    @property
    def on(self) -> bool:
        return self._on

    def turn_on(self, current_text: str, separator: str) -> str:
        """Start appending from *current_text*; the sentence says how it joins."""
        self._on = True
        self._text = current_text
        label = separator_label(separator)
        joiner = "your own separator" if label == "Custom" else f"a {label.lower()}"
        return f"Append mode on. Each copy is added to the clipboard after {joiner}."

    def turn_off(self) -> str:
        self._on = False
        self._text = ""
        return "Append mode off. Each copy replaces the clipboard again."

    def join(self, copied: str, separator: str) -> str:
        """The clipboard's new text once *copied* is added; remembers it for the next."""
        if not self._on:
            return copied
        self._text = f"{self._text}{separator}{copied}" if self._text else copied
        return self._text

    def reset(self) -> None:
        """Start the joined text over (after a paste, when clear-after-paste is on)."""
        self._text = ""


def speak_sentence(text: str, files: tuple[str, ...] = (), *, limit: int = SPEAK_LIMIT) -> str:
    """What Speak the Clipboard says for *text* (or *files*) on the clipboard."""
    if files:
        entry = HistoryEntry("", EntryKind.FILES, "\n".join(files), 0, 0, files=files)
        return (
            f"Clipboard: {describe(entry)}. "
            + "; ".join(files[:10])
            + (f"; and {len(files) - 10} more" if len(files) > 10 else "")
        )
    if not text.strip():
        return "The clipboard has no text."
    entry = HistoryEntry("", EntryKind.TEXT, text, 0, 0)
    kind = describe(entry)
    if kind.startswith(("Link:", "Path:")):
        return f"Clipboard: {text.strip()}"
    if len(text) <= limit:
        return f"Clipboard, {kind.lower()}: {text}"
    rest = len(text) - limit
    return f"Clipboard, {kind.lower()}: {text[:limit]} ... and {rest:,} more characters."


def cleared_sentence(ok: bool) -> str:
    """Clear the Clipboard's result. A failure is always said."""
    if ok:
        return "Clipboard cleared."
    return "Could not clear the clipboard. Another program is using it; try again."
