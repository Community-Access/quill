"""Puts Cast's menu rows where ``core/podcasts/menu_layout.py`` says they go.

The builders make the bar as they always did; this pass then moves the real menu
items, so a row keeps its id, its handler, its key, its check and whether it is
dimmed. Rows the interface profile does not list are taken off. A row no line of the
table names joins the end of its own menu, so nothing can be lost by adding one.

Cast only. Radio, Player and the others share some of the row builders (Help, AI,
setup), and none of them comes through here.
"""

from __future__ import annotations

from functools import cache
from typing import Any

import wx

from quill.apps.podcasts_hidden_rows import HiddenRows, register
from quill.core.menu_text import _plain_letter
from quill.core.podcasts import menu_layout
from quill.core.podcasts.menu_layout import Row, clean

__all__ = ["apply_layout", "build_new_rows"]

#: The stand-in menu the rows new in 2.1.0 are built on before they are placed.
NEW = "New"


def build_new_rows(app: Any, menu_bar: Any) -> None:
    """Unfollow, and the folder rows that were only on a folder's own menu."""
    from quill.core.dimmed_reason import explain
    from quill.ui.podcasts import folder_commands

    menu = wx.Menu()

    def folder_id() -> str:
        selected = app._selected_tree_data()
        return str(selected[1]) if selected is not None and selected[0] == "folder" else ""

    def row(label: str, run: Any, ready: Any, reason: str) -> None:
        item_id = wx.NewIdRef()
        item = menu.Append(item_id, label)
        why = explain(label, reason)

        def update(event: Any) -> None:
            on = bool(ready())
            event.Enable(on)
            wanted = "" if on else why
            if item.GetHelp() != wanted:
                item.SetHelp(wanted)

        def go(_event: Any) -> None:
            if ready():
                run()
            else:
                app._announce(why)

        app.frame.Bind(wx.EVT_MENU, go, id=item_id)
        app.frame.Bind(wx.EVT_UPDATE_UI, update, id=item_id)
        app._keep_menu_ids(item_id)

    row(
        "Unfollow This Podcast...",
        lambda: app._on_unfollow_button(),
        lambda: app._unfollow_target() is not None,
        "Select a podcast, or one of its episodes, first.",
    )
    need = "Select a folder under Podcasts first."
    row("Rename Folder...", lambda: app._on_library_rename_folder(), folder_id, need)
    row("Delete Folder...", lambda: app._on_library_remove(), folder_id, need)
    row(
        "Play All Unplayed",
        lambda: folder_commands.play_folder(app, folder_id()),
        folder_id,
        need,
    )
    if app._cast_area_enabled("queue"):
        row(
            "Add All to Queue",
            lambda: folder_commands.add_folder_to_queue(app, folder_id()),
            folder_id,
            need,
        )
    row(
        "Export This Folder as OPML...",
        lambda: folder_commands.export_folder_opml(app, folder_id()),
        folder_id,
        need,
    )
    menu_bar.Append(menu, NEW)


class _Pass:
    """One rebuild of the bar: the rows found, the rows placed."""

    def __init__(self, app: Any, bar: Any) -> None:
        from quill.core.podcasts import interface_profiles, places

        self.app, self.bar = app, bar
        self.hidden = HiddenRows()
        library = getattr(app, "_podcast_library", None)
        self.profile = interface_profiles.selected(library)
        settings = getattr(library, "settings", None)
        layout = places.decode(getattr(settings, "places_layout", ""))
        self.hidden_places = layout.hidden
        self.places = getattr(app, "_place_menu_items", {})
        self.menus: dict[str, Any] = {}
        #: Menu name -> [(words, item, id)], submenus' rows after the submenu itself.
        #: The id is kept because a row taken off the bar can no longer be asked.
        self.found: dict[str, list[tuple[str, Any, int]]] = {}
        self.placed: set[int] = set()
        while bar.GetMenuCount():
            name = clean(bar.GetMenuLabel(0))
            menu = bar.Remove(0)
            self.menus[name] = menu
            self.found[name] = list(self._walk(menu))
        self.old = dict(self.menus)

    def _walk(self, menu: Any) -> Any:
        for item in menu.GetMenuItems():
            if item.IsSeparator():
                continue
            yield clean(item.GetItemLabel()), item, item.GetId()
            if item.GetSubMenu() is not None:
                yield from self._walk(item.GetSubMenu())

    # -- finding ------------------------------------------------------------ #

    def find(self, row: Row) -> Any:
        if row.source.startswith("place:"):
            return self.places.get(row.source[6:])
        words = clean(row.label)
        rows = [
            (label, item)
            for label, item, item_id in self.found.get(row.source, ())
            if item_id not in self.placed
            and (item.GetSubMenu() is not None) == (row.kind in ("+", "*"))
        ]
        for label, item in rows:
            if label == words:
                return item
        # A live label: "Notifications (3 new)...", "Undo Delete", "Ask... (sign in first)".
        stem = words.removesuffix("...")
        for label, item in rows:
            if label.startswith(stem):
                return item
        if words == "Undo Last Action":
            return next((item for label, item in rows if label.startswith("Undo ")), None)
        return None

    def shown(self, row: Row) -> bool:
        if menu_layout.shows(self.profile, row.level, row.area):
            return True
        if row.source.startswith("place:"):  # a place somebody showed is on Go too
            return row.source[6:] not in self.hidden_places
        words = clean(row.label)
        if words == "Hide Caught-Up Podcasts":  # the way to get those podcasts back
            return bool(self.app._podcast_history.hide_caught_up)
        if words == "Custom Order":  # never hide the order in force
            return bool(self.app._podcast_library.settings.show_sort_mode == "custom")
        return False

    # -- placing ------------------------------------------------------------ #

    def _relabel(self, row: Row, item: Any) -> None:
        old = item.GetItemLabel()
        text, tab, key = old.partition("\t")
        words = text.replace("&&", "\0").replace("&", "").replace("\0", "&&")
        letter = _plain_letter(row.label)
        wanted = clean(row.label)
        if clean(text) == wanted:
            text = row.label + words[len(wanted) :]
        elif letter:
            at = words.upper().find(letter)
            text = words[:at] + "&" + words[at:] if at >= 0 else words
        if text + tab + key != old:
            item.SetItemLabel(text + tab + key)

    def _move(self, item: Any, menu: Any) -> None:
        parent = item.GetMenu()
        menu.Append(parent.Remove(item) if parent is not None else item)
        self.placed.add(item.GetId())

    def _hide(self, item: Any, parent: str = "") -> None:
        self.placed.add(item.GetId())
        self.hidden.take(item, parent)

    def fill(self, menu: Any, rows: tuple[Row, ...]) -> None:
        for row in rows:
            if row.separator:
                menu.AppendSeparator()
            elif row.kind == ">":
                self._submenu(menu, row)
            else:
                self._one(menu, row)

    def _submenu(self, menu: Any, row: Row) -> None:
        """A submenu of what the profile lists; filled first, so no row is left over."""
        submenu = wx.Menu()
        self.fill(submenu, row.rows)
        if submenu.GetMenuItemCount():
            menu.AppendSubMenu(submenu, row.label)
        else:
            submenu.Destroy()

    def _one(self, menu: Any, row: Row) -> None:
        if row.kind == "*" and row.source in self.old and clean(row.label) == row.source:
            self._whole_menu(menu, row)
            return
        item = self.find(row)
        if item is None:
            # Play Queue Run goes with the queue; Stop After This Episode does not.
            for child in row.rows if row.kind == "+" else ():
                self._one(menu, child)
            return
        submenu = item.GetSubMenu()
        if row.kind == "*" and submenu.GetMenuItemCount() < 2:
            return  # only its own "edit" row, which the next line of the table takes
        if not self.shown(row):
            # Its rows may still be wanted elsewhere, so a submenu goes last (finish).
            if submenu is None:
                self._hide(item)
            return
        self._relabel(row, item)
        if row.kind == "*":
            self.placed.update(item_id for _label, _item, item_id in self._walk(submenu))
        if item.GetMenu() is not submenu:
            self._move(item, menu)
        for child in row.rows:
            inner = self.find(child)
            if inner is None:
                continue
            if not self.shown(child):
                self._hide(inner, clean(row.label))
                continue
            self._relabel(child, inner)
            if inner.GetMenu() == submenu:
                self.placed.add(inner.GetId())
            else:
                self._move(inner, submenu)

    def _whole_menu(self, menu: Any, row: Row) -> None:
        """A menu that left the bar, as a submenu, when it has more than its own row."""
        old = self.old[row.source]
        if old.GetMenuItemCount() < 2 or not self.shown(row):
            return
        self.placed.update(item_id for _label, _item, item_id in self._walk(old))
        del self.old[row.source]
        menu.AppendSubMenu(old, row.label)

    def run(self) -> None:
        made: list[tuple[str, str, Any]] = []
        for title, rows in menu_layout.bar():
            name = clean(title)
            menu = self.old.get(name) if not rows else wx.Menu()
            if name in ("Transcript", "Help"):
                menu = self._same_menu(name)  # something listens for this one opening
            if menu is None:
                continue
            self.fill(menu, rows)
            made.append((title, name, menu))
        by_name = {name: menu for _title, name, menu in made}
        for name, old in self.old.items():
            if any(old is menu for menu in by_name.values()):
                continue
            self._keep_strays(old, by_name.get(menu_layout.MOVED.get(name, name)))
            old.Destroy()
        for title, name, menu in made:
            # Window fills itself when it opens, so an empty one is not a stray.
            filled = any(not item.IsSeparator() for item in menu.GetMenuItems())
            if filled or name == "Window":
                self.bar.Append(menu, title)
            else:
                menu.Destroy()

    def _same_menu(self, name: str) -> Any:
        """The builder's own menu, emptied so the table can fill it in order."""
        menu = self.old.get(name)
        if menu is None:
            return None
        waiting = wx.Menu()
        for item in list(menu.GetMenuItems()):
            waiting.Append(menu.Remove(item))
        self.old[f"{name} rows"] = waiting
        return menu

    def _keep_strays(self, old: Any, menu: Any) -> None:
        """Rows no line names: a listed submenu that is hidden takes its own away."""
        listed = _listed_words()
        for item in list(old.GetMenuItems()):
            if item.IsSeparator() or item.GetId() in self.placed:
                continue
            if item.GetSubMenu() is not None and clean(item.GetItemLabel()) in listed:
                self.hidden.take(item)
            elif menu is not None:
                self._move(item, menu)
            else:
                self.hidden.take(item)


@cache
def _listed_words() -> frozenset[str]:
    words = {"Library and Inbox", "Spotify"}  # taken apart; only their rows are listed
    for _title, rows in menu_layout.bar():
        words.update(clean(row.label) for row in rows)
    return frozenset(words)


def apply_layout(app: Any, menu_bar: Any) -> None:
    """Rearrange *menu_bar* in place. Called once, before the frame shows it."""
    layout = _Pass(app, menu_bar)
    layout.run()
    app._cast_hidden_rows = layout.hidden
    if not getattr(app, "_podcast_library_loading", True):  # Cast does it once started
        register(app)
