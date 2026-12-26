"""Scrollable native voice controls embedded in an existing agent window."""

from __future__ import annotations

import wx
from wx.lib.scrolledpanel import ScrolledPanel

from quill.ui.dpi import dip, dip_size


class AgentVoiceScrollPanel(ScrolledPanel):
    """Bounded native panel: every focused control scrolls into the viewport."""

    status: wx.StaticText

    def finish_layout(self, sizer: wx.Sizer) -> None:
        self.SetSizer(sizer)
        self.SetMinSize(dip_size(self, 260, 150))
        self.SetupScrolling(
            scroll_x=True,
            rate_x=dip(self, 12),
            rate_y=dip(self, 12),
            scrollToTop=False,
            scrollIntoView=True,
        )

    def label_status(self, message: str) -> None:
        status = self.status
        status.SetLabel(message)
        status.Wrap(max(dip(self, 240), self.GetClientSize().width - dip(self, 12)))
        self.Layout()
        self.FitInside()


def reveal_voice_panel(window: wx.Frame, parent: wx.Window) -> None:
    """Grow only as needed, without recentering or changing the saved size floor."""
    if window.IsMaximized() or window.IsFullScreen():
        parent.Layout()
        return
    parent.InvalidateBestSize()
    window.InvalidateBestSize()
    needed = window.ClientToWindowSize(parent.GetBestSize())
    current = window.GetSize()
    display = wx.Display.GetFromWindow(window)
    area = wx.Display(0 if display == wx.NOT_FOUND else display).GetClientArea()
    size = wx.Size(
        max(current.width, min(needed.width, area.width)),
        max(current.height, min(needed.height, area.height)),
    )
    if size != current:
        window.SetSize(size)
    parent.Layout()
