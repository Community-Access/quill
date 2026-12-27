"""Move focus to a control now if it can take it, or as soon as its window is up.

``SetFocus`` on a control whose window is not on screen yet does nothing on
wxMSW except print ``'SetFocus' failed with error 0x00000057 (The parameter
is incorrect.)`` to the console (Quill Cast at launch, 2026-12-26: the main
window focused its content while it was still being built, and the welcome
dialog focused its text before it was shown). The focus move was lost as well
as noisy, so this keeps it: a window that is not shown yet gets the move when
it is, after the show has finished (``CallAfter``), which is also after the
platform has parked focus on the first control it found.

The latest request for a window wins: a window built in steps may ask to focus
two things before it is shown, and the last one asked is the one meant.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

_PENDING_ATTR = "_quill_focus_when_shown"


def can_take_focus(window: Any) -> bool:
    """True when *window* is alive, on screen and enabled."""
    try:
        return bool(window) and window.IsShownOnScreen() and window.IsEnabled()
    except Exception:  # noqa: BLE001 - a window mid-teardown cannot take focus
        return False


def focus_when_shown(window: Any) -> bool:
    """Focus *window* now if it can; else once its top-level window is shown.

    Something that is not a ``wx.Window`` (a test double) is focused at once.
    Returns True when focus moved now. When the top-level window is already
    shown and *window* still cannot take focus (a hidden page, a disabled
    control), nothing is done: ``SetFocus`` would have failed there too.
    """
    import wx

    if not isinstance(window, wx.Window) or can_take_focus(window):
        window.SetFocus()
        return True
    try:
        top = wx.GetTopLevelParent(window)
    except Exception:  # noqa: BLE001 - mid-teardown
        return False
    if top is None or top.IsShown():
        logger.debug("focus not moved: %r cannot take focus", window)
        return False
    already_waiting = getattr(top, _PENDING_ATTR, None) is not None
    setattr(top, _PENDING_ATTR, window)
    if already_waiting:
        return False

    def _on_show(event: Any) -> None:
        event.Skip()
        if not event.IsShown():
            return
        top.Unbind(wx.EVT_SHOW, handler=_on_show)
        target = getattr(top, _PENDING_ATTR, None)
        setattr(top, _PENDING_ATTR, None)
        if target is not None:
            wx.CallAfter(_focus_if_able, target)

    top.Bind(wx.EVT_SHOW, _on_show)
    return False


def _focus_if_able(window: Any) -> None:
    if can_take_focus(window):
        window.SetFocus()
