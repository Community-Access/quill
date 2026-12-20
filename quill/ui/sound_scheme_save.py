"""Save As for the sound scheme editor: ask for a name, confirm a replace.

Split out of ``sound_scheme_dialog.py`` (GATE-11) when C211 (#4695) added the
confirmation: a name the user has already saved a scheme under now asks
before replacing it, instead of silently overwriting the work in it.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import wx

from quill.core.sound_scheme import (
    SchemeDraft,
    SchemeError,
    find_user_scheme,
    save_scheme,
)
from quill.ui.dialog_contract import show_message_box

__all__ = ["ask_name_and_save"]


def ask_name_and_save(
    parent: wx.Window,
    draft: SchemeDraft,
    data_dir: Path,
    announce: Callable[[str], None],
) -> tuple[str, Path] | None:
    """Ask for a name and save *draft* under it. ``(name, folder)``, or None."""
    with wx.TextEntryDialog(parent, "Name for this scheme:", "Save Sound Scheme") as prompt:
        if prompt.ShowModal() != wx.ID_OK:
            return None
        name = prompt.GetValue().strip()
    if not name:
        announce("A scheme needs a name. Nothing was saved.")
        return None
    replace = find_user_scheme(data_dir, name) is not None
    if replace:
        answer = show_message_box(
            f"A scheme called {name} is already saved. Replace it with these sounds?",
            "Replace Scheme",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
            parent,
        )
        if answer != wx.YES:
            return None
    try:
        path = save_scheme(draft, name, data_dir, replace_existing=replace)
    except SchemeError as error:
        announce(str(error))
        show_message_box(str(error), "Could not save", wx.OK | wx.ICON_WARNING, parent)
        return None
    return name, path
