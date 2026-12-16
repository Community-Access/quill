"""The source about to play and the one rule for automatic listening positions."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from quill.core.media.player_playlist import counts_as_book


@dataclass(frozen=True, slots=True)
class ListeningItem:
    path: str
    title: str
    whole_book: bool = False
    queued: bool = False
    cue: bool = False
    scanned: bool = False
    # A requested heading or edit point is distinct from automatic resume.
    explicit_ms: int | None = None

    @property
    def local(self) -> bool:
        return bool(self.path) and "://" not in self.path

    def is_book(self, length_ms: int, minutes: int, *, chapters: bool) -> bool:
        return counts_as_book(
            length_ms=length_ms,
            threshold_minutes=minutes,
            has_chapters=chapters or self.cue,
            suffix=Path(self.path).suffix if self.local else "",
            whole_book=self.whole_book,
        )

    def start_ms(self, folder: Path, length_ms: int, *, book: bool, requested_ms: int) -> int:
        """Ask for a saved position only after the engine has identified a book."""
        if self.explicit_ms is not None:
            start = self.explicit_ms
        elif not book or not self.local:
            return 0
        elif requested_ms > 0:
            start = requested_ms
        else:
            from quill.core.speech.listening_positions import load_position_ms

            start = load_position_ms(folder, Path(self.path))
        return start if 0 < start < length_ms else 0
