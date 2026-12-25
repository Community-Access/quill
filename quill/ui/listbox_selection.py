"""One "current row" for a ``wx.ListBox``, whether it takes one row or several.

``GetSelection()`` on an extended or multiple-selection list is a wx assertion,
not an answer, and ``SetSelection()`` there adds a row rather than moving to
it. The shared list keyboard handler (``apply_listbox_activation``) asked the
first on every key press, so in Bookmarks -- an extended list -- each key
raised inside the handler (#3660). These two helpers are the single place that
knows the difference.
"""

from __future__ import annotations

from typing import Any

__all__ = ["current_row", "move_to_row", "takes_several"]


def takes_several(listbox: Any) -> bool:
    """True for a list created with ``LB_EXTENDED`` or ``LB_MULTIPLE``."""
    import wx

    get_style = getattr(listbox, "GetWindowStyleFlag", None)
    if not callable(get_style):
        return False
    try:
        return bool(int(get_style()) & (wx.LB_EXTENDED | wx.LB_MULTIPLE))
    except (TypeError, ValueError):  # a test double that answers with a mock
        return False


def current_row(listbox: Any) -> int:
    """The selected row, or the first of several; ``wx.NOT_FOUND`` when none."""
    import wx

    if not takes_several(listbox):
        return int(listbox.GetSelection())
    chosen = list(listbox.GetSelections())
    return min(chosen) if chosen else wx.NOT_FOUND


def move_to_row(listbox: Any, index: int) -> None:
    """Make *index* the one selected row (typing a name moves; it never extends)."""
    if takes_several(listbox):
        for selected in list(listbox.GetSelections()):
            listbox.Deselect(selected)
    listbox.SetSelection(index)
