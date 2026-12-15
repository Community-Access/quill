"""Collections in the main window: create, edit (and rename), and delete.

A collection is a grouping, not a container: a bookmark can sit in several,
and the bookmark is the thing that holds the link, the file path and
everything saved about it. So deleting a collection removes the grouping
only. Every bookmark it held stays in the library and in any other collection
it is in, and no file or web page is touched -- the confirmation says exactly
that, and Ctrl+Z puts the collection and every membership back.

One handler, four routes (the Tools menu's Delete Collection, Delete on a
collection in the sidebar, the sidebar's row menu and the Command Palette), and
every route refuses a built-in destination or a smart collection with a plain
reason rather than doing something else. Trails get the same treatment in
:mod:`quill.apps.beacon.trails_ui`, which reuses the question, the landing and
the restore here; Delete and F2 on the sidebar choose between the two by the
selected row. Before this, Delete on the sidebar reached
Edit > Trash's accelerator and trashed whichever bookmark was selected in the
other pane.

Kept out of ``app.py``, which is at its size budget.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.apps.beacon import list_keys, routing, trails_ui
from quill.apps.beacon.dialogs import CollectionEditorDialog, TrailEditorDialog
from quill.apps.beacon.undo import restore_beacons, snapshot_beacons
from quill.ui.dialog_contract import show_modal_dialog

#: Tools > Delete Collection. Delete itself is Edit > Trash's key everywhere but
#: the sidebar, so the menu row needs a key of its own; Delete on a collection in
#: the sidebar reaches the same handler (``edit_keys.trash``). Its access
#: key is E because Scribe for Documents holds D in the Tools menu.
DELETE_MENU_LABEL = "D&elete Collection...\tAlt+Delete"


# -- what the sidebar has selected -----------------------------------------------


def selected_row(frame: Any) -> tuple[str, Any, str]:
    """``(kind, value, label)`` for the sidebar's selected row (kind "" for none)."""
    sel = frame.dest_list.GetSelection()
    kind, value = list_keys.destination_at(frame, sel)
    label = frame.dest_list.GetString(sel).strip() if kind else ""
    return kind, value, label


def selected_collection_name(frame: Any) -> str:
    """The collection selected in the sidebar, or "" when the row is anything else."""
    kind, value, _label = selected_row(frame)
    if kind == "scope" and str(value).startswith("collection:"):
        return str(value).split(":", 1)[1]
    return ""


def refusal(frame: Any, verb: str) -> str:
    """Why the selected sidebar row cannot be renamed or deleted; "" for a collection.

    *verb* is ``"rename"`` or ``"delete"``.
    """
    kind, value, label = selected_row(frame)
    done = "renamed" if verb == "rename" else "deleted"
    if not kind:
        return f"No collection is selected. Select one in the sidebar, then {verb} it."
    if kind == "trail":
        key = "Alt+Shift+Delete" if verb == "delete" else "Alt+Shift+F2"
        return (
            f"{value.title} is a trail, not a collection. {verb.capitalize()} it with "
            f"{verb.capitalize()} Trail ({key})."
        )
    scope = str(value)
    if scope.startswith("collection:"):
        return ""
    if scope.startswith("smart:"):
        name = label.removeprefix("[smart]").strip()
        return (
            f"{name} is a smart collection. {verb.capitalize()} it in the Smart "
            "Collections Manager (Ctrl+Alt+Shift+G)."
        )
    return f"{label} is built in, so it cannot be {done}. Only collections you made can be."


# -- delete -------------------------------------------------------------------------


def member_ids(store: Any, collection_id: str) -> list[str]:
    """Every bookmark in the collection, trashed and archived ones included."""
    rows = store.conn.execute(
        "SELECT beacon_id FROM beacon_collections WHERE collection_id=?", (collection_id,)
    ).fetchall()
    return [r["beacon_id"] for r in rows]


def _bookmarks(count: int) -> str:
    return "one bookmark" if count == 1 else f"{count} bookmarks"


def confirmation_text(frame: Any, name: str, count: int) -> str:
    """The question: which collection, what happens to its bookmarks, what else notices."""
    lines = [f"Delete the collection {name}?", ""]
    if count:
        lines.append(
            f"Its {_bookmarks(count)} {'is' if count == 1 else 'are'} kept. Deleting a "
            "collection removes only the grouping: every bookmark stays in your library "
            "and in any other collection it is in, and no file or web page is touched."
        )
    else:
        lines.append("It is empty, so no bookmark is affected.")
    rules = [r for r in routing.load_rules(frame.data_dir) if r.collection == name]
    if rules:
        lines += [
            "",
            f"{'A routing rule still files' if len(rules) == 1 else 'Routing rules still file'} "
            f"new bookmarks into {name}, so the next one that matches makes the collection "
            "again. Routing rules are in Preferences (Ctrl+,).",
        ]
    scoped = [s for s in frame.store.list_saved_searches() if s.scope_collection == name]
    if scoped:
        which = (
            "One smart collection is"
            if len(scoped) == 1
            else f"{len(scoped)} smart collections are"
        )
        lines += ["", f"{which} limited to {name} and will find nothing until you change it."]
    lines += ["", "Ctrl+Z undoes this."]
    return "\n".join(lines)


def confirm(frame: Any, message: str, title: str = "Delete Collection") -> bool:
    """Ask before deleting. Cancel is the default, so Enter and Escape both keep it.

    *title* names the window ("Delete Collection", "Delete Trail").
    """
    dlg = wx.MessageDialog(
        frame,
        message,
        title,
        wx.OK | wx.CANCEL | wx.CANCEL_DEFAULT | wx.ICON_WARNING,
    )
    try:
        dlg.SetOKCancelLabels("&Delete", "Cancel")
        return show_modal_dialog(dlg, title) == wx.ID_OK
    finally:
        dlg.Destroy()


def outcome_text(name: str, count: int) -> str:
    """The one sentence said (and brailled) after the collection is gone."""
    if count:
        kept = "is" if count == 1 else "are"
        return (
            f"Deleted the collection {name}; its {_bookmarks(count)} {kept} kept. Ctrl+Z undoes it."
        )
    return f"Deleted the collection {name}, which was empty. Ctrl+Z undoes it."


def remove_collection(store: Any, collection: Any, members: list[str]) -> None:
    """Take the collection off each member, then delete the collection itself.

    Each member is saved through ``put_beacon`` rather than unlinked in SQL, so
    its search text is refreshed and sync carries the change to other devices.
    """
    for beacon_id in members:
        beacon = store.get_beacon(beacon_id)
        if beacon is None:
            continue
        beacon.collections = [c for c in beacon.collections if c != collection.name]
        store.put_beacon(beacon)
    store.delete_collection(collection.collection_id)


def select_row(frame: Any, index: int) -> None:
    """Select sidebar row *index* and show what it holds, without a spoken count."""
    frame.dest_list.SetSelection(index)
    kind, value = list_keys.destination_at(frame, index)
    if kind == "scope":
        frame.current_scope = value
        frame._refresh_results()


def land_after_delete(frame: Any, index: int, first: int, count: int, fallback: int) -> None:
    """Focus the next row of the kind just deleted, else the previous one, else *fallback*.

    The kind's rows run from *first* for *count* rows, after the delete;
    *index* is where the deleted row was.
    """
    target = fallback if count == 0 else min(max(index, first), first + count - 1)
    select_row(frame, target)
    frame.dest_list.SetFocus()


def _land_after_collection(frame: Any, index: int) -> None:
    """The next collection, else the previous one, else the Collections row."""
    from quill.apps.beacon.app import DESTINATIONS

    keys = [key for _label, key in DESTINATIONS]
    count = len(frame.store.list_collections())
    land_after_delete(frame, index, len(DESTINATIONS), count, keys.index("collections"))


def _restore(frame: Any, collection: Any, snaps: list[Any]) -> None:
    """Undo: the collection (same id) and every membership come back."""
    if frame.store.collection_by_name(collection.name) is None:
        frame.store.put_collection(collection)
    restore_beacons(frame.store, snaps)
    frame._refresh_sidebar()
    for i in range(frame.dest_list.GetCount()):
        if list_keys.destination_at(frame, i) == ("scope", f"collection:{collection.name}"):
            select_row(frame, i)
            break


def delete_selected_collection(frame: Any) -> bool:
    """Delete the collection selected in the sidebar, after asking. True when deleted."""
    reason = refusal(frame, "delete")
    if reason:
        frame.announcer.say(reason)
        return False
    name = selected_collection_name(frame)
    collection = frame.store.collection_by_name(name)
    if collection is None:  # gone under us (a sync, another window)
        frame._refresh_sidebar()
        frame.announcer.say(f"The collection {name} is already gone.")
        return False
    members = member_ids(frame.store, collection.collection_id)
    if not confirm(frame, confirmation_text(frame, name, len(members))):
        return False  # Cancel: nothing changed, and focus goes back where it was
    index = frame.dest_list.GetSelection()
    snaps = snapshot_beacons(frame.store, members)
    remove_collection(frame.store, collection, members)
    frame.undo.push(f"Delete the collection {name}", lambda: _restore(frame, collection, snaps))
    frame._refresh_sidebar()
    _land_after_collection(frame, index)
    frame.announcer.say(outcome_text(name, len(members)))
    return True


# -- the frame's handlers -------------------------------------------------------------


class BeaconCollectionsMixin:
    """Collection and trail handlers on :class:`BeaconFrame`: new, edit, rename, delete."""

    def _append_collection_items(self: Any, menu: wx.Menu) -> None:
        """Tools menu: the Collection Editor and Delete Collection, then the trail rows."""
        self._add(
            menu,
            "&Collection Editor...\tCtrl+Shift+C",
            self._on_collection_editor,
            "Edit the selected collection, or create a new one",
        )
        self._add(
            menu,
            DELETE_MENU_LABEL,
            self._on_delete_collection,
            "Delete the collection selected in the sidebar; its bookmarks are kept",
        )
        self._add(
            menu,
            "&Trail Editor...\tCtrl+Alt+T",
            self._on_trail_editor,
            "Create or edit a learning trail",
        )
        self._add(
            menu,
            trails_ui.RENAME_MENU_LABEL,
            self._on_rename_trail,
            "Rename the trail selected in the sidebar",
        )
        self._add(
            menu,
            trails_ui.DELETE_MENU_LABEL,
            self._on_delete_trail,
            "Delete the trail selected in the sidebar; the bookmarks on it are kept",
        )

    def _on_delete_collection(self: Any, _e: Any) -> None:
        delete_selected_collection(self)

    def _on_delete_trail(self: Any, _e: Any) -> None:
        trails_ui.delete_selected_trail(self)

    def _on_rename_trail(self: Any, _e: Any) -> None:
        trails_ui.rename_selected_trail(self)

    def _on_sidebar_delete(self: Any) -> None:
        """Delete on the sidebar: a trail row deletes the trail, any other the collection
        (which says why a built-in or smart row cannot be deleted)."""
        if trails_ui.selected_trail(self) is not None:
            trails_ui.delete_selected_trail(self)
        else:
            delete_selected_collection(self)

    def _on_trail_editor(self: Any, _e: Any) -> None:
        from quill.apps.beacon.model import Trail

        dlg = TrailEditorDialog(self, self.store)
        if dlg.ShowModal() == wx.ID_OK and dlg.result():
            r = dlg.result()
            kwargs = dict(title=r["title"], description=r["description"], steps=r["steps"])
            if r["trail_id"]:
                kwargs["trail_id"] = r["trail_id"]
            trail = Trail(**kwargs)
            self.store.put_trail(trail)
            self.store.conn.commit()
            self.announcer.say(f"Trail {r['title']} saved with {len(r['steps'])} step(s)")
        dlg.Destroy()

    def _on_sidebar_rename(self: Any) -> None:
        """F2 on the sidebar: a trail is renamed, a collection opens the Collection
        Editor (its name first); any other row says why it cannot be renamed here."""
        if trails_ui.selected_trail(self) is not None:
            trails_ui.rename_selected_trail(self)
            return
        reason = refusal(self, "rename")
        if reason:
            self.announcer.say(reason)
            return
        self._on_collection_editor(None)

    def _on_new_collection(self: Any, _e: Any) -> None:
        name = wx.GetTextFromUser("Collection name:", "New Collection", "")
        if name:
            self.store._ensure_collection(name)
            self.store.conn.commit()
            self._refresh_sidebar()
            self.announcer.say(f"Collection {name} created")

    def _on_collection_editor(self: Any, _e: Any) -> None:
        from quill.apps.beacon.model import Collection

        names = [c.name for c in self.store.list_collections()]
        # If a collection is selected in the sidebar, edit it; otherwise create.
        scope = self.current_scope or ""
        existing = None
        if scope.startswith("collection:"):
            existing = self.store.collection_by_name(scope.split(":", 1)[1])
        dlg = CollectionEditorDialog(self, collection=existing, existing_names=names)
        if dlg.ShowModal() == wx.ID_OK and dlg.result():
            r = dlg.result()
            col = Collection(
                collection_id=r["collection_id"],
                name=r["name"],
                description=r["description"],
                parent_id=r["parent_id"],
                sharing=r["sharing"],
                color=r["color"],
            )
            self.store.put_collection(col)
            self.store.conn.commit()
            if existing is not None and existing.name != col.name:
                _follow_rename(self, existing.name, col)
            else:
                self._refresh_sidebar()
                action = "updated" if r["collection_id"] else "saved"
                self.announcer.say(f"Collection {r['name']} {action}")
        dlg.Destroy()


def _follow_rename(frame: Any, old: str, collection: Any) -> None:
    """After a rename: re-save the members (search text, sync), keep the sidebar on it."""
    for beacon_id in member_ids(frame.store, collection.collection_id):
        beacon = frame.store.get_beacon(beacon_id)
        if beacon is not None:
            frame.store.put_beacon(beacon)
    frame._refresh_sidebar()
    for i in range(frame.dest_list.GetCount()):
        if list_keys.destination_at(frame, i) == ("scope", f"collection:{collection.name}"):
            select_row(frame, i)
            break
    frame.announcer.say(f"Renamed the collection {old} to {collection.name}")
