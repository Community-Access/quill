"""Add a folder: whether to include the folders inside it (QUILL Scan, 2026-12-09).

Pasting or dropping a folder adds the pictures and PDFs in it as one batch
(:mod:`quill.io.scanning.folders`). When folders inside it hold pictures too,
Scan asks once -- Yes adds them, No only the folder itself, Cancel nothing --
with a Do not ask again check box that keeps the answer in Scanning options, where
both halves can be changed back.
"""

from __future__ import annotations

from dataclasses import replace

import wx

from quill.ui.dialog_contract import show_modal_dialog

TITLE = "Add a folder"
DO_NOT_ASK = "&Do not ask again"
#: Said after the batch when the answer was kept, so the person knows where it went.
KEPT = "Scan will not ask about subfolders again; to change that, choose Scan, Scanning options."


class Cancelled(Exception):
    """The person cancelled the question: add nothing."""


def question(name: str) -> str:
    return (
        f"{name} has folders inside it with files Scan can read too. Add those as well?\n\n"
        f"Yes adds the pictures in {name} and in every folder inside it. "
        f"No adds only the ones directly in {name}. Cancel adds nothing."
    )


def ask_subfolders(window, name: str, show=show_modal_dialog) -> tuple[bool, bool]:
    """(include them, keep the answer); raises :class:`Cancelled` on Cancel.

    ``wx.RichMessageDialog`` is the system message box with a check box, so
    there is no new window to learn. No is the default, and the box starts
    unchecked: the cautious answer is one key away, never the permanent one.
    """
    box = wx.RichMessageDialog(
        window, question(name), TITLE, wx.YES_NO | wx.CANCEL | wx.NO_DEFAULT | wx.ICON_QUESTION
    )
    box.ShowCheckBox(DO_NOT_ASK, False)
    try:
        answer = show(box, TITLE)
        keep = bool(box.IsCheckBoxChecked())
    finally:
        box.Destroy()
    if answer not in (wx.ID_YES, wx.ID_NO):
        raise Cancelled
    return answer == wx.ID_YES, keep


class FolderChoice:
    """The window side: answers ``expand_folders``' one question, at most once."""

    def __init__(self, window, ask=ask_subfolders):
        self.window, self.ask, self.kept = window, ask, False

    def __call__(self, folder) -> bool:
        options = self.window.options
        if not options.ask_about_subfolders:
            return options.include_subfolders
        include, keep = self.ask(self.window, folder.name or str(folder))
        if keep:
            self.window.options = replace(
                options, ask_about_subfolders=False, include_subfolders=include
            )
            path = getattr(self.window, "options_path", None)
            if path is not None:
                self.window.options.save(path)
            self.kept = True
        return include
