"""Right-click acts on the row under the pointer, not the one selected before.

A ``wx.ListBox`` does not move its selection on a right-click, so a context menu
built from ``GetSelection()`` acted on the previous row: the menu said "Remove"
and removed a different folder (#3809). The Applications key and Shift+F10 send
a context-menu event with no pointer position and keep the keyboard selection.
"""

from __future__ import annotations

from typing import Any


def select_row_under_pointer(listbox: Any, event: Any, wx: Any) -> None:
    """Select the row the mouse is over; leave the selection for a keyboard open."""
    get_position = getattr(event, "GetPosition", None)
    if not callable(get_position):
        return
    position = get_position()
    if position == wx.DefaultPosition:
        return
    if isinstance(event, wx.ContextMenuEvent):
        position = listbox.ScreenToClient(position)
    row = listbox.HitTest(position)
    if row != wx.NOT_FOUND and row != listbox.GetSelection():
        listbox.SetSelection(row)
