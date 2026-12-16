"""Only standalone Player defers resume and queue consumption to engine readiness."""

from __future__ import annotations

from typing import Any

from quill.core.media.listening_item import ListeningItem
from quill.ui.audio_studio.player_panel import PlayerPanel


class ListeningPanel(PlayerPanel):
    def __init__(self, parent: Any, *, owner: Any, **kwargs: Any) -> None:
        self._owner = owner
        self.item: ListeningItem | None = None
        self._next_item: ListeningItem | None = None
        self.awaiting_audio = False
        super().__init__(parent, **kwargs)

    def prepare_item(self, item: ListeningItem) -> None:
        self._next_item = item

    def load(self, path: str, chapters: list, **kwargs: Any) -> bool:
        previous, self.item, self._next_item = self.item, self._next_item, None
        if self.item is None or self.item.path != path:
            self.item = ListeningItem(path, path)
        if self.item.local and not (
            chapters or self.item.cue or self.item.whole_book or self.item.scanned
        ):
            from pathlib import Path

            chapters = self._owner._read_chapters(Path(path))
        self.awaiting_audio = True
        ok = super().load(path, chapters, **kwargs)
        if not ok:
            self.item = previous
            self.awaiting_audio = False
        return ok

    def _on_engine_loaded(self, length_ms: int) -> None:
        from quill.core.paths import app_data_dir

        item = self.item
        if item is None:
            super()._on_engine_loaded(length_ms)
            return
        book = item.is_book(length_ms, self._owner._book_minutes(), chapters=bool(self._chapters))
        self._resume_ms = item.start_ms(
            app_data_dir(), length_ms, book=book, requested_ms=self._resume_ms
        )
        self.awaiting_audio = False
        super()._on_engine_loaded(length_ms)
        self._owner._listening_ready(item, book, self._resume_ms)

    def _on_engine_error(self, message: str) -> None:
        if self.awaiting_audio:
            self.awaiting_audio = False
            self._owner._listening_failed(self.item)
        super()._on_engine_error(message)
