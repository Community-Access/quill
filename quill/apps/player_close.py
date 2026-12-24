"""Closing Quill Player keeps the listening place and stops its clocks (qc.md F-12).

The Player saved its resume position on a fifteen-second timer and had no close
handler at all, so closing the window could lose up to fifteen seconds of a
listener's place -- and left two ``wx.Timer`` objects running, owned by a frame
that was gone. The timer-ownership gate (``tests/unit/ui/test_timer_ownership.py``)
found it. Kept out of ``player.py``, which is at its GATE-11 budget.

Since 2.0.0 destroying the frame stops them as well (``EVT_WINDOW_DESTROY``),
and so does the panel and the seek coalescer: a test, or any path that calls
``Destroy()`` without closing, otherwise left the status tick (1 s), the resume
save (15 s) and the hand-over poll (600 ms) armed on a window that was gone.
"""

from __future__ import annotations

from typing import Any

__all__ = ["bind", "on_player_close", "stop_player_clocks"]


def bind(app: Any) -> None:
    """Closing saves the place and stops the clocks; destroying stops them too."""
    import wx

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
        "_listen_timer",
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


def on_player_close(app: Any, event: Any) -> None:
    """Save the position, stop the clocks, and let the window close."""
    try:
        app._save_resume()
    except Exception:  # noqa: BLE001 - closing must never be blocked by a save
        pass
    stop_player_clocks(app)
    event.Skip()
