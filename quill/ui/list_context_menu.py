"""A list's context menu: the Applications key, Shift+F10 or a right click.

Quill Inkwell's lists (2026-12-28) -- the main window's abbreviations, Manage
Abbreviations, Quick Insert and Preferences' Excluded Applications -- each open
a menu of what can be done to the focused row. The rules, kept in one place so
every list follows them:

* **The default action first.** The row Enter does is the first row, so the
  first Down arrow lands on it.
* **Every row shows its key**, as the menu bar does, so the menu teaches the
  key rather than replacing it.
* **Dimmed when it cannot act.** A row that needs a selection is disabled
  without one; the reader says "unavailable", and the key itself, pressed
  anyway, says why in a few words.
* **Focus comes back to the same row.** The menu is read with
  ``GetPopupMenuSelectionFromUser``, so the chosen action runs after the menu
  has closed and the list has its focus back -- a dialog it opens returns
  there too.

Nothing is announced on opening: the reader says the menu and its first row.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

__all__ = ["ContextRow", "bind_list_context_menu", "build_menu", "show_context_menu"]

#: Popup ids start here: a transient menu needs no ids from the frame's pool.
_FIRST_ID = 0x7A00


@dataclass(slots=True)
class ContextRow:
    """One row: its label (with its ``&`` letter), the key shown beside it, what
    it does, whether it can act now, and whether a separator goes before it."""

    label: str
    key: str
    run: Callable[[], Any]
    enabled: bool = True
    separator_before: bool = False


def build_menu(wx: Any, rows: list[ContextRow]) -> tuple[Any, dict[int, Callable[[], Any]]]:
    """The menu for *rows*, and ``{id: action}`` for the enabled ones."""
    menu = wx.Menu()
    actions: dict[int, Callable[[], Any]] = {}
    for index, row in enumerate(rows):
        if row.separator_before and menu.GetMenuItemCount():
            menu.AppendSeparator()
        item_id = _FIRST_ID + index
        menu.Append(item_id, f"{row.label}\t{row.key}" if row.key else row.label)
        menu.Enable(item_id, row.enabled)
        if row.enabled:
            actions[item_id] = row.run
    return menu, actions


def _position(wx: Any, control: Any, event: Any) -> Any:
    """Where to open: at the pointer for a click, beside the row for a key."""
    position = event.GetPosition() if event is not None else wx.DefaultPosition
    if position != wx.DefaultPosition:
        return control.ScreenToClient(position)
    get_rect = getattr(control, "GetItemRect", None)
    index = -1
    if hasattr(control, "GetFirstSelected"):
        index = control.GetFirstSelected()
    if callable(get_rect) and index >= 0:
        try:
            rect = get_rect(index)
            return wx.Point(rect.x + 16, rect.y + rect.height)
        except Exception:  # noqa: BLE001 - an unknown rect opens at the corner
            pass
    return wx.Point(16, 16)


def show_context_menu(control: Any, rows: list[ContextRow], event: Any = None) -> bool:
    """Open the menu on *control*; run the chosen row after it closes.

    True when a row ran. Focus is put back on *control* first, so the row's
    action (and any dialog it opens) starts from the same list item.
    """
    import wx

    if not rows:
        return False
    menu, actions = build_menu(wx, rows)
    try:
        chosen = control.GetPopupMenuSelectionFromUser(menu, _position(wx, control, event))
    finally:
        menu.Destroy()
    if hasattr(control, "SetFocus"):
        control.SetFocus()
    action = actions.get(int(chosen))
    if action is None:
        return False
    action()
    return True


def bind_list_context_menu(control: Any, rows: Callable[[], list[ContextRow]]) -> None:
    """Open *rows()* -- read at the moment of opening -- on the context-menu
    key, Shift+F10 and a right click."""
    import wx

    control.Bind(wx.EVT_CONTEXT_MENU, lambda event: show_context_menu(control, rows(), event))
