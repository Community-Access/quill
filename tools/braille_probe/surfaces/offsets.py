"""Offsets between the text an editor works in and the text a Win32 EDIT holds.

QUILL's document text uses a single line feed for a line break. A Win32 EDIT
control stores a carriage return and a line feed, so every position after the
first line break differs by one per break before it. The retired
``win32_edit_surface.py`` got this silently wrong. This layer is written once,
has no window and no wx in it, and is unit tested.

"Text offset" below means a position in the line-feed text. "Native offset"
means a position in the control's carriage-return-line-feed text.
"""

from __future__ import annotations

import re
from bisect import bisect_left, bisect_right


def to_native(text: str) -> str:
    """The text as a Win32 EDIT stores it. Stray carriage returns are dropped."""
    return normalise(text).replace("\n", "\r\n")


def normalise(text: str) -> str:
    """Line-feed text from text with any mix of line endings."""
    return text.replace("\r\n", "\n").replace("\r", "\n")


class LineMap:
    """Line starts of one text, for converting offsets either way.

    Build it from the line-feed text. It stays valid until the text changes.
    """

    def __init__(self, text: str) -> None:
        self.length = len(text)
        #: Text offset of every line break, in order.
        self._breaks: list[int] = [i for i, ch in enumerate(text) if ch == "\n"]
        #: Native offset of the carriage return of every line break.
        self._native_breaks: list[int] = [pos + n for n, pos in enumerate(self._breaks)]

    @property
    def line_count(self) -> int:
        return len(self._breaks) + 1

    @property
    def native_length(self) -> int:
        return self.length + len(self._breaks)

    def to_native(self, offset: int) -> int:
        """Native offset for a text offset. Out-of-range offsets are clamped."""
        offset = max(0, min(offset, self.length))
        return offset + bisect_left(self._breaks, offset)

    def to_text(self, native: int) -> int:
        """Text offset for a native offset.

        A native offset between a carriage return and its line feed is not a
        place the caret can be; it maps to the line break itself.
        """
        native = max(0, min(native, self.native_length))
        before = bisect_left(self._native_breaks, native)
        if before and self._native_breaks[before - 1] + 1 == native:
            return self._breaks[before - 1]
        return native - before

    def line_start(self, line: int) -> int:
        """Text offset where a zero-based line starts."""
        line = max(0, min(line, len(self._breaks)))
        return 0 if line == 0 else self._breaks[line - 1] + 1

    def line_column(self, offset: int) -> tuple[int, int]:
        """Zero-based (line, column) of a text offset."""
        offset = max(0, min(offset, self.length))
        line = bisect_right(self._breaks, offset - 1) if offset else 0
        return line, offset - self.line_start(line)

    def offset_of(self, line: int, column: int) -> int:
        """Text offset of a zero-based (line, column), clamped to the line."""
        start = self.line_start(line)
        line = max(0, min(line, len(self._breaks)))
        end = self._breaks[line] if line < len(self._breaks) else self.length
        return max(start, min(start + column, end))
