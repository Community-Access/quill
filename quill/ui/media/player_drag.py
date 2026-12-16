"""A local Player list drag or a drop of Explorer files.

Only a drag begun by these views can move rows. The data object carries an
opaque ticket. Actual row identities, file paths and history stay in Player.
"""

from __future__ import annotations

from typing import Any
from uuid import uuid4

import wx

from quill.ui.dpi import dip

_TICKET = "application/x-quill-player-rows"


def insertion(view: Any, x: int, y: int) -> tuple[int, int]:
    """Return the insertion slot and its on-screen line, including an empty list."""
    count = 0 if getattr(view, "is_empty", False) else view.GetItemCount()
    if not count:
        return 0, 0
    row, _flags = view.HitTest((x, y))[:2]
    if row < 0:
        first = max(0, view.GetTopItem())
        rect = view.GetItemRect(first)
        if y <= rect.top:
            return first, rect.top
        row = min(count - 1, first + view.GetCountPerPage())
    rect = view.GetItemRect(row)
    if y < rect.top + rect.height / 2:
        return row, rect.top
    return row + 1, rect.bottom


class _Target(wx.DropTarget):
    def __init__(self, view: Any, side: str, host: Any):
        super().__init__()
        self.view, self.side, self.host = view, side, host
        self.ticket = wx.CustomDataObject(wx.DataFormat(_TICKET))
        self.files = wx.FileDataObject()
        self.data = wx.DataObjectComposite()
        self.data.Add(self.ticket, True)
        self.data.Add(self.files)
        self.SetDataObject(self.data)
        self.overlay = wx.Overlay()
        self.line = -1

    def _paint(self, line: int) -> None:
        if line == self.line:
            return
        dc = wx.ClientDC(self.view)
        layer = wx.DCOverlay(self.overlay, dc)
        layer.Clear()
        if line >= 0:
            colour = wx.SystemSettings.GetColour(wx.SYS_COLOUR_HIGHLIGHT)
            dc.SetPen(wx.Pen(colour, dip(self.view, 3)))
            dc.DrawLine(0, line, self.view.GetClientSize().width, line)
        del layer
        self.line = line
        if line < 0:
            self.overlay.Reset()

    def OnDragOver(self, x: int, y: int, default: int) -> int:  # noqa: N802 - wx
        slot, line = insertion(self.view, x, y)
        height = self.view.GetClientSize().height
        margin = dip(self.view, 12)
        if y < margin and self.view.GetTopItem() > 0:
            self.view.EnsureVisible(self.view.GetTopItem() - 1)
        elif y > height - margin and slot < self.view.GetItemCount():
            self.view.EnsureVisible(slot)
        self._paint(min(max(1, line), max(1, height - 2)))
        return wx.DragMove if self.host._list_drag is not None else wx.DragCopy

    def OnLeave(self) -> None:  # noqa: N802 - wx
        self._paint(-1)

    def OnData(self, x: int, y: int, default: int) -> int:  # noqa: N802 - wx
        self.OnLeave()
        if not self.GetData():
            return wx.DragNone
        slot, _line = insertion(self.view, x, y)
        if self.data.GetReceivedFormat() == self.ticket.GetFormat():
            if self.host._drop_rows(bytes(self.ticket.GetData()), self.side, slot):
                return wx.DragMove
        elif self.host._insert_files(self.side, self.files.GetFilenames(), slot):
            return wx.DragCopy
        return wx.DragNone


def bind_list_drag(host: Any, view: Any, side: str) -> None:
    """Put the same drop target on the two reports and keep the source unchanged on cancel."""
    view.SetDropTarget(_Target(view, side, host))

    def begin(event: Any) -> None:
        ticket = uuid4().bytes
        if not host._begin_drag(side, ticket, event.GetIndex()):
            return
        try:
            data = wx.CustomDataObject(wx.DataFormat(_TICKET))
            data.SetData(ticket)
            source = wx.DropSource(view)
            source.SetData(data)
            source.DoDragDrop(wx.Drag_DefaultMove)
        finally:
            host._list_drag = None

    view.Bind(wx.EVT_LIST_BEGIN_DRAG, begin)
