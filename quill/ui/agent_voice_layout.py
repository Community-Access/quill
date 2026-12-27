"""Scrollable native voice controls embedded in an existing agent window."""

from __future__ import annotations

import wx
from wx.lib.scrolledpanel import ScrolledPanel

from quill.ui.accessible_names import set_accessible_name
from quill.ui.dpi import dip, dip_size


class AgentVoiceScrollPanel(ScrolledPanel):
    """Bounded native panel: every focused control scrolls into the viewport."""

    status: wx.StaticText

    def create_voice_selector(self, root: wx.Sizer, pad: int) -> None:
        voice_row = wx.BoxSizer(wx.VERTICAL)
        self.refresh = wx.Button(self, label="Find installed voices")
        self.refresh.SetHelpText("List installed system voices only, without downloading anything.")
        voice_row.Add(self.refresh, 0, wx.ALL | wx.EXPAND, pad)
        voice_row.Add(
            wx.StaticText(self, label="Agent voice preference scope"), 0, wx.LEFT | wx.TOP, pad
        )
        self.voice_scope = wx.Choice(self, choices=["Default for agents"])
        self.voice_scope.SetSelection(0)
        set_accessible_name(self.voice_scope, "Agent voice preference scope")
        self.voice_scope.SetHelpText(
            "Choose default, current AI connection, agent answer, "
            "or local brief and recap narrator. "
            "A role override takes precedence over a connection, then default."
        )
        voice_row.Add(self.voice_scope, 0, wx.ALL | wx.EXPAND, pad)
        voice_row.Add(
            wx.StaticText(self, label="Installed local agent voice for selected scope"),
            0,
            wx.LEFT | wx.TOP,
            pad,
        )
        self.voice = wx.Choice(self, choices=["Automatic installed local voice"])
        self.voice.SetSelection(0)
        set_accessible_name(self.voice, "Installed local agent voice for selected scope")
        self.voice.SetHelpText("Choose an installed voice or remove this scope's override.")
        self.stop_reply = wx.Button(self, label="Stop readback")
        self.stop_reply.SetHelpText("Stop this agent's local playback.")
        for item in (self.voice, self.stop_reply):
            voice_row.Add(item, 0, wx.ALL | wx.EXPAND, pad)
        root.Add(voice_row, 0, wx.EXPAND)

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
