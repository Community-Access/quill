"""Quill Studio's Library Window: the Your Books tree, its group rows and its menus.

Group rows (the pinned views and your folders) answer Enter by opening or
closing, and a folder row's menu offers Rename Folder and Delete Folder beside
New Folder. The context menu comes from three routes on Windows -- the tree's
own item-menu event, the window's context-menu event and the Applications key
itself -- and :func:`one_menu` makes sure they show it once.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

import wx

from quill.ui.accessible_names import set_accessible_name
from quill.ui.dpi import dip_size


def enter_without_book(tree: wx.TreeCtrl | None) -> str:
    """What Enter says on a row that is not a book (a group row is not "no book")."""
    from quill.core.audio_studio.library_row_help import enter_on
    from quill.ui.audio_studio.library_tree import selected_key

    key = selected_key(tree) if tree is not None else None
    return enter_on(str(key[0]) if key else "")


def describe_selected_row(tree: wx.TreeCtrl) -> str:
    """F1's paragraph about the selected row (FUX-10): a group row, or a book that moved."""
    from pathlib import Path

    from quill.core.audio_studio.library_row_help import row_situation
    from quill.ui.audio_studio.library_tree import selected_key

    key = selected_key(tree)
    if key is None:
        return ""
    kind, value = key
    if kind != "book":
        return row_situation(str(kind))
    title = tree.GetItemText(tree.GetSelection())
    return row_situation("book", title=title, exists=Path(str(value)).exists())


def ensure_library_window(
    *,
    parent: wx.Window,
    title: str,
    existing: wx.Frame | None,
    reload_tree: Callable[[wx.TreeCtrl], None],
    on_activate,
    on_context_menu,
    on_key,
    on_destroy: Callable[[], None],
) -> tuple[wx.Frame, wx.TreeCtrl]:
    """Ensure the Studio's Library Window exists and is focused.

    Returns the (frame, tree) pair.
    """

    if existing is not None and existing.IsShown():
        try:
            existing.Raise()
            existing.SetFocus()
        except Exception:  # noqa: BLE001 - best-effort focus
            pass
        tree = existing.FindWindowByName("Your books")
        if isinstance(tree, wx.TreeCtrl):
            return existing, tree

    frame = wx.Frame(parent, title=title)
    panel = wx.Panel(frame, style=wx.TAB_TRAVERSAL)
    root = wx.BoxSizer(wx.VERTICAL)

    library_label = wx.StaticText(panel, label="&Your books:")
    root.Add(library_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)

    tree = wx.TreeCtrl(panel, style=wx.TR_DEFAULT_STYLE | wx.TR_HIDE_ROOT, name="Your books")
    set_accessible_name(
        tree,
        "Your books, grouped by Favorites, In Progress, Recently Played, and Inbox; "
        "Enter opens the selected book in the Chapter Workbench, Delete removes it, "
        "Application key opens the folder menu",
    )
    root.Add(tree, 1, wx.EXPAND | wx.ALL, 8)
    from quill.ui import app_context_help

    app_context_help.set_selection_help(tree, lambda: describe_selected_row(tree))

    panel.SetSizer(root)
    frame.SetSize(dip_size(frame, 720, 520))

    reload_tree(tree)

    tree.Bind(wx.EVT_TREE_ITEM_ACTIVATED, on_activate)
    tree.Bind(wx.EVT_TREE_ITEM_MENU, on_context_menu)
    # The Applications key and Shift+F10 reach the tree as a context-menu event
    # too; the host's handler goes through one_menu, so the two never stack.
    tree.Bind(wx.EVT_CONTEXT_MENU, on_context_menu)
    tree.Bind(wx.EVT_KEY_DOWN, on_key)

    def destroyed(event: wx.WindowDestroyEvent) -> None:
        if event.GetEventObject() is frame:
            on_destroy()
        event.Skip()

    frame.Bind(wx.EVT_WINDOW_DESTROY, destroyed)
    frame.Show()
    try:
        tree.SetFocus()
    except Exception:  # noqa: BLE001 - best-effort focus
        pass

    return frame, tree


# -- group rows: Enter, F2, Delete and their menu ---------------------------------

_GROUPS = ("view", "folder")
#: A second request for the menu this soon after one closed is the same key press
#: arriving by another route (item-menu, context-menu, the key itself).
_MENU_ECHO_SECONDS = 0.3


def one_menu(
    tree: Any, show: Callable[[], None], *, clock: Callable[[], float] = time.monotonic
) -> bool:
    """Run *show* unless a menu is already up on *tree* or has only just closed."""
    if tree is None or getattr(tree, "_quill_menu_busy", False):
        return False
    if clock() - getattr(tree, "_quill_menu_closed_at", float("-inf")) < _MENU_ECHO_SECONDS:
        return False
    tree._quill_menu_busy = True
    try:
        show()
    finally:
        tree._quill_menu_busy = False
        tree._quill_menu_closed_at = clock()
    return True


def selected_group(tree: Any) -> tuple[str, str] | None:
    """The selected row's (kind, key) when it is a group row, else None."""
    from quill.ui.audio_studio.library_tree import selected_key

    key = selected_key(tree) if tree is not None else None
    return (str(key[0]), str(key[1])) if key and key[0] in _GROUPS else None


def toggle_group(tree: Any, announce: Callable[[str], None]) -> bool:
    """Enter on a group row opens it, or closes it if open; False on a book.

    The screen reader says expanded or collapsed itself, so nothing is spoken
    unless the group has nothing in it.
    """
    key = selected_group(tree)
    if key is None:
        return False
    item = tree.GetSelection()
    if not tree.ItemHasChildren(item):
        announce(enter_without_book(tree))
    elif tree.IsExpanded(item):
        tree.Collapse(item)
    else:
        tree.Expand(item)
    return True


def _new_folder(host: Any) -> None:
    from quill.ui.audio_studio.library_tree import LibraryTreeActions

    if LibraryTreeActions.new_folder(host.frame, host._library_state, announce=host._announce):
        host._persist_library()


def _rename_folder(host: Any, folder: str) -> None:
    from quill.ui.audio_studio.library_tree import LibraryTreeActions

    if LibraryTreeActions.rename_folder(
        host.frame, host._library_state, folder, announce=host._announce
    ):
        host._persist_library()


def _delete_folder(host: Any, folder: str) -> None:
    from quill.ui.audio_studio.library_tree import LibraryTreeActions

    if LibraryTreeActions.delete_folder(
        host.frame, host._library_state, folder, announce=host._announce
    ):
        host._persist_library()


def handle_group_key(host: Any, code: int) -> bool:
    """Enter, F2 and Delete on a group row; False when the row is a book."""
    tree = getattr(host, "_library_tree", None)
    key = selected_group(tree)
    if key is None:
        return False
    if code in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
        return toggle_group(tree, host._announce)
    if key[0] == "folder" and code == wx.WXK_F2:
        _rename_folder(host, key[1])
        return True
    if key[0] == "folder" and code in (wx.WXK_DELETE, wx.WXK_NUMPAD_DELETE):
        _delete_folder(host, key[1])
        return True
    return False


def group_menu_rows(host: Any) -> list[tuple[str, Callable[[], None]]]:
    """The menu for a group row, or for no row at all: what Enter does comes first."""
    tree = getattr(host, "_library_tree", None)
    key = selected_group(tree)
    rows: list[tuple[str, Callable[[], None]]] = []
    if key is not None and tree.ItemHasChildren(tree.GetSelection()):
        label = "&Collapse\tEnter" if tree.IsExpanded(tree.GetSelection()) else "&Expand\tEnter"
        rows.append((label, lambda: toggle_group(tree, host._announce)))
    rows.append(("&New Folder...", lambda: _new_folder(host)))
    if key is not None and key[0] == "folder":
        folder = key[1]
        rows.append(("&Rename Folder...\tF2", lambda: _rename_folder(host, folder)))
        rows.append(("&Delete Folder\tDelete", lambda: _delete_folder(host, folder)))
    return rows


def show_group_menu(host: Any) -> None:
    """Pop the group-row menu on the library tree."""
    menu = wx.Menu()
    actions: dict[int, Callable[[], None]] = {}
    for label, action in group_menu_rows(host):
        actions[menu.Append(wx.ID_ANY, label).GetId()] = action

    def on_menu(event: wx.CommandEvent) -> None:
        action = actions.get(event.GetId())
        if action is not None:
            action()

    menu.Bind(wx.EVT_MENU, on_menu)
    try:
        host._library_tree.PopupMenu(menu)
    finally:
        menu.Destroy()
