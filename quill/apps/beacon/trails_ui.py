"""Trails in the sidebar: rename and delete, the way collections do it.

A trail is an ordered path through bookmarks -- a title, a description and a
list of steps, each pointing at a bookmark by id with a note and a done mark.
The bookmarks are not *in* the trail; the trail only points at them. So
deleting a trail removes the path and the progress made along it, and every
bookmark it pointed to stays exactly where it was. The confirmation says that,
and Ctrl+Z puts the trail back with the same id, its steps in the same order
and its progress as it was.

Every route reaches one handler: Tools > Delete Trail (Alt+Shift+Delete) and
Rename Trail (Alt+Shift+F2), Delete and F2 on a trail row in the sidebar, the
row's own menu and the Command Palette. The question, the landing and the
undo are the collection code's (:mod:`quill.apps.beacon.collections_ui`),
generalised rather than copied.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.apps.beacon import collections_ui, list_keys
from quill.ui.dialog_contract import show_modal_dialog

#: Tools menu rows. I and N because the Tools menu already gives T to the
#: Trail Editor, R to Review Location Repair and E to Delete Collection.
RENAME_MENU_LABEL = "Re&name Trail...\tAlt+Shift+F2"
DELETE_MENU_LABEL = "Delete Tra&il...\tAlt+Shift+Delete"


def selected_trail(frame: Any) -> Any:
    """The trail selected in the sidebar, or None when the row is anything else."""
    kind, value, _label = collections_ui.selected_row(frame)
    return value if kind == "trail" else None


def refusal(frame: Any, verb: str) -> str:
    """Why the sidebar row cannot be renamed or deleted as a trail; "" for a trail."""
    kind, value, label = collections_ui.selected_row(frame)
    if kind == "trail":
        return ""
    if not kind:
        return f"No trail is selected. Select one in the sidebar, then {verb} it."
    name = label.removeprefix("[smart]").strip()
    if str(value).startswith("collection:"):
        how = "Delete Collection (Alt+Delete)" if verb == "delete" else "the Collection Editor (F2)"
        return f"{name} is a collection, not a trail. {verb.capitalize()} it with {how}."
    return f"{name} is not a trail. Trails are listed last in the sidebar."


def bookmark_count(trail: Any) -> int:
    """How many different bookmarks the trail points to (a repeated step counts once)."""
    return len({s.get("beacon_id") for s in trail.steps if s.get("beacon_id")})


def _bookmarks(count: int) -> str:
    return "one bookmark" if count == 1 else f"{count} bookmarks"


def _steps(count: int) -> str:
    return "one step" if count == 1 else f"{count} steps"


def _trail_rows(frame: Any) -> tuple[int, int]:
    """(index of the first trail row in the sidebar, how many trails there are)."""
    from quill.apps.beacon.app import DESTINATIONS

    first = (
        len(DESTINATIONS)
        + len(frame.store.list_collections())
        + len(frame.store.list_saved_searches())
    )
    return first, len(frame.store.list_trails())


def _select_trail(frame: Any, trail_id: str) -> None:
    """Put the sidebar's selection on the trail with *trail_id*, if it is there."""
    for i in range(frame.dest_list.GetCount()):
        kind, value = list_keys.destination_at(frame, i)
        if kind == "trail" and value.trail_id == trail_id:
            collections_ui.select_row(frame, i)
            return


# -- delete -------------------------------------------------------------------------


def confirmation_text(trail: Any) -> str:
    """The question: which trail, and that the bookmarks on it are kept."""
    lines = [f"Delete the trail {trail.title}?", ""]
    steps = len(trail.steps)
    if steps:
        count = bookmark_count(trail)
        kept = "is" if count == 1 else "are"
        go, point = ("goes", "it points") if steps == 1 else ("go", "they point")
        lines.append(
            f"Its {_steps(steps)} {go} with it, but the {_bookmarks(count)} {point} to "
            f"{kept} kept. Deleting a trail removes only the path through them: every "
            "bookmark stays in your library and its collections, and no file or web page "
            "is touched."
        )
        done = sum(1 for s in trail.steps if s.get("completed"))
        if done:
            lines += ["", f"Your progress ({done} of {steps} done) goes with the trail."]
    else:
        lines.append("It has no steps, so no bookmark is affected.")
    lines += ["", "Ctrl+Z undoes this."]
    return "\n".join(lines)


def outcome_text(trail: Any) -> str:
    """The one sentence said (and brailled) after the trail is gone."""
    count = bookmark_count(trail)
    if count:
        kept = "is" if count == 1 else "are"
        return (
            f"Deleted the trail {trail.title}; the {_bookmarks(count)} on it {kept} kept. "
            "Ctrl+Z undoes it."
        )
    return f"Deleted the trail {trail.title}, which had no bookmarks. Ctrl+Z undoes it."


def _restore(frame: Any, trail: Any) -> None:
    """Undo: the trail comes back with the same id, steps, order and progress."""
    frame.store.put_trail(trail)
    frame._refresh_sidebar()
    _select_trail(frame, trail.trail_id)


def delete_selected_trail(frame: Any) -> bool:
    """Delete the trail selected in the sidebar, after asking. True when deleted."""
    reason = refusal(frame, "delete")
    if reason:
        frame.announcer.say(reason)
        return False
    trail = frame.store.get_trail(selected_trail(frame).trail_id)
    if trail is None:  # gone under us (another window)
        frame._refresh_sidebar()
        frame.announcer.say("That trail is already gone.")
        return False
    if not collections_ui.confirm(frame, confirmation_text(trail), "Delete Trail"):
        return False  # Cancel: nothing changed, and focus goes back where it was
    index = frame.dest_list.GetSelection()
    with frame.store.conn:
        frame.store.conn.execute("DELETE FROM trails WHERE trail_id=?", (trail.trail_id,))
    frame.undo.push(f"Delete the trail {trail.title}", lambda: _restore(frame, trail))
    frame._refresh_sidebar()
    first, count = _trail_rows(frame)
    # The next trail, else the previous one, else the row just above where trails begin.
    collections_ui.land_after_delete(frame, index, first, count, fallback=first - 1)
    frame.announcer.say(outcome_text(trail))
    return True


# -- rename -------------------------------------------------------------------------


def ask_name(frame: Any, trail: Any) -> str | None:
    """The new name, or None for Cancel. The field starts on the current name."""
    dlg = wx.TextEntryDialog(frame, f"New name for the trail {trail.title}:", "Rename Trail")
    try:
        dlg.SetValue(trail.title)
        if show_modal_dialog(dlg, "Rename Trail") != wx.ID_OK:
            return None
        return str(dlg.GetValue())
    finally:
        dlg.Destroy()


def _set_title(frame: Any, trail_id: str, title: str) -> None:
    trail = frame.store.get_trail(trail_id)
    if trail is not None:
        trail.title = title
        frame.store.put_trail(trail)
    frame._refresh_sidebar()
    _select_trail(frame, trail_id)


def rename_selected_trail(frame: Any) -> bool:
    """Rename the trail selected in the sidebar. True when the name changed."""
    reason = refusal(frame, "rename")
    if reason:
        frame.announcer.say(reason)
        return False
    trail = frame.store.get_trail(selected_trail(frame).trail_id)
    if trail is None:
        frame._refresh_sidebar()
        frame.announcer.say("That trail is already gone.")
        return False
    answer = ask_name(frame, trail)
    if answer is None:
        return False  # Cancel
    new = answer.strip()
    if not new:
        frame.announcer.say(f"A trail needs a name, so {trail.title} is unchanged.")
        return False
    if new == trail.title:
        return False  # nothing to say: the name is what it was
    taken = {t.title.casefold() for t in frame.store.list_trails() if t.trail_id != trail.trail_id}
    if new.casefold() in taken:
        frame.announcer.say(
            f"Another trail is already called {new}, so {trail.title} is unchanged."
        )
        return False
    old = trail.title
    _set_title(frame, trail.trail_id, new)
    frame.undo.push(
        f"Rename the trail {old} to {new}", lambda: _set_title(frame, trail.trail_id, old)
    )
    frame.announcer.say(f"Renamed the trail {old} to {new}. Ctrl+Z undoes it.")
    return True


# -- create and edit ------------------------------------------------------------------


def _step_count(count: int) -> str:
    return "one step" if count == 1 else f"{count} steps"


def open_editor(frame: Any) -> bool:
    """The Trail Editor: the trail selected in the sidebar, else a new one. True when saved.

    Tools > Trail Editor and the trail row's own Trail Editor... both come here, so
    a trail row edits that trail rather than starting another.
    """
    from quill.apps.beacon import trail_editor
    from quill.apps.beacon.model import Trail

    chosen = selected_trail(frame)
    existing = frame.store.get_trail(chosen.trail_id) if chosen is not None else None
    dlg = trail_editor.TrailEditorDialog(frame, frame.store, trail=existing)
    try:
        if show_modal_dialog(dlg, "Trail Editor") != wx.ID_OK or not dlg.result():
            return False
        r = dlg.result()
    finally:
        dlg.Destroy()
    if existing is not None:
        trail = existing
        trail.title, trail.description, trail.steps = r["title"], r["description"], r["steps"]
        trail.current_step = min(trail.current_step, max(len(trail.steps) - 1, 0))
        said = f"Trail {trail.title} updated: {_step_count(len(trail.steps))}"
    else:
        trail = Trail(title=r["title"], description=r["description"], steps=r["steps"])
        said = f"Trail {trail.title} saved with {_step_count(len(trail.steps))}"
    frame.store.put_trail(trail)
    frame._refresh_sidebar()
    _select_trail(frame, trail.trail_id)
    frame.announcer.say(said)
    return True
