"""Spotify state polling for the Radio playback controller."""

from __future__ import annotations

from typing import Any

from quill.ui.radio.playback_state import RadioPlayerState


def install_spotify_poll(controller: Any, parent: object) -> None:
    if parent is None:
        controller._spotify_poll_timer = None
        return

    import wx  # noqa: PLC0415 - UI-only module

    try:
        timer = wx.Timer(parent)
    except (TypeError, RuntimeError):
        timer = wx.Timer()
    controller._spotify_poll_timer = timer
    bind = getattr(parent, "Bind", None)
    if callable(bind):
        bind(wx.EVT_TIMER, lambda event: _on_spotify_poll(controller, event, timer), timer)
    timer.Start(1000)

    from quill.ui.surface_lifetime import stop_timer_on_destroy

    if callable(getattr(parent, "Bind", None)):
        stop_timer_on_destroy(parent, timer)


def _on_spotify_poll(controller: Any, event: object, timer: object) -> None:
    if getattr(event, "GetId", lambda: -1)() != timer.GetId():
        return
    if controller._engine is not controller._spotify_engine:
        return
    if controller._state.state is not RadioPlayerState.PLAYING:
        return
    request = getattr(controller._engine, "request_state", None)
    if callable(request):
        request()
