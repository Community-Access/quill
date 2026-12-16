"""Select exactly which fields to apply, using the family Tag Editor controls."""

from __future__ import annotations

from typing import Any

import wx

from quill.core.media.player_tags import TagSelection
from quill.core.speech.audio_tag_patch import FIELDS, checked_edits
from quill.core.speech.audio_tags import AudioTags, TagWriteError
from quill.ui.audio_studio.tag_editor import TagPagePanel
from quill.ui.dialog_contract import apply_modal_ids, set_accessible_name
from quill.ui.dpi import dip_size


class PlayerTagFields(TagPagePanel):
    def __init__(self, parent: Any, selection: TagSelection) -> None:
        wx.Panel.__init__(self, parent)
        self._fields = FIELDS
        self.controls: dict[str, Any] = {}
        self.totals: dict[str, Any] = {}
        self.apply_checks: dict[str, Any] = {}
        self.original = selection.common
        batch = len(selection.files) > 1
        grid = wx.FlexGridSizer(cols=3 if batch else 2, vgap=6, hgap=8)
        grid.AddGrowableCol(1, 1)
        for field in FIELDS:
            self._add_field(grid, field)
            if batch:
                label = field.label.replace("&", "").split(":")[0]
                choice = wx.CheckBox(self, label="Apply to all selected")
                set_accessible_name(choice, f"Apply {label} to all selected")
                purpose = (
                    f"Check to replace {label} on every selected file. "
                    "An empty field clears that tag. Leave unchecked to keep each original."
                )
                if field.key in selection.mixed:
                    purpose = "Values differ. " + purpose
                    self.controls[field.key].SetName(label + ", different values")
                choice.SetHelpText(purpose)
                grid.Add(choice, 0, wx.ALIGN_CENTER_VERTICAL)
                self.apply_checks[field.key] = choice
        self.SetSizer(grid)
        self.seed(selection.common)

    def changes(self) -> dict[str, str]:
        values = AudioTags()
        self.collect(values)
        edits = {}
        for field in FIELDS:
            key = field.key
            if self.apply_checks:
                if not self.apply_checks[key].GetValue():
                    continue
            elif self.original.get(key) == values.get(key):
                continue
            edits[key] = values.get(key)
        return checked_edits(edits)


class PlayerTagsDialog(wx.Dialog):
    def __init__(self, parent: Any, selection: TagSelection, host: Any) -> None:
        super().__init__(
            parent, title="Edit Player Tags", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self._host = host
        self.edits: dict[str, str] = {}
        root = wx.BoxSizer(wx.VERTICAL)
        files = list(selection.files)
        message = (
            files[0].name
            if len(files) == 1
            else (
                f"{len(files)} files. Check Apply to all selected beside each field to change. "
                "An empty checked field clears that tag."
            )
        )
        root.Add(wx.StaticText(self, label=message.replace("&", "&&")), 0, wx.EXPAND | wx.ALL, 10)
        scroll = wx.ScrolledWindow(self, style=wx.TAB_TRAVERSAL)
        scroll.SetScrollRate(0, 12)
        layout = wx.BoxSizer(wx.VERTICAL)
        self.fields = PlayerTagFields(scroll, selection)
        layout.Add(self.fields, 1, wx.EXPAND)
        scroll.SetSizer(layout)
        root.Add(scroll, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        save = wx.Button(self, wx.ID_OK, label="&Save")
        save.SetHelpText("Apply the selected tag changes. Only checked fields change in a batch.")
        cancel = wx.Button(self, wx.ID_CANCEL, label="Cancel")
        cancel.SetHelpText("Close without changing files.")
        buttons.AddStretchSpacer()
        buttons.Add(save, 0, wx.RIGHT, 8)
        buttons.Add(cancel)
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, 10)
        self.SetSizer(root)
        self.SetSize(dip_size(self, 690, 520))
        apply_modal_ids(self, affirmative_id=wx.ID_OK, escape_id=wx.ID_CANCEL)
        save.Bind(wx.EVT_BUTTON, self._save)
        self.fields.controls["title"].SetFocus()

    def _save(self, _event: Any) -> None:
        try:
            edits = self.fields.changes()
        except TagWriteError as error:
            self._host._announce(str(error))
            return
        if not edits:
            self._host._announce("No tags chosen. Choose a field or press Escape.")
            return
        if any(not value for value in edits.values()):
            names = ", ".join(
                field.label.replace("&", "").rstrip(":")
                for field in FIELDS
                if edits.get(field.key) == ""
            )
            if (
                self._host._show_message_box(
                    f"Clear {names} on the selected files?",
                    "Clear Tags",
                    wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                )
                != wx.YES
            ):
                return
        self.edits = edits
        self.EndModal(wx.ID_OK)
