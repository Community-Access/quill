"""The menu rows an interface profile leaves out, in the Command Palette.

Cast promises that a command its profile hides can still be run by name from the
Command Palette. Many rows have a command of their own already. This adds the rest,
straight from the menu items the layout pass took off the bar, so a row cannot be
hidden and forgotten: each runs the handler its item had, and one that cannot run now
says why, as the dimmed item would have.

The rows carry no key. A key belongs to its menu row, and works once the row is back.
The list is made again every time the bar is.
"""

from __future__ import annotations

import re
from typing import Any

import wx

from quill.core.podcasts.menu_layout import clean

__all__ = ["PREFIX", "HiddenRows", "register"]

PREFIX = "podcasts.hidden_row."

#: Submenus whose rows mean little without the submenu's name ("None", "Move Up").
_NAMED = ("Timestamps", "Arrange", "Sort Podcasts")

#: The palette has these under another name, with the same handler.
_ELSEWHERE = {"Clear All Podcast Data from This Computer"}


def _plain(title: str) -> str:
    words = title.partition("\t")[0].removeprefix("Podcasts: ").removesuffix("...")
    return words.strip().casefold()


class HiddenRows:
    """Items taken off the bar, kept in a menu of their own so they stay alive."""

    def __init__(self) -> None:
        self.menu = wx.Menu()
        self.rows: list[tuple[str, Any]] = []

    def take(self, item: Any, parent: str = "") -> None:
        """Keep *item*, or every row of its submenu. *parent* is the submenu's name."""
        submenu = item.GetSubMenu()
        if submenu is not None:
            name = clean(item.GetItemLabel())
            for inner in list(submenu.GetMenuItems()):
                if not inner.IsSeparator():
                    self.take(inner, name)
            return
        owner = item.GetMenu()
        if owner is not None:
            item = owner.Remove(item)
        self.menu.Append(item)
        self.rows.append((parent, item))


def _run(app: Any, title: str, item: Any) -> None:
    """What choosing the row did: ask whether it can run, then send its event."""
    from quill.core.dimmed_reason import explain

    frame = app.frame
    asked = wx.UpdateUIEvent(item.GetId())
    asked.SetEventObject(frame)
    frame.ProcessWindowEvent(asked)
    ready = asked.GetEnabled() if asked.GetSetEnabled() else item.IsEnabled()
    if not ready:
        app._announce(item.GetHelp() or explain(title, "It is not available right now."))
        return
    chosen = wx.CommandEvent(wx.wxEVT_MENU, item.GetId())
    chosen.SetEventObject(frame)
    if item.IsCheckable():  # wx changes the check first, then says what it is now
        item.Check(item.GetKind() == wx.ITEM_RADIO or not item.IsChecked())
        chosen.SetInt(int(item.IsChecked()))
    frame.ProcessWindowEvent(chosen)


def register(app: Any) -> None:
    """Put the rows hidden by the last rebuild in the palette."""
    app.commands.unregister_prefix(PREFIX)
    hidden = getattr(app, "_cast_hidden_rows", None)
    if hidden is None:
        return
    known = {_plain(command.title) for command in app.commands.list()}
    for parent, item in hidden.rows:
        label = clean(item.GetItemLabel())
        name = f"{parent}: {label}" if parent in _NAMED else label
        if label in _ELSEWHERE or _plain(name) in known:
            continue
        known.add(_plain(name))
        slug = re.sub(r"[^a-z0-9]+", "_", _plain(name)).strip("_")
        app.commands.try_register(
            PREFIX + slug,
            f"Podcasts: {name}",
            lambda title=label, row=item: _run(app, title, row),
            feature_id="core.podcasts",
        )
