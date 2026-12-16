"""List, name and remove ranges from one local recording."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import wx

from quill.core.media.clips import Clip
from quill.core.media.player_chapters import time_words
from quill.core.media.player_clips import PlayerClips
from quill.ui.dialog_contract import apply_listbox_activation, apply_modal_ids, set_accessible_name
from quill.ui.dpi import dip_size


class PlayerClipsDialog(wx.Dialog):
    def __init__(self, host: Any, path: Path, shelf: PlayerClips, rows: list[Clip]) -> None:
        super().__init__(
            host.frame, title="Clips", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self._host = host
        self._source = path
        self._shelf = shelf
        self._rows = rows
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(
            wx.StaticText(
                self, label="Rename or delete a clip in this list. Saved audio files stay on disk."
            ),
            0,
            wx.ALL,
            8,
        )
        root.Add(wx.StaticText(self, label="&Clips for this file:"), 0, wx.LEFT | wx.RIGHT, 8)
        self._list = wx.ListBox(self, name="Clips for this file")
        set_accessible_name(self._list, "Clips for this file")
        self._list.SetHelpText(
            "Enter plays the range and returns to your place. F2 changes the name here. "
            "Delete removes the marks after confirmation. Your audio files stay on disk."
        )
        self._list.SetMinSize(dip_size(self, 490, 220))
        self._list.Bind(wx.EVT_KEY_DOWN, self._key)
        apply_listbox_activation(self._list, self._accept)
        root.Add(self._list, 1, wx.EXPAND | wx.ALL, 8)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        rename = wx.Button(self, label="&Rename...")
        rename.SetHelpText("Change the selected clip name in this list. F2.")
        rename.Bind(wx.EVT_BUTTON, lambda _e: self._change(remove=False))
        remove = wx.Button(self, label="&Delete...")
        remove.SetHelpText("Remove this clip from the list after confirmation. Delete.")
        remove.Bind(wx.EVT_BUTTON, lambda _e: self._change(remove=True))
        buttons.Add(rename, 0, wx.RIGHT, 8)
        buttons.Add(remove)
        root.Add(buttons, 0, wx.LEFT | wx.RIGHT, 8)
        root.Add(self.CreateSeparatedButtonSizer(wx.OK | wx.CANCEL), 0, wx.EXPAND | wx.ALL, 8)
        self.SetSizerAndFit(root)
        apply_modal_ids(
            self, affirmative_id=wx.ID_OK, affirmative_label="Play", cancel_id=wx.ID_CANCEL
        )
        self.Bind(wx.EVT_BUTTON, self._accept, id=wx.ID_OK)
        self._refresh(0)

    def _refresh(self, index: int) -> None:
        self._list.Set([
            f"{c.title}, {time_words(c.start_ms)}, {time_words(c.length_ms)} long"
            for c in self._rows
        ])
        if self._rows:
            self._list.SetSelection(min(index, len(self._rows) - 1))
        self._list.SetFocus()

    def selected(self) -> Clip | None:
        index = self._list.GetSelection()
        return self._rows[index] if 0 <= index < len(self._rows) else None

    def _key(self, event: Any) -> None:
        if not event.GetModifiers() and event.GetKeyCode() in (wx.WXK_F2, wx.WXK_DELETE):
            self._change(remove=event.GetKeyCode() == wx.WXK_DELETE)
        else:
            event.Skip()

    def _accept(self, _event: Any) -> None:
        if self.selected():
            self.EndModal(wx.ID_OK)

    def _change(self, *, remove: bool) -> None:
        clip = self.selected()
        if not clip:
            return
        title = None
        if remove:
            if (
                self._host._show_message_box(
                    f"Delete {clip.title} from this list? The audio files will stay on disk.",
                    "Delete Clip",
                    wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                )
                != wx.YES
            ):
                return
        else:
            title = self._host._prompt_text("Rename Clip", "Clip &name:", clip.title)
            if title is None:
                return
        index = self._list.GetSelection()
        try:
            self._shelf.revise(clip, title)
            self._rows = self._shelf.for_file(self._source)
        except (OSError, ValueError) as error:
            self._host._announce(str(error))
            return
        if not self._rows:
            self.EndModal(wx.ID_CANCEL)
            self._host._announce("Clip removed. This list is empty.")
            return
        self._refresh(index)
        self._host._announce("Clip removed." if remove else f"Clip renamed {title}.")
