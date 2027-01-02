"""Add Checked to Play Queue, with or without clearing the rest of the Inbox.

Both queue in Inbox order and uncheck what they queued. The first asks nothing and
leaves the Inbox alone, unless Preferences > The Inbox takes queued episodes out.
The second empties the whole Inbox, so it asks once with both numbers. Each is one
Undo step.
"""

from __future__ import annotations

from typing import Any

from quill.core.dimmed_reason import explain
from quill.ui.podcasts import inbox_checks

__all__ = ["add_checked", "add_checked_and_clear", "append_rows", "menu_rows", "why_not"]

ADD = "Add Chec&ked to Play Queue"
ADD_AND_CLEAR = "Add Checked to Play &Queue and Clear the Rest..."
UNCHECK = "&Uncheck All"


def _count(number: int) -> str:
    return f"{number} episode{'' if number == 1 else 's'}"


def why_not(host: Any, *, queues: bool = True) -> str:
    """Why the commands are dimmed, or "" when they can run."""
    from quill.ui.podcasts.feature_rows import feature_on

    if queues and not feature_on(host, "queue"):
        return "The Play Queue is off in Customize Features."
    if not inbox_checks.has_checks(host):
        return "No episodes are checked. Press Space on an episode in the Inbox to check it."
    return ""


def menu_rows(host: Any) -> list[tuple[str, Any, str]]:
    """(label, handler, reason it is dimmed) for the episode and place menus."""
    reason = why_not(host)
    return [
        (ADD, lambda: add_checked(host), reason),
        (ADD_AND_CLEAR, lambda: add_checked_and_clear(host), reason),
        (UNCHECK, lambda: inbox_checks.uncheck_all(host), why_not(host, queues=False)),
    ]


def append_rows(host: Any, menu: Any) -> None:
    wx = host._wx
    for label, run, reason in menu_rows(host):
        item = menu.Append(wx.ID_ANY, label)
        menu.Bind(wx.EVT_MENU, lambda _e, go=run: go(), item)
        if reason:
            item.Enable(False)
            item.SetHelp(explain(label, reason))
    menu.AppendSeparator()


def _queue(library: Any, pairs: list[tuple[Any, Any]]) -> tuple[list[tuple[str, str]], int]:
    """Queue *pairs*; what was added, and how many were there already."""
    from quill.core.podcasts.queue import add_to_queue

    added = [
        (show.id, episode.guid)
        for show, episode in pairs
        if add_to_queue(library, show.id, episode.guid)
    ]
    return added, len(pairs) - len(added)


def _finish(host: Any, library: Any, result: Any, *, verb: str, subject: str) -> None:
    """Save, redraw, and remember the one Undo step."""
    from quill.core.podcasts.inbox_queue import undo_add
    from quill.ui import undo_last_ui

    def redraw() -> None:
        host._save_podcast_library()
        host._refresh_place(keep=True)
        host._refresh_place_counts()

    def undo() -> None:
        if host._podcast_library is not library:
            raise ValueError("The podcast library was reloaded, so nothing was undone.")
        undo_add(library, result)
        redraw()

    undo_last_ui.remember(verb, "the Inbox", subject, undo)
    redraw()


def _added_words(added: int, already: int) -> str:
    said = f"Added {_count(added)} to the Play Queue."
    if already:
        said += f" {already} {'was' if already == 1 else 'were'} already there."
    return said


def add_checked(host: Any) -> None:
    from quill.core.podcasts.inbox_queue import LEAVE_WHEN_QUEUED, Added, is_on, take_out
    from quill.ui import undo_last_ui

    reason = why_not(host)
    if reason:
        host._announce(reason)
        return
    library = host._podcast_library
    pairs = inbox_checks.checked_pairs(host)
    added, already = _queue(library, pairs)
    left = take_out(library, added) if is_on(library, LEAVE_WHEN_QUEUED) else {}
    inbox_checks.drop(host, {(show.id, episode.guid) for show, episode in pairs})
    said = _added_words(len(added), already)
    if not added:
        host._refresh_place(keep=True)
        host._announce(said)
        return
    _finish(
        host,
        library,
        Added(queued=added, left=left),
        verb="Add Checked to Play Queue",
        subject=_count(len(added)),
    )
    host._announce(undo_last_ui.offer(said))


def add_checked_and_clear(host: Any) -> None:
    import wx

    from quill.core.podcasts.inbox import REMOVED_MARKER, inbox_key, inbox_pairs
    from quill.core.podcasts.inbox_queue import Added
    from quill.ui import undo_last_ui
    from quill.ui.dialog_contract import show_message_box
    from quill.ui.podcasts.clear_inbox import listed_pairs, then_open_queue

    reason = why_not(host)
    if reason:
        host._announce(reason)
        return
    library = host._podcast_library
    pairs = inbox_checks.checked_pairs(host)
    checked = {(show.id, episode.guid) for show, episode in pairs}
    everything = inbox_pairs(library)
    listed = {(show.id, episode.guid) for show, episode in listed_pairs(host)}
    rest = [pair for pair in everything if (pair[0].id, pair[1].guid) not in checked]
    unseen_checked = len(checked - listed)
    unseen_rest = sum((show.id, episode.guid) not in listed for show, episode in rest)
    notes = []
    if unseen_checked:
        notes.append(f"{_count(unseen_checked)} you checked {_be(unseen_checked)} not shown now.")
    if unseen_rest:
        notes.append(f"{_count(unseen_rest)} to be cleared {_be(unseen_rest)} not shown now.")
    answer = show_message_box(
        f"Add {_count(len(pairs))} to the Play Queue and clear the other "
        f"{len(rest)} from the Inbox?\n\n"
        "Cleared episodes stay unplayed in their podcasts. Downloads do not change."
        + ("\n\n" + " ".join(notes) if notes else ""),
        "Add Checked and Clear the Rest",
        wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
        host.frame,
        announce=host._announce,
    )
    if answer != wx.YES or host._podcast_library is not library:
        return
    added, already = _queue(library, pairs)
    left: dict[str, str | None] = {}
    for show, episode in everything:
        key = inbox_key(show.id, episode.guid)
        left[key] = library.inbox_assignments.get(key)
        library.inbox_assignments[key] = REMOVED_MARKER
    inbox_checks.drop(host, checked)
    _finish(
        host,
        library,
        Added(queued=added, left=left),
        verb="Add Checked and Clear the Rest",
        subject=_count(len(left)),
    )
    said = f"{_added_words(len(added), already)} Cleared the other {len(rest)} from the Inbox."
    host._announce(undo_last_ui.offer(said + then_open_queue(host, library)))


def _be(number: int) -> str:
    return "is" if number == 1 else "are"
