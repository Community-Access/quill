"""An explicit dialog so Space never changes the ordinary playback keys."""

from __future__ import annotations

import wx

from quill.core.media.player_info import format_duration
from quill.core.media.player_marks import TrackMarks
from quill.ui.accessible_names import set_accessible_name
from quill.ui.dialog_contract import apply_modal_ids

_ACTIONS = (
    ("save", "Save checked as new playlist"),
    ("play", "Play only checked (replace playlist; Undo restores it)"),
    ("queue", "Queue checked next (add copies)"),
    ("move", "Move checked as a group"),
    ("remove", "Remove checked from playlist (keep files)"),
)


class MarkTracksDialog(wx.Dialog):
    """Native checkable list view on 4.4+, standard multiple-selection fallback on older builds."""

    def __init__(self, parent: wx.Window, marks: TrackMarks) -> None:
        super().__init__(
            parent, title="Mark Tracks", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self.marks = marks
        self.visible: list[int] = []
        self.updating = False
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="&Filter tracks:"), 0, wx.ALL, 5)
        self.search = wx.TextCtrl(self, name="Filter tracks")
        set_accessible_name(self.search, "Filter tracks")
        self.search.SetHelpText("Type part of a title. Hidden marks are retained.")
        root.Add(self.search, 0, wx.EXPAND | wx.ALL, 5)
        self.native = wx.VERSION[:2] >= (4, 4)
        if self.native:
            tracks_label = wx.StaticText(self, label="&Tracks:")
            root.Add(tracks_label, 0, wx.ALL, 5)
            view = wx.ListCtrl(self, style=wx.LC_REPORT | wx.LC_SINGLE_SEL, name="Tracks")
            view.InsertColumn(0, "Track")
            view.InsertColumn(1, "Duration")
            self.native = bool(view.EnableCheckBoxes())
            if not self.native:
                view.Destroy()
                root.Detach(tracks_label)
                tracks_label.Destroy()
        if not self.native:
            root.Add(wx.StaticText(self, label="Tracks:"), 0, wx.ALL, 5)
            view = wx.ListBox(self, style=wx.LB_MULTIPLE, name="Tracks")
        self.tracks = view
        set_accessible_name(view, "Tracks")
        view.SetHelpText(
            "Arrow through tracks. Space checks or unchecks. Tab leaves the list."
            if self.native
            else "This version uses multiple selection instead of checkboxes. "
            "Arrow through tracks, "
            "toggle selection with Space, then Tab. Selected tracks count as checked."
        )
        view.SetMinSize(self.FromDIP((540, 230)))
        root.Add(view, 1, wx.EXPAND | wx.ALL, 5)

        tools = wx.BoxSizer(wx.HORIZONTAL)
        for label, opcode, help_text in (
            ("Chec&k All", "all", "Checks every track, including filtered-out tracks."),
            ("C&lear All", "clear", "Unchecks every track, including filtered-out tracks."),
            ("&Invert Checks", "invert", "Reverses all marks, including filtered-out tracks."),
        ):
            button = wx.Button(self, label=label)
            button.SetHelpText(help_text)
            button.Bind(wx.EVT_BUTTON, lambda _event, op=opcode: self._bulk(op))
            tools.Add(button, 0, wx.ALL, 3)
        root.Add(tools, 0, wx.ALL, 5)
        root.Add(wx.StaticText(self, label="Checked &summary:"), 0, wx.ALL, 5)
        self.summary = wx.TextCtrl(
            self, style=wx.TE_READONLY | wx.TE_MULTILINE, name="Checked summary"
        )
        set_accessible_name(self.summary, "Checked summary")
        self.summary.SetHelpText(
            "Review checked tracks and total known time. Includes hidden marks."
        )
        self.summary.SetMinSize(self.FromDIP((540, 110)))
        root.Add(self.summary, 1, wx.EXPAND | wx.ALL, 5)
        root.Add(wx.StaticText(self, label="&Action:"), 0, wx.ALL, 5)
        self.action = wx.Choice(self, choices=[label for _, label in _ACTIONS], name="Action")
        set_accessible_name(self.action, "Action")
        self.action.SetSelection(0)
        self.action.SetHelpText("Choose what to do with all checked tracks. No action until Apply.")
        root.Add(self.action, 0, wx.EXPAND | wx.ALL, 5)
        buttons = wx.StdDialogButtonSizer()
        self.apply = wx.Button(self, wx.ID_OK, label="Apply")
        self.apply.SetHelpText("Perform the chosen action for the checked tracks.")
        cancel = wx.Button(self, wx.ID_CANCEL)
        cancel.SetHelpText("Close without applying marks or changing the playlist.")
        buttons.AddButton(self.apply)
        buttons.AddButton(cancel)
        buttons.Realize()
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, 5)
        self.SetSizerAndFit(root)
        apply_modal_ids(
            self, affirmative_id=wx.ID_OK, affirmative_label="Apply", cancel_id=wx.ID_CANCEL
        )
        self.search.Bind(wx.EVT_TEXT, self._populate)
        if self.native:
            view.Bind(wx.EVT_LIST_ITEM_CHECKED, self._mark)
            view.Bind(wx.EVT_LIST_ITEM_UNCHECKED, self._mark)
        else:
            view.Bind(wx.EVT_LISTBOX, self._mark)
        self._populate()
        view.SetFocus()

    def _populate(self, _event=None) -> None:
        self.updating = True
        self.visible = self.marks.visible(self.search.GetValue())
        self.tracks.Freeze()
        try:
            if self.native:
                self.tracks.DeleteAllItems()
                for index, row in enumerate(self.visible):
                    self.tracks.InsertItem(index, f"{row + 1}. {self.marks.labels[row]}")
                    length = self.marks.lengths[row]
                    self.tracks.SetItem(index, 1, format_duration(length) if length else "Unknown")
                    self.tracks.CheckItem(index, row in self.marks.checked)
                self.tracks.SetColumnWidth(0, self.FromDIP(390))
                self.tracks.SetColumnWidth(1, self.FromDIP(120))
                if self.visible:
                    self.tracks.Focus(0)
                    self.tracks.Select(0)
            else:
                self.tracks.Set([f"{r + 1}. {self.marks.labels[r]}" for r in self.visible])
                for index, row in enumerate(self.visible):
                    if row in self.marks.checked:
                        self.tracks.SetSelection(index)
        finally:
            self.tracks.Thaw()
            self.updating = False
        self._summarize()

    def _mark(self, event) -> None:
        if self.updating:
            return
        if self.native:
            index = event.GetIndex()
            if 0 <= index < len(self.visible):
                self.marks.set_checked([self.visible[index]], self.tracks.IsItemChecked(index))
        else:
            selected = set(self.tracks.GetSelections())
            for index, row in enumerate(self.visible):
                self.marks.set_checked([row], index in selected)
        self._summarize()

    def _bulk(self, opcode: str) -> None:
        if opcode == "invert":
            self.marks.invert()
        else:
            self.marks.set_checked(range(len(self.marks.items)), opcode == "all")
        self._populate()

    def _summarize(self) -> None:
        count, length, unknown = self.marks.totals()
        lines = [f"{count} checked. Known duration: {format_duration(length)}. {unknown} unknown."]
        lines.extend(f"{r + 1}. {self.marks.labels[r]}" for r in self.marks.rows())
        self.summary.ChangeValue("\n".join(lines))
        self.apply.Enable(count > 0)

    def selected_action(self) -> str:
        return _ACTIONS[self.action.GetSelection()][0]
