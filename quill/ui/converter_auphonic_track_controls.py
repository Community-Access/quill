"""Accessible value controls shared by the two Auphonic track-setting dialogs."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import wx

from quill.core.publish.auphonic_plan import ACCEPTED_EXTENSIONS
from quill.core.publish.auphonic_track_edit import NOT_CHOSEN
from quill.ui.accessible_names import set_accessible_name


def _label(parent: wx.Window, root: wx.BoxSizer, label: str) -> None:
    """The label goes in first, so it comes before its control in tab order."""
    root.Add(wx.StaticText(parent, label=label), 0, wx.LEFT | wx.TOP, 8)


def _place(root: wx.BoxSizer, control: wx.Window) -> None:
    root.Add(control, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)


def _choice(
    parent: wx.Window,
    root: wx.BoxSizer,
    label: str,
    name: str,
    table: Sequence[tuple[object, str]],
    value: object,
    help_text: str,
) -> wx.Choice:
    """A labelled choice whose first entry is "not chosen"; ``.keys`` holds the values."""
    _label(parent, root, label)
    control = wx.Choice(parent, choices=[NOT_CHOSEN] + [words for _key, words in table])
    keys: list[object] = [None] + [key for key, _words in table]
    if value is not None and value not in keys:
        # An imported preset may contain a value unavailable to set here. Display
        # it faithfully and keep it until the user explicitly chooses a replacement.
        control.Append(f"Keep existing value ({value})")
        keys.append(value)
    control.SetSelection(keys.index(value) if value in keys else 0)
    control.keys = keys  # type: ignore[attr-defined]
    control.start = control.GetSelection()  # type: ignore[attr-defined]
    set_accessible_name(control, name)
    control.SetHelpText(help_text)
    _place(root, control)
    return control


def _value(control: wx.Choice) -> object:
    keys = control.keys  # type: ignore[attr-defined]
    return keys[max(0, control.GetSelection())]


def _changed(control: wx.Choice) -> bool:
    return bool(control.GetSelection() != control.start)  # type: ignore[attr-defined]


def _ok_cancel(dialog: wx.Dialog, root: wx.BoxSizer, ok_help: str) -> None:
    root.Add(dialog.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL), 0, wx.ALL | wx.EXPAND, 8)
    for button_id, text in (
        (wx.ID_OK, ok_help),
        (wx.ID_CANCEL, "Closes without changing anything."),
    ):
        button = dialog.FindWindow(button_id)
        if button is not None:
            button.SetHelpText(text)


def pick_track_files(parent: wx.Window) -> list[Path]:
    """Sound files chosen in the system's file picker, or ``[]``."""
    patterns = ";".join(f"*{extension}" for extension in sorted(ACCEPTED_EXTENSIONS))
    with wx.FileDialog(
        parent,
        "Add tracks",
        wildcard=f"Sound files ({patterns})|{patterns}",
        style=wx.FD_OPEN | wx.FD_MULTIPLE | wx.FD_FILE_MUST_EXIST,
    ) as picker:
        if picker.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
            return []
        return [Path(path) for path in picker.GetPaths()]
