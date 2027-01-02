"""Temporary, native checkbox-list chapter picker shared by Cast and Player."""

from __future__ import annotations

import wx

from quill.core.media.checked_chapters import Interval
from quill.core.speech.chapter_io import format_timestamp
from quill.ui.dialog_contract import apply_modal_ids, set_accessible_name
from quill.ui.dpi import dip, dip_size

NOTHING_CHECKED = "No chapters checked. Press Space on each one you want to play."


def supported() -> bool:
    return wx.VERSION[:2] >= (4, 4) and hasattr(wx.ListCtrl, "EnableCheckBoxes")


class CheckedChaptersDialog(wx.Dialog):
    """Choose any chapter; does not change playback until an action is picked."""

    def __init__(
        self, parent, rows: tuple[Interval, ...], *, playing: bool, active: bool, announce=None
    ):
        super().__init__(parent, title="Play Checked Chapters", size=dip_size(parent, 620, 490))
        from quill.ui.app_context_help import install

        install(self, wx)
        self.SetHelpText(
            "Choose chapters to play. Use arrows to move and Space to check or uncheck."
        )
        self.rows = rows
        self.finish_current = playing
        self._announce = announce
        root = wx.BoxSizer(wx.VERTICAL)
        explanation = wx.StaticText(
            self,
            label=(
                "Check the chapters to play. "
                "Finish Current Chapter skips earlier checked chapters. "
                "Start Checked Chapters Now plays from the first checked chapter."
                if playing
                else "Check the chapters to play, then choose Start Checked Chapters Now."
            ),
        )
        explanation.Wrap(dip(self, 550))
        root.Add(explanation, 0, wx.EXPAND | wx.ALL, 8)
        root.Add(wx.StaticText(self, label="&Chapters:"), 0, wx.EXPAND | wx.ALL, 8)
        self.list = wx.ListCtrl(self, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        set_accessible_name(self.list, "Chapters")
        self.list.SetHelpText("Arrow through chapters; Space toggles the focused chapter.")
        if not self.list.EnableCheckBoxes(True):
            self.Destroy()
            raise ValueError("Native checkable chapters are unavailable on this system.")
        self.list.InsertColumn(0, "Chapter")
        self.list.InsertColumn(1, "Start")
        self.list.InsertColumn(2, "End")
        for i, row in enumerate(rows):
            self.list.InsertItem(i, row.title)
            self.list.SetItem(i, 1, format_timestamp(row.start))
            self.list.SetItem(i, 2, format_timestamp(row.end))
        self.list.SetColumnWidth(0, dip(self.list, 330))
        self.list.SetColumnWidth(1, dip(self.list, 100))
        self.list.SetColumnWidth(2, dip(self.list, 100))
        self.list.Focus(0)
        self.list.Select(0)
        root.Add(self.list, 1, wx.EXPAND | wx.ALL, 8)
        root.Add(wx.StaticText(self, label="Checked chapter count:"), 0, wx.EXPAND | wx.ALL, 8)
        self.summary = wx.TextCtrl(self, style=wx.TE_READONLY)
        set_accessible_name(self.summary, "Checked chapter count")
        self.summary.SetHelpText("Number of checked chapters, updated when checks change.")
        root.Add(self.summary, 0, wx.EXPAND | wx.ALL, 8)
        bulk = wx.BoxSizer(wx.HORIZONTAL)
        for label, mode in (
            ("Check &All", "all"),
            ("C&lear All", "none"),
            ("&Invert Checks", "invert"),
        ):
            button = wx.Button(self, label=label)
            button.SetHelpText("Change checks without moving or playing any chapter.")
            button.Bind(wx.EVT_BUTTON, lambda _e, m=mode: self._bulk(m))
            bulk.Add(button, 0, wx.RIGHT, 6)
        root.Add(bulk, 0, wx.ALL, 8)
        actions = wx.BoxSizer(wx.HORIZONTAL)
        self.finish = wx.Button(self, label="&Finish Current Chapter")
        self.finish.SetHelpText(
            "Finish the chapter currently playing, then play only later checked chapters."
        )
        self.finish.Bind(wx.EVT_BUTTON, lambda _e: self._accept(True))
        self.finish.Show(playing)
        actions.Add(self.finish, 0, wx.RIGHT, 6)
        self.start = wx.Button(self, label="&Start Checked Chapters Now")
        self.start.SetHelpText(
            "Immediately start the first checked chapter, including earlier chapters."
        )
        self.start.Bind(wx.EVT_BUTTON, lambda _e: self._accept(False))
        actions.Add(self.start, 0, wx.RIGHT, 6)
        cancel = wx.Button(self, wx.ID_CANCEL)
        cancel.SetHelpText("Close this window without changing playback or its existing plan.")
        actions.Add(cancel)
        if active:
            end_plan = wx.Button(self, label="&End Checked Playback")
            end_plan.SetHelpText("End the listening plan and continue normal playback.")
            end_plan.Bind(wx.EVT_BUTTON, lambda _event: self.EndModal(wx.ID_NO))
            actions.Add(end_plan, 0, wx.LEFT, 6)
        root.Add(actions, 0, wx.ALL, 8)
        self.SetSizer(root)
        default = self.finish if playing else self.start
        default.SetDefault()
        apply_modal_ids(self, affirmative_id=default.GetId(), cancel_id=wx.ID_CANCEL)
        self.SetMinSize(root.GetMinSize())
        self.SetSize(wx.Size(max(dip(self, 620), root.GetMinSize().GetWidth()), dip(self, 490)))
        self.list.Bind(wx.EVT_LIST_ITEM_CHECKED, self._changed)
        self.list.Bind(wx.EVT_LIST_ITEM_UNCHECKED, self._changed)
        self.list.Bind(wx.EVT_KEY_DOWN, self._key)

        self._refresh()
        self.list.SetFocus()

    def checked(self) -> set[int]:
        return {i for i in range(len(self.rows)) if self.list.IsItemChecked(i)}

    def _key(self, event):
        if event.GetKeyCode() == wx.WXK_SPACE:
            i = self.list.GetFocusedItem()
            if i >= 0:
                self.list.CheckItem(i, not self.list.IsItemChecked(i))
                self._refresh()
            return
        event.Skip()

    def _changed(self, event):
        self._refresh()
        event.Skip()

    def _refresh(self):
        count = len(self.checked())
        self.summary.ChangeValue(f"{count} of {len(self.rows)} chapters checked")

    def _bulk(self, mode):
        for i in range(len(self.rows)):
            self.list.CheckItem(
                i, mode == "all" or (mode == "invert" and not self.list.IsItemChecked(i))
            )
        self._refresh()

    def _accept(self, finish):
        if not self.checked():
            # The list opens with nothing checked, so say what is missing.
            if self._announce is not None:
                self._announce(NOTHING_CHECKED)
            self.list.SetFocus()
            return
        self.finish_current = finish
        self.EndModal(wx.ID_OK)


def choose(parent, rows, *, playing, active=False, configure=None, announce=None):
    with CheckedChaptersDialog(
        parent, rows, playing=playing, active=active, announce=announce
    ) as dialog:
        if configure is not None:
            configure(dialog)
        result = dialog.ShowModal()  # dialog_button_contract: exempt
        if result == wx.ID_NO:
            return "cancel-plan"
        if result == wx.ID_OK:
            return dialog.checked(), dialog.finish_current
    return None
