"""Closing Quill Player keeps the listening place and stops its clocks (qc.md F-12).

The Player saved its resume position on a fifteen-second timer and had no close
handler at all, so closing the window could lose up to fifteen seconds of a
listener's place -- and left two ``wx.Timer`` objects running, owned by a frame
that was gone. The timer-ownership gate (``tests/unit/ui/test_timer_ownership.py``)
found it. Kept out of ``player.py``, which is at its GATE-11 budget.

Since 1.0.0 destroying the frame stops them as well (``EVT_WINDOW_DESTROY``),
and so does the panel and the seek coalescer: a test, or any path that calls
``Destroy()`` without closing, otherwise left the status tick (1 s), the resume
save (15 s) and the hand-over poll (600 ms) armed on a window that was gone.

Since 2026-12-24 Alt+F4 does what "When closing the window" (Preferences >
General) says -- Ask every time, Exit or Minimize to Tray, Radio's and Cast's
three answers -- through the shared ``AppShellFrame.handle_app_close``. Exit,
the default, is what it always did. A real exit still saves the place and
stops the clocks.
"""

from __future__ import annotations

from typing import Any

# The same three answers, words and order as Quill Radio's and QUILL Cast's.
from quill.apps.podcasts_close import (
    _CLOSE_ACTION_LABELS as CLOSE_ACTION_LABELS,
)
from quill.apps.podcasts_close import (
    _CLOSE_ACTION_VALUES as CLOSE_ACTION_VALUES,
)
from quill.apps.podcasts_close import (
    _close_action_index,
    _close_action_value,
)

__all__ = [
    "CLOSE_ACTION_KEY",
    "CLOSE_ACTION_LABELS",
    "CLOSE_ACTION_VALUES",
    "bind",
    "on_player_close",
    "save_close_action",
    "saved_close_action",
    "send_to_tray",
    "stop_player_clocks",
]

#: The saved answer, in the Player's own settings file; the field name Radio
#: and Cast use. Exit when never set: what Alt+F4 always did here.
CLOSE_ACTION_KEY = "close_action"


def send_to_tray(app: Any) -> None:
    """Minimize to Tray: hide the Player, and any window of its; playback goes on.

    The shared close flow calls ``app._send_to_tray`` (Radio, Cast and Studio
    each define their own); :func:`bind` gives the Player this one, because
    ``player.py`` is at its GATE-11 budget. Said, because the reader says
    nothing when a window hides: the tray icon brings it back.
    """
    if getattr(app, "_tray_icon", None) is None:
        # No tray icon (it could not be made): hiding would leave the Player
        # playing with no way back, so it goes to the taskbar instead.
        app._announce("QUILL Player is minimized to the taskbar and keeps playing.")
        app.frame.Iconize(True)
        return
    # Said before the window hides, so the next window's focus does not cut it off.
    app._announce("QUILL Player is in the tray and keeps playing. The tray icon brings it back.")
    windows = getattr(app, "_windows", None)
    hide_all = getattr(windows, "hide_all", None)
    if callable(hide_all):
        hide_all()
    if getattr(app, "_classic_active", False):
        for context in tuple(app._classic_windows):
            app._close_classic_window(context, focus=False)
    app.frame.Hide()


def bind(app: Any) -> None:
    """Closing saves the place and stops the clocks; destroying stops them too."""
    import wx

    app._send_to_tray = lambda: send_to_tray(app)  # Minimize to Tray, for the close flow
    frame = app.frame
    frame.Bind(wx.EVT_CLOSE, lambda e: on_player_close(app, e))
    frame_id = frame.GetId()

    def on_destroy(event: Any) -> None:
        event.Skip()
        # By id: children send their own, and a window mid-destruction no
        # longer comes back as the same Python wrapper.
        if event.GetId() == frame_id:
            stop_player_clocks(app)

    frame.Bind(wx.EVT_WINDOW_DESTROY, on_destroy)


def stop_player_clocks(app: Any) -> None:
    """Stop every timer the Player started. Safe to call twice.

    The frame's five are named here, in a literal tuple, which is what the
    timer-ownership gate (test_timer_ownership.py) can see. The panel's tick
    and fade, and the seek coalescer's two CallLaters, stop through their owners.
    """
    for name in (
        "_resume_timer",
        "_sleep_timer",
        "_status_timer",
        "_handover_timer",
        "_crossfade_timer",
    ):
        timer = getattr(app, name, None)
        if timer is None:
            continue
        try:
            timer.Stop()
        except Exception:  # noqa: BLE001 - a timer already gone is already stopped
            pass
    # The crossfade's tail engine is closed here too: a second libmpv still
    # playing the end of the last track is not a clock, but it must not outlive
    # the window that drove it.
    for owner, method in (
        ("_seek_coalescer", "cancel"),
        ("_player", "stop_clocks"),
        (None, "_end_overlap"),
    ):
        stop = getattr(app if owner is None else getattr(app, owner, None), method, None)
        if stop is None:
            continue
        try:
            stop()
        except Exception:  # noqa: BLE001 - a window going away must not raise
            pass


def saved_close_action() -> str:
    """The saved "When closing the window" answer; Exit when never set or unreadable."""
    from quill.apps.player_transport import deck_pref

    return _close_action_value(_close_action_index(deck_pref(CLOSE_ACTION_KEY) or "exit"))


def save_close_action(value: str) -> None:
    from quill.apps.player_transport import save_deck_pref

    save_deck_pref(CLOSE_ACTION_KEY, _close_action_value(_close_action_index(value)))


def _is_playing(app: Any) -> bool:
    try:
        return bool(app._player.is_playing())
    except Exception:  # noqa: BLE001 - a close must never fail on a probe
        return False


def _confirm(app: Any) -> str | None:
    """Exit / Minimize to Tray / Cancel; run deferred, never inside EVT_CLOSE."""
    from quill.ui.media.player_close_confirm_dialog import PlayerCloseConfirmDialog

    result = PlayerCloseConfirmDialog(app.frame, announce_cb=app._announce).show()
    if result is None:
        return None  # Cancel: stay open, nothing to remember.
    action, dont_ask_again = result
    if dont_ask_again:
        save_close_action(action)
    return action


def _shutdown(app: Any) -> None:
    """What a real exit does: save the place, stop the clocks, take down the icon.

    The tray icon has to go here: a live ``TaskBarIcon`` keeps wx's main loop
    running, so File > Exit closed the window and left the Player running,
    invisible except for its icon (2026-12-26).
    """
    try:
        app._save_resume()
        if hasattr(app, "_playlist"):
            from quill.apps.player_session import save_session

            save_session(app)
    except Exception:  # noqa: BLE001 - closing must never be blocked by a save
        pass
    dispose = getattr(app, "_classic_dispose", None)
    if callable(dispose):
        dispose()
    stop_player_clocks(app)
    app._remove_tray_icon()


def on_player_close(app: Any, event: Any) -> None:
    """Alt+F4 and the title bar's X: exit, minimize to the tray, or ask.

    Through the shared ``AppShellFrame.handle_app_close``, as Radio, Cast and
    Studio close: File > Exit and the tray's Exit always exit
    (``_exit_requested``); Ask asks only while something is playing, deferred
    out of the close handler; Minimize hides the window and playback goes on.
    """
    app.handle_app_close(
        event,
        close_action=saved_close_action(),
        protected=_is_playing(app),
        confirm=lambda: _confirm(app),
        shutdown=lambda: _shutdown(app),
    )
