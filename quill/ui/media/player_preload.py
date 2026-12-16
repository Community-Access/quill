"""A second, paused mpv decoder for a confirmed local music transition."""

from __future__ import annotations

from typing import Any

import wx

from quill.ui.audio.mpv_engine import MpvAudioEngine


def retire(engine: Any) -> None:
    """Release the decoder and the two event handlers its parent retains."""
    engine.terminate()
    parent = engine._parent
    try:
        parent.Unbind(wx.EVT_TIMER, source=engine._timer, handler=engine._on_poll)
        parent.Unbind(wx.EVT_WINDOW_DESTROY, handler=engine._on_parent_destroyed)
    except RuntimeError:
        pass  # wx already released the owning frame


class PreparedMusic(MpvAudioEngine):
    """Stage with volume zero. The normal load callback owns the actual switch."""

    def __init__(self, panel: Any, path: str) -> None:
        self.path = path
        self.failed = False
        self.duration = 0
        self._proportion = 0.0
        self._level = 0
        self._ready_item: Any = None
        super().__init__(
            panel,
            on_loaded=self._primed,
            on_finished=self._failed,
            on_error=self._failed,
            audio_device=panel.output_device(),
        )
        self.set_volume(0)

    def prime(self) -> bool:
        return super().load(self.path)

    def _primed(self, duration: int) -> None:
        self.duration = duration

    def _failed(self, _message: str = "") -> None:
        self.failed = True

    def adopt(self, panel: Any) -> None:
        self._ready_item = panel.item
        self._on_loaded = panel._on_engine_loaded
        self._on_finished = panel._on_engine_finished
        self._on_error = panel._on_engine_error

    def load(self, path: str) -> bool:
        """On promotion do not reopen the prepared file or run a second decoder."""
        if self._ready_item is not None and self.path == path:
            item, self._ready_item = self._ready_item, None
            wx.CallAfter(self._ready, self._parent, item)
            return True
        self._ready_item = None
        return super().load(path)

    def _ready(self, panel: Any, item: Any) -> None:
        # A manual command can replace the queued load before this callback.
        if (
            not self._terminated
            and panel._engine is self
            and panel.item is item
            and panel.awaiting_audio
        ):
            self._on_loaded(self.duration)

    def blend(self, proportion: float) -> None:
        self._proportion = max(0.0, min(1.0, proportion))
        self.set_volume(self._level)

    def set_volume(self, percent: int) -> None:
        self._level = percent
        super().set_volume(round(percent * self._proportion))
