"""Closing Quill Player keeps the listening place and stops its clocks (qc.md F-12).

The Player saved its resume position on a fifteen-second timer and had no close
handler at all, so closing the window could lose up to fifteen seconds of a
listener's place -- and left two ``wx.Timer`` objects running, owned by a frame
that was gone. The timer-ownership gate (``tests/unit/ui/test_timer_ownership.py``)
found it. Kept out of ``player.py``, which is at its GATE-11 budget.
"""

from __future__ import annotations

from typing import Any

__all__ = ["on_player_close"]


def on_player_close(app: Any, event: Any) -> None:
    """Save the position, stop the clocks, and let the window close."""
    if getattr(app, "_making_clip", False) and event.CanVeto():
        event.Veto()
        app._announce("The clip is being saved. Close Player when it finishes.")
        return
    if getattr(app, "_editing_tags", False) and event.CanVeto():
        event.Veto()
        app._announce("Finish editing tags before closing Player.")
        return
    if getattr(app, "_chapter_drafts", None) and not app._chapters_allow_close(event):
        return
    try:
        # A just-saved edit may be reopening. Never replace its listening
        # position with the decoder's transient zero while loading.
        if getattr(getattr(app, "_player", None), "awaiting_audio", False) is not True:
            app._save_resume()
    except Exception:  # noqa: BLE001 - closing must never be blocked by a save
        pass
    for name in (
        "_resume_timer",
        "_sleep_timer",
        "_status_timer",
        "_listen_timer",
        "_handover_timer",
        "_pending_dsp",
        "_fade_call",
        "_mix_timer",
        "_clip_clock",
    ):
        timer = getattr(app, name, None)
        if timer is None:
            continue
        try:
            timer.Stop()
        except Exception:  # noqa: BLE001 - a timer already gone is already stopped
            pass
    if getattr(app, "_clip_preview", None):
        app._drop_clip()
    if callable(getattr(app, "_discard_mix", None)):
        app._discard_mix()
    if getattr(app, "_pending_tags", None):
        app._check_pending_tags(closing=True)
    if callable(getattr(app, "_close_plugins", None)):
        app._close_plugins()
    event.Skip()
