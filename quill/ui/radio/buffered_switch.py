"""Keep the current station audible while libmpv opens a live replacement."""

from __future__ import annotations

from typing import Any

from quill.core.radio import dial_tuning as dial
from quill.ui.radio.dial_warm_pool import WarmPool, can_promote, promote
from quill.ui.radio.playback_state import RadioPlayerState


class BufferedSwitchMixin:
    """Use the dial's muted engine pool for explicitly selected stations too."""

    _switch_pool: WarmPool | None = None
    _switch_request: object | None = None

    def _cancel_buffered_switch(self) -> None:
        if self._switch_request is not None:
            self._switch_request = None
            if self._switch_pool is not None:
                self._switch_pool.clear()

    def _shutdown_buffered_switch(self) -> None:
        self._cancel_buffered_switch()
        if self._switch_pool is not None:
            self._switch_pool.shutdown()
            self._switch_pool = None

    def _stage_buffered_switch(self: Any, station: Any) -> bool:
        if not station.stream_url.lower().startswith(("http://", "https://")):
            return False
        state = getattr(self, "_state", None)
        if state is None or state.state is not RadioPlayerState.PLAYING:
            return False
        old = state.station
        row = dial.DialRow(station.stream_url, station, dial.FAVORITES, station.source)
        if (
            old is None
            or old.stream_url == station.stream_url
            or getattr(self, "dial_quiet", False)
            or not dial.row_tunes(row)
            or not can_promote(self, station)
        ):
            return False

        pool = self._switch_pool
        if pool is None:
            pool = self._switch_pool = WarmPool(self._parent)
        ticket = self._switch_request = object()
        token = self.play_token
        pool.keep((row,), device=self.output_device)

        def check(tries: int = 80) -> None:
            if self._switch_request is not ticket:
                return
            if self.play_token != token or self.state.station != old:
                self._cancel_buffered_switch()
                return
            if pool.is_ready(row.key) and promote(
                self, pool, row.key, station, old_key=old.stream_url
            ):
                self._cancel_buffered_switch()
                return
            if tries and row.key in pool.keys:
                self._schedule_later(100, lambda: check(tries - 1))
                return
            self._cancel_buffered_switch()
            state = self.state.state
            suffix = f" Still playing {old.name}." if state is RadioPlayerState.PLAYING else ""
            self._set_state(state, message=f"Could not open {station.name}.{suffix}", cue=False)

        check()
        return True
