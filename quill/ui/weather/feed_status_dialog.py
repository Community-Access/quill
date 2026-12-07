"""Alert Feed Status: a read-only text window with Copy.

The text itself is built by ``quill.core.weather.feed_health`` (so every
sentence is testable without a window); this is only the frame around it. The
text box is multi-line and read-only so a screen reader's review cursor works,
and the same text is what Copy puts on the clipboard.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.ui.dialog_contract import (
    apply_modal_ids,
    bind_close_button,
    set_accessible_name,
    show_modal_dialog,
)
from quill.ui.weather import reading_box


class FeedStatusDialog:
    def __init__(
        self,
        parent: object,
        *,
        text: str,
        announce_cb: Callable[[str], None] | None = None,
        title: str = "Alert Feed Status",
        intro: str = "",
        box_name: str = "Alert feed status report",
        box_help: str = "",
    ) -> None:
        import wx

        self._wx = wx
        self._text = text
        self._title = title
        self._announce = announce_cb or (lambda _m: None)
        self.dialog = wx.Dialog(
            parent, title=title, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        root = wx.BoxSizer(wx.VERTICAL)
        intro_label = wx.StaticText(
            self.dialog,
            label=intro
            or "Whether Quill Weather can reach each of its alert sources (the National "
            "Weather Service, Environment Canada, MeteoAlarm and others), and the last "
            "alerts it provided.",
        )
        root.Add(intro_label, 0, wx.ALL, 12)
        # Made empty, filled after (reading_box: over 64 KB would be RichEdit).
        self._box = wx.TextCtrl(self.dialog, style=reading_box.style(wx))
        self._box.ChangeValue(text)
        reading_box.fit(self._box)  # room to read, not a slot
        set_accessible_name(self._box, box_name)
        self._box.SetHelpText(
            "A read-only report. For each watched place it gives the state of the "
            "alert feed, the last successful check, the last attempt, what went "
            "wrong in plain words, and the last alerts the service provided, "
            "marked last known when they are old. Use the arrow keys to read it."
        )
        if box_help:  # another report in the same window (the forecaster's text)
            self._box.SetHelpText(box_help)
        root.Add(self._box, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 12)
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.AddStretchSpacer()
        copy_btn = wx.Button(self.dialog, wx.ID_ANY, "&Copy")
        copy_btn.SetHelpText("Copy the whole report to the clipboard.")
        row.Add(copy_btn, 0, wx.RIGHT, 6)
        close_btn = wx.Button(self.dialog, wx.ID_CANCEL, "Close")
        close_btn.SetHelpText("Close this window. Escape does the same.")
        row.Add(close_btn)
        root.Add(row, 0, wx.EXPAND | wx.ALL, 12)
        self.dialog.SetSizer(root)
        root.Fit(self.dialog)
        reading_box.size_window(self.dialog)
        copy_btn.Bind(wx.EVT_BUTTON, lambda _e: self._copy())
        bind_close_button(self.dialog, close_btn, modeless=False)

    def _copy(self) -> None:
        wx = self._wx
        clipboard: Any = wx.TheClipboard
        if clipboard.Open():
            try:
                clipboard.SetData(wx.TextDataObject(self._text))
            finally:
                clipboard.Close()
            self._announce(f"{self._title} copied.")
        else:
            self._announce("Could not open the clipboard.")

    def show(self) -> None:
        self.dialog.CentreOnParent()
        apply_modal_ids(
            self.dialog,
            affirmative_id=self._wx.ID_CANCEL,
            affirmative_label="Close",
            cancel_id=self._wx.ID_CANCEL,
            cancel_label="Close",
        )
        try:
            show_modal_dialog(self.dialog, self._title, announce=self._announce)
        finally:
            self.dialog.Destroy()
