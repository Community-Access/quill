"""The bounded window a voice command reads around the caret (#4713 row 31).

Split out of :mod:`~quill.core.windows_dictation.voice_commands` (at its size
cap): "select the sentence", "select the cat", "go to the end of the paragraph"
and "read last sentence" used to copy and scan the whole document on the UI
thread for every phrase. They now read :data:`VOICE_WINDOW_CHARS` either side of
the selection, widening (to at most :data:`VOICE_WINDOW_CAP_CHARS`) only when a
sentence, line or paragraph runs off the window's edge or the words are not in
it. Only an explicit Read All still reads everything.

wx-free.
"""

from __future__ import annotations

from typing import Any

from quill.core.windows_dictation.ports import char_index, position_length
from quill.core.windows_dictation.targets import line_number

__all__ = ["VOICE_WINDOW_CAP_CHARS", "VOICE_WINDOW_CHARS", "VoiceWindowMixin"]

#: Characters either side of the caret a voice command looks at.
VOICE_WINDOW_CHARS = 2000
#: The hard cap a window may be widened to, either side of the caret.
VOICE_WINDOW_CAP_CHARS = 64_000
_WIDEN = 4
_COUNT_CHUNK = 65_536


class VoiceWindowMixin:
    """The window a voice command reads, and the maps between it and the document."""

    _document: Any
    #: The window the last voice command read (see ``_text_and_caret``).
    _window_base: int = 0
    _window_open_start: bool = False
    _window_open_end: bool = False

    def _text_and_caret(self, radius: int = VOICE_WINDOW_CHARS) -> tuple[str, int]:
        """The text within *radius* characters of the selection, and the caret as
        an index into it (#3557, #4713 row 31).

        Not the whole document: the window is at most ``2 * radius`` positions
        plus the selection (itself capped), so a voice command costs the same in
        a page and in a 50 MB file. The document position the text starts at is
        kept in ``_window_base``, which :meth:`_at` and :meth:`_selection_chars`
        add back; ``_window_open_start`` and ``_window_open_end`` say whether the
        window stops short of the document's first and last positions, so a
        caller can tell a boundary that is real from one the window cut.
        The document's positions may count an emoji as two (UTF-16 on Windows).
        """
        document = self._document
        last = document.last_position()
        sel_start, sel_end = document.selection()
        sel_end = min(sel_end, sel_start + radius)
        low = max(0, sel_start - radius)
        high = min(last, sel_end + radius)
        text = document.text_between(low, high)
        self._window_base = low
        self._window_open_start = low > 0
        self._window_open_end = high < last
        return text, char_index(document, text, sel_start - low)

    def _widen(self, radius: int) -> int | None:
        """The next, larger window radius, or ``None`` when the cap is reached
        or the window already holds the whole document."""
        if not (self._window_open_start or self._window_open_end):
            return None
        if radius >= VOICE_WINDOW_CAP_CHARS:
            return None
        return min(VOICE_WINDOW_CAP_CHARS, radius * _WIDEN)

    def _cut(self, start: int, end: int, text: str) -> bool:
        """Whether bounds *start*..*end* of *text* run into an edge the window made."""
        return (start == 0 and self._window_open_start) or (
            end == len(text) and self._window_open_end
        )

    def _at(self, text: str, index: int) -> int:
        """The document position of character *index* in *text*."""
        return self._window_base + position_length(self._document, text[:index])

    def _select_chars(self, text: str, start: int, end: int) -> None:
        """Select characters *start* to *end* of *text*, in the document's positions."""
        self._document.select(self._at(text, start), self._at(text, end))

    def _selection_chars(self, text: str) -> tuple[int, int]:
        start, end = self._document.selection()
        base = self._window_base
        return (
            char_index(self._document, text, start - base),
            char_index(self._document, text, end - base),
        )

    def _line_at(self, text: str, index: int) -> int:
        """The line of character *index*, counted from the document's start.

        The window knows only the lines inside it, so for a window that does not
        start the document the lines before it are counted in chunks -- and only
        for a match far enough away to say its line aloud.
        """
        line = line_number(text, index)
        before = 0
        base = self._window_base
        for start in range(0, base, _COUNT_CHUNK):
            before += self._document.text_between(start, min(base, start + _COUNT_CHUNK)).count(
                "\n"
            )
        return line + before
