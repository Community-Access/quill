"""Cast's numbered places, source shortcuts and hand-picked collections."""

from __future__ import annotations

from typing import Any

from quill.core.podcasts import places, saved_places
from quill.ui.podcasts.folder_prompt import name_prompt

# These keys are local to the Cast frame. Ctrl+digit stays with Quick Actions.
# They are row gestures (arrange.handle_key), answered before any menu
# accelerator while Places, the tree or an episode list has focus -- so a menu
# row on the same chord never fires there. Add to Collection was Alt+Shift+M
# until 2026-12-26, which is App Sounds in every family app (rule 2: the
# command every app has keeps the chord); in a list the collection prompt took
# it. The letters of Collection are all taken in Cast (Alt+Shift+I is Invert
# Selection on these same lists), and J, Z and the digits are the Winamp
# readouts, so U, a free one.
COMMANDS = (
    ("place", "Pin to P&laces", "Alt+Shift+L"),
    ("favorite", "Add to or Remove from Fa&vorites", "Alt+Shift+G"),
    ("collection", "Add to Collectio&n...", "Alt+Shift+U"),
    ("number", "Go to Place by Numb&er...", "Alt+1 to Alt+9"),
)
GESTURES = {ord("L"): "place", ord("G"): "favorite", ord("U"): "collection"}


def _choose(parent: Any, title: str, question: str, rows: list[str]) -> int | None:
    import wx

    from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog

    dialog = wx.SingleChoiceDialog(parent, question, title, rows)
    try:
        dialog.SetSelection(0)
        dialog.SetHelpText(
            "Use the arrow keys, then press Enter. Escape goes back without making a change."
        )
        apply_modal_ids(dialog, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        if show_modal_dialog(dialog, title) != wx.ID_OK:
            return None
        index = dialog.GetSelection()
        return index if 0 <= index < len(rows) else None
    finally:
        dialog.Destroy()


def numbered(host: Any, digit: int | None = None) -> None:
    rows = host._visible_places()[:9]
    if not rows:
        host._announce("No places are shown.")
        return
    if digit is None:
        from quill.core.podcasts.place_views import state

        labels = []
        for i, row in enumerate(rows, 1):
            label = (
                host._place_label(row.id)
                if hasattr(host, "_place_label")
                else places.label(host._podcast_library, row.id)
            )
            prefix = f"{i}. " if state(host._podcast_library, row.id).positions else ""
            labels.append(prefix + label)
        index = _choose(host.frame, "Go to Place by Number", "Choose a place:", labels)
        if index is None:
            return
    else:
        index = digit - 1
    if not 0 <= index < len(rows):
        host._announce(f"Only {len(rows)} places are shown.")
        return
    key = rows[index].id
    if key not in {entry.id for entry in host._visible_places()}:
        host._announce("That place is no longer shown.")
        return
    # The list itself supplies the name. Keep the Tab path into the content.
    host.show_place(key, focus=False)
    host._places.select(key)
    host._places.focus()


def _selected(host: Any, area: str) -> tuple[str, str]:
    if area == "tree" and not host._content_is_list():
        if getattr(host, "_cast_tree_chunks", None) is not None:
            raise ValueError("Wait for the Podcasts tree to finish updating.")
        selected = host._selected_tree_data()
    elif area == "list" and not getattr(host, "_cast_list_mutating", False):
        if host._episodes.GetSelectedItemCount() != 1:
            raise ValueError("Select just one row.")
        selected = host._list_selected_data()
    else:
        selected = None
    if not selected:
        raise ValueError("Choose a row first.")
    return selected


def _add(host: Any, member: str) -> str | None:
    library = host._podcast_library
    entries = [t for t in saved_places.targets(library) if t.kind == "collection"]
    index = _choose(
        host.frame,
        "Add to Collection",
        "Choose a collection:",
        ["New Collection...", *(t.label for t in entries)],
    )
    if index is None:
        return None
    if index == 0:
        name = name_prompt(host.frame, "New Collection", message="Collection name:")
        if not name:
            return None
        entry = saved_places.new_collection(library, name, member)
    else:
        entry = saved_places.update_collection(library, entries[index - 1].key, member, add=True)
    return f"Added to {entry.label}. Find it in Favorites."


def _pin(host: Any, area: str) -> str | None:
    library = host._podcast_library
    mode = "all"
    name = ""
    if area in ("tree", "find") and host._library_find_active():
        kind = "search"
        ref = host._library_find_query()
        name = name_prompt(
            host.frame, "Save Find in Places", ref, message="Name for these matches:"
        )
        if not name:
            return None
    elif area == "places":
        kind = "filter"
        ref = host._places.selected
        mode = host._episode_show_filter()
        if ref not in saved_places.FILTER_SOURCES or mode not in saved_places.FILTERS:
            raise ValueError("Choose a filtered place, use Find or select a row in the content.")
        source = places.label(library, ref)
        name = name_prompt(
            host.frame,
            "Save Filter in Places",
            f"{source}, {mode.replace('_', ' ')}",
            message="Filter name:",
        )
        if not name:
            return None
    else:
        kind, ref = _selected(host, area)
        if kind not in ("collection", "playlist", "folder", "show"):
            raise ValueError("Choose a folder, podcast, playlist or collection, or use Find.")
    target = saved_places.pin(library, kind, ref, name, mode=mode)
    return f"{places.label(library, target.key)} added to Places."


def run(host: Any, command: str, area: str) -> None:
    if command == "number":
        numbered(host)
        return
    keep = None
    if area == "tree":
        keep = host._selected_tree_data()
    if command == "place":
        outcome = _pin(host, area)
    else:
        member = ":".join(_selected(host, area))
        library = host._podcast_library
        title = saved_places.member_title(library, member)
        if command == "favorite":
            added = saved_places.toggle_favorite(library, member)
            outcome = (
                f"{title} added to Favorites." if added else f"{title} removed from Favorites."
            )
        else:
            outcome = _add(host, member)
    if not outcome:
        return
    host._save_podcast_library(keep_key=keep, refresh_now=True)
    if command == "place":
        host._rebuild_places(keep=host._current_place)
    if command == "favorite" and callable(getattr(host, "_refresh_favorite_toggle", None)):
        host._refresh_favorite_toggle()
    host._announce(outcome)
