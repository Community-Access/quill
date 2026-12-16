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
        self._rate.SetHelpText(
            "Choose playback speed. Ctrl+Alt+Shift+Up takes a number or a formula. "
            "Sound > Remember saves a speed for one track, a playlist, a folder or everything. "
            "The list respects this engine's limit."
        )
        self._volume.SetHelpText(
            "Set playback volume. Shift+V fades and stops without changing this slider. "
            "Use Sound > Remember to keep this level for the current item."
        )
        self._mute_btn.SetHelpText(
            "Ctrl+M mutes or restores the sound at the slider level. "
            "Mute stays on through fades and track changes."
        )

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
        self._release_clip()
        self._owner._cancel_fade()
        previous, self.item, self._next_item = self.item, self._next_item, None
        if self.item is None or self.item.path != path:
            self.item = ListeningItem(path, path)
        if self.item.local and not (
            chapters or self.item.cue or self.item.whole_book or self.item.scanned
        ):
            from pathlib import Path

            chapters = self._owner._read_chapters(Path(path))
        self._owner._mix_for_load(self, path, chapters)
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
            self._owner._restore_track(item, self._engine)
        super()._on_engine_loaded(length_ms)
        self._owner._listening_ready(item, book, self._resume_ms)
        self._owner._start_overlap()

    def toggle_mute(self) -> None:
        super().toggle_mute()
        if self._muted:
            self._owner._discard_mix()

    def set_output_device(self, name: str) -> bool:
        self._owner._discard_mix()
        return super().set_output_device(name)

    def pause(self) -> None:
        self._release_clip()
        super().pause()
        self._owner._discard_mix()
        self._owner._cancel_fade()
        if getattr(self._owner, "_pending_tags", None):
            self._owner._check_pending_tags(stopped=False)

    def stop(self) -> None:
        self._release_clip()
        super().stop()
        self._owner._discard_mix()
        self._owner._cancel_fade()
        if getattr(self._owner, "_pending_tags", None):
            self._owner._check_pending_tags(stopped=True)

    def stop_playback(self) -> None:
        self._release_clip()
        super().stop_playback()
        self._owner._discard_mix()
        self._owner._cancel_fade()
        if getattr(self._owner, "_pending_tags", None):
            self._owner._check_pending_tags(stopped=True)

    def play_pause(self) -> None:
        self._release_clip()
        super().play_pause()
        self._owner._discard_mix()
        self._owner._cancel_fade()
        if getattr(self._owner, "_pending_tags", None):
            self._owner._check_pending_tags(stopped=False)

    def seek_to(self, ms: int, *, announce: bool = True) -> None:
        self._release_clip()
        self._owner._discard_mix()
        self._owner._cancel_fade()
        super().seek_to(ms, announce=announce)

    def _release_clip(self) -> None:
        if getattr(self._owner, "_clip_preview", None):
            self._owner._drop_clip()

    def _on_engine_finished(self) -> None:
        if getattr(self._owner, "_clip_preview", None):
            self._owner._finish_clip()
            return
        super()._on_engine_finished()

    def preview_chapter(self, ms: int) -> None:
        """Start even from pause, announcing the chapter and its position only once."""
        from quill.core.media.player_chapters import time_words

        if not self.has_media():
            return
        self.seek_to(ms, announce=False)
        self.play()
        for index, chapter in enumerate(self._chapters):
            if chapter.start_ms == ms:
                self._announced_chapter = index
                self._announce(f"{chapter.title}, {time_words(ms)}.")
                return
        self._announce(time_words(ms))

    def play_chapter(self, index: int) -> None:
        self._release_clip()
        self._owner._discard_mix()
        self._owner._cancel_fade()
        super().play_chapter(index)

    def _on_engine_error(self, message: str) -> None:
        self._release_clip()
        self._owner._discard_mix()
        self._owner._cancel_fade()
        if self.awaiting_audio:
            self.awaiting_audio = False
            self._owner._listening_failed(self.item)
        super()._on_engine_error(message)
