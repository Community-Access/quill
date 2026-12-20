"""One favorites write per burst of Volume Up/Down, not one per keystroke.

A favorite remembers the volume it last played at. Holding Volume Up used to
write the whole favorites file on the UI thread for every step, so a held key
stuttered playback feedback on a slow or synced disk (#4706 row 23). The write
is now deferred until the keys have been still for :data:`SAVE_DELAY_MS`; any
structural favorites save, and Radio's close, write what is pending at once,
so the value on disk is always the last one asked for.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

#: Quiet time after the last volume change before the favorites file is written.
SAVE_DELAY_MS = 750
_TIMER = "_radio_favorite_volume_timer"


def schedule(host: Any) -> None:
    """Write the favorites once the volume keys have been still a moment."""
    timer = getattr(host, _TIMER, None)
    if timer is not None:
        try:
            if timer.IsRunning():
                timer.Start(SAVE_DELAY_MS)  # restart the quiet period
                return
        except RuntimeError:  # the timer's C++ side is gone
            pass
    try:
        setattr(host, _TIMER, host._wx.CallLater(SAVE_DELAY_MS, flush_quietly, host))
    except Exception:  # noqa: BLE001 - no timer, no deferral: write now instead
        logger.debug("Could not defer the favorite volume save", exc_info=True)
        setattr(host, _TIMER, None)
        _write(host)


def cancel(host: Any) -> None:
    """Forget a pending write (the caller is about to write the same state)."""
    timer = getattr(host, _TIMER, None)
    setattr(host, _TIMER, None)
    if timer is not None:
        try:
            timer.Stop()
        except Exception:  # noqa: BLE001 - an already-finished or destroyed timer
            pass


def pending(host: Any) -> bool:
    return getattr(host, _TIMER, None) is not None


def flush(host: Any) -> None:
    """Write a pending favorite volume now; nothing if none is pending."""
    if not pending(host):
        return
    cancel(host)
    _write(host)


def flush_quietly(host: Any) -> None:
    """:func:`flush` for a timer or a close path: a failed write is logged, not raised."""
    try:
        flush(host)
    except Exception:  # noqa: BLE001 - one failed write must not stop the caller
        logger.exception("Could not save a favorite's remembered volume")


def _write(host: Any) -> None:
    from quill.core.paths import app_data_dir
    from quill.core.radio import favorites as radio_favorites

    radio_favorites.save_favorites(app_data_dir(), host._radio_favorites)
