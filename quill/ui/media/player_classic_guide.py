"""Native searchable guide opened directly from a Classic surface."""

from __future__ import annotations

import wx

from quill.core.media.player_classic_commands import Command, guide_rows
from quill.ui.accessible_names import set_accessible_name
from quill.ui.dialog_contract import apply_modal_ids


class ClassicGuideDialog(wx.Dialog):
    def __init__(self, parent, context: str, extra: tuple[Command, ...], *, all_contexts=False):
        super().__init__(
            parent, title="Classic Keyboard Guide", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self.context, self.extra = context, extra
        root = wx.BoxSizer(wx.VERTICAL)
        intro = wx.StaticText(
            self, label=f"Keyboard help: {context}. Escape closes help and returns to that window."
        )
        intro.Wrap(self.FromDIP(550))
        root.Add(intro, 0, wx.EXPAND | wx.ALL, 6)
        root.Add(wx.StaticText(self, label="&Search commands:"), 0, wx.ALL, 6)
        self.query = wx.TextCtrl(self, name="Search commands")
        set_accessible_name(self.query, "Search commands")
        self.query.SetHelpText("Type a key, command, or window name to filter the reference.")
        root.Add(self.query, 0, wx.EXPAND | wx.ALL, 6)
        self.all = wx.CheckBox(self, label="Show &all window contexts")
        self.all.SetValue(all_contexts)
        self.all.SetHelpText(
            "Unchecked: show commands that apply here; checked: include every window."
        )
        root.Add(self.all, 0, wx.ALL, 6)
        root.Add(wx.StaticText(self, label="Matching &commands:"), 0, wx.ALL, 6)
        self.results = wx.ListBox(self, name="Matching commands", size=self.FromDIP((540, 230)))
        set_accessible_name(self.results, "Matching commands")
        self.results.SetHelpText(
            "Arrow through results. Each row gives the effective key, action and window."
        )
        root.Add(self.results, 1, wx.EXPAND | wx.ALL, 6)
        self.count = wx.StaticText(self, label="")
        root.Add(self.count, 0, wx.ALL, 6)
        close = wx.Button(self, wx.ID_CANCEL, label="Close")
        close.SetHelpText("Return to the window where you asked for help.")
        buttons = wx.StdDialogButtonSizer()
        buttons.AddButton(close)
        buttons.Realize()
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, 6)
        self.SetSizerAndFit(root)
        apply_modal_ids(self, affirmative_id=None, cancel_id=wx.ID_CANCEL, cancel_label="Close")
        self.query.Bind(wx.EVT_TEXT, self._refresh)
        self.all.Bind(wx.EVT_CHECKBOX, self._refresh)
        self._refresh()
        self.query.SetFocus()

    def _refresh(self, _event=None):
        rows = guide_rows(self.context, self.all.GetValue(), self.query.GetValue(), self.extra)
        self.results.Set([f"{c.key}: {c.description} ({c.context})" for c in rows])
        self.count.SetLabel(f"{len(rows)} commands")
        if rows:
            self.results.SetSelection(0)
