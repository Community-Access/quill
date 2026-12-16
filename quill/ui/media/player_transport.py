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

    def rate_limit(self) -> float:
        from quill.core.media.player_sound import supported_speed
        from quill.ui.speed_prefs import fastest

        return supported_speed(self._engine, fastest())

    def refresh_rates(self) -> None:
        from quill.core.media.speed_scale import list_speeds, speed_label

        current, top = self.current_speed(), self.rate_limit()
        rates = list_speeds(top)
        if current <= top and current not in rates:
            rates = tuple(sorted((*rates, current)))
        self._rates = rates
        self._rate.Set([speed_label(rate) for rate in rates])
        self._rate.SetSelection(rates.index(min(top, current)))
        if current > top and self._engine is not None:
            self._engine.set_rate(top)

    def play_at(self, rate: float) -> float:
        from quill.core.media.speed_scale import clamp_speed

        return super().play_at(clamp_speed(rate, fastest=self.rate_limit()))

    def apply_audio_filters(self, filters: list[str]) -> bool:
        # The shared setter has no return value. Check mpv's status here so a
        # failed filter is never announced or remembered as successfully set.
        from quill.core.media.speed_scale import with_tempo_filter

        engine = self._engine
        mpv = getattr(engine, "_mpv", None)
        if mpv is None or not self.supports_dsp():
            return super().apply_audio_filters(filters)
        chain = ",".join(filters)
        status = mpv.set_str("af", with_tempo_filter(chain, self.rate_limit()))
        if isinstance(status, int) and status < 0:
            return False
        engine._af_chain = chain
        return True

    def _apply_book_prefs(self, book_prefs: Any) -> None:
        if getattr(self._owner, "_sound_state", None) is not None:
            # Keep volume and mute until the new load succeeds.
            return
        super()._apply_book_prefs(book_prefs)

    def apply_listening_volume(self, book_prefs: Any) -> None:
        super()._apply_book_prefs(book_prefs)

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
        if getattr(self._owner, "_sound_state", None) is not None:
            self.apply_listening_volume(self._owner._sound_for_load(item.path))
            self._owner._sound_on_ready(item.path)
        super()._on_engine_loaded(length_ms)
        self._owner._listening_ready(item, book, self._resume_ms)

    def _on_engine_error(self, message: str) -> None:
        if self.awaiting_audio:
            self.awaiting_audio = False
            self._owner._listening_failed(self.item)
        super()._on_engine_error(message)
