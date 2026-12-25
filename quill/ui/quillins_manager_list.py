"""Re-read the Quillins Manager's list after an action (#4706 row 8).

QUILL's Quillins Manager held the list of installed Quillins it read when it
opened. Enable and Disable re-drew the details from those stale objects, so the
row went on saying "(disabled)" for a Quillin that was now on; Reload and
Remove did not touch the list at all, so a removed Quillin stayed in it and its
buttons went on acting on a folder that was gone.

:func:`reread_installed` asks the host again, rebuilds the rows, and puts the
selection somewhere sensible: on the same Quillin when it is still there
(wherever it now sorts), otherwise on the row that took its place, otherwise on
the last row. When the list is empty nothing is selected. If the action left
focus on a button that has just been disabled -- the last Quillin removed --
focus goes to the list, not to nowhere.

The apps' manager (:mod:`quill.ui.app_quillins`) does the same thing inline
(#3573); this is the editor's half, kept out of ``main_frame_quillins.py``,
which is at its line budget.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

__all__ = ["EMPTY_ROW", "reread_installed"]

EMPTY_ROW = "(no Quillins installed)"


def reread_installed(
    host: Any,
    chooser: Any,
    installed: list[Any],
    keep_id: str | None,
    redraw: Callable[[], None],
) -> None:
    """Refill *installed* and *chooser* from the host, keeping the selection.

    *installed* is updated in place: the dialog's handlers close over it.
    *redraw* re-reads the details and the buttons for the new selection.
    """
    wx = host._wx
    fallback = chooser.GetSelection()
    installed[:] = list(host._installed_quillins())
    chooser.Set([host._quillin_list_label(item) for item in installed] or [EMPTY_ROW])
    if installed:
        ids = [item.id for item in installed]
        index = ids.index(keep_id) if keep_id in ids else fallback
        chooser.SetSelection(max(0, min(index, len(installed) - 1)))
    redraw()
    focused = wx.Window.FindFocus()
    if focused is None or not focused.IsEnabled():
        chooser.SetFocus()
