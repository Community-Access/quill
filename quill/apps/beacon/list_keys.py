"""Keyboard routes for Beacon's lists: Enter, Delete and the context menu.

Three things a list in Beacon promised and did not do, kept here so the main
window and the dialogs module stay within their size budgets:

* :func:`bind_list_keys` makes Enter (and Delete, or F2, where a list says so)
  act on a ``wx.ListBox`` in a dialog. A ``wx.ListBox`` has no item-activated
  event, and in a ``wx.Dialog`` Enter can be taken by default-button handling
  before the list's own key event, so the dialog's char hook acts when the list
  has focus -- the pattern ``quill/ui/weather/add_location_dialog.py`` proved.
* The sidebar (Destinations): arrowing only changes what the bookmark list
  shows; Enter (or double-click) opens the row -- the bookmarks it holds, or a
  trail's step-through window. Arrowing onto a trail used to open that modal
  window at once.
* Row menus for the bookmark list and the sidebar, on the Applications key,
  Shift+F10 and right-click, led by Open (what Enter does) with each command's
  real key in its label.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

_ENTER = (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER)
_DELETE = (wx.WXK_DELETE, wx.WXK_NUMPAD_DELETE)


def focused() -> Any:
    """The window with keyboard focus (one seam, so tests can say where focus is)."""
    return wx.Window.FindFocus()


def bind_list_keys(
    window: wx.Window,
    listbox: wx.ListBox,
    on_enter: Callable[[Any], None],
    on_delete: Callable[[Any], None] | None = None,
) -> Callable[[Any], None]:
    """Double-click and Enter run *on_enter*; Delete runs *on_delete* if given.

    Both are called with ``None``, the way the dialogs' button handlers are.

    The keys act only while *listbox* has focus and no modifier is held; every
    other key goes on as usual (F1, Escape, Tab). Returns the char hook, which
    is bound on *window* before the dialog's F1 hook so F1 still answers.
    """
    listbox.Bind(wx.EVT_LISTBOX_DCLICK, lambda _e: on_enter(None))

    def on_char_hook(event: Any) -> None:
        code = event.GetKeyCode()
        if not event.HasAnyModifiers() and focused() is listbox:
            if code in _ENTER:
                on_enter(None)
                return
            if on_delete is not None and code in _DELETE:
                on_delete(None)
                return
        event.Skip()

    window.Bind(wx.EVT_CHAR_HOOK, on_char_hook)
    return on_char_hook


# -- the sidebar (Destinations) ---------------------------------------------------


def destination_at(frame: Any, sel: int) -> tuple[str, Any]:
    """What sidebar row *sel* is: ("scope", scope), ("trail", trail) or ("", None)."""
    from quill.apps.beacon.app import DESTINATIONS

    if sel < 0:
        return "", None
    if sel < len(DESTINATIONS):
        return "scope", DESTINATIONS[sel][1]
    sel -= len(DESTINATIONS)
    cols = frame.store.list_collections()
    if sel < len(cols):
        return "scope", f"collection:{cols[sel].name}"
    sel -= len(cols)
    searches = frame.store.list_saved_searches()
    if sel < len(searches):
        return "scope", f"smart:{searches[sel].search_id}"
    sel -= len(searches)
    trails = frame.store.list_trails()
    if sel < len(trails):
        return "trail", trails[sel]
    return "", None


def select_destination(frame: Any) -> None:
    """Arrowing onto a row scopes the bookmark list to it; a trail row waits for Enter."""
    kind, value = destination_at(frame, frame.dest_list.GetSelection())
    if kind == "scope":
        frame.current_scope = value
        frame._refresh_results(say_count=True)


def open_destination(frame: Any) -> None:
    """Enter or double-click: a trail opens its step-through window; any other
    row moves to the bookmarks it holds."""
    kind, value = destination_at(frame, frame.dest_list.GetSelection())
    if kind == "trail":
        frame._open_trail(value)
        return
    if kind != "scope":
        return
    if frame.current_scope != value:
        frame.current_scope = value
        frame._refresh_results(say_count=True)
    focus_first_result(frame)


def focus_first_result(frame: Any) -> None:
    """Move to the bookmark list with its first row selected and focused (when it has one).

    The row's state is set before the focus moves, so the reader lands on the
    row at once instead of on a list with no focused row, then the row.
    """
    if frame.results.GetItemCount():
        both = wx.LIST_STATE_SELECTED | wx.LIST_STATE_FOCUSED
        frame.results.SetItemState(0, both, both)
    frame.results.SetFocus()


def on_destination_key(frame: Any, event: Any) -> None:
    """Enter opens the row; F2 edits a collection or renames a trail, and Delete
    deletes either (the list's name promises all three). On any other row F2 and
    Delete say why not.

    Edit > Trash's Delete accelerator usually takes Delete first; its handler
    (``edit_keys.trash``) sees the sidebar has focus and calls the same method.
    """
    code = event.GetKeyCode()
    if event.HasAnyModifiers():
        event.Skip()
        return
    if code in _ENTER:
        open_destination(frame)
        return
    if code == wx.WXK_F2:
        frame._on_sidebar_rename()
        return
    if code in _DELETE:
        frame._on_sidebar_delete()
        return
    event.Skip()


def bind_sidebar(frame: Any) -> None:
    """Wire the sidebar: selection scopes, Enter and double-click open, a row menu."""
    lst = frame.dest_list
    lst.Bind(wx.EVT_LISTBOX, lambda _e: select_destination(frame))
    lst.Bind(wx.EVT_LISTBOX_DCLICK, lambda _e: open_destination(frame))
    lst.Bind(wx.EVT_KEY_DOWN, lambda e: on_destination_key(frame, e))
    lst.Bind(wx.EVT_CONTEXT_MENU, lambda _e: show_row_menu(frame, lst))
    frame.results.Bind(wx.EVT_CONTEXT_MENU, lambda _e: show_row_menu(frame, frame.results))


def show_row_menu(frame: Any, window: wx.Window) -> bool:
    """The Applications key, Shift+F10 or right-click on the sidebar or the bookmark list."""
    if window is frame.dest_list:
        rows, empty = destination_menu_rows(frame), "No destination selected."
    else:
        rows, empty = bookmark_menu_rows(frame), "No bookmark selected."
    if not rows:
        frame.announcer.say(empty)
        return False
    return popup(window, rows)


# -- row menus ---------------------------------------------------------------------

#: One menu row: (label with its access key and real key, action), or None for a separator.
MenuRow = tuple[str, Callable[[], None]] | None


def bookmark_menu_rows(frame: Any) -> list[MenuRow]:
    """The bookmark list's row menu: Open first, then the Edit menu's row commands."""
    if frame._selected_beacon() is None:
        return []
    in_trash = frame.current_scope == "trash"
    rows: list[MenuRow] = [
        ("&Open\tEnter", lambda: frame._on_open(None)),
        ("&Rename...\tF2", lambda: frame._on_rename(None)),
        ("Toggle &Favorite\tCtrl+D", lambda: frame._on_favorite(None)),
        ("Add to &Collection...\tCtrl+L", lambda: frame._on_add_collection(None)),
        ("&Attachments...\tCtrl+Shift+E", lambda: frame._on_attachments(None)),
        ("Arc&hive\tCtrl+Shift+A", lambda: frame._on_archive(None)),
        None,
    ]
    if in_trash:
        rows.append(("R&estore\tShift+Delete", lambda: frame._on_restore(None)))
    else:
        rows.append(("&Trash\tDelete", lambda: frame._on_trash(None)))
    return rows


def destination_menu_rows(frame: Any) -> list[MenuRow]:
    """The sidebar's row menu: Open first, then what that kind of row offers."""
    kind, value = destination_at(frame, frame.dest_list.GetSelection())
    if not kind:
        return []
    rows: list[MenuRow] = [("&Open\tEnter", lambda: open_destination(frame))]
    if kind == "trail":
        rows.append(("&Trail Editor...\tCtrl+Alt+T", lambda: frame._on_trail_editor(None)))
        rows.append(("Re&name Trail...\tF2", lambda: frame._on_rename_trail(None)))
        rows.append(("&Delete Trail...\tDelete", lambda: frame._on_delete_trail(None)))
    elif str(value).startswith("collection:"):
        rows.append(("&Edit Collection...\tF2", lambda: frame._on_collection_editor(None)))
        rows.append(("&Delete Collection...\tDelete", lambda: frame._on_delete_collection(None)))
    elif str(value).startswith("smart:"):
        rows.append((
            "&Manage Smart Collections...\tCtrl+Alt+Shift+G",
            lambda: frame._on_smart_collections(None),
        ))
    return rows


def build_menu(rows: list[MenuRow]) -> tuple[wx.Menu, dict[int, Callable[[], None]]]:
    """A ``wx.Menu`` for *rows*, and each item's id mapped to its action."""
    menu = wx.Menu()
    actions: dict[int, Callable[[], None]] = {}
    for row in rows:
        if row is None:
            menu.AppendSeparator()
            continue
        label, action = row
        item = menu.Append(wx.ID_ANY, label)
        actions[item.GetId()] = action
    return menu, actions


def popup(window: wx.Window, rows: list[MenuRow]) -> bool:
    """Show *rows* as a menu at *window*; nothing when there is no row to act on."""
    if not rows:
        return False
    menu, actions = build_menu(rows)

    def on_menu(event: wx.CommandEvent) -> None:
        action = actions.get(event.GetId())
        if action is not None:
            action()

    menu.Bind(wx.EVT_MENU, on_menu)
    try:
        window.PopupMenu(menu)
    finally:
        menu.Destroy()
    return True
