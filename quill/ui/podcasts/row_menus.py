"""Builds a Cast context menu from collected rows: everyday actions, then More Actions.

The row builders (the Quick Actions table, ``context_rows``, ``arrange`` and the rest)
add to a :class:`Collector` as if it were a ``wx.Menu``. :func:`show` then lays the
rows out by ``core/podcasts/row_menu_layout.py`` and pops up the real menu, so the
list and the tree offer the same menu and nothing about a row changes by moving it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from quill.core.podcasts import menu_layout
from quill.core.podcasts.row_menu_layout import TITLES, layout, row_key
from quill.ui.podcasts.context_rows import unique_menu_keys
from quill.ui.podcasts.feature_rows import tidy_separators

__all__ = ["Collector", "Entry", "assemble", "popup", "standard_rows_on"]


@dataclass(slots=True)
class Entry:
    """One collected row, answering what the builders ask of a ``wx.MenuItem``."""

    label: str
    key: str = ""
    run: Any = None
    enabled: bool = True
    help: str = ""
    submenu: Any = None
    area: str = ""

    def Enable(self, on: bool = True) -> None:  # noqa: N802 - wx's name
        self.enabled = bool(on)

    def SetHelp(self, text: str) -> None:  # noqa: N802 - wx's name
        self.help = text

    def GetItemLabel(self) -> str:  # noqa: N802 - wx's name
        return self.label


@dataclass(slots=True)
class Collector:
    """A stand-in menu that only remembers its rows."""

    rows: list[Entry] = field(default_factory=list)
    pins: list[Entry] = field(default_factory=list)

    def Append(self, _item_id: Any, label: str) -> Entry:  # noqa: N802 - wx's name
        entry = Entry(label, row_key(label))
        self.rows.append(entry)
        return entry

    def Insert(self, _index: int, _item_id: Any, label: str) -> Entry:  # noqa: N802
        """Pinned commands: always first, in the order the listener pinned them."""
        entry = Entry(label, "pin")
        self.pins.append(entry)
        return entry

    def InsertSeparator(self, _index: int) -> None:  # noqa: N802 - wx's name
        """Pins are set apart when the menu is put together."""

    def AppendSeparator(self) -> None:  # noqa: N802 - wx's name
        """The layout decides the groups."""

    def AppendSubMenu(self, submenu: Any, label: str, _help: str = "") -> Entry:  # noqa: N802
        entry = Entry(label, row_key(label), submenu=submenu)
        self.rows.append(entry)
        return entry

    def Bind(self, _event: Any, handler: Any, entry: Entry) -> None:  # noqa: N802
        entry.run = handler

    def GetMenuItemCount(self) -> int:  # noqa: N802 - wx's name
        return len(self.rows)

    def add_actions(
        self, actions: list[Any], chords: dict[str, str], areas: dict[str, str], *, direct: bool
    ) -> None:
        """Quick Actions rows, with the key each answers on."""
        from quill.ui.podcasts.manager_menus import DIRECT_KEY_COUNT

        for index, action in enumerate(actions):
            label = action.label
            if "\t" not in label:
                if direct and index < DIRECT_KEY_COUNT:
                    label = f"{label}\tCtrl+{index + 1}"
                elif chords.get(action.id):
                    label = f"{label}\t{chords[action.id]}"
            entry = Entry(
                label,
                action.id,
                run=lambda _e, chosen=action: chosen.run(),
                enabled=action.enabled,
                help="" if action.enabled else action.unavailable_sentence(),
                area=areas.get(action.id, ""),
            )
            self.rows.append(entry)


def _profile(host: Any) -> dict[str, Any]:
    from quill.core.podcasts.interface_profiles import selected

    library = getattr(host, "_podcast_library", None)
    return selected(library) if library is not None else {}


def standard_rows_on(host: Any) -> bool:
    """Whether the profile in force lists the rows that start in Standard."""
    return menu_layout.shows(_profile(host), "t")


def assemble(
    host: Any,
    kind: str,
    rows: Collector,
    *,
    lead: tuple[str, ...] = (),
    actions: str = "",
) -> Any:
    """The real menu for *kind*. *lead* keys go first, wherever the table has them.

    *actions* names the Quick Actions list this menu has ("episode" or "show"). When the
    listener has put that list in an order of their own, the everyday rows follow it.
    """
    order, raised = _own_order(host, actions) if actions else ([], set())
    profile = _profile(host)
    full = bool(profile.get("full_context"))
    table = list(layout(kind))
    waiting = list(rows.rows)
    placed: list[tuple[str, str, Entry | None]] = []  # (section, group, entry)
    for key in lead:
        placed += [("lead", "", entry) for entry in waiting if entry.key == key]
    waiting = [entry for entry in waiting if entry.key not in lead]
    if kind == "place":  # what the place itself can do is never under More Actions
        known = {key for key, _place in table}
        placed += [("top", "", entry) for entry in waiting if entry.key not in known]
        waiting = [entry for entry in waiting if entry.key in known]
        placed.append(("top", "", None))
    for key, place in table:
        section, group = ("more" if place.more else "top"), place.group
        if key == "-":
            placed.append((section, group, None))
            continue
        if key in raised:
            section, group = "top", ""
        for entry in [entry for entry in waiting if entry.key == key]:
            waiting.remove(entry)
            if menu_layout.shows(profile, place.level, entry.area):
                placed.append((section, group, entry))
            else:
                _drop(entry)
    placed += [("more", "", entry) for entry in waiting]
    top = [row for row in placed if row[0] == "top"]
    if order:
        top = _in_order(top, order)
    menu = host._wx.Menu()
    _fill(host, menu, [(s, g, e) for s, g, e in placed if s == "lead"])
    if lead:
        menu.AppendSeparator()
    for entry in rows.pins:
        _append(host, menu, entry)
    if rows.pins:
        menu.AppendSeparator()
    _fill(host, menu, top)
    rest = [row for row in placed if row[0] == "more"]
    if any(entry is not None for _s, _g, entry in rest):
        menu.AppendSeparator()
        more = menu if full else host._wx.Menu()
        _fill(host, more, rest)
        if not full:
            _finish(more)
            menu.AppendSubMenu(more, "&More Actions")
    _finish(menu)
    return menu


def _own_order(host: Any, context: str) -> tuple[list[str], set[str]]:
    """The listener's own Quick Actions order, and what they moved up into the keys.

    Something deliberately raised to one of Ctrl+1 to Ctrl+9 joins the everyday rows,
    even when it starts out under More Actions. One place up is what happens to every
    row when another is moved down, so that alone does not count.
    """
    from quill.core.podcasts.quick_actions import default_order
    from quill.ui.podcasts.manager_menus import DIRECT_KEY_COUNT

    shipped = default_order(context)
    order = host._quick_actions.order(context)
    if order == shipped:
        return [], set()
    was = {action_id: index for index, action_id in enumerate(shipped)}
    return order, {
        action_id
        for index, action_id in enumerate(order[:DIRECT_KEY_COUNT])
        if was.get(action_id, 0) > index + 1
    }


def _in_order(top: list[Any], order: list[str]) -> list[Any]:
    """The everyday rows in the listener's own Quick Actions order."""
    rank = {action_id: index for index, action_id in enumerate(order)}
    mine = sorted(
        (row for row in top if row[2] and row[2].key in rank), key=lambda row: rank[row[2].key]
    )
    queue = iter(mine)
    return [next(queue) if row[2] and row[2].key in rank else row for row in top]


def _drop(entry: Entry) -> None:
    if entry.submenu is not None:
        entry.submenu.Destroy()


def _finish(menu: Any) -> None:
    tidy_separators(menu)
    unique_menu_keys(menu)


def _fill(host: Any, menu: Any, rows: list[tuple[str, str, Entry | None]]) -> None:
    """Rows in order, each submenu where its first row falls."""
    done: set[str] = set()
    for _section, group, entry in rows:
        if not group:
            if entry is None:
                menu.AppendSeparator()
            else:
                _append(host, menu, entry)
            continue
        if group in done:
            continue
        done.add(group)
        submenu = host._wx.Menu()
        for _s, other, child in rows:
            if other == group and child is not None:
                _append(host, submenu, child)
        _finish(submenu)
        menu.AppendSubMenu(submenu, TITLES.get(group, group))


def _append(host: Any, menu: Any, entry: Entry) -> None:
    if entry.submenu is not None:
        menu.AppendSubMenu(entry.submenu, entry.label)
        return
    wx = host._wx
    item = menu.Append(wx.ID_ANY, entry.label)
    if not entry.enabled:
        item.Enable(False)
    if entry.help:
        try:
            item.SetHelp(entry.help)
        except Exception:  # noqa: BLE001 - help text is best effort
            pass
    menu.Bind(wx.EVT_MENU, entry.run, item)


def popup(menu: Any, control: Any) -> None:
    try:
        control.PopupMenu(menu)
    finally:
        menu.Destroy()
