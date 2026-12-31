"""QUILL Player's status bar: Title, State, Position, Chapter, Sleep and Backend.

The status bar is where the words live (owner, 2026-12-23): the Deck holds no
text the arrows can read, so what is playing and where it is are here, one
field each, and F6 reads the next field aloud (Shift+F6 the whole bar), the
QUILL status-bar pattern. Split from :mod:`quill.apps.player`, which is at its
GATE-11 budget.
"""

from __future__ import annotations

from typing import Any

from quill.core.media.progress_words import percent_phrase
from quill.core.podcasts.chapter_words import chapter_report_line
from quill.core.speech.chapter_io import format_timestamp

__all__ = ["PlayerStatusMixin"]


class PlayerStatusMixin:
    """The status bar's fields, and F6 and Shift+F6 reading them."""

    _STATUS_LABELS = ("Title", "State", "Position", "Chapter", "Sleep", "Backend")

    _announce: Any
    _book_path: Any
    _chapters: list
    _player: Any
    _sleep_timer: Any
    _status_field_index: int

    def _status_values(self) -> list[tuple[str, str]]:
        """The (label, value) pair for each status field, in order."""
        title = self._deck_title() or "-"
        if self._book_path is None:
            return [("Title", title)] + [(label, "-") for label in self._STATUS_LABELS[1:]]
        try:
            playing = self._player.is_playing()
        except Exception:  # noqa: BLE001
            playing = False
        position = self._player.playhead_ms()
        length = self._player.length_ms()
        pos_text = format_timestamp(position)
        if length > 0:  # the percentage last, floored (core/media/progress_words.py)
            pos_text += f" / {format_timestamp(length)}, {percent_phrase(position, length)}"
        chapter_index = self._player.current_chapter_index()
        if self._chapters and chapter_index >= 0:  # title first (chapter_words.py)
            chapter = chapter_report_line(self._chapters, chapter_index)
        else:
            chapter = "-"
        values = [
            title,
            self._output_state_text(playing),
            pos_text,
            chapter,
            self._sleep_status(),  # minutes left, End of chapter, End of track or Off
            "libmpv" if self._player.supports_dsp() else "wx.media",
        ]
        return list(zip(self._STATUS_LABELS, values, strict=False))

    def _output_state_text(self, playing: bool) -> str:
        recovery = getattr(self._player, "output_recovery", None)
        message = recovery.status() if recovery is not None else ""
        state = "Playing" if playing else "Paused"
        return f"{state}; {message}" if message else state

    def _read_status_bar(self) -> None:
        parts = [f"{label}: {value}" for label, value in self._status_values()]
        self._announce(". ".join(parts))

    def _review_next_field(self) -> None:
        values = self._status_values()
        self._status_field_index = (self._status_field_index + 1) % len(values)
        label, value = values[self._status_field_index]
        self._announce(f"{label}: {value}")
