"""A single command path for the Cast menu bar, row menus and focused row keys."""

from __future__ import annotations

from typing import Any

from quill.core import arrange
from quill.core.podcasts import arrange_history, arrange_tree, arrangements, places
from quill.core.podcasts.library_view import setting
from quill.ui.podcasts import arrange_undo, feature_rows, place_shortcuts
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
    ("pin", "Pin to T&op", "Alt+Shift+End"),
    ("undo", "Undo Arran&ge", "Ctrl+Z"),
    *place_shortcuts.COMMANDS,
    # Menu-only: row shortcuts already overlap other Cast surface commands, so
    # these have no chord; the access letter is the route. Thirty-one rows
    # outnumber the alphabet, so the rows that would only duplicate a letter
    # above (or Unp&in, which replaces Pin to T&op) carry none: a duplicate
    # advertises a key that only moves between the pair (GATE-14).
    ("view_details", "Place Vie&w Details...", ""),
    ("place_columns", "Place Colu&mns...", ""),
    ("place_speech", "Place Row Speech...", ""),
    ("speech_columns", "Speak in Column O&rder", ""),
    ("save_layout", "Save La&yout...", ""),
    ("switch_layout", "&Switch Layout...", ""),
    ("export_layout", "E&xport Layout...", ""),
    ("import_layout", "Import Layout...", ""),
    ("reset_layout", "What Have I C&hanged?...", ""),
    ("archive_show", "Archive Podcast...", ""),
    ("restore_archive", "Restore Archived Podcast...", ""),
    ("hide_from_place", "Hide from This Place", ""),
    ("show_hidden", "Show or Hide Hidden Rows", ""),
    ("restore_hidden", "Restore Hidden Row...", ""),
    ("pin_context_command", "Pin Context Command...", ""),
    ("clear_context_commands", "Clear Context Command Pins", ""),
)
DROP = ("before", "after")
#: Command -> the Customize Features area that owns it. Undo Arrange, Cancel
#: Pick Up, favorites, places and the hidden-row commands belong to none: they
#: put back, or reach, what is already there.
_MOVES = ("up", "down", "top", "bottom", "position", "pick", "after", "before", "pin")
_COMMAND_AREAS: dict[str, str] = {
    **dict.fromkeys((*_MOVES, "cancel"), "folders"),
    **dict.fromkeys(
        (
            "view_details",
            "place_columns",
            "place_speech",
            "speech_columns",
            "save_layout",
            "switch_layout",
            "export_layout",
            "import_layout",
            "reset_layout",
            "pin_context_command",
            "clear_context_commands",
        ),
        "customizing",
    ),
}


def _owner(command: str, area: str) -> str:
    """The feature *command* needs; moving a place is the Places list's own."""
    return (
        ""
        if area == "places" and command in (*_MOVES, "cancel")
        else _COMMAND_AREAS.get(command, "")
    )


def _pin_title(host: Any, area: str) -> str:
    library = getattr(host, "_podcast_library", None)
    if not area or not library or not arrangements.values(library):
        return "Pin to T&op"
    # UpdateUI can fire on every idle pass. Never enumerate a whole view here.
    if area == "places":
        key = host._places.selected
        scope = "places"
    elif area == "list":
        selected = host._list_selected_data()
        key = ":".join(selected) if selected else ""
        scope = host._arrange_scope
    elif area == "tree" and getattr(host, "_cast_tree_shape", None):
        selected = host._selected_tree_data()
        key = ":".join(selected) if selected else ""
        scope = arrange_undo.scope_for_area(host, area)
    else:
        return "Pin to T&op"
    raw = arrangements.values(library).get(scope)
    pins = raw.get("pinned") if isinstance(raw, dict) else None
    if isinstance(pins, list) and key in pins:
        return "Unp&in"
    return "Pin to T&op"


def append_menu(host: Any, menu: Any, area: str = "", *, include_pins: bool = True) -> None:
    import wx

    # Row menus and their submenus must use the same menu factory.
    from quill.ui.podcasts.my_command_menu import append_pins
    from quill.ui.podcasts.row_menus import standard_rows_on

    if include_pins:
        append_pins(host, menu, area)
    if area and not standard_rows_on(host):
        return  # arranging rows starts in Standard
    submenu = getattr(host, "_wx", wx).Menu()
    for command, title, key in COMMANDS:
        if area and command.endswith("_layout"):
            continue
        if not feature_rows.area_on(host, _owner(command, area)):
            continue
        if command not in (
            "number",
            "favorite",
            "place",
            "collection",
            "view_details",
            "place_columns",
            "place_speech",
            "speech_columns",
            "archive_show",
            "restore_archive",
            "hide_from_place",
            "show_hidden",
            "restore_hidden",
            "pin_context_command",
            "clear_context_commands",
        ) and (
            (area == "list" and not getattr(host, "_arrange_scope", ""))
            or (area == "tree" and host._library_find_active())
        ):
            continue
        if command == "pin" and area:
            title = _pin_title(host, area)
        label = f"{title} ({key})" if key else title
        if area:
            item = submenu.Append(wx.ID_ANY, label)
            submenu.Bind(wx.EVT_MENU, lambda _e, c=command: run(host, c, area), item)
        else:
            item_id = wx.NewIdRef()
            item = submenu.Append(item_id, label)
            if command == "pin":

                def update_pin(event: Any, chord: str = key) -> None:
                    event.SetText(f"{_pin_title(host, focused_area(host))} ({chord})")

                submenu.Bind(wx.EVT_UPDATE_UI, update_pin, item)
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
        if (
            control is getattr(host, "_episodes", None)
            and getattr(host, "_arrange_scope", "")
            and host._content_is_list()
            and not host._library_find_active()
        ):
            return "list"
    return ""


def shortcut_area(host: Any) -> str:
    import wx

    area = focused_area(host)
    if area:
        return area
    current = wx.Window.FindFocus()
    if (
        current is not None
        and current is getattr(host, "_episodes", None)
        and host._content_is_list()
    ):
        return "list"
    if current is not None and current is getattr(host, "_find_box", None):
        return "find"
    return ""


def handle_key(host: Any, event: Any) -> bool:
    import wx

    code = event.GetKeyCode()
    if getattr(event, "MetaDown", lambda: False)():
        return False
    if event.AltDown() and not event.ControlDown():
        if not event.ShiftDown() and ord("1") <= code <= ord("9"):
            place_shortcuts.numbered(host, code - ord("0"))
            return True
        if event.ShiftDown() and code in place_shortcuts.GESTURES:
            area = shortcut_area(host)
            if area:
                run(host, place_shortcuts.GESTURES[code], area)
                return True
    if code not in (
        wx.WXK_UP,
        wx.WXK_DOWN,
        wx.WXK_HOME,
        wx.WXK_END,
        ord("X"),
        ord("Z"),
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
        elif code == wx.WXK_END:
            command = "pin"
        elif area == "places":
            command = {wx.WXK_UP: "up", wx.WXK_DOWN: "down"}.get(code)
    elif event.ControlDown() and not event.AltDown():
        if code == ord("X") and not event.ShiftDown():
            command = "pick"
        elif code == ord("Z") and not event.ShiftDown() and arrange_undo.available(host, area):
            command = "undo"
        elif code == ord("V") and getattr(host, "_arrange_pickup", None):
            command = "before" if event.ShiftDown() else "after"
    elif code == wx.WXK_ESCAPE and not event.ShiftDown() and getattr(host, "_arrange_pickup", None):
        command = "cancel"
    if command is None:
        return False
    run(host, command, area)
    return True


def _content_row(host: Any) -> tuple[arrange.Row, dict[str, tuple[str, ...]]]:
    scope = getattr(host, "_arrange_scope", "")
    if not scope or getattr(host, "_cast_list_mutating", False) or host._library_find_active():
        raise ValueError("Choose a list row after the list finishes updating.")
    if host._episodes.GetSelectedItemCount() != 1:
        raise ValueError("Select just one row to arrange.")
    selected = host._list_selected_data()
    if not selected:
        raise ValueError("Choose a row first.")
    key = ":".join(selected)
    rows = tuple(":".join(data) for data in host._list_rows)
    if rows.count(key) != 1:
        raise ValueError("The item changed. Choose it again.")
    library = host._podcast_library
    kind, ident = selected
    from quill.core.podcasts import saved_places

    if scope == "favorites" or scope.startswith(saved_places.PREFIX):
        if key not in saved_places.references(library, scope):
            raise ValueError("That row is no longer in this list.")
        if kind == "collection":
            target = saved_places.get(library, ident)
            if not target or target.kind != "collection":
                raise ValueError("The collection changed. Choose it again.")
            label = target.label
        else:
            label = saved_places.member_title(library, key)
        return arrange.Row(scope, key, label), {scope: rows}
    if kind == "playlist" and scope == "playlists":
        playlist = next((p for p in library.playlists if p.id == ident), None)
        if playlist:
            return arrange.Row(scope, key, playlist.name), {scope: rows}
    if kind == "episode":
        show_id, _, guid = ident.partition("\x00")
        show = library.find_show(show_id)
        episode = show.find_episode(guid) if show else None
        if (
            episode
            and not episode.hidden
            and (scope in arrangements.PAIRS or scope == arrangements.show_scope(show_id))
        ):
            return arrange.Row(scope, key, episode.title), {scope: rows}
    raise ValueError("The item changed. Choose it again.")


def _tree_episode(
    host: Any, selected: tuple[str, str]
) -> tuple[arrange.Row, dict[str, tuple[str, ...]]]:
    show_id, _, guid = selected[1].partition("\x00")
    show = host._podcast_library.find_show(show_id)
    episode = show.find_episode(guid) if show else None
    if not episode or episode.hidden:
        raise ValueError("The episode is no longer available.")
    tree = host._shows_tree
    parent = tree.GetItemParent(tree.GetSelection())
    if not parent.IsOk() or tree.GetItemData(parent) != ("show", show_id):
        raise ValueError("Choose an episode under its podcast.")
    item, cookie = tree.GetFirstChild(parent)
    keys = []
    while item.IsOk():
        data = tree.GetItemData(item)
        if isinstance(data, tuple) and data[0] == "episode":
            keys.append(":".join(data))
        item, cookie = tree.GetNextChild(parent, cookie)
    scope = arrangements.show_scope(show_id)
    key = ":".join(selected)
    if keys.count(key) != 1:
        raise ValueError("The episode list changed. Choose it again.")
    return arrange.Row(scope, key, episode.title), {scope: tuple(keys)}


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
    if area == "list":
        return _content_row(host)
    if area != "tree" or host._library_find_active() or host._content_is_list():
        raise ValueError("Choose a row in Places or the Podcasts tree first.")
    shape = getattr(host, "_cast_tree_shape", None)
    if shape is None or getattr(host, "_cast_tree_chunks", None) is not None:
        raise ValueError("Wait for the Podcasts tree to finish updating.")
    selected = host._selected_tree_data()
    if selected and selected[0] == "episode":
        return _tree_episode(host, selected)
    if not selected or selected[0] not in ("show", "folder"):
        raise ValueError("Choose a podcast or folder first.")
    layout = setting(library, "library_layout")
    scope = arrange_undo.scope_for_area(host, area)
    groups = arrange_tree.tree_groups(shape, layout)
    row = arrange_tree.identify(library, scope, ":".join(selected))
    if row.key not in groups.get(scope, ()):
        raise ValueError("The row changed. Choose it again.")
    return row, groups


def _restore(host: Any, row: arrange.Row, area: str = "") -> None:
    if area == "list":
        host._select_list_key(tuple(row.key.split(":", 1)))
        host._episodes.SetFocus()
        return
    if row.key.startswith("episode:"):
        host._shows_tree.SetFocus()
        return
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
    if not feature_rows.feature_on(host, _owner(command, area)):
        host._announce("That is off in Customize Features, on the View menu.")
        return
    try:
        if command in (
            "archive_show",
            "restore_archive",
            "hide_from_place",
            "show_hidden",
            "restore_hidden",
        ):
            from quill.ui.podcasts.archive_commands import run_archive

            run_archive(host, command, area or shortcut_area(host))
            return
        if command in ("pin_context_command", "clear_context_commands"):
            from quill.ui.podcasts.my_command_menu import pin_command

            pin_command(
                host, area or shortcut_area(host), clear=command == "clear_context_commands"
            )
            return
        if command.endswith("_layout"):
            from quill.ui.podcasts.arrange_layout_dialog import run_layout

            run_layout(host, command)
            return
        if command in ("view_details", "place_columns", "place_speech", "speech_columns"):
            from quill.ui.podcasts import place_view_dialog

            if command == "view_details":
                place_view_dialog.configure(host)
            elif command == "place_columns":
                place_view_dialog.configure_columns(host)
            else:
                place_view_dialog.configure_speech(host, use_columns=command == "speech_columns")
            return
        if command in ("place", "favorite", "collection", "number"):
            place_shortcuts.run(host, command, area or shortcut_area(host))
            return
        if command == "undo":
            arrange_undo.undo(host, area)
            return
        target, groups = _selected(host, area)
        library = host._podcast_library
        plan = arrangements.state(library, target.scope)
        if command == "pin":
            changed = plan.toggle_pin(target.key)
            outcome = changed.pin_result(target, groups[target.scope])
            arrangements.save(library, target.scope, changed)
            arrange_undo.remember(
                host, target, "unpin" if target.key in plan.pinned else "pin", plan
            )
            host._arrange_pickup = None
            arrange_undo.save_and_focus(host, area, target)
            host._announce(outcome)
            return
        if command == "pick":
            host._arrange_pickup = target
            host._announce(f"Picked up {target.name}. Move to where it goes, then paste.")
            return
        rows = plan.band(groups[target.scope], target.key)
        pinned = target.key in plan.pinned
        relative = ""
        if command in DROP:
            if pickup is None:
                raise ValueError("Pick up a row first with Ctrl+X.")
            if pickup.scope not in groups or pickup.key not in groups[pickup.scope]:
                raise ValueError("Pick up a row in this list again. Nothing moved.")
            row = pickup
            source_plan = arrangements.state(library, row.scope)
            if (row.key in source_plan.pinned) != pinned:
                raise ValueError("Drop beside another row in the same group or unpin first.")
            if pinned and row.scope != target.scope:
                raise ValueError("Unpin the row before moving it to another folder.")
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
                    _restore(host, row, area)
                    return
                if (
                    host._podcast_library is not library
                    or (target, groups) != _selected(host, area)
                    or plan != arrangements.state(library, target.scope)
                ):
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
            is_tree = row.scope.startswith("tree:") and not pinned
            band = arrangements.state(library, row.scope).band(groups[row.scope], row.key)
            position_before = f"{band.index(row.key) + 1} of {len(band)}"
            before = (
                plan if pinned else arrange_history.snapshot(library, row, "move", tree=is_tree)
            )
            if area == "places" and not pinned:
                _commit_place(host, row, move)
            elif is_tree:
                all_rows = arrange.replace_visible(groups[target.scope], move.order)
                keep = arrange_tree.save_move(
                    library, groups, row, target.scope, arrange.Move(all_rows, move.position, True)
                )
                host._refresh_sort_mode_menu()
                host._save_podcast_library(keep_key=keep, refresh_now=True)
                host._shows_tree.SetFocus()
            else:
                arrangements.save(library, row.scope, plan.save_band(move))
                arrange_undo.save_and_focus(host, area, row)
            arrange_undo.remember(
                host, row, "move", before, position_before, destination=target.scope
            )
        else:
            _restore(host, row, area)
        if command in DROP:
            host._arrange_pickup = None
        from quill.core.podcasts.place_views import state

        place = target.key if area == "places" else getattr(host, "_current_place", "")
        if state(library, place).positions:
            outcome = move.sentence(row.name, relative=relative)
            host._announce(outcome[:-1] + " pinned." if pinned else outcome)
        elif move.changed:
            host._announce(f"Moved {row.name}.")
        else:
            host._announce(f"{row.name} is already there.")
    except ValueError as error:
        host._announce(str(error))
