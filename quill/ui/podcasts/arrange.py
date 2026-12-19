"""A single command path for the Cast menu bar, row menus and focused row keys."""

from __future__ import annotations

from typing import Any

from quill.core import arrange
from quill.core.podcasts import arrange_tree, places
from quill.core.podcasts.library_view import NO_FOLDER, setting
from quill.ui.podcasts.arrange_position import choose_position

# These are row gestures, not frame accelerators. In particular Ctrl+X and
# Ctrl+V must reach text controls, and Ctrl+Shift+V still opens Move to Folder
# unless a row is being carried. Display the keys without installing a native
# menu accelerator that would capture them everywhere.
COMMANDS = (
    ("up", "Move &Up", "Alt+Up"),
    ("down", "Move &Down", "Alt+Down"),
    ("top", "Move to &Top", "Alt+Home"),
    ("bottom", "Move to &Bottom", "Alt+End"),
    ("position", "Move to &Position...", "Alt+Shift+Home"),
    ("pick", "Pic&k Up", "Ctrl+X"),
    ("after", "Drop &After", "Ctrl+V"),
    ("before", "Drop Be&fore", "Ctrl+Shift+V"),
    ("cancel", "&Cancel Pick Up", "Escape"),
)
DROP = ("before", "after")


def append_menu(host: Any, menu: Any, area: str = "") -> None:
    import wx

    submenu = wx.Menu()
    for command, title, key in COMMANDS:
        label = f"{title} ({key})"
        if area:
            item = submenu.Append(wx.ID_ANY, label)
            submenu.Bind(wx.EVT_MENU, lambda _e, c=command: run(host, c, area), item)
        else:
            item_id = wx.NewIdRef()
            submenu.Append(item_id, label)
            host.frame.Bind(wx.EVT_MENU, lambda _e, c=command: run(host, c), id=item_id)
            host._keep_menu_ids(item_id)
    menu.AppendSubMenu(submenu, "Arran&ge")


def focused_area(host: Any) -> str:
    import wx

    control = wx.Window.FindFocus()
    if control is not None:
        if control is getattr(getattr(host, "_places", None), "box", None):
            return "places"
        if control is getattr(host, "_shows_tree", None):
            return "tree"
    return ""


def handle_key(host: Any, event: Any) -> bool:
    import wx

    code = event.GetKeyCode()
    if getattr(event, "MetaDown", lambda: False)() or code not in (
        wx.WXK_UP,
        wx.WXK_DOWN,
        wx.WXK_HOME,
        wx.WXK_END,
        ord("X"),
        ord("V"),
        wx.WXK_ESCAPE,
    ):
        return False
    area = focused_area(host)
    if not area:
        return False
    command = None
    if event.AltDown() and not event.ControlDown():
        if not event.ShiftDown():
            command = {
                wx.WXK_UP: "up",
                wx.WXK_DOWN: "down",
                wx.WXK_HOME: "top",
                wx.WXK_END: "bottom",
            }.get(code)
        elif code == wx.WXK_HOME:
            command = "position"
        elif area == "places":
            command = {wx.WXK_UP: "up", wx.WXK_DOWN: "down"}.get(code)
    elif event.ControlDown() and not event.AltDown():
        if code == ord("X") and not event.ShiftDown():
            command = "pick"
        elif code == ord("V") and getattr(host, "_arrange_pickup", None):
            command = "before" if event.ShiftDown() else "after"
    elif code == wx.WXK_ESCAPE and not event.ShiftDown() and getattr(host, "_arrange_pickup", None):
        command = "cancel"
    if command is None:
        return False
    run(host, command, area)
    return True


def _selected(host: Any, area: str) -> tuple[arrange.Row, dict[str, tuple[str, ...]]]:
    library = host._podcast_library
    if getattr(host, "_podcast_library_loading", False):
        raise ValueError("Wait for the library to finish loading.")
    if area == "places":
        key = host._places.selected
        rows = tuple(entry.id for entry in host._visible_places())
        if key not in rows:
            raise ValueError("Select a place first.")
        return arrange.Row("places", key, places.label(library, key)), {"places": rows}
    if area != "tree" or host._library_find_active() or host._content_is_list():
        raise ValueError("Choose a row in Places or the Podcasts tree first.")
    shape = getattr(host, "_cast_tree_shape", None)
    if shape is None or getattr(host, "_cast_tree_chunks", None) is not None:
        raise ValueError("Wait for the Podcasts tree to finish updating.")
    selected = host._selected_tree_data()
    if not selected or selected[0] not in ("show", "folder"):
        raise ValueError("Choose a podcast or folder first.")
    layout = setting(library, "library_layout")
    tree = host._shows_tree
    parent = tree.GetItemParent(tree.GetSelection())
    data = tree.GetItemData(parent) if parent.IsOk() else None
    parent_id = data[1] if data and data[0] == "folder" else None
    scope = arrange_tree.scope_for(parent_id, layout)
    if data == ("group", NO_FOLDER):
        scope = arrange_tree.LOOSE
    groups = arrange_tree.tree_groups(shape, layout)
    row = arrange_tree.identify(library, scope, ":".join(selected))
    if row.key not in groups.get(scope, ()):
        raise ValueError("The row changed. Choose it again.")
    return row, groups


def _restore(host: Any, row: arrange.Row) -> None:
    if row.scope == "places":
        if host._places.select(row.key):
            if row.key != host._current_place:
                # The move speaks its position. Do not also report an empty destination.
                host._place_announced_empty = row.key
                host.show_place(row.key, focus=False)
            host._places.focus()
        return
    kind, _, key = row.key.partition(":")
    index = (kind, key)
    if kind == "show" and host._podcast_library.show_folder_copies.get(key):
        index = (*index, arrange_tree.parent_id(row.scope))
    item = host._cast_tree_items.get(index)
    tree = host._shows_tree
    if item and item.IsOk() and tree.GetSelection() != item:
        tree.SelectItem(item)
        tree.EnsureVisible(item)
    tree.SetFocus()


def _commit_place(host: Any, row: arrange.Row, move: arrange.Move) -> None:
    layout = host._places_layout()
    order = arrange.replace_visible(layout.order, move.order)
    host._save_places_layout(places.PlacesLayout(order, layout.hidden))
    host._rebuild_places(keep=row.key)
    _restore(host, row)


def run(host: Any, command: str, area: str = "") -> None:
    """Only a successful, changed plan can reach the library saver."""
    area = area or focused_area(host)
    pickup = getattr(host, "_arrange_pickup", None)
    if command == "cancel":
        if pickup:
            host._arrange_pickup = None
            host._announce("Pick up cancelled. Nothing moved.")
        else:
            host._announce("No row is picked up.")
        return
    try:
        target, groups = _selected(host, area)
        if command == "pick":
            host._arrange_pickup = target
            host._announce(f"Picked up {target.name}. Move to where it goes, then paste.")
            return
        rows = groups[target.scope]
        relative = ""
        if command in DROP:
            if pickup is None:
                raise ValueError("Pick up a row first with Ctrl+X.")
            if pickup.scope not in groups or pickup.key not in groups[pickup.scope]:
                raise ValueError("Pick up a row in this list again. Nothing moved.")
            row = pickup
            move = arrange.drop(
                rows,
                row.key,
                target.key,
                before=command == "before",
                insert=row.scope != target.scope,
            )
            relative = f"now {command} {target.name}, "
        else:
            row = target
            current = rows.index(row.key) + 1
            if command == "position":
                position = choose_position(host.frame, row.name, current, len(rows))
                if position is None:
                    _restore(host, row)
                    return
                if (target, groups) != _selected(host, area):
                    raise ValueError("The list changed. Choose the position again.")
            else:
                position = {
                    "top": 1,
                    "bottom": len(rows),
                    "up": max(1, current - 1),
                    "down": min(len(rows), current + 1),
                }[command]
            move = arrange.arrange(rows, row.key, position)
        if move.changed:
            if area == "places":
                _commit_place(host, row, move)
            else:
                keep = arrange_tree.save_move(
                    host._podcast_library, groups, row, target.scope, move
                )
                host._refresh_sort_mode_menu()
                host._save_podcast_library(keep_key=keep, refresh_now=True)
                host._shows_tree.SetFocus()
        else:
            _restore(host, row)
        if command in DROP:
            host._arrange_pickup = None
        host._announce(move.sentence(row.name, relative=relative))
    except ValueError as error:
        host._announce(str(error))
