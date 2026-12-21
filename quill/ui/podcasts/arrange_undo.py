"""A bounded, frame-owned undo history per Cast list. Text undo stays native."""

from __future__ import annotations

from typing import Any

from quill.core import arrange
from quill.core.podcasts import arrange_history, arrange_tree, places
from quill.ui import undo_last_ui


def _latest() -> object:
    slot = undo_last_ui.slot()
    return slot.peek() if slot else None


def _entries(host: Any, scope: str) -> list[tuple[arrange_history.Change, object]]:
    return host.__dict__.setdefault("_arrange_history", {}).setdefault(scope, [])


def remember(
    host: Any,
    row: arrange.Row,
    verb: str,
    before: object,
    position: str = "",
    *,
    destination: str = "",
) -> None:
    if isinstance(before, arrange.ListState):
        from quill.core.podcasts.arrangements import state

        after = state(host._podcast_library, row.scope)
    else:
        after = arrange_history.snapshot(
            host._podcast_library, row, verb, tree=isinstance(before, arrange_history.TreeOrder)
        )
    if before == after:
        return
    entries = _entries(host, destination or row.scope)
    entries.append((arrange_history.Change(row, verb, before, after, position), _latest()))
    del entries[:-10]


def scope_for_area(host: Any, area: str) -> str:
    if area == "places":
        return area
    if area == "list":
        return str(getattr(host, "_arrange_scope", ""))
    if area == "tree":
        selected = host._selected_tree_data()
        if selected and selected[0] == "episode":
            return "episodes:" + selected[1].partition("\x00")[0]
        if not selected or selected[0] not in ("folder", "show"):
            return ""
        from quill.core.podcasts.library_view import NO_FOLDER, setting

        tree = host._shows_tree
        parent = tree.GetItemParent(tree.GetSelection())
        data = tree.GetItemData(parent) if parent.IsOk() else None
        if data == ("group", NO_FOLDER):
            return arrange_tree.LOOSE
        parent_id = data[1] if data and data[0] == "folder" else None
        return arrange_tree.scope_for(parent_id, setting(host._podcast_library, "library_layout"))
    return ""


def available(host: Any, area: str) -> bool:
    scope = scope_for_area(host, area)
    if not scope:
        return False
    rows = _entries(host, scope)
    # Preserve the frame's Ctrl+Z after a later destructive operation such
    # as an unsubscribe, file deletion or Hide Episode.
    step = _latest()
    return bool(rows and (step is None or step is rows[-1][1]))


def focus_key(host: Any, row: arrange.Row) -> tuple[Any, ...]:
    kind, _, ident = row.key.partition(":")
    if (
        kind == "show"
        and row.scope.startswith("tree:")
        and host._podcast_library.show_folder_copies.get(ident)
    ):
        return kind, ident, arrange_tree.parent_id(row.scope)
    if kind == "episode":
        from quill.ui.podcasts.library_tree_updates import row_key

        active = row_key(host, host._shows_tree.GetSelection())
        if (
            active
            and active[0] == "episode"
            and active[1].partition("\x00")[0] == ident.partition("\x00")[0]
        ):
            return kind, ident, *active[2:]
    return kind, ident


def save_and_focus(host: Any, area: str, row: arrange.Row) -> None:
    if area == "places":
        host._save_podcast_library()
        host._rebuild_places(keep=row.key)
        from quill.ui.podcasts.arrange import _restore

        _restore(host, row)
    elif area == "list":
        host._arrange_keep = tuple(row.key.split(":", 1))
        host._save_podcast_library(refresh_now=True)
        host._episodes.SetFocus()
    else:
        host._refresh_sort_mode_menu()
        host._save_podcast_library(keep_key=focus_key(host, row), refresh_now=True)
        host._shows_tree.SetFocus()


def undo(host: Any, area: str) -> None:
    scope = scope_for_area(host, area)
    hidden_scope, hidden_step = getattr(host, "_arrange_hide", ("", None))
    if scope and hidden_scope == scope and hidden_step is _latest() and not available(host, area):
        host.undo_last_action()
        return
    if not scope or not _entries(host, scope):
        raise ValueError("No arrangement to undo in this list.")
    step, _ = _entries(host, scope).pop()
    sentence = step.undo(host._podcast_library)
    save_and_focus(host, area, step.row)
    host._announce(sentence)


def hide_place(host: Any, key: str) -> None:
    library = host._podcast_library
    try:
        layout, following = arrange_history.hide_next(
            library, [p.id for p in host._visible_places()], key
        )
    except ValueError as error:
        host._announce(str(error))
        return
    row = arrange.Row("places", key, places.label(library, key))
    before = arrange_history.snapshot(library, row, "hide")
    host._save_places_layout(layout)
    remember(host, row, "hide", before)
    host._rebuild_places(keep=following)
    host._place_announced_empty = following
    host.show_place(following, focus=False)
    host._places.focus()
    host._announce(f"{row.name} hidden. View > Places shows it again. Ctrl+Z puts it back.")


def rename_start(host: Any, area: str, key: str, name: str) -> tuple[arrange.Row, object] | None:
    if not hasattr(host, "_podcast_library"):
        return None  # The separate Podcast Manager has its own command surface.
    scope = scope_for_area(host, area)
    if not scope:
        return None
    row = arrange.Row(scope, key, name)
    return row, arrange_history.snapshot(host._podcast_library, row, "rename")


def renamed(host: Any, start: tuple[arrange.Row, object] | None) -> None:
    if start:
        row, before = start
        remember(host, row, "rename", before)
