"""The file that follows: gapless playback and crossfade through the helper.

The part of :class:`~quill.core.media.plugin_host.router.PluginRoute` that
joins one track to the next (split out for GATE-11). Player decides what
follows -- the order, shuffle, repeat, Stop After This Track, the sleep timer
and the stop marker are all its own -- and the helper plays it, so the two
have to agree at one moment: when the new file is first heard.

1. **In a file's last seconds** (:data:`CUE_LEAD_MS`, as heard), each position
   report asks Player what follows and tells the helper when that is new or
   has changed (``cue``). The helper opens the file ahead.
2. **The helper carries on into it** with no gap, or mixes the two over the
   crossfade length, ahead of the plugins, and says ``track`` when the new
   file's first block is heard.
3. **Player moves on then**, by its own end-of-track steps (``on_advanced``).
   Until it has, the position stays at the old file's end, so the place saved
   for it is right. When those steps load the file the helper is already
   playing, the route hands it over rather than opening it again.
4. **If Player loads something else**, or nothing -- the order changed in the
   last moment -- the helper is put right: a different file is opened the plain
   way, and with none the helper goes back to the end of the file Player shows.

wx-free and strict-typed, like the rest of the route.
"""

from __future__ import annotations

import logging
from collections.abc import Callable

from quill.core.media.plugin_host import protocol
from quill.core.media.plugin_host.errors import PluginHostError
from quill.core.media.plugin_host.helper_engine import HelperEngine, NextTrack

_log = logging.getLogger(__name__)

#: How close to its end (as heard) a file is when the helper is told what
#: follows: longer than the longest crossfade, so the mix can start on time.
CUE_LEAD_MS = 20_000


def _is_local(path: str) -> bool:
    return "://" not in path


class FollowingMixin:
    """Mixed into :class:`PluginRoute`, which supplies the helper and the callbacks."""

    helper: HelperEngine | None
    on_helper: bool
    _path: str
    _rate: float
    _helper_handover: bool
    _call_soon: Callable[[Callable[[], None]], None]
    _on_loaded: Callable[[int], None]
    #: What follows the playing file when it ends by itself (None: nothing).
    _next_track: Callable[[], NextTrack | None] | None = None
    #: The helper went on to that file: Player's end-of-track steps.
    _on_advanced: Callable[[], None]
    #: What the helper was last told follows, and that cue's id.
    _cued: NextTrack | None = None
    _cue_id: int = 0
    #: The helper is playing the cued file and Player has not loaded it yet:
    #: (the cue's id, the file, its length in ms).
    _advance: tuple[int, NextTrack, int] | None = None
    #: Where the helper began a file it went on to, when not at its start.
    _carry_start: int | None = None
    #: The last load took up a file the helper was already playing (gapless or
    #: crossfaded): Player's own fade in must not run on top of it.
    carried_over: bool = False

    @property
    def crossfade_cued(self) -> bool:
        """The helper will mix this track's end into the next one's start."""
        return self.on_helper and self._cued is not None and self._cued.fade_ms > 0

    def _forget_cue(self) -> None:
        self._cued = None
        self._cue_id = 0
        self._advance = None
        self._carry_start = None

    def _near_end(self, message: protocol.Message) -> bool:
        """Reader thread: is the playing file close enough to its end to say what follows?"""
        helper = self.helper
        if helper is None or not self.on_helper or self._next_track is None:
            return False
        length = helper.length_ms()
        at = message.get("t")
        if length <= 0 or self._advance is not None or not isinstance(at, (int, float)):
            return False
        if message.get("track") not in (None, 0, helper.open_id):
            return False
        if message.get("paused") and self._cued is not None:
            return False  # paused with the next file named: nothing to ask until it plays
        # Close in the file's own time, or in the time it takes to hear at this speed.
        return length - float(at) * 1000 < CUE_LEAD_MS * max(1.0, self._rate)

    def _cue_next(self) -> None:
        """Tell the helper what follows this file, when that is new or has changed."""
        helper = self.helper
        if helper is None or not self.on_helper or self._advance is not None:
            return
        try:
            want = self._next_track() if self._next_track is not None else None
        except Exception:  # noqa: BLE001 - the track then simply ends, as it used to
            _log.debug("asking what follows failed", exc_info=True)
            want = None
        if want is not None and (not want.path or not _is_local(want.path)):
            want = None  # a stream follows: the helper leaves it to libmpv
        if want == self._cued:
            return
        self._cued = want
        try:
            self._cue_id = helper.cue(want)
        except PluginHostError:
            self._cue_id = 0  # a helper already gone is reported by its loss

    def _helper_advanced(self, ident: object, seconds: float) -> None:
        """The cued file is being heard: Player moves on to it now."""
        helper, cued = self.helper, self._cued
        if helper is None or cued is None or not self.on_helper:
            return
        if not isinstance(ident, int) or not ident or ident != self._cue_id:
            return
        self._cued = None
        self._cue_id = 0
        self._advance = (ident, cued, max(0, int(seconds * 1000)))
        helper.hold_end()  # the place Player saves for the old file is its end
        was_path = self._path
        self._on_advanced()
        if self._advance is None or self.helper is not helper:
            return
        # Player did not take the file up (the order changed at the last moment):
        # the helper must not go on playing a file Player does not show.
        self._advance = None
        if self.on_helper and self._path == was_path:
            self._helper_handover = True
            helper.open(was_path, start_ms=helper.length_ms(), paused=True)

    def _adopted(self, ident: int, length: int) -> None:
        helper = self.helper
        if helper is not None and self.on_helper and helper.open_id == ident:
            self._on_loaded(length)
        self._carry_start = None

    def _take_up(self, path: str) -> bool:
        """A load of *path*: True when the helper is already playing it and it was handed over."""
        advance = self._advance
        self._forget_cue()
        self.carried_over = False
        helper = self.helper
        if helper is None or not self.on_helper or advance is None or advance[1].path != path:
            return False
        ident, cued, length = advance
        helper.adopt(ident, length, cued.start_ms)
        self.carried_over = True
        self._carry_start = cued.start_ms if cued.start_ms > 0 else None
        self._call_soon(lambda: self._adopted(ident, length))
        return True

    def _began_there(self, ms: int) -> bool:
        """A seek to where the helper began the file it went on to: nothing to do."""
        start, self._carry_start = self._carry_start, None
        return start is not None and int(ms) == start and self.on_helper


__all__ = ["CUE_LEAD_MS", "FollowingMixin"]
