"""Accessible named pinned playback slot manager."""

from __future__ import annotations

from typing import Any

import wx

from quill.core.paths import app_data_dir
from quill.core.pinned_playback import PinnedSlot, load_pinned_slots, save_pinned_slots
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button, show_modal_dialog


class PinnedPlaybackDialog(wx.Dialog):
    def __init__(self, parent: Any, *, announce: Any) -> None:
        super().__init__(parent, title="Pinned Listening")
        self._announce = announce
        panel = wx.Panel(self)
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(panel, label="Pinned &slots"), 0, wx.LEFT | wx.TOP, 8)
        self._slots = wx.ListBox(panel)
        self._slots.SetHelpText("Named items that can be started from a pinned-slot command.")
        root.Add(self._slots, 1, wx.EXPAND | wx.ALL, 8)
        row = wx.BoxSizer(wx.HORIZONTAL)
        self._add = wx.Button(panel, label="&Add")
        self._remove = wx.Button(panel, label="&Remove")
        close = wx.Button(panel, wx.ID_CANCEL, "Close")
        self._add.SetHelpText("Add a named pinned listening target.")
        self._remove.SetHelpText("Remove the selected pinned listening target.")
        close.SetHelpText("Close Pinned Listening.")
        row.Add(self._add, 0, wx.RIGHT, 6)
        row.Add(self._remove, 0, wx.RIGHT, 6)
        row.AddStretchSpacer()
        row.Add(close)
        root.Add(row, 0, wx.EXPAND | wx.ALL, 8)
        panel.SetSizer(root)
        bind_close_button(self, close, modeless=False)
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(panel, 1, wx.EXPAND)
        self.SetSizerAndFit(outer)
        apply_modal_ids(self, cancel_id=wx.ID_CANCEL, cancel_label="Close")
        self.SetEscapeId(wx.ID_CANCEL)
        self._add.Bind(wx.EVT_BUTTON, lambda _e: self._on_add())
        self._remove.Bind(wx.EVT_BUTTON, lambda _e: self._on_remove())
        self._loaded = list(load_pinned_slots(app_data_dir()))
        self._refresh()

    def _refresh(self) -> None:
        self._slots.Set([
            f"{slot.name} -- {slot.target_type}: {slot.target_id}" for slot in self._loaded
        ])

    def _on_add(self) -> None:
        name = wx.GetTextFromUser("Pinned slot name:", "Add Pinned Slot", parent=self)
        target = wx.GetTextFromUser(
            "Target type and identity (for example radio:Morning station):",
            "Add Pinned Slot",
            parent=self,
        )
        if not name or not target:
            return
        target_type, separator, target_id = target.partition(":")
        if not separator or not target_type or not target_id:
            self._announce("Use a target such as radio:Morning station.")
            return
        self._loaded.append(PinnedSlot(name.strip(), target_type.strip(), target_id.strip()))
        if not save_pinned_slots(app_data_dir(), tuple(self._loaded)):
            self._loaded.pop()
            self._announce("Could not save the pinned slot.")
            return
        self._refresh()
        self._announce(f"Added pinned slot {name.strip()}.")

    def _on_remove(self) -> None:
        index = self._slots.GetSelection()
        if index < 0:
            self._announce("Select a pinned slot to remove.")
            return
        slot = self._loaded.pop(index)
        if not save_pinned_slots(app_data_dir(), tuple(self._loaded)):
            self._loaded.insert(index, slot)
            self._announce("Could not remove the pinned slot.")
            return
        self._refresh()
        self._announce(f"Removed pinned slot {slot.name}.")


def open_pinned_playback(parent: Any, *, announce: Any) -> None:
    dialog = PinnedPlaybackDialog(parent, announce=announce)
    try:
        show_modal_dialog(dialog, "Pinned Listening", announce=announce)
    finally:
        dialog.Destroy()
