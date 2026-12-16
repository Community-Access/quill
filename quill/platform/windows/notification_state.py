"""Whether Windows will actually show a desktop notification right now.

A toast can be raised without error and still never be seen or heard: Focus
Assist (Do Not Disturb), a full-screen app or a presentation keeps it out of
sight, and the screen reader never reads it. When the toast is the only copy
of a result -- a finished transcription told once, in words
(:mod:`quill.ui.transcription_notify`) -- the caller has to know, so it can
say the sentence instead.

``SHQueryUserNotificationState`` answers that. Only
``QUNS_ACCEPTS_NOTIFICATIONS`` means a toast will be shown; every other state,
and any failure to ask, reads as "no", because the cost of a wrong "yes" is a
result nobody hears, and the cost of a wrong "no" is one sentence spoken.
Off Windows there is nothing to ask, and the answer is yes.
"""

from __future__ import annotations

import sys

__all__ = ["QUNS_ACCEPTS_NOTIFICATIONS", "accepts_notifications"]

#: ``QUERY_USER_NOTIFICATION_STATE``: the one state in which a toast is shown.
QUNS_ACCEPTS_NOTIFICATIONS = 5


def accepts_notifications() -> bool:
    """``True`` when a desktop notification raised now would be shown."""
    if sys.platform != "win32":
        return True
    try:
        import ctypes
        from ctypes import wintypes

        state = ctypes.c_int(0)
        query = ctypes.windll.shell32.SHQueryUserNotificationState
        query.argtypes = [ctypes.POINTER(ctypes.c_int)]
        query.restype = wintypes.LONG
        if query(ctypes.byref(state)) != 0:
            return False
        return state.value == QUNS_ACCEPTS_NOTIFICATIONS
    except Exception:  # noqa: BLE001 - unsure means "speak it instead"
        return False
