"""Go through many unfollows at once, before any of them happens here.

Opened after Sync Now when the last pass left some waiting
(:mod:`quill.core.sync.subscriptions_review`). One real check box per podcast
(A11Y-SR-1), all unchecked: doing nothing keeps everything.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.core.paths import app_data_dir
from quill.core.sync.subscriptions_review import (
    HeldUnfollow,
    answer_unfollows,
    held_unfollows,
)

__all__ = ["TITLE", "review_unfollows"]

TITLE = "Podcasts Unfollowed on Another Device"
_HELP = (
    "Checked podcasts stop being followed here. Unchecked ones stay. Space checks or "
    "unchecks. Episodes you downloaded and your listening history are kept either way."
)


def review_unfollows(
    parent: Any,
    *,
    announce: Callable[[str], None],
    show_modal: Callable[[Any, str], int] | None = None,
) -> bool:
    """Ask about the waiting unfollows. True when another sync should act on the answer."""
    held = held_unfollows(app_data_dir())
    if not held:
        return False
    chosen = _ask(parent, held, show_modal)
    if chosen is None:
        announce("Nothing was unfollowed. Sync Now will ask again.")
        return False
    try:
        answer_unfollows(app_data_dir(), held, chosen)
    except OSError:
        announce("Your answer could not be saved, so nothing was unfollowed.")
        return False
    if chosen:
        return True
    announce("All of them are still followed here.")
    return False


def _ask(
    parent: Any, held: list[HeldUnfollow], show_modal: Callable[[Any, str], int] | None
) -> set[str] | None:
    import wx

    from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
    from quill.ui.dpi import dip_size
    from quill.ui.workbench_check_group import CheckGroup

    dialog = wx.Dialog(parent, title=TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
    try:
        dialog.SetHelpText(_HELP)
        root = wx.BoxSizer(wx.VERTICAL)
        note = wx.StaticText(
            dialog,
            label=(
                f"{len(held)} podcasts you follow here were unfollowed on another device. "
                "Check the ones to stop following here too."
            ),
        )
        note.Wrap(dialog.FromDIP(460))
        root.Add(note, 0, wx.ALL, 10)
        scroller = wx.ScrolledWindow(dialog, style=wx.VSCROLL | wx.TAB_TRAVERSAL)
        scroller.SetScrollRate(0, 20)
        scroller.SetMinSize(dip_size(dialog, 480, 280))
        group = CheckGroup(scroller, "Stop following", [], help_text=_HELP)
        rows: dict[str, str] = {}
        for item in held:
            name = f"{item.title}, unfollowed on {item.device}"
            while name in rows:
                name += " (another)"
            rows[name] = item.record_id
            group.add(name, on=False)
        inner = wx.BoxSizer(wx.VERTICAL)
        inner.Add(group.panel, 1, wx.EXPAND | wx.ALL, 4)
        scroller.SetSizer(inner)
        scroller.FitInside()
        root.Add(scroller, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)
        buttons = wx.StdDialogButtonSizer()
        ok = wx.Button(dialog, wx.ID_OK, "Unfollow Checked, Keep the Rest")
        ok.SetHelpText("Stop following the checked podcasts here, and keep the others.")
        cancel = wx.Button(dialog, wx.ID_CANCEL, "Decide Later")
        cancel.SetHelpText("Change nothing now. The next Sync Now asks again.")
        buttons.AddButton(ok)
        buttons.AddButton(cancel)
        buttons.Realize()
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, 10)
        dialog.SetSizerAndFit(root)
        apply_modal_ids(dialog, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        next(iter(group.boxes.values())).SetFocus()
        if (show_modal or show_modal_dialog)(dialog, TITLE) != wx.ID_OK:
            return None
        return {rows[name] for name, box in group.boxes.items() if box.GetValue()}
    finally:
        dialog.Destroy()
