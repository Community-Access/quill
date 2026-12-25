"""Two tracks at once: hand the playing engine off so the next can start beside it.

A :class:`~quill.ui.audio_studio.player_panel.PlayerPanel` drives one engine.
A true crossfade (QUILL Player, ``quill.apps.player_crossfade``) needs the end
of one track and the start of the next to sound together, so for the last
seconds of a track the panel is given a *fresh* engine -- the next track loads
into it as usual, with every effect, the speed and the sound card carried
over -- while the engine that was playing keeps going on its own as the
*tail*: its callbacks are silenced, nothing in the window drives it, and the
crossfade fades it out and closes it.

Only libmpv can do this. Two Windows Media sessions in one process are not a
mix anyone can shape (no per-session effects, and the classic control cannot
be duplicated at all), so :func:`hand_off` refuses unless both the playing
engine and the fresh one take audio filters, and the Player falls back to
fading one track out and the next in.
"""

from __future__ import annotations

import logging
from typing import Any

__all__ = ["Handoff", "close_engine", "hand_off"]

_log = logging.getLogger(__name__)


def _ignore(*_args: Any) -> None:
    """A tail engine's callbacks: it has no window to tell any more."""


def close_engine(engine: Any) -> None:
    """Silence and release an engine nothing drives any more. Never raises."""
    try:
        engine.set_volume(0)
    except Exception:  # noqa: BLE001 - an engine already gone is already silent
        pass
    for name in ("terminate", "close"):
        method = getattr(engine, name, None)
        if callable(method):
            try:
                method()
            except Exception:  # noqa: BLE001 - releasing must never break playback
                _log.debug("closing a crossfade tail engine failed", exc_info=True)
            return


class Handoff:
    """One handoff: the *tail* (still playing the old track) and the *fresh* engine."""

    def __init__(self, panel: Any, tail: Any, fresh: Any, callbacks: dict[str, Any]) -> None:
        self.panel = panel
        self.tail = tail
        self.fresh = fresh
        self._callbacks = callbacks

    def undo(self) -> None:
        """Nothing loaded into the fresh engine after all: give the panel its
        playing engine back, as if the handoff had never happened."""
        if self.panel._engine is self.fresh:
            self.panel._engine = self.tail
        for name, callback in self._callbacks.items():
            setattr(self.tail, name, callback)
        close_engine(self.fresh)


def _takes_filters(engine: Any) -> bool:
    return engine is not None and callable(getattr(engine, "set_audio_filters", None))


def hand_off(panel: Any) -> Handoff | None:
    """Give *panel* a fresh engine and leave the playing one running as the tail.

    None, with nothing changed, when the two cannot sound together: not
    libmpv, nothing playing, a Shift+V fade under way, or no second engine.
    """
    from quill.ui.audio.audio_engine import create_engine

    tail = getattr(panel, "_engine", None)
    # QUILL Player with plugins on: the plugin helper mixes the two tracks
    # itself, so no second engine is started beside it. Only an item libmpv is
    # playing while plugins are on (a stream) dips instead, and says so once.
    refuses = getattr(tail, "refuses_handoff", None)
    if callable(refuses) and refuses():
        return None
    if not _takes_filters(tail) or panel.fading() or not tail.is_playing():
        return None
    device_of = getattr(tail, "audio_device", None)
    device = device_of() if callable(device_of) else getattr(panel, "_output_device", "")
    try:
        fresh = create_engine(
            panel,
            on_loaded=panel._on_engine_loaded,
            on_finished=panel._on_engine_finished,
            on_error=panel._on_engine_error,
            audio_device=device or "",
        )
    except Exception:  # noqa: BLE001 - no second engine: fade one, then the other
        _log.debug("no second engine for a crossfade", exc_info=True)
        return None
    if not _takes_filters(fresh):
        if fresh is not None:
            close_engine(fresh)
        return None
    _carry_sound(tail, fresh, panel)
    callbacks = {
        name: getattr(tail, name)
        for name in ("_on_loaded", "_on_finished", "_on_error")
        if hasattr(tail, name)
    }
    for name in callbacks:
        setattr(tail, name, _ignore)
    panel._engine = fresh
    return Handoff(panel, tail, fresh, callbacks)


def _carry_sound(tail: Any, fresh: Any, panel: Any) -> None:
    """The next track sounds as this one does: effects, ReplayGain and speed."""
    try:
        chain_of = getattr(tail, "audio_filters", None)
        fresh.set_audio_filters(chain_of() if callable(chain_of) else "")
        mpv = getattr(tail, "_mpv", None)
        replaygain = mpv.get_str("replaygain") if mpv is not None else None
        setter = getattr(fresh, "set_replaygain", None)
        if replaygain and callable(setter):
            setter(replaygain)
        fresh.set_rate(panel.current_speed())
    except Exception:  # noqa: BLE001 - the next track still plays, only plainer
        _log.debug("carrying the sound to a crossfade engine failed", exc_info=True)
