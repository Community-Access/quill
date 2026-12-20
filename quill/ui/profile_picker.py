"""Accessible profile picker dialog (issue #138).

A single, native dialog to switch feature profiles quickly (bound to
Alt+Shift+P). Lists built-in and custom profiles with a description pane, and
folds in the two startup conveniences:

* a checkbox to be asked for a profile every time Quill starts, and
* when a file is open, a checkbox to always use the chosen profile for that
  file's extension.

The dialog only collects choices; the caller applies them. That keeps the
profile-switching side effects in ``MainFrame`` and this surface thin.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.dpi import dip_size

# One row in the picker: (kind, profile_id, name, description).
ProfileEntry = tuple[str, str, str, str]


def _item_description_accessible(wx: Any, listbox: Any, describe: Callable[[int], str]) -> Any:
    """An accessible for *listbox* that gives each row its profile description.

    The screen reader already speaks the row's name as you arrow, so the app
    announces nothing (GATE-13). Instead each row answers ``accDescription``
    with its profile's description, which the reader adds after the name --
    one utterance per move, from the reader itself, never doubled. Name, role,
    state and focus all fall through to the native list box
    (``ACC_NOT_IMPLEMENTED``). Returns None where wx has no accessibility or
    off Windows; the description box below the list still shows it.
    """
    accessible = getattr(wx, "Accessible", None)
    if accessible is None or sys.platform != "win32":
        return None

    class _ProfileListAccessible(accessible):  # type: ignore[misc, valid-type]
        def GetDescription(self, child_id: int) -> tuple[int, str]:  # noqa: N802 - wx API
            if child_id <= 0:
                return (wx.ACC_NOT_IMPLEMENTED, "")
            text = describe(child_id - 1)
            return (wx.ACC_OK, text) if text else (wx.ACC_NOT_IMPLEMENTED, "")

    try:
        return _ProfileListAccessible(listbox)
    except Exception:  # noqa: BLE001 - a description is never worth a broken dialog
        return None


@dataclass(slots=True)
class ProfilePickerResult:
    profile_kind: str
    profile_id: str
    profile_name: str
    prompt_on_startup: bool
    map_extension: bool


class ProfilePickerDialog:
    def __init__(
        self,
        parent: object,
        wx: object,
        *,
        entries: list[ProfileEntry],
        active_profile_id: str,
        current_extension: str = "",
        prompt_on_startup: bool = False,
    ) -> None:
        self._wx = wx
        self._entries = entries
        self._current_extension = current_extension
        self.result: ProfilePickerResult | None = None

        self.dialog = wx.Dialog(
            parent,
            title="Choose a Profile",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.dialog.SetSize(dip_size(self.dialog, 640, 600))
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(
            wx.StaticText(self.dialog, label="Profile"),
            0,
            wx.LEFT | wx.RIGHT | wx.TOP,
            10,
        )
        self.listbox = wx.ListBox(self.dialog, choices=[str(name) for _k, _i, name, _d in entries])
        self.listbox.SetName("Profile — arrow up and down to read about each one")
        active_index = next(
            (index for index, entry in enumerate(entries) if entry[1] == active_profile_id),
            0,
        )
        if entries:
            self.listbox.SetSelection(active_index)
        root.Add(self.listbox, 0, wx.EXPAND | wx.ALL, 10)
        # Each row carries its own description for the reader (#4705 row 19).
        # SetAccessible keeps no Python reference, so the dialog holds it.
        self._list_accessible = _item_description_accessible(wx, self.listbox, self.description_for)
        if self._list_accessible is not None:
            self.listbox.SetAccessible(self._list_accessible)

        root.Add(wx.StaticText(self.dialog, label="About this profile:"), 0, wx.LEFT | wx.RIGHT, 10)
        self.description = wx.TextCtrl(
            self.dialog,
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP | wx.BORDER_SIMPLE,
            size=dip_size(self.dialog, -1, 220),
        )
        self.description.SetName("Profile description")
        root.Add(self.description, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        self.startup_check = wx.CheckBox(
            self.dialog, label="Ask me for a profile each time Quill starts"
        )
        self.startup_check.SetValue(prompt_on_startup)
        root.Add(self.startup_check, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        self.extension_check = None
        if current_extension:
            self.extension_check = wx.CheckBox(
                self.dialog,
                label=f"Always use the selected profile for {current_extension} files",
            )
            root.Add(self.extension_check, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        buttons.AddStretchSpacer(1)
        buttons.Add(wx.Button(self.dialog, wx.ID_OK, label="Switch"), 0, wx.RIGHT, 8)
        buttons.Add(wx.Button(self.dialog, wx.ID_CANCEL, label="Cancel"), 0)
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, 10)
        self.dialog.SetSizer(root)

        self.listbox.Bind(wx.EVT_LISTBOX, lambda _e: self._refresh_description())
        self._refresh_description()

    def description_for(self, index: int) -> str:
        """The description of row *index*, or "" when there is none."""
        if 0 <= index < len(self._entries):
            return " ".join(str(self._entries[index][3]).split())
        return ""

    def _refresh_description(self) -> None:
        index = self.listbox.GetSelection()
        if index == self._wx.NOT_FOUND or index < 0 or index >= len(self._entries):
            self.description.SetValue("")
            return
        self.description.SetValue(str(self._entries[index][3]))
        self.description.SetInsertionPoint(0)

    def show(self) -> ProfilePickerResult | None:
        wx = self._wx
        self.dialog.CentreOnParent()
        apply_modal_ids(self.dialog, affirmative_id=wx.ID_OK, escape_id=wx.ID_CANCEL)
        try:
            if show_modal_dialog(self.dialog, "Choose a Profile") != wx.ID_OK:
                return None
            index = self.listbox.GetSelection()
            if index == wx.NOT_FOUND or index < 0 or index >= len(self._entries):
                return None
            kind, profile_id, name, _description = self._entries[index]
            self.result = ProfilePickerResult(
                profile_kind=kind,
                profile_id=profile_id,
                profile_name=name,
                prompt_on_startup=bool(self.startup_check.GetValue()),
                map_extension=bool(self.extension_check and self.extension_check.GetValue()),
            )
            return self.result
        finally:
            self.dialog.Destroy()
