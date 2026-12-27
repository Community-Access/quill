"""A native, keyboard-scrolling project task viewport for small/high-DPI screens."""

from __future__ import annotations

from math import ceil, floor

import wx
from wx.lib.scrolledpanel import ScrolledPanel

from quill.ui.dpi import dip, dip_size, fit_to_work_area


class ProjectTaskPanel(ScrolledPanel):
    """All original task controls keep their tab order and focus identities.

    The virtual content is measured independently of its viewport. The native
    child-focus handler scrolls the focused control into view; resizing, changing
    the look, or adding a queued row never resets the reading selection or draft.
    """

    def __init__(self, parent: wx.Window) -> None:
        super().__init__(parent, style=wx.TAB_TRAVERSAL | wx.HSCROLL | wx.VSCROLL)
        self.SetMinSize(dip_size(self, 320, 200))
        self.Bind(wx.EVT_SIZE, self._resized)

    def _resized(self, event: wx.SizeEvent) -> None:
        self.Layout()
        event.Skip()

    def Layout(self) -> bool:
        sizer = self.GetSizer()
        if sizer is None:
            return super().Layout()
        # First measure native controls, then lay out against the virtual
        # content. A second pass includes the real wrapping widths/heights.
        for _ in range(2):
            needed = sizer.CalcMin()
            client = self.GetClientSize()
            virtual = wx.Size(max(needed.width, client.width), max(needed.height, client.height))
            if self.GetVirtualSize() != virtual:
                self.SetVirtualSize(virtual)
            laid_out = super().Layout()
        return laid_out

    def ScrollChildIntoView(self, child: wx.Window) -> None:
        """Use the native child-focus event; round outward at both edges."""
        rect = self.GetChildRectRelativeToSelf(child)
        start_x, start_y = self.GetViewStart()
        rate_x, rate_y = self.GetScrollPixelsPerUnit()
        client = self.GetClientSize()

        def axis(start: int, rate: int, pos: int, extent: int, limit: int) -> int:
            if not rate:
                return start
            if pos < 0 or extent > limit:
                return max(0, floor(start + pos / rate))
            if pos + extent > limit:
                return ceil(start + (pos + extent - limit) / rate)
            return start

        x = axis(start_x, rate_x, rect.x, rect.width, client.width)
        y = axis(start_y, rate_y, rect.y, rect.height, client.height)
        if (x, y) != (start_x, start_y):
            self.Scroll(x, y)

    def enable_scrolling(self) -> None:
        # ScrolledPanel already binds the real child-focus handler. Set a
        # native scroll rate directly, avoiding its deferred scroll-to-top.
        rate = max(1, dip(self, 8))
        self.SetScrollRate(rate, rate)
        self.Layout()


def fit_project_task(window: wx.Frame, panel: ProjectTaskPanel, transcript: wx.TextCtrl) -> None:
    """Keep the real window in the display; scroll rather than squeeze controls."""

    reading_minimum = dip_size(transcript, -1, 100)
    transcript.SetMinSize(reading_minimum)
    panel.GetSizer().SetItemMinSize(transcript, reading_minimum)
    outer = wx.BoxSizer(wx.VERTICAL)
    outer.Add(panel, 1, wx.EXPAND)
    window.SetSizer(outer)
    panel.InvalidateBestSize()
    window.InvalidateBestSize()
    panel.enable_scrolling()
    fit_to_work_area(window)
    window.Layout()
    panel.Layout()
