"""Preferences > Data folder..., in QUILL Lite: the family's shared Data Folder window.

The same window QUILL, Quill Radio, QUILL Cast and QUILL Player open from their
Preferences (:mod:`quill.ui.data_folder_dialog`), for keeping two computers in
step through a OneDrive or Dropbox folder; the move is applied at the next
launch by :func:`quill.core.data_location.apply_pending_at_launch`, which QUILL
Lite's ``main()`` already runs.

What it moves is the family's folder, which QUILL Lite reaches for what it
shares with QUILL (the dictionary, abbreviations and sound schemes). QUILL
Lite's own settings stay in its own folder on this computer (``lite/paths.py``
says why), and the button's help says so, pointing at File > Back Up Family
Settings for carrying them. Not offered in a portable copy, which never touches
the family's folder on the computer it is plugged into.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.core.lite.paths import is_portable
from quill.ui.dialog_contract import show_modal_dialog

__all__ = ["add_data_folder_button"]


class _Host:
    """What the shared window asks of an app: a parent, an announcer, a modal path.

    The parent is Preferences, which is modal; Restart Now therefore closes
    Preferences as OK (keeping what was changed there) and then the window.
    """

    def __init__(self, preferences: Any, window: Any) -> None:
        self.frame = preferences
        self._window = window
        self._announce = getattr(window, "_announce", lambda _message: None)

    def _show_modal_dialog(self, dialog: Any, label: str) -> int:
        return int(show_modal_dialog(dialog, label))

    def _close_for_restart(self) -> None:
        if self.frame.IsModal():
            self.frame.EndModal(wx.ID_OK)
        wx.CallAfter(self._window.Close)


def open_data_folder(preferences: Any, window: Any) -> None:
    """Open the family's Data Folder window over QUILL Lite's Preferences."""
    from quill.ui.data_folder_dialog import open_data_folder_dialog

    open_data_folder_dialog(_Host(preferences, window), app_title="QUILL Lite")


def add_data_folder_button(dialog: wx.Dialog, root: wx.Sizer, window: Any, *, pad: int) -> Any:
    """Append the Data folder... button to Preferences; None in a portable copy."""
    if is_portable():
        return None
    # No access key: no letter is free in this window (GATE-14), and Tab reaches it.
    button = wx.Button(dialog, label="Data folder...")
    button.SetHelpText(
        "Choose where the QUILL family keeps the data it shares, such as a OneDrive "
        "or Dropbox folder, so two computers stay in step. QUILL Lite uses that "
        "folder for what it shares with QUILL: the dictionary, abbreviations and "
        "sound schemes. Its own settings stay on this computer; to carry them, use "
        "File, Back Up Family Settings."
    )
    button.Bind(wx.EVT_BUTTON, lambda _event: open_data_folder(dialog, window))
    root.Add(button, 0, wx.LEFT | wx.RIGHT | wx.TOP, pad)
    return button
