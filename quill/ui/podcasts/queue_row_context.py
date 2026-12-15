"""Play Queue row menus and exact-episode queue actions shared across Cast."""

from __future__ import annotations

from typing import Any

from quill.core.podcasts import queue as queue_ops
from quill.ui.podcasts import queue_catch_up
from quill.ui.podcasts import queue_group_commands as group
from quill.ui.podcasts.context_rows import Row, append_rows, unique_menu_keys


def _index(host: Any, show_id: str, guid: str) -> int:
    library = getattr(host, "_library", None)
    queue = getattr(library, "queue", ())
    return next(
        (i for i, item in enumerate(queue) if (item.show_id, item.episode_guid) == (show_id, guid)),
        -1,
    )


def _change(host: Any, show_id: str, guid: str, title: str, *, remove: bool) -> None:
    # The menu can outlive a queue edit or a synchronized update.
    index = _index(host, show_id, guid)
    if index < 0:
        host._announce("That episode is no longer in the Play Queue.")
        return
    library = host._library
    if remove:
        queue_ops.remove_at(library, index)
        sentence = f"Removed {title} from the Play Queue."
    elif index:
        queue_ops.move(library, index, -index)
        sentence = f"Moved {title} to the top of the Play Queue."
    else:
        return
    host._on_library_changed()
    if getattr(host, "_current_place", "") == "queue":
        host._refresh_place(keep=True)
    host._announce(sentence)


def episode_queue_rows(host: Any, show: Any, episode: Any) -> list[tuple[str, Row]]:
    """Offer removal only for this exact queued episode; never act on media."""
    if not hasattr(show, "id") or not hasattr(episode, "guid"):
        return []
    show_id, guid = show.id, episode.guid
    index = _index(host, show_id, guid)
    if index < 0:
        return []
    rows = [
        (
            "&Remove from Play Queue",
            Row(lambda: _change(host, show_id, guid, episode.title, remove=True)),
        ),
    ]
    if getattr(host, "_current_place", "") == "queue":
        rows.insert(
            0,
            (
                "Move to &Top",
                Row(
                    lambda: _change(host, show_id, guid, episode.title, remove=False),
                    enabled=index > 0,
                    reason="This episode is already first.",
                ),
            ),
        )
    return rows


def dialog_rows(dialog: Any) -> list[tuple[str, Row]]:
    """Return actions for the current row, group, or extended selection."""
    indexes = dialog._selected_indexes()
    heading = dialog._heading_group() if not indexes else None
    if not indexes and heading is None:
        return []
    single = len(indexes) == 1
    block = heading[1] if heading is not None else indexes
    player = dialog._on_play is not None
    marked = dialog._marked_index
    marked_group = dialog._marked_group
    size = len(dialog._library.queue)
    target = single and marked is not None and marked not in block
    return [
        ("&Play Now", Row(lambda: group.play_selection(dialog), enabled=player)),
        ("Move &Up", Row(lambda: dialog._nudge(-1), enabled=single and block[0] > 0)),
        ("Move &Down", Row(lambda: dialog._nudge(1), enabled=single and block[-1] + 1 < size)),
        ("Move to &Top\tCtrl+Home", Row(lambda: group.move_to_top(dialog))),
        ("Move to &Bottom\tCtrl+End", Row(lambda: group.move_to_bottom(dialog))),
        ("&Mark for Move", Row(dialog._on_mark, enabled=single or heading is not None)),
        (
            "Move Marked &Above",
            Row(lambda: dialog._move_marked(above=True), enabled=bool(marked_group) or target),
        ),
        (
            "Move Marked Be&low",
            Row(lambda: dialog._move_marked(above=False), enabled=bool(marked_group) or target),
        ),
        ("&Remove from Play Queue\tDelete", Row(dialog._on_remove, enabled=bool(indexes))),
    ]


def _selection_keys(dialog: Any) -> tuple[tuple[str, str], ...]:
    indexes = dialog._selected_indexes()
    if not indexes:
        heading = dialog._heading_group()
        indexes = heading[1] if heading is not None else []
    keys = queue_catch_up.queue_keys(dialog._library)
    return tuple(keys[index] for index in indexes)


def _run_current(dialog: Any, expected: tuple[tuple[str, str], ...], action: Row) -> None:
    if _selection_keys(dialog) != expected:
        dialog._announce("The Play Queue selection changed. Open the row menu again.")
        return
    action()


def show_dialog_menu(dialog: Any, event: Any) -> None:
    """Keyboard keeps selection; right-click selects its row unless already selected."""
    queue_catch_up.catch_up(dialog)
    wx, control = dialog._wx, dialog._list
    if event is not None and event.GetPosition() != wx.DefaultPosition:
        row = control.HitTest(control.ScreenToClient(event.GetPosition()))
        if row == wx.NOT_FOUND:
            return  # the blank area must not act on an earlier selection
        if row not in control.GetSelections():
            dialog._select_only(row)
    rows = dialog_rows(dialog)
    view = getattr(dialog, "_queue_view", None)
    if not rows and view is None:
        return
    menu = wx.Menu()
    try:
        expected = _selection_keys(dialog)
        append_rows(
            dialog,
            menu,
            [
                (
                    label,
                    Row(
                        lambda a=action: _run_current(dialog, expected, a),
                        action.enabled,
                        action.reason,
                    ),
                )
                for label, action in rows
            ],
        )
        if view is not None:
            if rows:
                menu.AppendSeparator()
            submenu = wx.Menu()
            view.populate_menu(submenu)
            menu.AppendSubMenu(submenu, "&View")
        unique_menu_keys(menu)
        control.PopupMenu(menu)
    finally:
        menu.Destroy()
        dialog._list.SetFocus()
