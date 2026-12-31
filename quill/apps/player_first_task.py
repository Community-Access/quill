"""QUILL Player, before anything is open (FUX-09).

With nothing open, every transport button is greyed, so focus that "opens on
the transport" fell to whatever was left -- the Volume slider -- and the Now
Playing line said only "Open a file or a folder to begin." Now a line before
Now Playing names the two File menu commands that begin, with their keys, and
it is where focus lands while nothing is open. It is a single-line read-only
field (:class:`~quill.ui.empty_state_line.EmptyStateLine`), so a screen reader
reads the whole sentence on focus, and the app never speaks it. It goes away
the moment something opens.

Since 1.0.0 focus starts on the Deck either way (owner, 2026-12-23: the Deck is
home), and the Deck's own name carries the same sentence while nothing is
open, so it is heard on arrival; the line stays one Shift+Tab before it.
"""

from __future__ import annotations

from typing import Any

from quill.core.first_task import NextAction, first_task_line
from quill.ui.empty_state_line import EmptyStateLine

__all__ = ["NOTHING_OPEN", "NOW_PLAYING_EMPTY", "attach", "build", "focus_initial"]

#: Now Playing's own value while nothing is open.
NOW_PLAYING_EMPTY = "Nothing open."
NOTHING_OPEN = first_task_line(
    "Nothing is open yet.",
    (
        NextAction("Open File", key="Ctrl+O", does="plays a file"),
        NextAction("Open Folder as Book", key="Shift+L", does="plays a folder in order"),
    ),
)


def build(host: Any, parent: Any, sizer: Any) -> None:
    """The line, made before the Deck so it is first in the Tab order."""
    import wx

    line = EmptyStateLine(parent, name="Getting started")
    if getattr(host, "_deck", None) is not None:
        line.ctrl.MoveBeforeInTabOrder(host._deck)
    sizer.Insert(0, line.ctrl, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 8)
    host._first_task_line = line


def _sync(host: Any) -> None:
    line = getattr(host, "_first_task_line", None)
    now_playing = getattr(host, "_now_playing", None)
    if line is None or now_playing is None:
        return
    empty = now_playing.GetValue() == NOW_PLAYING_EMPTY and not getattr(
        host, "_classic_active", False
    )
    line.update(NOTHING_OPEN if empty else "", then_focus=getattr(host, "_deck", None))


def attach(host: Any) -> None:
    """Now Playing starts empty, and the line follows it: shown until something opens."""
    host._now_playing.SetValue(NOW_PLAYING_EMPTY)
    host._now_playing.subscribe(lambda _title: _sync(host))
    _sync(host)


def focus_initial(host: Any) -> None:
    """The Deck, always: it is home (owner, 2026-12-23; player.md 3.1)."""
    target = getattr(host, "_deck", None) or host._player
    target.SetFocus()
